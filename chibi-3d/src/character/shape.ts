// Fields for the body and the clothes around it. Units: the whole figure is 1 tall, feet on y = 0, looking at +z, her left is +x.
import { capsule, clamp, ellipsoid, lerp, smin, smax, smooth, type Field, type V3 } from '../core/sdf'
import type { Face } from '../core/doc'

const A = 48 * Math.PI / 180
export const ARM_DIR: V3 = [Math.cos(A), -Math.sin(A), 0]
export const SHOULDER: V3 = [.071, .612, -.002]
const along = (o: V3, d: V3, l: number): V3 => [o[0] + d[0] * l, o[1] + d[1] * l, o[2] + d[2] * l]
export const ELBOW = along(SHOULDER, ARM_DIR, .092), WRIST = along(SHOULDER, ARM_DIR, .178), HAND_END = along(SHOULDER, ARM_DIR, .235)
export const HIP: V3 = [.041, .385, 0], KNEE: V3 = [.044, .215, .004], ANKLE: V3 = [.045, .05, -.004]
export const JOINTS: Record<string, { p: V3; parent: string | null }> = {
  hips: { p: [0, .405, 0], parent: null }, spine: { p: [0, .465, 0], parent: 'hips' }, chest: { p: [0, .535, 0], parent: 'spine' }, neck: { p: [0, .645, -.004], parent: 'chest' }, head: { p: [0, .69, -.004], parent: 'neck' },
  leftUpperArm: { p: SHOULDER, parent: 'chest' }, leftLowerArm: { p: ELBOW, parent: 'leftUpperArm' }, leftHand: { p: WRIST, parent: 'leftLowerArm' },
  leftUpperLeg: { p: HIP, parent: 'hips' }, leftLowerLeg: { p: KNEE, parent: 'leftUpperLeg' }, leftFoot: { p: ANKLE, parent: 'leftLowerLeg' },
}
for (const k of Object.keys(JOINTS)) if (k.startsWith('left')) { const j = JOINTS[k]; JOINTS[k.replace('left', 'right')] = { p: [-j.p[0], j.p[1], j.p[2]], parent: j.parent!.replace('left', 'right') } }

export const HEAD_C: V3 = [0, .838, -.008]
export const torso: Field = (x, y, z) => {
  let d = ellipsoid(x, y, z, 0, .572, -.002, .079, .082, .056)
  d = smin(d, ellipsoid(x, y, z, 0, .488, 0, .063, .08, .049), .045)
  d = smin(d, ellipsoid(x, y, z, 0, .408, -.003, .08, .058, .06), .04)
  return smin(d, capsule(x, y, z, [0, .6, -.004], [0, .69, -.004], .036, .031), .03)
}
export const armS = (x: number, y: number) => (Math.abs(x) - SHOULDER[0]) * ARM_DIR[0] + (y - SHOULDER[1]) * ARM_DIR[1]
export const arm: Field = (x, y, z) => { x = Math.abs(x); return Math.min(capsule(x, y, z, SHOULDER, ELBOW, .029, .0235), capsule(x, y, z, ELBOW, WRIST, .0235, .0175)) }
export const leg: Field = (x, y, z) => { x = Math.abs(x); return smin(capsule(x, y, z, HIP, KNEE, .044, .0335), smin(capsule(x, y, z, KNEE, ANKLE, .0325, .0215), ellipsoid(x, y, z, .0445, .15, -.007, .0305, .05, .031), .02), .012) }
export const footField: Field = (x, y, z) => { x = Math.abs(x); return smax(smin(ellipsoid(x, y, z, .046, .02, .024, .026, .024, .043), ellipsoid(x, y, z, .045, .026, -.012, .021, .028, .024), .02), .001 - y, .004) }

const N: V3 = [-ARM_DIR[1], ARM_DIR[0], 0]
/** hand axes: along the arm, away from the body (back of the hand), forward (thumb side) */
const hp = (l: number, n: number, f: number): V3 => [WRIST[0] + ARM_DIR[0] * l + N[0] * n, WRIST[1] + ARM_DIR[1] * l + N[1] * n, WRIST[2] + f]
export const hand: Field = (x, y, z) => {
  x = Math.abs(x)
  const px = x - WRIST[0], py = y - WRIST[1], l = px * ARM_DIR[0] + py * ARM_DIR[1], n = px * N[0] + py * N[1], f = z - WRIST[2]
  let d = capsule(l, n, f, [-.02, 0, 0], [.006, 0, 0], .0178, .0135)
  d = smin(d, ellipsoid(l, n, f, .02, 0, 0, .021, .0095, .0175), .012)
  for (let i = 0; i < 4; i++) {
    const q = (i - 1.5) / 1.5, len = i === 0 ? .012 : i === 3 ? .016 : .0195, r = .0053
    const a: V3 = [.032, 0, q * .0118], b: V3 = [.032 + len * .55, -.0022, q * .0133], c: V3 = [.032 + len, -.0078, q * .0138]
    d = smin(d, Math.min(capsule(l, n, f, a, b, r, r), capsule(l, n, f, b, c, r, r * .85)), .0035)
  }
  return smin(d, Math.min(capsule(l, n, f, [.008, -.001, .01], [.02, -.004, .0225], .007, .0062), capsule(l, n, f, [.02, -.004, .0225], [.031, -.007, .0255], .0062, .005)), .005)
}
void hp

export interface HeadShape { w: number; chinW: number; chinY: number; cheek: number; ear: number; nose: number }
export const headShape = (f: Face): HeadShape => ({ w: lerp(.124, .134, f.cheeks), chinW: lerp(.012, .066, f.jaw), chinY: lerp(.722, .698, f.faceLength), cheek: f.cheeks, ear: lerp(.75, 1.3, f.ears), nose: f.nose })
export const headField = (h: HeadShape, chin: number): Field => (x, y, z) => {
  const ax = Math.abs(x)
  let d = ellipsoid(x, y, z, 0, HEAD_C[1], HEAD_C[2], h.w, .137, .137)
  d = smin(d, ellipsoid(x, y, z, 0, .784, .02, h.w * .85, .08, .102), .04) // face
  d = smin(d, capsule(ax, y, z, [0, h.chinY + .02, .062 + chin * .012], [h.chinW * .55, h.chinY + .026, .052], .0205, .022), .042) // chin and jaw
  d = smin(d, ellipsoid(ax, y, z, .053, .762, .062, .042 + h.cheek * .009, .035 + h.cheek * .007, .042), .035) // cheeks
  d = smin(d, ellipsoid(x, y, z, 0, .752, .114, .0065 + h.nose * .004, .009 + h.nose * .004, .007 + h.nose * .012), .012)
  if (ax > .1) { const e = ellipsoid(ax, y, z, h.w + .004, .79, -.008, .011, .033 * h.ear, .022 * h.ear); d = smin(d, Math.max(e, -ellipsoid(ax, y, z, h.w + .016, .792, -.004, .008, .02 * h.ear, .012 * h.ear)), .008) }
  return smin(d, capsule(x, y, z, [0, .655, -.006], [0, .74, -.012], .03, .034), .018)
}

// ---- bone weights: how close a point is to each bone's volume ----
const SEG: [string, V3, V3, number, number][] = [
  ['hips', [0, .4, -.002], [0, .43, 0], .07, .062], ['spine', [0, .475, 0], [0, .515, 0], .06, .06], ['chest', [0, .55, 0], [0, .605, 0], .068, .062], ['neck', [0, .65, -.004], [0, .685, -.004], .034, .033],
  ['UpperArm', SHOULDER, ELBOW, .031, .025], ['LowerArm', ELBOW, WRIST, .025, .019], ['Hand', WRIST, HAND_END, .018, .018],
  ['UpperLeg', HIP, KNEE, .044, .034], ['LowerLeg', KNEE, ANKLE, .033, .023], ['Foot', [ANKLE[0], .035, -.004], [.046, .015, .05], .03, .024],
]
export type W = [string, number][]
export function weights(x: number, y: number, z: number, only?: (b: string) => boolean): W {
  const L = segs(only), n = L.length, left = x >= 0, ax = Math.abs(x); let m = 1e9, s = 0
  for (let i = 0; i < n; i++) { const g = L[i], d = capsule(ax, y, z, g.a, g.b, g.r1, g.r2); buf[i] = d; if (d < m) m = d }
  for (let i = 0; i < n; i++) { buf[i] = Math.exp((m - buf[i]) / L[i].soft); s += buf[i] }
  const out: W = []
  for (let k = 0; k < 4; k++) { let b = -1, v = .02 * s; for (let i = 0; i < n; i++) if (buf[i] > v) { v = buf[i]; b = i } if (b < 0) break; out.push([left ? L[b].l : L[b].r, v / s]); buf[b] = 0 }
  return out
}
interface Seg { a: V3; b: V3; r1: number; r2: number; l: string; r: string; soft: number }
const buf = new Float64Array(16), segCache = new Map<unknown, Seg[]>()
const segs = (only?: (b: string) => boolean): Seg[] => { let L = segCache.get(only); if (!L) { L = SEG.filter(s => !only || only(s[0])).map(([n, a, b, r1, r2]) => { const limb = /^[A-Z]/.test(n); return { a, b, r1, r2, l: limb ? 'left' + n : n, r: limb ? 'right' + n : n, soft: limb ? .0075 : .012 } }); segCache.set(only, L) } return L }
/** skirt cloth hangs from the hips and is carried by the thighs lower down */
export function skirtWeights(x: number, y: number, z: number): W {
  const t = smooth(.43, .33, y) * .82, l = smooth(-.055, .055, x); void z
  return [['hips', 1 - t], ['leftUpperLeg', t * l], ['rightUpperLeg', t * (1 - l)]]
}
export const HEAD_ONLY = (): W => [['head', 1]]
export const headWeights = (_x: number, y: number, z: number): W => { const t = smooth(.668, .708, y - (z < .03 ? 0 : .03) + (z > .03 ? .06 : 0)); return t > .98 ? [['head', 1]] : t < .02 ? [['neck', 1]] : [['head', t], ['neck', 1 - t]] }
export { clamp }
