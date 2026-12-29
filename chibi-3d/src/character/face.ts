// The face is painted at high resolution on a patch that follows the sculpted head exactly.
import { gradient, lerp, type Field, clamp } from '../core/sdf'
import type { Expression, Face } from '../core/doc'
import type { PartData } from './mesh'
export const FACE_X = .13, FACE_Y0 = .692, FACE_Y1 = .9
export function facePatch(f: Field): PartData {
  const C = 72, R = 58, pos: number[] = [], nor: number[] = [], uv: number[] = [], idx: number[] = [], ok: boolean[] = []
  for (let i = 0; i <= R; i++) for (let j = 0; j <= C; j++) {
    const x = lerp(-FACE_X, FACE_X, j / C), y = lerp(FACE_Y0, FACE_Y1, i / R); let z = .2, hit = false
    for (let k = 0; k < 60; k++) { const d = f(x, y, z); if (d < .0002) { hit = true; break } z -= Math.max(d * .8, .0004); if (z < .0) break }
    const n = gradient(f, x, y, z); if (n[2] < .18) hit = false
    ok.push(hit); pos.push(x + n[0] * .0011, y + n[1] * .0011, z + n[2] * .0011); nor.push(...n); uv.push(j / C, i / R)
  }
  for (let i = 0; i < R; i++) for (let j = 0; j < C; j++) { const a = i * (C + 1) + j, b = a + 1, c = a + C + 1, d = c + 1; if (ok[a] && ok[b] && ok[c] && ok[d]) idx.push(a, b, c, b, d, c) }
  return { slot: 'face', name: 'Face', pos, nor, uv, idx, weights: new Array(pos.length / 3).fill([['head', 1]]), noOutline: true }
}
const shade = (hex: string, k: number) => { const n = parseInt(hex.slice(1), 16), f = (v: number) => Math.round(k < 0 ? v * (1 + k) : v + (255 - v) * k); return `rgb(${f(n >> 16)},${f(n >> 8 & 255)},${f(n & 255)})` }
const alpha = (hex: string, a: number) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${a})` }

export const FACE_W = 2080, FACE_H = Math.round(FACE_W * (FACE_Y1 - FACE_Y0) / (2 * FACE_X))
export function drawFace(ctx: CanvasRenderingContext2D, f: Face, skin: string, ex: Expression, blink: number) {
  const S = FACE_W / (2 * FACE_X), X = (x: number) => (x + FACE_X) * S, Y = (y: number) => (FACE_Y1 - y) * S
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, FACE_W, FACE_H); ctx.lineCap = 'round'; ctx.lineJoin = 'round'
  const line = shade(skin, -.55), dark = '#33201f'
  const ew = lerp(.04, .06, f.eyeWidth), eh = lerp(.042, .08, f.eyeSize), ecx = lerp(.044, .061, f.eyeSpacing), ecy = lerp(.758, .79, f.eyeHeight)
  const my = lerp(.7335, .7265, f.faceLength), mw = lerp(.008, .024, f.mouthWidth)
  const E = { neutral: { o: 1, b: 0, r: 0 }, smile: { o: 1, b: -.02, r: .001 }, happy: { o: 0, b: -.05, r: .005 }, sad: { o: .72, b: -.34, r: .003 }, angry: { o: .82, b: .36, r: -.005 }, surprised: { o: 1.12, b: -.06, r: .012 }, sleepy: { o: .38, b: -.08, r: 0 } }[ex]
  // blush
  const bl = f.blush * (ex === 'happy' ? 1.25 : 1); if (bl > 0) for (const s of [-1, 1]) { const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1); g.addColorStop(0, `rgba(240,110,100,${.42 * bl})`); g.addColorStop(.5, `rgba(240,110,100,${.2 * bl})`); g.addColorStop(1, 'rgba(240,110,100,0)'); ctx.save(); ctx.translate(X(s * .071), Y(.742)); ctx.scale(.027 * S, .016 * S); ctx.fillStyle = g; ctx.fillRect(-1, -1, 2, 2); ctx.restore() }
  if (f.freckles > 0) { ctx.fillStyle = alpha('#a5603c', .5); for (let i = 0; i < 9 * f.freckles; i++) for (const s of [-1, 1]) { const a = i * 2.4, r = .004 + i * .0017; ctx.beginPath(); ctx.arc(X(s * (.052 + Math.cos(a) * r * 1.3)), Y(.7475 + Math.sin(a) * r * .6), .0011 * S, 0, 7); ctx.fill() } }
  // nose: one soft touch of shade and a light
  ctx.fillStyle = alpha('#c9705a', .38); ctx.beginPath(); ctx.ellipse(X(0), Y(.7455), (.0022 + f.nose * .0028) * S, .0011 * S, 0, 0, 7); ctx.fill()
  // stubble, beard, moustache
  if (f.facialHair !== 'none') { const c = f.browColor
    if (f.facialHair === 'stubble') { const g = ctx.createRadialGradient(X(0), Y(.728), .008 * S, X(0), Y(.72), .058 * S); g.addColorStop(0, alpha(c, .3)); g.addColorStop(.6, alpha(c, .26)); g.addColorStop(1, alpha(c, 0)); ctx.fillStyle = g; ctx.fillRect(0, Y(.752), FACE_W, FACE_H) }
    ctx.fillStyle = c
    if (f.facialHair === 'moustache' || f.facialHair === 'goatee') { ctx.beginPath(); ctx.moveTo(X(0), Y(my + .0115)); for (const s of [1, -1]) { ctx.moveTo(X(0), Y(my + .0115)); ctx.bezierCurveTo(X(s * .012), Y(my + .014), X(s * .02), Y(my + .009), X(s * .027), Y(my + .001)); ctx.bezierCurveTo(X(s * .018), Y(my + .005), X(s * .008), Y(my + .003), X(0), Y(my + .0065)) } ctx.fill() }
    if (f.facialHair === 'goatee') { ctx.beginPath(); ctx.moveTo(X(-.014), Y(my - .008)); ctx.quadraticCurveTo(X(0), Y(my - .0045), X(.014), Y(my - .008)); ctx.quadraticCurveTo(X(.01), Y(my - .026), X(0), Y(my - .029)); ctx.quadraticCurveTo(X(-.01), Y(my - .026), X(-.014), Y(my - .008)); ctx.fill() } }
  // wrinkles
  if (f.wrinkles > .05) { ctx.strokeStyle = alpha('#9c5b45', .2 + .4 * f.wrinkles); ctx.lineWidth = .0012 * S; for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(X(s * .02), Y(.748)); ctx.quadraticCurveTo(X(s * .031), Y(.741), X(s * .032), Y(.73)); ctx.stroke(); ctx.beginPath(); ctx.moveTo(X(s * (ecx - ew * .4)), Y(ecy - eh * .5 - .004)); ctx.quadraticCurveTo(X(s * ecx), Y(ecy - eh * .5 - .0085), X(s * (ecx + ew * .4)), Y(ecy - eh * .5 - .004)); ctx.stroke(); if (f.wrinkles > .4) for (const d of [-.004, .002, .008]) { ctx.beginPath(); ctx.moveTo(X(s * (ecx + ew * .56)), Y(ecy + d * .7)); ctx.lineTo(X(s * (ecx + ew * .56 + .009)), Y(ecy + d * 1.7)); ctx.stroke() } } if (f.wrinkles > .6) for (const y of [.862, .871]) { ctx.beginPath(); ctx.moveTo(X(-.034), Y(y)); ctx.quadraticCurveTo(X(0), Y(y + .003), X(.034), Y(y)); ctx.stroke() } }
  // eyes
  const shape = { round: { i: .06, o: .17, t: .46, l: .5, q: .3 }, almond: { i: -.02, o: .22, t: .41, l: .44, q: .24 }, gentle: { i: .14, o: .02, t: .45, l: .46, q: .3 }, sharp: { i: -.08, o: .3, t: .36, l: .4, q: .2 } }[f.eyeShape]
  const open = E.o * (1 - blink)
  for (const s of [-1, 1]) {
    ctx.save(); ctx.translate(X(s * ecx), Y(ecy)); ctx.scale(s * S, -S)
    const w = ew / 2, h = eh, iy = shape.i * h, oy = shape.o * h, t = shape.t * h * (open < 1 ? lerp(-.55, 1, open) : open), l = -shape.l * h, q = shape.q
    const upper = (d = 0) => { ctx.moveTo(-w, iy * open); ctx.bezierCurveTo(-w * (1 - q * .6), t * 1.12 + d, -w * .25, t * 1.3 + d, w * .1, t * 1.27 + d); ctx.bezierCurveTo(w * .6, t * 1.2 + d, w * .98, t * .75 + d, w * 1.02, oy * open) }
    if (open < .12) { // closed: happy eyes arch up, a blink curves down
      const up = ex === 'happy' ? 1 : -.45; ctx.strokeStyle = dark; ctx.lineWidth = .0042; ctx.beginPath(); ctx.moveTo(-w, -h * .06 * up); ctx.quadraticCurveTo(0, h * .42 * up, w * 1.03, -h * .1 * up); ctx.stroke()
      if (f.lashes > .3) { ctx.lineWidth = .0022; ctx.beginPath(); ctx.moveTo(w, -h * .08 * up); ctx.lineTo(w * 1.28, up > 0 ? -h * .02 : h * .0); ctx.stroke() }
      ctx.restore(); continue
    }
    const outline = () => { ctx.beginPath(); upper(); ctx.bezierCurveTo(w * .97, l * .62, w * .55, l * 1.03, 0, l * 1.03); ctx.bezierCurveTo(-w * .55, l * 1.03, -w * .96, l * .6, -w, iy * open) }
    ctx.save(); outline(); ctx.clip()
    ctx.fillStyle = '#fffdfb'; ctx.fillRect(-w * 1.3, -h, w * 2.6, h * 2)
    const ix = -w * .03, iw = w * (ex === 'surprised' ? .62 : .78), ih = h * (ex === 'surprised' ? .4 : .5), c = f.eyeColor
    ctx.beginPath(); ctx.ellipse(ix, 0, iw, ih, 0, 0, 7); let g = ctx.createLinearGradient(0, ih, 0, -ih); g.addColorStop(0, shade(c, -.62)); g.addColorStop(.42, shade(c, -.2)); g.addColorStop(.72, c); g.addColorStop(1, shade(c, .5)); ctx.fillStyle = g; ctx.fill(); ctx.lineWidth = .0022; ctx.strokeStyle = shade(c, -.7); ctx.stroke()
    ctx.beginPath(); ctx.ellipse(ix, ih * .06, iw * .43, ih * .44, 0, 0, 7); ctx.fillStyle = shade(c, -.84); ctx.fill()
    g = ctx.createRadialGradient(ix, -ih * .72, 0, ix, -ih * .72, iw * .8); g.addColorStop(0, alpha('#fff3d6', .55)); g.addColorStop(1, alpha('#fff3d6', 0)); ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(ix, 0, iw * .94, ih * .94, 0, 0, 7); ctx.fill()
    ctx.lineWidth = h * .13; ctx.strokeStyle = 'rgba(96,52,60,.2)'; ctx.beginPath(); upper(-h * .03); ctx.stroke() // lid shadow
    ctx.scale(s, 1); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.ellipse(-iw * .34 + ix * s, ih * .42, iw * .27, ih * .23, .2, 0, 7); ctx.fill(); ctx.beginPath(); ctx.ellipse(iw * .38 + ix * s, -ih * .42, iw * .12, ih * .1, 0, 0, 7); ctx.fill()
    ctx.restore()
    // lids
    const th = lerp(.0026, .0046, f.lashes); ctx.fillStyle = dark; ctx.beginPath(); ctx.moveTo(-w * 1.02, iy * open - .0006); ctx.bezierCurveTo(-w * (1 - q * .6), t * 1.12 + th * .5, -w * .25, t * 1.3 + th, w * .1, t * 1.27 + th); ctx.bezierCurveTo(w * .62, t * 1.2 + th, w * 1.02, t * .8 + th, w * lerp(1.06, 1.2, f.lashes), oy * open + lerp(0, .004, f.lashes)); ctx.quadraticCurveTo(w * 1.05, oy * open - .0005, w * 1.0, oy * open - .003); ctx.bezierCurveTo(w * .96, t * .72, w * .58, t * 1.13, w * .1, t * 1.2); ctx.bezierCurveTo(-w * .25, t * 1.22, -w * (.97 - q * .6), t * 1.02, -w * 1.02, iy * open - .0006); ctx.fill()
    if (f.lashes > .45) { const k = (f.lashes - .45) / .55; ctx.beginPath(); ctx.moveTo(w * .8, t * 1.02); ctx.quadraticCurveTo(w * 1.02, t * 1.02, w * (1.16 + .12 * k), t * (1.08 + .12 * k)); ctx.quadraticCurveTo(w * 1.08, t * .86, w * .96, t * .74); ctx.fill() }
    ctx.strokeStyle = shade(skin, -.6); ctx.lineWidth = .0016; ctx.beginPath(); ctx.moveTo(w * .84, l * .55); ctx.bezierCurveTo(w * .66, l * .93, w * .3, l * 1.04, -w * .3, l * 1.0); ctx.stroke()
    if (open > .6) { ctx.strokeStyle = alpha('#a85f4d', .55); ctx.lineWidth = .0013; ctx.beginPath(); ctx.moveTo(-w * .62, t * 1.22 + th + .0035); ctx.quadraticCurveTo(w * .15, t * 1.42 + th + .005, w * .92, t * 1.0 + th + .003); ctx.stroke() }
    ctx.restore()
  }
  // brows
  const by = Math.min(.862, ecy + eh * .5 * Math.max(.9, E.o) + .0195 + E.r), bt = lerp(.0018, .0058, f.browThickness), tilt = lerp(-.3, .3, f.browAngle) + E.b
  for (const s of [-1, 1]) { ctx.save(); ctx.translate(X(s * (ecx - .001)), Y(by)); ctx.scale(s * S, -S); ctx.rotate(tilt); ctx.fillStyle = shade(f.browColor, -.18); const w = ew * .56; ctx.beginPath(); ctx.moveTo(-w, -bt * .5); ctx.quadraticCurveTo(-w * 1.04, bt * .6, -w * .86, bt * .75); ctx.quadraticCurveTo(w * .1, .0065 + bt, w * 1.02, -.001); ctx.quadraticCurveTo(w * .1, .0062 - bt * .2, -w, -bt * .5); ctx.fill(); ctx.restore() }
  // mouth
  ctx.save(); ctx.translate(X(0), Y(my)); ctx.scale(S, -S); ctx.strokeStyle = shade(f.lipColor, -.45); ctx.lineWidth = .0021
  const openMouth = (w: number, u: number, d: number) => { ctx.beginPath(); ctx.moveTo(-w, u); ctx.quadraticCurveTo(0, u - .0015, w, u); ctx.bezierCurveTo(w * .85, -d, -w * .85, -d, -w, u); ctx.fillStyle = '#8c2f36'; ctx.fill(); ctx.save(); ctx.clip(); ctx.fillStyle = '#ef8d86'; ctx.beginPath(); ctx.ellipse(0, -d * .95, w * .7, d * .62, 0, 0, 7); ctx.fill(); ctx.restore(); ctx.stroke() }
  if (ex === 'happy') openMouth(mw * 1.05, .003, .0125)
  else if (ex === 'surprised') { ctx.beginPath(); ctx.ellipse(0, -.002, mw * .42, .0072, 0, 0, 7); ctx.fillStyle = '#8c2f36'; ctx.fill(); ctx.stroke() }
  else if (ex === 'angry') { ctx.beginPath(); ctx.moveTo(-mw * .8, -.002); ctx.quadraticCurveTo(0, .0032, mw * .8, -.002); ctx.stroke() }
  else if (ex === 'sad') { ctx.beginPath(); ctx.moveTo(-mw * .7, -.0024); ctx.quadraticCurveTo(0, .0024, mw * .7, -.0024); ctx.stroke() }
  else { const k = ex === 'smile' ? .0042 : .0022; ctx.beginPath(); ctx.moveTo(-mw, k * .8); ctx.quadraticCurveTo(0, -k * 1.1, mw, k * .8); ctx.stroke() }
  ctx.fillStyle = alpha(f.lipColor.startsWith('#') ? f.lipColor : '#c4605a', .4); ctx.beginPath(); ctx.ellipse(0, -.0075 - (ex === 'happy' ? .006 : 0), mw * .32, .0011, 0, 0, 7); ctx.fill(); ctx.restore(); void line; void clamp
}
