"""
Feature Hints Module

Generates auto-suggested feature engineering ideas based on
column characteristics, correlations, and domain heuristics.
"""

import pandas as pd
import numpy as np


def generate_feature_hints(
    df: pd.DataFrame,
    column_profiles: list[dict],
    target_column: str,
) -> list[dict]:
    """
    Generate feature engineering suggestions.
    
    Returns:
        List of feature hint dictionaries following eda_schema.json.
    """
    hints = []
    
    numeric_cols = [
        p["name"] for p in column_profiles
        if p.get("semantic_type") == "numeric" and p["name"] != target_column
    ]
    datetime_cols = [
        p["name"] for p in column_profiles
        if p.get("semantic_type") == "datetime"
    ]
    categorical_cols = [
        p["name"] for p in column_profiles
        if p.get("semantic_type") == "categorical" and p["name"] != target_column
    ]
    
    # Ratio features between numeric columns
    if len(numeric_cols) >= 2:
        for i in range(min(len(numeric_cols), 5)):
            for j in range(i + 1, min(len(numeric_cols), 5)):
                col1, col2 = numeric_cols[i], numeric_cols[j]
                hints.append({
                    "suggested_feature": f"{col1}_per_{col2}",
                    "formula": f"{col1} / {col2}",
                    "method": "ratio",
                })
    
    # Datetime decomposition
    for dt_col in datetime_cols:
        hints.extend([
            {
                "suggested_feature": f"{dt_col}_year",
                "formula": f"extract year from {dt_col}",
                "method": "datetime_extract",
            },
            {
                "suggested_feature": f"{dt_col}_month",
                "formula": f"extract month from {dt_col}",
                "method": "datetime_extract",
            },
            {
                "suggested_feature": f"{dt_col}_dayofweek",
                "formula": f"extract day of week from {dt_col}",
                "method": "datetime_extract",
            },
        ])
    
    # Binning suggestions for highly skewed numeric features
    for profile in column_profiles:
        if profile.get("semantic_type") != "numeric":
            continue
        if profile["name"] == target_column:
            continue
        summary = profile.get("summary", {})
        if abs(summary.get("skewness", 0)) > 2:
            hints.append({
                "suggested_feature": f"{profile['name']}_binned",
                "formula": f"quantile binning of {profile['name']}",
                "method": "binning",
            })
    
    # Interaction features for high-cardinality categoricals
    if len(categorical_cols) >= 2:
        for i in range(min(len(categorical_cols), 3)):
            for j in range(i + 1, min(len(categorical_cols), 3)):
                c1, c2 = categorical_cols[i], categorical_cols[j]
                hints.append({
                    "suggested_feature": f"{c1}_x_{c2}",
                    "formula": f"concat({c1}, {c2})",
                    "method": "interaction",
                })
    
    # Limit total hints
    return hints[:25]
