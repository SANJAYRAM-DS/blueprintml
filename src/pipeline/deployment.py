"""
Deployment Configuration Module

Generates deployment configuration for the pipeline blueprint
based on governance deployment rules.
"""


def generate_deployment_config(
    eda_json: dict,
    governance_rules: dict,
) -> dict:
    """
    Generate deployment configuration.
    
    Returns:
        Deployment specification dictionary.
    """
    deployment_rules = governance_rules.get("deployment_rules", {})
    promotion_rules = governance_rules.get("promotion_rules", {})
    
    max_latency = deployment_rules.get("max_latency_ms", 100)
    require_card = deployment_rules.get("require_model_card", True)
    
    rows = eda_json.get("dataset_profile", {}).get("rows", 0)
    
    # Determine serving type
    if rows > 100000:
        serving_type = "batch_and_realtime"
    elif rows > 10000:
        serving_type = "realtime_api"
    else:
        serving_type = "realtime_api"
    
    return {
        "serving_type": serving_type,
        "latency_target_ms": max_latency,
        "containerized": True,
        "require_model_card": require_card,
        "promotion_rules": {
            "min_metric_improvement": promotion_rules.get("min_metric_improvement", 0.02),
            "max_cv_variance": promotion_rules.get("max_cv_variance", 0.05),
        },
    }
