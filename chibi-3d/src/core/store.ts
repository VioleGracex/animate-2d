import { create } from 'zustand'
import { newDoc, repair, type Doc } from './doc'
import { strFromU8, strToU8, unzipSync, zipSync } from 'fflate'
export interface Asset { name: string; bytes: Uint8Array }
/** imported files live next to the document, by id, so undo never copies megabytes */
export const assets = new Map<string, Asset>()
interface Store { doc: Doc; past: Doc[]; future: Doc[]; draft: boolean; stamp: string; at: number; saved: Doc | null
  set: (f: (d: Doc) => Doc, group?: string, draft?: boolean) => void; settle: () => void; undo: () => void; redo: () => void; open: (d: Doc) => void; markSaved: () => void }
export const useStore = create<Store>((set, get) => ({
  doc: newDoc(), past: [], future: [], draft: false, stamp: '', at: 0, saved: null,
  // changes of one control in quick succession are one undo step
  set: (f, group = '', draft = false) => { const s = get(), doc = f(s.doc), now = Date.now(); if (doc === s.doc) return; const join = group !== '' && group === s.stamp && now - s.at < 900; set({ doc, past: join ? s.past : [...s.past.slice(-99), s.doc], future: [], stamp: group, at: now, draft }) },
  settle: () => { if (get().draft) set({ draft: false }) },
  undo: () => { const s = get(); if (s.past.length) set({ doc: s.past[s.past.length - 1], past: s.past.slice(0, -1), future: [s.doc, ...s.future], stamp: '', draft: false }) },
  redo: () => { const s = get(); if (s.future.length) set({ doc: s.future[0], past: [...s.past, s.doc], future: s.future.slice(1), stamp: '', draft: false }) },
  open: d => set({ doc: d, past: [], future: [], stamp: '', saved: d, draft: false }), markSaved: () => set({ saved: get().doc }),
}))
export function projectBytes(d: Doc): Uint8Array {
  const files: Record<string, Uint8Array> = { 'character.json': strToU8(JSON.stringify(d, null, 1)) }, a = d.source.asset && assets.get(d.source.asset)
  if (d.source.kind === 'import') { if (!a) throw new Error('The imported model is missing, so this project cannot be saved.'); files['model/' + a.name] = a.bytes }
  return zipSync(files, { level: 6 })
}
export function readProject(b: Uint8Array): Doc {
  let z: Record<string, Uint8Array>; try { z = unzipSync(b) } catch { throw new Error('This file is not a Chibi Studio project.') }
  if (!z['character.json']) throw new Error('This file is not a Chibi Studio project: character.json is missing.')
  const d = repair(JSON.parse(strFromU8(z['character.json'])))
  if (d.source.kind === 'import') { const k = Object.keys(z).find(n => n.startsWith('model/') && z[n].length); if (!k) throw new Error('The project has no model file inside.'); const id = d.source.asset || crypto.randomUUID(); d.source.asset = id; assets.set(id, { name: k.slice(6), bytes: z[k] }) }
  return d
}
const db = () => new Promise<IDBDatabase>((r, j) => { const q = indexedDB.open('chibi-studio', 1); q.onupgradeneeded = () => q.result.createObjectStore('kv'); q.onsuccess = () => r(q.result); q.onerror = () => j(q.error) })
export async function keep(key: string, v: unknown) { const d = await db(); await new Promise<void>((r, j) => { const t = d.transaction('kv', 'readwrite'); t.objectStore('kv').put(v, key); t.oncomplete = () => r(); t.onerror = () => j(t.error) }); d.close() }
export async function recall<T>(key: string): Promise<T | undefined> { const d = await db(); const v = await new Promise<T | undefined>((r, j) => { const q = d.transaction('kv').objectStore('kv').get(key); q.onsuccess = () => r(q.result as T); q.onerror = () => j(q.error) }); d.close(); return v }
