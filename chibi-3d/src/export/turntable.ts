// All pictures of a turn come from Stage.shoot: the same model, light, camera and framing in every frame.
import { zipSync } from 'fflate'
import { applyPalette, GIFEncoder, quantize } from 'gifenc'
import { BufferTarget, CanvasSource, Mp4OutputFormat, Output, QUALITY_HIGH, WebMOutputFormat, canEncodeVideo } from 'mediabunny'
import type { Frame, Stage } from '../engine/stage'
import type { Turntable } from '../core/doc'
export type Progress = (done: number, total: number, what: string) => void
export interface Job { stage: Stage; t: Turntable; name: string; transparent: boolean; progress: Progress; cancelled: () => boolean }
export const angle = (i: number, n: number, dir: number) => ((dir * i * 360 / n) % 360 + 360) % 360
export const turn = (n: number, t: Turntable, phase: number): Frame[] => Array.from({ length: n }, (_, i) => ({ yaw: angle(i, n, t.direction), phase: t.moving ? (phase + i / n * Math.max(1, Math.round(t.seconds / 1.5))) % 1 : phase }))
const blob = (c: HTMLCanvasElement, type: string, q?: number) => new Promise<Uint8Array>((r, j) => c.toBlob(async b => b && b.type === type ? r(new Uint8Array(await b.arrayBuffer())) : j(new Error(`This browser cannot write ${type}.`)), type, q))
class Cancelled extends Error { constructor() { super('cancelled') } }

export async function sequence(j: Job, type: 'png' | 'webp'): Promise<Uint8Array> {
  const n = j.t.views, files: Record<string, Uint8Array> = {}, digits = String(n).length > 2 ? 3 : 2
  await j.stage.shoot(turn(n, j.t, j.stage.phase), j.t.size, j.t.size, async (c, i) => { files[`${j.name}_${String(i).padStart(digits, '0')}_${String(Math.round(angle(i, n, j.t.direction))).padStart(3, '0')}deg.${type}`] = await blob(c, 'image/' + type, .95); j.progress(i + 1, n, 'Drawing views') }, j.cancelled, j.transparent)
  if (j.cancelled()) throw new Cancelled(); return zipSync(files, { level: 0 })
}
/** GIF time is counted in 1/100 s and players ignore anything under 2, so very high view counts are thinned for the GIF only */
export const gifFrames = (t: Turntable) => Math.min(t.views, Math.floor(t.seconds * 50))
export async function gif(j: Job): Promise<Uint8Array> {
  const n = gifFrames(j.t), S = j.t.size, fr = turn(n, j.t, j.stage.phase), pick = [0, .13, .25, .37, .5, .63, .75, .87].map(q => fr[Math.floor(q * n)]), sample: Uint8ClampedArray[] = []
  await j.stage.shoot(pick, S, S, c => { sample.push(c.getContext('2d')!.getImageData(0, 0, S, S).data) }, j.cancelled, j.transparent)
  // one palette for the whole turn: colours cannot flicker from frame to frame
  const step = Math.max(1, Math.floor(S * S * sample.length / 220000)), px: number[] = []; for (const d of sample) for (let i = 0; i < d.length; i += 4 * step) if (!j.transparent || d[i + 3] > 127) px.push(d[i], d[i + 1], d[i + 2], 255)
  const pal = quantize(new Uint8Array(px), j.transparent ? 255 : 256, { format: 'rgb565' }) as number[][], clear = pal.length; if (j.transparent) pal.push([0, 0, 0])
  const g = GIFEncoder(); let time = 0
  await j.stage.shoot(fr, S, S, (c, i) => {
    const d = c.getContext('2d')!.getImageData(0, 0, S, S).data, ix = applyPalette(d, j.transparent ? pal.slice(0, clear) : pal, 'rgb565'); if (j.transparent) for (let p = 0; p < ix.length; p++) if (d[p * 4 + 3] < 128) ix[p] = clear
    const end = Math.round((i + 1) * j.t.seconds * 100 / n), delay = Math.max(2, end - time) * 10; time = end
    g.writeFrame(ix, S, S, { palette: i ? undefined : pal, delay, repeat: 0, transparent: j.transparent, transparentIndex: clear, dispose: j.transparent ? 2 : 1 }); j.progress(i + 1, n, 'Writing GIF')
  }, j.cancelled, j.transparent)
  if (j.cancelled()) throw new Cancelled(); g.finish(); return g.bytes()
}
export async function video(j: Job, kind: 'mp4' | 'webm'): Promise<Uint8Array> {
  const S = j.t.size & ~1, codec = kind === 'mp4' ? 'avc' as const : 'vp9' as const; if (!(await canEncodeVideo(codec, { width: S, height: S }))) throw new Error(`This browser cannot write ${kind.toUpperCase()} at ${S} pixels. Try a smaller size or the other video type.`)
  const fps = Math.min(60, Math.max(24, Math.round(j.t.views / j.t.seconds))), n = Math.round(j.t.seconds * fps), cv = document.createElement('canvas'); cv.width = cv.height = S; const g = cv.getContext('2d')!, alpha = kind === 'webm' && j.transparent
  const out = new Output({ format: kind === 'mp4' ? new Mp4OutputFormat() : new WebMOutputFormat(), target: new BufferTarget() }), src = new CanvasSource(cv, { codec, bitrate: QUALITY_HIGH, ...(alpha ? { alpha: 'keep' as const } : {}) }); out.addVideoTrack(src, { frameRate: fps }); await out.start()
  await j.stage.shoot(turn(n, j.t, j.stage.phase), S, S, async (c, i) => { g.clearRect(0, 0, S, S); if (j.transparent && !alpha) { g.fillStyle = '#ffffff'; g.fillRect(0, 0, S, S) } g.drawImage(c, 0, 0); await src.add(i / fps, 1 / fps); j.progress(i + 1, n, `Writing ${kind.toUpperCase()}`) }, j.cancelled, j.transparent)
  if (j.cancelled()) { await out.cancel(); throw new Cancelled() } await out.finalize(); return new Uint8Array((out.target as BufferTarget).buffer!)
}
const VIEWS: [number, string][] = [[0, 'Front'], [45, 'Front right'], [90, 'Right'], [135, 'Back right'], [180, 'Back'], [225, 'Back left'], [270, 'Left'], [315, 'Front left']]
export async function sheet(j: Job, kind: 'reference' | 'rotation'): Promise<Uint8Array> {
  const list = kind === 'reference' ? VIEWS : Array.from({ length: Math.min(j.t.views, 72) }, (_, i) => { const a = angle(i, Math.min(j.t.views, 72), j.t.direction); return [a, `${Math.round(a * 10) / 10}°`] as [number, string] })
  const n = list.length, cols = kind === 'reference' ? 4 : Math.ceil(Math.sqrt(n * 1.35)), rows = Math.ceil(n / cols), h = Math.min(kind === 'reference' ? j.t.size : Math.round(j.t.size / 2), Math.floor(8000 / rows), Math.floor(8000 / cols / .74)), w = Math.round(h * .74), lab = Math.round(h * .06), cv = document.createElement('canvas'); cv.width = cols * w; cv.height = rows * (h + lab); const g = cv.getContext('2d')!
  if (!j.transparent) { g.fillStyle = j.stage.doc.look.background; g.fillRect(0, 0, cv.width, cv.height) } g.font = `600 ${Math.round(lab * .58)}px "Segoe UI", system-ui, sans-serif`; g.textAlign = 'center'; g.fillStyle = '#39414f'
  await j.stage.shoot(list.map(v => ({ yaw: v[0], phase: j.stage.phase })), w, h, (c, i) => { const x = i % cols * w, y = Math.floor(i / cols) * (h + lab); g.drawImage(c, x, y); g.fillText(list[i][1], x + w / 2, y + h + lab * .52); j.progress(i + 1, n, 'Drawing the sheet') }, j.cancelled, j.transparent)
  if (j.cancelled()) throw new Cancelled(); return blob(cv, 'image/png')
}
export async function still(j: Job, type: 'png' | 'webp', yaw: number): Promise<Uint8Array> { let o!: Uint8Array; await j.stage.shoot([{ yaw, phase: j.stage.phase }], j.t.size, j.t.size, async c => { o = await blob(c, 'image/' + type, .95) }, j.cancelled, j.transparent); return o }
