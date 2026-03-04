"""
PII Detection Module

Detects personally identifiable information (PII) columns
using column name heuristics and value pattern matching.
"""

import re
import pandas as pd


# PII type patterns
PII_PATTERNS = {
    "email": {
        "name_keywords": ["email", "e_mail", "mail"],
        "value_regex": r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    },
    "phone": {
        "name_keywords": ["phone", "tel", "mobile", "cell", "contact_number"],
        "value_regex": r'^[\+]?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}$',
    },
    "ssn": {
        "name_keywords": ["ssn", "social_security", "sin"],
        "value_regex": r'^\d{3}-\d{2}-\d{4}$',
    },
    "address": {
        "name_keywords": ["address", "street", "zip", "postal"],
        "value_regex": None,
    },
    "name": {
        "name_keywords": ["first_name", "last_name", "full_name", "customer_name",
                          "firstname", "lastname", "fullname"],
        "value_regex": None,
    },
    "ip_address": {
        "name_keywords": ["ip_addr", "ip_address", "ipaddress"],
        "value_regex": r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$',
    },
    "credit_card": {
        "name_keywords": ["credit_card", "card_number", "cc_number"],
        "value_regex": r'^\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}$',
    },
}


def detect_pii(df: pd.DataFrame) -> dict:
    """
    Detect PII columns using name heuristics and value pattern matching.
    
    Value-based regex matching is only applied to string/object columns,
    NOT to numeric columns (to avoid false positives).
    
    Returns:
        PII detection dictionary following eda_schema.json.
    """
    detected = []
    
    for col in df.columns:
        col_lower = col.lower().replace(" ", "_")
        is_string_col = pd.api.types.is_object_dtype(df[col])
        
        for pii_type, patterns in PII_PATTERNS.items():
            # Check column name
            name_match = any(
                kw in col_lower for kw in patterns["name_keywords"]
            )
            
            # Check value patterns ONLY for string columns
            value_match = False
            if patterns["value_regex"] and not name_match and is_string_col:
                sample = df[col].dropna().astype(str).head(50)
                if len(sample) > 0:
                    match_ratio = sample.str.match(
                        patterns["value_regex"]
                    ).mean()
                    value_match = match_ratio > 0.5
            
            if name_match or value_match:
                detected.append({
                    "column": col,
                    "type": pii_type,
                })
                break  # Only assign one PII type per column
    
    return {
        "detected_columns": detected,
    }

