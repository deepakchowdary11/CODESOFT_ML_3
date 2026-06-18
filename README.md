# RetentionIQ - Customer Retention Analytics for Modern Banking

RetentionIQ is a high-performance customer intelligence and churn prediction platform built around the authentic **Bank Customer Churn Dataset**. It features a modern, business-oriented dashboard styled after Salesforce and HubSpot, enabling risk managers to explore customer files, view deep visual analytics, and predict individual churn risk on-the-fly using serialized machine learning classifiers.

---

## 🌟 Key Features

1. **Executive Overview**: High-level corporate KPI cards summarizing total customer count, average account balances, average credit scores, active ratios, and overall churn rates directly from the database.
2. **Customer Explorer**: A fully paginated, searchable CRM customer registry allowing managers to filter accounts by geography, gender, age bracket, and model-derived risk categories.
3. **Churn Analytics**: Dynamic and interactive Plotly.js charts showcasing churn distributions and relationships with geography, age groups, products, gender, and membership status.
4. **Risk Prediction Center**: An interactive manual entry portal back-ended by the Gradient Boosting model. Input customer attributes to get instant risk probability estimates, model confidence levels, engineered segments, and customized retention recommendations.
5. **Business Insights**: Dynamic, data-backed findings computed straight from the database to highlight significant churn risks.
6. **Model Performance Center**: Complete model comparison report comparing Accuracy, Precision, Recall, F1-Score, and ROC-AUC for Logistic Regression, Random Forest, Gradient Boosting, and XGBoost, alongside interactive ROC curves and confusion matrices.

---

## 🛠️ Machine Learning Pipeline

- **Data Cleaning**: Checks for null values, drops duplicate indices, and excludes raw database identifiers (`RowNumber`, `CustomerId`, `Surname`) from feature matrices to prevent model overfitting.
- **Feature Engineering**:
  - `AgeGroup` (e.g. `<30`, `30-40`, `40-50`, `50-60`, `60+`)
  - `BalanceCategory` (e.g. zero balance, low, medium, high)
  - `CustomerValueSegment` (evaluating deposit levels against product stickiness)
  - `ActivityLevel` (active vs inactive membership status)
- **Model Training**: Evaluates standard and tree-based classifiers (Logistic Regression, Random Forest, Gradient Boosting, XGBoost) using Stratified 5-Fold metrics to handle the target's class imbalance (~20% churn).
- **Best Model loaded**: **Gradient Boosting Classifier** (Accuracy: **87.25%**, F1-Score: **61.07%**, ROC AUC: **86.84%**).

---

## 📂 Repository Structure

- `app.py`: Flask backend serving the dashboard pages and REST API routes, with pre-computed churn risk levels loaded in-memory.
- `train_models.py`: Machine learning training script that runs preprocessing, engineers features, trains models, evaluates metrics, and serializes the best model.
- `download_dataset.py`: Automation script to fetch the authentic `Churn_Modelling.csv` file from public raw repositories.
- `best_model.pkl`: Serialized Python dictionary containing the best-performing Gradient Boosting model, fitted StandardScaler, fitted OneHotEncoder, and model feature lists.
- `model_metrics.json`: Detailed performance metrics, ROC coordinates, and confusion matrices for all evaluated models.
- `templates/index.html`: Dashboard single-page HTML layout containing navigation sidebars and tab content panels.
- `static/css/styles.css`: Vanilla CSS stylesheet containing the Salesforce/HubSpot color schemes, KPI layouts, form fields, and table styles.
- `static/js/main.js`: Main client-side script for page routing, API fetch integrations, Plotly.js charts, and predictor form synchronization.

---

## 🚀 Getting Started

### Prerequisites

Ensure you have Python 3.10+ installed along with the required libraries:

```bash
pip install pandas numpy scikit-learn xgboost flask plotly
```

### Running the Application

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/deepakchowdary11/CODESOFT_ML_3.git
   cd CODESOFT_ML_3
   ```

2. **Start the Flask Server**:
   ```bash
   python app.py
   ```

3. **Open in Web Browser**:
   Navigate to [http://localhost:5000](http://localhost:5000) to inspect the live dashboard.
