# ML Pipeline Design Reasoning

**Pipeline ID:** `pipeline_d3e53db9`
**Generated:** 2026-03-04 05:14:51 UTC
**Problem Type:** classification
**Target Column:** `churn`

---

This document explains every design decision made by the ML Pipeline Blueprint Generator. It is intended for ML engineers and reviewers to audit and understand the automated pipeline design.

## 1. Dataset Overview

- **Rows:** 5,000
- **Columns:** 16
- **Memory:** 3.19 MB
- **Format:** csv
- **Sampling Applied:** False

### Target Variable
- **Column:** `churn`
- **Task Type:** classification
- **Class Distribution:** {'0': 3392, '1': 1608}
- **Minority Class Ratio:** 0.3216
- **Imbalance Severity:** mild

### Feature Types
- Numeric: 3
- Categorical: 11
- Datetime: 1
- Text: 0

## 2. Data Quality Assessment

### Overall Quality
- **Total Missing Ratio:** 0.38%
- **Duplicate Row Ratio:** 0.00%

### Quality Flags
- 🚩 high_cardinality_feature_detected
- 🚩 high_cardinality_customer_id
- 🚩 high_cardinality_customer_email
- 🚩 high_cardinality_signup_date
- 🚩 skewed_distribution

### Missing Value Details
| Column | Missing Ratio | Strategy |
|--------|--------------|----------|
| `monthly_charges` | 2.82% | mean_imputation |
| `total_charges` | 2.12% | median_imputation |
| `tenure` | 1.12% | mean_imputation |

### Leakage Risk
- **Risk Score:** 0.30
- ⚠️ `customer_id`: Detected as identifier column (high unique ratio, ID keyword in name)

### PII Detection
- 🔒 `customer_email` → email

## 3. Feature Engineering Decisions

### Blocked Features
The following features are **excluded** from the pipeline:
- `customer_email` — PII_GUARD: Column 'customer_email' (email) must be excluded
- `customer_id` — ID_GUARD: Column 'customer_id' is an identifier — excluded from features

### Missing Value Handling
**Purpose:** Handle missing values using appropriate strategies

**Components:**
- median_imputation
- mean_imputation

**Reasoning:** Missing value strategies: monthly_charges (2.8% missing → mean_imputation); total_charges (2.1% missing → median_imputation); tenure (1.1% missing → mean_imputation)

**Confidence:** 0.95

### Feature Encoding
**Purpose:** Encode categorical features for model consumption

**Components:**
- one_hot_encoding

**Reasoning:** Encoding decisions: contract_type (low cardinality → one_hot_encoding); internet_service (low cardinality → one_hot_encoding); payment_method (low cardinality → one_hot_encoding); online_security (low cardinality → one_hot_encoding); tech_support (low cardinality → one_hot_encoding); gender (low cardinality → one_hot_encoding); senior_citizen (low cardinality → one_hot_encoding); partner (low cardinality → one_hot_encoding)

**Confidence:** 0.9

### Feature Scaling
**Purpose:** Scale numeric features for model stability

**Components:**
- clip_outliers
- log_transform
- standard_scaler
- winsorize

**Reasoning:** Highly skewed features (total_charges) → log_transform; Normal features → standard_scaler

**Confidence:** 0.92

### Outlier Treatment
**Purpose:** Handle outliers to reduce noise

**Components:**
- winsorize_total_charges
- clip_monthly_charges

**Reasoning:** Outliers detected in numeric features via IQR method. Applying appropriate treatment to reduce noise.

**Confidence:** 0.85

### Imbalance Handling
**Purpose:** Handle class imbalance for fair model training

**Components:**
- stratified_sampling

**Reasoning:** Mild class imbalance detected (minority ratio: 32.2%). Stratified sampling sufficient.

**Confidence:** 0.88

### Suggested Feature Engineering
| Feature | Formula/Method |
|---------|---------------|
| `tenure_per_monthly_charges` | tenure / monthly_charges |
| `tenure_per_total_charges` | tenure / total_charges |
| `monthly_charges_per_total_charges` | monthly_charges / total_charges |
| `signup_date_year` | extract year from signup_date |
| `signup_date_month` | extract month from signup_date |
| `signup_date_dayofweek` | extract day of week from signup_date |
| `total_charges_binned` | quantile binning of total_charges |
| `contract_type_x_internet_service` | concat(contract_type, internet_service) |
| `contract_type_x_payment_method` | concat(contract_type, payment_method) |
| `internet_service_x_payment_method` | concat(internet_service, payment_method) |

## 4. Imbalance Handling Strategy

**Imbalance Severity:** mild
**Minority Class Ratio:** 32.2%

**Strategy:** Stratified sampling

**Reasoning:** Mild imbalance. Stratified CV splits ensure each fold maintains the original class distribution.

## 5. Model Selection Rationale

**5 candidate models** selected based on:
- Dataset size and complexity
- Feature type distribution
- Class imbalance severity
- Governance complexity constraints

| Rank | Model | Reasoning |
|------|-------|-----------|
| 1 | **logistic_regression** | Strong interpretable baseline for classification. Works well with linear relationships. |
| 2 | **random_forest** | Handles nonlinear relationships and mixed feature types well. Effective with categorical-heavy datasets. |
| 3 | **xgboost** | State-of-the-art for tabular data. Handles imbalance and nonlinearity effectively. |
| 4 | **lightgbm** | Fast gradient boosting with native categorical support. Efficient for medium-to-large datasets. |
| 5 | **svm** | Effective for small-to-medium datasets with clear margins. |

### Hyperparameter Tuning

**logistic_regression** — grid_search
- `C`: [0.01, 0.1, 1.0, 10.0]
- `penalty`: ['l1', 'l2']
- `solver`: ['liblinear', 'saga']

**random_forest** — random_search
- `n_estimators`: [100, 200, 500]
- `max_depth`: [6, 8, 10]
- `min_samples_split`: [2, 5, 10]
- `min_samples_leaf`: [1, 2, 4]

**xgboost** — random_search
- `n_estimators`: [100, 200, 500]
- `max_depth`: [4, 6, 8]
- `learning_rate`: [0.01, 0.05, 0.1]
- `subsample`: [0.7, 0.8, 0.9]
- `colsample_bytree`: [0.7, 0.8, 0.9]

## 6. Evaluation Strategy

- **Cross-Validation Folds:** 10
- **Stratified:** False
- **Primary Metric:** `recall`
- **Secondary Metrics:** ['f1_score', 'precision', 'auc_roc', 'accuracy']
- **Stability Check:** True

### Metric Selection Reasoning
`recall` selected as primary metric per governance policy. For classification tasks, minimizing false negatives is typically more critical than minimizing false positives.

## 7. Monitoring Strategy

Monitoring is configured following `monitoring_spec.md` to prevent silent model failure in production.

### Input Data Drift
- **Method:** PSI
- **Threshold:** 0.2
- **Features Monitored:** `tenure`, `monthly_charges`, `total_charges`

### Prediction Drift
- **Method:** KS
- **Threshold:** 0.05

### Performance Monitoring
- **Metric:** `recall`
- **Drop Threshold:** 0.1

**Frequency:** daily

## 8. Drift Detection Strategy

Drift detection ensures the model remains relevant as data evolves.

| PSI Range | Interpretation |
|-----------|----------------|
| < 0.1 | Stable — No action needed |
| 0.1 - 0.2 | Moderate drift — Monitor closely |
| > 0.2 | Severe drift — Trigger retraining |

## 9. Retraining Policy

Retraining is configured following `retraining_policy.md` to maintain model relevance.

- **Mode:** guided
- **Approval Required:** True
- **Scheduled Interval:** 30 days

### Trigger Conditions
| Type | Condition | Threshold |
|------|-----------|-----------|
| drift | PSI > 0.2 | 0.2 |
| performance_drop | recall drops > 10% | 0.1 |
| new_data_volume | New rows > 5000 | 5000 |

## 10. Governance Compliance

- **Policy Version:** 1.0
- **Leakage Check:** ✅ Passed
- **Safety Rules:** ✅ Passed

### Blocked Features (2)
- `customer_email`
- `customer_id`

### Applied Constraints
- PII_GUARD: Column 'customer_email' (email) must be excluded
- ID_GUARD: Column 'customer_id' is an identifier — excluded from features
- COMPLEXITY: Dataset has 5000 rows (< 50000). Deep/neural models not recommended.
- COMPLEXITY: Maximum tree depth capped at 12
- DEPLOYMENT: Maximum inference latency = 100ms
- DEPLOYMENT: Model card is required for production deployment

## 11. Pipeline Quality Score

**Overall Score: 100.0%**

| Category | Score | Weight |
|----------|-------|--------|
| Data Validation | 100.0% | 15% |
| Feature Engineering | 100.0% | 20% |
| Model Selection | 100.0% | 20% |
| Monitoring Design | 100.0% | 20% |
| Governance Compliance | 100.0% | 25% |

---

*This reasoning document was auto-generated by the ML Pipeline Blueprint Generator. All decisions are traceable to EDA results, governance rules, and specification files.*