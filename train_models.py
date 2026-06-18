import pandas as pd
import numpy as np
import pickle
import json
import os
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from xgboost import XGBClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
    confusion_matrix, roc_curve
)

def clean_and_prepare_data(file_path):
    print("Loading data...")
    df = pd.read_csv(file_path)
    
    # 1. Data Cleaning
    # Check for missing values (impute if any)
    null_counts = df.isnull().sum()
    print("Null values per column:\n", null_counts)
    # The Churn Modelling dataset has no missing values, but let's handle them just in case
    df = df.dropna()
    
    # Remove duplicates
    duplicate_count = df.duplicated().sum()
    print(f"Number of duplicate rows: {duplicate_count}")
    if duplicate_count > 0:
        df = df.drop_duplicates()
        
    # Validate data types
    print("Data types:\n", df.dtypes)
    
    # 2. Feature Engineering
    # Create Age Groups
    def get_age_group(age):
        if age < 30: return "<30"
        elif age < 40: return "30-40"
        elif age < 50: return "40-50"
        elif age < 60: return "50-60"
        else: return "60+"
    df['AgeGroup'] = df['Age'].apply(get_age_group)
    
    # Create Balance Categories
    def get_balance_category(balance):
        if balance == 0: return "Zero Balance"
        elif balance <= 50000: return "Low (<50k)"
        elif balance <= 100000: return "Medium (50k-100k)"
        elif balance <= 150000: return "High (100k-150k)"
        else: return "Very High (>150k)"
    df['BalanceCategory'] = df['Balance'].apply(get_balance_category)
    
    # Create Customer Value Segments
    # High Value: Balance > 120,000 and has at least 2 products
    # Low Value: Balance == 0 and has only 1 product
    # Medium Value: Others
    def get_value_segment(row):
        balance = row['Balance']
        products = row['NumOfProducts']
        if balance > 120000 and products >= 2:
            return "High Value"
        elif balance == 0 and products == 1:
            return "Low Value"
        else:
            return "Medium Value"
    df['CustomerValueSegment'] = df.apply(get_value_segment, axis=1)
    
    # Create Activity Levels
    df['ActivityLevel'] = df['IsActiveMember'].apply(lambda x: "Active" if x == 1 else "Inactive")
    
    return df

def train_and_evaluate():
    data_file = "Churn_Modelling.csv"
    if not os.path.exists(data_file):
        raise FileNotFoundError(f"Dataset {data_file} not found. Run download_dataset.py first.")
        
    df = clean_and_prepare_data(data_file)
    
    # Define features for model
    # Note: RowNumber, CustomerId, Surname are identification details and should not be features.
    # We will use original features and our engineered features.
    
    # Numerical features to scale
    num_cols = ["CreditScore", "Age", "Tenure", "Balance", "NumOfProducts", "EstimatedSalary"]
    
    # Categorical features to encode
    cat_cols = ["Geography", "Gender", "AgeGroup", "BalanceCategory", "CustomerValueSegment"]
    
    # Binary features that do not need encoding (0/1)
    bin_cols = ["HasCrCard", "IsActiveMember"]
    
    X_raw = df[num_cols + cat_cols + bin_cols]
    y = df["Exited"].values
    
    # Split before encoding/scaling to prevent data leakage
    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        X_raw, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Fit OneHotEncoder
    encoder = OneHotEncoder(handle_unknown='ignore', sparse_output=False)
    encoder.fit(X_train_raw[cat_cols])
    
    # Fit StandardScaler
    scaler = StandardScaler()
    scaler.fit(X_train_raw[num_cols])
    
    # Transform helper function
    def transform_features(df_raw, scaler_obj, encoder_obj):
        # Scale numericals
        num_scaled = scaler_obj.transform(df_raw[num_cols])
        num_df = pd.DataFrame(num_scaled, columns=num_cols, index=df_raw.index)
        
        # Encode categoricals
        cat_encoded = encoder_obj.transform(df_raw[cat_cols])
        cat_names = encoder_obj.get_feature_names_out(cat_cols)
        cat_df = pd.DataFrame(cat_encoded, columns=cat_names, index=df_raw.index)
        
        # Combine
        bin_df = df_raw[bin_cols]
        X_transformed = pd.concat([num_df, cat_df, bin_df], axis=1)
        return X_transformed
        
    X_train = transform_features(X_train_raw, scaler, encoder)
    X_test = transform_features(X_test_raw, scaler, encoder)
    
    # Sanitize column names for XGBoost
    clean_cols = []
    for col in X_train.columns:
        new_col = str(col).replace("<", "less_than_").replace(">", "greater_than_").replace("[", "").replace("]", "").replace("(", "").replace(")", "").replace(" ", "_").replace("+", "_plus").replace("-", "_to_")
        clean_cols.append(new_col)
    X_train.columns = clean_cols
    X_test.columns = clean_cols
    feature_names = clean_cols
    
    print(f"Number of features after encoding: {len(feature_names)}")
    
    # Define models
    models = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(random_state=42),
        "XGBoost": XGBClassifier(use_label_encoder=False, eval_metric='logloss', random_state=42)
    }
    
    metrics_summary = {}
    trained_models = {}
    
    for name, model in models.items():
        print(f"Training {name}...")
        model.fit(X_train, y_train)
        trained_models[name] = model
        
        # Predictions
        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)[:, 1]
        
        # Metrics
        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        auc = roc_auc_score(y_test, y_prob)
        
        # Confusion Matrix
        cm = confusion_matrix(y_test, y_pred)
        tn, fp, fn, tp = cm.ravel()
        
        # ROC Curve downsampled to ~100 points to keep JSON readable
        fpr, tpr, _ = roc_curve(y_test, y_prob)
        # Select indices to downsample
        if len(fpr) > 100:
            indices = np.linspace(0, len(fpr) - 1, 100, dtype=int)
            fpr_ds = fpr[indices].tolist()
            tpr_ds = tpr[indices].tolist()
        else:
            fpr_ds = fpr.tolist()
            tpr_ds = tpr.tolist()
            
        # Feature Importance
        importances = []
        if hasattr(model, 'feature_importances_'):
            importances = model.feature_importances_.tolist()
        elif hasattr(model, 'coef_'):
            # Use normalized coefficients as absolute feature importances for visualization
            coefs = np.abs(model.coef_[0])
            importances = (coefs / np.sum(coefs)).tolist()
            
        feature_importance_dict = dict(zip(feature_names, importances))
        # Sort by importance descending
        sorted_importance = sorted(feature_importance_dict.items(), key=lambda x: x[1], reverse=True)[:15]
        
        metrics_summary[name] = {
            "metrics": {
                "accuracy": round(acc, 4),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1_score": round(f1, 4),
                "roc_auc": round(auc, 4)
            },
            "confusion_matrix": {
                "tn": int(tn),
                "fp": int(fp),
                "fn": int(fn),
                "tp": int(tp)
            },
            "roc_curve": {
                "fpr": fpr_ds,
                "tpr": tpr_ds
            },
            "feature_importance": [
                {"feature": f, "importance": round(imp, 5)} for f, imp in sorted_importance
            ]
        }
        
        print(f"{name} Results - Accuracy: {acc:.4f}, F1-Score: {f1:.4f}, ROC AUC: {auc:.4f}")
        
    # Select Best Model based on F1 Score
    best_model_name = max(metrics_summary.keys(), key=lambda k: metrics_summary[k]["metrics"]["f1_score"])
    print(f"\nBest Model is: {best_model_name}")
    
    best_model = trained_models[best_model_name]
    
    # Save the best model and preprocessors
    model_data = {
        "model_name": best_model_name,
        "model": best_model,
        "scaler": scaler,
        "encoder": encoder,
        "num_cols": num_cols,
        "cat_cols": cat_cols,
        "bin_cols": bin_cols,
        "feature_names": feature_names
    }
    
    with open("best_model.pkl", "wb") as f:
        pickle.dump(model_data, f)
    print("Saved best model to 'best_model.pkl'.")
    
    # Save metrics JSON for web app
    metrics_summary["best_model_name"] = best_model_name
    with open("model_metrics.json", "w") as f:
        json.dump(metrics_summary, f, indent=4)
    print("Saved evaluation metrics to 'model_metrics.json'.")

if __name__ == "__main__":
    train_and_evaluate()
