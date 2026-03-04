"""
Policy Engine — Core Governance System

Implements the Deterministic Safety Layer from policies.md.
This layer contains NON-NEGOTIABLE rules that cannot be overridden.

The Policy Engine operates at the design phase:
- Validates EDA results against governance rules
- Blocks unsafe pipeline configurations
- Annotates constraints for the pipeline generator
"""

from ..schemas.validator import load_governance_rules


class PolicyDecision:
    """Represents a governance decision with traceability."""
    
    def __init__(self):
        self.passed = True
        self.blocked = False
        self.block_reasons: list[str] = []
        self.warnings: list[str] = []
        self.constraints: list[str] = []
        self.blocked_features: list[str] = []
        self.policy_version: str = "1.0"
    
    def block(self, reason: str):
        """Block the pipeline with a reason."""
        self.passed = False
        self.blocked = True
        self.block_reasons.append(reason)
    
    def warn(self, message: str):
        """Add a warning."""
        self.warnings.append(message)
    
    def add_constraint(self, constraint: str):
        """Add a constraint for the pipeline generator."""
        self.constraints.append(constraint)
    
    def block_feature(self, feature: str):
        """Block a feature from being used in the pipeline."""
        self.blocked_features.append(feature)
    
    def to_dict(self) -> dict:
        return {
            "policy_version": self.policy_version,
            "passed": self.passed,
            "blocked": self.blocked,
            "block_reasons": self.block_reasons,
            "warnings": self.warnings,
            "constraints": self.constraints,
            "blocked_features": self.blocked_features,
            "leakage_check_passed": not any(
                "leakage" in r.lower() for r in self.block_reasons
            ),
            "safety_rules_passed": self.passed,
        }


class PolicyEngine:
    """
    Deterministic Safety Layer — enforces non-negotiable governance rules.
    
    These rules cannot be overridden by LLM or RL systems (policies.md §3).
    
    Enforcement points:
    1. Data leakage detection
    2. Schema validation
    3. Missing target column
    4. Catastrophic drift
    5. Critical feature absence
    6. Model complexity constraints
    """
    
    def __init__(self, governance_rules: dict = None):
        self.rules = governance_rules or load_governance_rules()
    
    def evaluate(self, eda_json: dict) -> PolicyDecision:
        """
        Evaluate EDA results against governance rules.
        
        Args:
            eda_json: Complete EDA JSON output.
        
        Returns:
            PolicyDecision with pass/block status and constraints.
        """
        decision = PolicyDecision()
        
        # Rule 1: Check for data leakage
        self._check_leakage(eda_json, decision)
        
        # Rule 2: Check missing target
        self._check_target(eda_json, decision)
        
        # Rule 3: Check data quality
        self._check_data_quality(eda_json, decision)
        
        # Rule 4: Check for unsafe features (PII, identifiers)
        self._check_unsafe_features(eda_json, decision)
        
        # Rule 5: Apply model complexity constraints
        self._check_complexity_constraints(eda_json, decision)
        
        # Rule 6: Check deployment constraints
        self._check_deployment_rules(eda_json, decision)
        
        return decision
    
    def _check_leakage(self, eda_json: dict, decision: PolicyDecision):
        """NON-NEGOTIABLE: Block on data leakage."""
        leakage = eda_json.get("leakage_risk", {})
        leakage_rules = self.rules.get("leakage_rules", {})
        max_corr = leakage_rules.get("max_feature_target_corr", 0.95)
        
        # Block features with high target correlation
        suspected = leakage.get("suspected_features", [])
        for feat in suspected:
            feature_name = feat.get("feature", "")
            reason = feat.get("reason", "")
            
            # Check if this is a high-correlation leakage
            if "correlation" in reason.lower():
                decision.block_feature(feature_name)
                decision.add_constraint(
                    f"LEAKAGE_GUARD: Feature '{feature_name}' blocked — {reason}"
                )
            
            # Check if this is a timestamp leakage
            if "future" in reason.lower() or "post-event" in reason.lower():
                decision.block_feature(feature_name)
                decision.add_constraint(
                    f"LEAKAGE_GUARD: Feature '{feature_name}' blocked — {reason}"
                )
        
        # Check overall risk score
        risk_score = leakage.get("risk_score", 0)
        if risk_score > 0.8:
            decision.block(
                f"CRITICAL LEAKAGE: Risk score {risk_score} exceeds safe threshold. "
                f"Suspected features: {[f['feature'] for f in suspected]}"
            )
        elif risk_score > 0.5:
            decision.warn(
                f"Elevated leakage risk ({risk_score}). "
                f"Review recommended before pipeline execution."
            )
    
    def _check_target(self, eda_json: dict, decision: PolicyDecision):
        """NON-NEGOTIABLE: Verify target column is valid."""
        target = eda_json.get("target_profile", {})
        
        if not target.get("target_column"):
            decision.block("CRITICAL: No target column specified")
            return
        
        # Check class distribution for classification
        distribution = target.get("class_distribution", {})
        if target.get("task_type") == "classification":
            if len(distribution) < 2:
                decision.block(
                    "CRITICAL: Target has fewer than 2 classes"
                )
    
    def _check_data_quality(self, eda_json: dict, decision: PolicyDecision):
        """Check data quality against governance thresholds."""
        rules = self.rules.get("data_validation_rules", {})
        max_missing = rules.get("max_missing_ratio", 0.4)
        
        global_stats = eda_json.get("global_statistics", {})
        total_missing = global_stats.get("total_missing_ratio", 0)
        
        if total_missing > max_missing:
            decision.block(
                f"QUALITY_VIOLATION: Total missing ratio ({total_missing:.1%}) "
                f"exceeds maximum ({max_missing:.0%})"
            )
        elif total_missing > 0.2:
            decision.warn(
                f"High missing ratio ({total_missing:.1%}). "
                f"Imputation quality will be critical."
            )
        
        # Check for columns above individual threshold
        missing_analysis = eda_json.get("missing_analysis", {})
        for mc in missing_analysis.get("missing_columns", []):
            if mc["missing_ratio"] > 0.7:
                col = mc["column"]
                decision.block_feature(col)
                decision.add_constraint(
                    f"QUALITY: Column '{col}' has {mc['missing_ratio']:.0%} "
                    f"missing — recommended to drop"
                )
    
    def _check_unsafe_features(self, eda_json: dict, decision: PolicyDecision):
        """Block PII and identifier columns."""
        # Block PII columns
        pii = eda_json.get("pii_detection", {})
        for pii_col in pii.get("detected_columns", []):
            col_name = pii_col["column"]
            pii_type = pii_col["type"]
            decision.block_feature(col_name)
            decision.add_constraint(
                f"PII_GUARD: Column '{col_name}' ({pii_type}) must be excluded"
            )
        
        # Block identifier columns
        for col_profile in eda_json.get("columns", []):
            if col_profile.get("semantic_type") == "identifier":
                col_name = col_profile["name"]
                if col_name not in decision.blocked_features:
                    decision.block_feature(col_name)
                    decision.add_constraint(
                        f"ID_GUARD: Column '{col_name}' is an identifier "
                        f"— excluded from features"
                    )
    
    def _check_complexity_constraints(self, eda_json: dict, decision: PolicyDecision):
        """Apply model complexity constraints."""
        complexity_rules = self.rules.get("model_complexity_rules", {})
        min_rows_deep = complexity_rules.get("min_rows_for_deep_model", 50000)
        max_depth = complexity_rules.get("max_tree_depth", 12)
        
        dataset = eda_json.get("dataset_profile", {})
        rows = dataset.get("rows", 0)
        
        if rows < min_rows_deep:
            decision.add_constraint(
                f"COMPLEXITY: Dataset has {rows} rows (< {min_rows_deep}). "
                f"Deep/neural models not recommended."
            )
        
        decision.add_constraint(
            f"COMPLEXITY: Maximum tree depth capped at {max_depth}"
        )
    
    def _check_deployment_rules(self, eda_json: dict, decision: PolicyDecision):
        """Apply deployment governance constraints."""
        deployment_rules = self.rules.get("deployment_rules", {})
        max_latency = deployment_rules.get("max_latency_ms", 100)
        require_card = deployment_rules.get("require_model_card", True)
        
        decision.add_constraint(
            f"DEPLOYMENT: Maximum inference latency = {max_latency}ms"
        )
        if require_card:
            decision.add_constraint(
                "DEPLOYMENT: Model card is required for production deployment"
            )
