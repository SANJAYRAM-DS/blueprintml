"""
Retraining Policy Module

Generates retraining configuration embedded in the pipeline blueprint
following retraining_policy.md.
"""

from ..schemas.validator import load_retraining_config


def generate_retraining_config(
    eda_json: dict,
    governance_rules: dict,
) -> dict:
    """
    Generate retraining configuration following retraining_policy.md.
    
    Returns:
        Retraining configuration dictionary.
    """
    retrain_config = load_retraining_config()
    drift_tolerance = governance_rules.get("drift_tolerance", {})
    
    # Build triggers
    triggers = []
    
    # Drift trigger
    psi_threshold = drift_tolerance.get("psi_threshold", 0.25)
    triggers.append({
        "type": "drift",
        "condition": f"PSI > {psi_threshold}",
        "threshold": psi_threshold,
    })
    
    # Performance drop trigger
    metric_policy = governance_rules.get("metric_priority", {})
    task_type = eda_json.get("target_profile", {}).get("task_type", "classification")
    
    if task_type == "classification":
        metric = metric_policy.get("classification", {}).get("primary_metric", "recall")
    else:
        metric = metric_policy.get("regression", {}).get("primary_metric", "rmse")
    
    triggers.append({
        "type": "performance_drop",
        "condition": f"{metric} drops > 10%",
        "threshold": 0.1,
    })
    
    # New data volume trigger
    for t in retrain_config.get("triggers", []):
        if t.get("type") == "new_data_volume":
            triggers.append({
                "type": "new_data_volume",
                "condition": f"New rows > {t.get('rows', 5000)}",
                "threshold": t.get("rows", 5000),
            })
            break
    
    return {
        "triggers": triggers,
        "retrain_mode": retrain_config.get("retrain_mode", "guided"),
        "approval_required": retrain_config.get("approval_required", True),
        "schedule_days": retrain_config.get("schedule_days", 30),
    }
