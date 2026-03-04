Phase 0 — Planning & Foundations (1–5)
1) Project charter & success metrics

Goal

Solidify scope, KPIs, users, and non-goals.

Method / Tech

Documentation (Notion / Google Docs).

Steps

Define:

User personas

Target users (data scientists, analysts, students)

Core KPIs

Example KPIs:

Time-to-first-EDA < 30s

Schema validation pass rate > 99%

LLM JSON validity > 98%

Pipeline reproducibility

Define constraints:

500MB upload limit

Optional LLM usage

PII protection

deterministic safety rules

Deliverable

Project Charter document.

Acceptance

Stakeholder sign-off.

Effort

Small.

2) Architecture diagram & component list

Goal

Single architecture diagram guiding development.

Method

Draw.io / Figma / Miro.

Architecture Components

Frontend
API Gateway
Upload Service
Ingestion Pipeline
AutoEDA Engine
LLM Orchestrator
Visualization Designer
Pipeline Designer
Policy Engine
Metadata Store
Feature Store
Model Registry
Monitoring System

Steps

Map data flow:

Upload
   ↓
Ingestion
   ↓
Schema Validation
   ↓
AutoEDA Engine
   ↓
EDA JSON
   ↓
Policy Engine
   ↓
LLM Orchestrator
   ↓
Viz Designer + Pipeline Designer
   ↓
Training Pipeline
   ↓
Evaluation
   ↓
Policy Engine
   ↓
Deployment
   ↓
Monitoring
   ↓
Retraining Engine


Deliverable

Architecture diagram + component responsibilities.

Acceptance

Team can map tasks to components.

3) Schema registry & versioning plan

Goal

Strict schema contracts for all generated artifacts.

Schemas

AutoEDAResult
viz_layout_v1
pipeline_design_v1
monitoring_spec
retraining_policy


Method

JSON Schema stored in:

schemas/


Versioning:

v1
v1.1
v2


Steps

Create:

schemas/
   autoeda.schema.json
   viz_layout.schema.json
   pipeline_design.schema.json
   monitoring.schema.json


Add CI validation.

Acceptance

All services validate JSON outputs.

4) Dev environment & repo skeleton

Goal

Create development environment.

Tech

GitHub
Docker
GitHub Actions

Structure

project/

api/
services/
schemas/
prompts/
llm/
infra/
tests/
frontend/


Services:

upload_service
ingestion_service
autoeda_service
llm_orchestrator
viz_generator
pipeline_generator
baseline_runner
drift_detector
retraining_service
policy_engine


Acceptance

CI passes lint + tests.

5) Secrets & deployment plan

Goal

Secure handling of API keys.

Method

Secret manager.

Example:

Vault
AWS Secrets Manager
.env for local dev


Secrets stored:

Groq API keys (10)
DB credentials
S3 credentials
MLflow secrets


Acceptance

No hardcoded secrets.

Phase 1 — Ingestion & Upload (6–9)
6) Resumable file upload service

Goal

Upload datasets up to 500MB.

Tech

FastAPI
S3 / MinIO
Tus protocol or multipart upload.

Steps

POST /upload/start
PUT /upload/chunk
POST /upload/complete


Store file in object store.

Acceptance

400MB upload resumes after interruption.

7) File validation & preview

Goal

Preview dataset before processing.

Tech

DuckDB
Polars

Steps

Detect:

delimiter

schema

sample rows

column types

Endpoint:

GET /upload/{id}/preview


Acceptance

Preview matches file.

8) Virus scan + PII detection

Goal

Prevent malicious or sensitive data leaks.

Tools

ClamAV
Microsoft Presidio

Steps

Run:

malware scan
PII detection


Flag columns:

email
phone
ssn
address


Acceptance

PII flagged before LLM access.

9) Ingestion metadata store

Goal

Track dataset metadata.

Tech

Postgres.

Schema:

dataset_id
file_size
rows
columns
pii_flags
upload_timestamp


Acceptance

Metadata retrievable via API.

Phase 2 — Deterministic AutoEDA (10–15)
10) AutoEDA profiler

Goal

Deterministic EDA computation.

Tech

DuckDB
Polars

Compute:

mean
median
std
skew
kurtosis
min
max
unique_ratio
missing_ratio


Output:

AutoEDAResult JSON

11) Correlation & VIF

Compute:

pearson correlation
spearman correlation
VIF


Detect multicollinearity.

12) Missingness analysis

Compute:

missing ratio
co-missing patterns
missing clusters


Output matrix for visualization.

13) Outlier detection

Methods:

IQR
Z-score
Isolation Forest


Output suggested treatments.

14) Temporal analysis & leakage detection

Detect:

datetime columns
time-based leakage
future information


Example:

transaction_time > label_time


Flag as leakage.

15) PII + leakage scoring

Generate:

warnings
risk scores


Example:

leakage_score: 0.82
severity: high

Phase 3 — LLM Orchestrator (NEW CORE SYSTEM)
16) LLM key pool manager

Goal

Manage 10 Groq API keys.

Create:

LLM_KEY_POOL = [KEY1..KEY10]


Scheduler:

round robin
rate limit fallback

17) Parallel LLM execution engine

Goal

Run LLM prompts in parallel.

Example:

5 parallel prompts


Used for:

visualization design
pipeline design
EDA insights

18) LLM response validator

Every LLM output must pass:

JSON schema validation


If invalid:

retry with new key

19) Consensus engine

Goal:

Choose best response.

Strategy:

majority voting
confidence scoring


Example:

5 responses
3 agree
→ accept majority

Phase 4 — Visualization Designer (20–23)
20) Rule-based visualization generator

Generate deterministic charts:

numeric → histogram
categorical → bar chart
datetime → time series

21) LLM visualization planner

Input:

AutoEDAResult


Output:

viz_layout_v1 JSON


Executed via orchestrator.

22) Visualization validation layer

Verify:

chart compatibility
column existence
type match


Fallback:

deterministic chart

23) Frontend visualization renderer

Tech:

React
Vega-Lite
Plotly


Render:

widgets
interactive charts
insight cards

Phase 5 — Pipeline Designer (24–27)
24) Rule-based pipeline checklist

Always include:

data validation
feature engineering
training
evaluation
monitoring
logging

25) LLM pipeline planner

Input:

EDA JSON
checklist
policy rules


LLM generates:

pipeline_design_v1


Use parallel generation + consensus.

26) Pipeline validator

Check:

no leakage
stage order valid
required components present


Reject invalid pipelines.

27) Pipeline exporters

Export formats:

Airflow DAG
Prefect flow
YAML pipeline spec
MLflow training script

Phase 6 — Baseline Models & Explainability (28–30)
28) Baseline model runner

Models:

Logistic Regression
Random Forest
LightGBM


Store metrics in:

MLflow

29) SHAP explainability

Compute:

feature importance
SHAP summary
dependence plots


Render in UI.

30) Model card generator

Generate:

model_card.md


Includes:

dataset
metrics
limitations
retraining triggers

Phase 7 — Feature Store & Registry (31–33)
31) Metadata & lineage system

Track:

datasets
EDA runs
pipelines
models

32) Feature store integration

Minimal:

Feast
Parquet store

33) Model registry

Use:

MLflow


Track versions.

Phase 8 — Monitoring & Retraining (34–36)
34) Drift detection

Metrics:

PSI
KS test
Chi-square


Detect:

data drift
prediction drift

35) Monitoring dashboards

Tech:

Prometheus
Grafana


Monitor:

latency
drift
model performance

36) Retraining engine

Triggers:

time schedule
drift detection
manual request


Workflow:

monitor → trigger → retrain → evaluate → deploy

Phase 9 — Security, Privacy & Governance (37–39)
37) PII protection

Before LLM:

mask PII columns
hash sensitive values

38) RBAC & audit logging

Roles:

admin
user
reviewer


Log:

user actions
model promotions
dataset access

39) Compliance workflows

Support:

data deletion
data export
retention policies

Phase 10 — QA, Testing & Launch (40–42)
40) End-to-end testing

Tools:

pytest
mock LLM server

41) Human review workflow

Allow experts to review:

low confidence pipelines
deployment decisions

42) Cost control & LLM budget

Track:

token usage
LLM request counts


Fallback:

deterministic logic

Recommended Implementation Order
1–9      ingestion
10–15    AutoEDA
16–19    LLM orchestrator
20–23    visualization
24–27    pipeline design
28–30    baseline modeling
31–33    feature store
34–36    monitoring
37–39    security
40–42    QA + launch
