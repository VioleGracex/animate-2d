// The character document: every setting, as plain JSON. Undo, save and both tools work on this.
export interface Body { height: number; headSize: number; headWidth: number; headHeight: number; torso: number; bodyWidth: number; shoulder: number; waist: number; hip: number; armLength: number; legLength: number; limb: number; hand: number; foot: number; neck: number }
export const BODY0: Body = { height: 1, headSize: 1, headWidth: 1, headHeight: 1, torso: 1, bodyWidth: 1, shoulder: 1, waist: 1, hip: 1, armLength: 1, legLength: 1, limb: 1, hand: 1, foot: 1, neck: 1 }

export type EyeShape = 'round' | 'almond' | 'gentle' | 'sharp'
export interface Face { jaw: number; chin: number; cheeks: number; faceLength: number; ears: number; nose: number; eyeShape: EyeShape; eyeSize: number; eyeWidth: number; eyeSpacing: number; eyeHeight: number; eyeColor: string; lashes: number; browThickness: number; browAngle: number; browColor: string; mouthWidth: number; lipColor: string; blush: number; wrinkles: number; freckles: number; facialHair: 'none' | 'stubble' | 'moustache' | 'goatee' | 'beard'; hairline: number }

export type BangStyle = 'none' | 'straight' | 'soft' | 'swept' | 'parted' | 'spiky'
export type BackStyle = 'bald' | 'buzz' | 'short' | 'bob' | 'medium' | 'long'
export type TailStyle = 'none' | 'ponytail' | 'twin' | 'bun' | 'braid' | 'twinBraid' | 'sideBraid'
export interface Hair { bangs: BangStyle; back: BackStyle; tail: TailStyle; length: number; volume: number; thickness: number; bangLength: number; sideLength: number; wave: number; curl: number; flick: number; color: string; tipColor: string; tipAmount: number; highlight: string; highlightAmount: number; accessory: 'none' | 'ribbon' | 'headband' | 'clip' | 'flower' }

export type TopStyle = 'none' | 'tshirt' | 'shirt' | 'sweater' | 'hoodie' | 'dress'
export type OuterStyle = 'none' | 'jacket' | 'blazer' | 'coat' | 'vest'
export type BottomStyle = 'none' | 'skirt' | 'pants' | 'shorts'
export interface Outfit { top: TopStyle; topSleeve: number; outer: OuterStyle; outerSleeve: number; bottom: BottomStyle; bottomLength: number; flare: number; socks: 'none' | 'ankle' | 'knee' | 'thigh' | 'tights'; shoes: 'none' | 'loafer' | 'sneaker' | 'boots'; neckwear: 'none' | 'bow' | 'tie' | 'scarf'; hat: 'none' | 'cap' | 'beanie' | 'sunhat'; gloves: boolean; glasses: 'none' | 'round' | 'square'; }

export type Pattern = 'none' | 'stripes' | 'pinstripe' | 'dots' | 'plaid' | 'check'
export interface Mat { color: string; preset: string; roughness: number; metalness: number; gloss: number; sheen: number; opacity: number; pattern: Pattern; patternColor: string; patternScale: number; visible: boolean }
export const mat = (color: string, p: Partial<Mat> = {}): Mat => ({ color, preset: 'fabric', roughness: .82, metalness: 0, gloss: 0, sheen: .35, opacity: 1, pattern: 'none', patternColor: '#ffffff', patternScale: 1, visible: true, ...p })
export const MAT_PRESETS: Record<string, Partial<Mat>> = {
  skin: { roughness: .55, metalness: 0, gloss: 0, sheen: .2, opacity: 1 },
  hair: { roughness: .42, metalness: 0, gloss: .15, sheen: .4, opacity: 1 },
  fabric: { roughness: .82, metalness: 0, gloss: 0, sheen: .35, opacity: 1 },
  leather: { roughness: .42, metalness: 0, gloss: .3, sheen: 0, opacity: 1 },
  metal: { roughness: .22, metalness: 1, gloss: 0, sheen: 0, opacity: 1 },
  plastic: { roughness: .3, metalness: 0, gloss: .7, sheen: 0, opacity: 1 },
  glass: { roughness: .05, metalness: 0, gloss: 1, sheen: 0, opacity: .3 },
}
export const SLOTS: Record<string, string> = { skin: 'Skin', hair: 'Hair', top: 'Top', outer: 'Outer layer', bottom: 'Bottom', socks: 'Socks', shoes: 'Shoes', soles: 'Soles', neckwear: 'Neckwear', hat: 'Hat', gloves: 'Gloves', accessory: 'Hair accessory', buttons: 'Buttons', glasses: 'Glasses' }

export const CLIPS = ['stand', 'idle', 'walk', 'run', 'wave', 'sit', 'jump', 'happy', 'sad', 'surprised', 'angry'] as const
export type Clip = typeof CLIPS[number]
export const EXPRESSIONS = ['neutral', 'smile', 'happy', 'sad', 'angry', 'surprised', 'sleepy'] as const
export type Expression = typeof EXPRESSIONS[number]
export interface Pose { clip: Clip; time: number; expression: Expression | 'auto'; adjust: Record<string, [number, number, number]> }
export interface Look { style: 'figure' | 'anime'; outline: number; outlineColor: string; lightAngle: number; lightHeight: number; lightPower: number; ambient: number; rim: number; background: string; transparent: boolean }
export interface Turntable { views: number; size: number; seconds: number; direction: 1 | -1; elevation: number; lens: 'perspective' | 'flat'; moving: boolean }
export type Evidence = 'seen' | 'guessed'
export interface Reference { files: { name: string; view: string; data: string }[]; evidence: Record<string, { state: Evidence; note: string }>; source: string }
export interface Source { kind: 'studio' | 'import'; file?: string; asset?: string; bones?: Record<string, string>; joints?: Record<string, [number, number, number]>; hidden?: string[]; turn?: number }
export interface Doc { version: 1; name: string; source: Source; body: Body; face: Face; hair: Hair; outfit: Outfit; mats: Record<string, Mat>; pose: Pose; look: Look; turntable: Turntable; reference: Reference }

const M = (k: string, color: string, p: Partial<Mat> = {}) => mat(color, { preset: k, ...MAT_PRESETS[k], ...p })
export function newDoc(): Doc {
  return {
    version: 1, name: 'My chibi', source: { kind: 'studio' }, body: { ...BODY0 },
    face: { jaw: .4, chin: .5, cheeks: .45, faceLength: .5, ears: .5, nose: .4, eyeShape: 'round', eyeSize: .6, eyeWidth: .6, eyeSpacing: .5, eyeHeight: .45, eyeColor: '#b5642a', lashes: .55, browThickness: .4, browAngle: .5, browColor: '#a9713f', mouthWidth: .45, lipColor: '#c4605a', blush: .5, wrinkles: 0, freckles: 0, facialHair: 'none', hairline: .5 },
    hair: { bangs: 'soft', back: 'bob', tail: 'sideBraid', length: .5, volume: .5, thickness: .5, bangLength: .5, sideLength: .5, wave: .1, curl: .4, flick: .3, color: '#e2bc84', tipColor: '#c08a52', tipAmount: .35, highlight: '#f6dcaa', highlightAmount: .35, accessory: 'none' },
    outfit: { top: 'shirt', topSleeve: .5, outer: 'jacket', outerSleeve: .72, bottom: 'skirt', bottomLength: .45, flare: .5, socks: 'tights', shoes: 'loafer', neckwear: 'bow', hat: 'none', gloves: false, glasses: 'none' },
    mats: { skin: M('skin', '#ffdcc6'), hair: M('hair', '#ffffff'), top: M('fabric', '#f7f7fa'), outer: M('fabric', '#6f9cc0'), bottom: M('fabric', '#2c3454'), socks: M('fabric', '#4a3530', { roughness: .7 }), shoes: M('leather', '#6e3a2a'), soles: M('plastic', '#33231f', { gloss: .1, roughness: .7 }), neckwear: M('fabric', '#26315c', { roughness: .5 }), hat: M('fabric', '#c8503f'), gloves: M('leather', '#5a4038'), accessory: M('fabric', '#c2394b', { roughness: .5 }), buttons: M('metal', '#cfd6e2', { roughness: .35 }), glasses: M('metal', '#3b3340', { metalness: .6 }) },
    pose: { clip: 'stand', time: 0, expression: 'auto', adjust: {} },
    look: { style: 'figure', outline: .35, outlineColor: '#4a2f2c', lightAngle: -32, lightHeight: 50, lightPower: 1, ambient: 1, rim: .5, background: '#dfe6ee', transparent: false },
    turntable: { views: 36, size: 768, seconds: 4, direction: 1, elevation: 6, lens: 'perspective', moving: false },
    reference: { files: [], evidence: {}, source: '' },
  }
}
/** open files made by older versions or by hand: unknown keys go, missing keys get their default */
export function repair(d: any): Doc {
  const base: any = newDoc()
  if (!d || typeof d !== 'object' || d.version !== 1) throw new Error('This is not a Chibi Studio project, or it was made by a newer version.')
  const fix = (b: any, v: any): any => {
    if (Array.isArray(b)) return Array.isArray(v) ? v : b
    if (b && typeof b === 'object') { const o: any = {}; for (const k in b) o[k] = v && k in v ? fix(b[k], v[k]) : b[k]; return o }
    return typeof v === typeof b && (typeof v !== 'number' || Number.isFinite(v)) ? v : b
  }
  const out = fix(base, d)
  out.source = d.source?.kind === 'import' ? d.source : base.source
  out.pose.adjust = d.pose?.adjust ?? {}
  out.reference = { files: d.reference?.files ?? [], evidence: d.reference?.evidence ?? {}, source: d.reference?.source ?? '' }
  for (const k in d.mats ?? {}) if (!(k in out.mats)) out.mats[k] = { ...mat('#ffffff'), ...d.mats[k] }
  return out
}

/** what a preset wants: heads tall, shares of the height below the head, widths against the head */
export interface Target { heads: number; legs: number; shoulders: number; limb: number; arms: number; hand: number; foot: number }
export const PROPORTIONS: Record<string, { label: string; t: Target }> = {
  sd: { label: 'Super-deformed', t: { heads: 2.05, legs: .42, shoulders: .56, limb: 1.05, arms: 1, hand: 1.1, foot: 1.12 } },
  mascot: { label: 'Cute mascot', t: { heads: 1.8, legs: .36, shoulders: .6, limb: 1.3, arms: .9, hand: 1.2, foot: 1.25 } },
  classic: { label: 'Classic chibi', t: { heads: 2.45, legs: .5, shoulders: .55, limb: 1, arms: 1, hand: 1.03, foot: 1.05 } },
  anime: { label: 'Anime chibi', t: { heads: 2.85, legs: .56, shoulders: .56, limb: 1, arms: 1, hand: 1, foot: 1 } },
  semi: { label: 'Semi-realistic chibi', t: { heads: 3.9, legs: .58, shoulders: .82, limb: 1.05, arms: 1.03, hand: .95, foot: .92 } },
  mini: { label: 'Miniature realistic', t: { heads: 5.6, legs: .57, shoulders: 1.2, limb: 1.1, arms: 1.05, hand: .85, foot: .85 } },
}
type Patch = { body?: Partial<Body>; face?: Partial<Face>; hair?: Partial<Hair> }
export const AGES: Record<string, { label: string; p: Patch }> = {
  child: { label: 'Child', p: { body: { height: .82, shoulder: .92, legLength: .9 }, face: { cheeks: .85, jaw: .55, chin: .3, eyeSize: .68, eyeHeight: .4, faceLength: .35, wrinkles: 0, nose: .25, facialHair: 'none' } } },
  teen: { label: 'Teenager', p: { body: { height: .94, shoulder: .97, legLength: 1 }, face: { cheeks: .55, jaw: .5, chin: .45, eyeSize: .58, eyeHeight: .48, faceLength: .48, wrinkles: 0, nose: .35, facialHair: 'none' } } },
  adult: { label: 'Young adult', p: { body: { height: 1, shoulder: 1, legLength: 1.05 }, face: { cheeks: .4, jaw: .45, chin: .55, eyeSize: .5, eyeHeight: .52, faceLength: .58, wrinkles: 0, nose: .45 } } },
  middle: { label: 'Middle-aged', p: { body: { height: 1, shoulder: 1.06, waist: 1.1, legLength: 1.02 }, face: { cheeks: .4, jaw: .6, chin: .6, eyeSize: .42, eyeHeight: .55, faceLength: .65, wrinkles: .45, nose: .6 } } },
  elder: { label: 'Elderly', p: { body: { height: .93, shoulder: .96, waist: 1.12, legLength: .95 }, face: { cheeks: .5, jaw: .55, chin: .5, eyeSize: .36, eyeHeight: .52, faceLength: .6, wrinkles: 1, nose: .7, hairline: .75, browColor: '#cfcac6' }, hair: { color: '#d9d6d3', tipColor: '#b8b3b0', highlight: '#ffffff' } } },
}
export const PRESENTATION: Record<string, { label: string; p: Patch }> = {
  fem: { label: 'Feminine', p: { body: { shoulder: .96, waist: .92, hip: 1.05 }, face: { lashes: .75, browThickness: .28, jaw: .4, nose: .3 } } },
  andro: { label: 'Androgynous', p: { body: { shoulder: 1, waist: .98, hip: 1 }, face: { lashes: .4, browThickness: .42, jaw: .5, nose: .4 } } },
  masc: { label: 'Masculine', p: { body: { shoulder: 1.14, waist: 1.06, hip: .97 }, face: { lashes: .12, browThickness: .7, jaw: .72, nose: .5 } } },
}
export const OUTFITS: Record<string, { label: string; o: Partial<Outfit>; c: Record<string, string> }> = {
  denim: { label: 'Denim and skirt', o: { top: 'shirt', outer: 'jacket', outerSleeve: .72, bottom: 'skirt', bottomLength: .45, socks: 'tights', shoes: 'loafer', neckwear: 'bow' }, c: { top: '#f7f7fa', outer: '#6f9cc0', bottom: '#2c3454', socks: '#4a3530', shoes: '#6e3a2a', neckwear: '#26315c' } },
  school: { label: 'School uniform', o: { top: 'shirt', outer: 'blazer', outerSleeve: 1, bottom: 'skirt', bottomLength: .4, socks: 'knee', shoes: 'loafer', neckwear: 'tie' }, c: { top: '#ffffff', outer: '#27345e', bottom: '#8d9ab8', socks: '#23263a', shoes: '#4c2a22', neckwear: '#b23344' } },
  suit: { label: 'Suit', o: { top: 'shirt', outer: 'blazer', outerSleeve: 1, bottom: 'pants', bottomLength: 1, socks: 'ankle', shoes: 'loafer', neckwear: 'tie' }, c: { top: '#ffffff', outer: '#343a4a', bottom: '#343a4a', socks: '#23263a', shoes: '#241d1c', neckwear: '#7c2f3d' } },
  street: { label: 'Hoodie and shorts', o: { top: 'hoodie', topSleeve: 1, outer: 'none', bottom: 'shorts', bottomLength: .4, socks: 'ankle', shoes: 'sneaker', neckwear: 'none' }, c: { top: '#e8a13a', bottom: '#3e4a63', socks: '#ffffff', shoes: '#e9ebf0' } },
  dress: { label: 'Summer dress', o: { top: 'dress', topSleeve: .2, outer: 'none', bottom: 'none', bottomLength: .6, socks: 'none', shoes: 'loafer', neckwear: 'none' }, c: { top: '#f3b7b4', shoes: '#b2563f' } },
  winter: { label: 'Winter coat', o: { top: 'sweater', topSleeve: 1, outer: 'coat', outerSleeve: 1, bottom: 'pants', bottomLength: 1, socks: 'ankle', shoes: 'boots', neckwear: 'scarf' }, c: { top: '#efe6d8', outer: '#8d5b46', bottom: '#3d4252', shoes: '#50342a', neckwear: '#c14f45' } },
}
