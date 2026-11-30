import { useEffect, useState, type ReactNode } from 'react'
import { scenarioName, useApi, type Run } from './api'
import { Banner, ErrorBox, Loading } from './ui'
import {
  AlertsPage, ClassificationPage, ComparePage, DriftPage, ExperimentsPage, ExplainPage, NoveltyPage, OverviewPage,
  PredictPage, RunInfoPage, UncertaintyPage, type PageProps,
} from './pages'

type PageDef = { id: string; title: string; ico: string; blurb: string; scoped: boolean; C: (p: PageProps) => ReactNode }

const PAGES: PageDef[] = [
  { id: 'overview', title: 'Overview', ico: '◎', scoped: true, C: OverviewPage, blurb: 'Window-level reliability status and headline detection metrics for the selected run and scenario.' },
  { id: 'classification', title: 'Classification', ico: '▦', scoped: true, C: ClassificationPage, blurb: 'XGBoost benign-vs-DDoS performance: confusion matrix, ROC / PR curves, score separation and per-family recall.' },
  { id: 'uncertainty', title: 'Conformal uncertainty', ico: '◐', scoped: true, C: UncertaintyPage, blurb: 'Split-conformal prediction sets. Coverage is marginal and assumes exchangeability with the calibration data.' },
  { id: 'novelty', title: 'OOD novelty', ico: '✦', scoped: true, C: NoveltyPage, blurb: 'Mean k-nearest-neighbour distance to the training reference in standardized feature space.' },
  { id: 'explain', title: 'SHAP explanations', ico: '≋', scoped: true, C: ExplainPage, blurb: 'Exact TreeSHAP attributions (log-odds) — global importance and per-flow contributions.' },
  { id: 'drift', title: 'CCRED drift', ico: '∿', scoped: true, C: DriftPage, blurb: 'Class-conditional residual explanation drift: SHAP minus its expectation given U and N, compared to a held-out reference.' },
  { id: 'alerts', title: 'Joint risk & alerts', ico: '⚑', scoped: true, C: AlertsPage, blurb: 'Fused U + N + CCRED risk per 64-flow window with calibrated warning (5%) and escalation (1%) thresholds.' },
  { id: 'experiments', title: 'Experiments', ico: '⚗', scoped: true, C: ExperimentsPage, blurb: 'Nine internal monitoring baselines under a common nominal alarm budget, plus experiment status E1–E7.' },
  { id: 'compare', title: 'Compare runs', ico: '⇄', scoped: false, C: ComparePage, blurb: 'Reliability comparison across original and control runs (reliability_comparison.csv).' },
  { id: 'predict', title: 'Score new flows', ico: '⇪', scoped: false, C: PredictPage, blurb: 'Upload a CSV of flows and score it with the selected run’s saved model. Nothing is captured or blocked.' },
  { id: 'info', title: 'Run details', ico: 'ⓘ', scoped: false, C: RunInfoPage, blurb: 'Configuration, data partitions, environment and documented limitations.' },
]

function readHash() {
  const q = new URLSearchParams(location.hash.slice(1))
  return { page: q.get('page') ?? 'overview', run: q.get('run'), scenario: q.get('scenario') }
}

function useTheme() {
  const [theme, setTheme] = useState<string>(() => {
    try { return localStorage.getItem('evox-theme') ?? 'auto' } catch { return 'auto' }
  })
  useEffect(() => {
    if (theme === 'auto') document.documentElement.removeAttribute('data-theme')
    else document.documentElement.setAttribute('data-theme', theme)
    try { localStorage.setItem('evox-theme', theme) } catch { /* storage unavailable */ }
  }, [theme])
  return [theme, setTheme] as const
}

export default function App() {
  const runs = useApi<Run[]>('/runs')
  const init = readHash()
  const [page, setPage] = useState(init.page)
  const [runId, setRunId] = useState<string | null>(init.run)
  const [scenario, setScenario] = useState<string | null>(init.scenario)
  const [theme, setTheme] = useTheme()

  const list = runs.data ?? []
  const run = list.find((r) => r.id === runId) ?? list[0]
  const scen = run && scenario && run.scenarios.includes(scenario) ? scenario : run?.scenarios[0]
  const def = PAGES.find((p) => p.id === page) ?? PAGES[0]

  useEffect(() => {
    if (!run || !scen) return
    const q = new URLSearchParams({ page: def.id, run: run.id, scenario: scen })
    history.replaceState(null, '', '#' + q.toString())
  }, [def.id, run, scen])

  const groups: [string, Run[]][] = [
    ['Original runs', list.filter((r) => r.kind === 'original')],
    ['Exploratory controls', list.filter((r) => r.kind === 'control')],
    ['Synthetic', list.filter((r) => r.kind === 'synthetic')],
  ]

  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">
          <div className="logo">EX</div>
          <div><b>EvoX-DDoS</b><small>Detection · reliability monitoring</small></div>
        </div>
        <div className="field">
          <label htmlFor="run">Run</label>
          <select id="run" value={run?.id ?? ''} onChange={(e) => setRunId(e.target.value)} disabled={!list.length}>
            {groups.filter(([, rs]) => rs.length).map(([g, rs]) => (
              <optgroup key={g} label={g}>{rs.map((r) => <option key={r.id} value={r.id}>{r.label}</option>)}</optgroup>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="scen">Evaluation scenario</label>
          <select id="scen" value={scen ?? ''} onChange={(e) => setScenario(e.target.value)} disabled={!run || !def.scoped}>
            {run?.scenarios.map((s) => <option key={s} value={s}>{scenarioName(s)}</option>)}
          </select>
        </div>
        <nav>
          {PAGES.map((p) => (
            <button key={p.id} className={p.id === def.id ? 'on' : ''} onClick={() => setPage(p.id)}>
              <span className="ico" aria-hidden>{p.ico}</span>{p.title}
            </button>
          ))}
        </nav>
        <div className="foot">
          <div className="row" style={{ marginBottom: 8 }}>
            <span>Theme</span><span className="spacer" />
            <select value={theme} onChange={(e) => setTheme(e.target.value)} style={{ width: 'auto', padding: '3px 6px' }}>
              <option value="auto">Auto</option><option value="light">Light</option><option value="dark">Dark</option>
            </select>
          </div>
          Offline research prototype. Windows are shuffled simulations; a DDoS prediction and a reliability alert describe different outcomes.
        </div>
      </aside>
      <main className="main">
        <div className="head">
          <div>
            <h1>{def.title}</h1>
            <p>{def.blurb}</p>
          </div>
          {run && <div className="row">
            <span className={`pill ${run.kind === 'original' ? 'ok' : run.kind === 'control' ? 'warn' : 'bad'}`}>{run.kind}</span>
            <span className="pill muted">{run.n_features} features</span>
            <span className="pill muted">{run.conformal_mode} conformal</span>
          </div>}
        </div>
        {runs.error && <ErrorBox e={`${runs.error}. Is the API running? (uvicorn api.main:app --port 8000)`} />}
        {runs.loading && <Loading />}
        {run && scen && <>
          <SourceBanner run={run} />
          <def.C key={`${def.id}:${run.id}:${def.scoped ? scen : ''}`} run={run} scenario={scen} runs={list} />
        </>}
        {!runs.loading && !runs.error && !list.length && <Banner tone="warn">No saved runs found under results/. Run the documented pipeline first.</Banner>}
      </main>
    </div>
  )
}

function SourceBanner({ run }: { run: Run }) {
  if (run.kind === 'synthetic' || run.source === 'synthetic')
    return <Banner tone="bad"><b>DEMO / SYNTHETIC</b> — generated flows for software verification. Not CIC-DDoS2019 research evidence.</Banner>
  if (run.source === 'reliability_reanalysis')
    return <Banner tone="warn"><b>Exploratory reanalysis.</b> Historical test results were inspected before this control was run. Not independent confirmation or a validated upgrade.</Banner>
  return <Banner tone="info">Exploratory saved-data run. Monitoring windows are shuffled simulations; genuine chronology is not established.
    {run.dataset === 'iot' && ' The IoT model is trained separately — this is not CIC-DDoS2019 → IoT transfer.'}</Banner>
}
