/* ============================================================
   ML Pipeline Blueprint Generator — Frontend Application
   ============================================================ */

'use strict';

// ── State ──────────────────────────────────────────────────────────
const State = {
  currentStep: 1,
  jobId: null,
  edaData: null,
  blueprintData: null,
  reasoningMd: null,
  file: null,
  edaTab: 'overview',
};

// ── DOM refs ───────────────────────────────────────────────────────
const $ = id => document.getElementById(id);
const $$ = sel => document.querySelectorAll(sel);

// ── Toast ──────────────────────────────────────────────────────────
function toast(msg, type = 'info', dur = 4000) {
  const icons = { success: '✓', error: '✕', info: 'ℹ' };
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.innerHTML = `<span>${icons[type]}</span><span>${msg}</span>`;
  $('toast-container').appendChild(el);
  setTimeout(() => el.remove(), dur);
}

// ── Navigation ─────────────────────────────────────────────────────
function goStep(n) {
  // Guard: must complete previous steps
  if (n >= 2 && !State.jobId)  { toast('Upload a dataset first.', 'error'); return; }
  if (n >= 3 && !State.blueprintData) { toast('Generate the pipeline blueprint first.', 'error'); return; }
  if (n === 4 && !State.reasoningMd)  { toast('Generate the pipeline blueprint first.', 'error'); return; }

  State.currentStep = n;
  $$('.step-panel').forEach(p => p.classList.remove('active'));
  $(`step-${n}`).classList.add('active');

  $$('.nav-item').forEach(b => {
    b.classList.toggle('active', +b.dataset.step === n);
  });

  const titles = ['Upload Dataset', 'EDA & Visualizations', 'Pipeline Blueprint', 'Reasoning & Audit'];
  const subs   = ['Step 1 of 4', 'Step 2 of 4', 'Step 3 of 4', 'Step 4 of 4'];
  $('page-title').textContent  = titles[n - 1];
  $('breadcrumb').textContent  = subs[n - 1];

  // Update progress
  for (let i = 1; i <= 4; i++) {
    const el = $(`prog-${i}`);
    el.classList.remove('done', 'active');
    if (i < n)  el.classList.add('done');
    if (i === n) el.classList.add('active');
  }
  for (let i = 1; i <= 3; i++) {
    $(`line-${i}`).classList.toggle('done', i < n);
  }

  // If entering step 2 and EDA data already loaded, render
  if (n === 2 && State.edaData) renderEDA(State.edaData);
  if (n === 3 && State.blueprintData) renderBlueprint(State.blueprintData);
  if (n === 4 && State.reasoningMd) renderReasoning(State.reasoningMd);
}

function setBadge(step, text) {
  const el = $(`badge-${step}`);
  el.textContent = text;
  el.classList.toggle('show', !!text);
}

// ── File Upload Handling ────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const zone  = $('upload-zone');
  const input = $('file-input');

  zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('drag-over'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('drag-over'));
  zone.addEventListener('drop', e => {
    e.preventDefault(); zone.classList.remove('drag-over');
    const f = e.dataTransfer.files[0];
    if (f) setFile(f);
  });
  input.addEventListener('change', () => { if (input.files[0]) setFile(input.files[0]); });
});

function setFile(f) {
  State.file = f;
  $('file-selected').style.display = 'flex';
  $('file-name-display').textContent = `${f.name}  (${(f.size / 1024 / 1024).toFixed(2)} MB)`;
}

function clearFile() {
  State.file = null;
  $('file-input').value = '';
  $('file-selected').style.display = 'none';
  $('file-name-display').textContent = 'No file';
}

// ── Upload & EDA ────────────────────────────────────────────────────
async function uploadAndRunEDA() {
  const btn    = $('upload-btn');
  const bar    = $('upload-loading');
  const target = $('target-col').value.trim();
  const sample = $('sample-size').value.trim();

  if (!State.file) { toast('Please select a dataset file.', 'error'); return; }
  if (!target)     { toast('Please enter a target column name.', 'error'); return; }

  btn.disabled = true;
  bar.style.display = 'block';
  $('upload-loading-label').textContent = 'Uploading file…';

  try {
    const fd = new FormData();
    fd.append('file', State.file);
    fd.append('target_column', target);
    if (sample) fd.append('sample_size', sample);

    $('upload-loading-label').textContent = 'Running EDA engine (this may take a moment)…';

    const res = await fetch('/api/upload', { method: 'POST', body: fd });
    const data = await res.json();

    if (!res.ok) {
      const detail = data.detail?.errors?.join(' | ') || data.detail || 'Upload failed';
      throw new Error(detail);
    }

    State.jobId   = data.job_id;
    State.edaData = null; // will be loaded from /api/eda

    // Fetch full EDA for visualization
    const edaRes = await fetch(`/api/eda/${State.jobId}`);
    State.edaData = await edaRes.json();

    // Update sidebar
    $('sidebar-job').style.display = 'block';
    $('sidebar-job-id').textContent = State.jobId;

    const s = data.eda_summary;
    setBadge(1, '✓');
    setBadge(2, `${s.rows.toLocaleString()} rows`);

    toast(`EDA complete! ${s.rows.toLocaleString()} rows × ${s.columns} columns`, 'success');
    goStep(2);

  } catch (err) {
    toast(err.message || 'Upload failed', 'error');
  } finally {
    btn.disabled = false;
    bar.style.display = 'none';
  }
}

// ── Generate Pipeline ───────────────────────────────────────────────
async function generatePipeline() {
  const btn  = $('gen-pipeline-btn');
  const bar  = $('pipeline-loading');

  btn.disabled = true;
  bar.style.display = 'block';

  try {
    const res  = await fetch(`/api/pipeline/${State.jobId}`, { method: 'POST' });
    const data = await res.json();

    if (res.status === 409) {
      toast('Pipeline BLOCKED by governance rules: ' + data.block_reasons.join('; '), 'error', 8000);
      return;
    }
    if (!res.ok) throw new Error(data.detail || 'Pipeline generation failed');

    // Fetch full blueprint
    const bpRes = await fetch(`/api/pipeline/${State.jobId}/blueprint`);
    State.blueprintData = await bpRes.json();

    // Fetch reasoning markdown
    const rmRes = await fetch(`/api/pipeline/${State.jobId}/reasoning`);
    const rmData = await rmRes.json();
    State.reasoningMd = rmData.reasoning;

    setBadge(3, `${data.layers} layers`);
    setBadge(4, '✓');

    toast('Pipeline blueprint generated successfully!', 'success');
    goStep(3);

  } catch (err) {
    toast(err.message || 'Pipeline generation failed', 'error');
  } finally {
    btn.disabled = false;
    bar.style.display = 'none';
  }
}

// ── EDA Tab Switching ───────────────────────────────────────────────
function showEdaTab(name) {
  State.edaTab = name;
  $$('.tab-btn').forEach((b, i) => {
    const tabs = ['overview', 'columns', 'correlations', 'quality', 'hints'];
    b.classList.toggle('active', tabs[i] === name);
  });
  $$('.tab-content').forEach(c => c.classList.remove('active'));
  $(`tab-${name}`).classList.add('active');
}

// ── EDA Rendering ───────────────────────────────────────────────────
function renderEDA(eda) {
  renderKPIs(eda);
  renderOverviewTab(eda);
  renderColumnsTab(eda);
  renderCorrelationsTab(eda);
  renderQualityTab(eda);
  renderHintsTab(eda);

  // Update subtitle
  const ds = eda.dataset_profile || {};
  $('eda-subtitle').textContent =
    `Job ${State.jobId} · ${(ds.rows || 0).toLocaleString()} rows × ${ds.columns || 0} columns · ${ds.file_format || ''} format`;
}

function renderKPIs(eda) {
  const target = eda.target_profile || {};
  const gs     = eda.global_statistics || {};
  const ds     = eda.dataset_profile || {};
  const leak   = eda.leakage_risk || {};
  const pii    = eda.pii_detection || {};

  const imbalanceColor = {
    none: 'var(--green)', mild: 'var(--yellow)', moderate: 'var(--orange)', severe: 'var(--red)'
  }[target.imbalance_severity || 'none'] || 'var(--green)';

  const kpis = [
    { label: 'Rows',           value: (ds.rows||0).toLocaleString(),        sub: `${ds.memory_mb||0} MB`, color: 'var(--blue)' },
    { label: 'Columns',        value: ds.columns||0,                         sub: `${gs.numeric_columns||0} num / ${gs.categorical_columns||0} cat`, color: 'var(--purple)' },
    { label: 'Target',         value: target.target_column||'—',             sub: target.task_type||'—',  color: 'var(--accent)' },
    { label: 'Missing Ratio',  value: pct(gs.total_missing_ratio),           sub: `${gs.missing_columns||0} cols`, color: gs.total_missing_ratio > 0.1 ? 'var(--orange)' : 'var(--green)' },
    { label: 'Duplicates',     value: pct(gs.duplicate_rows_ratio),          sub: 'rows',                 color: gs.duplicate_rows_ratio > 0.01 ? 'var(--orange)' : 'var(--green)' },
    { label: 'Imbalance',      value: target.imbalance_severity||'none',     sub: target.class_ratio ? pct(target.class_ratio) + ' minority' : '—', color: imbalanceColor },
    { label: 'Leakage Risk',   value: ((leak.risk_score||0)*100).toFixed(0)+'%', sub: `${(leak.suspected_features||[]).length} suspects`, color: (leak.risk_score||0) > 0.5 ? 'var(--red)' : 'var(--green)' },
    { label: 'PII Detected',   value: (pii.detected_columns||[]).length,     sub: 'columns',              color: (pii.detected_columns||[]).length > 0 ? 'var(--purple)' : 'var(--green)' },
  ];

  $('kpi-row').innerHTML = kpis.map(k => `
    <div class="kpi-card" style="--glow-color:${k.color}">
      <div class="kpi-label">${k.label}</div>
      <div class="kpi-value" style="color:${k.color}">${k.value}</div>
      <div class="kpi-sub">${k.sub}</div>
    </div>`).join('');
}

function renderOverviewTab(eda) {
  const target = eda.target_profile || {};
  const gs     = eda.global_statistics || {};
  const out    = eda.outliers || {};
  const miss   = eda.missing_analysis || {};
  const warn   = eda.system_warnings || [];

  let classDist = '';
  if (target.class_distribution) {
    const entries = Object.entries(target.class_distribution);
    const total   = entries.reduce((s,[,v]) => s + v, 0);
    const colors  = ['var(--accent)', 'var(--green)', 'var(--yellow)', 'var(--orange)', 'var(--red)'];
    classDist = `
      <div class="card">
        <div class="card-title">🎯 Class Distribution</div>
        <div class="class-bar-group">
          ${entries.map(([cls, cnt], i) => `
            <div class="class-bar-row">
              <div class="class-label">${cls}</div>
              <div class="class-bar-wrap"><div class="class-bar-fill" style="width:${(cnt/total*100).toFixed(1)}%;background:${colors[i%colors.length]}"></div></div>
              <div class="class-count">${cnt.toLocaleString()} (${(cnt/total*100).toFixed(1)}%)</div>
            </div>`).join('')}
        </div>
      </div>`;
  }

  const warnings = warn.length ? `
    <div class="card" style="border-color:rgba(251,191,36,.25)">
      <div class="card-title">⚠ System Warnings</div>
      <div class="flag-grid">${warn.map(w => `<div class="flag-item">⚠ ${w}</div>`).join('')}</div>
    </div>` : '';

  $('tab-overview').innerHTML = `
    <div class="overview-grid">
      ${classDist}
      <div class="card">
        <div class="card-title">📊 Feature Type Breakdown</div>
        ${barRow('Numeric',     gs.numeric_columns||0, (gs.numeric_columns||0)+(gs.categorical_columns||0)+(gs.datetime_columns||0), 'var(--blue)')}
        ${barRow('Categorical', gs.categorical_columns||0, (gs.numeric_columns||0)+(gs.categorical_columns||0)+(gs.datetime_columns||0), 'var(--purple)')}
        ${barRow('Datetime',    gs.datetime_columns||0, (gs.numeric_columns||0)+(gs.categorical_columns||0)+(gs.datetime_columns||0), 'var(--yellow)')}
        <div style="margin-top:16px;padding-top:16px;border-top:1px solid var(--border)">
          <div class="corr-row" style="margin-bottom:8px">
            <span class="eval-key">Outlier Features</span>
            <span class="eval-val">${(out.features||[]).length}</span>
          </div>
          <div class="corr-row">
            <span class="eval-key">Missing Columns</span>
            <span class="eval-val">${(miss.missing_columns||[]).length}</span>
          </div>
        </div>
      </div>
    </div>
    ${warnings}`;
}

function barRow(label, val, total, color) {
  const pct = total > 0 ? (val / total * 100).toFixed(1) : 0;
  return `
    <div class="corr-row" style="margin-bottom:12px">
      <span style="flex:1;font-size:12px;color:var(--text2)">${label}</span>
      <div class="corr-bar-wrap"><div class="corr-bar-fill" style="width:${pct}%;background:${color}"></div></div>
      <span class="corr-val" style="color:${color}">${val}</span>
    </div>`;
}

function renderColumnsTab(eda) {
  const cols = eda.columns || [];
  if (!cols.length) { $('tab-columns').innerHTML = '<p class="empty-state">No column data.</p>'; return; }

  const rows = cols.map(c => {
    const miss = c.missing_ratio || 0;
    const fillColor = miss > 0.2 ? 'var(--red)' : miss > 0.05 ? 'var(--yellow)' : 'var(--green)';
    const tags = (c.suggested_transformations || c.suggested_encoding || []).slice(0, 3).map(t => `<span class="tag">${t}</span>`).join('');
    return `
      <tr>
        <td style="font:600 12px var(--mono);color:var(--text)">${c.name}</td>
        <td><span class="type-badge type-${c.semantic_type||'categorical'}">${c.semantic_type||'?'}</span></td>
        <td style="font-size:12px;color:var(--text2)">${c.dtype||'?'}</td>
        <td style="text-align:right;font:600 12px var(--mono)">${(c.nunique||0).toLocaleString()}</td>
        <td>
          <div class="missing-bar"><div class="missing-fill" style="width:${(miss*100).toFixed(1)}%;background:${fillColor}"></div></div>
          <span style="font:500 11px var(--mono);color:${fillColor}">${pct(miss)}</span>
        </td>
        <td>${tags}</td>
        <td style="font:500 11px var(--mono);color:var(--text3)">${c.cardinality_level||'—'}</td>
      </tr>`;
  }).join('');

  $('tab-columns').innerHTML = `
    <div class="table-wrap">
      <table class="col-table">
        <thead><tr>
          <th>Column</th><th>Type</th><th>Dtype</th><th>Unique</th><th>Missing</th><th>Transformations</th><th>Cardinality</th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>`;
}

function renderCorrelationsTab(eda) {
  const corrs = eda.correlations || {};
  const high  = corrs.high_correlations || [];
  const ftCorr= corrs.feature_target_correlation || {};

  let ftRows = '';
  const ftEntries = Object.entries(ftCorr).sort((a,b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 20);
  if (ftEntries.length) {
    ftRows = ftEntries.map(([feat, val]) => {
      const abs = Math.abs(val);
      const color = abs > 0.7 ? 'var(--red)' : abs > 0.4 ? 'var(--yellow)' : 'var(--green)';
      return `
        <div class="corr-row">
          <div class="corr-pair">${feat}</div>
          <div class="corr-bar-wrap"><div class="corr-bar-fill" style="width:${(abs*100).toFixed(1)}%;background:${color}"></div></div>
          <div class="corr-val" style="color:${color}">${val.toFixed(3)}</div>
        </div>`;
    }).join('');
  } else {
    ftRows = '<p class="empty-state" style="padding:20px 0">No numeric target correlations available.</p>';
  }

  let highRows = '';
  if (high.length) {
    highRows = high.map(h => `
      <div class="corr-row">
        <div class="corr-pair">${h.feature_a} ↔ ${h.feature_b}</div>
        <div class="corr-bar-wrap"><div class="corr-bar-fill" style="width:${(Math.abs(h.correlation)*100).toFixed(1)}%;background:var(--orange)"></div></div>
        <div class="corr-val" style="color:var(--orange)">${(+h.correlation).toFixed(3)}</div>
      </div>`).join('');
  } else {
    highRows = '<p style="font-size:12px;color:var(--text3);padding:8px 0">No high feature-feature correlations detected.</p>';
  }

  $('tab-correlations').innerHTML = `
    <div class="overview-grid">
      <div class="card">
        <div class="card-title">🎯 Feature → Target Correlations</div>
        <div class="corr-list">${ftRows}</div>
      </div>
      <div class="card">
        <div class="card-title">⚡ High Feature-Feature Correlations</div>
        <div class="corr-list">${highRows}</div>
      </div>
    </div>`;
}

function renderQualityTab(eda) {
  const flags   = eda.data_quality_flags || [];
  const leak    = eda.leakage_risk || {};
  const pii     = eda.pii_detection || {};
  const miss    = eda.missing_analysis || {};
  const outliers= eda.outliers || {};

  // Missing details
  const missRows = (miss.missing_columns || []).map(mc => {
    const pctVal = (mc.missing_ratio * 100).toFixed(1);
    const color  = mc.missing_ratio > 0.2 ? 'var(--red)' : mc.missing_ratio > 0.05 ? 'var(--yellow)' : 'var(--green)';
    return `<tr>
      <td style="font:600 12px var(--mono)">${mc.column}</td>
      <td><div class="missing-bar"><div class="missing-fill" style="width:${pctVal}%;background:${color}"></div></div> <span style="font:600 11px var(--mono);color:${color}">${pct(mc.missing_ratio)}</span></td>
      <td><span class="tag">${mc.recommended_strategy}</span></td>
    </tr>`;
  }).join('') || '<tr><td colspan="3" style="text-align:center;color:var(--text3);padding:16px">No missing columns</td></tr>';

  // Outliers
  const outRows = (outliers.features || []).map(o =>
    `<tr>
      <td style="font:600 12px var(--mono)">${o.feature}</td>
      <td style="color:var(--yellow)">${pct(o.outlier_ratio)}</td>
      <td>${o.outlier_count}</td>
     </tr>`).join('') || '<tr><td colspan="3" style="text-align:center;color:var(--text3);padding:16px">No outliers</td></tr>';

  $('tab-quality').innerHTML = `
    <div class="overview-grid">
      <div class="card">
        <div class="card-title">🚩 Quality Flags</div>
        ${flags.length
          ? `<div class="flag-grid">${flags.map(f=>`<div class="flag-item">⚠ ${f}</div>`).join('')}</div>`
          : '<p style="color:var(--green);font-size:13px">✓ No quality issues</p>'}
      </div>
      <div class="card">
        <div class="card-title">🔒 PII Detection (${(pii.detected_columns||[]).length} found)</div>
        ${(pii.detected_columns||[]).length
          ? (pii.detected_columns.map(p=>`<div class="pii-item"><span class="pii-col">${p.column}</span><span class="pii-type">${p.type}</span></div>`).join(''))
          : '<p style="color:var(--green);font-size:13px">✓ No PII detected</p>'}
      </div>
    </div>

    <div class="overview-grid">
      <div class="card">
        <div class="card-title">⚠ Leakage Risk (score: ${((leak.risk_score||0)*100).toFixed(0)}%)</div>
        ${(leak.suspected_features||[]).length
          ? leak.suspected_features.map(f=>`<div class="leakage-item"><div class="leakage-feat">${f.feature}</div><div class="leakage-reason">${f.reason}</div></div>`).join('')
          : '<p style="color:var(--green);font-size:13px">✓ No leakage detected</p>'}
      </div>
      <div class="card">
        <div class="card-title">📉 Missing Values</div>
        <div class="table-wrap">
          <table class="col-table">
            <thead><tr><th>Column</th><th>Missing</th><th>Strategy</th></tr></thead>
            <tbody>${missRows}</tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-title">📦 Outlier Detection (IQR method)</div>
      <div class="table-wrap">
        <table class="col-table">
          <thead><tr><th>Feature</th><th>Outlier Ratio</th><th>Count</th></tr></thead>
          <tbody>${outRows}</tbody>
        </table>
      </div>
    </div>`;
}

function renderHintsTab(eda) {
  const hints = eda.feature_hints || [];
  if (!hints.length) {
    $('tab-hints').innerHTML = '<p class="empty-state">No feature hints generated.</p>';
    return;
  }
  $('tab-hints').innerHTML = `
    <div style="margin-bottom:16px">
      <p style="color:var(--text2);font-size:13px">${hints.length} feature engineering suggestions generated from dataset patterns.</p>
    </div>
    <div class="hints-grid">
      ${hints.map(h => `
        <div class="hint-card">
          <div class="hint-name">${h.suggested_feature}</div>
          <div class="hint-formula">${h.formula || h.method || '—'}</div>
        </div>`).join('')}
    </div>`;
}

// ── Blueprint Rendering ─────────────────────────────────────────────
function renderBlueprint(bp) {
  renderQualityBanner(bp);
  renderGovernance(bp);
  renderLayers(bp);
  renderModels(bp);
  renderEvalCard(bp);
  renderMonitoringCard(bp);
  renderRetrainingCard(bp);

  const target = bp.target_column || '?';
  const pid    = bp.pipeline_id   || '?';
  $('bp-subtitle').textContent = `${pid} · ${bp.problem_type} · target: ${target}`;
}

function renderQualityBanner(bp) {
  const q = bp.pipeline_quality_score || {};
  const overall = ((q.overall || 0) * 100).toFixed(0);
  const color   = q.overall >= 0.8 ? 'var(--green)' : q.overall >= 0.5 ? 'var(--yellow)' : 'var(--red)';
  const cats = [
    ['Data Validation',    q.data_validation],
    ['Feature Eng.',       q.feature_engineering],
    ['Model Selection',    q.model_selection],
    ['Monitoring',         q.monitoring_design],
    ['Governance',         q.governance_compliance],
  ];

  $('quality-banner').innerHTML = `
    <div>
      <div class="quality-score-big" style="color:${color}">${overall}%</div>
      <div class="quality-label">Overall Quality</div>
    </div>
    <div class="quality-divider"></div>
    ${cats.map(([name, val]) => `
      <div class="quality-item">
        <div class="quality-item-val" style="color:${color}">${pct(val)}</div>
        <div class="quality-item-name">${name}</div>
      </div>`).join('')}`;
}

function renderGovernance(bp) {
  const gov = bp.governance || {};
  const chips = [
    { label: `Leakage Check: ${gov.leakage_check_passed ? 'Passed' : 'Failed'}`, cls: gov.leakage_check_passed ? 'gov-pass' : 'gov-block', icon: gov.leakage_check_passed ? '✓' : '✕' },
    { label: `Safety Rules: ${gov.safety_rules_passed ? 'Passed' : 'Failed'}`,   cls: gov.safety_rules_passed  ? 'gov-pass' : 'gov-block', icon: gov.safety_rules_passed  ? '✓' : '✕' },
    { label: `${(gov.blocked_features||[]).length} features blocked`, cls: 'gov-warn', icon: '🛡' },
    { label: `Policy v${gov.policy_version||'1.0'}`, cls: 'gov-info', icon: '📋' },
    { label: `${(gov.constraints_applied||[]).length} constraints`, cls: 'gov-info', icon: '⚙' },
  ];
  $('governance-row').innerHTML = chips.map(c =>
    `<div class="gov-chip ${c.cls}"><span>${c.icon}</span> ${c.label}</div>`).join('');
}

const INFRA_LAYERS = new Set([
  'data_ingestion','schema_validation','data_quality_checks','data_leakage_detection','feature_store','dataset_splitting'
]);
const FE_LAYERS = new Set([
  'missing_value_handling','feature_encoding','feature_scaling','outlier_treatment','imbalance_handling'
]);

function layerClass(name) {
  if (INFRA_LAYERS.has(name)) return 'infra';
  if (FE_LAYERS.has(name))    return 'fe';
  return 'training';
}

function renderLayers(bp) {
  const layers = bp.pipeline_layers || [];
  $('layers-grid').innerHTML = layers.map((l, i) => `
    <div class="layer-card ${layerClass(l.layer_name)}">
      <div class="layer-num">#${String(i+1).padStart(2,'0')} · ${layerClass(l.layer_name).toUpperCase()}</div>
      <div class="layer-name">${l.layer_name.replace(/_/g,' ')}</div>
      <div class="layer-purpose">${l.purpose}</div>
      <div class="layer-components">
        ${(l.components||[]).slice(0,4).map(c=>`<span class="layer-component">${c}</span>`).join('')}
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between;margin-top:8px">
        <div class="layer-tools" title="${(l.recommended_tools||[]).join(', ')}">
          🔧 ${(l.recommended_tools||[]).slice(0,2).join(', ')}
        </div>
        <div class="layer-confidence" style="color:${confColor(l.confidence)}">${pct(l.confidence)}</div>
      </div>
    </div>`).join('');
}

function confColor(c) {
  if (!c) return 'var(--text3)';
  if (c >= 0.95) return 'var(--green)';
  if (c >= 0.85) return 'var(--yellow)';
  return 'var(--orange)';
}

function renderModels(bp) {
  const models = bp.model_candidates || [];
  const rankColors = { 1:'var(--yellow)', 2:'var(--text2)', 3:'var(--orange)' };
  $('models-grid').innerHTML = models.map(m => `
    <div class="model-card">
      <div class="model-rank rank-${m.rank}" title="Rank ${m.rank}">
        ${m.rank === 1 ? '🥇' : m.rank === 2 ? '🥈' : m.rank === 3 ? '🥉' : `#${m.rank}`}
      </div>
      <div class="model-name">${m.model_name.replace(/_/g,' ')}</div>
      <div class="model-reason">${m.reason}</div>
      <div class="model-hp-method">
        ${m.hyperparameter_search?.method && m.hyperparameter_search.method !== 'none'
          ? `🔍 ${m.hyperparameter_search.method}` : 'No tuning'}
      </div>
    </div>`).join('');
}

function renderEvalCard(bp) {
  const ev = bp.evaluation_strategy || {};
  const rows = [
    ['Primary Metric',    `<span class="primary-metric">${ev.primary_metric||'—'}</span>`],
    ['Secondary Metrics', (ev.secondary_metrics||[]).join(', ')||'—'],
    ['Cross-Validation',  `${ev.cross_validation||'?'}-fold`],
    ['Stratified',        ev.stratified ? '✓ Yes' : '✕ No'],
    ['Stability Check',   ev.stability_check ? '✓ Yes' : '✕ No'],
  ];
  $('eval-body').innerHTML = rows.map(([k,v]) =>
    `<div class="eval-metric"><span class="eval-key">${k}</span><span class="eval-val">${v}</span></div>`).join('');
}

function renderMonitoringCard(bp) {
  const m = bp.monitoring || {};
  const inp = m.input_drift || {};
  const prd = m.prediction_drift || {};
  const perf= m.performance || {};
  $('monitoring-body').innerHTML = `
    <div class="monitoring-section">
      <div class="monitoring-section-title">Input Drift</div>
      <div class="monitoring-row"><span class="monitoring-key">Method</span><span class="monitoring-val">${inp.method||'PSI'}</span></div>
      <div class="monitoring-row"><span class="monitoring-key">Threshold</span><span class="monitoring-val">${inp.threshold||0.2}</span></div>
      <div class="monitoring-row"><span class="monitoring-key">Features</span><span class="monitoring-val">${(inp.features_monitored||[]).length} monitored</span></div>
    </div>
    <div class="monitoring-section">
      <div class="monitoring-section-title">Prediction Drift</div>
      <div class="monitoring-row"><span class="monitoring-key">Method</span><span class="monitoring-val">${prd.method||'KS'}</span></div>
      <div class="monitoring-row"><span class="monitoring-key">Threshold</span><span class="monitoring-val">${prd.threshold||0.05}</span></div>
    </div>
    <div class="monitoring-section">
      <div class="monitoring-section-title">Performance</div>
      <div class="monitoring-row"><span class="monitoring-key">Metric</span><span class="monitoring-val">${perf.metric||'?'}</span></div>
      <div class="monitoring-row"><span class="monitoring-key">Drop Alert</span><span class="monitoring-val">${pct(perf.drop_threshold)}</span></div>
      <div class="monitoring-row"><span class="monitoring-key">Frequency</span><span class="monitoring-val">${m.frequency||'daily'}</span></div>
    </div>`;
}

function renderRetrainingCard(bp) {
  const r = bp.retraining || {};
  const triggers = r.triggers || [];
  const typeCls  = { drift:'trigger-drift', performance_drop:'trigger-perf', new_data_volume:'trigger-data' };
  $('retraining-body').innerHTML = `
    <div class="monitoring-row" style="margin-bottom:12px">
      <span class="monitoring-key">Mode</span><span class="monitoring-val">${r.retrain_mode||'guided'}</span>
    </div>
    <div class="monitoring-row" style="margin-bottom:16px">
      <span class="monitoring-key">Approval Required</span>
      <span class="monitoring-val">${r.approval_required ? '✓ Yes' : '✕ No'}</span>
    </div>
    ${triggers.map(t => `
      <div class="trigger-item">
        <span class="trigger-type-badge ${typeCls[t.type]||'trigger-drift'}">${t.type}</span>
        <span class="trigger-cond">${t.condition}</span>
      </div>`).join('')}`;
}

// ── Reasoning Renderer (Markdown → HTML) ───────────────────────────
function renderReasoning(md) {
  $('reasoning-body').innerHTML = simpleMarkdown(md);
}

function simpleMarkdown(md) {
  return md
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
    .replace(/^# (.+)$/gm,  '<h1>$1</h1>')
    .replace(/^## (.+)$/gm, '<h2>$1</h2>')
    .replace(/^### (.+)$/gm,'<h3>$1</h3>')
    .replace(/^#### (.+)$/gm,'<h4>$1</h4>')
    .replace(/^\-\-\-$/gm, '<hr/>')
    .replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>')
    .replace(/\*(.+?)\*/g,'<em>$1</em>')
    .replace(/`([^`]+)`/g,'<code>$1</code>')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g,'<a href="$2" target="_blank">$1</a>')
    .replace(/^\| (.+?) \|.*$/gm, (line) => {
      if (line.includes('-----')) return '';
      const cells = line.replace(/^\||\|$/g,'').split('|').map(c=>c.trim());
      return '<tr>' + cells.map(c=>`<td>${c}</td>`).join('') + '</tr>';
    })
    .replace(/(<tr>.*<\/tr>\n?)+/g, m => `<table>${m}</table>`)
    .replace(/^&gt; (.+)$/gm,'<blockquote>$1</blockquote>')
    .replace(/^- (.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>\n?)+/g, m => `<ul>${m}</ul>`)
    .replace(/^\d+\. (.+)$/gm, '<li>$1</li>')
    .split('\n\n')
    .map(block => {
      if (/^<[h1-6|t|b|u|l]/.test(block.trim())) return block;
      if (block.trim() === '') return '';
      return `<p>${block.replace(/\n/g,' ')}</p>`;
    }).join('\n');
}

// ── Downloads ───────────────────────────────────────────────────────
function downloadEDA() {
  if (!State.edaData) { toast('No EDA data yet', 'error'); return; }
  downloadJSON(State.edaData, 'eda_result.json');
}

function downloadBlueprint() {
  if (!State.blueprintData) { toast('No blueprint yet', 'error'); return; }
  downloadJSON(State.blueprintData, 'pipeline_blueprint.json');
}

function downloadReasoning() {
  if (!State.reasoningMd) { toast('No reasoning yet', 'error'); return; }
  const blob = new Blob([State.reasoningMd], { type: 'text/markdown' });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url; a.download = 'pipeline_reasoning.md';
  a.click(); URL.revokeObjectURL(url);
}

function downloadJSON(data, filename) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url; a.download = filename;
  a.click(); URL.revokeObjectURL(url);
}

// ── Utilities ───────────────────────────────────────────────────────
function pct(val) {
  if (val === null || val === undefined) return '—';
  return (val * 100).toFixed(1) + '%';
}
