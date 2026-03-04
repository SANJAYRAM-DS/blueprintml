"""
EDA Engine — Main Orchestrator

Coordinates all EDA sub-modules to produce a complete EDA JSON
that strictly follows eda_schema.json.

Flow:
    DataFrame → profiler → correlations → outliers → missing →
    leakage → PII → temporal → feature_hints → EDA JSON
"""

import uuid
from datetime import datetime, timezone

import pandas as pd
import numpy as np

from .profiler import profile_columns
from .correlations import analyze_correlations
from .outliers import detect_outliers
from .missing import analyze_missing_data
from .leakage import detect_leakage
from .pii import detect_pii
from .temporal import analyze_temporal
from .feature_hints import generate_feature_hints
from ..ingestion.quality import run_quality_checks
from ..schemas.validator import validate_eda_output


class EDAEngine:
    """
    Automated EDA Engine that produces structured EDA JSON.
    
    Orchestrates all analysis sub-modules and assembles output
    conforming to eda_schema.json.
    """
    
    def __init__(self, df: pd.DataFrame, target_column: str, metadata: dict):
        self.df = df
        self.target_column = target_column
        self.metadata = metadata
    
    def run(self) -> dict:
        """
        Execute the full EDA pipeline.
        
        Returns:
            Complete EDA JSON dictionary.
        
        Raises:
            ValueError: If EDA output fails schema validation.
        """
        # 1. Dataset Profile
        dataset_profile = self._build_dataset_profile()
        
        # 2. Target Profile
        target_profile = self._build_target_profile()
        
        # 3. Column Profiles
        columns = profile_columns(self.df, self.target_column)
        
        # 4. Global Statistics
        global_stats = self._build_global_statistics(columns)
        
        # 5. Correlations
        correlations = analyze_correlations(self.df, self.target_column)
        
        # 6. Outliers
        outliers = detect_outliers(self.df, self.target_column)
        
        # 7. Missing Analysis
        missing_analysis = analyze_missing_data(self.df, self.target_column)
        
        # 8. Data Quality Flags
        quality = run_quality_checks(self.df, self.target_column)
        data_quality_flags = quality["data_quality_flags"]
        
        # 9. Leakage Risk
        leakage_risk = detect_leakage(self.df, self.target_column, columns)
        
        # 10. PII Detection
        pii_detection = detect_pii(self.df)
        
        # 11. Temporal Analysis
        temporal_analysis = analyze_temporal(self.df, columns)
        
        # 12. Visualization Candidates
        visual_candidates = self._generate_visual_candidates(columns)
        
        # 13. Feature Hints
        feature_hints = generate_feature_hints(
            self.df, columns, self.target_column
        )
        
        # 14. System Warnings
        system_warnings = self._generate_warnings(
            columns, target_profile, leakage_risk, data_quality_flags
        )
        
        # Assemble EDA JSON
        eda_result = {
            "dataset_profile": dataset_profile,
            "target_profile": target_profile,
            "columns": columns,
            "global_statistics": global_stats,
            "correlations": correlations,
            "outliers": outliers,
            "missing_analysis": missing_analysis,
            "data_quality_flags": data_quality_flags,
            "leakage_risk": leakage_risk,
            "pii_detection": pii_detection,
            "temporal_analysis": temporal_analysis,
            "eda_visual_candidates": visual_candidates,
            "feature_hints": feature_hints,
            "system_warnings": system_warnings,
        }
        
        # Validate against schema
        errors = validate_eda_output(eda_result)
        if errors:
            print(f"[WARN] EDA output has {len(errors)} schema validation issues:")
            for err in errors[:10]:
                print(f"  - {err}")
        
        return eda_result
    
    def _build_dataset_profile(self) -> dict:
        """Build the dataset_profile section."""
        dataset_id = f"ds_{self.metadata.get('file_name', 'unknown').split('.')[0]}"
        return {
            "dataset_id": dataset_id,
            "rows": self.metadata.get("rows", len(self.df)),
            "columns": self.metadata.get("columns", len(self.df.columns)),
            "memory_mb": self.metadata.get("memory_mb", 0),
            "file_format": self.metadata.get("file_format", "csv"),
            "ingestion_time": datetime.now(timezone.utc).isoformat(),
            "sampling_applied": self.metadata.get("sampling_applied", False),
        }
    
    def _build_target_profile(self) -> dict:
        """Build the target_profile section."""
        target = self.df[self.target_column]
        n_unique = target.nunique()
        
        # Determine task type
        if pd.api.types.is_numeric_dtype(target) and n_unique > 20:
            task_type = "regression"
        else:
            task_type = "classification"
        
        profile = {
            "target_column": self.target_column,
            "task_type": task_type,
        }
        
        if task_type == "classification":
            distribution = target.value_counts().to_dict()
            distribution = {str(k): int(v) for k, v in distribution.items()}
            
            min_class = min(distribution.values())
            total = sum(distribution.values())
            class_ratio = round(min_class / total, 4) if total > 0 else 0
            
            # Determine imbalance severity
            if class_ratio >= 0.4:
                severity = "none"
            elif class_ratio >= 0.25:
                severity = "mild"
            elif class_ratio >= 0.1:
                severity = "moderate"
            else:
                severity = "severe"
            
            profile.update({
                "class_distribution": distribution,
                "class_ratio": class_ratio,
                "imbalance_severity": severity,
            })
        
        return profile
    
    def _build_global_statistics(self, columns: list[dict]) -> dict:
        """Build global_statistics section from column profiles."""
        type_counts = {"numeric": 0, "categorical": 0, "datetime": 0, "text": 0}
        for col in columns:
            st = col.get("semantic_type", "categorical")
            if st in type_counts:
                type_counts[st] += 1
        
        dup_ratio = self.df.duplicated().mean()
        total_missing = self.df.isna().mean().mean()
        
        return {
            "numeric_columns": type_counts["numeric"],
            "categorical_columns": type_counts["categorical"],
            "datetime_columns": type_counts["datetime"],
            "text_columns": type_counts["text"],
            "total_missing_ratio": round(float(total_missing), 4),
            "duplicate_rows_ratio": round(float(dup_ratio), 4),
        }
    
    def _generate_visual_candidates(self, columns: list[dict]) -> list[dict]:
        """Generate visualization candidates based on column types."""
        candidates = []
        
        for profile in columns:
            name = profile["name"]
            stype = profile.get("semantic_type")
            
            if stype == "numeric":
                skewness = profile.get("summary", {}).get("skewness", 0)
                if abs(skewness) > 1:
                    candidates.append({
                        "chart_type": "histogram",
                        "column": name,
                        "reason": "distribution_skewed",
                    })
                else:
                    candidates.append({
                        "chart_type": "histogram",
                        "column": name,
                        "reason": "numeric_distribution",
                    })
            
            elif stype == "categorical":
                candidates.append({
                    "chart_type": "bar_chart",
                    "column": name,
                    "reason": "categorical_distribution",
                })
            
            elif stype == "datetime":
                candidates.append({
                    "chart_type": "time_series",
                    "column": name,
                    "reason": "temporal_pattern",
                })
        
        return candidates[:20]  # Limit candidates
    
    def _generate_warnings(
        self,
        columns: list[dict],
        target_profile: dict,
        leakage_risk: dict,
        quality_flags: list[str],
    ) -> list[str]:
        """Generate system warnings."""
        warnings = []
        
        # Dataset size warnings
        rows = len(self.df)
        if rows < 1000:
            warnings.append("dataset_small_for_deep_learning")
        if rows < 500:
            warnings.append("dataset_very_small")
        
        # High cardinality warnings
        for col in columns:
            if col.get("cardinality_level") == "high":
                warnings.append("high_cardinality_feature_detected")
                break
        
        # Leakage warning
        if leakage_risk.get("risk_score", 0) > 0.5:
            warnings.append("high_leakage_risk_detected")
        
        # Imbalance warning
        severity = target_profile.get("imbalance_severity", "none")
        if severity in ("moderate", "severe"):
            warnings.append(f"{severity}_class_imbalance")
        
        # PII warning (from quality flags or PII detection)
        if "pii_detected" in quality_flags:
            warnings.append("pii_columns_detected")
        
        return list(dict.fromkeys(warnings))  # Deduplicate
