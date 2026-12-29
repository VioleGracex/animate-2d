// A drawing -> settings. What the picture shows is marked "seen"; everything it cannot show is marked "guessed".
import { newDoc, PROPORTIONS, type Doc, type Evidence } from '../core/doc'
export interface Reading { patch: { hair: Partial<Doc['hair']>; face: Partial<Doc['face']>; outfit: Partial<Doc['outfit']>; colors: Record<string, string>; preset?: string }; evidence: Record<string, { state: Evidence; note: string }>; source: string }
export interface Pic { name: string; view: string; data: string }
type RGB = [number, number, number]
const hex = (c: RGB) => '#' + c.map(v => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('')
const hsv = ([r, g, b]: RGB) => { const M = Math.max(r, g, b), m = Math.min(r, g, b), d = M - m; let h = 0; if (d) h = M === r ? ((g - b) / d + 6) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4; return [h * 60, M ? d / M : 0, M / 255] }
async function pixels(src: string) { const i = new Image(); i.src = src; await i.decode().catch(() => { throw new Error('The picture could not be opened.') }); const k = Math.min(1, 420 / Math.max(i.width, i.height)), w = Math.max(1, Math.round(i.width * k)), h = Math.max(1, Math.round(i.height * k)), c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d')!; g.drawImage(i, 0, 0, w, h); return { w, h, d: g.getImageData(0, 0, w, h).data } }
/** the figure: everything the background cannot reach from the border */
export function figure(d: Uint8ClampedArray, w: number, h: number) {
  const mask = new Uint8Array(w * h).fill(1), q: number[] = [], near = (a: number, b: number) => { if (d[a * 4 + 3] < 40) return true; return Math.abs(d[a * 4] - d[b * 4]) + Math.abs(d[a * 4 + 1] - d[b * 4 + 1]) + Math.abs(d[a * 4 + 2] - d[b * 4 + 2]) < 26 }
  const go = (i: number) => { if (mask[i]) { mask[i] = 0; q.push(i) } }; for (let x = 0; x < w; x++) { go(x); go((h - 1) * w + x) } for (let y = 0; y < h; y++) { go(y * w); go(y * w + w - 1) }
  while (q.length) { const i = q.pop()!, x = i % w, y = (i / w) | 0; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + a, Y = y + b; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; const j = Y * w + X; if (mask[j] && near(j, i)) go(j) } }
  let x0 = w, x1 = 0, y0 = h, y1 = 0, n = 0; for (let i = 0; i < mask.length; i++) if (mask[i]) { const x = i % w, y = (i / w) | 0; n++; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y }
  return { mask, x0, x1, y0, y1, n }
}
export function groups(px: RGB[], k = 5): { c: RGB; n: number }[] {
  if (!px.length) return []; const step = Math.max(1, Math.floor(px.length / 4000)), s = px.filter((_, i) => i % step === 0); const cs: RGB[] = [s[0]]; while (cs.length < Math.min(k, s.length)) { let b = s[0], m = -1; for (const p of s) { const d = Math.min(...cs.map(c => (c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2 + (c[2] - p[2]) ** 2)); if (d > m) { m = d; b = p } } cs.push([...b]) }
  let n: number[] = []; for (let it = 0; it < 8; it++) { const a = cs.map(() => [0, 0, 0, 0]); for (const p of s) { let b = 0, m = 1e9; cs.forEach((c, i) => { const d = (c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2 + (c[2] - p[2]) ** 2; if (d < m) { m = d; b = i } }); a[b][0] += p[0]; a[b][1] += p[1]; a[b][2] += p[2]; a[b][3]++ } n = a.map(q => q[3]); a.forEach((q, i) => { if (q[3]) cs[i] = [q[0] / q[3], q[1] / q[3], q[2] / q[3]] }) }
  return cs.map((c, i) => ({ c, n: n[i] })).filter(o => o.n).sort((a, b) => b.n - a.n)
}
const isSkin = (c: RGB) => { const [h, s, v] = hsv(c); return (h < 42 || h > 345) && s > .06 && s < .62 && v > .35 && c[0] > c[2] + 8 }
const far = (a: RGB, b: RGB) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])

export async function readColours(pic: Pic): Promise<Reading> {
  const { w, h, d } = await pixels(pic.data), f = figure(d, w, h), H = f.y1 - f.y0, W = f.x1 - f.x0, ev: Reading['evidence'] = {}
  if (f.n < 400 || H < 60) throw new Error('No figure was found. Use a picture with one character on a plain or see-through background.')
  const full = f.n / (w * h) < .9
  if (!full) throw new Error('The character could not be told apart from the background. Use a plain or see-through background.')
  const zone = (a: number, b: number, side = .5) => { const o: RGB[] = [], cx = (f.x0 + f.x1) / 2; for (let y = Math.floor(f.y0 + H * a); y < f.y0 + H * b; y++) for (let x = Math.floor(cx - W * side); x < cx + W * side; x++) { const i = y * w + x; if (y >= 0 && y < h && x >= 0 && x < w && f.mask[i]) o.push([d[i * 4], d[i * 4 + 1], d[i * 4 + 2]]) } return o }
  const lit = (p: RGB[]) => p.filter(c => { const v = hsv(c)[2]; return v > .16 }), colors: Record<string, string> = {}, set = (k: string, c: RGB | undefined, note: string) => { if (c) { colors[k] = hex(c); ev[k] = { state: 'seen', note } } }
  // how tall in heads: neck = narrowest row under the widest head row
  const wid = Array.from({ length: H }, (_, y) => { let a = 0; for (let x = f.x0; x <= f.x1; x++) a += f.mask[(f.y0 + y) * w + x]; return a }); let hw = 0, hy = 0; for (let y = 0; y < H * .42; y++) if (wid[y] > hw) { hw = wid[y]; hy = y } let ny = 0, nw = 1e9; for (let y = hy; y < H * .62; y++) if (wid[y] < nw * .97) { nw = wid[y]; ny = y }
  const heads = Math.min(8, Math.max(1.6, 1 / (ny / H))), preset = Object.entries(PROPORTIONS).sort((a, b) => Math.abs(a[1].t.heads - heads) - Math.abs(b[1].t.heads - heads))[0][0], n = ny / H
  ev.proportions = { state: 'seen', note: `about ${heads.toFixed(1)} heads tall, measured at the neck` }
  const hair = groups(lit(zone(0, n * .3)), 4); set('hair', hair[0]?.c, 'main colour of the top of the head')
  const hc = hair[0]?.c ?? [120, 90, 60] as RGB, dark = hair.filter(o => hsv(o.c)[2] < hsv(hc)[2] - .06)[0], light = hair.filter(o => hsv(o.c)[2] > hsv(hc)[2] + .06)[0]; if (dark) colors.hairTip = hex(dark.c); if (light) colors.hairLight = hex(light.c)
  const face = lit(zone(n * .45, n * .98, .3)), sk = groups(face.filter(c => isSkin(c) && far(c, hc) > 40), 3).sort((a, b) => hsv(b.c)[2] * b.n - hsv(a.c)[2] * a.n)[0]; set('skin', sk?.c, 'brightest skin area of the face')
  const eyes = groups(face.filter(c => { const [q, s, v] = hsv(c); void q; return s > .32 && v > .22 && v < .92 && far(c, sk?.c ?? [255, 220, 200]) > 75 && far(c, hc) > 45 }), 3)[0]; if (eyes && eyes.n > 3) set('eyes', eyes.c, 'strong small colour in the middle of the face')
  const rest = 1 - n, cloth = (a: number, b: number, side: number, skip: RGB[]) => groups(lit(zone(n + rest * a, n + rest * b, side)).filter(c => !(sk && far(c, sk.c) < 38) && skip.every(q => far(q, c) > 40)), 4)
  const upper = cloth(.08, .4, .3, []); set('outer', upper[0]?.c, 'largest colour on the upper body'); if (upper[1]) set('top', upper[1].c, 'second colour on the upper body')
  const lower = cloth(.48, .66, .28, []); set('bottom', lower[0]?.c, 'largest colour round the hips'); const legs = cloth(.74, .9, .28, []); if (legs[0] && legs[0].n > 20) set('socks', legs[0].c, 'colour of the lower legs'); set('shoes', cloth(.93, 1, .4, [])[0]?.c, 'colour of the feet')
  const patch: Reading['patch'] = { hair: {}, face: {}, outfit: {}, colors, preset }; const bare = !legs[0] || legs[0].n <= 20; patch.outfit.socks = bare ? 'none' : 'tights'; ev.legs = { state: 'seen', note: bare ? 'skin colour on the lower legs' : 'coloured lower legs' }
  for (const k of ['hairstyle', 'clothes style', 'eye shape']) ev[k] = { state: 'guessed', note: 'colour reading cannot tell shapes; kept as they were' }
  ev['back view'] = { state: 'guessed', note: 'not in the picture' }
  return { patch, evidence: ev, source: 'Colours read in the browser' }
}

const CHOICES = { bangs: ['none', 'straight', 'soft', 'swept', 'parted', 'spiky'], back: ['bald', 'buzz', 'short', 'bob', 'medium', 'long'], tail: ['none', 'ponytail', 'twin', 'bun', 'braid', 'twinBraid', 'sideBraid'], accessory: ['none', 'ribbon', 'headband', 'clip', 'flower'], eyeShape: ['round', 'almond', 'gentle', 'sharp'], facialHair: ['none', 'stubble', 'moustache', 'goatee', 'beard'], top: ['none', 'tshirt', 'shirt', 'sweater', 'hoodie', 'dress'], outer: ['none', 'jacket', 'blazer', 'coat', 'vest'], bottom: ['none', 'skirt', 'pants', 'shorts'], socks: ['none', 'ankle', 'knee', 'thigh', 'tights'], shoes: ['none', 'loafer', 'sneaker', 'boots'], neckwear: ['none', 'bow', 'tie', 'scarf'], hat: ['none', 'cap', 'beanie', 'sunhat'], glasses: ['none', 'round', 'square'] } as const
const NUM = { hair: ['length', 'volume', 'bangLength', 'sideLength', 'wave', 'curl'], face: ['eyeSize', 'jaw', 'cheeks', 'browThickness', 'lashes', 'blush', 'wrinkles', 'freckles'], outfit: ['topSleeve', 'outerSleeve', 'bottomLength', 'flare'] } as const
const COLS = ['skin', 'hair', 'hairTip', 'hairLight', 'eyes', 'top', 'outer', 'bottom', 'socks', 'shoes', 'neckwear', 'hat', 'gloves', 'accessory']
export const question = (views: string[]) => `Look at the attached picture(s) of ONE character (views: ${views.join(', ')}). Describe the character for a chibi character editor. Answer with ONE JSON object only, no other text. Keys:
${Object.entries(CHOICES).map(([k, v]) => `"${k}": one of ${v.join('|')}`).join('\n')}
"gloves": true or false
${Object.values(NUM).flat().map(k => `"${k}"`).join(', ')}: each a number 0 to 1 (0 = least, 1 = most; for sleeves 0 = short, 1 = to the wrist; for bottomLength 0 = very short, 1 = to the ankle; for length 0 = shortest of its style)
"colors": object with ${COLS.map(c => `"${c}"`).join(', ')}, each "#rrggbb" of the lit surface, or null when absent
"seen": array of the keys above that are clearly visible in the picture(s). Leave out every key you had to guess, for example things only the back would show.`
/** check an answer against the allowed values; anything else is dropped, never trusted */
export function parseAnswer(text: string): Reading {
  const a = text.indexOf('{'), b = text.lastIndexOf('}'); if (a < 0 || b < a) throw new Error('The answer had no usable description in it. Try again.')
  let j: Record<string, unknown>; try { j = JSON.parse(text.slice(a, b + 1).replace(/[“”]/g, '"').replace(/,\s*([}\]])/g, '$1')) } catch { throw new Error('The answer was cut off or damaged. Try again.') }
  const seen = new Set(Array.isArray(j.seen) ? j.seen.map(String) : []), patch: Reading['patch'] = { hair: {}, face: {}, outfit: {}, colors: {} }, ev: Reading['evidence'] = {}, home = (k: string) => k in newDoc().hair ? patch.hair : k in newDoc().face ? patch.face : patch.outfit
  const note = (k: string) => { ev[k] = seen.has(k) ? { state: 'seen', note: 'visible in the picture' } : { state: 'guessed', note: 'not clearly visible; a likely choice' } }
  for (const [k, v] of Object.entries(CHOICES)) if (typeof j[k] === 'string' && (v as readonly string[]).includes(j[k] as string)) { (home(k) as Record<string, unknown>)[k] = j[k]; note(k) }
  for (const k of Object.values(NUM).flat()) if (typeof j[k] === 'number' && Number.isFinite(j[k])) (home(k) as Record<string, unknown>)[k] = Math.min(1, Math.max(0, j[k] as number))
  if (typeof j.gloves === 'boolean') { patch.outfit.gloves = j.gloves; note('gloves') }
  const c = (j.colors ?? {}) as Record<string, unknown>; for (const k of COLS) if (typeof c[k] === 'string' && /^#[0-9a-f]{6}$/i.test(c[k] as string)) patch.colors[k] = (c[k] as string).toLowerCase()
  if (!Object.keys(ev).length) throw new Error('The answer did not describe a character. Try again or use a clearer picture.')
  return { patch, evidence: ev, source: 'Shapes read by Gemini through MythicFrame' }
}
export async function bridgeReady(): Promise<{ ok: boolean; slots: number[]; why?: string }> { try { const r = await fetch('/bridge/api/bei/status', { signal: AbortSignal.timeout(4000) }); if (!r.ok) throw 0; const s = await r.json(), slots = [...new Set((s.tabs ?? []).filter((t: { target?: string; accountSlot?: number; limitedUntil?: number }) => (t.target ?? 'gemini') === 'gemini' && t.accountSlot && t.accountSlot > 0 && t.accountSlot < 6 && !(t.limitedUntil && t.limitedUntil > Date.now())).map((t: { accountSlot: number }) => t.accountSlot))].sort() as number[]; return slots.length ? { ok: true, slots } : { ok: false, slots, why: 'MythicFrame runs, but no Gemini tab is free.' } } catch { return { ok: false, slots: [], why: 'MythicFrame is not running on this computer.' } } }
export async function readShapes(pics: Pic[], slot: number): Promise<Reading> {
  const r = await fetch('/bridge/api/bei/text', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: question(pics.map(p => p.view)), target: 'gemini', accountSlot: slot, timeoutSeconds: 120, images: pics.map(p => p.data) }), signal: AbortSignal.timeout(130000) }), j = await r.json().catch(() => ({})); if (!r.ok || !j.text) throw new Error('Gemini gave no answer: ' + String(j.message ?? j.error ?? r.status).replace(/\S+@\S+/g, '(account)').slice(0, 160)); return parseAnswer(j.text)
}
/** merge a reading into the document; colours land on the matching material */
export function applyReading(d: Doc, r: Reading): Doc {
  const c = r.patch.colors, mats = { ...d.mats }; for (const k of ['skin', 'top', 'outer', 'bottom', 'socks', 'shoes', 'neckwear', 'hat', 'gloves', 'accessory']) if (c[k] && mats[k]) mats[k] = { ...mats[k], color: c[k] }
  const hair = { ...d.hair, ...r.patch.hair }; if (c.hair) { hair.color = c.hair; hair.tipColor = c.hairTip ?? hair.tipColor; hair.highlight = c.hairLight ?? hair.highlight; if (!c.hairTip) hair.tipAmount = Math.min(hair.tipAmount, .1); if (!c.hairLight) hair.highlightAmount = Math.min(hair.highlightAmount, .1) }
  const face = { ...d.face, ...r.patch.face }; if (c.eyes) face.eyeColor = c.eyes; if (c.hair) face.browColor = c.hairTip ?? c.hair
  return { ...d, source: { kind: 'studio' }, mats, hair, face, outfit: { ...d.outfit, ...r.patch.outfit }, reference: { ...d.reference, evidence: { ...d.reference.evidence, ...r.evidence }, source: r.source } }
}
