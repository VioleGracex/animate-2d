// Poses are written for a T pose with straight axes, then fitted to the arms of whatever model is loaded.
import * as THREE from 'three'
import type { Clip, Expression, Pose } from '../core/doc'
import type { Model } from './model'
type A3 = [number, number, number]
interface Arm { swing: number; down: number; twist?: number; elbow: number; out?: number; hand?: A3 }
interface Leg { flex: number; open?: number; knee: number; foot?: number; turn?: number }
interface Frame { hips?: A3; spine?: A3; chest?: A3; neck?: A3; head?: A3; L: Arm; R: Arm; l: Leg; r: Leg; lift?: number; sway?: number; ex: Expression }
export const CLIP_LENGTH: Record<Clip, number> = { stand: 1, idle: 3.2, walk: 1, run: .62, wave: 1.6, sit: 3, jump: 1.3, happy: 1.2, sad: 3.2, surprised: 1.6, angry: 1.4 }
const S = (p: number) => Math.sin(p * Math.PI * 2), C = (p: number) => Math.cos(p * Math.PI * 2), ease = (a: number, b: number, t: number) => { const x = Math.min(1, Math.max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x) }

export function frame(clip: Clip, p: number): Frame {
  const st: Leg = { flex: 0, open: 3, knee: 2 }
  switch (clip) {
    case 'idle': { const b = S(p); return { hips: [0, 0, S(p) * .6], spine: [1.2 * b, 0, -.5 * S(p)], chest: [1.4 * b, 0, 0], head: [-1.6 * b, 2.5 * S(p), 1.2 * C(p)], L: { swing: 2, down: 62 - 1.8 * b, elbow: 16 + 2 * b }, R: { swing: 2, down: 62 - 1.8 * b, elbow: 16 + 2 * b }, l: st, r: st, ex: 'neutral' } }
    case 'walk': { const s = S(p), leg = (q: number): Leg => ({ flex: 24 * S(q), open: 1, knee: 8 + 44 * Math.max(0, C(q)) ** 1.5, foot: -6 * S(q) + 10 * Math.max(0, C(q)) }); return { hips: [3, 6 * s, 2.5 * C(p)], spine: [0, -5 * s, -1.5 * C(p)], chest: [1, -6 * s, 0], head: [-3, 5 * s, 0], L: { swing: -26 * s, down: 72, elbow: 22 + 10 * -s }, R: { swing: 26 * s, down: 72, elbow: 22 + 10 * s }, l: leg(p), r: leg(p + .5), ex: 'smile' } }
    case 'run': { const s = S(p), leg = (q: number): Leg => ({ flex: 14 + 46 * S(q), open: 0, knee: 22 + 72 * Math.max(0, C(q)) ** 1.2, foot: 12 * Math.max(0, C(q)) }); return { hips: [10, 9 * s, 0], spine: [5, -8 * s, 0], chest: [3, -9 * s, 0], head: [-14, 8 * s, 0], L: { swing: -46 * s, down: 68, elbow: 82 }, R: { swing: 46 * s, down: 68, elbow: 82 }, l: leg(p), r: leg(p + .5), lift: .035 * Math.abs(C(p)), ex: 'smile' } }
    case 'wave': { const w = S(p * 2); return { hips: [0, 0, -1.5], spine: [0, 0, 2], chest: [0, 0, 2], head: [0, 0, 7 + 1.5 * S(p)], L: { swing: 3, down: 64, elbow: 18 }, R: { swing: 0, down: 6, elbow: 6, out: 62 + 17 * w, hand: [0, 0, -7 * w] }, l: st, r: st, ex: 'happy' } }
    case 'sit': { const b = S(p); return { hips: [-4, 0, 0], spine: [3 + b, 0, 0], chest: [2 + b, 0, 0], head: [1 - b, 4 * S(p), 2], L: { swing: 26, down: 70, elbow: 34 }, R: { swing: 26, down: 70, elbow: 34 }, l: { flex: 84, open: 9, knee: 9, foot: -8 }, r: { flex: 84, open: 9, knee: 9, foot: -8 }, ex: 'smile' } }
    case 'jump': { const c = ease(0, .2, p) * (1 - ease(.24, .36, p)) + ease(.76, .84, p) * (1 - ease(.86, 1, p)) * .8, a = p > .28 && p < .78 ? Math.sin((p - .28) / .5 * Math.PI) : 0, up = ease(.24, .4, p) * (1 - ease(.66, .84, p)); const L: Leg = { flex: 48 * c + 22 * a, open: 3 + 4 * a, knee: 2 + 88 * c + 42 * a, foot: -40 * c + 24 * a }; return { hips: [16 * c, 0, 0], spine: [12 * c - 5 * up, 0, 0], head: [-20 * c, 0, 0], L: { swing: -30 * c + 10 * up, down: 62 - 92 * up, elbow: 18 + 14 * c }, R: { swing: -30 * c + 10 * up, down: 62 - 92 * up, elbow: 18 + 14 * c }, l: L, r: L, lift: a * .26, ex: up > .3 ? 'happy' : 'smile' } }
    case 'happy': { const q = Math.abs(S(p)), L: Leg = { flex: 10 * (1 - q), open: 4, knee: 3 + 20 * (1 - q), foot: -10 * (1 - q) }; return { hips: [0, 0, 4 * S(p)], spine: [-3, 0, -3 * S(p)], chest: [-3, 0, 0], head: [-3, 0, 6 * S(p)], L: { swing: 18, down: -34 - 8 * q, elbow: 34 }, R: { swing: 18, down: -34 - 8 * q, elbow: 34 }, l: L, r: L, lift: .045 * q, ex: 'happy' } }
    case 'sad': { const b = S(p); return { hips: [2, 0, 0], spine: [8 + b, 0, 0], chest: [8 + b, 0, 0], neck: [7, 0, 0], head: [13 - b, 2 * S(p), 3], L: { swing: 9, down: 76, elbow: 12 }, R: { swing: 9, down: 76, elbow: 12 }, l: { flex: 3, open: 0, knee: 6, foot: -3, turn: -6 }, r: { flex: 3, open: 0, knee: 6, foot: -3, turn: -6 }, ex: 'sad' } }
    case 'surprised': { const j = Math.exp(-p * 5) * Math.sin(p * 26) * 3, k = ease(0, .12, p) * (1 - ease(.82, 1, p)); return { hips: [-3 * k, 0, 0], spine: [-6 * k + j, 0, 0], chest: [-5 * k, 0, 0], head: [4 * k, 0, j], L: { swing: 24 * k, down: 62 - 24 * k, elbow: 16 + 74 * k }, R: { swing: 24 * k, down: 62 - 24 * k, elbow: 16 + 74 * k }, l: { ...st, open: 3 + 4 * k }, r: { ...st, open: 3 + 4 * k }, lift: .05 * Math.max(0, Math.sin(Math.min(1, p / .24) * Math.PI)), ex: k > .3 ? 'surprised' : 'neutral' } }
    case 'angry': { const t = S(p * 2); return { hips: [2, 0, 0], spine: [5, 0, 1.2 * t], chest: [4, 0, 0], head: [5, 0, -1.6 * t], L: { swing: -14, down: 58 + 2 * t, elbow: 62 }, R: { swing: -14, down: 58 - 2 * t, elbow: 62 }, l: { flex: 0, open: 10, knee: 2 }, r: { flex: 0, open: 10, knee: 2 }, ex: 'angry' } }
    default: return { L: { swing: 3, down: 60, elbow: 14 }, R: { swing: 3, down: 60, elbow: 14 }, l: st, r: st, ex: 'neutral' }
  }
}
const D = Math.PI / 180, X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1), q = (a: THREE.Vector3, d: number) => new THREE.Quaternion().setFromAxisAngle(a, d * D), eul = (a?: A3) => a ? new THREE.Quaternion().setFromEuler(new THREE.Euler(a[0] * D, a[1] * D, a[2] * D, 'YXZ')) : new THREE.Quaternion()

export function applyPose(m: Model, pose: Pose, phase: number): Expression {
  const f = frame(pose.clip, ((phase % 1) + 1) % 1), loc: Record<string, THREE.Quaternion> = { hips: eul(f.hips), spine: eul(f.spine), chest: eul(f.chest), neck: eul(f.neck), head: eul(f.head) }
  for (const [n, s, a, l] of [['left', 1, f.L, f.l], ['right', -1, f.R, f.r]] as const) {
    loc[n + 'UpperArm'] = q(X, -a.swing).multiply(q(Z, -s * a.down)).multiply(q(X, a.twist ?? 0))
    loc[n + 'LowerArm'] = q(Y, -s * a.elbow).multiply(q(Z, s * (a.out ?? 0)))
    loc[n + 'Hand'] = eul(a.hand)
    loc[n + 'UpperLeg'] = q(Z, s * (l.open ?? 0)).multiply(q(X, -l.flex)).multiply(q(Y, s * (l.turn ?? 5)))
    loc[n + 'LowerLeg'] = q(X, l.knee)
    loc[n + 'Foot'] = q(X, (l.foot ?? 0) + (l.flex - l.knee) * (pose.clip === 'sit' ? 0 : pose.clip === 'walk' || pose.clip === 'run' ? .35 : 1)).multiply(q(Z, -s * (l.open ?? 0)))
  }
  for (const n in pose.adjust) if (loc[n]) loc[n].multiply(eul(pose.adjust[n]))
  const world: Record<string, THREE.Quaternion> = {}, canon: Record<string, THREE.Quaternion> = {}, fit: Record<string, THREE.Quaternion> = {}
  for (const d of m.order) {
    const c = (d.parent ? canon[d.parent].clone() : new THREE.Quaternion()); if (loc[d.name]) c.multiply(loc[d.name]); canon[d.name] = c
    const s = d.name.startsWith('left') ? 1 : -1; let a = d.parent ? fit[d.parent] : new THREE.Quaternion()
    if (/UpperArm|LowerArm/.test(d.name)) { const next = d.name.replace(/UpperArm/, '@').replace(/LowerArm/, 'Hand').replace('@', 'LowerArm'); a = new THREE.Quaternion().setFromUnitVectors(m.jointNow[next].clone().sub(m.jointNow[d.name]).normalize(), new THREE.Vector3(s, 0, 0)) }
    fit[d.name] = a
    const w = c.clone().multiply(a); world[d.name] = w; m.bones[d.name].quaternion.copy(d.parent ? world[d.parent].clone().invert().multiply(w) : w)
  }
  m.body.position.set(0, 0, 0); const h = m.jointNow.head.y; m.body.position.y = -m.extent().lo + (f.lift ?? 0) * h * 1.4
  // keep the hips over the turning axis
  m.body.position.x = -m.jointNow.hips.x; m.body.position.z = -m.jointNow.hips.z; m.body.updateMatrixWorld(true)
  return pose.expression === 'auto' ? f.ex : pose.expression
}
