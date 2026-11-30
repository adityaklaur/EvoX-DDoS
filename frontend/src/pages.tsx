import { useMemo, useRef, useState, type ReactNode } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { int, num, pct, scenarioName, useApi, type Any, type Run } from './api'
import {
  Banner, Card, COLORS, ErrorBox, HBars, Histogram, Legendish, Lines, Loading, Pill, Stat, StatusStrip, Table, Tabs, XYCurve,
} from './ui'

export type PageProps = { run: Run; scenario: string; runs: Run[] }

/** Render children only once the endpoint has loaded. */
function Load({ path, children }: { path: string; children: (d: Any) => ReactNode }) {
  const s = useApi(path)
  if (s.error) return <ErrorBox e={s.error} />
  if (!s.data) return <Loading />
  return <>{children(s.data)}</>
}

const base = (p: PageProps) => `/runs/${p.run.id}/scenarios/${p.scenario}`
const thresholdLines = (t: Any) => [
  ...(t?.warning != null ? [{ y: t.warning, label: 'warning', color: 'var(--warn)' }] : []),
  ...(t?.escalation != null ? [{ y: t.escalation, label: 'escalation', color: 'var(--bad)' }] : []),
]

/* ---------------------------------------------------------------- Overview */
export function OverviewPage(p: PageProps) {
  return <Load path={`${base(p)}/overview`}>{(d) => {
    const m = d.metrics
    const fam = Object.entries(d.family_counts as Record<string, number>).map(([family, n]) => ({ family, n })).sort((a, b) => b.n - a.n)
    return <div className="grid">
      <div className="grid g4">
        <Stat l="Flows scored" v={int(d.flows)} n={scenarioName(p.scenario)} />
        <Stat l="Predicted DDoS" v={int(d.predicted_attacks)} n={pct(d.predicted_attacks / d.flows) + ' of flows'} />
        <Stat l="Escalated windows" v={int(d.escalated)} tone={d.escalated ? 'bad' : 'ok'} n={`${int(d.warnings)} warnings · ${int(d.windows_total)} windows`} />
        <Stat l="Latest window" v={<Pill s={d.latest_status} />} n={`${pct(d.eligible_share)} windows eligible for CCRED`} />
      </div>
      <div className="grid g4">
        <Stat l="Accuracy" v={pct(m.accuracy, 2)} />
        <Stat l="DDoS recall" v={pct(m.recall, 2)} />
        <Stat l="False-positive rate" v={pct(m.false_positive_rate, 2)} />
        <Stat l="Conformal coverage" v={pct(m.conformal_coverage)} tone={m.conformal_coverage < 0.88 ? 'bad' : 'ok'} n="nominal 90%" />
      </div>
      <Card title="Window status" sub="Each block is one complete 64-flow window, in sequence order.">
        <StatusStrip windows={d.windows} />
        <Legendish items={[{ name: `Normal (${d.status_counts.Normal ?? 0})`, color: 'var(--ok)' }, { name: `Warning (${d.status_counts.Warning ?? 0})`, color: 'var(--warn)' },
          { name: `Escalate (${d.status_counts.Escalate ?? 0})`, color: 'var(--bad)' }, { name: `Insufficient data (${d.status_counts['Insufficient data'] ?? 0})`, color: 'var(--line)' }]} />
      </Card>
      <div className="grid g2">
        <Card title="Fused risk index" sub="Mean of rank-scaled U, N and CCRED. Not a calibrated probability of model error.">
          <Lines data={d.windows} keys={['risk']} xLabel="window" lines={thresholdLines(d.thresholds)} domain={[0, 1]} />
        </Card>
        <Card title="Flows by family" sub="Ground-truth family labels in this evaluation pool.">
          {fam.length ? <HBars data={fam} nameKey="family" valueKey="n" /> : <div className="muted">No family labels.</div>}
        </Card>
      </div>
    </div>
  }}</Load>
}

/* ---------------------------------------------------------- Classification */
export function ClassificationPage(p: PageProps) {
  return <Load path={`${base(p)}/classification`}>{(d) => {
    const m = d.metrics
    const cm: number[][] = m.confusion_matrix
    const max = Math.max(...cm.flat())
    const cell = (v: number, good: boolean) => (
      <div className="cell" style={{ background: `color-mix(in srgb, var(--${good ? 'c1' : 'c2'}) ${Math.round(12 + 70 * v / max)}%, transparent)` }}>{int(v)}</div>)
    const fams = (d.families ?? []).slice().sort((a: Any, b: Any) => a.accuracy - b.accuracy)
    return <div className="grid">
      <div className="grid g4">
        <Stat l="Accuracy" v={pct(m.accuracy, 2)} n={`n = ${int(m.n)}`} />
        <Stat l="Precision / recall" v={`${pct(m.precision, 1)} / ${pct(m.recall, 1)}`} n={`F1 ${num(m.f1, 4)}`} />
        <Stat l="ROC AUC" v={num(m.roc_auc, 4)} n={`AP ${num(m.average_precision, 4)}`} />
        <Stat l="Calibration" v={num(m.ece_10, 3)} n={`ECE(10) · Brier ${num(m.brier_score, 3)} · log-loss ${num(m.log_loss, 3)}`} />
      </div>
      {p.scenario !== 'test_mixture' && <Banner tone="info">Balanced sampled pool — precision here does not estimate natural deployment precision.</Banner>}
      <div className="grid g2">
        <Card title="Confusion matrix" sub={`Decision threshold ${num(d.threshold, 2)} (F1-optimal on model_val).`}>
          <div className="cm">
            <div /> <div className="h">Pred benign</div><div className="h">Pred DDoS</div>
            <div className="h">True benign</div>{cell(cm[0][0], true)}{cell(cm[0][1], false)}
            <div className="h">True DDoS</div>{cell(cm[1][0], false)}{cell(cm[1][1], true)}
          </div>
        </Card>
        <Card title="Score separation" sub="Predicted DDoS probability by true class.">
          <Histogram series={{ benign: d.hist.benign, ddos: d.hist.ddos }} xLabel="P(DDoS)" vline={d.threshold} />
        </Card>
        <Card title="ROC curve">{d.roc.length ? <XYCurve data={d.roc} xLabel="false-positive rate" yLabel="true-positive rate" diagonal /> : <div className="muted">Single-class pool; ROC undefined.</div>}</Card>
        <Card title="Precision–recall">{d.pr.length ? <XYCurve data={d.pr} xLabel="recall" yLabel="precision" /> : <div className="muted">Single-class pool; PR undefined.</div>}</Card>
      </div>
      {fams.length > 0 && <Card title="Accuracy by family" sub="Rare families may have very little support after sampling — check n.">
        <HBars data={fams.map((f: Any) => ({ ...f, label: `${f.family} (n=${f.n})` }))} nameKey="label" valueKey="accuracy" />
      </Card>}
    </div>
  }}</Load>
}

/* ------------------------------------------------------------- Uncertainty */
export function UncertaintyPage(p: PageProps) {
  return <Load path={`${base(p)}/uncertainty`}>{(d) => {
    const gap = d.coverage - d.nominal
    const sizes = Object.entries(d.set_sizes as Record<string, number>).map(([k, v]) => ({ size: `size ${k}${k === '0' ? ' (empty)' : k === '2' ? ' (both)' : ''}`, count: v }))
    return <div className="grid">
      <div className="grid g4">
        <Stat l="Empirical coverage" v={pct(d.coverage)} tone={gap < -0.02 ? 'bad' : 'ok'} n={`nominal ${pct(d.nominal, 0)} · gap ${(gap * 100).toFixed(1)} pts`} />
        <Stat l="Mean set size" v={num(d.mean_set_size, 3)} />
        <Stat l="Empty-set rate" v={pct(d.empty_set_rate)} />
        <Stat l="Calibration mode" v={d.mode.replace('_', '-')} n={d.class_thresholds ? `class thresholds ${d.class_thresholds.map((t: number) => num(t, 4)).join(' / ')}` : 'single pooled threshold'} />
      </div>
      {gap < -0.02 && <Banner tone="warn">Coverage is below nominal. Expected when test data is not exchangeable with calibration data (e.g. unseen attack families); the marginal guarantee does not hold here.</Banner>}
      <div className="grid g2">
        <Card title="Uncertainty U by family" sub="U = 1 − max conformal p-value.">
          <Histogram series={d.u_hist} xLabel="U" stacked />
        </Card>
        <Card title="Prediction-set sizes"><HBars data={sizes} nameKey="size" valueKey="count" color="var(--c3)" /></Card>
      </div>
      <Card title="Most uncertain flows"><Table rows={d.top} /></Card>
    </div>
  }}</Load>
}

/* ----------------------------------------------------------------- Novelty */
export function NoveltyPage(p: PageProps) {
  return <Load path={`${base(p)}/novelty`}>{(d) => <div className="grid">
    <div className="grid g4">
      <Stat l="OOD threshold" v={num(d.threshold, 2)} n="99th pct of reference_eval kNN distance" />
      <Stat l="Flows flagged OOD" v={int(d.ood_count)} tone={d.ood_share > 0.05 ? 'warn' : undefined} />
      <Stat l="OOD share" v={pct(d.ood_share, 2)} n="≈1% expected in-distribution" />
    </div>
    <div className="grid g2">
      <Card title="Novelty N by family" sub="x-axis clipped at the 99.5th percentile.">
        <Histogram series={d.hist} xLabel="mean kNN distance" vline={d.threshold} stacked />
      </Card>
      <Card title="Window mean novelty"><Lines data={d.windows} keys={['N']} xLabel="window" /></Card>
    </div>
    <Card title="Most novel flows"><Table rows={d.top} /></Card>
  </div>}</Load>
}

/* ------------------------------------------------------------------ SHAP */
export function ExplainPage(p: PageProps) {
  const [row, setRow] = useState(0)
  const [draft, setDraft] = useState('0')
  const s = useApi(`${base(p)}/shap?row=${row}`)
  const d = s.data
  const go = (r: number) => { setRow(r); setDraft(String(r)) }
  if (s.error) return <ErrorBox e={s.error} />
  if (!d) return <Loading />
  const r = d.row
  return <div className="grid">
    <div className="grid g2">
      <Card title="Global importance" sub="Mean |SHAP| over this scenario, top 20 features.">
        <HBars data={d.importance.slice(0, 20)} nameKey="feature" valueKey="value" />
      </Card>
      <Card title="Single-flow explanation" sub="Top 15 contributions in log-odds. Positive pushes towards DDoS."
        right={<div className="row">
          <input className="input" style={{ width: 110 }} type="number" min={0} max={d.rows - 1} value={draft}
            onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && go(Math.min(d.rows - 1, Math.max(0, +draft || 0)))} />
          <button className="btn ghost" onClick={() => go(Math.min(d.rows - 1, Math.max(0, +draft || 0)))}>Go</button>
          <button className="btn ghost" onClick={() => go(Math.floor(Math.random() * d.rows))}>Random</button>
        </div>}>
        <div className="row" style={{ marginBottom: 8, fontSize: 12.5 }}>
          <span className="muted">row {int(row)} / {int(d.rows)}</span>
          <span>P(DDoS) <b>{num(r.prob_attack, 3)}</b></span>
          <span>pred <span className={`pill ${r.prediction ? 'bad' : 'ok'}`}>{r.prediction ? 'DDoS' : 'benign'}</span></span>
          {r.label != null && <span>label <b>{r.label ? 'DDoS' : 'benign'}</b></span>}
          {r.family && <span>family <b>{r.family}</b></span>}
          <span className="muted">bias {num(r.bias, 2)} · margin {num(r.raw_margin, 2)}</span>
        </div>
        <HBars data={d.contributions.slice(0, 15)} nameKey="feature" valueKey="value" diverging />
      </Card>
    </div>
  </div>
}

/* ------------------------------------------------------------------ CCRED */
export function DriftPage(p: PageProps) {
  const [feature, setFeature] = useState<string | null>(null)
  const [series, setSeries] = useState('ccred')
  const s = useApi(`${base(p)}/ccred${feature ? `?feature=${encodeURIComponent(feature)}` : ''}`)
  const d = s.data
  if (s.error) return <ErrorBox e={s.error} />
  if (!d) return <Loading />
  return <div className="grid">
    <Card title="Window drift scores" sub="Marginal Wasserstein distance to held-out references, scale-normalized. CCRED is undefined when a predicted class has < 5 flows in a window."
      right={<Tabs options={['ccred', 'class_shap', 'raw_shap', 'all']} value={series} onChange={setSeries} />}>
      <Lines data={d.series} keys={series === 'all' ? ['raw_shap', 'class_shap', 'ccred'] : [series]} xLabel="window" yLabel="distance" />
    </Card>
    <Card title="Residual distribution for one feature" sub="Reference (reference_eval) vs current residuals, per predicted class."
      right={<select value={d.feature} onChange={(e) => setFeature(e.target.value)} style={{ width: 260 }}>
        {d.features.map((f: string) => <option key={f}>{f}</option>)}
      </select>}>
      <Histogram series={d.dist} valueKey="density" xLabel={`residual · ${d.feature}`} height={300} />
    </Card>
  </div>
}

/* ----------------------------------------------------------------- Alerts */
export function AlertsPage(p: PageProps) {
  const [mode, setMode] = useState('CCRED (primary)')
  const w = useApi<Any[]>(`${base(p)}/windows`)
  const s = useApi(`/runs/${p.run.id}/summary`)
  if (w.error || s.error) return <ErrorBox e={(w.error ?? s.error)!} />
  if (!w.data || !s.data) return <Loading />
  const op = mode !== 'CCRED (primary)'
  const t = s.data.thresholds[op ? 'u_plus_n' : 'evox_ccred']
  const rows = w.data.map((r) => ({ ...r, status: op ? r.operational_status : r.status, risk_shown: op ? r.operational_risk : r.risk }))
  const fallback = w.data.filter((r) => r.operational_method === 'u_plus_n').length
  return <div className="grid">
    <Card title="Alert stream" right={<Tabs options={['CCRED (primary)', 'Operational']} value={mode} onChange={setMode} />}
      sub={op ? `Operational recommendation: falls back to U+N on ${fallback} window(s) where CCRED is unavailable. Thresholds shown are U+N.` : 'Primary U + N + CCRED fusion. Windows lacking ≥5 flows of each predicted class are “Insufficient data”.'}>
      <StatusStrip windows={rows} />
      <div style={{ marginTop: 12 }}><Lines data={rows} keys={['risk_shown']} xLabel="window" yLabel="risk" lines={thresholdLines(t)} domain={[0, 1]} /></div>
    </Card>
    <Card title="Components per window" sub="Raw window means (not rank-scaled).">
      <Lines data={w.data} keys={['U', 'N', 'ccred']} xLabel="window" />
    </Card>
    <Card title="Windows"><Table rows={rows} cols={['i', 'window_index', 'U', 'N', 'ccred', 'risk', 'trust_index', 'status', 'operational_method', 'class_0_count', 'class_1_count']} max={500} /></Card>
  </div>
}

/* ------------------------------------------------------------ Experiments */
export function ExperimentsPage(p: PageProps) {
  const s = useApi(`/runs/${p.run.id}/summary`)
  return <Load path={`${base(p)}/experiments`}>{(d) => {
    const perf = d.performance
    return <div className="grid">
      <div className="grid g2">
        <Card title="Alert rate by monitoring method" sub="All methods share the same nominal 1% calibration budget; achieved test rates differ.">
          <HBars data={d.methods} nameKey="method" valueKey="alert_rate" />
        </Card>
        <Card title="Experiment status">
          <div className="grid" style={{ gap: 8 }}>
            {Object.entries(d.experiments as Record<string, string>).map(([k, v]) => (
              <div key={k} className="row" style={{ alignItems: 'flex-start', flexWrap: 'nowrap' }}>
                <Pill s={/^NOT RUN/i.test(v) ? 'bad' : 'ok'} /><b style={{ minWidth: 26 }}>{k}</b><span className="muted">{v}</span>
              </div>))}
          </div>
          {d.paired && <Banner tone="info"><b>Paired comparison vs U+N:</b> {d.paired.status.replace('_', ' ')}{d.paired.reason ? ` — ${d.paired.reason}` : ''}</Banner>}
        </Card>
      </div>
      <Card title="Method comparison"><Table rows={d.methods} cols={['method', 'windows', 'eligible_windows', 'availability', 'alert_rate', 'nondegraded_alert_rate',
        'degradation_window_recall', 'events', 'events_detected', 'high_confidence_errors', 'high_confidence_error_capture']} /></Card>
      {perf && <div className="grid g4">
        <Stat l="Throughput" v={`${int(Math.round(perf.flows_per_second))}/s`} n="flows scored + windowed, CPU" />
        <Stat l="Scoring time" v={`${num(perf.scoring_and_window_seconds, 2)} s`} n={`${int(perf.rows)} rows`} />
        <Stat l="TreeSHAP time" v={`${num(perf.shap_seconds, 2)} s`} />
        <Stat l="Dropped tail rows" v={int(perf.dropped_tail_rows)} n="incomplete final window" />
      </div>}
      {s.data?.limitations && <Card title="Documented limitations"><ul style={{ margin: 0, paddingLeft: 18 }}>{s.data.limitations.map((l: string) => <li key={l}>{l}</li>)}</ul></Card>}
    </div>
  }}</Load>
}

/* ---------------------------------------------------------------- Compare */
const RUN_NAMES: Record<string, string> = {
  supplied: 'DDoS original', revised_ddos: 'DDoS class-cond.', iot: 'IoT original', iot_exclusion_only: 'IoT feature-excl.',
  iot_feature_control: 'IoT dev-selected', revised_iot: 'IoT class-cond.',
}
export function ComparePage() {
  const [scen, setScen] = useState('test_unseen')
  const s = useApi<Any[]>('/compare')
  const rows = useMemo(() => (s.data ?? []).filter((r) => r.scenario === scen).map((r) => ({ ...r, name: RUN_NAMES[r.run] ?? r.run })), [s.data, scen])
  if (s.error) return <ErrorBox e={s.error} />
  if (!s.data) return <Loading />
  const scens = [...new Set(s.data.map((r) => r.scenario as string))]
  return <div className="grid">
    <div className="row"><Tabs options={scens} value={scen} onChange={setScen} /><span className="muted">{scenarioName(scen)}</span></div>
    <Card title="Accuracy, conformal coverage and alert rate" sub="Dashed reference: 90% nominal coverage. Balanced pools — not deployment prevalence.">
      <ResponsiveContainer width="100%" height={320}>
        <BarChart data={rows} margin={{ left: -10, right: 8, top: 8 }}>
          <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="name" stroke="var(--muted)" fontSize={11} tickLine={false} interval={0} />
          <YAxis stroke="var(--muted)" fontSize={11} tickLine={false} domain={[0, 1]} tickFormatter={(v) => `${Math.round(v * 100)}%`} />
          <Tooltip contentStyle={{ background: 'var(--panel)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }} formatter={(v: Any) => pct(v as number)} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          {['accuracy', 'coverage', 'alert_rate'].map((k, i) => <Bar key={k} dataKey={k} fill={COLORS[i]} radius={[3, 3, 0, 0]} />)}
        </BarChart>
      </ResponsiveContainer>
    </Card>
    <Card title="All metrics"><Table rows={rows} cols={['name', 'n', 'accuracy', 'recall', 'coverage', 'mean_set_size', 'empty_set_rate', 'alert_rate', 'availability', 'events']} /></Card>
  </div>
}

/* ---------------------------------------------------------------- Predict */
export function PredictPage(p: PageProps) {
  const [file, setFile] = useState<File | null>(null)
  const [over, setOver] = useState(false)
  const [busy, setBusy] = useState(false)
  const [res, setRes] = useState<{ data?: Any; error?: string }>({})
  const input = useRef<HTMLInputElement>(null)

  const submit = async () => {
    if (!file) return
    setBusy(true); setRes({})
    try {
      const fd = new FormData(); fd.append('file', file)
      const r = await fetch(`/api/runs/${p.run.id}/predict`, { method: 'POST', body: fd })
      const body = await r.json().catch(() => ({}))
      setRes(r.ok ? { data: body } : { error: body.detail ?? `${r.status} ${r.statusText}` })
    } catch (e) { setRes({ error: String(e) }) } finally { setBusy(false) }
  }

  if (!p.run.has_model) return <Banner tone="warn">This run has no saved model bundle. Choose another run.</Banner>
  const d = res.data
  return <div className="grid">
    <Card title={`Model: ${p.run.label}`} sub={`Requires all ${p.run.n_features} features from this run's schema; column names are normalized and extra columns ignored. IoT and DDoS schemas are not interchangeable. Max 50,000 rows.`}
      right={<a className="btn ghost" href={`/api/runs/${p.run.id}/sample-csv`} style={{ textDecoration: 'none' }}>Download sample CSV</a>}>
      <div className={`drop ${over ? 'over' : ''}`} onClick={() => input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); if (e.dataTransfer.files[0]) setFile(e.dataTransfer.files[0]) }}>
        <input ref={input} type="file" accept=".csv,text/csv" hidden onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        {file ? <><b>{file.name}</b> · {(file.size / 1024).toFixed(1)} KB</> : 'Drop a CSV of flows here, or click to choose'}
      </div>
      <div className="row" style={{ marginTop: 12 }}>
        <button className="btn" disabled={!file || busy} onClick={submit}>{busy ? 'Scoring…' : 'Score flows'}</button>
        {file && !busy && <button className="btn ghost" onClick={() => { setFile(null); setRes({}) }}>Clear</button>}
      </div>
    </Card>
    {res.error && <Banner tone="bad"><b>Scoring failed:</b> {res.error}</Banner>}
    {d && <>
      <div className="grid g4">
        <Stat l="Flows scored" v={int(d.rows)} />
        <Stat l="Predicted DDoS" v={int(d.attacks)} n={pct(d.attacks / Math.max(1, d.rows))} tone={d.attacks ? 'bad' : 'ok'} />
        <Stat l="Complete windows" v={int(d.windows)} n={`${int(d.unwindowed_rows)} rows outside a full 64-flow window`} />
        <Stat l="Model source" v={<span style={{ fontSize: 15 }}>{d.model_source}</span>} />
      </div>
      {d.window_rows.length > 0 && <Card title="Window reliability" sub="Strip shows the operational status (CCRED, falling back to U+N when a window lacks ≥5 flows of each predicted class)."><StatusStrip windows={d.window_rows.map((w: Any, i: number) => ({ ...w, i, status: w.operational_status ?? w.status }))} />
        <div style={{ marginTop: 10 }}><Table rows={d.window_rows} /></div></Card>}
      <Card title="Flow predictions" sub={d.rows > 500 ? 'First 500 rows shown. Use the CLI for full output.' : undefined}><Table rows={d.predictions} max={500} /></Card>
    </>}
  </div>
}

/* --------------------------------------------------------------- Run info */
export function RunInfoPage(p: PageProps) {
  return <Load path={`/runs/${p.run.id}/summary`}>{(s) => {
    const parts = Object.entries((s.data_audit?.partitions ?? {}) as Record<string, Any>).map(([name, v]) => ({
      partition: name, rows: v.rows, captures: v.captures, families: Object.keys(v.families ?? {}).length,
    }))
    const kv = (o: Any) => Object.entries(o ?? {}).map(([key, value]) => ({ key, value: typeof value === 'object' ? JSON.stringify(value) : value }))
    return <div className="grid">
      <div className="grid g4">
        <Stat l="Source" v={<span style={{ fontSize: 16 }}>{s.source}</span>} n={s.research_status} />
        <Stat l="Rows in audit" v={int(s.data_audit?.rows)} n={`${int(s.data_audit?.duplicate_rows)} duplicates · ${int(s.data_audit?.nonfinite_cells)} non-finite`} />
        <Stat l="Fit time" v={`${num(s.fit_seconds, 1)} s`} n={`peak RSS ${num(s.process_peak_rss_mib, 0)} MiB`} />
        <Stat l="Created" v={<span style={{ fontSize: 15 }}>{new Date(s.created_at_utc).toLocaleString()}</span>} n={`project v${s.project_version}`} />
      </div>
      {s.data_audit?.held_out_families?.length > 0 && <Banner tone="info"><b>Held-out (unseen) families:</b> {s.data_audit.held_out_families.join(', ')}</Banner>}
      <div className="grid g2">
        <Card title="Data partitions"><Table rows={parts} /></Card>
        <Card title="Configuration"><Table rows={kv(s.config)} /></Card>
        <Card title="Environment"><Table rows={[...kv(s.environment), ...kv(s.software)]} /></Card>
        <Card title="Limitations"><ul style={{ margin: 0, paddingLeft: 18 }}>{(s.limitations ?? []).map((l: string) => <li key={l}>{l}</li>)}</ul></Card>
      </div>
      <Card title={`Features (${s.features.length})`}><div className="row" style={{ gap: 6 }}>{s.features.map((f: string) => <span key={f} className="pill muted">{f}</span>)}</div></Card>
    </div>
  }}</Load>
}
