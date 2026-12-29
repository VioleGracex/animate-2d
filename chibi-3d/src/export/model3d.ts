// Clean copies for other programs: plain materials, no outlines or guides.
import * as THREE from 'three'
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js'
import { OBJExporter } from 'three/examples/jsm/exporters/OBJExporter.js'
import { STLExporter } from 'three/examples/jsm/exporters/STLExporter.js'
import { strToU8, zipSync } from 'fflate'
import type { Stage } from '../engine/stage'
import { applyPose, CLIP_LENGTH } from '../engine/poses'
import { HUMAN, type Model } from '../engine/model'
interface Baked { pos: Float32Array[]; nor: Float32Array[]; joints: Record<string, THREE.Vector3> }
/** the mesh as it stands now, with every joint where the pose put it */
export function bake(m: Model): Baked {
  m.body.updateWorldMatrix(true, true); const inv = m.root.matrixWorld.clone().invert(), M = m.order.map((d, i) => new THREE.Matrix4().multiplyMatrices(inv, m.bones[d.name].matrixWorld).multiply(m.skeleton.boneInverses[i])), joints: Baked['joints'] = {}, v = new THREE.Vector3(), a = new THREE.Vector3(), q = new THREE.Vector3()
  for (const d of m.order) joints[d.name] = new THREE.Vector3().setFromMatrixPosition(m.bones[d.name].matrixWorld).applyMatrix4(inv)
  const pos: Float32Array[] = [], nor: Float32Array[] = []
  for (const p of m.parts) { const P = p.mesh.geometry.getAttribute('position').array, N = p.mesh.geometry.getAttribute('normal').array, n = P.length / 3, o = new Float32Array(n * 3), r = new Float32Array(n * 3); for (let i = 0; i < n; i++) { v.set(0, 0, 0); q.set(0, 0, 0); for (let k = 0; k < 4; k++) { const w = p.sw[i * 4 + k]; if (!w) continue; const m4 = M[p.si[i * 4 + k]]; v.addScaledVector(a.set(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]).applyMatrix4(m4), w); q.addScaledVector(a.set(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]).transformDirection(m4), w) } q.normalize(); o.set([v.x, v.y, v.z], i * 3); r.set([q.x, q.y, q.z], i * 3) } pos.push(o); nor.push(r) }
  return { pos, nor, joints }
}
function plain(src: THREE.Material, name: string, isFace: boolean): THREE.MeshStandardMaterial {
  const s = src as THREE.MeshPhysicalMaterial, m = new THREE.MeshStandardMaterial({ name, color: s.color, map: s.map, normalMap: s.normalMap ?? null, roughness: s.roughness ?? .7, metalness: s.metalness ?? 0, vertexColors: s.vertexColors, side: s.side, opacity: s.opacity, transparent: s.transparent, alphaTest: isFace ? 0 : s.alphaTest }); return m
}
/** a separate scene for export. `mode`: rest = rigged in its rest pose, tpose = rigged in a T pose, posed = as on screen, no skeleton */
export function exportScene(st: Stage, mode: 'rest' | 'tpose' | 'posed') {
  const m = st.model!, d = st.doc, g = new THREE.Group(); g.name = d.name; const shown = m.parts.map((p, i) => ({ p, i })).filter(o => o.p.mesh.visible); let b: Baked | null = null
  const yaw = m.root.rotation.y
  if (mode === 'tpose') { m.root.rotation.y = 0; applyPose(m, { clip: 'stand', time: 0, expression: 'neutral', adjust: {} }, 0); for (const s of ['left', 'right']) for (const n of ['UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot']) m.bones[s + n].quaternion.identity(); for (const s of [1, -1] as const) { const n = s > 0 ? 'left' : 'right', J = m.jointNow, dir = (x: string, y: string) => new THREE.Quaternion().setFromUnitVectors(J[n + y].clone().sub(J[n + x]).normalize(), new THREE.Vector3(s, 0, 0)), A = dir('UpperArm', 'LowerArm'), B = dir('LowerArm', 'Hand'); m.bones[n + 'UpperArm'].quaternion.copy(A); m.bones[n + 'LowerArm'].quaternion.copy(A.clone().invert().multiply(B)) } b = bake(m) }
  if (mode === 'posed') { m.root.rotation.y = 0; b = bake(m) }
  const bones: THREE.Bone[] = [], by: Record<string, THREE.Bone> = {}
  if (mode !== 'posed') { const J = b ? b.joints : m.jointNow; for (const o of m.order) { const n = new THREE.Bone(); n.name = o.name.replace(/^x:/, '').replace(/#\d+$/, ''); n.position.copy(J[o.name]); if (o.parent) n.position.sub(J[o.parent]); by[o.name] = n; bones.push(n); (o.parent ? by[o.parent] : g).add(n) } }
  g.updateMatrixWorld(true); const skel = bones.length ? new THREE.Skeleton(bones) : null
  for (const { p, i } of shown) { const s = p.mesh.geometry, geo = new THREE.BufferGeometry(); geo.setAttribute('position', b ? new THREE.BufferAttribute(b.pos[i], 3) : s.getAttribute('position')); geo.setAttribute('normal', b ? new THREE.BufferAttribute(b.nor[i], 3) : s.getAttribute('normal')); geo.setAttribute('uv', s.getAttribute('uv')); if (s.getAttribute('color')) geo.setAttribute('color', s.getAttribute('color')); geo.setIndex(s.index); const mt = plain(p.mesh.material as THREE.Material, p.data.slot.replace(/^i:/, ''), p.data.slot === 'face'); let me: THREE.Mesh; if (skel) { geo.setAttribute('skinIndex', s.getAttribute('skinIndex')); geo.setAttribute('skinWeight', s.getAttribute('skinWeight')); const k = new THREE.SkinnedMesh(geo, mt); k.bind(skel, new THREE.Matrix4()); me = k } else me = new THREE.Mesh(geo, mt); me.name = p.data.name; g.add(me) }
  if (mode !== 'rest') { m.root.rotation.y = yaw; st.pose() }
  return { group: g, bones: by }
}
/** the chosen motion as keyframes on the exported skeleton */
function clip(st: Stage): THREE.AnimationClip { const m = st.model!, c = st.doc.pose.clip, n = 32, len = CLIP_LENGTH[c], t: number[] = [], rot: Record<string, number[]> = {}, pos: number[] = [], base = m.jointNow.hips; for (let i = 0; i <= n; i++) { applyPose(m, st.doc.pose, i === n ? 0 : i / n); t.push(i / n * len); for (const h of HUMAN) (rot[h] ??= []).push(...m.bones[h].quaternion.toArray()); pos.push(base.x + m.body.position.x, base.y + m.body.position.y, base.z + m.body.position.z) } st.pose(); return new THREE.AnimationClip(c, len, [new THREE.VectorKeyframeTrack('hips.position', t, pos), ...HUMAN.map(h => new THREE.QuaternionKeyframeTrack(h + '.quaternion', t, rot[h]))]) }
export async function exportModel(st: Stage, kind: 'glb' | 'gltf' | 'vrm' | 'obj' | 'stl'): Promise<Uint8Array | string> {
  if (kind === 'obj') { // shape, material list and textures belong together, so they travel in one zip
    const g = exportScene(st, 'posed').group, files: Record<string, Uint8Array> = {}, mtl: string[] = [], seen = new Set<string>(), pics = new Map<THREE.Texture, string>()
    for (const o of g.children as THREE.Mesh[]) { const m = o.material as THREE.MeshStandardMaterial; if (!m?.color) continue; m.name = m.name.replace(/\s+/g, '_'); if (seen.has(m.name)) continue; seen.add(m.name); const c = o.geometry.getAttribute('color') ? new THREE.Color(1, 1, 1) : m.color; mtl.push(`newmtl ${m.name}`, `Kd ${c.r.toFixed(4)} ${c.g.toFixed(4)} ${c.b.toFixed(4)}`, `d ${m.opacity}`, `Pr ${m.roughness}`, `Pm ${m.metalness}`); if (m.map) { let f = pics.get(m.map); if (!f) { const i = m.map.image as HTMLCanvasElement, cv = document.createElement('canvas'); f = `texture_${pics.size}.png`; pics.set(m.map, f); cv.width = i.width; cv.height = i.height; const x = cv.getContext('2d')!; if (!m.map.flipY) { x.translate(0, cv.height); x.scale(1, -1) } x.drawImage(i, 0, 0); files[f] = new Uint8Array(await (await new Promise<Blob>(r => cv.toBlob(b => r(b!), 'image/png'))).arrayBuffer()) } mtl.push(`map_Kd ${f}`); if (m.transparent || m.alphaTest) mtl.push(`map_d ${f}`) } mtl.push('') }
    files['character.obj'] = strToU8('mtllib character.mtl\n' + new OBJExporter().parse(g)); files['character.mtl'] = strToU8(mtl.join('\n')); return zipSync(files, { level: 5 })
  }
  if (kind === 'stl') { const s = exportScene(st, 'posed').group; s.traverse(o => { if (o.name === 'Face') o.removeFromParent }); const f = s.getObjectByName('Face'); f?.removeFromParent(); s.rotation.x = Math.PI / 2; s.scale.setScalar(100); s.updateMatrixWorld(true); const r = new STLExporter().parse(s, { binary: true }) as DataView; return new Uint8Array(r.buffer) }
  const { group, bones } = exportScene(st, kind === 'vrm' ? 'tpose' : 'rest'), ex = new GLTFExporter()
  if (kind === 'vrm') ex.register(w => ({ name: 'VRMC_vrm', afterParse() { const q = w as unknown as { json: { extensions?: Record<string, unknown> }; nodeMap: Map<THREE.Object3D, number>; extensionsUsed: Record<string, boolean> }; q.extensionsUsed.VRMC_vrm = true; (q.json.extensions ??= {}).VRMC_vrm = { specVersion: '1.0', meta: { name: st.doc.name, version: '1', authors: ['Chibi Studio user'], licenseUrl: 'https://vrm.dev/licenses/1.0/', avatarPermission: 'onlyAuthor', commercialUsage: 'personalNonProfit', creditNotation: 'required', modification: 'prohibited' }, humanoid: { humanBones: Object.fromEntries(HUMAN.map(h => [h, { node: q.nodeMap.get(bones[h]) }])) } } } }) as never)
  if (kind === 'vrm') group.scale.setScalar(1.2)
  const r = await ex.parseAsync(group, { binary: kind !== 'gltf', animations: kind === 'vrm' || st.doc.pose.clip === 'stand' ? [] : [clip(st)], onlyVisible: false }); return kind === 'gltf' ? JSON.stringify(r) : new Uint8Array(r as ArrayBuffer)
}
