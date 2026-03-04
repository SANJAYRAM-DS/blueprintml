"""
Statistical Profiler Module

Generates per-column statistical profiles including:
- Basic statistics (mean, median, std, min, max)
- Distribution metrics (skewness, kurtosis)
- Unique ratios and cardinality levels
- Suggested transformations and encodings
"""

import pandas as pd
import numpy as np
from typing import Optional


def profile_columns(df: pd.DataFrame, target_column: str) -> list[dict]:
    """
    Generate a statistical profile for each column.
    
    Returns:
        List of column profile dictionaries following eda_schema.json.
    """
    profiles = []
    
    for col in df.columns:
        profile = _profile_single_column(df, col, target_column)
        profiles.append(profile)
    
    return profiles


def _profile_single_column(
    df: pd.DataFrame, col: str, target_column: str
) -> dict:
    """Profile a single column."""
    series = df[col]
    n_rows = len(df)
    
    missing_ratio = round(series.isna().mean(), 4)
    unique_count = series.nunique(dropna=True)
    unique_ratio = round(unique_count / max(n_rows, 1), 4)
    
    # Determine semantic type
    semantic_type = _infer_semantic_type(series, col, unique_ratio)
    data_type = _get_data_type(series)
    
    profile = {
        "name": col,
        "data_type": data_type,
        "semantic_type": semantic_type,
        "missing_ratio": missing_ratio,
        "unique_ratio": unique_ratio,
        "unique_count": unique_count,
    }
    
    if semantic_type == "numeric":
        profile.update(_numeric_profile(series))
    elif semantic_type == "categorical":
        profile.update(_categorical_profile(series))
    elif semantic_type == "datetime":
        profile["suggested_transformations"] = ["extract_year", "extract_month", "extract_dayofweek"]
    elif semantic_type == "identifier":
        profile["suggested_transformations"] = ["drop"]
    
    return profile


def _infer_semantic_type(
    series: pd.Series, col_name: str, unique_ratio: float
) -> str:
    """Infer the semantic type of a column."""
    col_lower = col_name.lower()
    
    # Check for identifier columns
    id_keywords = ["_id", "id_", "identifier", "index", "key"]
    if any(kw in col_lower for kw in id_keywords) and unique_ratio > 0.9:
        return "identifier"
    
    # Check datetime
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    
    # Try parsing as datetime
    if pd.api.types.is_object_dtype(series):
        sample = series.dropna().head(20)
        if len(sample) > 0:
            try:
                parsed = pd.to_datetime(sample, format="mixed")
                if parsed.notna().all():
                    return "datetime"
            except (ValueError, TypeError):
                pass
    
    # Numeric
    if pd.api.types.is_numeric_dtype(series):
        # If numeric but very few unique values, treat as categorical
        if series.nunique(dropna=True) <= 10:
            return "categorical"
        return "numeric"
    
    # Text vs categorical
    if pd.api.types.is_object_dtype(series):
        avg_len = series.dropna().astype(str).str.len().mean()
        if avg_len > 50:
            return "text"
        return "categorical"
    
    return "categorical"


def _get_data_type(series: pd.Series) -> str:
    """Get the pandas data type as a string."""
    dtype = series.dtype
    if pd.api.types.is_integer_dtype(dtype):
        return "int"
    elif pd.api.types.is_float_dtype(dtype):
        return "float"
    elif pd.api.types.is_bool_dtype(dtype):
        return "bool"
    elif pd.api.types.is_datetime64_any_dtype(dtype):
        return "datetime"
    elif pd.api.types.is_object_dtype(dtype):
        return "string"
    return str(dtype)


def _numeric_profile(series: pd.Series) -> dict:
    """Generate profile for numeric columns."""
    non_null = series.dropna()
    
    if len(non_null) == 0:
        return {
            "summary": {},
            "outlier_ratio": 0.0,
            "suggested_transformations": [],
        }
    
    # Basic stats
    summary = {
        "mean": round(float(non_null.mean()), 4),
        "median": round(float(non_null.median()), 4),
        "std": round(float(non_null.std()), 4),
        "min": round(float(non_null.min()), 4),
        "max": round(float(non_null.max()), 4),
        "skewness": round(float(non_null.skew()), 4),
        "kurtosis": round(float(non_null.kurtosis()), 4),
    }
    
    # Outlier detection (IQR method)
    q1 = non_null.quantile(0.25)
    q3 = non_null.quantile(0.75)
    iqr = q3 - q1
    if iqr > 0:
        outlier_mask = (non_null < q1 - 1.5 * iqr) | (non_null > q3 + 1.5 * iqr)
        outlier_ratio = round(float(outlier_mask.mean()), 4)
    else:
        outlier_ratio = 0.0
    
    # Suggest transformations
    transformations = []
    skewness = abs(summary["skewness"])
    
    if skewness > 2:
        transformations.append("log_transform")
    if skewness > 1:
        transformations.append("standard_scaler")
    else:
        transformations.append("standard_scaler")
    
    if outlier_ratio > 0.05:
        transformations.append("winsorize")
    elif outlier_ratio > 0.02:
        transformations.append("clip_outliers")
    
    return {
        "summary": summary,
        "outlier_ratio": outlier_ratio,
        "suggested_transformations": transformations,
    }


def _categorical_profile(series: pd.Series) -> dict:
    """Generate profile for categorical columns."""
    non_null = series.dropna()
    unique_count = non_null.nunique()
    
    # Cardinality level
    if unique_count <= 5:
        cardinality = "low"
    elif unique_count <= 50:
        cardinality = "medium"
    else:
        cardinality = "high"
    
    # Top categories
    top = non_null.value_counts().head(10)
    top_categories = [
        {"value": str(val), "count": int(cnt)}
        for val, cnt in top.items()
    ]
    
    # Suggest encoding
    encodings = []
    if cardinality == "low":
        encodings.append("one_hot_encoding")
    elif cardinality == "medium":
        encodings.append("label_encoding")
        encodings.append("target_encoding")
    else:
        encodings.append("target_encoding")
        encodings.append("frequency_encoding")
    
    return {
        "cardinality_level": cardinality,
        "top_categories": top_categories,
        "suggested_encoding": encodings,
    }
