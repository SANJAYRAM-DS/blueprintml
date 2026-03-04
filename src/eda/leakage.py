"""
Leakage Risk Detection Module

Detects potential data leakage issues including:
- Features highly correlated with target (> 0.95)
- Timestamp columns that may contain future information
- ID-like columns that could leak ordering information
"""

import pandas as pd
import numpy as np
from ..schemas.validator import load_governance_rules


def detect_leakage(
    df: pd.DataFrame,
    target_column: str,
    column_profiles: list[dict],
) -> dict:
    """
    Detect data leakage risks following eda_schema.json.
    
    Args:
        df: DataFrame to analyze.
        target_column: Target column name.
        column_profiles: Pre-computed column profiles.
    
    Returns:
        Leakage risk dictionary with risk_score and suspected features.
    """
    governance = load_governance_rules()
    leakage_rules = governance.get("leakage_rules", {})
    max_corr = leakage_rules.get("max_feature_target_corr", 0.95)
    forbid_future = leakage_rules.get("forbid_future_timestamp", True)
    forbid_ids = leakage_rules.get("forbid_id_columns", True)
    
    suspected = []
    risk_scores = []
    
    # Check high correlation with target
    numeric_df = df.select_dtypes(include=[np.number])
    if target_column in numeric_df.columns:
        target_series = numeric_df[target_column]
        for col in numeric_df.columns:
            if col == target_column:
                continue
            try:
                corr = abs(numeric_df[col].corr(target_series))
                if corr >= max_corr:
                    suspected.append({
                        "feature": col,
                        "reason": f"Correlation with target = {corr:.3f} "
                                  f"(threshold: {max_corr})",
                    })
                    risk_scores.append(corr)
            except Exception:
                pass
    
    # Check for ID-like columns
    if forbid_ids:
        for profile in column_profiles:
            if profile.get("semantic_type") == "identifier":
                suspected.append({
                    "feature": profile["name"],
                    "reason": "Detected as identifier column (high unique ratio, "
                              "ID keyword in name)",
                })
                risk_scores.append(0.3)
    
    # Check for datetime/timestamp columns (potential future leakage)
    if forbid_future:
        for profile in column_profiles:
            if profile.get("semantic_type") == "datetime":
                col_name = profile["name"]
                col_lower = col_name.lower()
                # Heuristics for potentially leaky timestamps
                leaky_keywords = [
                    "close", "end", "cancel", "complete", "resolve",
                    "finish", "terminate", "exit", "outcome",
                ]
                if any(kw in col_lower for kw in leaky_keywords):
                    suspected.append({
                        "feature": col_name,
                        "reason": f"Timestamp column '{col_name}' may contain "
                                  f"post-event information (future leakage)",
                    })
                    risk_scores.append(0.8)
    
    # Compute overall risk score
    if risk_scores:
        risk_score = round(float(np.mean(risk_scores)), 3)
    else:
        risk_score = 0.0
    
    return {
        "risk_score": risk_score,
        "suspected_features": suspected,
    }
