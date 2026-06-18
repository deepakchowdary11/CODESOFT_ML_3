import os
import pickle
import json
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request, render_template

app = Flask(__name__)

# Constants
DATA_FILE = "Churn_Modelling.csv"
MODEL_FILE = "best_model.pkl"
METRICS_FILE = "model_metrics.json"

# Global states
df_original = None
df_processed = None
best_model_data = None
model_metrics = None

def get_age_group(age):
    if age < 30: return "<30"
    elif age < 40: return "30-40"
    elif age < 50: return "40-50"
    elif age < 60: return "50-60"
    else: return "60+"

def get_balance_category(balance):
    if balance == 0: return "Zero Balance"
    elif balance <= 50000: return "Low (<50k)"
    elif balance <= 100000: return "Medium (50k-100k)"
    elif balance <= 150000: return "High (100k-150k)"
    else: return "Very High (>150k)"

def get_value_segment(row):
    balance = row['Balance']
    products = row['NumOfProducts']
    if balance > 120000 and products >= 2:
        return "High Value"
    elif balance == 0 and products == 1:
        return "Low Value"
    else:
        return "Medium Value"

def clean_feature_names(cols):
    clean_cols = []
    for col in cols:
        new_col = str(col).replace("<", "less_than_").replace(">", "greater_than_").replace("[", "").replace("]", "").replace("(", "").replace(")", "").replace(" ", "_").replace("+", "_plus").replace("-", "_to_")
        clean_cols.append(new_col)
    return clean_cols

def load_resources():
    global df_original, df_processed, best_model_data, model_metrics
    
    # 1. Load dataset
    if os.path.exists(DATA_FILE):
        print("Loading dataset in Flask app...")
        df_original = pd.read_csv(DATA_FILE)
        
        # Apply same feature engineering
        df_original['AgeGroup'] = df_original['Age'].apply(get_age_group)
        df_original['BalanceCategory'] = df_original['Balance'].apply(get_balance_category)
        df_original['CustomerValueSegment'] = df_original.apply(get_value_segment, axis=1)
        df_original['ActivityLevel'] = df_original['IsActiveMember'].apply(lambda x: "Active" if x == 1 else "Inactive")
    else:
        print(f"Error: {DATA_FILE} not found.")
        
    # 2. Load model
    if os.path.exists(MODEL_FILE):
        print("Loading serialized model...")
        with open(MODEL_FILE, "rb") as f:
            best_model_data = pickle.load(f)
    else:
        print(f"Error: {MODEL_FILE} not found.")
        
    # 3. Load metrics
    if os.path.exists(METRICS_FILE):
        print("Loading metrics...")
        with open(METRICS_FILE, "r") as f:
            model_metrics = json.load(f)
    else:
        print(f"Error: {METRICS_FILE} not found.")
        
    # 4. Precompute Churn Probability and Risk Level for all customers in memory
    if df_original is not None and best_model_data is not None:
        print("Precomputing churn risks for customer explorer...")
        try:
            scaler = best_model_data["scaler"]
            encoder = best_model_data["encoder"]
            model = best_model_data["model"]
            num_cols = best_model_data["num_cols"]
            cat_cols = best_model_data["cat_cols"]
            bin_cols = best_model_data["bin_cols"]
            feature_names = best_model_data["feature_names"]
            
            # Prepare feature matrix matching training pipeline
            X_raw = df_original[num_cols + cat_cols + bin_cols]
            
            # Scale numericals
            num_scaled = scaler.transform(X_raw[num_cols])
            num_df = pd.DataFrame(num_scaled, columns=num_cols, index=X_raw.index)
            
            # Encode categoricals
            cat_encoded = encoder.transform(X_raw[cat_cols])
            cat_names = encoder.get_feature_names_out(cat_cols)
            cat_df = pd.DataFrame(cat_encoded, columns=cat_names, index=X_raw.index)
            
            # Combine
            bin_df = X_raw[bin_cols]
            X_transformed = pd.concat([num_df, cat_df, bin_df], axis=1)
            
            # Sanitize columns
            X_transformed.columns = clean_feature_names(X_transformed.columns)
            
            # Align features
            X_transformed = X_transformed.reindex(columns=feature_names, fill_value=0)
            
            # Predict
            probs = model.predict_proba(X_transformed)[:, 1]
            df_original['ChurnProbability'] = probs
            
            def assign_risk_level(prob):
                if prob < 0.20: return "Low"
                elif prob < 0.50: return "Medium"
                else: return "High"
                
            df_original['RiskLevel'] = df_original['ChurnProbability'].apply(assign_risk_level)
            print("Risks successfully precomputed!")
        except Exception as e:
            print("Failed to precompute churn risks:", e)
            # Fallback placeholder predictions to prevent crash
            df_original['ChurnProbability'] = 0.0
            df_original['RiskLevel'] = "Low"

# Load resources at startup
load_resources()

# Routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/overview')
def get_overview():
    if df_original is None:
        return jsonify({"error": "Dataset not loaded"}), 500
        
    total_customers = len(df_original)
    churn_count = int((df_original['Exited'] == 1).sum())
    churn_rate = float(df_original['Exited'].mean() * 100)
    
    active_count = int((df_original['IsActiveMember'] == 1).sum())
    active_percentage = float(df_original['IsActiveMember'].mean() * 100)
    
    avg_credit = float(df_original['CreditScore'].mean())
    avg_balance = float(df_original['Balance'].mean())
    
    return jsonify({
        "total_customers": total_customers,
        "churn_count": churn_count,
        "churn_rate": round(churn_rate, 2),
        "active_count": active_count,
        "active_percentage": round(active_percentage, 2),
        "avg_credit_score": round(avg_credit, 1),
        "avg_balance": round(avg_balance, 2)
    })

@app.route('/api/explore')
def get_explore():
    if df_original is None:
        return jsonify({"error": "Dataset not loaded"}), 500
        
    # Get parameters
    search = request.args.get('search', '').strip().lower()
    geography = request.args.get('geography', '')
    gender = request.args.get('gender', '')
    age_group = request.args.get('age_group', '')
    risk_level = request.args.get('risk_level', '')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    
    # Filter
    filtered_df = df_original.copy()
    
    if search:
        # Search by Surname or CustomerId
        filtered_df = filtered_df[
            filtered_df['Surname'].str.lower().str.contains(search) | 
            filtered_df['CustomerId'].astype(str).str.contains(search)
        ]
        
    if geography:
        filtered_df = filtered_df[filtered_df['Geography'] == geography]
        
    if gender:
        filtered_df = filtered_df[filtered_df['Gender'] == gender]
        
    if age_group:
        filtered_df = filtered_df[filtered_df['AgeGroup'] == age_group]
        
    if risk_level:
        filtered_df = filtered_df[filtered_df['RiskLevel'] == risk_level]
        
    total_customers = len(filtered_df)
    total_pages = int(np.ceil(total_customers / per_page))
    
    # Paginate
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_df = filtered_df.iloc[start_idx:end_idx]
    
    # Prepare results
    customers = []
    for _, row in paginated_df.iterrows():
        customers.append({
            "CustomerId": int(row["CustomerId"]),
            "Surname": row["Surname"],
            "CreditScore": int(row["CreditScore"]),
            "Geography": row["Geography"],
            "Gender": row["Gender"],
            "Age": int(row["Age"]),
            "Tenure": int(row["Tenure"]),
            "Balance": float(row["Balance"]),
            "NumOfProducts": int(row["NumOfProducts"]),
            "HasCrCard": int(row["HasCrCard"]),
            "IsActiveMember": int(row["IsActiveMember"]),
            "EstimatedSalary": float(row["EstimatedSalary"]),
            "Exited": int(row["Exited"]),
            "ChurnProbability": round(float(row["ChurnProbability"]) * 100, 1) if "ChurnProbability" in row else 0.0,
            "RiskLevel": row["RiskLevel"] if "RiskLevel" in row else "Low"
        })
        
    return jsonify({
        "customers": customers,
        "total_customers": total_customers,
        "total_pages": max(total_pages, 1),
        "current_page": page,
        "per_page": per_page
    })

@app.route('/api/analytics')
def get_analytics():
    if df_original is None:
        return jsonify({"error": "Dataset not loaded"}), 500
        
    # 1. Churn Distribution (Pie Chart)
    churn_dist = df_original['Exited'].value_counts().to_dict()
    # Replace keys 0/1 with Retained/Churned
    churn_dist_clean = {
        "Retained": int(churn_dist.get(0, 0)),
        "Churned": int(churn_dist.get(1, 0))
    }
    
    # Helper to calculate churn rate by categorical column
    def get_churn_rate_by_col(col_name):
        grouped = df_original.groupby(col_name)['Exited'].agg(['count', 'sum'])
        grouped['churn_rate'] = (grouped['sum'] / grouped['count']) * 100
        grouped = grouped.round(2)
        return {
            "categories": grouped.index.tolist(),
            "counts": grouped['count'].tolist(),
            "churned": grouped['sum'].tolist(),
            "churn_rates": grouped['churn_rate'].tolist()
        }
        
    # 2. Churn by Geography
    churn_by_geo = get_churn_rate_by_col('Geography')
    
    # 3. Churn by Gender
    churn_by_gender = get_churn_rate_by_col('Gender')
    
    # 4. Churn by Age (Using engineered AgeGroup)
    # Sort categories in logical order
    age_order = ["<30", "30-40", "40-50", "50-60", "60+"]
    grouped_age = df_original.groupby('AgeGroup')['Exited'].agg(['count', 'sum'])
    grouped_age['churn_rate'] = (grouped_age['sum'] / grouped_age['count']) * 100
    grouped_age = grouped_age.reindex(age_order).round(2)
    churn_by_age = {
        "categories": grouped_age.index.tolist(),
        "counts": grouped_age['count'].tolist(),
        "churned": grouped_age['sum'].tolist(),
        "churn_rates": grouped_age['churn_rate'].tolist()
    }
    
    # 5. Churn by Product Count
    churn_by_products = get_churn_rate_by_col('NumOfProducts')
    
    # 6. Churn by Activity Status
    churn_by_activity = get_churn_rate_by_col('ActivityLevel')
    
    return jsonify({
        "churn_distribution": churn_dist_clean,
        "churn_by_geography": churn_by_geo,
        "churn_by_gender": churn_by_gender,
        "churn_by_age": churn_by_age,
        "churn_by_products": churn_by_products,
        "churn_by_activity": churn_by_activity
    })

@app.route('/api/predict', methods=['POST'])
def predict_churn():
    if best_model_data is None:
        return jsonify({"error": "Model not loaded"}), 500
        
    try:
        data = request.json
        
        # Example input structure validation
        required_fields = ["CreditScore", "Age", "Geography", "Gender", "Tenure", "Balance", "NumOfProducts", "HasCrCard", "IsActiveMember", "EstimatedSalary"]
        missing_fields = [f for f in required_fields if f not in data]
        if missing_fields:
            return jsonify({"error": f"Missing parameters: {missing_fields}"}), 400
            
        # Extract features
        credit_score = float(data["CreditScore"])
        age = float(data["Age"])
        geography = str(data["Geography"])
        gender = str(data["Gender"])
        tenure = float(data["Tenure"])
        balance = float(data["Balance"])
        num_of_products = float(data["NumOfProducts"])
        has_cr_card = int(data["HasCrCard"])
        is_active_member = int(data["IsActiveMember"])
        estimated_salary = float(data["EstimatedSalary"])
        
        # Create features dict matching feature engineering rules
        age_group = get_age_group(age)
        balance_category = get_balance_category(balance)
        
        # Customer Value Segment needs a dataframe-like row
        row_dict = {'Balance': balance, 'NumOfProducts': num_of_products}
        value_segment = get_value_segment(row_dict)
        
        # Activity Level
        activity_level = "Active" if is_active_member == 1 else "Inactive"
        
        # Construct raw row
        raw_row = pd.DataFrame([{
            "CreditScore": credit_score,
            "Age": age,
            "Tenure": tenure,
            "Balance": balance,
            "NumOfProducts": num_of_products,
            "EstimatedSalary": estimated_salary,
            "Geography": geography,
            "Gender": gender,
            "AgeGroup": age_group,
            "BalanceCategory": balance_category,
            "CustomerValueSegment": value_segment,
            "HasCrCard": has_cr_card,
            "IsActiveMember": is_active_member
        }])
        
        scaler = best_model_data["scaler"]
        encoder = best_model_data["encoder"]
        model = best_model_data["model"]
        num_cols = best_model_data["num_cols"]
        cat_cols = best_model_data["cat_cols"]
        bin_cols = best_model_data["bin_cols"]
        feature_names = best_model_data["feature_names"]
        
        # Transform numericals
        num_scaled = scaler.transform(raw_row[num_cols])
        num_df = pd.DataFrame(num_scaled, columns=num_cols)
        
        # Transform categoricals
        cat_encoded = encoder.transform(raw_row[cat_cols])
        cat_names = encoder.get_feature_names_out(cat_cols)
        cat_df = pd.DataFrame(cat_encoded, columns=cat_names)
        
        # Combine
        bin_df = raw_row[bin_cols]
        X_transformed = pd.concat([num_df, cat_df, bin_df], axis=1)
        
        # Sanitize columns
        X_transformed.columns = clean_feature_names(X_transformed.columns)
        
        # Align features
        X_transformed = X_transformed.reindex(columns=feature_names, fill_value=0)
        
        # Predict
        probability = float(model.predict_proba(X_transformed)[0, 1])
        prediction = int(model.predict(X_transformed)[0])
        
        # Determine risk level
        if probability < 0.20:
            risk_category = "Low Risk"
        elif probability < 0.50:
            risk_category = "Medium Risk"
        else:
            risk_category = "High Risk"
            
        # Confidence Score
        # If predicted to churn (prob >= 0.5), confidence is probability
        # If predicted to stay (prob < 0.5), confidence is (1 - probability)
        confidence = probability if prediction == 1 else (1.0 - probability)
        
        # Generate recommendations based on attributes
        recommendations = []
        if prediction == 1:
            recommendations.append("High risk customer. Flag for proactive retention outreach.")
            if is_active_member == 0:
                recommendations.append("Offer a personalized engagement promotion or check-in call to reactivate customer.")
            if num_of_products == 1:
                recommendations.append("Cross-sell additional low-barrier products (e.g. free credit card or digital wallet integration) to increase account stickiness.")
            if balance > 100000:
                recommendations.append("High-balance customer at risk. Assign a dedicated account manager and offer preferred savings rates.")
        else:
            recommendations.append("Customer is stable. Continue standard relationship management.")
            if num_of_products == 1:
                recommendations.append("Opportunity to expand relationship by introducing a second product.")
            if is_active_member == 0:
                recommendations.append("Encourage mobile app log-ins or active online banking registration to boost activity.")
                
        return jsonify({
            "churn_probability": round(probability * 100, 2),
            "prediction": prediction,
            "risk_category": risk_category,
            "confidence_score": round(confidence * 100, 2),
            "recommendations": recommendations,
            "engineered_features": {
                "age_group": age_group,
                "balance_category": balance_category,
                "value_segment": value_segment,
                "activity_level": activity_level
            }
        })
        
    except Exception as e:
        return jsonify({"error": f"Prediction failed: {str(e)}"}), 500

@app.route('/api/insights')
def get_insights():
    if df_original is None:
        return jsonify({"error": "Dataset not loaded"}), 500
        
    # Dynamic calculations for insights
    # 1. Churn by Age Threshold (e.g., Age >= 50 vs Age < 30)
    churn_older = df_original[df_original['Age'] >= 50]['Exited'].mean() * 100
    churn_younger = df_original[df_original['Age'] < 30]['Exited'].mean() * 100
    
    # 2. Churn by Activity status
    churn_inactive = df_original[df_original['IsActiveMember'] == 0]['Exited'].mean() * 100
    churn_active = df_original[df_original['IsActiveMember'] == 1]['Exited'].mean() * 100
    
    # 3. Churn by number of products
    churn_one_prod = df_original[df_original['NumOfProducts'] == 1]['Exited'].mean() * 100
    churn_two_prod = df_original[df_original['NumOfProducts'] == 2]['Exited'].mean() * 100
    churn_multi_prod = df_original[df_original['NumOfProducts'] >= 3]['Exited'].mean() * 100
    
    # 4. Churn by Balance Category
    churn_zero_bal = df_original[df_original['Balance'] == 0]['Exited'].mean() * 100
    churn_high_bal = df_original[df_original['Balance'] > 100000]['Exited'].mean() * 100
    
    # 5. Geography Churn Rates
    geo_rates = df_original.groupby('Geography')['Exited'].mean() * 100
    highest_churn_geo = geo_rates.idxmax()
    highest_churn_rate = geo_rates.max()
    
    insights = [
        {
            "title": "Age Segment Risk",
            "observation": f"Older customers show a significantly higher tendency to churn.",
            "details": f"Customers aged 50 and above have a churn rate of {churn_older:.1f}%, which is nearly four times higher than customers under the age of 30 ({churn_younger:.1f}%).",
            "type": "danger"
        },
        {
            "title": "Customer Activity Corellation",
            "observation": "Inactive members are far more likely to leave the bank.",
            "details": f"Inactive members have a churn rate of {churn_inactive:.1f}%, compared to only {churn_active:.1f}% for active members. Inactivity is a leading early indicator of churn.",
            "type": "warning"
        },
        {
            "title": "Product Density Sweet Spot",
            "observation": "Customers with exactly two products are the most loyal, while multi-product customers (3+) exhibit extreme churn.",
            "details": f"Customers holding 2 products have an exceptionally low churn rate of {churn_two_prod:.1f}%. However, those with 1 product churn at {churn_one_prod:.1f}%, and customers with 3 or more products churn at an alarming {churn_multi_prod:.1f}%.",
            "type": "danger"
        },
        {
            "title": "Account Balance Sensitivity",
            "observation": "Customers with higher balances are more likely to churn than zero-balance accounts.",
            "details": f"Zero-balance customers have a churn rate of {churn_zero_bal:.1f}%, while customers with an account balance exceeding $100,000 exhibit a {churn_high_bal:.1f}% churn rate.",
            "type": "info"
        },
        {
            "title": "Geographic Churn Variance",
            "observation": f"Germany represents the highest risk geographic region.",
            "details": f"Customers located in Germany churn at a rate of {geo_rates.get('Germany', 0.0):.1f}%, compared to France ({geo_rates.get('France', 0.0):.1f}%) and Spain ({geo_rates.get('Spain', 0.0):.1f}%).",
            "type": "warning"
        }
    ]
    
    return jsonify(insights)

@app.route('/api/performance')
def get_performance():
    if model_metrics is None:
        return jsonify({"error": "Metrics not loaded"}), 500
    return jsonify(model_metrics)

if __name__ == '__main__':
    # Start dev server on port 5000
    app.run(host='0.0.0.0', port=5000, debug=True)
