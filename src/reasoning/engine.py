"""
Pipeline Reasoning Engine

Generates human-readable explanations for every pipeline design decision.

Output: pipeline_reasoning.md

Covers all sections from pipelinereasoningengine.md:
1. Dataset Summary
2. Data Quality Assessment
3. Feature Engineering Decisions
4. Imbalance Handling Strategy
5. Model Selection Rationale
6. Evaluation Strategy
7. Monitoring Strategy
8. Retraining Policy
9. Governance Compliance
"""

from datetime import datetime, timezone


class ReasoningEngine:
    """
    Generates pipeline_reasoning.md from EDA JSON,
    policy decisions, and pipeline blueprint.
    """
    
    def __init__(
        self,
        eda_json: dict,
        policy_decision: dict,
        pipeline_blueprint: dict,
    ):
        self.eda = eda_json
        self.policy = policy_decision
        self.blueprint = pipeline_blueprint
    
    def generate(self) -> str:
        """
        Generate the complete pipeline reasoning markdown.
        
        Returns:
            Markdown string for pipeline_reasoning.md.
        """
        sections = [
            self._header(),
            self._dataset_overview(),
            self._data_quality_assessment(),
            self._feature_engineering_decisions(),
            self._imbalance_handling(),
            self._model_selection_rationale(),
            self._evaluation_strategy(),
            self._monitoring_strategy(),
            self._drift_detection_strategy(),
            self._retraining_policy(),
            self._governance_compliance(),
            self._pipeline_quality_summary(),
            self._footer(),
        ]
        
        return "\n\n".join(sections)
    
    def _header(self) -> str:
        """Generate document header."""
        pipeline_id = self.blueprint.get("pipeline_id", "unknown")
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        
        return (
            f"# ML Pipeline Design Reasoning\n\n"
            f"**Pipeline ID:** `{pipeline_id}`\n"
            f"**Generated:** {timestamp}\n"
            f"**Problem Type:** {self.blueprint.get('problem_type', 'unknown')}\n"
            f"**Target Column:** `{self.blueprint.get('target_column', 'unknown')}`\n\n"
            f"---\n\n"
            f"This document explains every design decision made by the "
            f"ML Pipeline Blueprint Generator. It is intended for ML engineers "
            f"and reviewers to audit and understand the automated pipeline design."
        )
    
    def _dataset_overview(self) -> str:
        """Generate dataset overview section."""
        ds = self.eda.get("dataset_profile", {})
        target = self.eda.get("target_profile", {})
        global_stats = self.eda.get("global_statistics", {})
        
        lines = ["## 1. Dataset Overview"]
        lines.append(f"\n- **Rows:** {ds.get('rows', 'N/A'):,}")
        lines.append(f"- **Columns:** {ds.get('columns', 'N/A')}")
        lines.append(f"- **Memory:** {ds.get('memory_mb', 'N/A')} MB")
        lines.append(f"- **Format:** {ds.get('file_format', 'N/A')}")
        lines.append(f"- **Sampling Applied:** {ds.get('sampling_applied', False)}")
        
        lines.append(f"\n### Target Variable")
        lines.append(f"- **Column:** `{target.get('target_column', 'N/A')}`")
        lines.append(f"- **Task Type:** {target.get('task_type', 'N/A')}")
        
        if target.get("task_type") == "classification":
            dist = target.get("class_distribution", {})
            if dist:
                lines.append(f"- **Class Distribution:** {dist}")
            lines.append(f"- **Minority Class Ratio:** {target.get('class_ratio', 'N/A')}")
            lines.append(f"- **Imbalance Severity:** {target.get('imbalance_severity', 'N/A')}")
            
            severity = target.get("imbalance_severity", "none")
            if severity in ("moderate", "severe"):
                lines.append(f"\n> ⚠️ **Class imbalance detected ({severity}).** "
                             f"This requires imbalance handling strategies.")
        
        lines.append(f"\n### Feature Types")
        lines.append(f"- Numeric: {global_stats.get('numeric_columns', 0)}")
        lines.append(f"- Categorical: {global_stats.get('categorical_columns', 0)}")
        lines.append(f"- Datetime: {global_stats.get('datetime_columns', 0)}")
        lines.append(f"- Text: {global_stats.get('text_columns', 0)}")
        
        return "\n".join(lines)
    
    def _data_quality_assessment(self) -> str:
        """Generate data quality assessment section."""
        global_stats = self.eda.get("global_statistics", {})
        flags = self.eda.get("data_quality_flags", [])
        missing = self.eda.get("missing_analysis", {})
        leakage = self.eda.get("leakage_risk", {})
        pii = self.eda.get("pii_detection", {})
        
        lines = ["## 2. Data Quality Assessment"]
        
        lines.append(f"\n### Overall Quality")
        lines.append(f"- **Total Missing Ratio:** {global_stats.get('total_missing_ratio', 0):.2%}")
        lines.append(f"- **Duplicate Row Ratio:** {global_stats.get('duplicate_rows_ratio', 0):.2%}")
        
        if flags:
            lines.append(f"\n### Quality Flags")
            for flag in flags:
                lines.append(f"- 🚩 {flag}")
        
        # Missing values
        missing_cols = missing.get("missing_columns", [])
        if missing_cols:
            lines.append(f"\n### Missing Value Details")
            lines.append("| Column | Missing Ratio | Strategy |")
            lines.append("|--------|--------------|----------|")
            for mc in missing_cols[:10]:
                lines.append(
                    f"| `{mc['column']}` | {mc['missing_ratio']:.2%} | "
                    f"{mc['recommended_strategy']} |"
                )
        
        # Leakage
        suspected = leakage.get("suspected_features", [])
        if suspected:
            lines.append(f"\n### Leakage Risk")
            lines.append(f"- **Risk Score:** {leakage.get('risk_score', 0):.2f}")
            for s in suspected:
                lines.append(f"- ⚠️ `{s['feature']}`: {s['reason']}")
        
        # PII
        pii_cols = pii.get("detected_columns", [])
        if pii_cols:
            lines.append(f"\n### PII Detection")
            for p in pii_cols:
                lines.append(f"- 🔒 `{p['column']}` → {p['type']}")
        
        return "\n".join(lines)
    
    def _feature_engineering_decisions(self) -> str:
        """Generate feature engineering reasoning."""
        layers = self.blueprint.get("pipeline_layers", [])
        blocked = self.policy.get("blocked_features", [])
        
        lines = ["## 3. Feature Engineering Decisions"]
        
        # Blocked features
        if blocked:
            lines.append(f"\n### Blocked Features")
            lines.append("The following features are **excluded** from the pipeline:")
            for feat in blocked:
                # Find the constraint reason
                reason = "Governance policy"
                for c in self.policy.get("constraints", []):
                    if feat in c:
                        reason = c
                        break
                lines.append(f"- `{feat}` — {reason}")
        
        # Feature engineering layers
        fe_layer_names = [
            "missing_value_handling", "feature_encoding",
            "feature_scaling", "outlier_treatment", "imbalance_handling"
        ]
        
        for layer in layers:
            if layer["layer_name"] in fe_layer_names:
                lines.append(f"\n### {layer['layer_name'].replace('_', ' ').title()}")
                lines.append(f"**Purpose:** {layer.get('purpose', 'N/A')}")
                lines.append(f"\n**Components:**")
                for comp in layer.get("components", []):
                    lines.append(f"- {comp}")
                lines.append(f"\n**Reasoning:** {layer.get('reasoning', 'N/A')}")
                lines.append(f"\n**Confidence:** {layer.get('confidence', 'N/A')}")
        
        # Feature hints
        hints = self.eda.get("feature_hints", [])
        if hints:
            lines.append(f"\n### Suggested Feature Engineering")
            lines.append("| Feature | Formula/Method |")
            lines.append("|---------|---------------|")
            for h in hints[:10]:
                formula = h.get("formula", h.get("method", "N/A"))
                lines.append(f"| `{h['suggested_feature']}` | {formula} |")
        
        return "\n".join(lines)
    
    def _imbalance_handling(self) -> str:
        """Generate imbalance handling reasoning."""
        target = self.eda.get("target_profile", {})
        severity = target.get("imbalance_severity", "none")
        
        lines = ["## 4. Imbalance Handling Strategy"]
        
        if severity == "none":
            lines.append("\nNo significant class imbalance detected. "
                         "Standard training procedures are sufficient.")
        else:
            ratio = target.get("class_ratio", 0)
            lines.append(f"\n**Imbalance Severity:** {severity}")
            lines.append(f"**Minority Class Ratio:** {ratio:.1%}")
            
            if severity == "severe":
                lines.append(
                    f"\n**Strategy:** SMOTE oversampling + balanced class weights + "
                    f"stratified sampling\n\n"
                    f"**Reasoning:** With only {ratio:.1%} minority class, "
                    f"the model would heavily bias toward the majority class. "
                    f"SMOTE generates synthetic minority samples to balance the distribution."
                )
            elif severity == "moderate":
                lines.append(
                    f"\n**Strategy:** Balanced class weights + stratified sampling\n\n"
                    f"**Reasoning:** Moderate imbalance ({ratio:.1%}) can be addressed "
                    f"by adjusting class weights during training rather than oversampling."
                )
            elif severity == "mild":
                lines.append(
                    f"\n**Strategy:** Stratified sampling\n\n"
                    f"**Reasoning:** Mild imbalance. Stratified CV splits ensure "
                    f"each fold maintains the original class distribution."
                )
        
        return "\n".join(lines)
    
    def _model_selection_rationale(self) -> str:
        """Generate model selection reasoning."""
        models = self.blueprint.get("model_candidates", [])
        
        lines = ["## 5. Model Selection Rationale"]
        
        if not models:
            lines.append("\nNo models selected.")
            return "\n".join(lines)
        
        lines.append(f"\n**{len(models)} candidate models** selected based on:")
        lines.append("- Dataset size and complexity")
        lines.append("- Feature type distribution")
        lines.append("- Class imbalance severity")
        lines.append("- Governance complexity constraints")
        
        lines.append("\n| Rank | Model | Reasoning |")
        lines.append("|------|-------|-----------|")
        for m in models:
            lines.append(f"| {m['rank']} | **{m['model_name']}** | {m['reason']} |")
        
        # Hyperparameter search
        lines.append(f"\n### Hyperparameter Tuning")
        for m in models[:3]:
            hp = m.get("hyperparameter_search", {})
            if hp.get("method") and hp["method"] != "none":
                lines.append(f"\n**{m['model_name']}** — {hp['method']}")
                params = hp.get("param_grid", {})
                for param, values in params.items():
                    lines.append(f"- `{param}`: {values}")
        
        return "\n".join(lines)
    
    def _evaluation_strategy(self) -> str:
        """Generate evaluation strategy reasoning."""
        eval_s = self.blueprint.get("evaluation_strategy", {})
        
        lines = ["## 6. Evaluation Strategy"]
        lines.append(f"\n- **Cross-Validation Folds:** {eval_s.get('cross_validation', 'N/A')}")
        lines.append(f"- **Stratified:** {eval_s.get('stratified', 'N/A')}")
        lines.append(f"- **Primary Metric:** `{eval_s.get('primary_metric', 'N/A')}`")
        lines.append(f"- **Secondary Metrics:** {eval_s.get('secondary_metrics', [])}")
        lines.append(f"- **Stability Check:** {eval_s.get('stability_check', True)}")
        
        primary = eval_s.get("primary_metric", "recall")
        task = self.blueprint.get("problem_type", "classification")
        
        lines.append(f"\n### Metric Selection Reasoning")
        if task == "classification":
            lines.append(
                f"`{primary}` selected as primary metric per governance policy. "
                f"For classification tasks, minimizing false negatives is typically "
                f"more critical than minimizing false positives."
            )
        else:
            lines.append(
                f"`{primary}` selected as primary metric per governance policy "
                f"for regression tasks."
            )
        
        return "\n".join(lines)
    
    def _monitoring_strategy(self) -> str:
        """Generate monitoring strategy reasoning."""
        monitoring = self.blueprint.get("monitoring", {})
        
        lines = ["## 7. Monitoring Strategy"]
        lines.append(
            "\nMonitoring is configured following `monitoring_spec.md` to prevent "
            "silent model failure in production."
        )
        
        # Input drift
        input_drift = monitoring.get("input_drift", {})
        lines.append(f"\n### Input Data Drift")
        lines.append(f"- **Method:** {input_drift.get('method', 'PSI')}")
        lines.append(f"- **Threshold:** {input_drift.get('threshold', 0.2)}")
        features = input_drift.get("features_monitored", [])
        if features:
            lines.append(f"- **Features Monitored:** {', '.join(f'`{f}`' for f in features[:5])}"
                         + (f" (+{len(features)-5} more)" if len(features) > 5 else ""))
        
        # Prediction drift
        pred = monitoring.get("prediction_drift", {})
        lines.append(f"\n### Prediction Drift")
        lines.append(f"- **Method:** {pred.get('method', 'KS')}")
        lines.append(f"- **Threshold:** {pred.get('threshold', 0.05)}")
        
        # Performance
        perf = monitoring.get("performance", {})
        lines.append(f"\n### Performance Monitoring")
        lines.append(f"- **Metric:** `{perf.get('metric', 'recall')}`")
        lines.append(f"- **Drop Threshold:** {perf.get('drop_threshold', 0.1)}")
        
        lines.append(f"\n**Frequency:** {monitoring.get('frequency', 'daily')}")
        
        return "\n".join(lines)
    
    def _drift_detection_strategy(self) -> str:
        """Generate drift detection reasoning."""
        lines = ["## 8. Drift Detection Strategy"]
        lines.append(
            "\nDrift detection ensures the model remains relevant as data evolves."
        )
        lines.append(
            "\n| PSI Range | Interpretation |\n"
            "|-----------|----------------|\n"
            "| < 0.1 | Stable — No action needed |\n"
            "| 0.1 - 0.2 | Moderate drift — Monitor closely |\n"
            "| > 0.2 | Severe drift — Trigger retraining |"
        )
        
        return "\n".join(lines)
    
    def _retraining_policy(self) -> str:
        """Generate retraining policy reasoning."""
        retraining = self.blueprint.get("retraining", {})
        triggers = retraining.get("triggers", [])
        
        lines = ["## 9. Retraining Policy"]
        lines.append(
            "\nRetraining is configured following `retraining_policy.md` "
            "to maintain model relevance."
        )
        
        lines.append(f"\n- **Mode:** {retraining.get('retrain_mode', 'guided')}")
        lines.append(f"- **Approval Required:** {retraining.get('approval_required', True)}")
        lines.append(f"- **Scheduled Interval:** {retraining.get('schedule_days', 30)} days")
        
        if triggers:
            lines.append(f"\n### Trigger Conditions")
            lines.append("| Type | Condition | Threshold |")
            lines.append("|------|-----------|-----------|")
            for t in triggers:
                lines.append(
                    f"| {t['type']} | {t.get('condition', 'N/A')} | "
                    f"{t.get('threshold', 'N/A')} |"
                )
        
        return "\n".join(lines)
    
    def _governance_compliance(self) -> str:
        """Generate governance compliance section."""
        governance = self.blueprint.get("governance", {})
        
        lines = ["## 10. Governance Compliance"]
        lines.append(f"\n- **Policy Version:** {governance.get('policy_version', '1.0')}")
        lines.append(f"- **Leakage Check:** {'✅ Passed' if governance.get('leakage_check_passed') else '❌ Failed'}")
        lines.append(f"- **Safety Rules:** {'✅ Passed' if governance.get('safety_rules_passed') else '❌ Failed'}")
        
        blocked = governance.get("blocked_features", [])
        if blocked:
            lines.append(f"\n### Blocked Features ({len(blocked)})")
            for b in blocked:
                lines.append(f"- `{b}`")
        
        constraints = governance.get("constraints_applied", [])
        if constraints:
            lines.append(f"\n### Applied Constraints")
            for c in constraints:
                lines.append(f"- {c}")
        
        # Policy warnings
        warnings = self.policy.get("warnings", [])
        if warnings:
            lines.append(f"\n### Warnings")
            for w in warnings:
                lines.append(f"- ⚠️ {w}")
        
        return "\n".join(lines)
    
    def _pipeline_quality_summary(self) -> str:
        """Generate pipeline quality score summary."""
        quality = self.blueprint.get("pipeline_quality_score", {})
        
        lines = ["## 11. Pipeline Quality Score"]
        lines.append(f"\n**Overall Score: {quality.get('overall', 0):.1%}**")
        lines.append("\n| Category | Score | Weight |")
        lines.append("|----------|-------|--------|")
        lines.append(f"| Data Validation | {quality.get('data_validation', 0):.1%} | 15% |")
        lines.append(f"| Feature Engineering | {quality.get('feature_engineering', 0):.1%} | 20% |")
        lines.append(f"| Model Selection | {quality.get('model_selection', 0):.1%} | 20% |")
        lines.append(f"| Monitoring Design | {quality.get('monitoring_design', 0):.1%} | 20% |")
        lines.append(f"| Governance Compliance | {quality.get('governance_compliance', 0):.1%} | 25% |")
        
        return "\n".join(lines)
    
    def _footer(self) -> str:
        """Generate document footer."""
        return (
            "---\n\n"
            "*This reasoning document was auto-generated by the ML Pipeline Blueprint Generator. "
            "All decisions are traceable to EDA results, governance rules, and specification files.*"
        )
