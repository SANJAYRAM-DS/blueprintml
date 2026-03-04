"""
Generate a synthetic test dataset for validating the pipeline blueprint generator.
This creates a realistic churn-like dataset with various data characteristics.
"""

import pandas as pd
import numpy as np

np.random.seed(42)
n = 5000

# Generate features
data = {
    "customer_id": [f"CUST_{i:06d}" for i in range(n)],
    "tenure": np.random.exponential(24, n).clip(1, 72).astype(int),
    "monthly_charges": np.random.lognormal(4, 0.5, n).clip(10, 200),
    "total_charges": None,  # will compute
    "contract_type": np.random.choice(
        ["Month-to-month", "One year", "Two year"], n, p=[0.5, 0.25, 0.25]
    ),
    "internet_service": np.random.choice(
        ["DSL", "Fiber optic", "No"], n, p=[0.35, 0.45, 0.2]
    ),
    "payment_method": np.random.choice(
        ["Electronic check", "Mailed check", "Bank transfer", "Credit card"],
        n, p=[0.35, 0.2, 0.25, 0.2]
    ),
    "online_security": np.random.choice(["Yes", "No", "No internet service"], n, p=[0.3, 0.5, 0.2]),
    "tech_support": np.random.choice(["Yes", "No", "No internet service"], n, p=[0.3, 0.5, 0.2]),
    "gender": np.random.choice(["Male", "Female"], n),
    "senior_citizen": np.random.choice([0, 1], n, p=[0.84, 0.16]),
    "partner": np.random.choice(["Yes", "No"], n, p=[0.48, 0.52]),
    "dependents": np.random.choice(["Yes", "No"], n, p=[0.3, 0.7]),
    "customer_email": [f"user{i}@email.com" for i in range(n)],
    "signup_date": pd.date_range("2020-01-01", periods=n, freq="3h").strftime("%Y-%m-%d"),
}

df = pd.DataFrame(data)

# Compute total charges
df["total_charges"] = df["tenure"] * df["monthly_charges"] * (0.9 + np.random.random(n) * 0.2)

# Generate churn target (correlated with tenure and contract)
churn_prob = (
    0.3
    - 0.004 * df["tenure"]
    + 0.15 * (df["contract_type"] == "Month-to-month").astype(int)
    + 0.1 * (df["internet_service"] == "Fiber optic").astype(int)
    + np.random.normal(0, 0.05, n)
).clip(0.05, 0.95)

df["churn"] = (np.random.random(n) < churn_prob).astype(int)

# Introduce some missing values
mask_charges = np.random.random(n) < 0.03
df.loc[mask_charges, "monthly_charges"] = np.nan

mask_tenure = np.random.random(n) < 0.01
df.loc[mask_tenure, "tenure"] = np.nan

mask_total = np.random.random(n) < 0.02
df.loc[mask_total, "total_charges"] = np.nan

# Save
df.to_csv("e:/aeda/test_data/churn_dataset.csv", index=False)
print(f"Generated dataset: {len(df)} rows × {len(df.columns)} columns")
print(f"Churn distribution:\n{df['churn'].value_counts()}")
print(f"Missing values:\n{df.isna().sum()[df.isna().sum() > 0]}")
