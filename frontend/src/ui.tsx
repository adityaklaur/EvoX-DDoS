import { useMemo, useState, type ReactNode } from 'react'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import type { Any } from './api'

export const COLORS = ['var(--c1)', 'var(--c2)', 'var(--c3)', 'var(--c4)', '#7a8b99', '#2f9e6b', '#b8527a', '#4a7fd1']
const axis = { stroke: 'var(--muted)', fontSize: 11, tickLine: false, axisLine: { stroke: 'var(--line)' } }
const tip = { contentStyle: { background: 'var(--panel)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12, color: 'var(--text)' }, labelStyle: { color: 'var(--muted)' } }

export const Card = ({ title, sub, children, right }: { title?: string; sub?: string; children: ReactNode; right?: ReactNode }) => (
  <section className="card">
    {(title || right) && <div className="row"><h2>{title}</h2><span className="spacer" />{right}</div>}
    {sub && <div className="sub">{sub}</div>}
    {children}
  </section>
)

export const Stat = ({ l, v, n, tone }: { l: string; v: ReactNode; n?: string; tone?: string }) => (
  <div className="card stat">
    <div className="l">{l}</div>
    <div className="v" style={tone ? { color: `var(--${tone})` } : undefined}>{v}</div>
    {n && <div className="n">{n}</div>}
  </div>
)

export const Pill = ({ s }: { s: string | null | undefined }) => <span className={`pill ${s ?? 'muted'}`}>{s ?? 'N/A'}</span>

export const Banner = ({ tone, children }: { tone: 'warn' | 'info' | 'bad'; children: ReactNode }) => <div className={`banner ${tone}`}>{children}</div>

export const Loading = () => <div className="grid g4">{[0, 1, 2, 3].map((i) => <div key={i} className="skeleton" />)}</div>
export const ErrorBox = ({ e }: { e: string }) => <Banner tone="bad">Could not load data: {e}</Banner>

export function Tabs({ options, value, onChange }: { options: string[]; value: string; onChange: (v: string) => void }) {
  return <div className="tabs">{options.map((o) => <button key={o} className={o === value ? 'on' : ''} onClick={() => onChange(o)}>{o}</button>)}</div>
}

export function Table({ rows, cols, max = 200 }: { rows: Any[]; cols?: string[]; max?: number }) {
  const keys = cols ?? Object.keys(rows[0] ?? {})
  const [sort, setSort] = useState<{ k: string; d: 1 | -1 } | null>(null)
  const sorted = useMemo(() => {
    if (!sort) return rows
    return [...rows].sort((a, b) => ((a[sort.k] ?? -Infinity) > (b[sort.k] ?? -Infinity) ? 1 : -1) * sort.d)
  }, [rows, sort])
  const fmt = (k: string, v: Any) => {
    if (k.endsWith('status') && typeof v === 'string') return <Pill s={v} />
    if (typeof v === 'number') return Number.isInteger(v) ? v.toLocaleString() : v.toFixed(4)
    if (typeof v === 'boolean') return v ? 'yes' : 'no'
    return v ?? '—'
  }
  if (!rows.length) return <div className="muted">No rows.</div>
  return (
    <div className="tablewrap">
      <table>
        <thead><tr>{keys.map((k) => (
          <th key={k} className="sort" onClick={() => setSort((s) => (s?.k === k ? { k, d: (-s.d) as 1 | -1 } : { k, d: -1 }))}>
            {k}{sort?.k === k ? (sort.d === 1 ? ' ▲' : ' ▼') : ''}
          </th>))}</tr></thead>
        <tbody>{sorted.slice(0, max).map((r, i) => <tr key={i}>{keys.map((k) => <td key={k}>{fmt(k, r[k])}</td>)}</tr>)}</tbody>
      </table>
    </div>
  )
}

/** Overlayed or stacked histogram from {edges, counts}[] keyed by series name. */
export function Histogram({ series, height = 260, xLabel, vline, stacked = false, valueKey = 'counts' }: {
  series: Record<string, Any>; height?: number; xLabel?: string; vline?: number | null; stacked?: boolean; valueKey?: string
}) {
  const names = Object.keys(series)
  const first = series[names[0]]
  if (!first || !first.edges?.length) return <div className="muted">No data.</div>
  const data = first.edges.slice(0, -1).map((e: number, i: number) => {
    const row: Any = { x: +((e + first.edges[i + 1]) / 2).toPrecision(4) }
    names.forEach((n) => { row[n] = series[n][valueKey][i] })
    return row
  })
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" vertical={false} />
        <XAxis dataKey="x" {...axis} type="number" domain={['dataMin', 'dataMax']} label={xLabel ? { value: xLabel, position: 'insideBottom', offset: -2, fill: 'var(--muted)', fontSize: 11 } : undefined} height={36} />
        <YAxis {...axis} />
        <Tooltip {...tip} />
        {names.length > 1 && <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 12 }} />}
        {vline != null && <ReferenceLine x={vline} stroke="var(--bad)" strokeDasharray="4 3" label={{ value: 'threshold', fill: 'var(--bad)', fontSize: 11 }} />}
        {names.map((n, i) => (
          <Area key={n} type="monotone" dataKey={n} stackId={stacked ? 's' : undefined} stroke={COLORS[i % COLORS.length]} fill={COLORS[i % COLORS.length]} fillOpacity={stacked ? 0.75 : 0.28} strokeWidth={1.5} />
        ))}
      </AreaChart>
    </ResponsiveContainer>
  )
}

export function Lines({ data, keys, height = 260, xKey = 'i', xLabel, yLabel, lines = [], domain }: {
  data: Any[]; keys: string[]; height?: number; xKey?: string; xLabel?: string; yLabel?: string
  lines?: { y: number; label: string; color: string }[]; domain?: [number, number]
}) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ left: yLabel ? 10 : -4, right: 12, top: 8 }}>
        <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" vertical={false} />
        <XAxis dataKey={xKey} {...axis} type="number" domain={['dataMin', 'dataMax']} height={36} label={xLabel ? { value: xLabel, position: 'insideBottom', offset: -2, fill: 'var(--muted)', fontSize: 11 } : undefined} />
        <YAxis {...axis} domain={domain} label={yLabel ? { value: yLabel, angle: -90, position: 'insideLeft', style: { textAnchor: 'middle' }, fill: 'var(--muted)', fontSize: 11 } : undefined} />
        <Tooltip {...tip} formatter={(v: Any) => (typeof v === 'number' ? v.toFixed(4) : v)} />
        {keys.length > 1 && <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 12 }} />}
        {lines.map((l) => <ReferenceLine key={l.label} y={l.y} stroke={l.color} strokeDasharray="5 4" label={{ value: l.label, fill: l.color, fontSize: 11, position: 'insideTopRight' }} />)}
        {keys.map((k, i) => <Line key={k} type="monotone" dataKey={k} stroke={COLORS[i % COLORS.length]} strokeWidth={1.8} dot={keys.length === 1 && data.length < 120 ? { r: 2 } : false} connectNulls />)}
      </LineChart>
    </ResponsiveContainer>
  )
}

export function HBars({ data, nameKey, valueKey, height, color = 'var(--c1)', diverging = false }: {
  data: Any[]; nameKey: string; valueKey: string; height?: number; color?: string; diverging?: boolean
}) {
  return (
    <ResponsiveContainer width="100%" height={height ?? Math.max(160, data.length * 22 + 30)}>
      <BarChart data={data} layout="vertical" margin={{ left: 20, right: 16 }}>
        <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" horizontal={false} />
        <XAxis type="number" {...axis} />
        <YAxis type="category" dataKey={nameKey} {...axis} width={150} interval={0} />
        <Tooltip {...tip} formatter={(v: Any) => (typeof v === 'number' ? v.toFixed(4) : v)} />
        <Bar dataKey={valueKey} radius={3} fill={color} isAnimationActive={false}
          shape={diverging ? ((p: Any) => <rect x={p.width < 0 ? p.x + p.width : p.x} y={p.y} width={Math.abs(p.width)} height={p.height} rx={3} fill={p.payload[valueKey] >= 0 ? 'var(--c2)' : 'var(--c1)'} />) : undefined} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export function XYCurve({ data, xLabel, yLabel, diagonal }: { data: { x: number; y: number }[]; xLabel: string; yLabel: string; diagonal?: boolean }) {
  return (
    <ResponsiveContainer width="100%" height={250}>
      <LineChart data={data} margin={{ left: 10, right: 12, top: 8 }}>
        <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" />
        <XAxis dataKey="x" type="number" domain={[0, 1]} {...axis} height={36} label={{ value: xLabel, position: 'insideBottom', offset: -2, fill: 'var(--muted)', fontSize: 11 }} />
        <YAxis type="number" domain={[0, 1]} {...axis} label={{ value: yLabel, angle: -90, position: 'insideLeft', style: { textAnchor: 'middle' }, fill: 'var(--muted)', fontSize: 11 }} />
        <Tooltip {...tip} formatter={(v: Any) => (typeof v === 'number' ? v.toFixed(3) : v)} />
        {diagonal && <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 1, y: 1 }]} stroke="var(--muted)" strokeDasharray="4 4" />}
        <Line dataKey="y" stroke="var(--c1)" strokeWidth={2} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  )
}

export function Legendish({ items }: { items: { name: string; color: string }[] }) {
  return <div className="legend">{items.map((i) => <span key={i.name}><i style={{ background: i.color }} />{i.name}</span>)}</div>
}

export function StatusStrip({ windows }: { windows: Any[] }) {
  const color: Record<string, string> = { Normal: 'var(--ok)', Warning: 'var(--warn)', Escalate: 'var(--bad)' }
  return (
    <div style={{ display: 'flex', gap: 2, flexWrap: 'wrap' }} aria-label="Window status strip">
      {windows.map((w, i) => <span key={i} title={`window ${w.i} · ${w.status}`} style={{ width: 8, height: 22, borderRadius: 2, background: color[w.status] ?? 'var(--line)' }} />)}
    </div>
  )
}
