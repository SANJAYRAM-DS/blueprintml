"""
FastAPI Backend for ML Pipeline Blueprint Generator

Endpoints:
  POST /api/upload          — Upload dataset, run ingestion + EDA
  GET  /api/eda/{job_id}    — Retrieve EDA result for visualizations
  POST /api/pipeline/{job_id} — Generate pipeline blueprint + reasoning
  GET  /api/pipeline/{job_id}/blueprint — Get blueprint JSON
  GET  /api/pipeline/{job_id}/reasoning — Get reasoning markdown
  GET  /api/jobs            — List all jobs
"""

import sys
import os
import json
import uuid
import shutil
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse

# ── Path setup ───────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
SRC_DIR  = BASE_DIR / "src"
sys.path.insert(0, str(BASE_DIR))

from src.ingestion.loader    import load_dataset
from src.ingestion.validator import validate_dataset
from src.eda.engine          import EDAEngine
from src.policy.engine       import PolicyEngine
from src.pipeline.generator  import PipelineGenerator
from src.reasoning.engine    import ReasoningEngine

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="ML Pipeline Blueprint Generator", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files (CSS, JS)
FRONTEND_DIR = BASE_DIR / "frontend"
app.mount("/frontend", StaticFiles(directory=str(FRONTEND_DIR)), name="frontend")

# In-memory job store (good enough for local use)
JOBS: dict[str, dict] = {}

UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# ── Helpers ──────────────────────────────────────────────────────────────────

def _job_output_dir(job_id: str) -> Path:
    d = OUTPUT_DIR / job_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    html = (BASE_DIR / "frontend" / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(html)


@app.post("/api/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    target_column: str = Form(...),
    sample_size: Optional[int] = Form(None),
):
    """Upload a dataset and immediately run EDA."""
    job_id = uuid.uuid4().hex[:10]
    
    # Save uploaded file
    suffix = Path(file.filename).suffix or ".csv"
    saved_path = UPLOAD_DIR / f"{job_id}{suffix}"
    content = await file.read()
    saved_path.write_bytes(content)

    JOBS[job_id] = {
        "job_id": job_id,
        "filename": file.filename,
        "target_column": target_column,
        "status": "ingesting",
        "created_at": _now(),
    }

    try:
        # ── Phase 1: Ingestion ────────────────────────────────────────────
        df, metadata = load_dataset(
            str(saved_path),
            target_column=target_column,
            sample_size=sample_size,
        )
        validation = validate_dataset(df, target_column)
        if not validation.passed:
            JOBS[job_id]["status"] = "failed"
            JOBS[job_id]["error"] = " | ".join(validation.errors)
            raise HTTPException(status_code=422, detail={
                "errors": validation.errors,
                "warnings": validation.warnings,
            })

        JOBS[job_id]["metadata"] = metadata
        JOBS[job_id]["validation_warnings"] = validation.warnings
        JOBS[job_id]["status"] = "eda_running"

        # ── Phase 2: EDA ─────────────────────────────────────────────────
        eda_engine  = EDAEngine(df, target_column, metadata)
        eda_result  = eda_engine.run()

        out_dir = _job_output_dir(job_id)
        eda_path = out_dir / "eda_result.json"
        eda_path.write_text(json.dumps(eda_result, indent=2, default=str), encoding="utf-8")

        JOBS[job_id]["status"]      = "eda_complete"
        JOBS[job_id]["eda_path"]    = str(eda_path)
        JOBS[job_id]["eda_result"]  = eda_result   # keep in memory for speed

        return JSONResponse({
            "job_id": job_id,
            "status": "eda_complete",
            "metadata": metadata,
            "eda_summary": _eda_summary(eda_result),
            "warnings": validation.warnings,
        })

    except HTTPException:
        raise
    except Exception as exc:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"]  = str(exc)
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/eda/{job_id}")
async def get_eda(job_id: str):
    """Return full EDA JSON for visualization rendering."""
    job = _get_job(job_id)
    if "eda_result" not in job:
        raise HTTPException(404, "EDA not yet complete")
    return JSONResponse(job["eda_result"])


@app.post("/api/pipeline/{job_id}")
async def generate_pipeline(job_id: str):
    """Run Policy Engine + Pipeline Generator + Reasoning Engine."""
    job = _get_job(job_id)
    if "eda_result" not in job:
        raise HTTPException(400, "EDA must complete before pipeline generation")

    JOBS[job_id]["status"] = "pipeline_running"
    try:
        eda_result = job["eda_result"]

        # ── Phase 3: Policy ───────────────────────────────────────────────
        policy_engine   = PolicyEngine()
        policy_decision = policy_engine.evaluate(eda_result)
        policy_dict     = policy_decision.to_dict()

        if policy_decision.blocked:
            JOBS[job_id]["status"] = "blocked"
            JOBS[job_id]["block_reasons"] = policy_decision.block_reasons
            return JSONResponse({
                "job_id": job_id,
                "status": "blocked",
                "block_reasons": policy_decision.block_reasons,
            }, status_code=409)

        # ── Phase 4: Pipeline ─────────────────────────────────────────────
        pipeline_gen = PipelineGenerator(eda_result, policy_dict)
        blueprint    = pipeline_gen.generate()

        # ── Phase 5: Reasoning ────────────────────────────────────────────
        reasoning_engine = ReasoningEngine(eda_result, policy_dict, blueprint)
        reasoning_md     = reasoning_engine.generate()

        # Save outputs
        out_dir = _job_output_dir(job_id)
        (out_dir / "policy_decision.json").write_text(
            json.dumps(policy_dict, indent=2), encoding="utf-8")
        (out_dir / "pipeline_blueprint.json").write_text(
            json.dumps(blueprint, indent=2), encoding="utf-8")
        (out_dir / "pipeline_reasoning.md").write_text(
            reasoning_md, encoding="utf-8")

        JOBS[job_id].update({
            "status":        "complete",
            "policy":        policy_dict,
            "blueprint":     blueprint,
            "reasoning_md":  reasoning_md,
        })

        return JSONResponse({
            "job_id":   job_id,
            "status":   "complete",
            "pipeline_id": blueprint["pipeline_id"],
            "quality_score": blueprint["pipeline_quality_score"],
            "layers":    len(blueprint["pipeline_layers"]),
            "models":    len(blueprint["model_candidates"]),
            "governance": policy_dict,
        })

    except HTTPException:
        raise
    except Exception as exc:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"]  = str(exc)
        raise HTTPException(500, str(exc))


@app.get("/api/pipeline/{job_id}/blueprint")
async def get_blueprint(job_id: str):
    job = _get_job(job_id)
    if "blueprint" not in job:
        raise HTTPException(404, "Blueprint not generated yet")
    return JSONResponse(job["blueprint"])


@app.get("/api/pipeline/{job_id}/reasoning")
async def get_reasoning(job_id: str):
    job = _get_job(job_id)
    if "reasoning_md" not in job:
        raise HTTPException(404, "Reasoning not generated yet")
    return JSONResponse({"reasoning": job["reasoning_md"]})


@app.get("/api/jobs")
async def list_jobs():
    return JSONResponse([
        {k: v for k, v in j.items()
         if k not in ("eda_result", "blueprint", "reasoning_md", "policy")}
        for j in JOBS.values()
    ])


@app.get("/api/job/{job_id}")
async def get_job_status(job_id: str):
    job = _get_job(job_id)
    return JSONResponse({k: v for k, v in job.items()
                         if k not in ("eda_result", "blueprint", "reasoning_md", "policy")})


# ── Internal helpers ──────────────────────────────────────────────────────────

def _get_job(job_id: str) -> dict:
    if job_id not in JOBS:
        raise HTTPException(404, f"Job '{job_id}' not found")
    return JOBS[job_id]


def _eda_summary(eda: dict) -> dict:
    """Return a compact EDA summary for the frontend dashboard."""
    ds  = eda.get("dataset_profile", {})
    tgt = eda.get("target_profile", {})
    gst = eda.get("global_statistics", {})
    return {
        "rows":            ds.get("rows", 0),
        "columns":         ds.get("columns", 0),
        "memory_mb":       ds.get("memory_mb", 0),
        "task_type":       tgt.get("task_type", "unknown"),
        "target_column":   tgt.get("target_column", ""),
        "imbalance":       tgt.get("imbalance_severity", "none"),
        "class_ratio":     tgt.get("class_ratio"),
        "numeric_cols":    gst.get("numeric_columns", 0),
        "categorical_cols":gst.get("categorical_columns", 0),
        "datetime_cols":   gst.get("datetime_columns", 0),
        "missing_ratio":   gst.get("total_missing_ratio", 0),
        "duplicate_ratio": gst.get("duplicate_rows_ratio", 0),
        "quality_flags":   eda.get("data_quality_flags", []),
        "leakage_score":   eda.get("leakage_risk", {}).get("risk_score", 0),
        "pii_count":       len(eda.get("pii_detection", {}).get("detected_columns", [])),
        "warnings":        eda.get("system_warnings", []),
        "high_corr_count": len(eda.get("correlations", {}).get("high_correlations", [])),
        "outlier_features":len(eda.get("outliers", {}).get("features", [])),
        "missing_cols":    len(eda.get("missing_analysis", {}).get("missing_columns", [])),
        "feature_hints":   len(eda.get("feature_hints", [])),
    }
