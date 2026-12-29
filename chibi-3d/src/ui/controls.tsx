import { useId, type ReactNode } from 'react'
import type { Doc } from '../core/doc'
import { newDoc } from '../core/doc'
import { useStore } from '../core/store'
export const read = (o: unknown, p: string) => p.split('.').reduce<any>((a, k) => a?.[k], o)
export function write<T>(o: T, p: string[], v: unknown): T { const [k, ...r] = p; return { ...(o as object), [k]: r.length ? write((o as any)[k] ?? {}, r, v) : v } as T }
const base = newDoc()
export const put = (path: string, v: unknown, draft = false) => useStore.getState().set(d => write<Doc>(d, path.split('.'), v), path, draft)
export function Slider({ label, path, min = 0, max = 1, step = .01, show, reset }: { label: string; path: string; min?: number; max?: number; step?: number; show?: (v: number) => string; reset?: number }) {
  const v = useStore(s => read(s.doc, path)) as number, id = useId(), geo = /^(face|hair|outfit)\./.test(path), home = reset ?? read(base, path), txt = show ? show(v) : max === 1 && min === 0 ? String(Math.round(v * 100)) : v.toFixed(2)
  return <div className="row"><label htmlFor={id}>{label}</label><output htmlFor={id}>{txt}</output><input id={id} type="range" min={min} max={max} step={step} value={v} title="Double-click to reset" style={{ '--p': `${(Math.min(max, Math.max(min, v)) - min) / (max - min) * 100}%` } as React.CSSProperties} onChange={e => put(path, +e.target.value, geo)} onPointerUp={() => useStore.getState().settle()} onKeyUp={() => useStore.getState().settle()} onBlur={() => useStore.getState().settle()} onDoubleClick={() => { if (home !== undefined) put(path, home) }} /></div>
}
export function Choice<T extends string>({ label, path, options }: { label?: string; path: string; options: readonly (readonly [T, string])[] }) {
  const v = useStore(s => read(s.doc, path)) as T
  return <div className="field">{label && <span className="cap">{label}</span>}<div className="chips" role="group" aria-label={label}>{options.map(([k, l]) => <button key={k} className={v === k ? 'chip on' : 'chip'} aria-pressed={v === k} onClick={() => put(path, k)}>{l}</button>)}</div></div>
}
export function Color({ label, path }: { label: string; path: string }) { const v = useStore(s => read(s.doc, path)) as string, id = useId(); return <div className="color"><label htmlFor={id}>{label}</label><span className="mono">{v}</span><input id={id} type="color" value={v} onChange={e => put(path, e.target.value)} /></div> }
export function Toggle({ label, path }: { label: string; path: string }) { const v = useStore(s => read(s.doc, path)) as boolean; return <label className="toggle"><span>{label}</span><input type="checkbox" checked={v} onChange={e => put(path, e.target.checked)} /><i /></label> }
export const Group = ({ title, children, hint }: { title: string; children: ReactNode; hint?: string }) => <section className="group"><h3>{title}</h3>{hint && <p className="hint">{hint}</p>}{children}</section>
