"""
Drift Detection Strategy Module

Generates drift detection configuration embedded in the pipeline blueprint.
"""


def generate_drift_config(eda_json: dict, governance_rules: dict) -> dict:
    """
    Generate drift detection strategy.
    
    Returns:
        Drift detection configuration.
    """
    drift_tolerance = governance_rules.get("drift_tolerance", {})
    
    numeric_features = [
        col["name"]
        for col in eda_json.get("columns", [])
        if col.get("semantic_type") == "numeric"
        and col["name"] != eda_json.get("target_profile", {}).get("target_column")
    ]
    
    categorical_features = [
        col["name"]
        for col in eda_json.get("columns", [])
        if col.get("semantic_type") == "categorical"
        and col["name"] != eda_json.get("target_profile", {}).get("target_column")
    ]
    
    return {
        "numeric_drift": {
            "method": "PSI",
            "threshold": drift_tolerance.get("psi_threshold", 0.2),
            "features": numeric_features[:15],
        },
        "categorical_drift": {
            "method": "chi_square",
            "threshold": 0.05,
            "features": categorical_features[:10],
        },
        "prediction_drift": {
            "method": "KS_test",
            "threshold": drift_tolerance.get("ks_pvalue_threshold", 0.05),
        },
        "interpretation": {
            "psi_stable": "< 0.1",
            "psi_moderate": "0.1 - 0.2",
            "psi_severe": "> 0.2",
        },
        "retrain_if_drift": drift_tolerance.get("retrain_if_drift", True),
    }
