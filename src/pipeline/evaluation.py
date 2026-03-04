"""
Evaluation Strategy Module

Determines evaluation metrics and cross-validation strategy
based on problem type and governance constraints.
"""


def generate_evaluation_strategy(eda_json: dict, governance_rules: dict) -> dict:
    """
    Generate evaluation strategy based on EDA and governance rules.
    
    Returns:
        Evaluation strategy dictionary for the pipeline blueprint.
    """
    target = eda_json.get("target_profile", {})
    task_type = target.get("task_type", "classification")
    imbalance = target.get("imbalance_severity", "none")
    rows = eda_json.get("dataset_profile", {}).get("rows", 1000)
    temporal = eda_json.get("temporal_analysis", {})
    
    # Cross-validation folds
    if rows < 500:
        cv_folds = 3
    elif rows < 5000:
        cv_folds = 5
    else:
        cv_folds = 10
    
    # Stratified for classification
    stratified = task_type == "classification"
    
    # Use time-series split if temporal data detected
    if temporal.get("time_column_detected") and temporal.get("recommended_split") == "time_series_split":
        stratified = False  # time-series split overrides stratified
    
    # Metric selection based on governance rules
    metric_policy = governance_rules.get("metric_priority", {})
    
    if task_type == "classification":
        policy = metric_policy.get("classification", {})
        primary = policy.get("primary_metric", "recall")
        
        secondary = ["f1_score", "precision", "auc_roc", "accuracy"]
        # Remove primary from secondary if present
        secondary = [m for m in secondary if m != primary]
    else:
        policy = metric_policy.get("regression", {})
        primary = policy.get("primary_metric", "rmse")
        secondary = ["r2", "mae", "mape"]
        secondary = [m for m in secondary if m != primary]
    
    return {
        "cross_validation": cv_folds,
        "stratified": stratified,
        "primary_metric": primary,
        "secondary_metrics": secondary,
        "stability_check": True,
    }
