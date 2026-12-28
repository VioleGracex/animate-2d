#!/usr/bin/env python3
"""Play a Spine 3.8 JSON rig without Spine: bones, two-bone IK, combined skins, regions, weighted meshes, slot colours.

python spine_play.py RIG.json CLIP --out DIR [--frames 28] [--height 900] [--skins outfit/a,weapon/b] [--gif out.gif] [--sheet out.png]

DIR gets transparent PNG frames (one full loop, last frame is not a copy of the first).
Not supported: transform and path constraints, deform timelines, clipping, shear. The tool says so when a rig uses them; check those in Spine itself.
Needs numpy, opencv-python, Pillow."""
import argparse
import json, math, os, numpy as np, cv2
from PIL import Image
def bez(k, t):      # scalar curve fields of Spine 3.8: curve, c2, c3, c4
    c = k.get('curve')
    if c is None: return t
    if c == 'stepped': return 0.
    a, b, d, e = c, k.get('c2', 0), k.get('c3', 1), k.get('c4', 1); lo, hi = 0., 1.
    for _ in range(18):
        m = (lo + hi) / 2; x = 3 * a * m * (1 - m) ** 2 + 3 * d * m * m * (1 - m) + m ** 3
        if x < t: lo = m
        else: hi = m
    m = (lo + hi) / 2; return 3 * b * m * (1 - m) ** 2 + 3 * e * m * m * (1 - m) + m ** 3
def track(keys, t, names, dflt):
    if not keys: return list(dflt)
    g = lambda k: [k.get(n, d) for n, d in zip(names, dflt)]
    if t <= keys[0].get('time', 0): return g(keys[0])
    for p, q in zip(keys, keys[1:]):
        if t < q['time']: u = bez(p, (t - p.get('time', 0)) / (q['time'] - p.get('time', 0))); return [x + (y - x) * u for x, y in zip(g(p), g(q))]
    return g(keys[-1])
def flatten(T, D, U, F, bw, bh):      # which texture point lands on which pixel, all triangles of a mesh at once
    th, tw = T.shape[:2]; P, Q = D[F].astype(np.float64), U[F].astype(np.float64); e = lambda A, i, j: A[:, j] - A[:, i]; ar = e(P, 0, 1)[:, 0] * e(P, 0, 2)[:, 1] - e(P, 0, 1)[:, 1] * e(P, 0, 2)[:, 0]; mx = np.full(bw * bh, -9, np.float32); my = mx.copy()
    lo = np.clip(np.floor(P.min(1)).astype(int) - 1, 0, [bw, bh]); hi = np.clip(np.ceil(P.max(1)).astype(int) + 2, 0, [bw, bh]); n = np.prod(np.maximum(hi - lo, 0), 1); k = (np.abs(ar) > 1e-4) & (n > 0); P, Q, ar, lo, hi, n = P[k], Q[k], ar[k], lo[k], hi[k], n[k]
    if not len(n): return mx.reshape(bh, bw), my.reshape(bh, bw)
    t = np.repeat(np.arange(len(n)), n); o = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n); w = (hi - lo)[t, 0]; X, Y = lo[t, 0] + o % w, lo[t, 1] + o // w; B = []; inside = np.ones(len(t), bool)
    for i, j in ((1, 2), (2, 0), (0, 1)):      # share of each corner; half a pixel of slack so neighbours leave no crack
        d = e(P, i, j); c = (d[t, 0] * (Y - P[t, i, 1]) - d[t, 1] * (X - P[t, i, 0])) / ar[t]; inside &= c * np.abs(ar)[t] >= -.3 * np.hypot(d[:, 0], d[:, 1])[t]; B.append(c)
    t, X, Y = t[inside], X[inside], Y[inside]; B = [np.clip(c[inside], 0, 1) for c in B]; sm = B[0] + B[1] + B[2]; B = [c / sm for c in B]; at = Y * bw + X; uv = [np.clip(sum(B[i] * Q[t, i, r] for i in range(3)), Q[..., r].min(1)[t] - .5, Q[..., r].max(1)[t] + .5) for r in (0, 1)]
    al = T[np.clip(uv[1].round().astype(int), 0, th - 1), np.clip(uv[0].round().astype(int), 0, tw - 1), 3]
    for g in (np.arange(len(at))[::-1], np.nonzero(al > 100)[0]): mx[at[g]] = uv[0][g]; my[at[g]] = uv[1][g]      # first triangle holds a pixel, a later painted one takes it: where a mesh folds over itself its empty parts hide nothing
    return mx.reshape(bh, bw), my.reshape(bh, bw)
class Rig:
    def __init__(s, path):
        s.d = json.load(open(path, encoding='utf-8')); s.dir = os.path.join(os.path.dirname(path), s.d['skeleton'].get('images', './images/')); s.B = s.d['bones']; s.ix = {b['name']: i for i, b in enumerate(s.B)}; s.par = [s.ix[b['parent']] if 'parent' in b else -1 for b in s.B]; s.tex = {}
    def img(s, n):
        if n not in s.tex: a = np.asarray(Image.open(os.path.join(s.dir, n + '.png')).convert('RGBA')).astype(np.float32); a = a.copy(); a[..., :3] *= a[..., 3:] / 255; s.tex[n] = a
        return s.tex[n]
    def pose(s, anim, t, mix=None, only=None):      # only = set of bone numbers (with all their parents): the rest is skipped, much faster
        def loc(an, t):
            A = s.d['animations'].get(an, {}).get('bones', {}); L = []
            for bi, b in enumerate(s.B):
                if only is not None and bi not in only: L.append([0, 0, 0, 1, 1]); continue
                a = A.get(b['name'], {}); r = track(a.get('rotate'), t, ['angle'], [0])[0]; x, y = track(a.get('translate'), t, ['x', 'y'], [0, 0]); sx, sy = track(a.get('scale'), t, ['x', 'y'], [1, 1]); L.append([b.get('x', 0) + x, b.get('y', 0) + y, b.get('rotation', 0) + r, b.get('scaleX', 1) * sx, b.get('scaleY', 1) * sy])
            return np.array(L, float)
        L = loc(anim, t)
        if mix: L = L * (1 - mix[2]) + loc(mix[0], mix[1]) * mix[2]
        W = [None] * len(L)
        def upd(i):
            x, y, r, sx, sy = L[i]; c, n = math.cos(math.radians(r)), math.sin(math.radians(r)); M = np.array([[c * sx, -n * sy, x], [n * sx, c * sy, y], [0, 0, 1]]); W[i] = M if s.par[i] < 0 else W[s.par[i]] @ M
        for i in range(len(L)):
            if only is None or i in only: upd(i)
        s.reach = {}
        if only is not None and not any(s.ix[n] in only for k in s.d.get('ik', []) for n in k['bones']): return W
        for k in sorted(s.d.get('ik', []), key=lambda k: k.get('order', 0)):
            a, b = [s.ix[n] for n in k['bones']]; tx, ty = W[s.ix[k['target']]][:2, 2]; P = np.linalg.inv(W[s.par[a]]); px, py, _ = P @ [tx, ty, 1]; dx, dy = px - L[a][0], py - L[a][1]; l1 = math.hypot(L[b][0], L[b][1]) * L[a][3]; l2 = s.B[b]['length'] * L[b][3] * L[a][3]; D = math.hypot(dx, dy); s.reach[k['name']] = D / (l1 + l2); D = min(max(D, abs(l1 - l2) + .01), l1 + l2 - .01); q = 1 if k.get('bendPositive', True) else -1
            e = math.acos(max(-1, min(1, (D * D - l1 * l1 - l2 * l2) / (2 * l1 * l2)))) * q; L[a][2] = math.degrees(math.atan2(dy, dx) - math.atan2(l2 * math.sin(e), l1 + l2 * math.cos(e))); L[b][2] = math.degrees(e)
            for i in range(a, len(L)):
                if only is None or i in only: upd(i)
        return W
    def draw(s, anim, t, skins, size, origin, scale=1., ss=2, mix=None):
        W = s.pose(anim, t, mix); w, h = size[0] * ss, size[1] * ss; S = np.array([[scale * ss, 0, origin[0] * ss], [0, -scale * ss, origin[1] * ss], [0, 0, 1]]); C = np.zeros((h, w, 4), np.float32); AT = {}
        for k in s.d['skins']:
            if k['name'] == 'default' or k['name'] in skins:
                for sl, v in k['attachments'].items(): AT.setdefault(sl, {}).update(v)
        an = s.d['animations'].get(anim, {}).get('slots', {})
        for sl in s.d['slots']:
            n = sl.get('attachment'); 
            for k in an.get(sl['name'], {}).get('attachment', []):
                if k.get('time', 0) <= t + 1e-6: n = k['name']
            a = AT.get(sl['name'], {}).get(n)
            if not a: continue
            T = s.img(a.get('path', n)); th, tw = T.shape[:2]
            if a.get('type') == 'mesh':
                D = np.float32(outline_points(s, a, sl['bone'], W) @ S[:2, :2].T + S[:2, 2]); U = np.float32(a['uvs']).reshape(-1, 2) * [tw, th]; F = np.array(a['triangles']).reshape(-1, 3); lo = np.maximum(np.floor(D.min(0)).astype(int) - 2, 0); hi = np.minimum(np.ceil(D.max(0)).astype(int) + 3, [w, h])
                if (hi <= lo).any(): continue
                bw, bh = hi - lo; mx, my = flatten(T, D - lo, U, F, bw, bh)
                q = cv2.remap(T, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); box = np.s_[lo[1]:hi[1], lo[0]:hi[0]]      # only the piece's own box is mixed in: same picture, much faster
            else:
                box = np.s_[:, :]; r = math.radians(a.get('rotation', 0)); c, n_ = math.cos(r), math.sin(r); kx, ky = a['width'] / tw * a.get('scaleX', 1), a['height'] / th * a.get('scaleY', 1); A = np.array([[c, -n_, a.get('x', 0)], [n_, c, a.get('y', 0)], [0, 0, 1]]) @ np.array([[kx, 0, -tw / 2 * kx], [0, -ky, th / 2 * ky], [0, 0, 1]]); q = cv2.warpAffine(T, (S @ W[s.ix[sl['bone']]] @ A)[:2], (w, h), flags=cv2.INTER_LINEAR)
            tint = [int((sl.get('color') or 'ffffffff')[i:i + 2], 16) / 255 for i in (0, 2, 4, 6)]; ck = an.get(sl['name'], {}).get('color')      # slot colour: setup value or timeline
            if ck: tint = track([dict(z, time=z.get('time', 0), **{c: int(z['color'][i:i + 2], 16) / 255 for c, i in zip('rgba', (0, 2, 4, 6))}) for z in ck], t, list('rgba'), tint)
            if tint != [1, 1, 1, 1]: q = q * np.float32([tint[0] * tint[3], tint[1] * tint[3], tint[2] * tint[3], tint[3]])
            C[box] = q + C[box] * (1 - q[..., 3:] / 255)
        C = cv2.resize(C, size, interpolation=cv2.INTER_AREA); C[..., :3] /= np.maximum(C[..., 3:] / 255, 1e-3); C[C[..., 3] < 2] = 0; return Image.fromarray(C.clip(0, 255).astype(np.uint8))


def clip_length(rig, clip):
    a = rig.d['animations'][clip]; ts = [0.]
    for grp in ('bones', 'slots'):
        for tl in a.get(grp, {}).values():
            for keys in tl.values(): ts += [k.get('time', 0) for k in keys]
    return max(ts)
def attachments(rig, skins=()):      # slot -> name -> attachment, default skin plus the wanted ones
    at = {}
    for k in rig.d['skins']:
        if k['name'] == 'default' or k['name'] in skins:
            for sl, v in k['attachments'].items(): at.setdefault(sl, {}).update(v)
    return at
def painted(rig):      # every picture of every skin: slot, name, attachment, {bone: vertices it holds as (vertex, x, y, weight)}
    if getattr(rig, '_painted', None) is None:
        o = []
        for k in rig.d['skins']:
            for sl, v in k['attachments'].items():
                for n, a in v.items():
                    u = {}
                    if a.get('type') == 'mesh' and len(a['vertices']) != len(a['uvs']):
                        V, j = a['vertices'], 0
                        for i in range(len(a['uvs']) // 2):
                            c = int(V[j]); j += 1
                            for _ in range(c): u.setdefault(int(V[j]), []).append((i, V[j + 1], V[j + 2], V[j + 3])); j += 4
                    else: u[rig.ix[next(s['bone'] for s in rig.d['slots'] if s['name'] == sl)]] = []
                    o.append((sl, n, a, u))
        rig._painted = o
    return rig._painted
def shown(rig, clip, t):      # slot -> name of the picture on screen at time t (None = nothing)
    A = rig.d['animations'].get(clip, {}).get('slots', {}); o = {}
    for s in rig.d['slots']:
        n = s.get('attachment')
        for k in A.get(s['name'], {}).get('attachment', []):
            if k.get('time', 0) <= t + 1e-6: n = k.get('name')
        o[s['name']] = n
    return o
def seen(rig, clip, t, bone, other=None):      # for each time: is a picture on screen that hangs on this bone (and on the other one, when any picture joins the two)
    P = painted(rig); i, j = rig.ix[bone], rig.ix.get(other); hold = lambda u, b: b in u and (not u[b] or max(q[3] for q in u[b]) > .3); L = [(s, n) for s, n, a, u in P if hold(u, i) and hold(u, j)] if j is not None else []; L = L or [(s, n) for s, n, a, u in P if hold(u, i)]
    if not L: return np.ones(len(t), bool)
    o = []
    for x in t: v = shown(rig, clip, x); o.append(any(v.get(s) == n for s, n in L))
    return np.array(o)
def painted_angle(rig, bone, other):      # degrees between two bones in the painting itself, read from the vertices both hold; None when no picture joins them
    i, j = rig.ix[bone], rig.ix[other]
    for s, n, a, u in painted(rig):
        if i in u and j in u and u[i] and u[j]:
            p = {q[0]: q[1:3] for q in u[i]}; r = {q[0]: q[1:3] for q in u[j]}; k = sorted(set(p) & set(r))
            if len(k) >= 3: A = np.array([p[x] for x in k], float); B = np.array([r[x] for x in k], float); A -= A.mean(0); B -= B.mean(0); return math.degrees(math.atan2((A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]).sum(), (A * B).sum()))
    return None
_w = {}
def outline_points(rig, a, slot_bone, W):      # world positions of a mesh's vertices or a region's corners
    if a.get('type') == 'mesh':
        V, j = a['vertices'], 0
        if len(V) == len(a['uvs']):      # unweighted mesh
            return np.array([(W[rig.ix[slot_bone]] @ [V[i], V[i + 1], 1])[:2] for i in range(0, len(V), 2)])
        if id(a) not in _w:      # vertex, bone, x, y, 1 with the weight worked in; read once, then fast
            I, J, Q = [], [], []
            for i in range(len(a['uvs']) // 2):
                c = int(V[j]); j += 1
                for _ in range(c): I.append(i); J.append(int(V[j])); Q.append([V[j + 1] * V[j + 3], V[j + 2] * V[j + 3], V[j + 3]]); j += 4
            _w[id(a)] = np.array(I), np.array(J), np.array(Q, float), a      # keeping the mesh stops its id from being given to another rig's mesh
        I, J, Q, _ = _w[id(a)]; q = np.einsum('nij,nj->ni', np.asarray(W)[J][:, :2], Q); n = len(a['uvs']) // 2
        return np.stack([np.bincount(I, q[:, k], n) for k in (0, 1)], 1)
    if 'width' not in a: return np.zeros((0, 2))
    r = math.radians(a.get('rotation', 0)); c, n = math.cos(r), math.sin(r); w, h = a['width'] / 2 * a.get('scaleX', 1), a['height'] / 2 * a.get('scaleY', 1)
    return np.array([(W[rig.ix[slot_bone]] @ [a.get('x', 0) + c * x - n * y, a.get('y', 0) + n * x + c * y, 1])[:2] for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))])
def bounds(rig, clip, skins=(), n=12):      # box round everything drawn during the clip
    at = attachments(rig, skins); T = clip_length(rig, clip); P = []
    for i in range(n):
        W = rig.pose(clip, T * i / n)
        for sl in rig.d['slots']:
            a = at.get(sl['name'], {}).get(sl.get('attachment'))
            if a: P.append(outline_points(rig, a, sl['bone'], W))
    P = np.vstack(P); return P.min(0), P.max(0)
def camera(rig, clip, height, skins=()):      # size, origin, scale with a 4% margin
    lo, hi = bounds(rig, clip, skins); k = height * .92 / (hi[1] - lo[1]); w = int((hi[0] - lo[0]) * k + height * .08); w += w % 2
    return (w, height), (height * .04 - lo[0] * k, height * .96 + lo[1] * k), k
def complain(rig):
    v = str(rig.d['skeleton'].get('spine', '')); out = []
    if v and not v.startswith('3.8'): out.append(f'made by Spine {v}; this player reads 3.8 key names only')
    if rig.d.get('transform'): out.append('transform constraints are ignored')
    if rig.d.get('path'): out.append('path constraints are ignored')
    if any('deform' in a for a in rig.d.get('animations', {}).values()): out.append('deform timelines are ignored')
    if any(s.get('blend', 'normal') != 'normal' for s in rig.d['slots']): out.append('glow (additive) slots are drawn as plain pictures')
    for m in out: print('WARNING:', m)
_r = {}
def _one(job):
    cv2.setNumThreads(1)
    path, clip, t, skins, size, org, k, f = job
    if path not in _r: _r[path] = Rig(path)
    _r[path].draw(clip, t, skins, size, org, k, 1).save(f); return f
def render(path, clip, out, frames=28, height=900, skins=(), workers=4):
    from multiprocessing import Pool
    r = Rig(path); complain(r); T = clip_length(r, clip); size, org, k = camera(r, clip, height, skins); os.makedirs(out, exist_ok=True)
    old = [f for f in os.listdir(out) if f.endswith('.png')]
    if old: raise SystemExit(f'ERROR: {out} already holds {len(old)} PNG files; give an empty folder')
    with Pool(workers) as p: return p.map(_one, [(path, clip, T * i / frames, tuple(skins), size, org, k, os.path.join(out, f'{i:03d}.png')) for i in range(frames)]), T
def on_grey(f, h=None):
    im = Image.open(f); im = Image.alpha_composite(Image.new('RGBA', im.size, (110, 122, 138, 255)), im).convert('RGB'); return im.resize((round(im.width * h / im.height), h), Image.LANCZOS) if h else im
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('rig'); p.add_argument('clip'); p.add_argument('--out', required=True); p.add_argument('--frames', type=int, default=28); p.add_argument('--height', type=int, default=900); p.add_argument('--skins', default=''); p.add_argument('--gif'); p.add_argument('--sheet'); a = p.parse_args()
    names = list(Rig(a.rig).d['animations'])
    if a.clip not in names: raise SystemExit(f'ERROR: no clip {a.clip}; this rig has {names}')
    fs, T = render(a.rig, a.clip, a.out, a.frames, a.height, [s for s in a.skins.split(',') if s])
    print(f'{len(fs)} frames, clip {T:.3f} s, {1000 * T / len(fs):.1f} ms each')
    if a.gif:
        ms = 1000 * T / len(fs)
        if abs(ms - round(ms / 10) * 10) > .6: print(f'NOTE: GIF time runs in steps of 10 ms; {ms:.1f} ms per frame plays at a slightly wrong speed. Better frame counts:', [n for n in range(10, 90) if abs(1000 * T / n - round(100 * T / n) * 10) < .3 and 1000 * T / n >= 20][:8])
        I = [on_grey(f, 640) for f in fs]; I[0].save(a.gif, save_all=True, append_images=I[1:], duration=max(20, round(ms / 10) * 10), loop=0)
    if a.sheet:
        I = [on_grey(f, 420) for f in fs]; c = 7; w, h = I[0].size; S = Image.new('RGB', (w * c, h * -(-len(I) // c)))
        for i, im in enumerate(I): S.paste(im, (w * (i % c), h * (i // c)))
        S.save(a.sheet)
