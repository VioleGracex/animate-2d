#!/usr/bin/env python3
"""An animated background from a few painted layers: one Spine 3.8 rig with a loop that has no seam.

python scene.py build SCENE.json --out FOLDER
python scene.py film  FOLDER/NAME.json --out loop.gif [--with RIG.json:CLIP:HEIGHT] [--width 960] [--fps 20]

SCENE.json: name, width, height, seconds, camera (how far the view drifts, in pixels, 0 = not), stand [x, y] (where a character's feet are) and stand_depth (0..1; closer layers cover the feet), layers back to front.
A layer: name, file, x, y (its middle, from the upper left corner), scale, depth (0 far away .. 1 close: how much the camera moves it), move. Moves:
  {"type":"drift","turns":1,"gap":300}         clouds: crosses the picture and comes in again on the other side; minus = to the left
  {"type":"sway","angle":3,"cycles":2,"columns":1}   tree (1 column) or a strip of grass (8 columns, the wind runs through it); the foot stays put
  {"type":"spin","turns":1}                    sails, wheels: steps = arms that look alike, so 4 sails may turn by a quarter per loop: "turns":0.25
  {"type":"float","y":8,"angle":2,"cycles":1}  boats, lamps, signs
  {"type":"pulse","low":0.5,"cycles":2}        lamps, windows, stars: fades and comes back
  {"type":"fall","count":12,"size":[14,26]}    petals, leaves, snow, sparks from one small picture; "up":true for sparks
Everything is placed in picture pixels. Every movement fits into the loop a whole number of times.
Needs numpy, scipy, Pillow, opencv-python (film)."""
import argparse, json, math, os, random, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TAU = 2 * math.pi


def keys(T, f, names, n=24): return [dict(time=round(T * i / n, 4), **dict(zip(names, (round(float(v), 3) for v in f(i / n if i < n else 0.))))) for i in range(n + 1)]
def whole(v, what, layer):
    if abs(v - round(v)) > 1e-6: sys.exit(f'ERROR: layer {layer}: {what} must be a whole number, or the loop jumps')
class Scene:
    def __init__(s, cfg, base): s.c, s.base = cfg, base; s.W, s.H, s.T = cfg['width'], cfg['height'], cfg.get('seconds', 8.); s.bones, s.slots, s.att, s.anim, s.col, s.pics = [dict(name='root')], [], {}, {}, {}, {}
    def bone(s, name, parent, x, y, r=0., length=0.): s.bones.append(dict(name=name, parent=parent, x=round(x, 2), y=round(y, 2), rotation=round(r, 2), **({'length': round(length, 1)} if length else {}))); return name
    def picture(s, name, path, k):
        im = Image.open(os.path.join(s.base, path)).convert('RGBA'); b = im.getchannel('A').point(lambda v: 255 * (v > 6)).getbbox(); cx, cy = im.width / 2, im.height / 2; im = im.crop(b); off = ((b[0] + b[2]) / 2 - cx, cy - (b[1] + b[3]) / 2)
        if k < 1:      # never carry more pixels than the scene shows
            a = np.asarray(im).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; z = (max(1, round(im.width * k)), max(1, round(im.height * k))); a = np.stack([np.asarray(Image.fromarray(a[..., c]).resize(z, Image.LANCZOS)) for c in range(4)], -1); al = a[..., 3:].clip(0, 255); im = Image.fromarray(np.dstack([np.where(al > 1, a[..., :3] * 255 / np.maximum(al, 1), 0).clip(0, 255), al]).astype(np.uint8))
        s.pics[name] = im; return im.width * max(1, k), im.height * max(1, k), off[0] * k, off[1] * k
    def slot(s, name, bone, att, pic=None): s.slots.append(dict(name=name, bone=bone, attachment=pic or name)); s.att[name] = {pic or name: att}
    def add(s, i, L):
        n, T, m = L['name'], s.T, L.get('move') or {}; w, h, ox, oy = s.picture(n, L['file'], L.get('scale', 1.)); x, y = L['x'] - s.W / 2 + ox, s.H - L['y'] + oy; d = L.get('depth', 0.); cam = s.bone(f'{n}_cam', 'root', 0, 0); amp = s.c.get('camera', 0) * d; kind = m.get('type')
        if amp: s.anim[cam] = dict(translate=keys(T, lambda u: (amp * math.sin(TAU * u), 0), 'xy'))
        cyc = m.get('cycles', 1); whole(cyc, 'cycles', n) if kind in ('sway', 'float', 'pulse') else None; ph = m.get('phase', .37 * i)
        plain = lambda: dict(width=round(w, 2), height=round(h, 2))
        if kind == 'drift':
            span = s.W + w + m.get('gap', 0) + 2 * abs(amp); t = m.get('turns', 1); whole(t, 'turns', n); b = s.bone(f'{n}_drift', cam, x, y); s.slot(n, b, plain()); left = -s.W / 2 - w / 2 - abs(amp); u0 = (x - left) / span; K = [(0., x)]      # start where it was placed, cross, jump back while out of sight
            for q in range(1, abs(t) + 1):
                out = ((q - u0) if t > 0 else (q - 1 + u0)) / abs(t)
                if 0 < out < 1: K += [(out, left + span if t > 0 else left), (min(1, out + 1e-4), left if t > 0 else left + span)]
            K.append((1., x)); s.anim[b] = dict(translate=[dict(time=round(q * T, 4), x=round(v - x, 2), y=0) for q, v in K])
        elif kind == 'spin':
            t = m.get('turns', 1); st = m.get('steps', 1); whole(t * st, 'turns x steps', n); b = s.bone(f'{n}_spin', cam, x, y); s.slot(n, b, plain()); k = max(1, math.ceil(abs(t) * 4)); s.anim[b] = dict(rotate=[dict(time=round(T * j / k, 4), angle=round(((360 * t * j / k) + 180) % 360 - 180, 3)) for j in range(k + 1)])      # quarter steps: Spine always takes the short way round
        elif kind == 'float':
            b = s.bone(f'{n}_float', cam, x, y); s.slot(n, b, plain()); s.anim[b] = dict(translate=keys(T, lambda u: (m.get('x', 0) * math.sin(TAU * cyc * u + ph + .6), m.get('y', 0) * math.sin(TAU * cyc * u + ph)), 'xy', 24 * cyc), rotate=keys(T, lambda u: (m.get('angle', 0) * math.sin(TAU * cyc * u + ph - .8),), ('angle',), 24 * cyc))
        elif kind == 'pulse':
            b = s.bone(f'{n}_at', cam, x, y); s.slot(n, b, plain()); lo = m.get('low', .5); s.col[n] = [dict(time=round(T * j / (12 * cyc), 4), color='ffffff%02x' % round(255 * (lo + (1 - lo) * (.5 + .5 * math.cos(TAU * j / 12))))) for j in range(12 * cyc + 1)]
        elif kind == 'sway': s.sway(n, cam, x, y, w, h, m, cyc, ph)
        elif kind == 'fall':
            r = random.Random(m.get('seed', 7)); up = -1 if m.get('up') else 1; lo, hi = m.get('size', [14, 26])
            for c in range(m.get('count', 12)):
                k = r.uniform(lo, hi) / max(w, h); x0, wob, sp, u0, side = r.uniform(-s.W / 2, s.W / 2), r.uniform(20, 60), r.choice((-1, 1)) * r.randint(1, 3), r.random(), m.get('wind', -120) * r.uniform(.7, 1.3); b = s.bone(f'{n}_{c}', cam, 0, 0); sl = f'{n}_{c}'; s.slot(sl, b, dict(width=round(w * k, 2), height=round(h * k, 2), path=n), sl); N = 32; P, R, C = [], [], []; off = 40; w0 = r.random() * TAU
                at = lambda u: (x0 + side * (u - .5) + wob * math.sin(TAU * 2 * u + w0), (s.H + off - (s.H + 2 * off) * u) if up > 0 else (-off + (s.H + 2 * off) * u))
                ts = sorted({round(j / N, 5) for j in range(N + 1)} | {round(1 - u0, 5), round(min(1, 1 - u0 + 1e-4), 5)})
                for q in ts: u = 1. if abs(q - round(1 - u0, 5)) < 1e-9 else (q + u0) % 1; p = at(u); P.append(dict(time=round(q * T, 4), x=round(p[0], 2), y=round(p[1], 2))); R.append(dict(time=round(q * T, 4), angle=round((360 * sp * q + 180) % 360 - 180, 2)))
                s.anim[b] = dict(translate=P, rotate=R)
        else: b = s.bone(f'{n}_at', cam, x, y); s.slot(n, b, plain())
    def sway(s, n, cam, x, y, w, h, m, cyc, ph):      # columns of three bones, foot first; the wind reaches the right side later
        C, R, T = m.get('columns', 1), 3, s.T; foot = m.get('foot', 0.) * h; X = [x - w / 2 + w * (c + .5) / C for c in range(C)]; y0 = y - h / 2 + foot; seg = (h - foot) / R; idx = {b['name']: i for i, b in enumerate(s.bones)}; name = lambda c, r: f'{n}_{c}_{r}'
        base = s.bone(f'{n}_foot', cam, 0, 0)
        for c in range(C):
            for r in range(R): s.bone(name(c, r), base if r == 0 else name(c, r - 1), *((X[c], y0) if r == 0 else (seg, 0)), 90 if r == 0 else 0, seg)
            for r in range(R):
                a, p = m.get('angle', 3) * (.5, .8, 1.2)[r], ph + c * m.get('delay', .7) + r * .55; s.anim[name(c, r)] = dict(rotate=keys(T, lambda u: (a * (math.sin(TAU * cyc * u - p) + .35 * math.sin(TAU * 2 * cyc * u - 1.7 * p) + .25),), ('angle',), 16 * cyc))
        ix = {b['name']: i for i, b in enumerate(s.bones)}; nx, ny = max(8, 3 * C), 14; V, U, F = [], [], []
        for j in range(ny + 1):
            for i in range(nx + 1):
                px, py = x - w / 2 + w * i / nx, y + h / 2 - h * j / ny; U += [round(i / nx, 5), round(j / ny, 5)]; g = min(C - 1, max(0, (px - X[0]) / (w / C))) if C > 1 else 0; c0 = min(C - 1, int(g)); fc = g - c0; v = min(R - 1e-6, max(0, (py - y0) / seg)); r0 = int(v); up = max(0, v - r0 - .5); dn = max(0, .5 - (v - r0)); rs = [(r0, 1 - (up if r0 < R - 1 else 0) - (dn if r0 > 0 else 0))] + ([(r0 + 1, up)] if up and r0 < R - 1 else []) + ([(r0 - 1, dn)] if dn and r0 > 0 else [])
                q = [(ix[name(c, r)], a * b, X[c], y0 + r * seg) for c, a in ((c0, 1 - fc), (min(C - 1, c0 + 1), fc)) if a > .001 for r, b in rs if b > .001]
                if py < y0: q = [(ix[base], 1., 0, 0)]
                V.append(len(q))
                for b, a, bx, by in q: V += [b, *((round(py - by, 2), round(bx - px, 2)) if b != ix[base] else (round(px, 2), round(py, 2))), round(a, 4)]
        for j in range(ny):
            for i in range(nx): a = j * (nx + 1) + i; F += [a, a + 1, a + nx + 2, a, a + nx + 2, a + nx + 1]
        im = s.pics[n]; s.slot(n, base, dict(type='mesh', uvs=U, triangles=F, vertices=V, hull=0, width=im.width, height=im.height))
def build(path, out):
    cfg = json.load(open(path, encoding='utf-8')); s = Scene(cfg, os.path.dirname(os.path.abspath(path)))
    if os.path.exists(os.path.join(out, 'APPROVED.txt')): sys.exit(f'ERROR: {out} is approved. Give a new folder.')
    sd = cfg.get('stand_depth', .8); place = dict(name='stand', bone='stand')      # empty slot: the character goes here, layers closer than stand_depth stay in front of the feet
    for i, L in enumerate(cfg['layers']):
        if L.get('depth', 0) > sd and place not in s.slots: s.slots.append(place)
        s.add(i, L)
    if place not in s.slots: s.slots.append(place)
    x, y = cfg.get('stand', [s.W / 2, s.H * .9]); s.bone('stand', 'root', x - s.W / 2, s.H - y)
    if cfg.get('camera'): s.anim['stand'] = dict(translate=keys(s.T, lambda u: (cfg['camera'] * sd * math.sin(TAU * u), 0), 'xy'))
    os.makedirs(os.path.join(out, 'images'), exist_ok=True); [im.save(os.path.join(out, 'images', n + '.png')) for n, im in s.pics.items()]
    for b in s.anim.values():      # the end of every track is its start, or the loop shows a seam
        for K in b.values():
            if K[-1]['time'] < s.T - 1e-3: K.append(dict(K[0], time=s.T))
    rig = dict(skeleton=dict(spine='3.8.75', images='./images/', x=-s.W / 2, y=0, width=s.W, height=s.H), bones=s.bones, slots=s.slots, skins=[dict(name='default', attachments=s.att)], animations=dict(Loop=dict(bones=s.anim, slots={n: dict(color=k) for n, k in s.col.items()}))); p = os.path.join(out, cfg['name'] + '.json'); json.dump(rig, open(p, 'w', encoding='utf-8'), separators=(',', ':')); print(f'wrote {p}: {len(cfg["layers"])} layers, {len(s.bones)} bones, {len(s.slots)} slots, loop {s.T:g} s')
    import spine_play as P; r = P.Rig(p); a, b = (np.array(r.pose('Loop', t))[:, :2] for t in (0, s.T)); like = [i for i, q in enumerate(s.bones) if q['name'].endswith('_spin')]; a[like, :, :2] = b[like, :, :2]; d = np.abs(a - b).max(); print('ok    loop closes' if d < .02 else f'FAULT loop jumps by {d:.2f}')
_rig = {}
def frame(job):
    import cv2, spine_play as P; cv2.setNumThreads(1); path, t, width, who = job; load = lambda f: _rig.get(f) or _rig.setdefault(f, P.Rig(f)); r = load(path); k = r.d['skeleton']; W, H = k['width'], k['height']; z = width / W; size = (width, round(H * z)); sl = r.d['slots']; cut = [q['name'] for q in sl].index('stand') if who else len(sl)
    def part(a, b):
        r.d['slots'] = sl[a:b]; im = r.draw('Loop', t, [], size, (width / 2, size[1]), z, 1); r.d['slots'] = sl; return im
    im = part(0, cut)
    if who:
        f, c, h = who; q = load(f); q.box = getattr(q, 'box', None) or P.bounds(q, c, n=4); lo, hi = q.box; u = h * z / (hi[1] - lo[1]); st = r.pose('Loop', t)[r.ix['stand']][:2, 2]; T = P.clip_length(q, c); x, y = width / 2 + st[0] * z, size[1] - st[1] * z; w = h * z * .24; X, Y = np.meshgrid(np.arange(size[0]), np.arange(size[1])); dark = np.exp(-(((X - x) / w) ** 2 + ((Y - y + 2) / (w * .22)) ** 2) * 1.6); sh = np.zeros((size[1], size[0], 4), np.uint8); sh[..., :3] = 24, 40, 52; sh[..., 3] = 120 * dark; im.alpha_composite(Image.fromarray(sh)); m = [round(x - h * z * .7), round(y - h * z * 1.15), round(x + h * z * .7), round(y + h * z * .1)]; im.alpha_composite(q.draw(c, t % T, [], (m[2] - m[0], m[3] - m[1]), (x - m[0] - (lo[0] + hi[0]) / 2 * u, y - m[1]), u, 2), (max(0, m[0]), max(0, m[1])), (max(0, -m[0]), max(0, -m[1]))); im.alpha_composite(part(cut, len(sl)))
    return im.convert('RGB')
def film(rig, out, width, fps, who, quality=82):
    import spine_play as P; from multiprocessing import Pool; T = P.clip_length(P.Rig(rig), 'Loop'); n = round(T * fps); who = who and (lambda q: (':'.join(q[:-2]), q[-2], float(q[-1])))(who.split(':'))
    with Pool(4) as p: I = p.map(frame, [(rig, T * i / n, width, who) for i in range(n)])
    if out.endswith('.png'): I[0].save(out)
    else: I[0].save(out, save_all=True, append_images=I[1:], duration=round(1000 / fps), loop=0, **({'quality': quality, 'method': 4} if out.endswith('.webp') else {}))
    print('wrote', out, n, 'frames')
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('what', choices=('build', 'film')); p.add_argument('file'); p.add_argument('--out', required=True); p.add_argument('--with', dest='who'); p.add_argument('--width', type=int, default=960); p.add_argument('--fps', type=float, default=20); p.add_argument('--quality', type=int, default=82, help='for .webp'); a = p.parse_args()
    build(a.file, a.out) if a.what == 'build' else film(a.file, a.out, a.width, a.fps, a.who, a.quality)
