"""
Monitoring Configuration Module

Generates monitoring configuration for the pipeline blueprint
following monitoring_spec.md.
"""

from ..schemas.validator import load_monitoring_config


def generate_monitoring_config(
    eda_json: dict,
    governance_rules: dict,
) -> dict:
    """
    Generate monitoring configuration following monitoring_spec.md.
    
    Returns:
        Monitoring specification dictionary.
    """
    monitoring_config = load_monitoring_config()
    layers = monitoring_config.get("monitoring_layers", {})
    drift_tolerance = governance_rules.get("drift_tolerance", {})
    
    # Input drift configuration
    input_drift = layers.get("input_drift", {})
    psi_threshold = drift_tolerance.get("psi_threshold", input_drift.get("threshold", 0.2))
    
    # Features to monitor — use numeric features from EDA
    numeric_features = [
        col["name"]
        for col in eda_json.get("columns", [])
        if col.get("semantic_type") == "numeric"
        and col["name"] != eda_json.get("target_profile", {}).get("target_column")
    ]
    
    # Prediction drift configuration
    pred_drift = layers.get("prediction_drift", {})
    ks_threshold = drift_tolerance.get(
        "ks_pvalue_threshold", pred_drift.get("threshold", 0.05)
    )
    
    # Performance monitoring
    performance = layers.get("performance", {})
    
    # Evaluation metric from governance
    metric_policy = governance_rules.get("metric_priority", {})
    target_profile = eda_json.get("target_profile", {})
    task_type = target_profile.get("task_type", "classification")
    
    if task_type == "classification":
        perf_metric = metric_policy.get("classification", {}).get("primary_metric", "recall")
    else:
        perf_metric = metric_policy.get("regression", {}).get("primary_metric", "rmse")
    
    return {
        "input_drift": {
            "method": input_drift.get("method", "PSI"),
            "threshold": psi_threshold,
            "features_monitored": numeric_features[:20],
        },
        "prediction_drift": {
            "method": pred_drift.get("method", "KS"),
            "threshold": ks_threshold,
        },
        "performance": {
            "metric": perf_metric,
            "drop_threshold": performance.get("drop_threshold", 0.1),
        },
        "frequency": monitoring_config.get("monitoring_frequency", "daily"),
    }
