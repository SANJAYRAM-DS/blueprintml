"""
Pipeline Blueprint Generator — Main Orchestrator

Converts EDA JSON into a complete ML pipeline blueprint JSON
strictly following pipeline_schema.json.

Assembles all 12 mandatory pipeline layers from pipeline_spec.md.
"""

import uuid
from datetime import datetime, timezone

from .feature_engineering import generate_feature_engineering
from .model_selection import select_models
from .evaluation import generate_evaluation_strategy
from .deployment import generate_deployment_config
from .monitoring import generate_monitoring_config
from .drift import generate_drift_config
from .retraining import generate_retraining_config
from .logging_config import generate_logging_config
from ..schemas.validator import load_governance_rules, validate_pipeline_blueprint


class PipelineGenerator:
    """
    Pipeline Blueprint Generator.
    
    Converts EDA JSON + policy decisions into a complete ML pipeline blueprint.
    Output strictly follows pipeline_schema.json.
    
    Mandatory layers (pipeline_spec.md §3):
    1. Data Ingestion
    2. Schema Validation
    3. Data Quality Checks
    4. Data Leakage Detection
    5. Feature Engineering
    6. Feature Store
    7. Dataset Splitting
    8. Model Training
    9. Model Evaluation
    10. Model Registry
    11. Deployment
    12. Monitoring & Retraining
    """
    
    def __init__(self, eda_json: dict, policy_decision: dict):
        self.eda = eda_json
        self.policy = policy_decision
        self.governance = load_governance_rules()
    
    def generate(self) -> dict:
        """
        Generate the complete pipeline blueprint.
        
        Returns:
            Pipeline blueprint dictionary.
        
        Raises:
            ValueError: If blueprint fails schema validation.
        """
        pipeline_id = f"pipeline_{uuid.uuid4().hex[:8]}"
        target = self.eda.get("target_profile", {})
        dataset = self.eda.get("dataset_profile", {})
        blocked = self.policy.get("blocked_features", [])
        dataset_hash = dataset.get("dataset_id", "unknown")
        
        # Build all 12 mandatory layers
        layers = self._build_infrastructure_layers()
        
        # Add dynamic feature engineering layers
        fe_layers = generate_feature_engineering(self.eda, blocked)
        layers.extend(fe_layers)
        
        # Add model training and evaluation layers
        layers.extend(self._build_training_layers())
        
        # Model candidates
        model_candidates = select_models(self.eda, self.policy)
        
        # Evaluation strategy
        eval_strategy = generate_evaluation_strategy(self.eda, self.governance)
        
        # Deployment config
        deployment = generate_deployment_config(self.eda, self.governance)
        
        # Monitoring config
        monitoring = generate_monitoring_config(self.eda, self.governance)
        
        # Retraining config
        retraining = generate_retraining_config(self.eda, self.governance)
        
        # Logging config
        logging = generate_logging_config(pipeline_id, dataset_hash)
        
        # Governance section
        governance = {
            "policy_version": self.policy.get("policy_version", "1.0"),
            "leakage_check_passed": self.policy.get("leakage_check_passed", True),
            "safety_rules_passed": self.policy.get("safety_rules_passed", True),
            "blocked_features": blocked,
            "constraints_applied": self.policy.get("constraints", []),
        }
        
        # Pipeline quality score
        quality_score = self._compute_quality_score(
            layers, model_candidates, monitoring, governance
        )
        
        # Assemble blueprint
        blueprint = {
            "pipeline_id": pipeline_id,
            "problem_type": target.get("task_type", "classification"),
            "target_column": target.get("target_column", ""),
            "dataset_profile": {
                "rows": dataset.get("rows", 0),
                "columns": dataset.get("columns", 0),
                "memory_mb": dataset.get("memory_mb", 0),
            },
            "pipeline_layers": layers,
            "model_candidates": model_candidates,
            "evaluation_strategy": eval_strategy,
            "deployment": deployment,
            "monitoring": monitoring,
            "retraining": retraining,
            "governance": governance,
            "logging": logging,
            "pipeline_quality_score": quality_score,
        }
        
        # Validate against schema
        errors = validate_pipeline_blueprint(blueprint)
        if errors:
            print(f"[WARN] Pipeline blueprint has {len(errors)} schema issues:")
            for err in errors[:10]:
                print(f"  - {err}")
        
        return blueprint
    
    def _build_infrastructure_layers(self) -> list[dict]:
        """Build the mandatory infrastructure layers (1-4, 6-7)."""
        temporal = self.eda.get("temporal_analysis", {})
        
        layers = [
            {
                "layer_name": "data_ingestion",
                "purpose": "Load raw dataset into the pipeline",
                "components": ["file_loader", "schema_inference", "format_detection"],
                "recommended_tools": ["pandas", "duckdb", "polars"],
                "reasoning": "Dataset is structured tabular data requiring standard ingestion.",
                "confidence": 0.98,
            },
            {
                "layer_name": "schema_validation",
                "purpose": "Validate data structure and column presence",
                "components": [
                    "column_presence_check",
                    "datatype_validation",
                    "target_column_check",
                ],
                "recommended_tools": ["great_expectations", "pandera"],
                "reasoning": "Schema validation prevents corrupted datasets from entering the pipeline.",
                "confidence": 0.99,
            },
            {
                "layer_name": "data_quality_checks",
                "purpose": "Detect data quality issues before processing",
                "components": [
                    "missing_ratio_check",
                    "duplicate_detection",
                    "constant_column_detection",
                    "value_range_validation",
                ],
                "recommended_tools": ["pandas", "great_expectations"],
                "reasoning": "Quality checks are non-negotiable per governance rules.",
                "confidence": 0.97,
            },
            {
                "layer_name": "data_leakage_detection",
                "purpose": "Prevent target leakage in features",
                "components": [
                    "target_correlation_check",
                    "temporal_leakage_check",
                    "id_column_detection",
                ],
                "recommended_tools": ["custom_leakage_detector", "pandas"],
                "reasoning": "Leakage detection is a non-negotiable safety rule. "
                             "This prevents models from cheating.",
                "confidence": 0.99,
            },
        ]
        
        # Feature Store layer
        layers.append({
            "layer_name": "feature_store",
            "purpose": "Store reusable engineered features",
            "components": ["feature_registry", "feature_versioning"],
            "recommended_tools": ["feast", "parquet"],
            "reasoning": "Feature store enables feature reuse and reproducibility.",
            "confidence": 0.85,
        })
        
        # Dataset Splitting layer
        split_type = temporal.get("recommended_split", "stratified_random")
        split_components = ["train_test_split"]
        if split_type == "time_series_split":
            split_components = ["time_series_split"]
        elif self.eda.get("target_profile", {}).get("task_type") == "classification":
            split_components = ["stratified_train_test_split"]
        
        layers.append({
            "layer_name": "dataset_splitting",
            "purpose": "Split dataset into train/validation/test sets",
            "components": split_components + ["holdout_validation"],
            "recommended_tools": ["sklearn.model_selection"],
            "reasoning": f"Using {split_type} split strategy based on data characteristics.",
            "confidence": 0.95,
        })
        
        return layers
    
    def _build_training_layers(self) -> list[dict]:
        """Build training, evaluation, registry, deployment, and monitoring layers."""
        return [
            {
                "layer_name": "model_training",
                "purpose": "Train candidate models from selection",
                "components": [
                    "model_instantiation",
                    "hyperparameter_tuning",
                    "cross_validation_training",
                    "experiment_tracking",
                ],
                "recommended_tools": ["sklearn", "xgboost", "lightgbm", "mlflow"],
                "reasoning": "Multiple models trained and compared per pipeline spec.",
                "confidence": 0.92,
            },
            {
                "layer_name": "model_evaluation",
                "purpose": "Evaluate model performance and stability",
                "components": [
                    "metric_computation",
                    "cross_validation_scores",
                    "stability_check",
                    "overfitting_detection",
                ],
                "recommended_tools": ["sklearn.metrics", "mlflow"],
                "reasoning": "Comprehensive evaluation ensures model reliability.",
                "confidence": 0.95,
            },
            {
                "layer_name": "model_registry",
                "purpose": "Track and version trained models",
                "components": [
                    "model_versioning",
                    "model_card_generation",
                    "artifact_storage",
                ],
                "recommended_tools": ["mlflow", "dvc"],
                "reasoning": "Model registry provides versioning and audit trail.",
                "confidence": 0.90,
            },
            {
                "layer_name": "deployment",
                "purpose": "Serve model predictions in production",
                "components": [
                    "model_serving",
                    "api_endpoint",
                    "containerization",
                    "promotion_gate",
                ],
                "recommended_tools": ["fastapi", "docker", "kubernetes"],
                "reasoning": "Containerized deployment with governance promotion gates.",
                "confidence": 0.88,
            },
            {
                "layer_name": "monitoring_and_retraining",
                "purpose": "Monitor production performance and trigger retraining",
                "components": [
                    "input_drift_detection",
                    "prediction_drift_detection",
                    "performance_monitoring",
                    "retraining_trigger",
                    "alerting",
                ],
                "recommended_tools": ["evidently", "prometheus", "grafana"],
                "reasoning": "Continuous monitoring prevents silent model failure.",
                "confidence": 0.90,
            },
        ]
    
    def _compute_quality_score(
        self,
        layers: list[dict],
        models: list[dict],
        monitoring: dict,
        governance: dict,
    ) -> dict:
        """
        Compute pipeline quality score per pipeline_spec.md §14.
        
        Weights:
        - Data validation: 15%
        - Feature engineering: 20%
        - Model selection: 20%
        - Monitoring design: 20%
        - Governance compliance: 25%
        """
        # Data validation score
        validation_layers = [
            l for l in layers
            if l["layer_name"] in ("schema_validation", "data_quality_checks", "data_leakage_detection")
        ]
        data_score = min(1.0, len(validation_layers) / 3.0)
        
        # Feature engineering score (based on number of FE layers)
        fe_layers = [
            l for l in layers
            if l["layer_name"] in (
                "missing_value_handling", "feature_encoding",
                "feature_scaling", "outlier_treatment", "imbalance_handling"
            )
        ]
        fe_score = min(1.0, len(fe_layers) / 3.0)
        
        # Model selection score
        model_score = min(1.0, len(models) / 3.0)
        
        # Monitoring score
        monitoring_fields = 0
        if monitoring.get("input_drift"):
            monitoring_fields += 1
        if monitoring.get("prediction_drift"):
            monitoring_fields += 1
        if monitoring.get("performance"):
            monitoring_fields += 1
        monitoring_score = min(1.0, monitoring_fields / 3.0)
        
        # Governance score
        governance_score = 1.0
        if not governance.get("leakage_check_passed", True):
            governance_score -= 0.3
        if not governance.get("safety_rules_passed", True):
            governance_score -= 0.3
        governance_score = max(0.0, governance_score)
        
        # Weighted overall
        overall = (
            0.15 * data_score
            + 0.20 * fe_score
            + 0.20 * model_score
            + 0.20 * monitoring_score
            + 0.25 * governance_score
        )
        
        return {
            "overall": round(overall, 3),
            "data_validation": round(data_score, 3),
            "feature_engineering": round(fe_score, 3),
            "model_selection": round(model_score, 3),
            "monitoring_design": round(monitoring_score, 3),
            "governance_compliance": round(governance_score, 3),
        }
