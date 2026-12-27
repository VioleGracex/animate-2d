#!/usr/bin/env python3
"""Set the soles flat on the floor.   python ground_feet.py RIG.json [CLIP] --out NEW.json [--check] [--most 18]

Shoes drawn in three-quarter view have the heel higher than the toe, and the far shoe is often drawn higher than the near one. On a floor line that reads as floating.
For every foot: find the moment it carries weight (a standing clip: the first frame; a walk: the middle of its time on the ground), find the line the shoe would rest on,
turn the shoe onto that line round the ankle and bring it down to the floor (y = 0). The turn fades out at the ankle, the height fades out along the shin. Bones, clips and pictures stay as they are.
--check only measures. Exit 1 when a sole is off by more than 0.6 % of her height or 3 degrees."""
import argparse, json, math, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spine_play as P
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))


def feet(rig): return [b['name'] for b in rig.B if b['name'].startswith('foot')]
def vertices(rig, a):      # mesh vertices as (index of x in the list, [(bone, index, weight)]) and the same as flat arrays; read once per rig
    C = rig.__dict__.setdefault('verts', {})
    if id(a) not in C:
        v, k, L = a['vertices'], 0, []
        for _ in range(len(a['uvs']) // 2): c = v[k]; L.append((k + 1, [(v[k + 1 + 4 * j], k + 2 + 4 * j, v[k + 4 + 4 * j]) for j in range(c)])); k += 1 + 4 * c
        f = [(n, b, i, w) for n, (_, q) in enumerate(L) for b, i, w in q]; C[id(a)] = L, *(np.array(z) for z in zip(*f))
    return C[id(a)]
def meshes(rig, clip, t, foot):      # (attachment, slot, vertices, share of this foot) of the pictures on screen that hang on this foot
    now, o = P.shown(rig, clip, t), []; i = rig.ix[foot]; own = [i] + [k for k, p in enumerate(rig.par) if p == i]
    for sk in rig.d['skins']:
        for sl, at in sk['attachments'].items():
            for n, a in at.items():
                if now.get(sl) != n or a.get('type') != 'mesh' or len(a['vertices']) == len(a['uvs']): continue
                L, N, B, I, w = vertices(rig, a); w = np.bincount(N, w * np.isin(B, own), len(L))
                if w.max() > .5: o.append((a, sl, L, w))
    return o
def spots(rig, a, W):
    L, N, B, I, w = vertices(rig, a); v = np.array(a['vertices'], float); M = np.array(W)[B]; p = (M[:, :2, 0] * v[I][:, None] + M[:, :2, 1] * v[I + 1][:, None] + M[:, :2, 2]) * w[:, None]
    return np.stack([np.bincount(N, p[:, c], len(L)) for c in (0, 1)], 1)
def profile(rig, clip, t, foot):      # lowest painted point per column of this shoe: x, y in rig units
    W = rig.pose(clip, t); M = meshes(rig, clip, t, foot); ax, ay = W[rig.ix[foot]][:2, 2]; best = {}
    for a, sl, L, w in M:
        D = spots(rig, a, W); q = D[w > .5]; x0, x1 = q[:, 0].min() - 3, q[:, 0].max() + 3; y0 = q[:, 1].min() - 6; T = rig.img(a.get('path', next(n for s in rig.d['skins'] for n, b in s['attachments'].get(sl, {}).items() if b is a)))
        w_, h_ = int(x1 - x0) * 2, int(ay + 12 - y0) * 2
        if w_ < 4 or h_ < 4: continue
        S = (D - [x0, ay + 12]) * [2, -2]; F = np.array(a['triangles']).reshape(-1, 3);      # only the shoe's own triangles
        mx, my = P.flatten(T, np.float32(S), np.float32(a['uvs']).reshape(-1, 2) * [T.shape[1], T.shape[0]], F[(w[F] > .3).any(1)], w_, h_); A = P.cv2.remap(T, mx, my, P.cv2.INTER_LINEAR, borderMode=P.cv2.BORDER_CONSTANT)[..., 3] > 128
        for c in np.where(A.any(0))[0]: y = ay + 12 - (h_ - A[::-1, c].argmax()) / 2; best[c + int(2 * x0)] = min(y, best.get(c + int(2 * x0), 1e9))
    if len(best) < 8: return None
    x = np.array(sorted(best)); return x / 2, np.array([best[k] for k in x])
def rest(x, y):      # the lower edge of the shoe's outline that lies under its middle: height at the middle, slope in degrees
    H = []
    for p in zip(x, y):
        while len(H) > 1 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) <= 0: H.pop()
        H.append(p)
    m = (x[0] + x[-1]) / 2; a, b = next((a, b) for a, b in zip(H, H[1:]) if b[0] >= m); return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
def weight_time(rig, clip, foot, H):      # when does it carry weight
    K = rig.d['animations'][clip].get('bones', {}).get(foot, {})
    if not any(len({json.dumps({n: v for n, v in k.items() if n in ('x', 'y', 'angle')}, sort_keys=True) for k in q}) > 1 for q in K.values()): return 0.      # it never moves: a standing clip
    n = P.clip_length(rig, clip); T = np.linspace(0, n, 25)[:-1]; pr = [profile(rig, clip, t, foot) for t in T]; low = np.array([p[1].min() if p else 1e9 for p in pr]); ang = np.array([math.degrees(math.atan2(*rig.pose(clip, t)[rig.ix[foot]][[1, 0], 0])) for t in T])
    if not (low < 1e8).any() or np.ptp(low[low < 1e8]) < .02 * H and np.ptp(ang) < 6: return 0.
    k = np.where(low < low.min() + .012 * H)[0]; return float(T[k[np.argmin(abs(ang[k] - np.median(ang[k])))]])
def measure(rig, clip, foot, H, t=None):
    t = weight_time(rig, clip, foot, H) if t is None else t; p = profile(rig, clip, t, foot)
    return None if p is None else (t, float(p[1].min()), rest(*p), p)


def lift(rig, clip, f, floor=0.):      # a flat sole reaches lower than a tilted one: raise the foot on the keys where it would sink in
    K = rig.d['animations'][clip].get('bones', {}).get(f, {}).get('translate', []); n = 0
    for k in K:
        p = profile(rig, clip, k.get('time', 0), f); d = floor - float(p[1].min()) if p else 0
        if d > .75: k['y'] = round(k.get('y', 0) + d, 2); n += 1
    return n
def ground(rig, clip, most=18., floor=0., log=print):      # changes rig.d in place, returns what was moved
    lo, hi = P.bounds(rig, clip); H = float(hi[1] - lo[1]); done = []
    for f in feet(rig):
        when = weight_time(rig, clip, f, H)
        for turn in range(3):      # the shoe's outline changes a little when it is turned: a second look
            m = measure(rig, clip, f, H, when)
            if m is None: log(f'LOOK  {f}: no mesh hangs on it, nothing to set'); break
            t, low, sl, _ = m; W = rig.pose(clip, t); A = W[rig.ix[f]][:2, 2]
            if turn == 0: first = (low, sl, t)
            if abs(sl) < .4 and abs(low - floor) < .4: break
            r = math.radians(-max(-most, min(most, sl))); R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]]); hgt = max(20., A[1] - low); todo = []
            for a, sl_, L, w in meshes(rig, clip, t, f):
                D = spots(rig, a, W); near = np.ones(len(D)); own = w > .5
                if any((spots(rig, a, W)[ww > .5]).size for g in feet(rig) if g != f for aa, _, _, ww in meshes(rig, clip, t, g) if aa is a):      # both legs in one picture: only this side
                    g = next(g for g in feet(rig) if g != f); bx = W[rig.ix[g]][0, 2]; mid = (A[0] + bx) / 2; near = (D[:, 0] < mid) if A[0] < bx else (D[:, 0] >= mid)
                k = (1 - sm(A[1] - .35 * hgt, A[1] + .25 * hgt, D[:, 1])) * near; N = D + ((D - A) @ R.T - D + A) * k[:, None]; todo.append((a, L, D, N, near))
            for a, L, D, N, near in todo:
                N = N.copy(); fade = (1 - sm(A[1], A[1] + 1.6 * hgt, D[:, 1])) * near
                if turn: N[:, 1] += (floor - low) * fade
                for (_, bones), d in zip(L, N - D):
                    if abs(d).max() < 1e-4: continue
                    for b, k_, w_ in bones: e = np.linalg.solve(W[b][:2, :2], d); a['vertices'][k_] = round(a['vertices'][k_] + float(e[0]), 3); a['vertices'][k_ + 1] = round(a['vertices'][k_ + 1] + float(e[1]), 3)
        m = measure(rig, clip, f, H, when)
        if m: done.append((f, first, (m[1], m[2])))
        n = lift(rig, clip, f, floor)
        if n: log(f'ok    {f}: {n} keys of {clip} raised, the flat sole would have gone through the floor there')
    return H, done


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('rig'); ap.add_argument('clip', nargs='?'); ap.add_argument('--out'); ap.add_argument('--check', action='store_true'); ap.add_argument('--most', type=float, default=18.); a = ap.parse_args(); r = P.Rig(a.rig); c = a.clip or next(iter(r.d['animations'])); bad = 0
    if a.check:
        lo, hi = P.bounds(r, c); H = float(hi[1] - lo[1])
        for f in feet(r):
            m = measure(r, c, f, H)
            if m: ok = abs(m[1]) < .006 * H and abs(m[2]) < 3; bad += not ok; print(f"{'ok   ' if ok else 'FAULT'} {f}: at {m[0]:.2f} s the sole is {m[1]:+.1f} units from the floor and tilted {m[2]:+.1f} degrees")
        sys.exit(1 if bad else 0)
    if not a.out: sys.exit('--out NEW.json is needed (never write over an approved rig)')
    H, D = ground(r, c, a.most)
    for f, (l0, s0, t), (l1, s1) in D: print(f"{'ok   ' if abs(l1) < .006 * H and abs(s1) < 3 else 'LOOK '} {f} (at {t:.2f} s): {l0:+.1f} units, {s0:+.1f} degrees -> {l1:+.1f} units, {s1:+.1f} degrees")
    json.dump(r.d, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('wrote', a.out)
