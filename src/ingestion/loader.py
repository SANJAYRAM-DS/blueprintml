"""
Data Loader Module

Handles loading datasets from various file formats.
Supports CSV, Excel, Parquet, and JSON formats.
"""

import hashlib
import os
from pathlib import Path
from typing import Optional

import pandas as pd


SUPPORTED_FORMATS = {".csv", ".xlsx", ".xls", ".parquet", ".json", ".tsv"}


def load_dataset(
    file_path: str,
    target_column: Optional[str] = None,
    sample_size: Optional[int] = None,
    encoding: str = "utf-8",
) -> tuple[pd.DataFrame, dict]:
    """
    Load a dataset from file and return DataFrame with metadata.
    
    Args:
        file_path: Path to the dataset file.
        target_column: Name of the target column (optional at load time).
        sample_size: If set, sample this many rows for large datasets.
        encoding: File encoding for CSV files.
    
    Returns:
        Tuple of (DataFrame, metadata_dict).
    
    Raises:
        FileNotFoundError: If file does not exist.
        ValueError: If file format is unsupported.
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")
    
    ext = path.suffix.lower()
    if ext not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported file format: '{ext}'. "
            f"Supported formats: {', '.join(sorted(SUPPORTED_FORMATS))}"
        )
    
    # Load based on format
    if ext == ".csv":
        df = pd.read_csv(file_path, encoding=encoding)
    elif ext == ".tsv":
        df = pd.read_csv(file_path, sep="\t", encoding=encoding)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
    elif ext == ".parquet":
        df = pd.read_parquet(file_path)
    elif ext == ".json":
        df = pd.read_json(file_path)
    else:
        raise ValueError(f"Unsupported format: {ext}")
    
    # Validate target column exists if specified
    if target_column and target_column not in df.columns:
        raise ValueError(
            f"Target column '{target_column}' not found in dataset. "
            f"Available columns: {list(df.columns)}"
        )
    
    # Apply sampling if dataset is large
    sampling_applied = False
    original_rows = len(df)
    if sample_size and len(df) > sample_size:
        df = df.sample(n=sample_size, random_state=42).reset_index(drop=True)
        sampling_applied = True
    
    # Compute dataset hash for reproducibility
    dataset_hash = _compute_hash(file_path)
    
    # Build metadata
    metadata = {
        "file_path": str(path.resolve()),
        "file_name": path.name,
        "file_format": ext.lstrip("."),
        "file_size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "original_rows": original_rows,
        "rows": len(df),
        "columns": len(df.columns),
        "memory_mb": round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2),
        "sampling_applied": sampling_applied,
        "dataset_hash": dataset_hash,
    }
    
    return df, metadata


def _compute_hash(file_path: str, chunk_size: int = 8192) -> str:
    """Compute SHA-256 hash of the first 1MB of a file for identification."""
    sha = hashlib.sha256()
    bytes_read = 0
    max_bytes = 1024 * 1024  # 1MB
    with open(file_path, "rb") as f:
        while bytes_read < max_bytes:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            sha.update(chunk)
            bytes_read += len(chunk)
    return sha.hexdigest()[:12]
