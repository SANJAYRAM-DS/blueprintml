# ML Pipeline Design Reasoning

**Pipeline ID:** `pipeline_8fa679bf`
**Generated:** 2026-03-04 05:35:33 UTC
**Problem Type:** classification
**Target Column:** `Churn`

---

This document explains every design decision made by the ML Pipeline Blueprint Generator. It is intended for ML engineers and reviewers to audit and understand the automated pipeline design.

## 1. Dataset Overview

- **Rows:** 7,043
- **Columns:** 21
- **Memory:** 6.82 MB
- **Format:** csv
- **Sampling Applied:** False

### Target Variable
- **Column:** `Churn`
- **Task Type:** classification
- **Class Distribution:** {'No': 5174, 'Yes': 1869}
- **Minority Class Ratio:** 0.2654
- **Imbalance Severity:** mild

### Feature Types
- Numeric: 2
- Categorical: 19
- Datetime: 0
- Text: 0

## 2. Data Quality Assessment

### Overall Quality
- **Total Missing Ratio:** 0.00%
- **Duplicate Row Ratio:** 0.00%

### Quality Flags
- 🚩 high_cardinality_feature_detected
- 🚩 high_cardinality_customerID
- 🚩 high_cardinality_TotalCharges

### PII Detection
- 🔒 `PhoneService` → phone

## 3. Feature Engineering Decisions

### Blocked Features
The following features are **excluded** from the pipeline:
- `PhoneService` — PII_GUARD: Column 'PhoneService' (phone) must be excluded

### Feature Encoding
**Purpose:** Encode categorical features for model consumption

**Components:**
- frequency_encoding
- one_hot_encoding
- target_encoding

**Reasoning:** Encoding decisions: customerID (high cardinality → target_encoding); gender (low cardinality → one_hot_encoding); SeniorCitizen (low cardinality → one_hot_encoding); Partner (low cardinality → one_hot_encoding); Dependents (low cardinality → one_hot_encoding); MultipleLines (low cardinality → one_hot_encoding); InternetService (low cardinality → one_hot_encoding); OnlineSecurity (low cardinality → one_hot_encoding)

**Confidence:** 0.9

### Feature Scaling
**Purpose:** Scale numeric features for model stability

**Components:**
- standard_scaler

**Reasoning:** Normal features → standard_scaler

**Confidence:** 0.92

### Imbalance Handling
**Purpose:** Handle class imbalance for fair model training

**Components:**
- stratified_sampling

**Reasoning:** Mild class imbalance detected (minority ratio: 26.5%). Stratified sampling sufficient.

**Confidence:** 0.88

### Suggested Feature Engineering
| Feature | Formula/Method |
|---------|---------------|
| `tenure_per_MonthlyCharges` | tenure / MonthlyCharges |
| `customerID_x_gender` | concat(customerID, gender) |
| `customerID_x_SeniorCitizen` | concat(customerID, SeniorCitizen) |
| `gender_x_SeniorCitizen` | concat(gender, SeniorCitizen) |

## 4. Imbalance Handling Strategy

**Imbalance Severity:** mild
**Minority Class Ratio:** 26.5%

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
- **Stratified:** True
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
- **Features Monitored:** `tenure`, `MonthlyCharges`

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

### Blocked Features (1)
- `PhoneService`

### Applied Constraints
- PII_GUARD: Column 'PhoneService' (phone) must be excluded
- COMPLEXITY: Dataset has 7043 rows (< 50000). Deep/neural models not recommended.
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