// Hair as separate sculpted locks laid over the skull. Each lock is its own closed, tapering volume.
import * as THREE from 'three'
import { clamp, lerp, smooth, type RawMesh } from '../core/sdf'
import type { Hair } from '../core/doc'
import { HEAD_C } from './shape'
import { normals, outward, part, type PartData } from './mesh'
import { HEAD_ONLY, skirtWeights } from './shape'
void skirtWeights
const TILT = 14 * Math.PI / 180, PY = Math.cos(TILT), PZ = -Math.sin(TILT), FY = Math.sin(TILT), FZ = Math.cos(TILT), RAD = Math.PI / 180
type P = [number, number, number]
interface Lock { phi: number; hw: number; end: number; th: number; off?: number; start?: number; sweep?: number; curl?: number; wave?: number; tip?: number; seed?: number; taper?: number; hi?: number }

export function buildHair(h: Hair, hairline: number, headW: number): PartData[] {
  const vol = lerp(.007, .03, h.volume), rx = headW + .008 + vol, ry = .137 + .006 + vol, rz = .137 + .007 + vol
  const equator = (phi: number) => { const c = Math.cos(phi) * FY; return Math.atan2(PY, -c) }
  /** point on the hair surface: phi round the crown, y where it has come down to, r extra radius */
  const shell = (phi: number, th: number, drop: number, r: number, k: number): P => {
    const e = equator(phi), t = Math.min(th, e), s = Math.sin(t), c = Math.cos(t)
    const dx = s * Math.sin(phi), dy = c * PY + s * Math.cos(phi) * FY, dz = c * PZ + s * Math.cos(phi) * FZ
    return [HEAD_C[0] + dx * (rx + r) * k, HEAD_C[1] + dy * (ry + r) - drop, HEAD_C[2] + dz * (rz + r) * k]
  }
  const locks: RawMesh[] = [], cols: number[] = [], uvs: number[] = []
  const cr = new THREE.Color(h.color), ct = new THREE.Color(h.tipColor), ch = new THREE.Color(h.highlight), tmp = new THREE.Color()
  const rnd = (n: number) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v) }
  const paint = (t: number, hi: number, u: number) => { tmp.copy(cr).lerp(ct, smooth(.35, 1, t) * h.tipAmount * 1.2 > 1 ? 1 : smooth(.35, 1, t) * h.tipAmount * 1.2).lerp(ch, clamp(hi * h.highlightAmount)); const s = 1 - .13 * Math.pow(Math.abs(u), 3); cols.push(tmp.r * s, tmp.g * s, tmp.b * s) }
  const add = (rows: P[][], ts: number[], hi: number) => { // rows of closed rings
    const C = rows[0].length, pos: number[] = [], idx: number[] = []
    rows.forEach((r, i) => r.forEach((p, j) => { pos.push(...p); paint(ts[i], hi, j < C / 2 ? j / (C / 2 - 1) * 2 - 1 : 1); uvs.push(j / C, ts[i]) }))
    for (let i = 0; i < rows.length - 1; i++) for (let j = 0; j < C; j++) { const a = i * C + j, b = i * C + (j + 1) % C, c = a + C, d = b + C; idx.push(a, c, b, b, c, d) }
    for (const [ri, f] of [[0, true], [rows.length - 1, false]] as const) for (let j = 1; j < C - 1; j++) { const a = ri * C; f ? idx.push(a, a + j, a + j + 1) : idx.push(a, a + j + 1, a + j) }
    locks.push(outward({ pos, idx, nor: normals(pos, idx) }))
  }
  const U = 9
  const lock = (l: Lock) => {
    const rows: P[][] = [], ts: number[] = [], n = 20, e = equator(l.phi), start = l.start ?? .1, yE = HEAD_C[1], dropMax = Math.max(0, yE - l.end)
    const arc = (e - start) * (ry + rz) / 2, full = arc + dropMax
    // locks that end on the dome stop at the angle where the dome is that low
    let stop = 1
    if (l.end > yE) { for (let q = start; q < e; q += .01) if (shell(l.phi, q, 0, 0, 1)[1] < l.end) { stop = (q - start) * (ry + rz) / 2 / full; break } }
    const taper = l.taper ?? .42, seed = l.seed ?? 0
    for (let i = 0; i <= n; i++) {
      const t = i / n, s = t * full * stop, th = s < arc ? start + s / arc * (e - start) : e, drop = Math.max(0, s - arc)
      const w = l.hw * Math.pow(clamp((1 - t) / taper), .62) * lerp(.75, 1, smooth(0, .3, t)), thick = l.th * Math.pow(clamp((1 - t) / .5), .5) * lerp(.55, 1, smooth(0, .25, t))
      const dn = dropMax > 0 ? drop / Math.max(dropMax, .001) : 0, k = 1 - (l.curl ?? 0) * dn * dn
      const mid = l.phi + (l.sweep ?? 0) * t * t + (h.wave * .16) * Math.sin(t * 9 + seed * 6) * smooth(.3, 1, t)
      const wr = h.wave * .012 * Math.sin(t * 13 + seed * 9) * smooth(.4, 1, t)
      const ring: P[] = []
      for (let j = 0; j < U; j++) { const u = j / (U - 1) * 2 - 1; ring.push(shell(mid + u * w, th, drop, (l.off ?? 0) + wr + thick * (1 - Math.pow(Math.abs(u), 2.4)), k)) }
      for (let j = U - 2; j > 0; j--) { const u = j / (U - 1) * 2 - 1; ring.push(shell(mid + u * w * .9, th, drop, (l.off ?? 0) + wr - thick * .55 * (1 - u * u), k)) }
      rows.push(ring); ts.push(t)
    }
    add(rows, ts, l.hi ?? 0)
  }
  const T = lerp(.006, .016, h.thickness), out: PartData[] = []
  if (h.back !== 'bald') {
    // the scalp under the locks: closed, so no skin shows between them
    const front = lerp(1.02, .66, hairline), cap: P[][] = []
    for (let i = 0; i <= 26; i++) { const r: P[] = []; for (let j = 0; j < 48; j++) { const phi = j / 48 * Math.PI * 2, f = Math.cos(phi), edge = f > .25 ? lerp(1.62, front, smooth(.25, .8, f)) : lerp(1.62, 1.95, smooth(.25, -.35, f)), q = i <= 24 ? i / 24 * edge : edge, e = equator(phi); r.push(shell(phi, Math.min(q, e), Math.max(0, q - e) * .13, i <= 24 ? lerp(-vol * .8 - .002, -vol - .003, smooth(.7, 1, i / 24)) : -vol - .014, 1)) } cap.push(r) }
    add(cap, cap.map((_, i) => i / cap.length * .3), 0)
  }
  const endY = { bald: 1, buzz: 1, short: .755, bob: lerp(.725, .675, h.length), medium: lerp(.66, .58, h.length), long: lerp(.54, .36, h.length) }[h.back]
  const hi = (i: number) => rnd(i + 3) > .62 ? rnd(i + 9) : 0
  if (h.back !== 'bald' && h.back !== 'buzz') {
    const curl = (h.back === 'short' ? .16 : h.back === 'bob' ? .2 : .14) * (h.curl * 2 - .35) - h.flick * .06
    const n = 12
    for (let i = 0; i < n; i++) { const a = lerp(80, 280, i / (n - 1)); lock({ phi: a * RAD, hw: 14.5 * RAD, end: endY + (rnd(i) - .5) * .03 + (i % 2 ? .012 : 0), th: T, off: i % 2 ? .0035 : 0, curl, seed: rnd(i + 40), hi: hi(i), taper: .2 }) }
    for (let i = 0; i < 9; i++) { const a = lerp(92, 268, i / 8); lock({ phi: a * RAD, hw: 15 * RAD, end: endY - .012, th: T * .8, off: -.012, curl: curl + .05, seed: rnd(i + 70), taper: .16 }) }
    // flicked ends
    if (h.flick > .05) for (const [a, d] of [[100, 1], [260, -1], [128, 1], [232, -1]]) lock({ phi: a * RAD, hw: 7 * RAD, end: endY + .006, th: T * .8, off: .006, curl: -h.flick * .38, sweep: d * -.1, seed: a, taper: .5 })
    // side locks before the ears
    const sy = lerp(.77, h.back === 'short' ? .72 : .64, h.sideLength)
    for (const s of [1, -1]) { lock({ phi: s * 68 * RAD, hw: 10.5 * RAD, end: sy, th: T, off: .004, curl: .1 + h.curl * .1, seed: s + 5, hi: .4 }); lock({ phi: s * 57 * RAD, hw: 6.5 * RAD, end: sy + .035, th: T * .9, off: .007, curl: .06, sweep: s * .07, seed: s + 9, taper: .6 }) }
  }
  const by = lerp(.835, .778, h.bangLength), B = T * .95
  const bang = (a: number, w: number, y: number, sw = 0, o = .004, i = 0, tp = .34) => lock({ phi: a * RAD, hw: w * RAD, end: y, th: B, off: o, start: .16, sweep: sw, seed: i, taper: tp, hi: hi(i + 20) })
  if (h.back !== 'bald') switch (h.bangs) {
    case 'straight': for (let i = 0; i < 7; i++) bang(lerp(-46, 46, i / 6), 9.5, by, 0, i % 2 ? .006 : .003, i, .16); break
    case 'soft': [[-46, 9, .015], [-31, 9.5, .004], [-16, 9, -.004], [-3, 8, .006], [11, 9, -.003], [27, 9.5, .003], [44, 9, .014]].forEach(([a, w, d], i) => bang(a, w, by + d, a > 0 ? .09 : -.07, i % 2 ? .008 : .003, i)); bang(4, 4.5, by + .012, .12, .011, 9, .7); bang(-22, 5, by + .014, -.12, .011, 10, .7); break
    case 'swept': [[-34, 10, .02, .3], [-20, 11, .008, .42], [-4, 11, 0, .5], [12, 11, -.004, .48], [30, 10, -.012, .3], [-46, 8, .012, -.05]].forEach(([a, w, d, s], i) => bang(a, w, by + d, s, .003 + i % 3 * .003, i)); break
    case 'parted': for (const s of [1, -1]) [[8, 9, .035, .42], [17, 10, .015, .46], [29, 10, -.005, .36], [43, 9, -.03, .2]].forEach(([a, w, d, q], i) => bang(s * a, w, by + d, s * q, .003 + i % 2 * .004, i + 5 * s)); break
    case 'spiky': [[-48, 8, 0], [-33, 9, -.012], [-17, 8, .008], [-3, 9, -.016], [13, 8, .004], [28, 9, -.012], [45, 8, 0]].forEach(([a, w, d], i) => bang(a, w, by + d, (rnd(i) - .5) * .3, .003 + i % 2 * .006, i, .85)); break
  }
  if (h.back === 'short' && h.bangs === 'spiky') for (let i = 0; i < 9; i++) lock({ phi: (i / 9 * 360 + 20) * RAD, hw: 13 * RAD, start: .05, end: .9, th: T * 1.3, off: .008, curl: -.1, seed: i, taper: .85, hi: hi(i + 50) })

  // tails, buns and braids follow a curve in space
  const tube = (pts: P[], r: (t: number) => number, flat: number, hv: number, t0 = .2) => {
    const c = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), n = 28, rows: P[][] = [], ts: number[] = []
    for (let i = 0; i <= n; i++) { const t = i / n, p = c.getPoint(t), d = c.getTangent(t), o = new THREE.Vector3(p.x, 0, p.z - HEAD_C[2]).normalize(); if (o.lengthSq() < .1) o.set(0, 0, -1); const s = new THREE.Vector3().crossVectors(d, o).normalize(), q = new THREE.Vector3().crossVectors(s, d).normalize(), R = r(t), ring: P[] = []; for (let j = 0; j < 12; j++) { const a = -j / 12 * Math.PI * 2; ring.push([p.x + s.x * Math.cos(a) * R + q.x * Math.sin(a) * R * flat, p.y + s.y * Math.cos(a) * R + q.y * Math.sin(a) * R * flat, p.z + s.z * Math.cos(a) * R + q.z * Math.sin(a) * R * flat]) } rows.push(ring); ts.push(lerp(t0, 1, t)) }
    add(rows, ts, hv)
  }
  const tailLen = lerp(.14, .42, h.length), ties: P[] = []
  const tail = (o: P, dir: P, fat: number) => { for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2, q = i === 6 ? 0 : fat * .55, dx = Math.cos(a) * q, dz = Math.sin(a) * q, L = tailLen * (1 - rnd(i) * .18), wv = h.wave * .03; tube([o, [o[0] + dir[0] * .035 + dx, o[1] + .012, o[2] + dir[2] * .035 + dz], [o[0] + dir[0] * .065 + dx * 1.7, o[1] - L * .35, o[2] + dir[2] * .065 + dz * 1.7], [o[0] + dir[0] * (.06 + wv) + dx * 1.5, o[1] - L * .7, o[2] + dir[2] * .06 + dz * 1.5 + wv], [o[0] + dir[0] * .05 + dx * .5, o[1] - L, o[2] + dir[2] * .05 + dz * .5]], t => fat * .62 * Math.sin(Math.PI * Math.pow(clamp(t * .97 + .02), .55)) + .0008, .85, hi(i + 60)) } ties.push([o[0] + dir[0] * .012, o[1] + .004, o[2] + dir[2] * .012]) }
  const braid = (pts: P[], r: number, n: number) => { const c = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))); for (let i = 0; i < n; i++) for (const s of [1, -1]) { const t = (i + (s > 0 ? 0 : .5)) / n, t2 = Math.min(1, t + 1.25 / n), a = c.getPoint(t), b = c.getPoint(t2), d = b.clone().sub(a).normalize(), o = new THREE.Vector3(a.x, (a.y - HEAD_C[1]) * .5, a.z - HEAD_C[2]).normalize(), side = new THREE.Vector3().crossVectors(d, o).normalize(), R = r * lerp(1, .6, t); a.addScaledVector(side, s * R * .75).addScaledVector(o, R * .1); b.addScaledVector(side, -s * R * .25).addScaledVector(o, R * .1); const m = a.clone().add(b).multiplyScalar(.5).addScaledVector(side, s * R * .35).addScaledVector(o, R * .35); tube([a.toArray() as P, m.toArray() as P, b.toArray() as P], q => R * .85 * Math.pow(Math.sin(Math.PI * clamp(q * .92 + .04)), .6), .8, i % 2 ? .5 : 0, .25 + t * .5) } }
  if (h.back !== 'bald') {
    if (h.tail === 'ponytail') tail([0, .9, -.148 - vol], [0, 0, -1], .038)
    if (h.tail === 'twin') for (const s of [1, -1]) tail([s * (.125 + vol), .885, -.075], [s * .85, 0, -.5], .031)
    if (h.tail === 'bun') { for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2; tube([[Math.cos(a) * .012, .965, -.112 + Math.sin(a) * .012], [Math.cos(a) * .05, .985 + Math.sin(a) * .01, -.13 + Math.sin(a) * .035], [Math.cos(a + .8) * .042, 1.02, -.15 + Math.sin(a + .8) * .03], [Math.cos(a + 1.6) * .01, 1.035, -.15]], t => .024 * Math.sin(Math.PI * clamp(t * .9 + .05)), .8, hi(i)) } ties.push([0, .967, -.118]) }
    const sideB = (s: number) => braid([[.3, .5], [.62, .95], [.98, 1.35], [1.42, 1.62], [1.95, 1.8]].map(([p, t]) => shell(s * p, t, Math.max(0, t - equator(p)) * .2, .012, 1)), .0165, 8)
    if (h.tail === 'sideBraid') sideB(1)
    if (h.tail === 'braid') { const L = tailLen; braid([[0, .74, -.15 - vol], [0, .7 - L * .2, -.158 - vol], [0, .7 - L * .6, -.13 - vol], [0, .72 - L * 1.05, -.115 - vol]], .024, 9); ties.push([0, .72 - L * 1.05, -.115 - vol]) }
    if (h.tail === 'twinBraid') for (const s of [1, -1]) { const x = s * .118, L = tailLen; braid([[x, .75, -.03], [x * 1.05, .69, .012], [x * .98, .69 - L * .5, .05], [x * .9, .7 - L, .058]], .0195, 9); ties.push([x * .9, .7 - L, .058]) }
  }
  if (locks.length) {
    const all: RawMesh = { pos: [], nor: [], idx: [] }
    for (const m of locks) { const b = all.pos.length / 3; for (const v of m.pos) all.pos.push(v); for (const v of m.nor) all.nor.push(v); for (const v of m.idx) all.idx.push(v + b) }
    out.push({ slot: 'hair', name: 'Hair', pos: all.pos, nor: all.nor, idx: all.idx, uv: uvs, col: cols, weights: new Array(all.pos.length / 3).fill(HEAD_ONLY()) })
  }
  // accessories sit on the measured hair surface
  const acc: RawMesh[] = [], geo = (g: THREE.BufferGeometry, m: THREE.Matrix4) => { g.applyMatrix4(m); const p = g.getAttribute('position'), nn = g.getAttribute('normal'), ix = g.index; acc.push({ pos: Array.from(p.array), nor: Array.from(nn.array), idx: ix ? Array.from(ix.array) : Array.from({ length: p.count }, (_, i) => i) }) }
  const frame = (p: P, scale: number) => { const o = new THREE.Vector3(p[0], p[1] - HEAD_C[1], p[2] - HEAD_C[2]).normalize(), x = new THREE.Vector3(0, 1, 0).cross(o).normalize(), y = o.clone().cross(x); return new THREE.Matrix4().makeBasis(x, y, o).setPosition(...p).scale(new THREE.Vector3(scale, scale, scale)) }
  for (const t of ties) geo(new THREE.SphereGeometry(.019, 16, 10), new THREE.Matrix4().makeTranslation(...t))
  if (h.back !== 'bald') {
    if (h.accessory === 'headband') { const rows: P[][] = []; for (let i = 0; i <= 40; i++) { const a = lerp(-1.62, 1.62, i / 40), R = .0115, ring: P[] = []; for (let j = 0; j < 10; j++) { const q = -j / 10 * Math.PI * 2, r = 1 + (T + .004 + Math.cos(q) * R * .5) / .15; ring.push([HEAD_C[0] + Math.sin(a) * rx * r, HEAD_C[1] + Math.cos(a) * ry * r, HEAD_C[2] + .03 * Math.cos(a) + Math.sin(q) * R]) } rows.push(ring) } const g: RawMesh = { pos: rows.flat(2), idx: [], nor: [] }; for (let i = 0; i < 40; i++) for (let j = 0; j < 10; j++) { const a = i * 10 + j, b = i * 10 + (j + 1) % 10; g.idx.push(a, a + 10, b, b, a + 10, b + 10) } g.nor = normals(g.pos, g.idx); acc.push(g) }
    const spot = shell(.95, 1.0, 0, T + .008, 1)
    if (h.accessory === 'ribbon') { const m = h.tail === 'ponytail' ? frame([0, .915, -.165 - vol], 1.25) : h.tail === 'bun' ? frame([0, .985, -.17], 1.1) : frame(shell(.75, .82, 0, T + .01, 1), 1.1); for (const s of [1, -1]) { geo(new THREE.SphereGeometry(1, 20, 14).scale(.032, .021, .011).translate(.031, 0, 0).applyMatrix4(new THREE.Matrix4().makeRotationZ(s > 0 ? .25 : Math.PI - .25)), m); geo(new THREE.SphereGeometry(1, 16, 12).scale(.0105, .03, .006).translate(0, -.03, 0).applyMatrix4(new THREE.Matrix4().makeRotationZ(s * .45)), m) } geo(new THREE.SphereGeometry(.0115, 16, 12), m) }
    if (h.accessory === 'clip') for (const d of [0, .018]) geo(new THREE.CapsuleGeometry(.0052, .034, 6, 12).rotateZ(1.15).translate(0, d - .009, 0), frame(spot, 1))
    if (h.accessory === 'flower') { const m = frame(spot, 1.15); for (let i = 0; i < 5; i++) geo(new THREE.SphereGeometry(1, 14, 10).scale(.0105, .0145, .005).translate(0, .0165, 0).rotateZ(i / 5 * Math.PI * 2), m); geo(new THREE.SphereGeometry(.0085, 14, 10), m) }
  }
  if (acc.length) { const o: RawMesh = { pos: [], nor: [], idx: [] }; for (const m of acc) { const b = o.pos.length / 3; o.pos.push(...m.pos); o.nor.push(...m.nor); for (const i of m.idx) o.idx.push(i + b) } out.push(part('accessory', 'Hair accessory', o, HEAD_ONLY)) }
  return out
}
