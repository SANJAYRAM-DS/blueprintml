"""
ML Pipeline Blueprint Generator — Main CLI Entry Point

Usage:
    python -m src.main <dataset_path> <target_column> [--output-dir ./output]

Example:
    python -m src.main data/churn.csv churn --output-dir ./output

Workflow:
    1. Data Ingestion → Load and validate dataset
    2. EDA Engine    → Produce structured EDA JSON
    3. Policy Engine → Enforce governance constraints
    4. Pipeline Gen  → Generate ML pipeline blueprint
    5. Reasoning     → Generate human-readable explanations

Outputs:
    output/eda_result.json         — EDA JSON (eda_schema.json)
    output/pipeline_blueprint.json — Pipeline blueprint (pipeline_schema.json)
    output/pipeline_reasoning.md   — Design decision explanations
    output/policy_decision.json    — Governance evaluation results
"""

import argparse
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

# Ensure UTF-8 output on Windows
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from .ingestion.loader import load_dataset
from .ingestion.validator import validate_dataset
from .eda.engine import EDAEngine
from .policy.engine import PolicyEngine
from .pipeline.generator import PipelineGenerator
from .reasoning.engine import ReasoningEngine


def main():
    parser = argparse.ArgumentParser(
        description="ML Pipeline Blueprint Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main data/churn.csv churn
  python -m src.main data/housing.csv price --output-dir ./results
  python -m src.main data/iris.csv species --sample-size 5000
        """,
    )
    parser.add_argument(
        "dataset", type=str, help="Path to the dataset file (CSV, Excel, Parquet, JSON)"
    )
    parser.add_argument(
        "target", type=str, help="Name of the target column"
    )
    parser.add_argument(
        "--output-dir", type=str, default="./output",
        help="Output directory for generated artifacts (default: ./output)"
    )
    parser.add_argument(
        "--sample-size", type=int, default=None,
        help="Sample N rows for large datasets (optional)"
    )
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("  ML PIPELINE BLUEPRINT GENERATOR")
    print("=" * 70)
    print(f"  Dataset:  {args.dataset}")
    print(f"  Target:   {args.target}")
    print(f"  Output:   {args.output_dir}")
    print("=" * 70)
    
    # Ensure output directory exists
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # ─── PHASE 1: DATA INGESTION ──────────────────────────────────────
    print("\n[1/5] DATA INGESTION")
    print("─" * 40)
    
    try:
        df, metadata = load_dataset(
            args.dataset,
            target_column=args.target,
            sample_size=args.sample_size,
        )
        print(f"  ✓ Loaded {metadata['rows']:,} rows × {metadata['columns']} columns")
        print(f"  ✓ Memory: {metadata['memory_mb']} MB")
        print(f"  ✓ Format: {metadata['file_format']}")
        print(f"  ✓ Hash:   {metadata['dataset_hash']}")
    except (FileNotFoundError, ValueError) as e:
        print(f"  ✗ INGESTION FAILED: {e}")
        sys.exit(1)
    
    # Validate dataset
    print("\n  Validating dataset...")
    validation = validate_dataset(df, args.target)
    if not validation.passed:
        print(f"  ✗ VALIDATION FAILED:")
        for err in validation.errors:
            print(f"    - {err}")
        sys.exit(1)
    
    if validation.warnings:
        for warn in validation.warnings:
            print(f"  ⚠ {warn}")
    
    print(f"  ✓ Dataset validation passed")
    
    # ─── PHASE 2: EDA ENGINE ──────────────────────────────────────────
    print("\n[2/5] EDA ENGINE")
    print("─" * 40)
    
    eda_engine = EDAEngine(df, args.target, metadata)
    eda_result = eda_engine.run()
    
    # Save EDA JSON
    eda_path = output_dir / "eda_result.json"
    with open(eda_path, "w", encoding="utf-8") as f:
        json.dump(eda_result, f, indent=2, default=str)
    
    print(f"  ✓ EDA completed")
    print(f"  ✓ Columns profiled: {len(eda_result.get('columns', []))}")
    print(f"  ✓ Correlations found: {len(eda_result.get('correlations', {}).get('high_correlations', []))}")
    print(f"  ✓ Outlier features: {len(eda_result.get('outliers', {}).get('features', []))}")
    print(f"  ✓ Missing columns: {len(eda_result.get('missing_analysis', {}).get('missing_columns', []))}")
    print(f"  ✓ Leakage risk: {eda_result.get('leakage_risk', {}).get('risk_score', 0):.2f}")
    print(f"  ✓ PII detected: {len(eda_result.get('pii_detection', {}).get('detected_columns', []))}")
    print(f"  ✓ Quality flags: {len(eda_result.get('data_quality_flags', []))}")
    print(f"  ✓ Saved: {eda_path}")
    
    # ─── PHASE 3: POLICY ENGINE ──────────────────────────────────────
    print("\n[3/5] POLICY ENGINE")
    print("─" * 40)
    
    policy_engine = PolicyEngine()
    policy_decision = policy_engine.evaluate(eda_result)
    policy_dict = policy_decision.to_dict()
    
    # Save policy decision
    policy_path = output_dir / "policy_decision.json"
    with open(policy_path, "w", encoding="utf-8") as f:
        json.dump(policy_dict, f, indent=2)
    
    if policy_decision.blocked:
        print(f"  ✗ PIPELINE BLOCKED:")
        for reason in policy_decision.block_reasons:
            print(f"    - {reason}")
        print(f"\n  Pipeline generation cannot proceed.")
        print(f"  Policy decision saved: {policy_path}")
        sys.exit(1)
    
    print(f"  ✓ Safety rules: PASSED")
    print(f"  ✓ Leakage check: {'PASSED' if policy_dict.get('leakage_check_passed') else 'BLOCKED'}")
    print(f"  ✓ Blocked features: {len(policy_dict.get('blocked_features', []))}")
    print(f"  ✓ Constraints: {len(policy_dict.get('constraints', []))}")
    
    if policy_decision.warnings:
        for warn in policy_decision.warnings:
            print(f"  ⚠ {warn}")
    
    print(f"  ✓ Saved: {policy_path}")
    
    # ─── PHASE 4: PIPELINE GENERATOR ─────────────────────────────────
    print("\n[4/5] PIPELINE GENERATOR")
    print("─" * 40)
    
    pipeline_gen = PipelineGenerator(eda_result, policy_dict)
    blueprint = pipeline_gen.generate()
    
    # Save blueprint
    blueprint_path = output_dir / "pipeline_blueprint.json"
    with open(blueprint_path, "w", encoding="utf-8") as f:
        json.dump(blueprint, f, indent=2)
    
    print(f"  ✓ Pipeline ID: {blueprint.get('pipeline_id')}")
    print(f"  ✓ Problem type: {blueprint.get('problem_type')}")
    print(f"  ✓ Layers: {len(blueprint.get('pipeline_layers', []))}")
    print(f"  ✓ Model candidates: {len(blueprint.get('model_candidates', []))}")
    quality = blueprint.get("pipeline_quality_score", {})
    print(f"  ✓ Quality score: {quality.get('overall', 0):.1%}")
    print(f"  ✓ Saved: {blueprint_path}")
    
    # ─── PHASE 5: REASONING ENGINE ───────────────────────────────────
    print("\n[5/5] REASONING ENGINE")
    print("─" * 40)
    
    reasoning_engine = ReasoningEngine(eda_result, policy_dict, blueprint)
    reasoning_md = reasoning_engine.generate()
    
    # Save reasoning
    reasoning_path = output_dir / "pipeline_reasoning.md"
    with open(reasoning_path, "w", encoding="utf-8") as f:
        f.write(reasoning_md)
    
    print(f"  ✓ Reasoning document generated")
    print(f"  ✓ Saved: {reasoning_path}")
    
    # ─── SUMMARY ─────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("  PIPELINE BLUEPRINT GENERATION COMPLETE")
    print("=" * 70)
    print(f"\n  Output Files:")
    print(f"    📊 EDA Result:          {eda_path}")
    print(f"    🛡️  Policy Decision:     {policy_path}")
    print(f"    🔧 Pipeline Blueprint:  {blueprint_path}")
    print(f"    📝 Design Reasoning:    {reasoning_path}")
    
    # Print quality breakdown
    print(f"\n  Pipeline Quality Score: {quality.get('overall', 0):.1%}")
    print(f"    ├─ Data Validation:      {quality.get('data_validation', 0):.1%}")
    print(f"    ├─ Feature Engineering:  {quality.get('feature_engineering', 0):.1%}")
    print(f"    ├─ Model Selection:      {quality.get('model_selection', 0):.1%}")
    print(f"    ├─ Monitoring Design:    {quality.get('monitoring_design', 0):.1%}")
    print(f"    └─ Governance:           {quality.get('governance_compliance', 0):.1%}")
    
    print(f"\n  ✅ Blueprint is ready for execution by external ML platform.")
    print("=" * 70)


if __name__ == "__main__":
    main()
