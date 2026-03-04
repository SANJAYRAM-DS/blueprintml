"""
Missing Data Analysis Module

Analyzes missing value patterns including:
- Per-column missing ratios
- Recommended imputation strategies
- Co-missing patterns between columns
"""

import pandas as pd
import numpy as np
from itertools import combinations


def analyze_missing_data(df: pd.DataFrame, target_column: str) -> dict:
    """
    Analyze missing data patterns following eda_schema.json.
    
    Returns:
        Missing analysis dictionary.
    """
    missing_columns = []
    
    for col in df.columns:
        if col == target_column:
            continue
        
        missing_ratio = df[col].isna().mean()
        if missing_ratio > 0:
            strategy = _recommend_imputation(df, col, missing_ratio)
            missing_columns.append({
                "column": col,
                "missing_ratio": round(float(missing_ratio), 4),
                "recommended_strategy": strategy,
            })
    
    # Sort by missing ratio descending
    missing_columns.sort(key=lambda x: x["missing_ratio"], reverse=True)
    
    # Co-missing patterns
    co_missing = _find_co_missing_patterns(df, target_column)
    
    return {
        "missing_columns": missing_columns,
        "co_missing_patterns": co_missing,
    }


def _recommend_imputation(
    df: pd.DataFrame, col: str, missing_ratio: float
) -> str:
    """Recommend an imputation strategy based on column characteristics."""
    series = df[col]
    
    # High missing ratio → consider dropping
    if missing_ratio > 0.5:
        return "drop_column"
    
    # Numeric columns
    if pd.api.types.is_numeric_dtype(series):
        non_null = series.dropna()
        if len(non_null) > 0:
            skew = abs(non_null.skew())
            if skew > 2:
                return "median_imputation"
            else:
                return "mean_imputation"
        return "median_imputation"
    
    # Categorical columns
    if pd.api.types.is_object_dtype(series) or isinstance(series.dtype, pd.CategoricalDtype):
        return "mode_imputation"
    
    # Datetime columns
    if pd.api.types.is_datetime64_any_dtype(series):
        return "forward_fill"
    
    return "median_imputation"


def _find_co_missing_patterns(
    df: pd.DataFrame,
    target_column: str,
    max_pairs: int = 20,
) -> list[dict]:
    """Find columns that tend to be missing together."""
    # Get columns with missing values
    missing_cols = [
        c for c in df.columns
        if c != target_column and df[c].isna().any()
    ]
    
    if len(missing_cols) < 2:
        return []
    
    co_missing = []
    missing_mask = df[missing_cols].isna()
    
    # Check pairs (limit combinations for performance)
    pairs = list(combinations(missing_cols, 2))[:50]
    
    for col1, col2 in pairs:
        both_missing = (missing_mask[col1] & missing_mask[col2]).mean()
        if both_missing > 0.001:
            co_missing.append({
                "columns": [col1, col2],
                "co_missing_ratio": round(float(both_missing), 4),
            })
    
    # Sort and limit
    co_missing.sort(key=lambda x: x["co_missing_ratio"], reverse=True)
    return co_missing[:max_pairs]
