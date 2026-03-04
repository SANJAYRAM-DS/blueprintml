"""
Outlier Detection Module

Detects outliers using IQR method for all numeric features.
Reports outlier ratios per feature for the EDA JSON.
"""

import pandas as pd
import numpy as np


def detect_outliers(df: pd.DataFrame, target_column: str) -> dict:
    """
    Detect outliers in numeric columns using IQR method.
    
    Returns:
        Outlier analysis dictionary following eda_schema.json.
    """
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    numeric_cols = [c for c in numeric_cols if c != target_column]
    
    features = []
    
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 4:
            continue
        
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        
        if iqr <= 0:
            continue
        
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outlier_count = ((series < lower) | (series > upper)).sum()
        outlier_ratio = round(float(outlier_count / len(series)), 4)
        
        if outlier_ratio > 0.005:  # Only report features with meaningful outliers
            features.append({
                "feature": col,
                "outlier_ratio": outlier_ratio,
            })
    
    # Sort by outlier ratio descending
    features.sort(key=lambda x: x["outlier_ratio"], reverse=True)
    
    return {
        "method": "iqr",
        "features": features,
    }
