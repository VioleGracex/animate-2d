// Settings -> geometry. Each part is remembered by the settings it depends on, so a colour change or a hat never rebuilds the hair.
import type { Doc } from '../core/doc'
import { Color } from 'three'
import { lerp, smax, smin } from '../core/sdf'
import { orderBones, pack, type ModelData, type Packed } from '../engine/model'
import { buildClothes } from './clothes'
import { facePatch } from './face'
import { buildHair } from './hair'
import { fromField, type PartData } from './mesh'
import { arm, footField, hand, headField, headShape, headWeights, JOINTS, leg, torso, weights } from './shape'

const handOnly = (b: string) => /Hand|LowerArm/.test(b)
const memo = new Map<string, { k: string; v: PartData[] }>()
const cached = (id: string, dep: unknown, f: () => PartData[]) => { const k = JSON.stringify(dep), o = memo.get(id); if (o && o.k === k) return o.v; const v = f(); memo.set(id, { k, v }); return v }

export function buildStudio(d: Doc, draft = false): ModelData {
  const c = draft ? 1.5 : 1, h = headShape(d.face), hf = headField(h, d.face.chin), o = d.outfit
  const headDep = [draft, h, d.face.chin]
  const head = cached('head', headDep, () => [fromField('skin', 'Head', hf, [-.17, .64, -.17], [.17, .995, .16], .0052 * c, headWeights), facePatch(hf)].map(soften))
  const body = cached('body', [draft], () => {
    const f = (x: number, y: number, z: number) => smin(smin(torso(x, y, z), arm(x, y, z), .018), smin(leg(x, y, z), footField(x, y, z), .012), .02)
    const H = (s: number) => fromField('skin', 'Hand', (x, y, z) => s * x < 0 ? .1 : smin(hand(x, y, z), arm(x, y, z) , .006), s > 0 ? [.165, .39, -.045] : [-.27, .39, -.045], s > 0 ? [.27, .5, .045] : [-.165, .5, .045], .0029 * c, (x, y, z) => weights(x, y, z, handOnly), 'arm')
    return [fromField('skin', 'Body', f, [-.23, -.01, -.1], [.23, .705, .1], .0056 * c, weights), H(1), H(-1)]
  })
  const extra: PartData[] = [], hair = cached('hair', [d.hair, d.face.hairline, h.w], () => buildHair(d.hair, d.face.hairline, h.w))
  if (d.face.facialHair === 'beard') extra.push(...cached('beard', [headDep, d.face.browColor, d.face.faceLength], () => {
    const my = lerp(.7335, .7265, d.face.faceLength)
    const f = (x: number, y: number, z: number) => { const ax = Math.abs(x), top = my + .012 + Math.max(0, ax - .02) * .52, mouth = Math.sqrt((x / .021) ** 2 + ((y - my + .001) / .0065) ** 2) - 1; return smax(smax(hf(x, y, z) - .0095 - Math.max(0, .725 - y) * .35 + Math.sin(ax * 260 + y * 90) * .0008, y - top, .006), Math.max(-mouth * .007, -.012 - z), .003) }
    const p = fromField('hair', 'Beard', f, [-.16, .66, -.03], [.16, .82, .15], .0046, headWeights), c = new Color(d.face.browColor); p.col = p.pos.map((_, i) => [c.r, c.g, c.b][i % 3]); return [p] }))
  const hairR = h.w + .008 + lerp(.007, .03, d.hair.volume) + (d.hair.back === 'bald' ? -.012 : lerp(.006, .016, d.hair.thickness) + .012)
  const clothes = cached('clothes', [draft, o, hairR], () => buildClothes(o, .0056 * c, hairR))
  // skin that no opening can show is left out
  const covered = o.socks === 'tights' || (o.bottom === 'pants' && o.bottomLength > .9 && o.shoes !== 'none')
  const parts = [...head, ...body.map(p => p.name === 'Body' && covered ? cut(p, y => y > .33) : p), ...hair, ...extra, ...clothes]
  const bones = Object.entries(JOINTS).map(([name, j]) => ({ name, parent: j.parent, p: [...j.p] as [number, number, number] })), index = new Map(orderBones(bones).map((b, i) => [b.name, i]))
  return { bones, parts: parts.filter(p => p.idx.length).map(p => { let q = packed.get(p); if (!q) packed.set(p, q = pack(p, index)); return q }) }
}
const packed = new WeakMap<PartData, Packed>()
/** light the face like a smooth ball, so no hard shadow line runs over cheeks and chin */
const soften = (p: PartData): PartData => { const { pos, nor } = p; for (let i = 0; i < pos.length; i += 3) { const k = .8 * Math.min(1, Math.max(0, (pos[i + 1] - .705) / .03)) * Math.min(1, Math.max(0, (pos[i + 2] + .02) / .05)); if (k <= 0) continue; const x = pos[i], y = (pos[i + 1] - .8) * .55, z = pos[i + 2] + .05, l = Math.hypot(x, y, z); let a = nor[i] * (1 - k) + x / l * k, b = nor[i + 1] * (1 - k) + y / l * k, c = nor[i + 2] * (1 - k) + z / l * k; const q = Math.hypot(a, b, c); nor[i] = a / q; nor[i + 1] = b / q; nor[i + 2] = c / q } return p }
const cut = (p: PartData, keep: (y: number) => boolean): PartData => { const idx: number[] = []; for (let i = 0; i < p.idx.length; i += 3) if ([0, 1, 2].some(k => keep(p.pos[p.idx[i + k] * 3 + 1]))) idx.push(p.idx[i], p.idx[i + 1], p.idx[i + 2]); return { ...p, idx } }
