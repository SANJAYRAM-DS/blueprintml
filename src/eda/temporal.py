"""
Temporal Analysis Module

Detects datetime columns and analyzes temporal patterns.
Recommends appropriate data splitting strategies
(time-series split vs random split) to prevent leakage.
"""

import pandas as pd
import numpy as np


def analyze_temporal(
    df: pd.DataFrame,
    column_profiles: list[dict],
) -> dict:
    """
    Perform temporal analysis following eda_schema.json.
    
    Returns:
        Temporal analysis dictionary.
    """
    # Find datetime columns from profiles
    dt_columns = [
        p["name"] for p in column_profiles
        if p.get("semantic_type") == "datetime"
    ]
    
    if not dt_columns:
        return {
            "time_column_detected": False,
            "time_column": None,
            "seasonality_detected": False,
            "recommended_split": "stratified_random",
        }
    
    # Use the first detected datetime column as primary
    time_col = dt_columns[0]
    
    # Try to convert to datetime
    try:
        dt_series = pd.to_datetime(df[time_col], errors="coerce")
        dt_valid = dt_series.dropna()
    except Exception:
        return {
            "time_column_detected": True,
            "time_column": time_col,
            "seasonality_detected": False,
            "recommended_split": "time_series_split",
        }
    
    # Check for seasonality (basic: check if month distribution is uneven)
    seasonality_detected = False
    if len(dt_valid) > 100:
        months = dt_valid.dt.month
        month_counts = months.value_counts()
        if len(month_counts) >= 4:
            cv = month_counts.std() / month_counts.mean()
            seasonality_detected = cv > 0.3
    
    return {
        "time_column_detected": True,
        "time_column": time_col,
        "seasonality_detected": seasonality_detected,
        "recommended_split": "time_series_split",
    }
