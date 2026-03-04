"""
Correlation Analysis Module

Computes feature-feature and feature-target correlations.
Detects multicollinearity and potential feature dependencies.
"""

import pandas as pd
import numpy as np


def analyze_correlations(
    df: pd.DataFrame,
    target_column: str,
    high_corr_threshold: float = 0.7,
) -> dict:
    """
    Perform correlation analysis following eda_schema.json.
    
    Args:
        df: The DataFrame to analyze.
        target_column: Name of the target column.
        high_corr_threshold: Threshold for flagging high correlations.
    
    Returns:
        Correlation analysis dictionary.
    """
    numeric_df = df.select_dtypes(include=[np.number])
    
    if numeric_df.shape[1] < 2:
        return {
            "method": "pearson",
            "high_correlations": [],
            "feature_target_correlations": [],
        }
    
    # Compute correlation matrix
    corr_matrix = numeric_df.corr(method="pearson")
    
    # Find high feature-feature correlations
    high_correlations = []
    cols = corr_matrix.columns.tolist()
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            corr_val = corr_matrix.iloc[i, j]
            if abs(corr_val) >= high_corr_threshold and not np.isnan(corr_val):
                high_correlations.append({
                    "feature_1": cols[i],
                    "feature_2": cols[j],
                    "correlation": round(float(corr_val), 4),
                })
    
    # Sort by absolute correlation descending
    high_correlations.sort(key=lambda x: abs(x["correlation"]), reverse=True)
    
    # Feature-target correlations
    feature_target_corrs = []
    if target_column in numeric_df.columns:
        target_corrs = corr_matrix[target_column].drop(target_column, errors="ignore")
        for feat, corr_val in target_corrs.items():
            if not np.isnan(corr_val):
                feature_target_corrs.append({
                    "feature": str(feat),
                    "correlation": round(float(corr_val), 4),
                })
        # Sort by absolute correlation descending
        feature_target_corrs.sort(
            key=lambda x: abs(x["correlation"]), reverse=True
        )
    
    return {
        "method": "pearson",
        "high_correlations": high_correlations,
        "feature_target_correlations": feature_target_corrs,
    }
