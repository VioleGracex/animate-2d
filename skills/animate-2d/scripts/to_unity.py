#!/usr/bin/env python3
"""Hand a finished rig to Unity's own 2D Animation bones (Sprite Skin), without the Spine runtime.

python to_unity.py RIG.json --out FOLDER [--name Pip] [--skins outfit/a,weapon/b] [--fps 30]

FOLDER gets NAME.rig2d.json, the pictures, and Editor/Rig2DImporter.cs. Copy FOLDER into the Assets of a Unity 6 project that has the
2D Animation package, select NAME.rig2d.json, then Tools > 2D Rig > Import selected. You get a prefab with bones, one Sprite Skin per picture,
every clip as a normal Animation Clip, and an Animator Controller.

The foot and hand targets (IK) are worked out here and written into the clips as plain bone keys, so nothing has to be solved in the game.
NAME.rig2d.json is plain and engine-neutral: bones, meshes, weights and clips as numbers. Any other tool can be fed from it.
Not carried over: events, deform and draw-order timelines, transform and path constraints. The tool says so when a rig uses them."""
import argparse, json, math, os, shutil, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import spine_play as P
def parts(W):      # world matrices -> x, y, turn, scale x, scale y
    return [W[0, 2], W[1, 2], math.degrees(math.atan2(W[1, 0], W[0, 0])), math.hypot(W[0, 0], W[1, 0]), np.linalg.det(W[:2, :2]) / max(1e-9, math.hypot(W[0, 0], W[1, 0]))]
def locals_(rig, W): return [parts(W[i] if p < 0 else np.linalg.inv(W[p]) @ W[i]) for i, p in enumerate(rig.par)]
def rigid(a, b, w):      # turn and move that carries points a onto b
    ma, mb = (np.average(q, 0, w) for q in (a, b)); H = ((a - ma) * w[:, None]).T @ (b - mb); t = math.atan2(H[0, 1] - H[1, 0], H[0, 0] + H[1, 1]); c, s = math.cos(t), math.sin(t); M = np.eye(3); M[:2, :2] = [[c, -s], [s, c]]; M[:2, 2] = mb - M[:2, :2] @ ma; return M
def bind(a):      # one still position per vertex, and per bone the matrix from there into the bone: fitted, because a second pair of arms was painted in another pose than the rest
    v, k, O = a['vertices'], 0, []
    for _ in range(len(a['uvs']) // 2): c = v[k]; O.append([(v[k + 1 + 4 * j], v[k + 2 + 4 * j], v[k + 3 + 4 * j], v[k + 4 + 4 * j]) for j in range(c)]); k += 1 + 4 * c
    n = len(O); bones = sorted({q[0] for o in O for q in o}); X = {b: np.full((n, 2), np.nan) for b in bones}; w = {b: np.zeros(n) for b in bones}
    for i, o in enumerate(O):
        for b, x, y, g in o: X[b][i] = x, y; w[b][i] = g
    first = max(bones, key=lambda b: w[b].sum()); M = {first: np.eye(3)}      # M: bone -> still space
    while len(M) < len(bones):
        best = max(((np.minimum(w[p], w[b]).sum(), p, b) for p in M for b in bones if b not in M), key=lambda q: q[0]); g, p, b = best
        both = np.minimum(w[p], w[b]); s = both > 0
        M[b] = M[p] @ rigid(X[b][s], X[p][s], both[s]) if s.sum() > 1 else M[p]
    V = lambda: sum(np.nan_to_num(X[b] @ M[b][:2, :2].T + M[b][:2, 2]) * w[b][:, None] for b in bones)
    for _ in range(12):
        S = V()
        for b in bones:
            s = w[b] > 0
            if b != first and s.sum() > 1: M[b] = rigid(X[b][s], S[s], w[b][s])
    S = V(); off = max(float((np.hypot(*(np.nan_to_num(X[b] @ M[b][:2, :2].T + M[b][:2, 2]) - S).T) * w[b]).max()) for b in bones)
    return S, bones, {b: np.linalg.inv(M[b]) for b in bones}, O, off
def thin(T, Y, tol):      # keep only the keys a straight line cannot replace
    keep = {0, len(T) - 1}; todo = [(0, len(T) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        e = np.abs(Y[a:b + 1] - np.interp(T[a:b + 1], [T[a], T[b]], [Y[a], Y[b]])); k = int(e.argmax())
        if e[k] > tol: keep.add(a + k); todo += [(a, a + k), (a + k, b)]
    k = sorted(keep); return k if len(k) > 2 or abs(Y[0] - Y[-1]) > tol else [0]
def bake(rig, name, skins, fps):
    r3 = lambda q: [round(float(x), 4) for x in q]; rest = rig.pose('', 0); bones = [dict(name=b['name'], parent=p, at=r3(l), length=b.get('length', 0)) for b, p, l in zip(rig.B, rig.par, locals_(rig, rest))]
    AT = P.attachments(rig, skins); pics, worst = [], 0.
    for order, sl in enumerate(rig.d['slots']):
        for n, a in AT.get(sl['name'], {}).items():
            im = a.get('path', n); th, tw = rig.img(im).shape[:2]
            if a.get('type') == 'mesh':
                if len(a['vertices']) == len(a['uvs']): S = np.array(a['vertices'], float).reshape(-1, 2); B, I = [rig.ix[sl['bone']]], {rig.ix[sl['bone']]: np.eye(3)}; O = [[(B[0], 0, 0, 1.)]] * len(S)
                else: S, B, I, O, off = bind(a); worst = max(worst, off)
                uv = np.array(a['uvs'], float).reshape(-1, 2); F = a['triangles']
            elif a.get('type', 'region') == 'region':
                c, s = (f(math.radians(a.get('rotation', 0))) for f in (math.cos, math.sin)); w, h = a['width'] * a.get('scaleX', 1) / 2, a['height'] * a.get('scaleY', 1) / 2; q = np.array([[-w, -h], [w, -h], [w, h], [-w, h]]); S = q @ np.array([[c, s], [-s, c]]) + [a.get('x', 0), a.get('y', 0)]; uv = np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float); F = [0, 1, 2, 0, 2, 3]; B = [rig.ix[sl['bone']]]; I = {B[0]: np.eye(3)}; O = [[(B[0], 0, 0, 1.)]] * 4
            else: continue
            G, W = [], []
            for o in O: o = sorted(o, key=lambda q: -q[3])[:4]; t = sum(q[3] for q in o); G += [B.index(q[0]) for q in o] + [0] * (4 - len(o)); W += [q[3] / t for q in o] + [0.] * (4 - len(o))
            tint = sl.get('color') or 'ffffffff'
            pics.append(dict(slot=sl['name'], name=n, image=im, order=order, shown=sl.get('attachment') == n, color=[int(tint[i:i + 2], 16) / 255 for i in (0, 2, 4, 6)], vertices=r3(S.ravel()), uvs=[round(float(q), 6) for q in np.stack([uv[:, 0], 1 - uv[:, 1]], 1).ravel()], triangles=F, bones=B, binds=[round(float(q), 6) for b in B for q in I[b][:2].ravel()], index=G, weight=r3(W)))
    clips = []
    for c, A in rig.d['animations'].items():
        n = P.clip_length(rig, c); T = np.linspace(0, n, max(2, round(n * fps) + 1)); L = np.array([locals_(rig, rig.pose(c, t)) for t in T]); L[..., 2] = np.degrees(np.unwrap(np.radians(L[..., 2]), axis=0)); tr = []
        for i in range(len(rig.B)):
            for j, tol in enumerate((.05, .05, .05, .0005, .0005)):
                Y = L[:, i, j]; k = thin(T, Y, tol)
                if len(k) > 1 or abs(Y[0] - bones[i]['at'][j]) > tol: tr.append(dict(bone=i, what=j, time=r3(T[k]), value=r3(Y[k])))
        sw = [dict(picture=i, time=[0.] * (not K or K[0].get('time', 0) > 0) + [round(k.get('time', 0), 4) for k in K], on=[int(p['shown'])] * (not K or K[0].get('time', 0) > 0) + [int(k['name'] == p['name']) for k in K]) for i, p in enumerate(pics) for K in [A.get('slots', {}).get(p['slot'], {}).get('attachment')] if K]
        co = [dict(picture=i, time=[round(k.get('time', 0), 4) for k in K], rgba=[int(k['color'][q:q + 2], 16) / 255 for k in K for q in (0, 2, 4, 6)]) for i, p in enumerate(pics) for K in [A.get('slots', {}).get(p['slot'], {}).get('color')] if K]
        clips.append(dict(name=c, length=round(n, 4), loop=c == 'Loop' or bool(np.abs(L[0, :, [0, 1, 3, 4]] - L[-1, :, [0, 1, 3, 4]]).max() < .5 and np.abs((L[0, :, 2] - L[-1, :, 2] + 180) % 360 - 180).max() < .5), tracks=tr, switches=sw, colors=co))
    return dict(format='rig2d 1', name=name, unitsPerPixel=.01, bones=bones, pictures=pics, clips=clips), worst
def lost(rig): return [w for w, t in (('transform constraints', rig.d.get('transform')), ('path constraints', rig.d.get('path')), *((f'{c}: {k}', a.get(k)) for c, a in rig.d['animations'].items() for k in ('events', 'deform', 'drawOrder', 'draworder', 'ik'))) if t]
if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('rig'); ap.add_argument('--out', required=True); ap.add_argument('--name'); ap.add_argument('--skins', default=''); ap.add_argument('--fps', type=float, default=30); a = ap.parse_args()
    rig = P.Rig(a.rig); name = a.name or os.path.splitext(os.path.basename(a.rig))[0]; skins = [s for s in a.skins.split(',') if s]; have = [s['name'] for s in rig.d['skins']]
    if any(s not in have for s in skins): sys.exit(f'no such skin; this rig has {have}')
    d, off = bake(rig, name, skins, a.fps); os.makedirs(f'{a.out}/images', exist_ok=True); os.makedirs(f'{a.out}/Editor', exist_ok=True)
    json.dump(d, open(f'{a.out}/{name}.rig2d.json', 'w', encoding='utf-8'), separators=(',', ':'))
    for im in {p['image'] for p in d['pictures']}: q = f'{a.out}/images/{im}.png'; os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copyfile(os.path.join(rig.dir, im + '.png'), q)
    shutil.copyfile(f'{HERE}/unity/Rig2DImporter.cs', f'{a.out}/Editor/Rig2DImporter.cs')
    print(f"{'ok   ' if off < 2.5 else 'LOOK '} {len(d['bones'])} bones, {len(d['pictures'])} pictures, {len(d['clips'])} clips; weights carried over to within {off:.2f} pixels"); [print('LOOK  not carried over:', w) for w in lost(rig)]
    if len(have) > 1 and not skins: print('LOOK  only the default skin is in it; others:', [h for h in have if h != 'default'])
    print('wrote', f'{a.out}/{name}.rig2d.json')
