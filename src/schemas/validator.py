"""
Schema Validator Module

Validates JSON outputs against their respective JSON Schema contracts.
Ensures all system artifacts conform to specification files.
"""

import json
import os
from pathlib import Path
from typing import Any

import jsonschema
from jsonschema import ValidationError, Draft7Validator


SPECS_DIR = Path(__file__).resolve().parent.parent.parent / "specs"


def _load_schema(schema_name: str) -> dict:
    """Load a JSON schema file from the specs directory."""
    schema_path = SPECS_DIR / schema_name
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema file not found: {schema_path}")
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_eda_output(eda_json: dict) -> list[str]:
    """
    Validate EDA JSON output against eda_schema.json.
    
    Returns:
        List of validation error messages. Empty list means valid.
    """
    schema = _load_schema("eda_schema.json")
    return _validate(eda_json, schema)


def validate_pipeline_blueprint(pipeline_json: dict) -> list[str]:
    """
    Validate pipeline blueprint against pipeline_schema.json.
    
    Returns:
        List of validation error messages. Empty list means valid.
    """
    schema = _load_schema("pipeline_schema.json")
    return _validate(pipeline_json, schema)


def _validate(data: dict, schema: dict) -> list[str]:
    """Run JSON Schema validation and return list of error messages."""
    validator = Draft7Validator(schema)
    errors = []
    for error in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
        path = " -> ".join(str(p) for p in error.absolute_path)
        location = f" at '{path}'" if path else ""
        errors.append(f"{error.message}{location}")
    return errors


def load_governance_rules() -> dict:
    """Load governance rules configuration."""
    return _load_schema("governance_rules.json")


def load_monitoring_config() -> dict:
    """Load monitoring configuration."""
    return _load_schema("monitoring_config.json")


def load_retraining_config() -> dict:
    """Load retraining policy configuration."""
    return _load_schema("retraining_config.json")


def load_logging_config() -> dict:
    """Load logging configuration."""
    return _load_schema("logging_config.json")
