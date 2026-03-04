"""
Model Selection Module

Selects candidate models based on:
- Dataset size
- Feature types
- Class imbalance
- Latency requirements
- Governance complexity constraints
"""


def select_models(
    eda_json: dict,
    policy_decision: dict,
) -> list[dict]:
    """
    Select candidate models based on EDA and governance constraints.
    
    Returns:
        List of model candidate dicts with name, reason, rank.
    """
    dataset = eda_json.get("dataset_profile", {})
    target = eda_json.get("target_profile", {})
    global_stats = eda_json.get("global_statistics", {})
    constraints = policy_decision.get("constraints", [])
    
    rows = dataset.get("rows", 0)
    task_type = target.get("task_type", "classification")
    imbalance = target.get("imbalance_severity", "none")
    n_numeric = global_stats.get("numeric_columns", 0)
    n_categorical = global_stats.get("categorical_columns", 0)
    
    # Check complexity constraints
    allow_deep = not any("deep" in c.lower() or "neural" in c.lower() for c in constraints)
    max_depth = 12  # default
    for c in constraints:
        if "tree depth" in c.lower():
            try:
                max_depth = int(c.split("capped at")[-1].strip())
            except (ValueError, IndexError):
                pass
    
    candidates = []
    
    if task_type == "classification":
        candidates = _classification_models(
            rows, n_numeric, n_categorical, imbalance, allow_deep, max_depth
        )
    elif task_type == "regression":
        candidates = _regression_models(
            rows, n_numeric, n_categorical, allow_deep, max_depth
        )
    
    # Add hyperparameter search config
    for candidate in candidates:
        candidate["hyperparameter_search"] = _get_hyperparam_config(
            candidate["model_name"], max_depth
        )
    
    return candidates


def _classification_models(
    rows: int,
    n_numeric: int,
    n_categorical: int,
    imbalance: str,
    allow_deep: bool,
    max_depth: int,
) -> list[dict]:
    """Select classification model candidates."""
    candidates = []
    rank = 1
    
    # Logistic Regression — always a good baseline
    candidates.append({
        "model_name": "logistic_regression",
        "reason": "Strong interpretable baseline for classification. "
                  "Works well with linear relationships.",
        "rank": rank,
    })
    rank += 1
    
    # Random Forest — good for mixed feature types
    if rows >= 500:
        reason = "Handles nonlinear relationships and mixed feature types well."
        if n_categorical > n_numeric:
            reason += " Effective with categorical-heavy datasets."
        candidates.append({
            "model_name": "random_forest",
            "reason": reason,
            "rank": rank,
        })
        rank += 1
    
    # Gradient Boosting (XGBoost/LightGBM) — top performer for tabular
    if rows >= 1000:
        candidates.append({
            "model_name": "xgboost",
            "reason": "State-of-the-art for tabular data. "
                      "Handles imbalance and nonlinearity effectively.",
            "rank": rank,
        })
        rank += 1
        
        candidates.append({
            "model_name": "lightgbm",
            "reason": "Fast gradient boosting with native categorical support. "
                      "Efficient for medium-to-large datasets.",
            "rank": rank,
        })
        rank += 1
    
    # SVM — for smaller datasets
    if rows < 10000:
        candidates.append({
            "model_name": "svm",
            "reason": "Effective for small-to-medium datasets with clear margins.",
            "rank": rank,
        })
        rank += 1
    
    # Neural Network — only if allowed and dataset is large enough
    if allow_deep and rows >= 50000:
        candidates.append({
            "model_name": "neural_network",
            "reason": "Dataset large enough for deep learning. "
                      "May capture complex nonlinear patterns.",
            "rank": rank,
        })
        rank += 1
    
    return candidates


def _regression_models(
    rows: int,
    n_numeric: int,
    n_categorical: int,
    allow_deep: bool,
    max_depth: int,
) -> list[dict]:
    """Select regression model candidates."""
    candidates = []
    rank = 1
    
    # Linear Regression
    candidates.append({
        "model_name": "linear_regression",
        "reason": "Interpretable baseline for regression.",
        "rank": rank,
    })
    rank += 1
    
    # Ridge/Lasso
    candidates.append({
        "model_name": "ridge_regression",
        "reason": "Regularized linear model to prevent overfitting.",
        "rank": rank,
    })
    rank += 1
    
    # Random Forest Regressor
    if rows >= 500:
        candidates.append({
            "model_name": "random_forest_regressor",
            "reason": "Handles nonlinear relationships in regression tasks.",
            "rank": rank,
        })
        rank += 1
    
    # Gradient Boosting Regressor
    if rows >= 1000:
        candidates.append({
            "model_name": "xgboost_regressor",
            "reason": "Top performer for tabular regression tasks.",
            "rank": rank,
        })
        rank += 1
    
    return candidates


def _get_hyperparam_config(model_name: str, max_depth: int) -> dict:
    """Get hyperparameter search configuration for a model."""
    configs = {
        "logistic_regression": {
            "method": "grid_search",
            "param_grid": {
                "C": [0.01, 0.1, 1.0, 10.0],
                "penalty": ["l1", "l2"],
                "solver": ["liblinear", "saga"],
            },
        },
        "random_forest": {
            "method": "random_search",
            "param_grid": {
                "n_estimators": [100, 200, 500],
                "max_depth": [6, 8, min(10, max_depth)],
                "min_samples_split": [2, 5, 10],
                "min_samples_leaf": [1, 2, 4],
            },
        },
        "xgboost": {
            "method": "random_search",
            "param_grid": {
                "n_estimators": [100, 200, 500],
                "max_depth": [4, 6, min(8, max_depth)],
                "learning_rate": [0.01, 0.05, 0.1],
                "subsample": [0.7, 0.8, 0.9],
                "colsample_bytree": [0.7, 0.8, 0.9],
            },
        },
        "lightgbm": {
            "method": "random_search",
            "param_grid": {
                "n_estimators": [100, 200, 500],
                "max_depth": [4, 6, min(8, max_depth)],
                "learning_rate": [0.01, 0.05, 0.1],
                "num_leaves": [31, 50, 100],
                "subsample": [0.7, 0.8, 0.9],
            },
        },
        "svm": {
            "method": "grid_search",
            "param_grid": {
                "C": [0.1, 1.0, 10.0],
                "kernel": ["rbf", "linear"],
                "gamma": ["scale", "auto"],
            },
        },
        "neural_network": {
            "method": "random_search",
            "param_grid": {
                "hidden_layers": [[64, 32], [128, 64], [256, 128, 64]],
                "learning_rate": [0.001, 0.01],
                "dropout": [0.2, 0.3, 0.5],
                "epochs": [50, 100],
            },
        },
        "linear_regression": {
            "method": "none",
            "param_grid": {},
        },
        "ridge_regression": {
            "method": "grid_search",
            "param_grid": {
                "alpha": [0.01, 0.1, 1.0, 10.0, 100.0],
            },
        },
        "random_forest_regressor": {
            "method": "random_search",
            "param_grid": {
                "n_estimators": [100, 200, 500],
                "max_depth": [6, 8, min(10, max_depth)],
                "min_samples_split": [2, 5, 10],
            },
        },
        "xgboost_regressor": {
            "method": "random_search",
            "param_grid": {
                "n_estimators": [100, 200, 500],
                "max_depth": [4, 6, min(8, max_depth)],
                "learning_rate": [0.01, 0.05, 0.1],
            },
        },
    }
    
    return configs.get(model_name, {"method": "none", "param_grid": {}})
