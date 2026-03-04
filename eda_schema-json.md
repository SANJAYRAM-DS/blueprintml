Schema Name: AutoEDAResult
Version: v1
Purpose: Standardized output of the AutoEDA Engine

This JSON schema defines the structure of EDA outputs used by:

Visualization engine

Pipeline generator

Policy engine

LLM reasoning engine

1 Root Structure
{
  "dataset_profile": {},
  "target_profile": {},
  "columns": [],
  "global_statistics": {},
  "correlations": {},
  "outliers": {},
  "missing_analysis": {},
  "data_quality_flags": [],
  "leakage_risk": {},
  "pii_detection": {},
  "temporal_analysis": {},
  "eda_visual_candidates": [],
  "feature_hints": [],
  "system_warnings": []
}


Each section is explained below.

2 Dataset Profile

Basic dataset metadata.

"dataset_profile": {
  "dataset_id": "ds_telecom_churn",
  "rows": 10000,
  "columns": 15,
  "memory_mb": 12.4,
  "file_format": "csv",
  "ingestion_time": "2026-03-04T12:30:00",
  "sampling_applied": false
}


Purpose:

Allows system to decide:

scalable algorithms

memory strategy

training feasibility

3 Target Profile

Defines ML problem characteristics.

"target_profile": {
  "target_column": "churn",
  "task_type": "classification",
  "class_distribution": {
    "0": 8240,
    "1": 1760
  },
  "class_ratio": 0.176,
  "imbalance_severity": "moderate"
}


Used for:

imbalance handling

metric selection

sampling strategy

4 Column Profiles

Each column receives a full statistical profile.

Example:

{
  "name": "monthly_charges",
  "data_type": "float",
  "semantic_type": "numeric",

  "missing_ratio": 0.02,
  "unique_ratio": 0.89,

  "summary": {
    "mean": 70.5,
    "median": 68.2,
    "std": 32.4,
    "min": 10.0,
    "max": 200.0,
    "skewness": 2.3,
    "kurtosis": 4.1
  },

  "outlier_ratio": 0.021,

  "suggested_transformations": [
    "log_transform",
    "standard_scaler"
  ]
}


Categorical example:

{
 "name": "city",
 "data_type": "string",
 "semantic_type": "categorical",

 "missing_ratio": 0.01,
 "unique_count": 350,
 "unique_ratio": 0.035,

 "top_categories": [
   {"value": "New York", "count": 200},
   {"value": "Chicago", "count": 180}
 ],

 "cardinality_level": "high",

 "suggested_encoding": [
   "target_encoding"
 ]
}

5 Global Statistics

Global dataset signals.

"global_statistics": {

 "numeric_columns": 7,
 "categorical_columns": 6,
 "datetime_columns": 1,
 "text_columns": 1,

 "total_missing_ratio": 0.013,

 "duplicate_rows_ratio": 0.01
}


Used for:

pipeline complexity decisions

memory planning

6 Correlation Analysis
"correlations": {

 "method": "pearson",

 "high_correlations": [

  {
    "feature_1": "tenure",
    "feature_2": "contract_length",
    "correlation": 0.91
  }

 ],

 "feature_target_correlations": [

  {
    "feature": "tenure",
    "correlation": -0.42
  }

 ]
}


Used for:

feature selection

leakage detection

7 Outlier Analysis
"outliers": {

 "method": "iqr",

 "features": [

   {
     "feature": "monthly_charges",
     "outlier_ratio": 0.025
   }

 ]

}


Used to recommend:

winsorization
clipping
log transforms

8 Missing Data Analysis
"missing_analysis": {

 "missing_columns": [

   {
     "column": "charges",
     "missing_ratio": 0.02,
     "recommended_strategy": "median_imputation"
   }

 ],

 "co_missing_patterns": [

   {
     "columns": ["charges","tenure"],
     "co_missing_ratio": 0.005
   }

 ]
}


Used to generate data cleaning decisions.

9 Data Quality Flags
"data_quality_flags": [

 "high_cardinality_feature",
 "skewed_distribution",
 "class_imbalance_detected"

]


These are used by the Policy Engine.

10 Leakage Risk Detection
"leakage_risk": {

 "risk_score": 0.21,

 "suspected_features": [

   {
     "feature": "account_close_date",
     "reason": "timestamp occurs after churn event"
   }

 ]
}


If risk_score > threshold → pipeline must block deployment.

11 PII Detection
"pii_detection": {

 "detected_columns": [

   {
     "column": "customer_email",
     "type": "email"
   }

 ]
}


Used to:

mask data

avoid LLM exposure

12 Temporal Analysis
"temporal_analysis": {

 "time_column_detected": true,

 "time_column": "signup_date",

 "seasonality_detected": false,

 "recommended_split": "time_series_split"
}


Prevents data leakage via random split.

13 Visualization Candidates

These drive the EDA dashboard.

"eda_visual_candidates": [

 {
   "chart_type": "histogram",
   "column": "monthly_charges",
   "reason": "distribution_skewed"
 },

 {
   "chart_type": "bar_chart",
   "column": "contract_type",
   "reason": "categorical_distribution"
 }

]


The LLM uses this to generate dashboard layout.

14 Feature Hints

Auto-suggested feature engineering.

"feature_hints": [

 {
   "suggested_feature": "charges_per_tenure",
   "formula": "monthly_charges / tenure"
 },

 {
   "suggested_feature": "tenure_group",
   "method": "binning"
 }

]


Used by Pipeline Generator.

15 System Warnings
"system_warnings": [

 "dataset_small_for_deep_learning",
 "high_cardinality_feature_detected"

]


Used by:

Policy engine

Pipeline generator

16 Example Output (Churn Dataset)

Example EDA summary:

rows = 10000
columns = 15

target imbalance = 17.6%

skewed features:
monthly_charges

high cardinality:
city (350 categories)

missing values:
charges (2%)

correlations:
tenure vs contract_length = 0.91

leakage risk:
account_close_date

pii:
customer_email

17 Why This Schema Is Powerful

This schema allows the system to automatically decide:

Signal	Pipeline Decision
skewness	log transform
missing ratio	imputation
high cardinality	target encoding
imbalance	SMOTE/class weights
timestamp	time split
correlation	feature drop