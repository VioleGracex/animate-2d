// The one scene. The viewport and every export are drawn here, by the same renderer, from the same model.
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import type { Doc, Expression } from '../core/doc'
import { Materials } from './materials'
import { Model, type ModelData } from './model'
import { applyPose, CLIP_LENGTH } from './poses'

export interface View { grid: boolean; lights: boolean; wire: boolean; rig: boolean; measure: boolean; play: boolean; spin: boolean }
export interface Frame { yaw: number; phase?: number }
const D = Math.PI / 180
export class Stage {
  renderer: THREE.WebGLRenderer; scene = new THREE.Scene(); camera = new THREE.PerspectiveCamera(24, 1, .05, 60); controls: OrbitControls
  model: Model | null = null; doc!: Doc; materials = new Materials()
  view: View = { grid: true, lights: true, wire: false, rig: false, measure: false, play: false, spin: false }
  yaw = 0; phase = 0; busy = false; onFrame?: (s: { yaw: number; phase: number }) => void
  private key = new THREE.DirectionalLight('#fffaf5', 2.6); private fill = new THREE.DirectionalLight('#cfe0ff', .7); private back = new THREE.DirectionalLight('#ffffff', 1.1); private hemi = new THREE.HemisphereLight('#ffffff', '#c9b7ae', 1.1)
  private grid: THREE.Group; private floor: THREE.Mesh; private rigLines: THREE.LineSegments; private rigDots: THREE.Points; private guides = new THREE.Group(); private bg = new THREE.Color()
  private built = ''; private bodyKey = ''; private lookKey = ''; private raf = 0; private last = 0; private blinkAt = 2; private clock = 0; private dirty = true; private size = [1, 1]
  constructor(private host: HTMLElement) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' })
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.type = THREE.PCFShadowMap; this.renderer.toneMapping = THREE.NoToneMapping; this.renderer.setClearColor(0, 0)
    host.appendChild(this.renderer.domElement)
    const pm = new THREE.PMREMGenerator(this.renderer); this.scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture; this.scene.environmentIntensity = .55; pm.dispose()
    this.key.castShadow = true; this.key.shadow.mapSize.set(2048, 2048); this.key.shadow.radius = 5; this.key.shadow.bias = -.0004; this.key.shadow.normalBias = .006
    this.scene.add(this.key, this.key.target, this.fill, this.fill.target, this.back, this.back.target, this.hemi)
    this.floor = new THREE.Mesh(new THREE.PlaneGeometry(8, 8).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: .13 })); this.floor.receiveShadow = true; (this.floor.material as THREE.Material).onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vFloor;').replace('#include <project_vertex>', '#include <project_vertex>\nvFloor = position.xz;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vFloor;').replace('#include <tonemapping_fragment>', 'gl_FragColor.a *= smoothstep(.5, .12, length(vFloor));\n#include <tonemapping_fragment>') }; this.floor.position.y = -.001
    this.grid = new THREE.Group(); const g1 = new THREE.GridHelper(3, 30, 0x7f8794, 0xa9b0bb); (g1.material as THREE.Material).transparent = true; (g1.material as THREE.Material).opacity = .42; g1.position.y = -.002; const arrow = new THREE.Mesh(new THREE.ConeGeometry(.028, .07, 3).rotateX(Math.PI / 2).scale(1, .05, 1), new THREE.MeshBasicMaterial({ color: '#e4684d' })); arrow.position.set(0, .001, .48); this.grid.add(g1, arrow)
    this.rigLines = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: '#e4684d', depthTest: false })); this.rigDots = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ color: '#ffffff', size: 7, sizeAttenuation: false, depthTest: false })); this.rigLines.renderOrder = 9; this.rigDots.renderOrder = 10
    this.scene.add(this.floor, this.grid, this.rigLines, this.rigDots, this.guides)
    this.controls = new OrbitControls(this.camera, this.renderer.domElement); this.controls.enableDamping = true; this.controls.dampingFactor = .12; this.controls.minDistance = .4; this.controls.maxDistance = 12; this.controls.addEventListener('change', () => { this.dirty = true })
    new ResizeObserver(() => this.resize()).observe(host); this.resize(); this.raf = requestAnimationFrame(this.tick)
  }
  resize() { if (this.busy) return; const w = Math.max(2, this.host.clientWidth), h = Math.max(2, this.host.clientHeight); this.size = [w, h]; this.renderer.setSize(w, h, true); this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.dirty = true }
  imported: ModelData | null = null
  setImported(m: ModelData | null) { this.imported = m; this.built = '' }
  /** bring the scene in line with the document; only what changed is rebuilt */
  apply(d: Doc, draft = false) {
    this.doc = d; const studio = d.source.kind === 'studio', k = studio ? JSON.stringify(['s', draft, d.face, d.hair, d.outfit]) : 'i' + d.source.asset + JSON.stringify([d.source.bones, d.source.joints, d.source.turn])
    if (k !== this.built) {
      if (studio) { this.request(d, draft, k); if (!this.model || this.built[0] !== 's') return }
      else { if (!this.imported) return; this.wanted = ''; this.model?.dispose(); this.model = new Model(this.imported); this.scene.add(this.model.root); this.built = k; this.bodyKey = this.lookKey = '' }
    } else this.wanted = ''
    this.refresh()
  }
  // studio geometry is built in a worker; the newest request wins and the old figure stays until the new one is there
  private worker = new Worker(new URL('../character/worker.ts', import.meta.url), { type: 'module' }); private wanted = ''; private working = false; private waiting: (() => void)[] = []; onBusy?: (b: boolean) => void; onError?: (m: string) => void
  private queued: { d: Doc; draft: boolean; k: string } | null = null
  private request(d: Doc, draft: boolean, k: string) { if (this.wanted === k) return; this.wanted = k; this.queued = { d, draft, k }; this.next() }
  private next() {
    if (this.working || !this.queued) return; const q = this.queued; this.queued = null; this.working = true; this.onBusy?.(true)
    this.worker.onmessage = (e: MessageEvent<{ data?: ModelData; error?: string }>) => {
      this.working = false; if (e.data.error) { this.onError?.(e.data.error); this.wanted = '' }
      else if (this.wanted && this.doc.source.kind === 'studio') { const data = e.data.data!; if (this.model && this.built[0] === 's') { this.model.data = data; this.model.setParts(data.parts) } else { this.model?.dispose(); this.model = new Model(data); this.scene.add(this.model.root) } this.built = q.k; this.bodyKey = this.lookKey = ''; if (this.wanted === q.k) this.wanted = ''; this.refresh() }
      this.next(); if (!this.working) { this.onBusy?.(false); this.waiting.splice(0).forEach(f => f()) }
    }
    this.worker.postMessage({ doc: q.d, draft: q.draft })
  }
  /** resolves when the figure on screen matches the document */
  ready() { return new Promise<void>(r => { if (!this.working && !this.queued) r(); else this.waiting.push(r) }) }
  private refresh() {
    const d = this.doc, m = this.model!, bk = JSON.stringify(d.body); if (bk !== this.bodyKey) { m.proportion(d.body); this.bodyKey = bk }
    const lk = JSON.stringify([d.mats, d.look, d.hair.color, d.source.hidden, this.view.wire]); if (lk !== this.lookKey) { this.lookKey = lk; this.dress() }
    this.pose(); this.dirty = true
  }
  private dress() {
    const d = this.doc, L = d.look, m = this.model!; this.materials.uniforms.uRim.value = L.rim
    for (const p of m.parts) {
      const s = p.data.slot; p.mesh.material = this.materials.get(d, s, m, !!p.data.col); p.mesh.visible = (s === 'face' ? d.mats.skin.visible : d.mats[s]?.visible ?? true) && !(d.source.hidden ?? []).includes(p.data.name)
      if (s === 'face') { p.mesh.castShadow = false; p.mesh.renderOrder = 1 } else (p.mesh.material as THREE.MeshPhysicalMaterial).wireframe = this.view.wire
      if (p.outline) { p.outline.material = this.materials.line(d, s); p.outline.visible = p.mesh.visible && L.outline > .01 && (d.mats[s]?.opacity ?? 1) > .9 && !this.view.wire }
    }
    const a = L.lightAngle * D, h = L.lightHeight * D, toon = L.style === 'anime', H = m.jointNow.head?.y ?? .7, c = H * .72
    this.key.position.set(Math.sin(a) * Math.cos(h) * 4, c + Math.sin(h) * 4, Math.cos(a) * Math.cos(h) * 4); this.key.target.position.set(0, c, 0); const sc = this.key.shadow.camera, q = Math.max(.85, H * 1.25); sc.left = sc.bottom = -q; sc.right = sc.top = q; sc.near = .5; sc.far = 8; sc.updateProjectionMatrix()
    this.fill.position.set(-Math.sin(a) * 4, c + .6, 2.6); this.fill.target.position.set(0, c, 0); this.back.position.set(Math.sin(a + 2.6) * 3, c + 2.2, -3); this.back.target.position.set(0, c, 0)
    this.key.intensity = (toon ? 2.35 : 1.75) * L.lightPower; this.fill.intensity = (toon ? .1 : .3) * L.lightPower; this.back.intensity = (toon ? .3 : .9) * L.rim * 1.6; this.hemi.intensity = (toon ? 1.2 : .8) * L.ambient; this.scene.environmentIntensity = toon ? 0 : .34 * L.ambient
  }
  expression: Expression = 'neutral'
  pose(blink = 0) { const m = this.model; if (!m || !this.doc) return; this.expression = applyPose(m, this.doc.pose, this.phase); this.materials.face(this.doc, this.expression, blink); m.root.rotation.y = this.yaw * D; m.root.updateMatrixWorld(true); this.dirty = true }
  private drawGuides() {
    const m = this.model; this.rigLines.visible = this.rigDots.visible = !!m && this.view.rig; this.grid.visible = this.view.grid; this.guides.visible = this.view.measure
    if (m && this.view.rig) { const l: number[] = [], p: number[] = [], v = new THREE.Vector3(); for (const b of m.order) { if (b.name.startsWith('x:')) continue; m.bones[b.name].getWorldPosition(v); p.push(v.x, v.y, v.z); if (b.parent) { l.push(v.x, v.y, v.z); m.bones[b.parent].getWorldPosition(v); l.push(v.x, v.y, v.z) } } this.rigLines.geometry.setAttribute('position', new THREE.Float32BufferAttribute(l, 3)); this.rigDots.geometry.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); this.rigLines.frustumCulled = this.rigDots.frustumCulled = false }
    if (m && this.view.measure) { this.guides.clear(); const chin = m.jointNow.head.y, e = m.extent(true), head = e.hi - e.lo - chin, pts: number[] = []; const n = (e.hi - e.lo) / head; for (let i = 0; i <= Math.ceil(n); i++) { const y = Math.max(0, e.hi - e.lo - i * head); pts.push(-.55 * chin / .69, y, 0, .55 * chin / .69, y, 0) } const x = .55 * chin / .69; pts.push(x, 0, 0, x, e.hi - e.lo, 0); this.guides.add(new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)), new THREE.LineBasicMaterial({ color: '#2f7fb5' }))) }
  }
  headsTall() { const m = this.model; if (!m) return 0; const b = this.doc.body, x = m.measure; return (x.leg * b.legLength + x.torso * b.torso + x.neck * b.neck + x.head * b.headSize * b.headHeight) / (x.head * b.headSize * b.headHeight) }
  private line(px: number) { const c = this.camera, dist = c.position.distanceTo(this.controls.target); this.materials.uniforms.uLine.value = this.doc.look.outline * .0034 * (this.model?.jointNow.head?.y ?? .7) / .69; void dist; void px }
  private background(on: boolean) { const L = this.doc.look; if (L.transparent || !on) { this.scene.background = null } else { this.bg.set(L.background); this.scene.background = this.bg } }
  render() { if (!this.doc || !this.model) return; this.drawGuides(); this.line(this.size[1]); this.background(true); this.floor.visible = !this.doc.look.transparent; this.toggleLights(); this.renderer.render(this.scene, this.camera) }
  private toggleLights() { const on = this.view.lights || this.busy; this.key.visible = this.fill.visible = this.back.visible = on; this.hemi.intensity = on ? (this.doc.look.style === 'anime' ? 1.2 : .8) * this.doc.look.ambient : 3 }
  private tick = (t: number) => {
    this.raf = requestAnimationFrame(this.tick); const dt = Math.min(.1, (t - this.last) / 1000); this.last = t; if (this.busy || !this.doc || !this.model) return
    this.controls.update(); let moved = false; this.clock += dt
    if (this.view.play) { this.phase = (this.phase + dt / CLIP_LENGTH[this.doc.pose.clip]) % 1; moved = true }
    if (this.view.spin) { this.yaw = (this.yaw + 360 * dt / this.doc.turntable.seconds * this.doc.turntable.direction + 360) % 360; moved = true }
    let b = 0; if (this.view.play) { if (this.clock > this.blinkAt + .16) this.blinkAt = this.clock + 2 + Math.random() * 3.5; b = this.clock > this.blinkAt ? 1 - Math.abs((this.clock - this.blinkAt) / .08 - 1) : 0 }
    if (moved) { this.pose(b); this.onFrame?.({ yaw: this.yaw, phase: this.phase }) }
    if (this.dirty) { this.dirty = false; this.render() }
  }
  poke() { this.dirty = true }
  /** point the working camera; yaw is where the camera stands, using the same angles as the turntable */
  look(angle: number, elev = 6, zoom = 1) { const m = this.model; if (!m) return; const e = m.extent(true), h = (e.hi - e.lo), mid = h * .5, fit = Math.max(h * 1.3, e.r * 2.2 / this.camera.aspect) / 2 / Math.tan(this.camera.fov * D / 2) / zoom, a = -angle * D, k = elev * D; this.controls.target.set(0, mid, 0); this.camera.position.set(Math.sin(a) * Math.cos(k) * fit, mid + Math.sin(k) * fit, Math.cos(a) * Math.cos(k) * fit); this.controls.update(); this.dirty = true }
  focusHead() { const m = this.model; if (!m) return; const y = m.jointNow.head.y + m.measure.head * this.doc.body.headSize * this.doc.body.height * .45, d = m.measure.head * this.doc.body.headSize * this.doc.body.height * 3.1; this.controls.target.set(0, y, 0); this.camera.position.set(0, y + d * .04, d); this.controls.update(); this.dirty = true }

  /** the framing shared by every picture of one export: measured over the whole turn and the whole clip */
  framing(phases: number[]) { const keep = this.phase; let lo = 0, hi = 0, r = 0; for (const p of phases) { this.phase = p; this.pose(); const e = this.model!.extent(true), y = this.model!.body.position.y; lo = Math.min(lo, e.lo + y); hi = Math.max(hi, e.hi + y); const o = this.model!.body.position; r = Math.max(r, e.r + Math.hypot(o.x, o.z)) } this.phase = keep; this.pose(); return { lo, hi, r } }
  exportCamera(f: { lo: number; hi: number; r: number }, aspect: number): THREE.Camera {
    const t = this.doc.turntable, mid = (f.lo + f.hi) / 2, k = t.elevation * D, needV = (f.hi - f.lo) * Math.cos(k) + 2 * f.r * Math.abs(Math.sin(k)), pad = 1.07
    if (t.lens === 'flat') { const hh = Math.max(needV, 2 * f.r / aspect) / 2 * pad, c = new THREE.OrthographicCamera(-hh * aspect, hh * aspect, hh, -hh, .01, 40); c.position.set(0, mid + Math.sin(k) * 8, Math.cos(k) * 8); c.lookAt(0, mid, 0); c.updateMatrixWorld(); return c }
    const c = new THREE.PerspectiveCamera(20, aspect, .05, 60), tv = Math.tan(10 * D), dist = Math.max(needV / 2 / tv, f.r / tv / aspect) * pad + f.r; c.position.set(0, mid + Math.sin(k) * dist, Math.cos(k) * dist); c.lookAt(0, mid, 0); c.updateMatrixWorld(); return c
  }
  /** draw frames at any size without touching the working view; guides never appear in them */
  async shoot(frames: Frame[], w: number, h: number, each: (c: HTMLCanvasElement, i: number) => Promise<void> | void, cancelled = () => false, transparent = this.doc.look.transparent) {
    const keep = { yaw: this.yaw, phase: this.phase, pr: this.renderer.getPixelRatio() }, el = this.renderer.domElement, css = el.style.cssText, max = Math.min(this.renderer.capabilities.maxTextureSize, 8192), ss = Math.max(w, h) * 2 <= max && w * h <= 2100000 ? 2 : 1
    this.busy = true; const out = document.createElement('canvas'); out.width = w; out.height = h; const g = out.getContext('2d', { willReadFrequently: true })!; g.imageSmoothingQuality = 'high'
    const wire = this.view.wire; try {
      const f = this.framing([...new Set(frames.map(q => q.phase ?? this.phase))]), cam = this.exportCamera(f, w / h)
      if (wire) { this.view.wire = false; this.dress() }
      for (let i = 0; i < frames.length; i++) {
        if (cancelled()) break
        this.yaw = frames[i].yaw; if (frames[i].phase !== undefined) this.phase = frames[i].phase!; this.pose()
        this.renderer.setPixelRatio(1); this.renderer.setSize(w * ss, h * ss, false); this.grid.visible = this.rigLines.visible = this.rigDots.visible = this.guides.visible = false; this.floor.visible = !transparent; this.scene.background = transparent ? null : this.bg.set(this.doc.look.background); this.toggleLights(); this.materials.uniforms.uLine.value = this.doc.look.outline * .0034 * this.model!.jointNow.head.y / .69
        this.renderer.render(this.scene, cam); g.clearRect(0, 0, w, h); g.drawImage(el, 0, 0, w, h)
        await each(out, i); await new Promise(r => setTimeout(r))
      }
    } finally { this.view.wire = wire; this.yaw = keep.yaw; this.phase = keep.phase; this.renderer.setPixelRatio(keep.pr); el.style.cssText = css; this.busy = false; this.lookKey = ''; this.dress(); this.resize(); this.pose() }
  }
  dispose() { cancelAnimationFrame(this.raf); this.controls.dispose(); this.model?.dispose(); this.materials.dispose(); this.worker.terminate(); this.renderer.dispose(); this.renderer.domElement.remove() }
}
