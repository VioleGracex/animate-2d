import * as THREE from 'three'
import type { Doc, Expression, Mat, Pattern } from '../core/doc'
import { mat } from '../core/doc'
import { drawFace, FACE_H, FACE_W } from '../character/face'
import type { Model } from './model'

const ramp = (() => { const t = new THREE.DataTexture(new Uint8Array([150, 150, 158, 255, 214, 214, 218, 255, 255, 255, 255, 255, 255, 255, 255, 255]), 4, 1); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t })()
const patterns = new Map<string, THREE.CanvasTexture>()
function patternMap(p: Pattern, a: string, b: string, scale: number) {
  const key = p + a + b + scale; let t = patterns.get(key); if (t) return t
  const n = 256, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d')!; g.fillStyle = a; g.fillRect(0, 0, n, n); g.fillStyle = b
  if (p === 'stripes') g.fillRect(0, 0, n, n / 2)
  if (p === 'pinstripe') g.fillRect(0, 0, n * .07, n)
  if (p === 'check') { g.fillRect(0, 0, n / 2, n / 2); g.fillRect(n / 2, n / 2, n / 2, n / 2) }
  if (p === 'dots') for (const [x, y] of [[.25, .25], [.75, .75]]) { g.beginPath(); g.arc(x * n, y * n, n * .13, 0, 7); g.fill() }
  if (p === 'plaid') { g.globalAlpha = .5; g.fillRect(0, 0, n, n * .36); g.fillRect(0, 0, n * .36, n); g.globalAlpha = .8; g.fillRect(0, n * .64, n, n * .05); g.fillRect(n * .64, 0, n * .05, n) }
  t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8
  const r = Math.max(1, Math.round(5 * scale)); t.repeat.set(r, r * (p === 'pinstripe' ? 1 : 1.05)); patterns.set(key, t)
  if (patterns.size > 60) { const k = patterns.keys().next().value!; patterns.get(k)!.dispose(); patterns.delete(k) }
  return t
}

export class Materials {
  private set = new Map<string, THREE.Material>()
  private canvas = document.createElement('canvas')
  private faceTex: THREE.CanvasTexture
  private faceKey = ''
  uniforms = { uRim: { value: .5 }, uLine: { value: 1 } }
  constructor() { this.canvas.width = FACE_W; this.canvas.height = FACE_H; this.faceTex = new THREE.CanvasTexture(this.canvas); this.faceTex.colorSpace = THREE.SRGBColorSpace; this.faceTex.anisotropy = 8; this.faceTex.generateMipmaps = true }
  face(d: Doc, ex: Expression, blink: number) {
    const key = JSON.stringify([d.face, d.mats.skin?.color, ex, Math.round(blink * 10)]); if (key === this.faceKey) return false; this.faceKey = key
    drawFace(this.canvas.getContext('2d')!, d.face, d.mats.skin?.color ?? '#ffdcc6', ex, blink); this.faceTex.needsUpdate = true; return true
  }
  private shaderEdit(m: THREE.Material, skin: boolean) {
    m.onBeforeCompile = s => {
      s.uniforms.uRim = this.uniforms.uRim
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uRim;').replace('#include <opaque_fragment>', `{ float nv = 1. - saturate(dot(normalize(vNormal), normalize(vViewPosition)));
        ${skin ? 'outgoingLight += diffuseColor.rgb * vec3(.34,.09,.05) * pow(nv, 1.6) * .5;' : ''}
        outgoingLight += (diffuseColor.rgb * .7 + .12) * smoothstep(.55, 1., nv) * uRim * .26 * smoothstep(-.35, .6, normalize(vNormal).y + .2); }
        #include <opaque_fragment>`)
    }
    m.customProgramCacheKey = () => 'chibi' + skin
  }
  get(d: Doc, slot: string, model: Model, vertexColors: boolean): THREE.Material {
    const isFace = slot === 'face', s: Mat = isFace ? { ...d.mats.skin, color: '#ffffff', pattern: 'none', opacity: 1 } : d.mats[slot] ?? mat('#ffffff'), src = model.data.maps?.[slot], key = slot + '|' + d.look.style + '|' + (vertexColors ? 1 : 0)
    let m = this.set.get(key) as THREE.MeshPhysicalMaterial & THREE.MeshToonMaterial
    if (!m) {
      const o = { vertexColors }
      m = (d.look.style === 'anime' ? new THREE.MeshToonMaterial({ ...o, gradientMap: ramp }) : new THREE.MeshPhysicalMaterial(o)) as typeof m
      this.shaderEdit(m, slot === 'skin' || slot === 'face'); this.set.set(key, m)
      if (isFace) { m.map = this.faceTex; m.transparent = true; m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -2; m.depthWrite = false }
    }
    m.color.set(s.color)
    if (!isFace) {
      const map = s.pattern !== 'none' ? patternMap(s.pattern, s.color, s.patternColor, s.patternScale) : src?.map ?? null
      if (s.pattern !== 'none') m.color.set('#ffffff')
      const nm = src?.normalMap ?? null; if (!!m.map !== !!map || !!m.normalMap !== !!nm) m.needsUpdate = true; m.map = map; m.normalMap = nm
      const tr = s.opacity < .995; if (m.transparent !== tr) m.needsUpdate = true; m.transparent = tr; m.opacity = s.opacity; m.depthWrite = !tr
      m.side = src?.side === THREE.DoubleSide || tr ? THREE.DoubleSide : THREE.FrontSide; m.alphaTest = src?.alpha ?? 0
    }
    if (d.look.style === 'figure') { m.roughness = s.roughness; m.metalness = s.metalness; m.clearcoat = s.gloss; m.clearcoatRoughness = .18; m.sheen = s.sheen * .5; m.sheenRoughness = .5; m.sheenColor.set(s.color).lerp(new THREE.Color('#ffffff'), .4); m.envMapIntensity = s.metalness > .5 ? 1.2 : .55 }
    return m
  }
  private lines = new Map<string, THREE.MeshBasicMaterial>()
  line(d: Doc, slot: string): THREE.MeshBasicMaterial {
    let m = this.lines.get(slot)
    if (!m) { m = new THREE.MeshBasicMaterial({ side: THREE.BackSide }); m.onBeforeCompile = s => { s.uniforms.uLine = this.uniforms.uLine; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uLine;\nattribute vec3 aSmooth;').replace('#include <project_vertex>', `vec3 on = normal;
        #ifdef USE_SKINNING
          mat4 sm = mat4(0.); sm += skinWeight.x*boneMatX; sm += skinWeight.y*boneMatY; sm += skinWeight.z*boneMatZ; sm += skinWeight.w*boneMatW; on = (bindMatrixInverse * sm * bindMatrix * vec4(on, 0.)).xyz;
        #endif
        vec4 mvPosition = modelViewMatrix * vec4(transformed, 1.); vec3 vn = normalize(normalMatrix * on); mvPosition.xyz += vn * uLine; mvPosition.z -= uLine * .8; gl_Position = projectionMatrix * mvPosition;`) .replace('attribute vec3 aSmooth;', '') }; m.customProgramCacheKey = () => 'line'; this.lines.set(slot, m) }
    const base = slot === 'hair' && d.source.kind === 'studio' ? d.hair.color : d.mats[slot]?.color ?? '#888888'
    m.color.set(base).multiplyScalar(.28).lerp(new THREE.Color(d.look.outlineColor).multiplyScalar(.8), .5); return m
  }
  dispose() { for (const m of [...this.set.values(), ...this.lines.values()]) m.dispose(); this.set.clear(); this.lines.clear() }
}
