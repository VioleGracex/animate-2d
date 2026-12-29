// Any supported file -> ModelData. Bones are found by VRM data or by name; a mesh without bones gets a fitted skeleton.
import * as THREE from 'three'
import { FBXLoader } from 'three/examples/jsm/loaders/FBXLoader.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { OBJLoader } from 'three/examples/jsm/loaders/OBJLoader.js'
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js'
import { VRMLoaderPlugin, type VRM } from '@pixiv/three-vrm'
import { mat, type Mat, type Source } from '../core/doc'
import { HUMAN, orderBones, type BoneDef, type ModelData, type Packed } from './model'
export interface ImportResult { data: ModelData; mats: Record<string, Mat>; report: { file: string; format: string; triangles: number; points: number; meshes: number; bones: number; materials: number; textures: number; rig: 'vrm' | 'named' | 'fitted'; missing: string[]; notes: string[] }; boneNames: string[]; map: Record<string, string>; joints: Record<string, [number, number, number]> }
export const FORMATS = ['glb', 'gltf', 'vrm', 'fbx', 'obj', 'stl']
const tidy = (s: string) => s.replace(/^.*[:|]/, '').replace(/mixamorig\d*/i, '').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()

/** which humanoid joint a bone name means; the order of the tests matters */
export function guessBone(raw: string): string | null {
  const n = ' ' + tidy(raw) + ' '; if (/ (end|nub|tip|ik|pole|target|ctrl|control|twist\d*|roll|helper|socket|top) /.test(n) || /(index|middle|ring|little|pinky|thumb|finger|toe|eye|jaw|hair|skirt|breast|bust|ear|tongue|teeth|tail|wing|cloth|sleeve|metacarp|ball)/.test(n)) return null
  const side = / (l|left) /.test(n) || /^ left/.test(n) ? 'left' : / (r|right) /.test(n) || /^ right/.test(n) ? 'right' : ''
  if (side) {
    if (/(fore ?arm|lower ?arm|elbow| arm lower| arm 2 )/.test(n)) return side + 'LowerArm'
    if (/(wrist|hand)/.test(n)) return side + 'Hand'
    if (/(shoulder|clavicle|collar)/.test(n)) return side + 'Shoulder'
    if (/(up(per)? ?arm| arm )/.test(n)) return side + 'UpperArm'
    if (/(lower ?leg|calf|shin|knee| leg lower)/.test(n)) return side + 'LowerLeg'
    if (/(up(per)? ?leg|thigh| hip )/.test(n)) return side + 'UpperLeg'
    if (/(foot|ankle)/.test(n)) return side + 'Foot'
    if (/ leg /.test(n)) return side + 'Leg?'
    return null
  }
  if (/(hips?|pelvis)/.test(n)) return 'hips'
  if (/head/.test(n)) return 'head'
  if (/neck/.test(n)) return 'neck'
  if (/(upper ?chest|chest|spine 0?[23]|spine2)/.test(n)) return 'chest'
  if (/(spine|torso|waist|abdomen)/.test(n)) return 'spine'
  return null
}
export function mapBones(names: string[]): Record<string, string> {
  const m: Record<string, string> = {}, up: Record<string, string> = {}
  for (const n of names) { const g = guessBone(n); if (!g) continue; if (g.endsWith('Leg?')) { up[g] ??= n; continue } if (/Shoulder$/.test(g)) { if (!(g in m)) m[g] = n; continue } if (g === 'chest') m.chest = n; else m[g] ??= n }
  for (const s of ['left', 'right']) if (up[s + 'Leg?']) m[s + 'LowerLeg'] ??= up[s + 'Leg?'] // Mixamo calls the shin "Leg"
  for (const s of ['left', 'right']) { if (!m[s + 'UpperArm'] && m[s + 'Shoulder']) m[s + 'UpperArm'] = m[s + 'Shoulder']; delete m[s + 'Shoulder'] }
  return m
}

/** names mislead ("Leg" can be thigh or shin), the chain does not: above a hand comes the forearm, then the upper arm */
export function fromChain(m: Record<string, string>, by: Map<string, { name: string; parent: unknown }>): Record<string, string> {
  const o = { ...m }, skip = /twist|roll|helper|ik\b|ctrl/i, up = (n: string) => { let p = by.get(n)?.parent as { name: string; parent: unknown } | null; while (p && skip.test(p.name)) p = p.parent as typeof p; return p && by.has(p.name) ? p.name : '' }
  for (const s of ['left', 'right']) for (const [end, low, top, stop] of [['Hand', 'LowerArm', 'UpperArm', ['chest', 'spine', 'hips', 'neck']], ['Foot', 'LowerLeg', 'UpperLeg', ['hips', 'spine']]] as const) {
    if (!o[s + end] || (o[s + low] && o[s + top])) continue
    const a = up(o[s + end]), b = a && up(a), body = new Set(stop.map(q => o[q])); if (a && b && !body.has(a) && !body.has(b)) { o[s + low] = a; o[s + top] = b }
  }
  return o
}
interface Flat { name: string; slot: string; pos: Float32Array; nor: Float32Array; uv: Float32Array; col?: Float32Array; idx: Uint32Array; bones?: (THREE.Object3D | null)[]; si?: Uint16Array; sw?: Float32Array; rigid?: THREE.Object3D }

export async function importFile(name: string, buf: ArrayBuffer, src: Partial<Source> = {}): Promise<ImportResult> {
  const ext = name.split('.').pop()!.toLowerCase(), notes: string[] = []; let root: THREE.Object3D, vrm: VRM | undefined
  if (!FORMATS.includes(ext)) throw new Error(`.${ext} files are not supported. Use GLB, GLTF, VRM, FBX, OBJ or STL.`)
  const url = (b: ArrayBuffer) => URL.createObjectURL(new Blob([b]))
  try {
    if (ext === 'glb' || ext === 'gltf' || ext === 'vrm') {
      if (ext === 'gltf') { const j = JSON.parse(new TextDecoder().decode(buf)); const out = [...(j.buffers ?? []), ...(j.images ?? [])].filter((b: { uri?: string }) => b.uri && !b.uri.startsWith('data:')); if (out.length) throw new Error(`This .gltf keeps its data in ${out.length} separate file(s) (${out[0].uri}). Export it as one .glb and import that.`) }
      const l = new GLTFLoader(); l.register(p => new VRMLoaderPlugin(p)); const g = await l.parseAsync(buf, ''); root = g.scene; vrm = g.userData.vrm; if (g.animations.length) notes.push(`${g.animations.length} animation(s) in the file are not used: the studio has its own poses.`)
    } else if (ext === 'fbx') { const lm = new THREE.LoadingManager(); let open = 0, done = () => {}; const idle = new Promise<void>(r => { done = r }); lm.onStart = (_u, a, b) => { open = b - a }; lm.onProgress = (_u, a, b) => { open = b - a }; lm.onLoad = () => { open = 0; done() }
      lm.setURLModifier(u => /^(blob:|data:)/.test(u) ? u : 'data:,'); root = new FBXLoader(lm).parse(buf, ''); if (open) await Promise.race([idle, new Promise(r => setTimeout(r, 15000))])
      // a texture that never arrived would draw black: leave it out and say so
      let lost = 0; root.traverse(o => { const m = (o as THREE.Mesh).material; for (const q of (Array.isArray(m) ? m : m ? [m] : []) as THREE.MeshPhongMaterial[]) for (const k of ['map', 'normalMap'] as const) if (q[k] && !(q[k]!.image as { width?: number } | undefined)?.width) { if (k === 'map') { lost++; q.color.set('#c9ccd4') } q[k] = null } }); if (lost) notes.push(`${lost} texture(s) are stored outside the FBX file and are missing. Export with embedded textures, or as GLB.`) }
    else if (ext === 'obj') { root = new OBJLoader().parse(new TextDecoder().decode(buf)); notes.push('OBJ files carry no skeleton and no textures here; colours can be set per material.') }
    else { const g = new STLLoader().parse(buf); root = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ name: 'Model', color: '#d8d8dc' })); notes.push('STL files have one plain material and no skeleton.') }
  } catch (e) { const m = (e as Error).message ?? String(e); throw new Error(/separate file/.test(m) ? m : `${name} could not be read as ${ext.toUpperCase()}: ${m}`) } finally { void url }
  root.updateMatrixWorld(true)
  // ---- flatten: every vertex into world space as the file shows it at rest ----
  const flats: Flat[] = [], mats: Record<string, Mat> = {}, maps: NonNullable<ModelData['maps']> = {}, slotOf = new Map<THREE.Material, string>(); let textures = 0
  const slot = (m: THREE.Material) => {
    let s = slotOf.get(m); if (s) return s; const base = 'i:' + (m.name || 'Material'); s = base; for (let i = 2; s in mats; i++) s = `${base} ${i}`; slotOf.set(m, s)
    const q = m as THREE.MeshStandardMaterial & { isMToonMaterial?: boolean }, map = q.map ?? null, tr = m.transparent && m.opacity < .99
    mats[s] = mat('#' + (q.color?.getHexString() ?? 'ffffff'), { preset: 'fabric', roughness: q.isMToonMaterial ? .7 : q.roughness ?? .75, metalness: q.metalness ?? 0, sheen: 0, opacity: tr ? m.opacity : 1 })
    if (map) textures++; maps[s] = { map, normalMap: q.normalMap ?? null, alpha: m.alphaTest || (map && m.transparent) ? Math.max(.35, m.alphaTest) : 0, side: m.side }; return s
  }
  const v = new THREE.Vector3(), n = new THREE.Vector3(), bones = new Set<THREE.Object3D>()
  root.traverse(o => {
    const me = o as THREE.SkinnedMesh; if (!me.isMesh || !me.geometry?.getAttribute('position')) return
    let vis = true; o.traverseAncestors(a => { if (!a.visible) vis = false }); if (!vis || !o.visible) return
    const g = me.geometry; if (!g.getAttribute('normal')) g.computeVertexNormals()
    const P = g.getAttribute('position'), N = g.getAttribute('normal'), U = g.getAttribute('uv'), C = me.material && !Array.isArray(me.material) && me.material.vertexColors ? g.getAttribute('color') : null, c = P.count, pos = new Float32Array(c * 3), nor = new Float32Array(c * 3), uv = new Float32Array(c * 2), col = C ? new Float32Array(c * 3) : undefined
    const skin = me.isSkinnedMesh && g.getAttribute('skinIndex'), SI = skin ? g.getAttribute('skinIndex') : null, SW = skin ? g.getAttribute('skinWeight') : null; if (skin) { me.skeleton.update(); me.skeleton.bones.forEach(b => bones.add(b)) }
    const nm = new THREE.Matrix3().getNormalMatrix(me.matrixWorld), bm = skin ? me.skeleton.bones.map((b, i) => new THREE.Matrix4().multiplyMatrices(b.matrixWorld, me.skeleton.boneInverses[i]).multiply(me.bindMatrix)) : [], t = new THREE.Vector3(), r = new THREE.Vector3()
    const toWorld = skin ? new THREE.Matrix4().multiplyMatrices(me.matrixWorld, me.bindMatrixInverse) : me.matrixWorld
    for (let i = 0; i < c; i++) {
      v.fromBufferAttribute(P, i); me.getVertexPosition?.(i, v); n.fromBufferAttribute(N, i)
      if (skin) { v.fromBufferAttribute(P, i); t.set(0, 0, 0); r.set(0, 0, 0); for (let k = 0; k < 4; k++) { const w = SW!.getComponent(i, k); if (!w) continue; const M = bm[SI!.getComponent(i, k)]; if (!M) continue; t.addScaledVector(v.clone().applyMatrix4(M), w); r.addScaledVector(n.clone().transformDirection(M), w) } v.copy(t).applyMatrix4(toWorld); n.copy(r).transformDirection(toWorld) }
      else { v.applyMatrix4(me.matrixWorld); n.applyMatrix3(nm).normalize() }
      pos.set([v.x, v.y, v.z], i * 3); nor.set([n.x, n.y, n.z], i * 3); if (U) uv.set([U.getX(i), ext === 'glb' || ext === 'gltf' || ext === 'vrm' ? U.getY(i) : U.getY(i)], i * 2); if (col) col.set([C!.getX(i), C!.getY(i), C!.getZ(i)], i * 3)
    }
    const ix = g.index ? Uint32Array.from(g.index.array) : Uint32Array.from({ length: c }, (_, i) => i), ms = Array.isArray(me.material) ? me.material : [me.material], groups = Array.isArray(me.material) && g.groups.length ? g.groups : [{ start: 0, count: ix.length, materialIndex: 0 }]
    let rigid: THREE.Object3D | undefined; if (!skin) { let a = o.parent; while (a) { if ((a as THREE.Bone).isBone) { rigid = a; bones.add(a); break } a = a.parent } }
    let si: Uint16Array | undefined, sw: Float32Array | undefined; if (skin) { si = new Uint16Array(c * 4); sw = new Float32Array(c * 4); for (let i = 0; i < c; i++) for (let k = 0; k < 4; k++) { si[i * 4 + k] = SI!.getComponent(i, k); sw[i * 4 + k] = SW!.getComponent(i, k) } }
    const flip = me.matrixWorld.determinant() < 0 && !skin
    for (const q of groups) { const m = ms[q.materialIndex ?? 0]; if (!m) continue; const idx = ix.slice(q.start, Math.min(ix.length, q.start + q.count)); if (flip) for (let i = 0; i < idx.length; i += 3) { const a = idx[i + 1]; idx[i + 1] = idx[i + 2]; idx[i + 2] = a } flats.push({ name: (o.name || 'Part') + (groups.length > 1 ? ' ' + (m.name || q.materialIndex) : ''), slot: slot(m), pos, nor, uv, col, idx, si, sw, bones: skin ? me.skeleton.bones : undefined, rigid }) }
  })
  if (!flats.length) throw new Error(`${name} was read, but it has no visible mesh in it.`)
  // each part keeps only the points it uses, so parts can be hidden, moved and measured alone
  for (const f of flats) compact(f)
  const seen = new Set<string>(); for (const f of flats) { let s = f.name; for (let i = 2; seen.has(s); i++) s = `${f.name} ${i}`; seen.add(s); f.name = s }
  // ---- turn to face +z, stand on the floor, scale so the usual sizes work ----
  const list = [...bones], names = list.map(b => b.name), byName = new Map(list.map(b => [b.name, b])), wp = (o: THREE.Object3D) => new THREE.Vector3().setFromMatrixPosition(o.matrixWorld)
  let map: Record<string, string> = {}, rig: ImportResult['report']['rig'] = 'fitted'
  if (vrm?.humanoid) { for (const h of HUMAN) { const b = vrm.humanoid.getRawBoneNode(h === 'chest' ? 'chest' : h); if (b) { map[h] = b.name; if (!byName.has(b.name)) { byName.set(b.name, b); list.push(b); names.push(b.name) } } } rig = 'vrm' } else if (list.length) { map = fromChain(mapBones(names), byName); rig = 'named' }
  if (src.bones) map = { ...map, ...src.bones }
  const need = HUMAN.filter(h => !['spine', 'chest', 'neck'].includes(h)), missing = need.filter(h => !map[h] || !byName.has(map[h]))
  if (missing.length && list.length && !src.joints) notes.push(`These joints were not found by name: ${missing.join(', ')}. Pick them under Rig, or let the app fit a skeleton.`)
  if (missing.length) rig = 'fitted'
  const rot = new THREE.Matrix4(); if (rig !== 'fitted') { const l = wp(byName.get(map.leftUpperArm)!), r = wp(byName.get(map.rightUpperArm)!), up = wp(byName.get(map.head)!).sub(wp(byName.get(map.hips)!)).normalize(), x = l.sub(r).normalize(), z = x.clone().cross(up).normalize(); rot.makeBasis(new THREE.Vector3().crossVectors(up, z).normalize(), up.clone(), z).invert(); const X = new THREE.Vector3(1, 0, 0), t = up.angleTo(new THREE.Vector3(0, 1, 0)); if (t < .2) { const a = Math.atan2(z.x, z.z); rot.makeRotationY(-a) } void X } // small leans are the pose, not the axes
  if (src.turn) rot.premultiply(new THREE.Matrix4().makeRotationY(src.turn * Math.PI / 180))
  const box = new THREE.Box3(), done = new Set<Float32Array>(); for (const f of flats) { if (done.has(f.pos)) continue; done.add(f.pos); for (let i = 0; i < f.pos.length; i += 3) { v.set(f.pos[i], f.pos[i + 1], f.pos[i + 2]).applyMatrix4(rot); box.expandByPoint(v); f.pos.set([v.x, v.y, v.z], i); n.set(f.nor[i], f.nor[i + 1], f.nor[i + 2]).transformDirection(rot); f.nor.set([n.x, n.y, n.z], i) } }
  const size = box.getSize(new THREE.Vector3()); if (!(size.y > 0) || !Number.isFinite(size.y)) throw new Error(`${name} has broken or flat geometry.`)
  let cx = (box.min.x + box.max.x) / 2, cz = (box.min.z + box.max.z) / 2; if (rig !== 'fitted') { const h = wp(byName.get(map.hips)!).applyMatrix4(rot); cx = h.x; cz = h.z }
  const k = 1 / size.y, place = (p: THREE.Vector3) => p.set((p.x - cx) * k, (p.y - box.min.y) * k, (p.z - cz) * k); for (const p of done) for (let i = 0; i < p.length; i += 3) { v.set(p[i], p[i + 1], p[i + 2]); place(v); p.set([v.x, v.y, v.z], i) }
  // ---- skeleton ----
  let defs: BoneDef[] = [], joints: Record<string, [number, number, number]> = {}; const parts: Packed[] = []
  if (rig !== 'fitted') {
    const human = new Map<THREE.Object3D, string>(); for (const h of HUMAN) if (map[h] && byName.has(map[h])) human.set(byName.get(map[h])!, h)
    const nm = (b: THREE.Object3D) => human.get(b) ?? 'x:' + b.name + '#' + b.id, at = (b: THREE.Object3D) => place(wp(b).applyMatrix4(rot)).toArray() as [number, number, number]
    const all = new Set(list); for (const b of list) { let a = b.parent; while (a && a !== root) { if ((a as THREE.Bone).isBone) all.add(a); a = a.parent } } for (const b of human.keys()) all.add(b)
    for (const b of all) { let a = b.parent; while (a && !all.has(a)) a = a.parent; defs.push({ name: nm(b), parent: a ? nm(a) : null, p: at(b) }) }
    const hips = defs.find(b => b.name === 'hips')!, J = (q: string) => defs.find(b => b.name === q)?.p
    // bones above the hips would drag the floor along: hips become the root
    const above = new Set<string>(); for (let a = hips.parent; a; a = defs.find(b => b.name === a)!.parent) above.add(a); hips.parent = null; for (const b of defs) if (above.has(b.name) || (!b.parent && b.name !== 'hips')) b.parent = 'hips'
    const mid = (a: number[], b: number[], t: number) => [0, 1, 2].map(i => a[i] + (b[i] - a[i]) * t) as [number, number, number], insert = (q: string, child: string, t: number) => { const c = defs.find(b => b.name === child)!, par = defs.find(b => b.name === c.parent)!; defs.push({ name: q, parent: par.name, p: mid(par.p, c.p, t) }); c.parent = q; notes.push(`No ${q} bone in the file; one was added.`) }
    if (!J('neck')) insert('neck', 'head', .7)
    if (!J('spine') && !J('chest')) { insert('chest', 'neck', .6); for (const s of ['left', 'right']) { const b = defs.find(q => q.name === s + 'UpperArm')!; if (b.parent === 'hips') b.parent = 'chest' } defs.push({ name: 'spine', parent: 'hips', p: mid(hips.p, J('chest')!, .5) }); defs.find(b => b.name === 'chest')!.parent = 'spine' }
    else if (!J('chest')) insert('chest', 'neck', .45)
    else if (!J('spine')) insert('spine', 'chest', .5)
    const order = orderBones(defs), index = new Map(order.map((b, i) => [b.name, i]))
    for (const f of flats) { const c = f.pos.length / 3, si = new Uint16Array(c * 4), sw = new Float32Array(c * 4); if (f.si) { const to = f.bones!.map(b => index.get(b ? nm(b) : 'hips') ?? 0); for (let i = 0; i < c; i++) { let s = 0; for (let q = 0; q < 4; q++) s += f.sw![i * 4 + q]; for (let q = 0; q < 4; q++) { si[i * 4 + q] = to[f.si[i * 4 + q]] ?? 0; sw[i * 4 + q] = s ? f.sw![i * 4 + q] / s : q ? 0 : 1 } } } else { const b = f.rigid ? index.get(nm(f.rigid)) ?? 0 : nearest(f, order); for (let i = 0; i < c; i++) { si[i * 4] = b; sw[i * 4] = 1 } } parts.push({ slot: f.slot, name: f.name, pos: f.pos, nor: f.nor, uv: f.uv, col: f.col, idx: f.idx, si, sw }) }
  } else {
    joints = src.joints ?? fitJoints(flats.map(f => f.pos)); defs = skeletonFrom(joints); const order = orderBones(defs)
    for (const f of flats) { const { si, sw } = fitWeights(f.pos, order, f.idx); parts.push({ slot: f.slot, name: f.name, pos: f.pos, nor: f.nor, uv: f.uv, col: f.col, idx: f.idx, si, sw }) }
    notes.push('A skeleton was fitted to the shape. It expects a standing figure facing the front with arms away from the body. Check it with "Rig" and move joints if they sit wrong.')
  }
  const tri = flats.reduce((a, f) => a + f.idx.length / 3, 0); if (tri > 400000) notes.push(`${Math.round(tri / 1000)} thousand triangles: the view may be slow on this computer.`)
  return { data: { bones: defs, parts, maps }, mats, map, joints, boneNames: names, report: { file: name, format: ext.toUpperCase(), triangles: Math.round(tri), points: parts.reduce((a, f) => a + f.pos.length / 3, 0), meshes: flats.length, bones: list.length, materials: slotOf.size, textures, rig, missing, notes } }
}
function compact(f: Flat) {
  const used = new Map<number, number>(), idx = f.idx; for (let i = 0; i < idx.length; i++) { let u = used.get(idx[i]); if (u === undefined) { u = used.size; used.set(idx[i], u) } idx[i] = u }
  const take = <T extends Float32Array | Uint16Array>(a: T, w: number): T => { const o = new (a.constructor as new (n: number) => T)(used.size * w); for (const [from, to] of used) for (let k = 0; k < w; k++) o[to * w + k] = a[from * w + k]; return o }
  f.pos = take(f.pos, 3); f.nor = take(f.nor, 3); f.uv = take(f.uv, 2); if (f.col) f.col = take(f.col, 3); if (f.si) { f.si = take(f.si, 4); f.sw = take(f.sw!, 4) }
}
function nearest(f: Flat, order: BoneDef[]) { const c = [0, 0, 0], n = f.pos.length / 3; for (let i = 0; i < f.pos.length; i++) c[i % 3] += f.pos[i] / n; let b = 0, m = 1e9; order.forEach((o, i) => { if (o.name.startsWith('x:')) return; const d = Math.hypot(o.p[0] - c[0], o.p[1] - c[1], o.p[2] - c[2]); if (d < m) { m = d; b = i } }); return b }

/** find the joints of a standing figure from its outline: heights first, then arms and legs on each side */
export function fitJoints(clouds: Float32Array[]): Record<string, [number, number, number]> {
  const N = 100, wid = new Array(N).fill(0), pts: number[][] = Array.from({ length: N }, () => []); let total = 0; for (const c of clouds) total += c.length / 3
  const step = Math.max(1, Math.floor(total / 60000)); for (const c of clouds) for (let i = 0; i < c.length; i += 3 * step) { const b = Math.min(N - 1, Math.max(0, Math.floor(c[i + 1] * N))); pts[b].push(c[i], c[i + 2]) }
  const X = (b: number) => { const o: number[] = []; for (let i = 0; i < pts[b].length; i += 2) o.push(pts[b][i]); return o.sort((a, z) => a - z) }
  /** half width of the piece round the middle line, ignoring arms that hang apart */
  const core = (b: number) => { const x = X(b); if (!x.length) return 0; let r = 0; const pos = x.filter(q => q >= 0), neg = x.filter(q => q < 0).map(q => -q).reverse(); for (const side of [pos, neg]) { let e = 0; for (const q of side) { if (q - e > .035) break; e = q } r = Math.max(r, e) } return r }
  for (let b = 0; b < N; b++) wid[b] = core(b)
  const sm = wid.map((_, i) => (wid[Math.max(0, i - 1)] + wid[i] + wid[Math.min(N - 1, i + 1)]) / 3)
  // neck: narrowest place in the upper part that has something wider above it
  let neck = -1, best = 1e9; for (let b = 46; b < 92; b++) { const above = Math.max(...sm.slice(b + 1, Math.min(N, b + 32))), below = Math.max(...sm.slice(Math.max(0, b - 14), b)); if (sm[b] > .004 && above > sm[b] * 1.18 && below > sm[b] * 1.12 && sm[b] < best) { best = sm[b]; neck = b } }
  if (neck < 0) neck = 82
  const yN = neck / N, body = yN
  // crotch: highest level under the waist with a gap at the middle
  let crotch = body * .46; for (let b = Math.floor(body * 62); b > 4; b--) { const x = X(b); if (x.length < 6) continue; const near = x.filter(q => Math.abs(q) < .012).length; if (near / x.length < .012) { crotch = b / N; break } }
  { const b = Math.round(crotch * N), up = Math.max(...sm.slice(b, b + 5)), dn = sm[Math.max(1, b - 4)]; if (crotch < body * .46 && up > dn * 1.35) crotch = body * .5 } // a hem, not the crotch: legs go on under the skirt
  crotch = Math.min(Math.max(crotch, body * .22), body * .6)
  const hipY = crotch + (yN - crotch) * .14, chestY = hipY + (yN - hipY) * .56, shY = yN - (yN - hipY) * .13
  const far = { left: [0, 0, 0], right: [0, 0, 0] } as Record<string, number[]>, legX = { left: [] as number[], right: [] as number[] }, legZ = { left: [] as number[], right: [] as number[] }
  for (const c of clouds) for (let i = 0; i < c.length; i += 3 * step) { const x = c[i], y = c[i + 1], s = x > 0 ? 'left' : 'right'; if (y > hipY && y < yN + .03 && Math.abs(x) > Math.abs(far[s][0])) far[s] = [x, y, c[i + 2]]; if (y > crotch * .25 && y < crotch * .75 && Math.abs(x) < .25) { legX[s].push(x); legZ[s].push(c[i + 2]) } }
  const pits: number[] = []
  // arms that hang apart from the body show as a separate cluster at the side of a level; their lowest level is the hand
  for (const [s, g] of [['left', 1], ['right', -1]] as const) {
    const tip: number[][] = []; let runEnd = -1, pit = 0
    for (let b = Math.floor((yN - .04) * N); b > crotch * .6 * N; b--) { const q: [number, number][] = []; for (let i = 0; i < pts[b].length; i += 2) if (pts[b][i] * g > 0) q.push([pts[b][i] * g, pts[b][i + 1]]); q.sort((u, w) => u[0] - w[0]); let cut = -1; for (let i = 1; i < q.length; i++) if (q[i][0] - q[i - 1][0] > .016 && q[i][0] > .05) cut = i; if (cut < 0) { if (tip.length > 2 && runEnd - b > 3) break; continue } runEnd = b; if (!pit) pit = q[cut - 1][0]; const o = q.slice(cut); tip.push([g * o.reduce((u, w) => u + w[0], 0) / o.length, (b + .5) / N, o.reduce((u, w) => u + w[1], 0) / o.length]) }
    if (tip.length >= 5) { far[s] = tip[tip.length - 1]; pits.push(pit) }
  }
  const mean = (a: number[], d: number) => a.length ? a.reduce((p, q) => p + q, 0) / a.length : d, shW = Math.max(Math.min(sm[Math.round(chestY * N)] * .86, ...pits.map(q => q * .92)), .04), out: Record<string, [number, number, number]> = { hips: [0, hipY + (yN - hipY) * .06, 0], spine: [0, hipY + (yN - hipY) * .3, 0], chest: [0, chestY, 0], neck: [0, yN - (yN - hipY) * .02, 0], head: [0, yN + (1 - yN) * .06, 0] }
  for (const [s, g] of [['left', 1], ['right', -1]] as const) {
    const S = [g * shW, shY, 0], T = Math.abs(far[s][0]) > shW * 1.35 ? far[s] : [g * shW * 1.25, hipY, 0], at = (t: number) => S.map((v, i) => v + (T[i] - v) * t) as [number, number, number]
    out[s + 'UpperArm'] = at(0); out[s + 'LowerArm'] = at(.42); out[s + 'Hand'] = at(.79)
    const lx = mean(legX[s], g * shW * .5), lz = mean(legZ[s], 0); out[s + 'UpperLeg'] = [lx * .95, hipY - .01, 0]; out[s + 'LowerLeg'] = [lx, crotch * .52, lz]; out[s + 'Foot'] = [lx, Math.max(.02, crotch * .11), lz]
  }
  return out
}
/** surface that lies near a hand without belonging to an arm (a skirt, a coat hem): its patch never reaches an upper arm */
function strayArms(pos: Float32Array, idx: Uint32Array, order: BoneDef[], L: { a: number[]; b: number[]; r: number; side: number }[], shW: number): Uint8Array {
  const n = pos.length / 3, near = new Uint8Array(n), id = new Uint32Array(n), key = new Map<string, number>(); for (let i = 0; i < n; i++) { const k = `${Math.round(pos[i * 3] * 5000)},${Math.round(pos[i * 3 + 1] * 5000)},${Math.round(pos[i * 3 + 2] * 5000)}`; let u = key.get(k); if (u === undefined) key.set(k, u = i); id[i] = u }
  for (let i = 0; i < n; i++) { const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2]; let m = 1e9, b = 0; for (let q = 0; q < L.length; q++) { const o = L[q]; if (o.side && o.side * x < -shW * .12) continue; const X = o.b[0] - o.a[0], Y = o.b[1] - o.a[1], Z = o.b[2] - o.a[2], l = X * X + Y * Y + Z * Z, t = l ? Math.min(1, Math.max(0, ((x - o.a[0]) * X + (y - o.a[1]) * Y + (z - o.a[2]) * Z) / l)) : 0, d = Math.hypot(x - o.a[0] - X * t, y - o.a[1] - Y * t, z - o.a[2] - Z * t) - o.r; if (d < m) { m = d; b = q } } near[i] = /UpperArm/.test(order[b].name) ? 2 : /Arm|Hand/.test(order[b].name) ? 1 : 0 }
  const all = new Uint32Array(n).map((_, i) => i), arm = all.slice(), find = (p: Uint32Array, i: number) => { while (p[i] !== i) { p[i] = p[p[i]]; i = p[i] } return i }, join = (p: Uint32Array, a: number, b: number) => { a = find(p, a); b = find(p, b); if (a !== b) p[a] = b }
  for (let i = 0; i < n; i++) { join(all, i, id[i]); if (near[i] && near[id[i]]) join(arm, i, id[i]) } for (let t = 0; t < idx.length; t += 3) for (const [a, b] of [[0, 1], [1, 2]]) { const u = idx[t + a], w = idx[t + b]; join(all, u, w); if (near[u] && near[w]) join(arm, u, w) }
  const reach = new Uint8Array(n), mixed = new Uint8Array(n), out = new Uint8Array(n); for (let i = 0; i < n; i++) { if (near[i] === 2) reach[find(arm, i)] = 1; if (!near[i]) mixed[find(all, i)] = 1 }
  for (let i = 0; i < n; i++) if (mixed[find(all, i)] && (near[i] ? !reach[find(arm, i)] : false)) out[i] = 1
  // a piece that owns no true arm surface at all takes no arm weight anywhere, or its rim would still follow the hand
  const owns = new Uint8Array(n); for (let i = 0; i < n; i++) if (near[i] && reach[find(arm, i)]) owns[find(all, i)] = 1; for (let i = 0; i < n; i++) { const c = find(all, i); if (mixed[c] && !owns[c]) out[i] = 1 } return out
}
const PARENT: Record<string, string | null> = { hips: null, spine: 'hips', chest: 'spine', neck: 'chest', head: 'neck', leftUpperArm: 'chest', leftLowerArm: 'leftUpperArm', leftHand: 'leftLowerArm', rightUpperArm: 'chest', rightLowerArm: 'rightUpperArm', rightHand: 'rightLowerArm', leftUpperLeg: 'hips', leftLowerLeg: 'leftUpperLeg', leftFoot: 'leftLowerLeg', rightUpperLeg: 'hips', rightLowerLeg: 'rightUpperLeg', rightFoot: 'rightLowerLeg' }
export const skeletonFrom = (j: Record<string, [number, number, number]>): BoneDef[] => HUMAN.map(n => ({ name: n, parent: PARENT[n], p: j[n] }))
export function fitWeights(pos: Float32Array, order: BoneDef[], idx?: Uint32Array) {
  const J = new Map(order.map(b => [b.name, b.p])), n = pos.length / 3, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4), head = J.get('head')!, neck = J.get('neck')!, hips = J.get('hips')!
  const end: Record<string, number[]> = { hips: [0, (J.get('leftUpperLeg')![1]) , 0], spine: J.get('chest')!, chest: neck, neck: head, head: [0, 1 - (1 - head[1]) * .4, 0], leftUpperArm: J.get('leftLowerArm')!, leftLowerArm: J.get('leftHand')!, rightUpperArm: J.get('rightLowerArm')!, rightLowerArm: J.get('rightHand')!, leftUpperLeg: J.get('leftLowerLeg')!, leftLowerLeg: J.get('leftFoot')!, rightUpperLeg: J.get('rightLowerLeg')!, rightLowerLeg: J.get('rightFoot')! }
  for (const s of ['left', 'right']) { const a = J.get(s + 'LowerArm')!, h = J.get(s + 'Hand')!, f = J.get(s + 'Foot')!; end[s + 'Hand'] = h.map((v, i) => v + (v - a[i]) * .5); end[s + 'Foot'] = [f[0], .01, f[2] + .06] }
  const shW = Math.abs(J.get('leftUpperArm')![0]), torsoR = shW * .72, L = order.map(b => ({ a: b.p, b: end[b.name] ?? b.p, r: b.name === 'head' ? (1 - head[1]) * .42 : /hips|spine|chest/.test(b.name) ? torsoR : b.name === 'neck' ? torsoR * .4 : /Arm/.test(b.name) ? shW * .2 : /UpperLeg/.test(b.name) ? shW * .42 : shW * .26, side: b.name.startsWith('left') ? 1 : b.name.startsWith('right') ? -1 : 0 })), soft = shW * .14, w = new Float64Array(L.length)
  const isArm = L.map((_, q) => /Arm|Hand/.test(order[q].name)), noArm = idx ? strayArms(pos, idx, order, L, shW) : null
  for (let i = 0; i < n; i++) {
    const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2]; let m = 1e9
    for (let q = 0; q < L.length; q++) { const o = L[q]; if ((o.side && o.side * x < -shW * .12) || (noArm?.[i] && isArm[q])) { w[q] = 1e9; continue } const bx = o.b[0] - o.a[0], by = o.b[1] - o.a[1], bz = o.b[2] - o.a[2], l = bx * bx + by * by + bz * bz, t = l ? Math.min(1, Math.max(0, ((x - o.a[0]) * bx + (y - o.a[1]) * by + (z - o.a[2]) * bz) / l)) : 0, d = Math.hypot(x - o.a[0] - bx * t, y - o.a[1] - by * t, z - o.a[2] - bz * t) - o.r; w[q] = d; if (d < m) m = d }
    if (y > head[1] + (1 - head[1]) * .1) { si[i * 4] = order.findIndex(b => b.name === 'head'); sw[i * 4] = 1; continue }
    let s = 0; for (let q = 0; q < L.length; q++) { w[q] = Math.exp((m - w[q]) / soft); s += w[q] }
    let tot = 0; for (let k = 0; k < 4; k++) { let b = -1, v = .02 * s; for (let q = 0; q < L.length; q++) if (w[q] > v) { v = w[q]; b = q } if (b < 0) break; si[i * 4 + k] = b; sw[i * 4 + k] = v; tot += v; w[b] = 0 } for (let k = 0; k < 4; k++) sw[i * 4 + k] /= tot || 1
  }
  void hips; return { si, sw }
}
