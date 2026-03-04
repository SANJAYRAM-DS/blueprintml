"""
Logging Configuration Module

Generates observability configuration embedded in the pipeline blueprint
following logging_spec.md.
"""

from ..schemas.validator import load_logging_config


def generate_logging_config(pipeline_id: str, dataset_hash: str) -> dict:
    """
    Generate logging configuration following logging_spec.md.
    
    Returns:
        Logging configuration dictionary.
    """
    logging_config = load_logging_config()
    
    return {
        "pipeline_logs": {
            "pipeline_id": pipeline_id,
            "dataset_hash": dataset_hash,
            "eda_version": "v1",
            "pipeline_version": "v1",
        },
        "training_logs": {
            "fields": logging_config.get("training_logs", {}).get(
                "fields", ["model_type", "hyperparameters", "training_time", "metrics"]
            ),
        },
        "deployment_logs": {
            "fields": logging_config.get("deployment_logs", {}).get(
                "fields", ["model_version", "deployment_time", "endpoint", "latency"]
            ),
        },
        "monitoring_logs": {
            "fields": logging_config.get("monitoring_logs", {}).get(
                "fields", ["drift_events", "performance_alerts", "data_anomalies"]
            ),
        },
    }
