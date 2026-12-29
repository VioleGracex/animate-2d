// Every garment is its own closed geometry, grown from the body's fields so it fits and bends with the same weights.
import { capsule, clamp, ellipsoid, gradient, lerp, pushOut, smax, smin, smooth, type Field, type V3 } from '../core/sdf'
import type { Outfit } from '../core/doc'
import { ANKLE, arm, armS, footField, HEAD_C, HEAD_ONLY, HIP, KNEE, leg, skirtWeights, torso, weights, WRIST, ARM_DIR, SHOULDER, hand, type W } from './shape'
import { fromField, grid, merge, outward, part, thicken, type PartData, type WeightFn } from './mesh'
import type { RawMesh } from '../core/sdf'
type P = [number, number, number]
const ARM_LEN = .178
const handOnly = (b: string) => /Hand|LowerArm/.test(b), noLeg = (b: string) => !/Leg|Foot|Hand/.test(b), noArm = (b: string) => !/Arm|Hand|chest|neck/.test(b)
const mix = (a: W, b: W, t: number): W => { if (t <= 0) return a; if (t >= 1) return b; const m = new Map<string, number>(); for (const [k, v] of a) m.set(k, v * (1 - t)); for (const [k, v] of b) m.set(k, (m.get(k) ?? 0) + v * t); return [...m].sort((x, y) => y[1] - x[1]).slice(0, 4) }
const topW: WeightFn = (x, y, z) => { const w = weights(x, y, z, noLeg); return y < .47 && arm(x, y, z) > .03 ? mix(w, skirtWeights(x, y, z), smooth(.47, .42, y)) : w }
const legW: WeightFn = (x, y, z) => weights(x, y, z, noArm)
const cone = (x: number, y: number, z: number, y0: number, rx: number, rz: number, fl: number) => { const g = Math.max(0, y0 - y) * fl, a = rx + g, b = rz + g; return (Math.sqrt(x * x / a / a + z * z / b / b) - 1) * Math.min(a, b) }

interface TopCfg { off: number; hem: number; sleeve: number; neck: number; dip: number; box: number; loose: number; cuff?: number; band?: number; gap?: (y: number) => number; flare?: number }
function topField(c: TopCfg): Field {
  return (x, y, z) => {
    let t = smin(torso(x, y, z), ellipsoid(x, y, z, 0, .5, -.002, .062 + c.box, .19, .044 + c.box * .8), .03) - c.off
    if (c.flare !== undefined && y < .45) t = smin(t, cone(x, y, z, .45, .076 + c.off, .058 + c.off, c.flare), .02)
    if (c.band) t -= c.band * smooth(c.hem + .028, c.hem + .017, y)
    const s = armS(x, y)
    if (c.sleeve > 0) { let a = arm(x, y, z) - c.off - c.loose * clamp(s / ARM_LEN); if (c.cuff) a -= c.cuff * smooth(c.sleeve - .032, c.sleeve - .021, s); t = smin(t, smax(a, s - c.sleeve, .004), .018) }
    else t = Math.max(t, Math.abs(x) - .066 - c.off * .4)
    if (c.gap && z > 0) { const w = c.gap(y); if (w > 0) t = smax(t, w - Math.abs(x), .005) }
    t = smax(t, c.hem - y, .005)
    if (c.flare !== undefined) t = Math.max(t, -Math.max(t + .0125, y - .4)) // long coats are hollow below
    return smax(t, y - (c.neck - z * c.dip), .004)
  }
}
/** the garment without its openings: a calm surface to lay collars, lapels and bows on */
const calm = (c: TopCfg): Field => (x, y, z) => smin(smin(torso(x, y, z), ellipsoid(x, y, z, 0, .5, -.002, .062 + c.box, .19, .044 + c.box * .8), .03), arm(x, y, z), .03) - c.off
/** collar: stands up round the neck, folds and lies on the garment */
function collar(f: Field, gap: number, top: number, fall: number, point: number, rTop = .0415, thick = .0035): RawMesh {
  const rows: P[][] = [], C = 40
  for (let i = 0; i < 9; i++) { const v = i / 8, row: P[] = []
    for (let j = 0; j <= C; j++) { const a = lerp(gap, Math.PI * 2 - gap, j / C), front = Math.pow(Math.max(0, Math.cos(a)), 2), stand = Math.min(1, v / .3), out = clamp((v - .3) / .7)
      const r = lerp(rTop - .001, rTop + .004, stand) + out * (fall * .62 + front * point * .35), y = top - (1 - stand) * .008 - out * (fall + front * point) - front * .012
      let p: P = [Math.sin(a) * r, y, Math.cos(a) * r * .93 - .004]
      if (v > .1) p = pushOut(f, p, .0015 + thick + (1 - out) * .003)
      row.push(p) }
    rows.push(row) }
  return thicken(rows.map(r => r.slice().reverse()), -thick)
}
/** small rounded solid laid on a surface */
function blob(f: Field, x: number, y: number, sx: number, sy: number, sz: number, rot = 0, lift = 0, dx = 0, dy = 0): RawMesh {
  const p = pushOut(f, [x, y, .02], .001 + lift), n = gradient(f, ...p), up: P = [0, 1, 0]
  let ax: P = [up[1] * n[2] - up[2] * n[1], up[2] * n[0] - up[0] * n[2], up[0] * n[1] - up[1] * n[0]]; const l = Math.hypot(...ax) || 1; ax = [ax[0] / l, ax[1] / l, ax[2] / l]
  const ay: P = [n[1] * ax[2] - n[2] * ax[1], n[2] * ax[0] - n[0] * ax[2], n[0] * ax[1] - n[1] * ax[0]], rows: P[][] = [], c = Math.cos(rot), s = Math.sin(rot)
  for (let i = 0; i <= 10; i++) { const t = i / 10 * Math.PI, r: P[] = []; for (let j = 0; j < 18; j++) { const a = j / 18 * Math.PI * 2; let u = Math.sin(t) * Math.cos(a) * sx + dx, v = Math.sin(t) * Math.sin(a) * sy + dy; const w = Math.cos(t) * sz;[u, v] = [u * c - v * s, u * s + v * c]; r.push([p[0] + ax[0] * u + ay[0] * v + n[0] * w, p[1] + ax[1] * u + ay[1] * v + n[1] * w, p[2] + ax[2] * u + ay[2] * v + n[2] * w]) } rows.push(r) }
  return outward(grid(rows, true))
}
const union = (...f: Field[]): Field => (x, y, z) => { let m = 1e9; for (const g of f) m = Math.min(m, g(x, y, z)); return m }

export function buildClothes(o: Outfit, cell: number, hairR: number): PartData[] {
  const out: PartData[] = [], lo: V3 = [-.27, .36, -.13], hi: V3 = [.27, .7, .13]
  const under: Field[] = [torso, arm]
  const add = (slot: string, name: string, m: RawMesh, w: WeightFn, ax: 'y' | 'arm' | 'leg' = 'y', e = {}) => { if (m.pos.length) out.push(part(slot, name, m, w, ax, e)) }
  // ---- trousers, shorts, base layer ----
  const pantLike = (off: number, hem: number, loose: number, slot: string, name: string, waist = .462) => {
    const f: Field = (x, y, z) => { const ax = Math.abs(x), g = loose * smooth(.36, .1, y); let l = smin(leg(x, y, z), capsule(ax, y, z, HIP, [ANKLE[0], .06, -.002], .044, .03), .02) - off - g; l = smax(l, .0085 - ax, .004); const t = smin(torso(x, y, z), ellipsoid(x, y, z, 0, .4, -.002, .078, .05, .06), .02) - off; return smax(smax(smin(l, y > .33 ? t : 1, .02), hem - y, .004), y - waist, .003) }
    out.push(fromField(slot, name, f, [-.12, hem - .02, -.1], [.12, .49, .1], cell, legW, 'leg')); under.push(f); return f
  }
  if (o.bottom === 'pants') pantLike(.0095, lerp(.17, .034, clamp((o.bottomLength - .5) * 2)), o.flare * .022, 'bottom', 'Trousers')
  if (o.bottom === 'shorts') pantLike(.0125, lerp(.33, .2, o.bottomLength), .004 + o.flare * .02, 'bottom', 'Shorts')
  if (o.bottom === 'none' || o.bottom === 'skirt') pantLike(.0045, .325, 0, o.bottom === 'skirt' || o.top === 'dress' ? (o.top === 'dress' ? 'top' : 'bottom') : 'bottom', 'Base shorts')
  // ---- legs ----
  if (o.socks !== 'none') { const top = { ankle: .085, knee: .2, thigh: .3, tights: .45 }[o.socks]; const f: Field = (x, y, z) => { let l = smin(leg(x, y, z), footField(x, y, z), .012) - .0028; if (o.socks !== 'tights' && y > top - .014) l -= .0018; if (o.socks === 'tights' && y > .34) l = smin(l, torso(x, y, z) - .002, .012); return smax(l, y - top, .003) }; out.push(fromField('socks', 'Socks', f, [-.11, -.01, -.08], [.11, top + .02, .1], cell * .92, legW, 'leg')) }
  if (o.shoes !== 'none') {
    const boot = o.shoes === 'boots', sn = o.shoes === 'sneaker', e = boot ? .0085 : sn ? .0085 : .0065, topY = boot ? .135 : sn ? .058 : .047
    const base: Field = (x, y, z) => { let d = footField(x, y, z) - e; if (boot || sn) d = smin(d, leg(x, y, z) - (boot ? .0085 : .006), .02); return d }
    const up: Field = (x, y, z) => { let d = smax(base(x, y, z), y - topY - (sn ? -z * .25 : boot ? 0 : -z * .32), .004); if (boot && y > topY - .016) d = Math.max(d - .0028, y - topY); return smax(d, .010 - y, .003) }
    const heel = o.shoes === 'loafer' || boot
    const sole: Field = (x, y, z) => { const ax = Math.abs(x); let d = smin(ellipsoid(ax, .02, z, .046, .02, .026, .029 + e, .03, .044 + e), ellipsoid(ax, .02, z, .045, .02, -.014, .023 + e, .03, .022 + e), .02); d = smax(d, y - (sn ? .0165 : .0125), .003); d = smax(d, -y, .002); return heel ? Math.max(d, -Math.max(y - .0045, .0 - z, z - .03) - 0) : d }
    out.push(fromField('shoes', 'Shoes', up, [-.1, 0, -.07], [.1, topY + .05, .1], .0042, legW, 'leg')); out.push(fromField('soles', 'Soles', sole, [-.1, -.012, -.07], [.1, .03, .1], .0042, () => [], 'leg'))
    const s = out[out.length - 1]; s.weights = s.weights.map((_, i) => [[s.pos[i * 3] >= 0 ? 'leftFoot' : 'rightFoot', 1]])
    if (o.shoes === 'loafer') { const strap: Field = (x, y, z) => Math.max(base(x, y, z) - .0022, Math.abs(z - .03 + (y - .03) * .5) - .0065, .013 - y); out.push(fromField('shoes', 'Shoe strap', strap, [-.1, 0, -.02], [.1, .07, .08], .0038, legW, 'leg')) }
  }
  // ---- skirts: pleated sheet with thickness ----
  const outerHem = { none: 1, jacket: 1, vest: 1, blazer: .392, coat: .235 }[o.outer]
  const skirt = (slot: string, y0: number, hem: number, fl: number, pleat: number) => {
    const rows: P[][] = [], C = 144, R = 12, n = 24, inner = union(...under)
    for (let i = 0; i <= R; i++) { const v = i / R, y = lerp(y0, hem, v), row: P[] = []; for (let j = 0; j <= C; j++) { const a = -j / C * Math.PI * 2 + Math.PI, saw = Math.abs(((j / C * n) % 1) * 2 - 1), free = Math.min(1, Math.max(0, (Math.min(y0, outerHem + .004) - y) / (Math.min(y0, outerHem + .004) - hem + .0001))), g = outerHem < y0 ? free * fl * .75 : Math.pow(v, .8) * fl, r = 1 + (saw - .5) * pleat * smooth(.03, .5, free) / .1; let p: P = [Math.sin(a) * (.0745 + g) * r, y - (saw - .5) * .002 * v, Math.cos(a) * (.058 + g) * r]; p = pushOut(inner, p, .005); row.push(p) } rows.push(row) }
    add(slot, 'Skirt', thicken(rows.map(r => r.slice().reverse()), .004), skirtWeights)
  }
  if (o.bottom === 'skirt') { skirt('bottom', .458, lerp(.37, .1, o.bottomLength), lerp(.022, .085, o.flare), .017); const band: Field = (x, y, z) => smax(smin(torso(x, y, z), ellipsoid(x, y, z, 0, .45, -.002, .07, .1, .054), .02) - .0125, Math.abs(y - .455) - .0085, .003); out.push(fromField('bottom', 'Waistband', band, [-.12, .43, -.1], [.12, .48, .1], .0045, topW)); under.push(band) }
  // ---- top ----
  const T: Record<string, TopCfg> = {
    none: { off: .004, hem: .4, sleeve: 0, neck: .63, dip: .45, box: 0, loose: 0 },
    tshirt: { off: .0105, hem: .425, sleeve: lerp(.035, ARM_LEN - .004, o.topSleeve), neck: .652, dip: .32, box: .012, loose: .009 },
    shirt: { off: .007, hem: .43, sleeve: lerp(.035, ARM_LEN - .002, o.topSleeve), neck: .664, dip: .3, box: .008, loose: .006, cuff: .002 },
    sweater: { off: .0125, hem: .415, sleeve: lerp(.05, ARM_LEN + .002, o.topSleeve), neck: .668, dip: .12, box: .014, loose: .007, cuff: .0025, band: .0025 },
    hoodie: { off: .0155, hem: .4, sleeve: lerp(.05, ARM_LEN + .004, o.topSleeve), neck: .662, dip: .2, box: .016, loose: .008, cuff: .003, band: .003 },
    dress: { off: .0075, hem: .44, sleeve: lerp(0, ARM_LEN, o.topSleeve), neck: .645, dip: .35, box: .003, loose: .011 },
  }
  const tc = T[o.top], tf = topField(tc), tCalm = calm(tc); let surf: Field = tCalm
  out.push(fromField('top', 'Top', tf, lo, hi, cell, topW)); under.push(tf)
  if (o.top === 'dress') { skirt('top', .462, lerp(.37, .1, o.bottomLength), lerp(.03, .1, o.flare), .0035); const s: Field = (x, y, z) => smax(smin(torso(x, y, z), ellipsoid(x, y, z, 0, .45, -.002, .066, .1, .052), .02) - .0135, Math.abs(y - .462) - .009, .003); out.push(fromField('top', 'Sash', s, [-.12, .44, -.1], [.12, .485, .1], .0045, topW)) }
  if (o.top === 'shirt') add('top', 'Collar', collar(tCalm, .2, .672, .022, .012), topW)
  if (o.top === 'tshirt' || o.top === 'dress') { const rib: Field = (x, y, z) => { const e = y - (tc.neck - z * tc.dip); return smax(Math.max(tf(x, y - .004, z) - .0022, Math.abs(e + .001) - .0045), -(torso(x, y, z) - .001), .002) }; out.push(fromField('top', 'Neck rib', rib, [-.08, .6, -.08], [.08, .69, .09], .0038, topW)) }
  if (o.top === 'hoodie') {
    const hood: Field = (x, y, z) => { const r = Math.hypot(x / 1.12, z + .012), back = smooth(.05, -.05, z), ring = Math.hypot(r - .053 - back * .006, (y - .648 + z * .25) * lerp(1.15, .82, back)) - lerp(.0135, .024, back); return smax(ring, -(capsule(x, y, z, [0, .6, -.004], [0, .74, -.006], .037, .037)), .006) }
    out.push(fromField('top', 'Hood', hood, [-.12, .59, -.12], [.12, .71, .09], cell, topW)); surf = union(tCalm, hood)
    const pocket: Field = (x, y, z) => z < 0 ? .1 : smax(tf(x, y, z) - .0045, Math.max(Math.abs(y - .456) - .028, Math.abs(x) - .045 + Math.max(0, y - .455) * .7), .004); out.push(fromField('top', 'Pocket', pocket, [-.08, .41, 0], [.08, .5, .11], .0045, topW))
  }
  if (o.top === 'shirt' || o.top === 'sweater' && 0) add('buttons', 'Shirt buttons', merge([.585, .55, .515, .48].filter(y => o.outer === 'none' || y > .46).map(y => blob(tf, 0, y, .0036, .0036, .0016))), topW)
  // ---- outer layer ----
  const full = lerp(.045, ARM_LEN - .002, o.outerSleeve)
  const O: Record<string, TopCfg> = {
    jacket: { off: .0135, hem: .43, sleeve: full, neck: .66, dip: .28, box: .012, loose: .0055, cuff: .0036, band: .0022, gap: y => lerp(.021, .031, smooth(.44, .6, y)) },
    blazer: { off: .016, hem: .392, sleeve: full, neck: .662, dip: .28, box: .012, loose: .006, gap: y => y < .49 ? .0015 + (.49 - y) * .12 : (y - .49) * .235 + .0015 },
    coat: { off: .0195, hem: .235, sleeve: full, neck: .664, dip: .25, box: .014, loose: .009, cuff: .003, flare: .17, gap: y => y < .5 ? .004 + (.5 - y) * .06 : .004 + (y - .5) * .22 },
    vest: { off: .0135, hem: .425, sleeve: 0, neck: .655, dip: .5, box: .01, loose: 0, gap: y => y < .53 ? .0012 : (y - .53) * .4 },
  }
  if (o.outer !== 'none') {
    const oc = O[o.outer], base = topField({ ...oc, sleeve: Math.max(oc.sleeve, o.top !== 'none' && oc.sleeve > 0 ? 0 : oc.sleeve) }), of: Field = (x, y, z) => base(x, y, z), oCalm = calm(oc)
    out.push(fromField('outer', 'Outer layer', of, [lo[0], oc.hem - .02, -.15], [.27, .7, .15], cell, topW)); surf = union(tCalm, oc.gap && o.neckwear === 'scarf' ? oCalm : tCalm)
    if (o.outer === 'jacket') {
      add('outer', 'Collar', collar(oCalm, .5, .668, .026, .018, .046, .0045), topW)
      const flap = (sx: number): RawMesh => { const rows: P[][] = []; for (let i = 0; i <= 5; i++) { const r: P[] = []; for (let j = 0; j <= 8; j++) { const u = j / 8 * 2 - 1, y = .568 - i / 5 * (.0145 + .004 * (1 - Math.abs(u))); r.push(pushOut(oCalm, [sx * .054 + u * .016, y, .03], .0042)) } rows.push(r) } return thicken(rows, .0025) }
      add('outer', 'Pocket flaps', merge([flap(1), flap(-1)]), topW)
      add('buttons', 'Buttons', merge([1, -1].flatMap(s => [blob(of, s * .056, .553, .0032, .0032, .0016, 0, .0032), ...[.615, .575, .535, .495, .455].map(y => blob(of, s * (O.jacket.gap!(y) + .0075), y, .0036, .0036, .0018))])), topW)
    }
    if (o.outer === 'blazer' || o.outer === 'coat') {
      const lap = (s: number): RawMesh => { const rows: P[][] = [], yb = o.outer === 'blazer' ? .492 : .505; for (let i = 0; i <= 14; i++) { const v = i / 14, y = lerp(.652, yb, v), g = oc.gap!(y), w = v < .3 ? lerp(.02, .03, v / .3) : lerp(.03, .003, (v - .3) / .7), notch = v > .24 && v < .34 ? .72 : 1, r: P[] = []; for (let j = 0; j <= 6; j++) r.push(pushOut(oCalm, [s * (g - .001 + j / 6 * w * notch), y, .05], .0035)); rows.push(s > 0 ? r : r.reverse()) } return thicken(rows, .003) }
      add('outer', 'Lapels', merge([lap(1), lap(-1)]), topW); add('outer', 'Collar', collar(oCalm, .8, .668, .024, .004, .0465, .0045), topW)
      add('buttons', 'Buttons', merge(o.outer === 'blazer' ? [blob(of, .008, .478, .005, .005, .0022)] : [.49, .445, .4].flatMap(y => [blob(of, .02, y, .0052, .0052, .0024), blob(of, -.02, y, .0052, .0052, .0024)])), topW)
    }
    if (o.outer === 'vest') add('buttons', 'Buttons', merge([.515, .485, .455].map(y => blob(of, .007, y, .0038, .0038, .0018))), topW)
  }
  // ---- neck ----
  const neckY = .634
  if (o.neckwear === 'bow') { const b = (sx: number, sy: number, sz: number, r: number, dx: number, dy: number, l = .007) => blob(surf, 0, neckY, sx, sy, sz, r, l, dx, dy); add('neckwear', 'Bow', merge([b(.0215, .0135, .0075, .2, .0215, 0), b(.0215, .0135, .0075, Math.PI - .2, .0215, 0), b(.0075, .024, .004, .32, 0, -.026, .004), b(.0075, .024, .004, -.32, 0, -.026, .004), b(.0078, .0085, .0085, 0, 0, 0, .009)]), topW) }
  if (o.neckwear === 'tie') { const rows: P[][] = []; for (let i = 0; i <= 18; i++) { const v = i / 18, y = lerp(.645, .478, v), w = v < .1 ? .0085 : v < .16 ? .0062 : v < .88 ? lerp(.0068, .0135, (v - .16) / .72) : lerp(.0135, .0008, (v - .88) / .12), r: P[] = []; for (let j = 0; j <= 4; j++) r.push(pushOut(tCalm, [(j / 4 * 2 - 1) * w, y, .04], v < .12 ? .008 : .0045)); rows.push(r) } add('neckwear', 'Tie', thicken(rows, .003), topW) }
  if (o.neckwear === 'scarf') { const s: Field = (x, y, z) => { const r = Math.hypot(x / 1.06, z), a = Math.atan2(x, z), wob = Math.sin(a * 5) * .0025; let d = Math.hypot(r - .054, (y - .655 + z * .12) * .72) - .0205 - wob; d = smin(d, smax(ellipsoid(x, y, z, .034, .56, .085, .018, .075, .0125), .5 - y, .004), .008); return d }; out.push(fromField('neckwear', 'Scarf', s, [-.12, .48, -.12], [.12, .71, .13], .0055, topW)) }
  // ---- gloves, glasses, hats ----
  if (o.gloves) { const g: Field = (x, y, z) => { const s = armS(x, y); return smax(smin(hand(x, y, z) - .0022, arm(x, y, z) - (s > ARM_LEN - .03 ? .005 : .003), .006), ARM_LEN - .028 - s, .003) }; for (const s of [1, -1]) out.push(fromField('gloves', 'Glove', (x, y, z) => s * x < 0 ? .1 : g(x, y, z), s > 0 ? [.15, .39, -.05] : [-.27, .39, -.05], s > 0 ? [.27, .52, .05] : [-.15, .52, .05], .0031, (x, y, z) => weights(x, y, z, handOnly), 'arm')) }
  if (o.glasses !== 'none') { const sq = o.glasses === 'square', ms: RawMesh[] = []; const ring = (cx: number) => { const rows: P[][] = []; for (let i = 0; i <= 48; i++) { const a = i / 48 * Math.PI * 2, k = sq ? 1 / Math.pow(Math.pow(Math.abs(Math.cos(a)), 5) + Math.pow(Math.abs(Math.sin(a)), 5), .2) : 1, R = .0335, x = cx + Math.cos(a) * R * k, y = .772 + Math.sin(a) * R * k * (sq ? .78 : 1), r: P[] = []; for (let j = 0; j < 8; j++) { const q = -j / 8 * Math.PI * 2; r.push([x + Math.cos(a) * Math.cos(q) * .0023, y + Math.sin(a) * Math.cos(q) * .0023, .1455 - Math.abs(x) * .16 + Math.sin(q) * .0023]) } rows.push(r) } ms.push(outward(grid(rows, true))) }; ring(.052); ring(-.052)
    const bar = (pts: P[], r: number) => { const f: Field = (x, y, z) => { let m = 1; for (let i = 1; i < pts.length; i++) m = Math.min(m, capsule(x, y, z, pts[i - 1], pts[i], r, r)); return m }; return f }; const p = fromField('glasses', 'Glasses frame', union(bar([[-.02, .776, .143], [0, .781, .1455], [.02, .776, .143]], .0026), bar([[.084, .778, .131], [.14, .785, .06], [.146, .785, -.03]], .0026), bar([[-.084, .778, .131], [-.14, .785, .06], [-.146, .785, -.03]], .0026)), [-.16, .765, -.045], [.16, .8, .155], .0023, HEAD_ONLY); out.push(p); add('glasses', 'Glasses', merge(ms), HEAD_ONLY) }
  if (o.hat !== 'none') {
    const m = hairR, [cx, cy, cz] = HEAD_C, rx = m, ry = m + .004, rz = m + .003
    const dome: Field = (x, y, z) => ellipsoid(x, y, z, cx, cy + .012, cz - .004, rx, ry, rz)
    let f: Field
    if (o.hat === 'cap') f = (x, y, z) => { const d = smax(dome(x, y, z), .893 - (z - cz) * -.1 - y, .004), bz = z - .135, by = y - .9 + bz * bz * .9 + x * x * 1.3, brim = smax(Math.sqrt(x * x / 1.1 + Math.max(0, bz) ** 2 * 1.15) - .112, Math.abs(by) - .0062, .004); return Math.min(d, z > .08 ? brim : 1, ellipsoid(x, y, z, 0, cy + .012 + ry, cz - .004, .01, .006, .01)) }
    else if (o.hat === 'beanie') f = (x, y, z) => { const p = y - (.89 + z * .1), band = smax(dome(x, y, z) - .009, Math.abs(p - .012) - .0185, .008); return Math.min(smax(dome(x, y, z) - .001 - Math.cos(Math.atan2(x, z) * 26) * .0011, -p, .004), band, ellipsoid(x, y, z, 0, cy + ry + .03, cz - .004, .029, .027, .029)) }
    else f = (x, y, z) => { const r = Math.hypot(x, z - cz), wave = Math.sin(Math.atan2(x, z) * 3) * .006 * smooth(.16, .27, r), by = y - (.905 - (r - .16) * .28 + wave), brim = smax(Math.abs(by) - .0065, r - .272, .005); return Math.min(smax(dome(x, y, z), .9 - y, .004), Math.max(brim, .12 - r)) }
    out.push(fromField('hat', 'Hat', f, [-.3, .84, -.3], [.3, 1.09, .3], .0068, HEAD_ONLY))
    if (o.hat === 'sunhat') out.push(fromField('accessory', 'Hat band', (x, y, z) => smax(dome(x, y, z) - .0035, Math.abs(y - .925) - .012, .003), [-.22, .9, -.22], [.22, .95, .22], .0065, HEAD_ONLY))
  }
  void KNEE; void WRIST; void ARM_DIR; void SHOULDER
  return out
}
