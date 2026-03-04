"""
Data Quality Module

Performs quality checks on the raw dataset including
duplicate detection, data type inference, and anomaly flagging.
"""

import pandas as pd
import numpy as np


def run_quality_checks(df: pd.DataFrame, target_column: str) -> dict:
    """
    Run comprehensive data quality checks.
    
    Returns:
        Dictionary with quality metrics and flags.
    """
    flags = []
    
    # Duplicate analysis
    dup_ratio = df.duplicated().mean()
    if dup_ratio > 0.05:
        flags.append("high_duplicate_ratio")
    
    # Check for columns with suspicious patterns
    for col in df.columns:
        if col == target_column:
            continue
        
        col_data = df[col]
        
        # High missing ratio
        missing_ratio = col_data.isna().mean()
        if missing_ratio > 0.3:
            flags.append(f"high_missing_{col}")
        
        # Near-zero variance (for numeric)
        if pd.api.types.is_numeric_dtype(col_data):
            non_null = col_data.dropna()
            if len(non_null) > 0:
                if non_null.std() < 1e-10:
                    flags.append(f"zero_variance_{col}")
        
        # High cardinality categorical
        if pd.api.types.is_object_dtype(col_data) or isinstance(col_data.dtype, pd.CategoricalDtype):
            unique_ratio = col_data.nunique() / max(len(col_data), 1)
            if unique_ratio > 0.5:
                flags.append("high_cardinality_feature_detected")
            if col_data.nunique() > 100:
                flags.append(f"high_cardinality_{col}")
    
    # Class imbalance check
    if target_column in df.columns:
        target = df[target_column]
        if target.nunique() <= 20:  # Classification-like
            value_counts = target.value_counts(normalize=True)
            min_ratio = value_counts.min()
            if min_ratio < 0.1:
                flags.append("class_imbalance_detected")
                flags.append("severe_class_imbalance")
            elif min_ratio < 0.2:
                flags.append("class_imbalance_detected")
    
    # Check for numeric columns with high skewness
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if col == target_column:
            continue
        skew = df[col].skew()
        if abs(skew) > 2:
            flags.append("skewed_distribution")
            break  # Only flag once globally
    
    # Deduplicate flags
    flags = list(dict.fromkeys(flags))
    
    return {
        "duplicate_rows_ratio": round(dup_ratio, 4),
        "total_missing_ratio": round(df.isna().mean().mean(), 4),
        "data_quality_flags": flags,
    }
