// A part is plain arrays in the rest pose: position, normal, uv, colour, weights, one material slot.
import { gradient, meshField, type Field, type RawMesh, type V3 } from '../core/sdf'
import type { W } from './shape'
export interface PartData { slot: string; name: string; pos: number[]; nor: number[]; uv: number[]; col?: number[]; idx: number[]; weights: W[]; double?: boolean; noOutline?: boolean }
export type WeightFn = (x: number, y: number, z: number) => W

/** wrap uv round an axis; triangles that cross the back seam get their own vertices, so patterns never smear */
export function part(slot: string, name: string, m: RawMesh, w: WeightFn, axis: 'y' | 'arm' | 'leg' = 'y', extra: Partial<PartData> = {}): PartData {
  const n = m.pos.length / 3, pos = m.pos.slice(), nor = m.nor.slice(), uv = new Array(n * 2), idx = m.idx.slice(), src = Array.from({ length: n }, (_, i) => i)
  for (let i = 0; i < n; i++) {
    const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2]
    let u: number, v = y
    if (axis === 'leg') u = Math.atan2(Math.abs(x) - .044, z) / Math.PI / 2
    else if (axis === 'arm' || Math.abs(x) > .095 && y > .42 && y < .66) { const s = (Math.abs(x) - .071) * .669 - (y - .612) * .743, q = (Math.abs(x) - .071) * .743 + (y - .612) * .669; u = Math.atan2(q, z) / Math.PI / 2; v = .612 - s }
    else u = Math.atan2(x, z) / Math.PI / 2
    uv[i * 2] = u * 2; uv[i * 2 + 1] = v * 4
  }
  const dup = new Map<number, number>()
  for (let t = 0; t < idx.length; t += 3) {
    const us = [0, 1, 2].map(k => uv[idx[t + k] * 2])
    if (Math.max(...us) - Math.min(...us) < 1) continue
    for (let k = 0; k < 3; k++) if (us[k] < 0) {
      const o = idx[t + k]; let d = dup.get(o)
      if (d === undefined) { d = pos.length / 3; dup.set(o, d); pos.push(pos[o * 3], pos[o * 3 + 1], pos[o * 3 + 2]); nor.push(nor[o * 3], nor[o * 3 + 1], nor[o * 3 + 2]); uv.push(uv[o * 2] + 2, uv[o * 2 + 1]); src.push(o) }
      idx[t + k] = d
    }
  }
  const ws: W[] = []
  for (let i = 0; i < pos.length / 3; i++) ws.push(i < n ? w(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]) : ws[src[i]])
  return { slot, name, pos, nor, uv, idx, weights: ws, ...extra }
}
export function fromField(slot: string, name: string, f: Field, min: V3, max: V3, cell: number, w: WeightFn, axis: 'y' | 'arm' | 'leg' = 'y', extra: Partial<PartData> = {}) { return part(slot, name, meshField(f, min, max, cell), w, axis, extra) }

/** closed solids must face outwards: a negative volume means the winding is inside out */
export function outward(m: RawMesh): RawMesh {
  let v = 0; const p = m.pos
  for (let t = 0; t < m.idx.length; t += 3) { const a = m.idx[t] * 3, b = m.idx[t + 1] * 3, c = m.idx[t + 2] * 3; v += p[a] * (p[b + 1] * p[c + 2] - p[b + 2] * p[c + 1]) - p[a + 1] * (p[b] * p[c + 2] - p[b + 2] * p[c]) + p[a + 2] * (p[b] * p[c + 1] - p[b + 1] * p[c]) }
  if (v < 0) { for (let t = 0; t < m.idx.length; t += 3) { const q = m.idx[t + 1]; m.idx[t + 1] = m.idx[t + 2]; m.idx[t + 2] = q } m.nor = normals(m.pos, m.idx) }
  return m
}
/** a sheet given as rows of points; normals from the sheet itself */
export function grid(rows: [number, number, number][][], closed = false): RawMesh {
  const R = rows.length, C = rows[0].length, pos: number[] = [], idx: number[] = []
  for (const r of rows) for (const p of r) pos.push(...p)
  for (let i = 0; i < R - 1; i++) for (let j = 0; j < (closed ? C : C - 1); j++) { const a = i * C + j, b = i * C + (j + 1) % C, c = a + C, d = b + C; idx.push(a, c, b, b, c, d) }
  return { pos, idx, nor: normals(pos, idx) }
}
export function normals(pos: number[], idx: number[]) {
  const n = new Array(pos.length).fill(0)
  for (let t = 0; t < idx.length; t += 3) {
    const [a, b, c] = [idx[t] * 3, idx[t + 1] * 3, idx[t + 2] * 3]
    const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2], vx = pos[c] - pos[a], vy = pos[c + 1] - pos[a + 1], vz = pos[c + 2] - pos[a + 2]
    const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx
    for (const q of [a, b, c]) { n[q] += x; n[q + 1] += y; n[q + 2] += z }
  }
  for (let i = 0; i < n.length; i += 3) { const l = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1; n[i] /= l; n[i + 1] /= l; n[i + 2] /= l }
  return n
}
/** give a sheet a back and rims, so cloth has real thickness and no edge looks like paper */
export function thicken(rows: [number, number, number][][], t: number): RawMesh {
  const m = grid(rows), R = rows.length, C = rows[0].length, n = R * C
  const pos = m.pos.slice(), idx = m.idx.slice()
  for (let i = 0; i < n; i++) pos.push(m.pos[i * 3] - m.nor[i * 3] * t, m.pos[i * 3 + 1] - m.nor[i * 3 + 1] * t, m.pos[i * 3 + 2] - m.nor[i * 3 + 2] * t)
  for (let k = 0; k < m.idx.length; k += 3) idx.push(m.idx[k] + n, m.idx[k + 2] + n, m.idx[k + 1] + n)
  const loop: number[] = []
  for (let j = 0; j < C; j++) loop.push(j)
  for (let i = 1; i < R; i++) loop.push(i * C + C - 1)
  for (let j = C - 2; j >= 0; j--) loop.push((R - 1) * C + j)
  for (let i = R - 2; i > 0; i--) loop.push(i * C)
  for (let k = 0; k < loop.length; k++) { const a = loop[k], b = loop[(k + 1) % loop.length]; idx.push(a, b, a + n, b, b + n, a + n) }
  return outward({ pos, idx, nor: normals(pos, idx) })
}
export function merge(ms: RawMesh[]): RawMesh { const o: RawMesh = { pos: [], nor: [], idx: [] }; for (const m of ms) { const b = o.pos.length / 3; for (const v of m.pos) o.pos.push(v); for (const v of m.nor) o.nor.push(v); for (const i of m.idx) o.idx.push(i + b) } return o }
export { gradient }
