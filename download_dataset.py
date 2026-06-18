import urllib.request
import pandas as pd
import os

url = "https://raw.githubusercontent.com/sharmaroshan/Churn-Modelling-Dataset/master/Churn_Modelling.csv"
output_file = "Churn_Modelling.csv"

print(f"Downloading from {url}...")
try:
    urllib.request.urlretrieve(url, output_file)
    print("Download completed!")
    
    # Load and check
    df = pd.read_csv(output_file)
    print("Dataset shape:", df.shape)
    print("Dataset columns:", df.columns.tolist())
    print("\nFirst 5 rows:")
    print(df.head())
    
    # Check if expected columns exist
    expected_cols = [
        "CreditScore", "Geography", "Gender", "Age", "Tenure", 
        "Balance", "NumOfProducts", "HasCrCard", "IsActiveMember", 
        "EstimatedSalary", "Exited"
    ]
    missing = [c for c in expected_cols if c not in df.columns]
    if missing:
        print(f"WARNING: Missing columns: {missing}")
    else:
        print("All expected columns are present!")
        
except Exception as e:
    print("Error:", e)
