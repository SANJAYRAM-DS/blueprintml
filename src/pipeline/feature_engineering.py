"""
Feature Engineering Decision Module

Determines feature engineering steps based on EDA results.
Generates pipeline layer components for data transformation.
"""


def generate_feature_engineering(
    eda_json: dict,
    blocked_features: list[str],
) -> list[dict]:
    """
    Generate feature engineering pipeline layers based on EDA.
    
    Returns:
        List of pipeline layer dicts for feature engineering.
    """
    layers = []
    columns = eda_json.get("columns", [])
    target = eda_json.get("target_profile", {}).get("target_column", "")
    
    # Layer: Missing Value Handling
    missing_components = _missing_value_components(eda_json, blocked_features)
    if missing_components:
        layers.append({
            "layer_name": "missing_value_handling",
            "purpose": "Handle missing values using appropriate strategies",
            "components": missing_components,
            "recommended_tools": ["sklearn.impute.SimpleImputer", "pandas"],
            "reasoning": _missing_reasoning(eda_json),
            "confidence": 0.95,
        })
    
    # Layer: Feature Encoding
    encoding_components = _encoding_components(columns, target, blocked_features)
    if encoding_components:
        layers.append({
            "layer_name": "feature_encoding",
            "purpose": "Encode categorical features for model consumption",
            "components": encoding_components,
            "recommended_tools": [
                "sklearn.preprocessing.OneHotEncoder",
                "sklearn.preprocessing.LabelEncoder",
                "category_encoders",
            ],
            "reasoning": _encoding_reasoning(columns, blocked_features),
            "confidence": 0.90,
        })
    
    # Layer: Feature Scaling
    scaling_components = _scaling_components(columns, target, blocked_features)
    if scaling_components:
        layers.append({
            "layer_name": "feature_scaling",
            "purpose": "Scale numeric features for model stability",
            "components": scaling_components,
            "recommended_tools": [
                "sklearn.preprocessing.StandardScaler",
                "sklearn.preprocessing.RobustScaler",
            ],
            "reasoning": _scaling_reasoning(columns),
            "confidence": 0.92,
        })
    
    # Layer: Outlier Treatment
    outlier_components = _outlier_components(eda_json, blocked_features)
    if outlier_components:
        layers.append({
            "layer_name": "outlier_treatment",
            "purpose": "Handle outliers to reduce noise",
            "components": outlier_components,
            "recommended_tools": ["scipy.stats", "numpy"],
            "reasoning": "Outliers detected in numeric features via IQR method. "
                         "Applying appropriate treatment to reduce noise.",
            "confidence": 0.85,
        })
    
    # Layer: Imbalance Handling
    imbalance_layer = _imbalance_components(eda_json)
    if imbalance_layer:
        layers.append(imbalance_layer)
    
    return layers


def _missing_value_components(eda_json: dict, blocked: list[str]) -> list[str]:
    """Generate missing value handling components."""
    components = []
    missing = eda_json.get("missing_analysis", {}).get("missing_columns", [])
    
    strategies_used = set()
    for mc in missing:
        col = mc["column"]
        if col in blocked:
            continue
        strategy = mc.get("recommended_strategy", "median_imputation")
        strategies_used.add(strategy)
    
    for strategy in strategies_used:
        components.append(strategy)
    
    return components


def _missing_reasoning(eda_json: dict) -> str:
    """Generate reasoning for missing value handling."""
    missing = eda_json.get("missing_analysis", {}).get("missing_columns", [])
    if not missing:
        return "No missing values detected."
    
    parts = []
    for mc in missing[:5]:
        parts.append(
            f"{mc['column']} ({mc['missing_ratio']:.1%} missing → {mc['recommended_strategy']})"
        )
    
    return "Missing value strategies: " + "; ".join(parts)


def _encoding_components(
    columns: list[dict], target: str, blocked: list[str]
) -> list[str]:
    """Generate encoding components."""
    components = set()
    
    for col in columns:
        name = col.get("name", "")
        if name == target or name in blocked:
            continue
        
        if col.get("semantic_type") == "categorical":
            encodings = col.get("suggested_encoding", [])
            for enc in encodings:
                components.add(enc)
    
    return sorted(components)


def _encoding_reasoning(columns: list[dict], blocked: list[str]) -> str:
    """Generate reasoning for encoding choices."""
    parts = []
    for col in columns:
        if col.get("semantic_type") != "categorical":
            continue
        if col.get("name", "") in blocked:
            continue
        
        card = col.get("cardinality_level", "unknown")
        encodings = col.get("suggested_encoding", [])
        if encodings:
            parts.append(
                f"{col['name']} ({card} cardinality → {encodings[0]})"
            )
    
    if not parts:
        return "No categorical features require encoding."
    
    return "Encoding decisions: " + "; ".join(parts[:8])


def _scaling_components(
    columns: list[dict], target: str, blocked: list[str]
) -> list[str]:
    """Generate scaling components."""
    components = set()
    
    for col in columns:
        name = col.get("name", "")
        if name == target or name in blocked:
            continue
        
        if col.get("semantic_type") == "numeric":
            transformations = col.get("suggested_transformations", [])
            for t in transformations:
                if t in ("standard_scaler", "log_transform", "winsorize", "clip_outliers"):
                    components.add(t)
    
    return sorted(components)


def _scaling_reasoning(columns: list[dict]) -> str:
    """Generate reasoning for scaling choices."""
    skewed = []
    normal = []
    for col in columns:
        if col.get("semantic_type") != "numeric":
            continue
        skewness = col.get("summary", {}).get("skewness", 0)
        if abs(skewness) > 2:
            skewed.append(col["name"])
        else:
            normal.append(col["name"])
    
    parts = []
    if skewed:
        parts.append(f"Highly skewed features ({', '.join(skewed[:3])}) → log_transform")
    if normal:
        parts.append(f"Normal features → standard_scaler")
    
    return "; ".join(parts) if parts else "Standard scaling applied to numeric features."


def _outlier_components(eda_json: dict, blocked: list[str]) -> list[str]:
    """Generate outlier treatment components."""
    components = []
    outliers = eda_json.get("outliers", {}).get("features", [])
    
    for out in outliers:
        feat = out["feature"]
        if feat in blocked:
            continue
        ratio = out["outlier_ratio"]
        if ratio > 0.05:
            components.append(f"winsorize_{feat}")
        elif ratio > 0.01:
            components.append(f"clip_{feat}")
    
    return components


def _imbalance_components(eda_json: dict) -> dict | None:
    """Generate imbalance handling layer if needed."""
    target = eda_json.get("target_profile", {})
    severity = target.get("imbalance_severity", "none")
    class_ratio = target.get("class_ratio", 0.5)
    
    if severity == "none":
        return None
    
    components = []
    reasoning = ""
    
    if severity == "severe":
        components = ["SMOTE", "class_weight_balanced", "stratified_sampling"]
        reasoning = (
            f"Severe class imbalance detected (minority ratio: {class_ratio:.1%}). "
            f"SMOTE oversampling and class weight balancing recommended."
        )
    elif severity == "moderate":
        components = ["class_weight_balanced", "stratified_sampling"]
        reasoning = (
            f"Moderate class imbalance detected (minority ratio: {class_ratio:.1%}). "
            f"Class weight balancing recommended."
        )
    elif severity == "mild":
        components = ["stratified_sampling"]
        reasoning = (
            f"Mild class imbalance detected (minority ratio: {class_ratio:.1%}). "
            f"Stratified sampling sufficient."
        )
    
    return {
        "layer_name": "imbalance_handling",
        "purpose": "Handle class imbalance for fair model training",
        "components": components,
        "recommended_tools": ["imblearn.over_sampling.SMOTE", "sklearn"],
        "reasoning": reasoning,
        "confidence": 0.88,
    }
