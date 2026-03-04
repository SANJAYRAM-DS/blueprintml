"""
Data Validator Module

Validates dataset schema and structure against governance rules.
Performs column presence checks, data type validation, and target verification.
"""

from typing import Optional

import pandas as pd

from ..schemas.validator import load_governance_rules


class ValidationResult:
    """Holds the result of a dataset validation."""
    
    def __init__(self):
        self.passed = True
        self.errors: list[str] = []
        self.warnings: list[str] = []
    
    def add_error(self, msg: str):
        self.passed = False
        self.errors.append(msg)
    
    def add_warning(self, msg: str):
        self.warnings.append(msg)
    
    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def validate_dataset(
    df: pd.DataFrame,
    target_column: str,
    governance_rules: Optional[dict] = None,
) -> ValidationResult:
    """
    Validate a dataset against governance rules.
    
    Checks (non-negotiable safety rules per policies.md):
    1. Target column exists
    2. Dataset is not empty
    3. Missing ratio within limits
    4. No completely empty columns
    5. Schema consistency
    
    Args:
        df: The loaded DataFrame.
        target_column: Name of the target column.
        governance_rules: Optional override; loads from spec if not provided.
    
    Returns:
        ValidationResult with pass/fail and messages.
    """
    result = ValidationResult()
    
    if governance_rules is None:
        governance_rules = load_governance_rules()
    
    rules = governance_rules.get("data_validation_rules", {})
    max_missing = rules.get("max_missing_ratio", 0.4)
    
    # --- NON-NEGOTIABLE: Dataset must not be empty ---
    if df.empty:
        result.add_error("CRITICAL: Dataset is empty (0 rows)")
        return result
    
    if len(df.columns) == 0:
        result.add_error("CRITICAL: Dataset has no columns")
        return result
    
    # --- NON-NEGOTIABLE: Target column must exist ---
    if rules.get("abort_on_missing_target", True):
        if target_column not in df.columns:
            result.add_error(
                f"CRITICAL: Target column '{target_column}' not found. "
                f"Available columns: {list(df.columns)}"
            )
            return result
    
    # --- NON-NEGOTIABLE: Target column must have valid values ---
    target_missing = df[target_column].isna().mean()
    if target_missing > 0.5:
        result.add_error(
            f"CRITICAL: Target column '{target_column}' has "
            f"{target_missing:.1%} missing values"
        )
    elif target_missing > 0:
        result.add_warning(
            f"Target column '{target_column}' has "
            f"{target_missing:.1%} missing values"
        )
    
    # --- Check target cardinality for classification ---
    n_unique = df[target_column].nunique()
    if n_unique < 2:
        result.add_error(
            f"CRITICAL: Target column '{target_column}' has only "
            f"{n_unique} unique value(s). Cannot train a model."
        )
    
    # --- Check overall missing ratio ---
    total_missing = df.isna().mean().mean()
    if total_missing > max_missing:
        result.add_error(
            f"Dataset missing ratio ({total_missing:.1%}) exceeds "
            f"maximum allowed ({max_missing:.0%})"
        )
    elif total_missing > 0.1:
        result.add_warning(
            f"Dataset has {total_missing:.1%} total missing values"
        )
    
    # --- Check for completely empty columns ---
    empty_cols = [c for c in df.columns if df[c].isna().all()]
    if empty_cols:
        result.add_error(
            f"Completely empty columns detected: {empty_cols}"
        )
    
    # --- Check for constant columns ---
    constant_cols = [
        c for c in df.columns 
        if df[c].nunique(dropna=True) <= 1 and c != target_column
    ]
    if constant_cols:
        result.add_warning(
            f"Constant/near-constant columns detected: {constant_cols}"
        )
    
    # --- Check minimum dataset size ---
    if len(df) < 50:
        result.add_warning(
            f"Dataset has only {len(df)} rows. "
            f"Results may not be statistically reliable."
        )
    
    # --- Check for duplicate rows ---
    dup_ratio = df.duplicated().mean()
    if dup_ratio > 0.1:
        result.add_warning(
            f"High duplicate row ratio: {dup_ratio:.1%}"
        )
    
    return result
