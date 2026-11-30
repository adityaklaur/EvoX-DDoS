import { useEffect, useState } from 'react'

export type Run = {
  id: string; label: string; kind: 'original' | 'control' | 'synthetic'; source: string; dataset: string
  research_status?: string; n_features: number; scenarios: string[]; conformal_mode: string; has_model: boolean
}
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Any = any

export async function get<T = Any>(path: string): Promise<T> {
  const r = await fetch('/api' + path)
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `${r.status} ${r.statusText}`)
  return r.json()
}

export function useApi<T = Any>(path: string | null) {
  const [state, set] = useState<{ data?: T; error?: string; loading: boolean }>({ loading: !!path })
  useEffect(() => {
    if (!path) return
    let live = true
    set((s) => ({ data: s.data, loading: true }))
    get<T>(path).then((data) => live && set({ data, loading: false }), (e) => live && set({ error: String(e.message ?? e), loading: false }))
    return () => { live = false }
  }, [path])
  return state
}

export const pct = (v: number | null | undefined, d = 1) => (v == null ? 'N/A' : (v * 100).toFixed(d) + '%')
export const num = (v: number | null | undefined, d = 3) => (v == null ? 'N/A' : v.toFixed(d))
export const int = (v: number | null | undefined) => (v == null ? 'N/A' : v.toLocaleString())
export const label = (s: string) => s.replace(/^test_/, '').replace(/_/g, ' ')

const SCENARIOS: Record<string, string> = {
  test_known: 'Known families (held-out rows)',
  test_unseen: 'Unseen attack families',
  test_mixture: '90% attack mixture',
}
export const scenarioName = (s: string) => SCENARIOS[s] ?? s
