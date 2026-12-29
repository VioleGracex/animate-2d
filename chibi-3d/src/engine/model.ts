// One kind of model for everything: bones with straight axes at model-space joints, parts with weights to those bones.
// Studio characters and imported files both end up here, so proportions, poses, materials and export are written once.
import * as THREE from 'three'
import type { Body, Target } from '../core/doc'
import { clamp, lerp } from '../core/sdf'
import type { PartData } from '../character/mesh'

export interface BoneDef { name: string; parent: string | null; p: [number, number, number] }
/** a part ready for the renderer: typed arrays, four weights per point, bone numbers in the order of `orderBones` */
export interface Packed { slot: string; name: string; pos: Float32Array; nor: Float32Array; uv: Float32Array; col?: Float32Array; idx: Uint32Array; si: Uint16Array; sw: Float32Array; noOutline?: boolean }
export const orderBones = (bones: BoneDef[]) => { const by = new Map(bones.map(b => [b.name, b])), depth = (b: BoneDef): number => b.parent ? 1 + depth(by.get(b.parent)!) : 0; return bones.map((b, i) => ({ b, d: depth(b), i })).sort((a, b) => a.d - b.d || a.i - b.i).map(o => o.b) }
export function pack(p: PartData, index: Map<string, number>): Packed {
  const n = p.pos.length / 3, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4)
  for (let i = 0; i < n; i++) { const w = p.weights[i], c = Math.min(4, w.length); let s = 0; for (let k = 0; k < c; k++) s += w[k][1]; for (let k = 0; k < c; k++) { si[i * 4 + k] = index.get(w[k][0]) ?? 0; sw[i * 4 + k] = w[k][1] / (s || 1) } }
  return { slot: p.slot, name: p.name, pos: new Float32Array(p.pos), nor: new Float32Array(p.nor), uv: new Float32Array(p.uv), col: p.col && new Float32Array(p.col), idx: new Uint32Array(p.idx), si, sw, noOutline: p.noOutline }
}
export interface ModelData { bones: BoneDef[]; parts: Packed[]; info?: string[]; faceUp?: boolean; maps?: Record<string, { map?: THREE.Texture | null; normalMap?: THREE.Texture | null; alpha?: number; color?: string; side?: number }> }
export const HUMAN = ['hips', 'spine', 'chest', 'neck', 'head', 'leftUpperArm', 'leftLowerArm', 'leftHand', 'rightUpperArm', 'rightLowerArm', 'rightHand', 'leftUpperLeg', 'leftLowerLeg', 'leftFoot', 'rightUpperLeg', 'rightLowerLeg', 'rightFoot'] as const
export type HBone = typeof HUMAN[number]
const NEXT: Partial<Record<string, string>> = { leftUpperArm: 'leftLowerArm', leftLowerArm: 'leftHand', rightUpperArm: 'rightLowerArm', rightLowerArm: 'rightHand', leftUpperLeg: 'leftLowerLeg', leftLowerLeg: 'leftFoot', rightUpperLeg: 'rightLowerLeg', rightLowerLeg: 'rightFoot' }

export interface Part { data: Packed; mesh: THREE.SkinnedMesh; outline?: THREE.SkinnedMesh; si: Uint16Array; sw: Float32Array }
export interface Measure { total: number; head: number; neck: number; torso: number; leg: number; arm: number; shoulder: number; limbR: number; hand: number; foot: number }

export class Model {
  root = new THREE.Group() // turned by the turntable
  body = new THREE.Group() // lifted onto the floor
  bones: Record<string, THREE.Bone> = {}
  skeleton: THREE.Skeleton
  parts: Part[] = []
  order: BoneDef[]
  measure: Measure
  jointNow: Record<string, THREE.Vector3> = {}
  private low: { part: Part; v: number }[] = []
  constructor(public data: ModelData) {
    this.order = orderBones(data.bones)
    for (const b of this.order) { const o = new THREE.Bone(); o.name = b.name; this.bones[b.name] = o; (b.parent ? this.bones[b.parent] : this.body).add(o) }
    this.skeleton = new THREE.Skeleton(this.order.map(b => this.bones[b.name]), this.order.map(() => new THREE.Matrix4()))
    this.root.add(this.body)
    this.setParts(data.parts)
    this.measure = this.measureRest()
  }
  setParts(parts: Packed[]) {
    for (const p of this.parts) { this.body.remove(p.mesh); p.mesh.geometry.dispose(); if (p.outline) this.body.remove(p.outline) }
    this.parts = parts.filter(p => p.idx.length).map(data => {
      const { si, sw } = data, g = new THREE.BufferGeometry()
      g.setAttribute('position', new THREE.BufferAttribute(data.pos.slice(), 3)); g.setAttribute('normal', new THREE.BufferAttribute(data.nor.slice(), 3)); g.setAttribute('uv', new THREE.BufferAttribute(data.uv, 2))
      if (data.col) g.setAttribute('color', new THREE.BufferAttribute(data.col, 3))
      g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4)); g.setIndex(new THREE.BufferAttribute(data.idx, 1))
      const mesh = new THREE.SkinnedMesh(g); mesh.name = data.name; mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; mesh.bindMode = 'attached'; mesh.bind(this.skeleton, new THREE.Matrix4()); this.body.add(mesh)
      const part: Part = { data, mesh, si, sw }
      if (!data.noOutline) { const o = new THREE.SkinnedMesh(g); o.name = data.name + ' outline'; o.frustumCulled = false; o.bind(this.skeleton, new THREE.Matrix4()); o.userData.guide = true; this.body.add(o); part.outline = o }
      return part
    })
    // points that can touch the floor
    this.low = []; for (const part of this.parts) { if (part.data.slot === 'hair') continue; const n = part.si.length / 4, step = Math.max(1, Math.floor(n / 500)); for (let i = 0; i < n; i += step) this.low.push({ part, v: i }) }
  }
  joint(n: string) { return new THREE.Vector3(...this.order.find(b => b.name === n)!.p) }
  private measureRest(): Measure {
    const J = (n: string) => this.joint(n); let lo = 1e9, hi = -1e9, handMax = .001, f0 = 1e9, f1 = -1e9; const rs: number[] = [], id = (n: string) => this.order.findIndex(b => b.name === n), hd = id('head'), ha = id('leftHand'), kn = id('leftLowerLeg'), ft = id('leftFoot'), W = J('leftHand'), K = J('leftLowerLeg'), F = J('leftFoot'), ax = F.clone().sub(K).normalize(), v = new THREE.Vector3()
    const under = new Map<number, number>(); this.order.forEach((b, i) => { let q: BoneDef | undefined = b; while (q && !(HUMAN as readonly string[]).includes(q.name)) q = this.order.find(o => o.name === q!.parent); under.set(i, q ? id(q.name) : 0) })
    for (const p of this.parts) { const a = p.data.pos; for (let i = 0; i < a.length / 3; i += 2) { v.set(a[i * 3], a[i * 3 + 1], a[i * 3 + 2]); lo = Math.min(lo, v.y); const b = under.get(p.si[i * 4])!; if (p.sw[i * 4] < .4) continue; if (b === hd) hi = Math.max(hi, v.y); if (b === ha) handMax = Math.max(handMax, v.distanceTo(W)); if (b === kn) { const d = v.clone().sub(K); rs.push(d.addScaledVector(ax, -d.dot(ax)).length()) } if (b === ft) { f0 = Math.min(f0, v.z); f1 = Math.max(f1, v.z) } } }
    rs.sort((a, b) => a - b); if (hi < J('head').y) hi = J('head').y + .1 * (J('head').y - lo)
    return { total: hi - lo, head: hi - J('head').y, neck: Math.max(.001, J('head').y - J('neck').y), torso: J('neck').y - J('leftUpperLeg').y, leg: J('leftUpperLeg').y - lo, arm: J('leftUpperArm').distanceTo(J('leftLowerArm')) + J('leftLowerArm').distanceTo(W), shoulder: Math.abs(J('leftUpperArm').x - J('rightUpperArm').x), limbR: Math.max(rs[rs.length >> 1] || .03, J('leftUpperArm').distanceTo(J('leftLowerArm')) * .12), hand: Math.max(handMax, J('leftLowerArm').distanceTo(W) * .4), foot: f1 > f0 ? f1 - f0 : .1 }
  }
  /** slider values that bring this model to a proportion preset, solved from its own measurements */
  solve(t: Target): Partial<Body> {
    const m = this.measure, H = m.total, head = H / t.heads, rest = H - head, neck = rest * .062, leg = rest * t.legs, tor = rest - neck - leg, k = clamp((t.heads - 2.85) / 4.6), c = (v: number) => clamp(+v.toFixed(3), .15, 4)
    const arm = t.arms * lerp(.69, .98, k) * tor * (t.legs > .5 ? 1 : lerp(1, .9, (.5 - t.legs) * 5))
    return { headSize: c(head / m.head), headWidth: 1, headHeight: 1, neck: c(neck / m.neck), torso: c(tor / m.torso), legLength: c(leg / m.leg), armLength: c(arm / m.arm), bodyWidth: c(t.shoulders * .82 * head / m.shoulder), shoulder: 1, waist: 1, hip: 1, limb: c(t.limb * .0295 * H * Math.pow(2.85 / t.heads, .25) / m.limbR), hand: c(t.hand * head * lerp(.187, .6, k) / m.hand), foot: c(t.foot * head * lerp(.355, .85, k) / m.foot), height: 1 }
  }
  /** move joints and vertices to the asked proportions; every part follows its bones */
  proportion(b: Body) {
    const M: Record<string, THREE.Matrix3> = {}, P = this.jointNow = {} as Record<string, THREE.Vector3>, diag = (x: number, y: number, z: number) => new THREE.Matrix3().set(x, 0, 0, 0, y, 0, 0, 0, z)
    const seg = (n: string, L: number, w: number) => { const a = this.joint(NEXT[n]!).sub(this.joint(n)).normalize(), d = L - w; return new THREE.Matrix3().set(w + d * a.x * a.x, d * a.x * a.y, d * a.x * a.z, d * a.x * a.y, w + d * a.y * a.y, d * a.y * a.z, d * a.x * a.z, d * a.y * a.z, w + d * a.z * a.z) }
    const wy = Math.sqrt(b.bodyWidth * Math.sqrt(b.limb * b.bodyWidth))
    for (const d of this.order) {
      let m: THREE.Matrix3
      switch (d.name) {
        case 'hips': m = diag(b.bodyWidth * b.hip, b.torso, wy * lerp(1, b.hip, .6)); break
        case 'spine': m = diag(b.bodyWidth * b.waist, b.torso, wy * lerp(1, b.waist, .8)); break
        case 'chest': m = diag(b.bodyWidth * b.shoulder, b.torso, wy * lerp(1, b.shoulder, .35)); break
        case 'neck': m = diag(lerp(b.limb, b.headSize, .35), b.neck, lerp(b.limb, b.headSize, .35)); break
        case 'head': m = diag(b.headSize * b.headWidth, b.headSize * b.headHeight, b.headSize * lerp(1, b.headWidth, .7)); break
        case 'leftUpperArm': case 'leftLowerArm': case 'rightUpperArm': case 'rightLowerArm': m = seg(d.name, b.armLength, b.limb); break
        case 'leftHand': case 'rightHand': m = diag(b.hand, b.hand, b.hand); break
        case 'leftUpperLeg': case 'leftLowerLeg': case 'rightUpperLeg': case 'rightLowerLeg': m = seg(d.name, b.legLength, b.limb); break
        case 'leftFoot': case 'rightFoot': m = diag(b.foot, b.foot, b.foot); break
        default: m = d.parent ? M[d.parent].clone() : diag(1, 1, 1)
      }
      M[d.name] = m
      P[d.name] = d.parent ? this.joint(d.name).sub(this.joint(d.parent)).applyMatrix3(M[d.parent]).add(P[d.parent]) : new THREE.Vector3(...d.p)
    }
    const names = this.order.map(o => o.name), rest = this.order.map(o => o.p), out: { pos: Float32Array; nor: Float32Array; p: Part }[] = []; let lo = 1e9
    for (const p of this.parts) {
      const a = p.data.pos, nr = p.data.nor, n = a.length / 3, pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), e = new Float64Array(9)
      for (let i = 0; i < n; i++) {
        let x = 0, y = 0, z = 0; e.fill(0)
        for (let k = 0; k < 4; k++) { const w = p.sw[i * 4 + k]; if (!w) continue; const q = p.si[i * 4 + k], m = M[names[q]].elements, r = rest[q], t = P[names[q]], dx = a[i * 3] - r[0], dy = a[i * 3 + 1] - r[1], dz = a[i * 3 + 2] - r[2]; x += w * (m[0] * dx + m[3] * dy + m[6] * dz + t.x); y += w * (m[1] * dx + m[4] * dy + m[7] * dz + t.y); z += w * (m[2] * dx + m[5] * dy + m[8] * dz + t.z); for (let c = 0; c < 9; c++) e[c] += w * m[c] }
        pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z; if (y < lo) lo = y
        const u = nr[i * 3], v = nr[i * 3 + 1], w = nr[i * 3 + 2] // normals go with the cofactor matrix
        const c0 = e[4] * e[8] - e[5] * e[7], c1 = e[5] * e[6] - e[3] * e[8], c2 = e[3] * e[7] - e[4] * e[6], c3 = e[2] * e[7] - e[1] * e[8], c4 = e[0] * e[8] - e[2] * e[6], c5 = e[1] * e[6] - e[0] * e[7], c6 = e[1] * e[5] - e[2] * e[4], c7 = e[2] * e[3] - e[0] * e[5], c8 = e[0] * e[4] - e[1] * e[3]
        const nx = c0 * u + c1 * v + c2 * w, ny = c3 * u + c4 * v + c5 * w, nz = c6 * u + c7 * v + c8 * w, l = Math.hypot(nx, ny, nz) || 1; nor[i * 3] = nx / l; nor[i * 3 + 1] = ny / l; nor[i * 3 + 2] = nz / l
      }
      out.push({ pos, nor, p })
    }
    const H = b.height
    for (const o of out) { for (let i = 0; i < o.pos.length; i += 3) { o.pos[i] *= H; o.pos[i + 1] = (o.pos[i + 1] - lo) * H; o.pos[i + 2] *= H } const g = o.p.mesh.geometry, pa = g.getAttribute('position') as THREE.BufferAttribute, na = g.getAttribute('normal') as THREE.BufferAttribute; (pa.array as Float32Array).set(o.pos); (na.array as Float32Array).set(o.nor); pa.needsUpdate = na.needsUpdate = true }
    for (const n in P) { P[n].y -= lo; P[n].multiplyScalar(H) }
    this.order.forEach((d, i) => { const o = this.bones[d.name]; o.position.copy(P[d.name]); if (d.parent) o.position.sub(P[d.parent]); this.skeleton.boneInverses[i].makeTranslation(-P[d.name].x, -P[d.name].y, -P[d.name].z) })
  }
  /** lowest point and widest reach of the posed mesh, measured on the real vertices */
  extent(all = false) {
    this.body.updateWorldMatrix(true, true); const inv = this.body.matrixWorld.clone().invert(), v = new THREE.Vector3(); let lo = 1e9, hi = -1e9, r = 0
    const mats = this.order.map((d, i) => new THREE.Matrix4().multiplyMatrices(inv, this.bones[d.name].matrixWorld).multiply(this.skeleton.boneInverses[i]))
    const one = (p: Part, i: number) => { const a = p.mesh.geometry.getAttribute('position').array; let x = 0, y = 0, z = 0; for (let k = 0; k < 4; k++) { const w = p.sw[i * 4 + k]; if (!w) continue; v.set(a[i * 3], a[i * 3 + 1], a[i * 3 + 2]).applyMatrix4(mats[p.si[i * 4 + k]]); x += v.x * w; y += v.y * w; z += v.z * w } if (y < lo) lo = y; if (y > hi) hi = y; r = Math.max(r, Math.hypot(x, z)) }
    if (all) { for (const p of this.parts) if (p.mesh.visible) for (let i = 0; i < p.si.length / 4; i += 3) one(p, i) } else for (const q of this.low) if (q.part.mesh.visible) one(q.part, q.v)
    return { lo, hi, r }
  }
  dispose() { for (const p of this.parts) p.mesh.geometry.dispose(); this.root.removeFromParent() }
}
