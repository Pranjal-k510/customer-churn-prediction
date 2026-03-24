import pandas as pd
from sklearn.linear_model import LogisticRegression
import pickle
import os

data = pd.read_csv('data/WA_Fn-UseC_-Telco-Customer-Churn.csv')

# Clean data
data['TotalCharges'] = pd.to_numeric(data['TotalCharges'], errors='coerce')
data = data.dropna()

# ✅ ONLY 3 FEATURES (IMPORTANT)
X = data[['tenure', 'MonthlyCharges', 'TotalCharges']]
y = data['Churn'].map({'Yes': 1, 'No': 0})

model = LogisticRegression()
model.fit(X, y)

os.makedirs('model', exist_ok=True)
pickle.dump(model, open('model/model.pkl', 'wb'))

print("Model trained successfully")