#!/usr/bin/env python3
"""A character that really turns: painted views on ONE skeleton, bent into each other, with steps, a leading head and trailing cloth.

python turn.py build TURN.json --out FOLDER      rig with Turn360 (loop), TurnLeft, TurnRight and one Idle per view
python turn.py look  TURN.json --out PICTURE     every view put together, joints drawn in: do this first
python turn.py check FOLDER/NAME.json            missing parts, sliding feet, drawings that pop, loop

How it works (references/turn_360.md has the whole recipe):
- Every view is bound to the skeleton at ITS OWN joints. Between two views the skeleton stands between their joints, so both drawings
  are bent to the same body at the moment one replaces the other.
- The middle of head, chest and skirt slides sideways as the surface turns, the edges stay: that is what reads as a turn.
- Head, chest, hips and each foot have their own turning angle. A planted foot stays planted; it changes view only while it is in the air.
Needs numpy, scipy, Pillow. Spine 3.8 JSON."""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turn_head

SIDES = 'lr'; PAR = 'ab'
SLOTS = ['back', 'arm_l_far', 'arm_r_far', 'leg_l_far', 'leg_r_far', 'leg_l', 'leg_r', 'jacket_far', 'body', 'neck', 'arm_l_mid', 'arm_r_mid', 'jacket', 'neck_front', 'bow', 'arm_l_near', 'arm_r_near', 'face', 'hair']
smooth = lambda u: (lambda u: u * u * (3 - 2 * u))(np.clip(u, 0, 1))
sind = lambda a: np.sin(np.radians(a)); cosd = lambda a: np.cos(np.radians(a))
near = lambda a: (a + 180) % 360 - 180      # -180..180


# ---------------------------------------------------------------- pictures
def box(m):
    r, c = np.where(m.any(1))[0], np.where(m.any(0))[0]
    return c[0], r[0], c[-1] + 1, r[-1] + 1
def two(a, n=2):      # the biggest separate shapes of a layer, left one first
    lab, k = nd.label(a[..., 3] > 40)
    if not k: return []
    size = nd.sum_labels(np.ones(lab.shape), lab, range(1, k + 1)); keep = [i + 1 for i in np.argsort(-size)[:n] if size[i] > .15 * size.max()]
    keep.sort(key=lambda i: np.where(lab == i)[1].mean()); own = nd.grey_dilation(np.where(np.isin(lab, keep), lab, 0), size=5)
    return [np.dstack([a[..., :3], a[..., 3] * (own == i)]) for i in keep]
def split_legs(a):      # two legs painted together: cut at the gap, straight up from the crotch (the skirt covers that part)
    m = a[..., 3] > 60; x0, y0, x1, y1 = box(m); ys = range(y0, y1); gap = {}
    for y in ys:
        r = np.where(m[y])[0]; g = np.where(np.diff(r) > 3)[0]
        if len(g): k = g[np.argmax(np.diff(r)[g])]; gap[y] = (r[k] + r[k + 1]) / 2
    if len(gap) < .25 * (y1 - y0): return None
    top = min(gap); xs = np.array([gap.get(y, np.nan) for y in range(top, y1)]); ok = ~np.isnan(xs); xs = np.interp(np.arange(len(xs)), np.where(ok)[0], xs[ok]); xs = nd.gaussian_filter1d(xs, 4)
    cut = np.full(a.shape[0], xs[0]); cut[top:y1] = xs; cut[y1:] = xs[-1]; X = np.arange(a.shape[1])[None]; over = np.where(np.arange(a.shape[0]) < top, 10, 0)[:, None]
    A = [a[..., 3] * k for k in (X <= cut[:, None] + over, X > cut[:, None] - over)]
    for i in (0, 1):      # a scrap that hangs on no leg belongs to the other shoe
        lab, k = nd.label(A[i] > 8); size = nd.sum_labels(np.ones(lab.shape), lab, range(1, k + 1)); loose = (lab > 0) & (lab != 1 + int(np.argmax(size))); A[1 - i] = np.where(loose, a[..., 3], A[1 - i]); A[i] = np.where(loose, 0, A[i])
    return [np.dstack([a[..., :3], q]) for q in A]
def resized(a, k):
    f = a.astype(np.float32); f[..., :3] *= f[..., 3:] / 255; s = (max(1, round(a.shape[1] * k)), max(1, round(a.shape[0] * k)))
    f = np.stack([np.asarray(Image.fromarray(f[..., c]).resize(s, Image.LANCZOS)) for c in range(4)], -1); al = np.clip(f[..., 3:], 0, 255)
    return np.dstack([np.where(al > 1, f[..., :3] * 255 / np.maximum(al, 1), 0).clip(0, 255), al])
class View: pass
def load_view(job):
        cfg, base, q = job; H = cfg.get('height', 1035); v = View(); v.name, v.angle, v.q = q['name'], q['angle'] % 360, q; d = os.path.join(base, q['dir']); L = {}
        for n in ('back', 'face', 'blink', 'hair', 'body', 'jacket', 'jacket_far', 'bow', 'arms', 'arm_l', 'arm_r', 'legs', 'leg_l', 'leg_r'):
            f = os.path.join(base, q['files'][n]) if n in q.get('files', {}) else os.path.join(d, n + '.png')
            if os.path.exists(f) and n not in q.get('skip', []): L[n] = np.asarray(Image.open(f).convert('RGBA')).astype(np.float32)
        if 'hair' not in L and 'still' in q: L['hair'] = np.asarray(Image.open(os.path.join(base, q['still'])).convert('RGBA')).astype(np.float32)      # no head of its own (whole heads come from 'heads'): the whole figure gives size and place
        if cfg.get('unspill'): import turn_head; L = {n: turn_head.unspill(a) for n, a in L.items()}
        big = max(a.shape[:2] for a in L.values())      # a piece painted later may come back a little smaller: same frame, so bring it to the same size
        for n, a in L.items():
            if a.shape[:2] != big:
                if abs(a.shape[1] / a.shape[0] / (big[1] / big[0]) - 1) > .01: sys.exit(f'ERROR: {v.name}/{n} has another frame shape than the other pieces; paint it again on the same canvas')
                q_ = resized(a, big[0] / a.shape[0]); o_ = np.zeros((*big, 4), np.float32); hh, ww = min(big[0], q_.shape[0]), min(big[1], q_.shape[1]); o_[:hh, :ww] = q_[:hh, :ww]; L[n] = o_
        every = np.max([a[..., 3] for a in L.values()], 0) > 0; x0, y0, x1, y1 = box(every); L = {n: a[max(0, y0 - 4):y1 + 4, max(0, x0 - 4):x1 + 4] for n, a in L.items()}; first = 'r' if cosd(v.angle) > .1 or (abs(cosd(v.angle)) <= .1 and sind(v.angle) < 0) else 'l'      # who stands on the viewer's left
        order = [first, 'l' if first == 'r' else 'r']
        if 'arms' in L:
            p = two(L.pop('arms')); s = [near_side(v.angle)] if len(p) == 1 else order
            for k, a in zip(s, p): L['arm_' + k] = a
        if 'legs' in L:
            p = split_legs(L['legs']) if 'leg_l' not in L and 'leg_r' not in L else None; whole = L.pop('legs')
            if p:
                for k, a in zip(order, p): L['leg_' + k] = a
            elif 'leg_l' not in L and 'leg_r' not in L: L['leg_' + near_side(v.angle)] = whole
        al = np.max([a[..., 3] for n, a in L.items() if n != 'blink'], 0) > 60; b = box(al); k = H / (b[3] - b[1]); v.scale = k
        v.ox = ((lambda c: (c[0] + c[2]) / 2)(box(L['body'][..., 3] > 60)) if 'axis' not in q else q['axis'] - max(0, x0 - 4)) * k; v.ox -= q.get('shift', 0); v.oy = b[3] * k; v.L = {n: resized(a, k) for n, a in L.items()}; v.chin = cfg.get('chin') if 'still' in q else None; joints(v, H); return v
def load(cfg, base):
    from multiprocessing import Pool
    with Pool(min(4, len(cfg['views']))) as pool: V = pool.map(load_view, [(cfg, base, q) for q in cfg['views']])
    V.sort(key=lambda v: v.angle); step = 360 / len(V)
    if len(V) % 2 or any(abs(near(v.angle - i * step)) > 1 for i, v in enumerate(V)): sys.exit('ERROR: give an even number of views at equal steps, starting at 0 (front)')
    return V
def near_side(a): return 'l' if sind(a) > 0 else 'r'      # 90 = she looks to the viewer's left, we see HER left side


# ---------------------------------------------------------------- joints of one view, y up, 0 on the floor
def rows(v, a, y0, y1):      # middle and half width of a picture between two heights
    r0, r1 = int(round(v.oy - y1)), int(round(v.oy - y0)); m = a[max(0, r0):max(r0 + 1, r1), :, 3] > 90; e = [(c[0], c[-1]) for c in (np.where(r)[0] for r in m) if len(c)]
    if not e: return None
    e = np.array(e, float); l, r = np.median(e[:, 0]) - v.ox, np.median(e[:, 1]) - v.ox
    return l, r
def line_at(v, a, f0, f1=None):      # middle of a limb at a share of its height
    b = box(a[..., 3] > 90); y = v.oy - b[1] - f0 * (b[3] - b[1]); l, r = rows(v, a, y - 4, y + 4); return np.array([(l + r) / 2, y])
def joints(v, H):
    L, J = v.L, {}; q = v.q.get('joints', {}); hb = box(np.maximum(L['hair'][..., 3], L['face'][..., 3] if 'face' in L else 0) > 90); behind = cosd(v.angle) < -.1; chin = box(L['face'][..., 3] > 90)[3] if 'face' in L and not behind else hb[3] - .02 * H
    if v.chin: chin = v.oy - v.chin
    if behind and 'face' in L: L['face'] = L['face'].copy(); L['face'][int(chin - .012 * H):] = 0      # from behind the neck goes into the collar, never over it
    J['chin'] = v.oy - chin; top = v.oy - hb[1]; g = lambda f: J['chin'] * (1 - f)
    up = L.get('jacket', L['body']); l, r = rows(v, np.maximum(np.maximum(up, L['body']), L.get('jacket_far', 0)), g(.22), g(.30)); J['neck'] = np.array([sum(rows(v, up, g(.05), g(.09)) or (l, r)) / 2, g(.03)]); J['chest'] = np.array([(l + r) / 2, g(.24)]); J['chest_e'] = (l, r)
    y = max(v.oy - box(up[..., 3] > 90)[3], g(.44)) if 'jacket' in L else g(.38); l, r = rows(v, up, y + 8, y + 30); J['hem_e'] = (l, r); J['hem'] = np.array([(l + r) / 2, y + 20])
    l, r = rows(v, L['body'], g(.42), g(.46)); J['waist_e'] = (l, r); J['waist'] = np.array([(l + r) / 2, g(.42)]); sk = box(L['body'][..., 3] > 90); y = v.oy - sk[3]; l, r = rows(v, L['body'], y + 10, y + 30); J['skirt_e'] = (l, r); J['skirt'] = np.array([(l + r) / 2, y + 45]); J['skirt_y'] = y
    cl = np.maximum(up[..., 3], L['body'][..., 3]); rim = v.oy - box(cl > 90)[1]; l, r = rows(v, np.dstack([cl] * 4), rim - 26, rim - 4); J['collar'] = np.array([(l + r) / 2, g(.03)])
    if 'bow' in L: b = box(L['bow'][..., 3] > 90); J['bow'] = np.array([(b[0] + b[2]) / 2 - v.ox, g(.03) - 14])
    ym = J['chin'] + .45 * (top - J['chin']); hm = np.maximum(L['hair'][..., 3], L['face'][..., 3] if 'face' in L else 0); hm = np.dstack([hm] * 4); l, r = rows(v, hm, ym - 20, ym + 60); J['head_e'] = (l, r); J['head'] = np.array([(l + r) / 2, ym]); J['tip'] = np.array([(l + r) / 2, J['chin'] + .10 * (top - J['chin'])])
    for s in SIDES:
        if 'arm_' + s in L:
            a = L['arm_' + s]; J['shoulder_' + s], J['elbow_' + s], J['wrist_' + s], J['finger_' + s] = (line_at(v, a, f) for f in (.12, .45, .72, .97))
        if 'leg_' + s in L:
            a = L['leg_' + s]; m = a[..., 3] > 90; b = box(m); foot = v.oy - b[3]; at = lambda y: np.array([sum(rows(v, a, y - 5, y + 5)) / 2, y]); J['ankle_' + s] = at(foot + .085 * J['chin']); J['knee_' + s] = at(foot + .28 * J['chin']); J['thigh_' + s] = at(foot + .47 * J['chin']); J['toe_' + s] = J['ankle_' + s] - [0, 30]
    for k, x in q.items(): J[k] = np.array(x, float)
    v.J = J
def lender(V, i, piece, way):      # the nearest view on this side that has the piece of its own
    return next(V[(i + way * d) % len(V)] for d in range(1, len(V)) if piece in V[(i + way * d) % len(V)].L)
def spread(V, H):      # a table joint -> smooth function of the angle; limbs a view hides are filled in from the neighbours
    n = len(V); keys = [k for k in V[0].J]; T = {}
    if 'bow' in keys:      # from behind the bow is out of sight, but goes on round the chest
        for v in V: v.J.setdefault('bow', np.array([v.J['chest'][0] - .9 * (v.J['chest_e'][1] - v.J['chest_e'][0]) / 2 * sind(v.angle), v.J['neck'][1] - 14]))
    for s in SIDES:
        for part in (('shoulder', 'elbow', 'wrist', 'finger'), ('ankle', 'knee', 'thigh', 'toe')):
            for i, v in enumerate(V):
                if f'{part[0]}_{s}' not in v.J:
                    A_, B_ = (lender(V, i, ('arm_' if part[0] == 'shoulder' else 'leg_') + s, w) for w in (-1, 1)); a, b = A_.J, B_.J; u = ((v.angle - A_.angle) % 360) / (((B_.angle - A_.angle) % 360) or 360); o = 'l' if s == 'r' else 'r'
                    for p in part:
                        if part[0] == 'ankle': v.J[f'{p}_{s}'] = v.J[f'{p}_{o}'] + [-sind(v.angle) * v.q.get('far_leg', 14), 7]      # the far leg stands a little in front of and above the near one
                        else: v.J[f'{p}_{s}'] = a[f'{p}_{s}'] * (1 - u) + b[f'{p}_{s}'] * u
    A = np.append([v.angle for v in V], 360.)
    for k in keys:
        Y = np.array([np.atleast_1d(np.asarray(v.J[k], float)) for v in V] + [np.atleast_1d(np.asarray(V[0].J[k], float))]); T[k] = CubicSpline(A, Y, bc_type='periodic')
    return lambda k, a: T[k](np.asarray(a, float) % 360)


# ---------------------------------------------------------------- skeleton
TREE = [('root', None), ('hip', 'root'), ('torso', 'hip'), ('head', 'torso')]
for g, p in (('chest', 'torso'), ('skirt', 'hip'), ('head', 'head')):
    for k in ('l', 'r', 'a', 'b'): TREE += [(f'{g}_{k}', p), (f'{dict(chest="hem", skirt="skirt_low", head="hair")[g]}_{k}', f'{g}_{k}')]
for k in PAR: TREE.append((f'bow_{k}', f'chest_{k}'))
for s in SIDES: TREE += [(f'up_{s}', 'torso'), (f'fore_{s}', f'up_{s}'), (f'hand_{s}', f'fore_{s}'), (f'thigh_{s}', 'hip'), (f'shin_{s}', f'thigh_{s}'), (f'foot_{s}', 'root')]
IX = {n: i for i, (n, _) in enumerate(TREE)}; LOW = dict(chest='hem', skirt='skirt_low', head='hair')
ang = lambda d: math.degrees(math.atan2(d[1], d[0]))
def M(x, y, r=0.): c, s = math.cos(math.radians(r)), math.sin(math.radians(r)); return np.array([[c, -s, x], [s, c, y], [0, 0, 1.]])
def still(f, a, near_a=None):      # world place of every bone for a body that stands at angle a, no motion. f = joint function
    W = {'root': M(0, 0)}; j = lambda k: f(k, a); hp = j('waist'); W['hip'] = M(*hp); W['torso'] = M(hp[0], hp[1] + 12); W['head'] = M(*(j('collar') if HD else j('neck'))); W['neck'] = W['head'].copy()
    for g, edge, mid, low in (('chest', 'chest_e', 'chest', 'hem'), ('skirt', 'waist_e', 'waist', 'skirt'), ('head', 'head_e', 'head', 'tip')):
        e, m, w = j(edge), j(mid), j(low); le = e if g == 'head' else j('hem_e' if g == 'chest' else 'skirt_e')
        for k, x, xl in (('l', e[0], le[0]), ('r', e[1], le[1]), ('a', m[0], w[0]), ('b', m[0], w[0])): W[f'{g}_{k}'] = M(x, m[1]); W[f'{LOW[g]}_{k}'] = M(xl, w[1])
    for k in PAR: W[f'bow_{k}'] = M(*j('bow')) if HD else M(j('chest')[0], j('neck')[1] - 14)
    for s in SIDES:
        P = [j(f'{q}_{s}') for q in ('shoulder', 'elbow', 'wrist', 'finger')]
        for n, p, q in zip(('up', 'fore', 'hand'), P, P[1:]): W[f'{n}_{s}'] = M(*p, ang(q - p))
        P = [j(f'{q}_{s}') for q in ('thigh', 'knee', 'ankle')]
        for n, p, q in zip(('thigh', 'shin'), P, P[1:]): W[f'{n}_{s}'] = M(*p, ang(q - p))
        W[f'foot_{s}'] = M(*P[2])
    return W


HD = None      # the round head (turn_head.py), when the settings have "heads"
def use_heads(cfg, V, base):
    global HD, TREE, IX
    if 'heads' not in cfg: return
    v = V[0]; HD = turn_head.Heads(dict(cfg['heads'], unspill=cfg.get('unspill')), base, v.oy - box(v.L['hair'][..., 3] > 90)[1], v.J['chin'], resized); HD.y0 = float(np.mean([q.J['collar'][1] for q in V])); D = turn_head.chest_slides(V); HD.chest = turn_head.even(D); near_mid = lambda v: 1 - np.clip((v.J['bow'][0] - sum(v.J['chest_e']) / 2) / ((v.J['chest_e'][1] - v.J['chest_e'][0]) / 2), -1, 1) ** 2 if 'bow' in v.J else 0
    z = HD.chest[1] * [near_mid(v) for v in V]; HD.bow = CubicSpline(np.append([v.angle for v in V], 360.), np.append(z, z[0]), bc_type='periodic')      # the bow goes along with the shirt under it
    for n, d, e in (('head', HD.slide, HD.even), ('chest', D, HD.chest)): print(n, 'measured way', np.round(d).astype(int).tolist(), 'lasting shift', np.round(e[1]).astype(int).tolist())
    TREE = [('head', 'neck') if q[0] == 'head' else q for q in TREE if q[0][:5] not in ('head_', 'hair_')]; TREE.insert([q[0] for q in TREE].index('head'), ('neck', 'torso')); TREE += HD.tree(); IX = {n: i for i, (n, _) in enumerate(TREE)}
def round_head(w, a, tip=None):      # puts the lattice of the head on the head bone
    for n, (x, y) in HD.pose(a).items():
        d = tip.get(n[-1], (0, 0)) if tip and n[2] == str(len(HD.y) - 1) else tuple(.35 * q for q in tip.get(n[-1], (0, 0))) if tip and n[2] == str(len(HD.y) - 2) and n[-1] in 'lr' else (0, 0); w[n] = w['head'] @ M(x + d[0], y - HD.y0 + d[1])


# ---------------------------------------------------------------- weighted meshes
def grid(a, cell):      # triangles over everything painted, holes left open
    al = a[..., 3] > 8; x0, y0, x1, y1 = box(al); x0, y0, x1, y1 = max(0, x0 - 2), max(0, y0 - 2), min(a.shape[1], x1 + 2), min(a.shape[0], y1 + 2); nx, ny = max(1, round((x1 - x0) / cell)), max(1, round((y1 - y0) / cell)); X, Y = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1); fat = nd.binary_dilation(al, iterations=2); idx, P, F = {}, [], []
    def v(i, j):
        if (i, j) not in idx: idx[i, j] = len(P); P.append((X[i], Y[j]))
        return idx[i, j]
    for j in range(ny):
        for i in range(nx):
            if fat[int(Y[j]):int(math.ceil(Y[j + 1])), int(X[i]):int(math.ceil(X[i + 1]))].any(): q = v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1); F += [q[0], q[1], q[2], q[0], q[2], q[3]] if (i + j) % 2 else [q[0], q[1], q[3], q[1], q[2], q[3]]
    return np.array(P), F, (x0, y0, x1, y1)
def sheet(g, x, y, e, par, low):      # weights of a round body part: edges l and r, middle a or b, lower half on the swinging bones
    c, h = (e[0] + e[1]) / 2, max(1., (e[1] - e[0]) / 2); n = (x - c) / h; z = 1 - min(1, abs(n)) ** 2; side = 'l' if n < 0 else 'r'; o = {}
    for b, w in ((par, z), (side, 1 - z)): o[f'{g}_{b}'] = w * (1 - low); o[f'{LOW[g]}_{b}'] = w * low
    return o
def limb(y_or_t, cuts, names, soft):      # weights along a limb: 0 at its top
    o = {}; left = 1.
    for c, n in zip(cuts, names): k = float(smooth((y_or_t - c + soft) / (2 * soft))); o[n] = left * (1 - k); left *= k
    o[names[-1]] = left; return o
def weights(v, slot, par, P):
    if slot == 'jacket': v.deep = nd.distance_transform_edt(v.L['jacket'][..., 3] > 90)      # the outer edge stays, only the inside is pulled along
    J = v.J; H = J['chin']; out = []
    for px, py in P:
        x, y = px - v.ox, v.oy - py
        if slot in ('face', 'hair', 'back'):
            low = float(smooth((J['head'][1] - 25 - y) / (J['head'][1] - 25 - J['chin'] + .09 * H))) if slot != 'face' else 0.
            if slot == 'back': w = sheet('head', x, y, J['head_e'], par, low); s = 'l' if x < J['head'][0] else 'r'; w = {f'head_{s}': 1 - low, f'hair_{s}': low}; f = float(smooth((x - J['head_e'][0]) / (J['head_e'][1] - J['head_e'][0]))); w = {'head_l': (1 - f) * (1 - low), 'head_r': f * (1 - low), 'hair_l': (1 - f) * low, 'hair_r': f * low}
            else: w = sheet('head', x, y, J['head_e'], par, low)
        elif slot in ('jacket', 'jacket_far', 'body'):
            yw = J['waist'][1] + 10; t = float(smooth((yw + 22 - y) / 44)) if slot == 'body' else 0.      # 0 chest, 1 skirt
            if t < .001:
                k = np.clip((J['chest'][1] - y) / (J['chest'][1] - J['hem'][1]), 0, 1); e = np.array(J['chest_e']) * (1 - k) + np.array(J['hem_e']) * k; w = sheet('chest', x, y, e, par, float(smooth((J['chest'][1] - y) / (J['chest'][1] - J['hem'][1]))) * .9 if slot != 'body' else 0.)
            else:
                k = np.clip((J['waist'][1] - y) / (J['waist'][1] - J['skirt'][1]), 0, 1); e = np.array(J['waist_e']) * (1 - k) + np.array(J['skirt_e']) * k; w = {}
                for q, m in ((sheet('chest', x, y, J['waist_e'], par, 0.), 1 - t), (sheet('skirt', x, y, e, par, float(smooth(k * 1.15 - .15)) if t > .999 else 0.), t)):
                    for n, a in q.items(): w[n] = w.get(n, 0) + a * m
        elif slot == 'bow': w = {f'bow_{par}': 1.}
        elif slot.startswith('arm'):
            s = slot[4]; A, B, C = (J[f'{q}_{s}'] for q in ('shoulder', 'elbow', 'wrist')); d = C - A; t = float(np.dot([x - A[0], y - A[1]], d) / np.dot(d, d)); te = float(np.dot(B - A, d) / np.dot(d, d)); w = limb(t, (te, 1.), (f'up_{s}', f'fore_{s}', f'hand_{s}'), .13)
        else:
            s = slot[4]; t = J[f'thigh_{s}'][1] - y; w = limb(t, (J[f'thigh_{s}'][1] - J[f'knee_{s}'][1], J[f'thigh_{s}'][1] - J[f'ankle_{s}'][1] - 6), (f'thigh_{s}', f'shin_{s}', f'foot_{s}'), 58 if y > J[f'ankle_{s}'][1] + 62 else 13)
        if HD and slot in ('jacket', 'jacket_far', 'body'):      # the collar is the axis of the turn: its rim hangs on the neck bone and never slides with the surface
            g = float(smooth((y - J['collar'][1] + 88) / 60) * smooth((104 - abs(x - J['collar'][0])) / 50)); w = {n: a * (1 - g) for n, a in w.items()}; w['neck'] = g
        if slot == 'jacket':      # the armhole goes where the shoulder goes, or it looks out from under the sleeve
            for s in SIDES:
                if f'arm_{s}' in v.L and layer(v, s) == 'near':
                    p = J[f'shoulder_{s}']; g = .92 * float(1 - smooth((math.hypot(x - p[0], (y - p[1] + 12) * .7) - 26) / 38)) * (1. if abs(sind(v.angle)) < .9 else float(smooth((v.deep[int(np.clip(py, 0, v.deep.shape[0] - 1)), int(np.clip(px, 0, v.deep.shape[1] - 1))] - 12) / 34))); w = {n: a * (1 - g) for n, a in w.items()}; w[f'up_{s}'] = g
        w = dict(sorted(w.items(), key=lambda q: -q[1])[:4]); w = {n: a for n, a in w.items() if a > .004}; q = sum(w.values()); out.append({n: a / q for n, a in w.items()})
    return out
CELL = dict(face=26, blink=26, hair=22, back=26, body=22, jacket=20, bow=20)
def mesh(v, slot, a, par, inv):
    P, F, b = grid(a, CELL.get(slot, 16)); w = weights(v, slot, par, P); V = []
    for (px, py), q in zip(P, w):
        p = [px - v.ox, v.oy - py, 1.]; V.append(len(q))
        for n, g in q.items(): l = inv[n] @ p; V += [IX[n], round(float(l[0]), 2), round(float(l[1]), 2), round(g, 4)]
    x0, y0, x1, y1 = b; uv = np.round((P - [x0, y0]) / [x1 - x0, y1 - y0], 5)
    return dict(type='mesh', uvs=uv.ravel().tolist(), triangles=[int(i) for i in F], vertices=V, hull=0, width=int(x1 - x0), height=int(y1 - y0)), a[y0:y1, x0:x1]
def head_mesh(i, a):
    P, F, b = grid(a, 22); V = []
    B = HD.rest(i)
    for px, py in P:
        x, y = px - HD.ax[i], HD.crown + HD.top - py; q = HD.weights(i, x, y); V.append(len(q))
        for n, g in q.items(): V += [IX[n], round(float(x - B[n][0]), 2), round(float(y - B[n][1]), 2), round(float(g), 4)]
    x0, y0, x1, y1 = b; uv = np.round((P - [x0, y0]) / [x1 - x0, y1 - y0], 5); return dict(type='mesh', uvs=uv.ravel().tolist(), triangles=[int(k) for k in F], vertices=V, hull=0, width=int(x1 - x0), height=int(y1 - y0)), a[y0:y1, x0:x1]
def melt_cap(v, s):      # the top of a sleeve that lies ON the jacket loses its outline there, or the shoulder is drawn twice
    a, j = v.L['arm_' + s], v.L['jacket']; J = v.J; inside = nd.distance_transform_edt(j[..., 3] > 200); yy = v.oy - np.arange(a.shape[0]); high = smooth((yy - (J['elbow_' + s][1] + .35 * (J['shoulder_' + s][1] - J['elbow_' + s][1]))) / 30)[:, None]; own = nd.distance_transform_edt(a[..., 3] > 60)
    a = a.copy(); a[..., 3] *= 1 - high * smooth((inside - 7) / 6) * (1 - smooth((own - 5) / 9)); v.L['arm_' + s] = a
def layer(v, s):      # which arm slot: behind the body, under the jacket, or on top of it
    f = v.q.get('arm_layer', {}).get(s); d = sind(v.angle) * (1 if s == 'l' else -1); return f or ('near' if d > .1 else 'far' if d < -.1 else 'mid' if cosd(v.angle) > 0 else 'near')


# ---------------------------------------------------------------- motion
def swing(x, dt, freq, damp, loop):      # a weight on a spring, dragged along by x: gives how far it trails
    y, vel, n = x[0], 0., len(x); o = np.zeros(n); k = (2 * math.pi * freq) ** 2; c = 2 * damp * 2 * math.pi * freq; sub = 6
    for r in range(4 if loop else 1):
        for i in range(n - loop):
            for q in range(sub): t = x[i] + (x[min(i + 1, n - 1)] - x[i]) * q / sub; vel += (k * (t - y) - c * vel) * dt / sub; y += vel * dt / sub
            o[i] = y - x[min(i + 1, n - 1)]
        if loop: y += x[0] - x[-1]
    if loop: o[-1] = o[0]
    return o
def feet(a, plan):      # angle and height (0..1) of a foot that lifts only inside the given windows of the body's angle
    y, h, p = np.full(len(a), float(plan[0][2])), np.zeros(len(a)), np.zeros(len(a))
    for lo, hi, f, t in plan: u = np.clip((a - lo) / (hi - lo), 0, 1); y = np.where(a >= lo, f + (t - f) * smooth(u), y); on = (u > 0) & (u < 1); h = np.where(on, np.sin(np.pi * u) ** 1.2, h); p = np.where(on, np.cos(np.pi * u), p)
    return y, h, p
LOOP = dict(l=[(23 + 90 * k, 67 + 90 * k, 90 * k, 90 * k + 90) for k in range(-1, 5)], r=[(-22 + 90 * k, 22 + 90 * k, 90 * k - 45, 90 * k + 45) for k in range(-1, 6)])
ONCE = dict(r=[(6, 36, 0, 45)] + [(72 + 90 * k, 108 + 90 * k, 45 + 90 * k, 135 + 90 * k) for k in range(3)] + [(326, 354, 315, 360)], l=[(38, 70, 0, 90), (117, 153, 90, 180), (207, 243, 180, 270), (290, 324, 270, 360)])
class Motion:      # everything as arrays over time; angle in degrees, grows when she turns to the viewer's left
    def __init__(s, T, n): s.t = np.linspace(0, T, n); s.n = n; s.T = T
def turn_loop(cfg):
    m = Motion(cfg.get('loop_seconds', 4.), int(cfg.get('loop_seconds', 4.) * 30) + 1); u = m.t / m.T; a = 360 * u; beat = 2 * np.pi * a / 45
    m.body = a - (.8 if HD else 3.2) * np.sin(beat); m.head = m.body + 13 + 6 * np.sin(beat + 1.2) + 4 * np.sin(2 * np.pi * u); m.hip = m.body - 5 + 2.5 * np.sin(beat - .8); m.head = m.body.copy() if HD else m.head; m.hip = m.body - 2 + .8 * np.sin(beat - .8) if HD else m.hip; m.loop = True; m.plan = LOOP; m.level = 1.; return m      # a round head turns at one even speed, a little ahead
def turn_once(cfg, back=False):
    T = cfg.get('once_seconds', 2.6); m = Motion(T, int(T * 30) + 1); k = np.array([0, .10, .17, .5, .80, .87, .94, 1]) * T; from_ = CubicSpline
    a = np.interp(m.t, k, [0, -5, 0, 185, 352, 363, 361, 360]); a = nd.gaussian_filter1d(a, 2.2, mode='nearest'); h = np.interp(m.t, np.array([0, .05, .12, .5, .74, .82, .9, 1]) * T, [0, -3, 24, 210, 358, 366, 361, 360]); m.body, m.head, m.hip = a, nd.gaussian_filter1d(h, 2.2, mode='nearest'), nd.gaussian_filter1d(np.interp(m.t - .05, m.t, a), 1.5, mode='nearest'); m.loop = False; m.plan = ONCE; m.level = 1.
    for k_ in ('body', 'head', 'hip'): x = getattr(m, k_); setattr(m, k_, x - x[0] * (1 - smooth(m.t / .2)) - (x[-1] - 360) * smooth((m.t - T + .3) / .3))      # starts and ends exactly in front
    if HD: m.head = m.body.copy()      # head and chest look the same way, always: they are one body
    if back:      # the other way round is not the film played backwards: mirror the angles, keep the timing
        m.body, m.head, m.hip = 360 - m.body, 360 - m.head, 360 - m.hip; m.plan = {q: [(360 - hi, 360 - lo, 360 - t, 360 - f) for lo, hi, f, t in ONCE['r' if q == 'l' else 'l']][::-1] for q in SIDES}
    return m
def idle(cfg, angle):
    m = Motion(3., 91); m.body = np.full(m.n, float(angle)); p = 2 * np.pi * m.t / m.T; m.head = m.body + (3 if HD else 5) * np.sin(p - .9); m.hip = m.body.copy(); m.body = m.body + 2.2 * np.sin(p - .4); m.loop = True; m.plan = None; m.angle = angle; m.level = 0.; return m
def bones_of(m, f, V, cfg):      # list of {bone: world matrix} over time
    n, dt, step = m.n, m.T / (m.n - 1), 360 / len(V); br = np.sin(2 * np.pi * m.t / (3. if m.level == 0 else m.T / max(1, round(m.T / 2.)))); speed = np.gradient(np.unwrap(np.radians(m.body)), dt) if not m.loop else (np.roll(np.append(m.body[:-1], 0), -1)[:-1] - np.append(m.body[-2] - 360 * (m.level > 0), m.body[:-2])) / 2 / dt * np.pi / 180
    if m.loop: speed = np.append(speed, speed[0])
    F = {}
    for s in SIDES: F[s] = feet(m.body if not m.loop else m.body, m.plan[s]) if m.plan else (np.full(n, m.angle), np.zeros(n), np.zeros(n))
    tri = lambda a, k: (lambda r: np.where(np.abs(r) <= step / 2, r, np.sign(r) * (step - np.abs(r))))((a - k * step + step) % (2 * step) - step)      # angle away from the view of family k; while the other family is on screen it travels back
    f_ = {s: np.array([f('ankle_' + s, a) for a in F[s][0]]) for s in SIDES}; mid0 = np.array([(f('ankle_l', a) + f('ankle_r', a)) / 2 for a in m.hip]); support = np.array([(f_['l'][i] * (1 - F['l'][1][i]) + f_['r'][i] * (1 - F['r'][1][i])) / max(.2, 2 - F['l'][1][i] - F['r'][1][i]) for i in range(n)]); lift = np.maximum(F['l'][1], F['r'][1])
    hx = (.17 if HD else .45) * (support[:, 0] - mid0[:, 0]);      # a body that sways while it turns seems to stop and rush: keep the axis nearly still
    hy = -13 * m.level + 9 * m.level * lift + (2.6 * br - 2.6) * (1 - m.level)
    if not m.loop: e = smooth(m.t / .25) * smooth((m.T - m.t) / .3); hy = hy * e - 9 * np.exp(-((m.t - m.T * .10) / .1) ** 2) - 9 * np.exp(-((m.t - m.T * .87) / .11) ** 2) * (m.level); hy[0] = hy[-1] = 0
    if m.loop and m.level: hx = nd.gaussian_filter1d(hx[:-1], 3. if HD else 1.6, mode='wrap'); hx = np.append(hx, hx[0]); hy = nd.gaussian_filter1d(hy[:-1], 1.2, mode='wrap'); hy = np.append(hy, hy[0])
    elif not m.loop: hx = nd.gaussian_filter1d(hx, 1.6, mode='nearest')
    else: hx = 3.2 * np.sin(2 * np.pi * m.t / m.T)
    way = np.sign(np.sum(speed)) if m.level else 0.; W = [still(f, a) for a in m.body]; WH = [still(f, a) for a in m.head]; WS = [still(f, a) for a in m.hip]; out = []; roll = np.gradient(hx, dt) * .010 * m.level
    fly = np.clip(np.abs(speed) / 3., 0, 1.3); fly = nd.gaussian_filter1d(fly, 2, mode='wrap' if m.loop else 'nearest'); fly = fly if m.loop else fly * smooth(m.t / .1) * smooth((m.T - .07 - m.t) / .25); steps_rest = 1. if m.loop else smooth((m.T - .08 - m.t) / .2); late = lambda x, sec: np.interp((m.t - sec) % m.T if m.loop else np.maximum(m.t - sec, 0), m.t, x); k = cfg.get('cloth', 1.)
    rel = {(g, q): {'chest': m.body, 'skirt': m.hip, 'head': m.head}[g] for g in ('chest', 'skirt', 'head') for q in PAR}
    steps = (F['r'][1] - F['l'][1]) * steps_rest      # which foot is up: arms answer it
    for i in range(n):
        a = m.body[i]; w = {'root': M(0, 0)}; o = W[i]; S = WS[i]; h0 = o['hip'][:2, 2]; hip = M(S['hip'][0, 2] + hx[i], S['hip'][1, 2] + hy[i], roll[i]); w['hip'] = hip; carry = lambda frame, rest, p: frame @ np.linalg.inv(rest) @ p
        up = M(o['torso'][0, 2] + hx[i], o['torso'][1, 2] + hy[i], roll[i] * -.6 + (.7 * math.sin(2 * math.pi * m.t[i] / m.T) if not m.level else way * -1.2 * fly[i])); w['torso'] = up; breath = (1.9 if not m.level else 1.2) * br[i]
        neck = carry(up, o['torso'], M(o['head'][0, 2], HD.y0) if HD else o['head']); w['neck'] = carry(up, o['torso'], o['neck']); w['neck'][1, 2] += breath * .8; hr = (1.3 * math.sin(2 * math.pi * m.t[i] / m.T - .8)) if not m.level else way * 2.2 * sind(2 * a + 40) * min(1, fly[i]); w['head'] = M(neck[0, 2], neck[1, 2] + breath * .8, hr)
        for g, base, frame, src, yaw in (('chest', 'torso', w['torso'], o, m.body[i]), ('skirt', 'hip', w['hip'], S, m.hip[i]), ('head', 'head', w['head'], WH[i], m.head[i])):
            half = (src[f'{g}_r'][0, 2] - src[f'{g}_l'][0, 2]) / 2; R = half * cfg.get('round', dict(head=.80, chest=.72, skirt=.72)).get(g, .75)
            hl = (src[f'{LOW[g]}_r'][0, 2] - src[f'{LOW[g]}_l'][0, 2]) / 2; Rl = hl * .75
            for q in ('l', 'r', 'a', 'b'):
                p, d = src[f'{g}_{q}'].copy(), src[f'{LOW[g]}_{q}'].copy()
                if q in PAR: rel_ = float(tri(np.array(m.body[i] if g == 'skirt' else yaw), PAR.index(q))) + (yaw - m.body[i] if g == 'skirt' else 0); x = turn_head.travel(HD.chest, step, yaw, PAR.index(q)) if HD and g == 'chest' else -R * sind(rel_); p[0, 2] += x; d[0, 2] += x * Rl / R
                if g == 'chest': p[1, 2] += breath * (1 if q in PAR else .5); p[0, 2] += (0 if q in PAR else (-1 if q == 'l' else 1)) * .5 * breath
                w[f'{g}_{q}'] = carry(frame, src[base], p); w[f'{LOW[g]}_{q}'] = carry(frame, src[base], d)
        for q in PAR if HD else (): b = o[f'bow_{q}'].copy(); b[0, 2] += HD.bow(a % 360); w[f'bow_{q}'] = carry(w['torso'], o['torso'], b)
        for q in () if HD else PAR: b = o[f'bow_{q}'].copy(); b[0, 2] = o['chest'][0, 2] if 'chest' in o else b[0, 2]; b[0, 2] -= .9 * (o['chest_r'][0, 2] - o['chest_l'][0, 2]) / 2 * sind(float(tri(np.array(a), PAR.index(q)))); w[f'bow_{q}'] = carry(w['torso'], o['torso'], b)
        for s in SIDES:
            sg = 1 if s == 'l' else -1; lat, fwd = sg * cosd(a), -sind(a)      # where "outward" and "forward" lie in the picture
            sw = (.115 * late(steps, .07)[i] * sg * m.level if n < 400 else 0) + .012 * math.sin(2 * math.pi * m.t[i] / m.T - .7) * (1 - m.level); fl = .16 * late(fly, .06)[i] * m.level + .012 * br[i] * (1 - m.level); trail = -way * .10 * late(fly, .05)[i]      # shares of the arm's length
            sh, fo, ha = (o[f'{q}_{s}'] for q in ('up', 'fore', 'hand')); t1 = math.degrees(fl * lat + sw * fwd + trail * sind(a) * sg * .6); t2 = math.degrees((.6 * fl) * lat + (sw * .9 + .10 * m.level) * fwd)
            A = carry(w['torso'], o['torso'], sh); A = A @ M(0, 0, t1); B = A @ np.linalg.inv(sh) @ fo @ M(0, 0, t2); C = B @ np.linalg.inv(fo) @ ha @ M(0, 0, t2 * .5); A[1, 2] += breath * .7; B[1, 2] += breath * .7; C[1, 2] += breath * .7; w[f'up_{s}'], w[f'fore_{s}'], w[f'hand_{s}'] = A, B, C
            y, lf, ph = (q[i] for q in F[s]); an = f_[s][i]; r = still_leg(f, s, y); foot = M(an[0], an[1] + 40 * lf, 17 * ph * sind(y) * lf ** .4 if lf > 0 else 0.); w[f'foot_{s}'] = foot
            top = carry(w['hip'], S['hip'], S[f'thigh_{s}'])[:2, 2]; top = top + [.35 * (r['thigh'][0] - S[f'thigh_{s}'][0, 2]), 0]; ank = foot[:2, 2]; l1, l2 = np.linalg.norm(r['knee'] - r['thigh']), np.linalg.norm(r['ankle'] - r['knee']); d = np.linalg.norm(ank - top); u = l1 / (l1 + l2); kn = top + (ank - top) * u
            base = r['thigh'] + (r['ankle'] - r['thigh']) * u; kn = kn + (r['knee'] - base); short = max(0., (l1 + l2) - d); kn = kn + np.array([-sind(y) * math.sqrt(max(0., short * (l1 + l2) * .5)) * .8 + .12 * lf * 40 * lat, .10 * short])
            r1, r2 = ang(r['knee'] - r['thigh']), ang(r['ankle'] - r['knee']); w[f'thigh_{s}'] = M(*top, ang(kn - top)); w[f'shin_{s}'] = M(*kn, ang(ank - kn))
        out.append(w)
    was = [{q: w[f'hair_{q}'][:2, 2].copy() for q in 'lrab'} for w in out]
    # loose ends: springs on what really moved, plus the pull outward of a fast turn
    for g, low, hz, dmp, amt, lim in (('chest', 'hem', 2.6, .5, .35, 9), ('skirt', 'skirt_low', 1.9, .32, .55, 20), ('head', 'hair', 1.7, .30, .60, 22)):
        x = np.array([w[f'{g}_l'][0, 2] + w[f'{g}_r'][0, 2] for w in out]) / 2; y = np.array([w[f'{g}_l'][1, 2] for w in out]); sx = np.clip(swing(x, dt, hz, dmp, m.loop) * amt * k, -lim, lim); sy = np.clip(swing(y, dt, hz * 1.2, dmp, m.loop) * amt * .8 * k, -lim * .6, lim * .6); out_ = late(fly, .10) * dict(hem=3, skirt_low=13, hair=10)[low] * k * m.level; surf = -way * late(np.gradient(fly, dt) if not m.loop else fly * (.55 + .45 * np.sin(8 * 2 * np.pi * m.t / m.T - 1.3)), .06) * dict(hem=2, skirt_low=9, hair=9)[low] * k * m.level * (1 if m.loop else .25)
        if not m.loop: rest = smooth(m.t / .1) * smooth((m.T - m.t) / .3); sx, sy, out_, surf = sx * rest, sy * rest, out_ * rest, surf * rest      # cloth has settled when the clip ends
        idle_ = (1 - m.level) * dict(hem=1.2, skirt_low=2.2, hair=2.6)[low] * k
        for i, w in enumerate(out):
            for j, q in enumerate(('l', 'r', 'a', 'b')):
                d = -1 if q == 'l' else 1 if q == 'r' else 0; wob = idle_ * math.sin(2 * math.pi * m.t[i] / m.T - 1.5 - .35 * d); dx = sx[i] + d * out_[i] - (surf[i] if q in PAR else .3 * surf[i]) + wob; w[f'{low}_{q}'][:2, 2] += [dx, sy[i] + .35 * out_[i]]; turn = math.degrees(dx / 90.) * .5; p = w[f'{low}_{q}'][:2, 2].copy(); w[f'{low}_{q}'] = M(*p, math.degrees(math.atan2(w[f'{low}_{q}'][1, 0], w[f'{low}_{q}'][0, 0])) + turn)
    if HD: [round_head(w, m.head[i], {q: w[f'hair_{q}'][:2, 2] - was[i][q] for q in 'lrab'}) for i, w in enumerate(out)]
    return out, F
def still_leg(f, s, y): return dict(thigh=f('thigh_' + s, y), knee=f('knee_' + s, y), ankle=f('ankle_' + s, y))
def thin(T, Y, tol):
    keep = {0, len(T) - 1}; todo = [(0, len(T) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        e = np.abs(Y[a:b + 1] - (Y[a] + (Y[b] - Y[a]) * ((T[a:b + 1] - T[a]) / (T[b] - T[a]))[:, None])).max(1); k = int(e.argmax())
        if e[k] > tol: keep.add(a + k); todo += [(a, a + k), (a + k, b)]
    return sorted(keep)
def keyed(m, Ws, setup):      # world matrices -> Spine keys, only as many as the curve needs
    out = {}; loc = {n: [np.linalg.inv(w[p]) @ w[n] if p else w[n] for w in Ws] for n, p in TREE}
    for n, L in loc.items():
        if n == 'root': continue
        x0, y0, r0 = setup[n]; xy = np.array([[l[0, 2] - x0, l[1, 2] - y0] for l in L]); r = np.degrees(np.unwrap([math.atan2(l[1, 0], l[0, 0]) for l in L])) - r0; r -= 360 * round(r[0] / 360); d = {}
        for name, Y, tol, key in (('rotate', r[:, None], .12, ('angle',)), ('translate', xy, .18, ('x', 'y'))):
            if m.loop: Y = Y.copy(); Y[-1] = Y[0]
            if np.abs(Y).max() < .02: continue
            K = thin(m.t, Y, tol); K = K[:1] if len(K) == 2 and np.abs(Y[0] - Y[-1]).max() < .02 else K; d[name] = [dict(time=round(float(m.t[i]), 4), **{q: round(float(v), 2) for q, v in zip(key, Y[i])}) for i in K]
        if d: out[n] = d
    return out
def switches(m, F, V, have, blinks):      # which drawing is on screen, slot by slot, each on its own angle
    n, step = len(V), 360 / len(V); fine = np.linspace(0, m.T, int(m.T * 240) + 1); pick = lambda a: np.round(np.interp(fine, m.t, a) / step).astype(int) % n; vb, vh, vl, vr = pick(m.body), pick(m.head), pick(F['l'][0]), pick(F['r'][0]); a_deg = np.interp(fine, m.t, m.body) % 360; out = {}
    def put(slot, names):
        K = [dict(time=0 if i == 0 else round(float(fine[i]), 4), name=x) for i, x in enumerate(names) if i == 0 or x != names[i - 1]]; out[slot] = dict(attachment=K)
    for slot in SLOTS:
        if slot.startswith('arm'):
            s, l = slot[4], slot[6:]; names = []
            for i, k in enumerate(vb):
                v = V[k]
                if f'arm_{s}' in v.L: names.append(f'{v.name}_arm_{s}' if layer(v, s) == l else None)
                else: b = lender(V, k, f'arm_{s}', 1 if near(a_deg[i] - v.angle) > 0 else -1); names.append(f'{b.name}_arm_{s}' if l == 'far' else None)      # hidden behind her: keep the neighbour's arm, it may show for a moment
        elif slot.startswith('leg'):
            s = slot[4]; names = []
            for k in (vl if s == 'l' else vr):
                v = V[k]; far = sind(v.angle) * (1 if s == 'l' else -1) < -.1; names.append(f'{v.name}_leg_{s}' if far == slot.endswith('far') else None)
        else: names = [f'{V[k].name}_{slot}' if f'{V[k].name}_{slot}' in have[slot] else None for k in (vh if slot in ('face', 'hair', 'back') else vb)]
        if HD and slot in ('face', 'back'): continue
        if slot.startswith('neck') and (not HD or HD.neck is None): continue
        if slot.startswith('neck'): names = [q if q in have[slot] else None for q in (f'{V[k].name}_neck' + (lambda c: str(c) if c else '')(sum(near(b - z[0]) >= 0 for z in V[k].q.get('neck_steps', []))) for k, b in zip(vb, a_deg))]
        if HD and slot == 'hair':
            N, hp = HD.names(), HD.pick(np.interp(fine, m.t, m.head)); names = [N[k] for k in hp]
            for t0 in blinks: names = [f'{N[hp[i]]}_blink' if t0 <= fine[i] < t0 + .12 and hp[i] in HD.blink else x for i, x in enumerate(names)]
        if slot == 'face':
            for t0 in blinks:
                for i in np.where((fine >= t0) & (fine < t0 + .12))[0]:
                    q = f'{V[vh[i]].name}_blink'; names[i] = q if q in have['face'] else names[i]
        put(slot, names)
    return out


# ---------------------------------------------------------------- commands
def prepare(path):
    cfg = json.load(open(path, encoding='utf-8')); H = cfg.get('height', 1035); V = load(cfg, os.path.dirname(os.path.abspath(path)))
    f = spread(V, H); shade = cfg.get('far_shade', .82)
    for v in V:
        if abs(sind(v.angle)) > .9 and 'jacket' in v.L:      # side view: the shirt's back stays inside the jacket
            j = v.L['jacket'][..., 3] > 90; X = np.where(j.any(1), j.argmax(1) if sind(v.angle) < 0 else j.shape[1] - 1 - j[:, ::-1].argmax(1), -1); b = v.L['body'] = v.L['body'].copy(); y0, y1 = int(v.oy - v.J['neck'][1] + 10), int(v.oy - v.J['waist'][1] - 45)
            for y in range(y0, y1):
                if X[y] >= 0: (b[y, X[y] - 13:] if sind(v.angle) > 0 else b[y, :X[y] + 13])[..., 3] = 0
        for s in SIDES:
            o = 'l' if s == 'r' else 'r'
            if f'leg_{s}' not in v.L:      # side view: the far leg is the near one again, darker, at its own place
                a = v.L[f'leg_{o}'].copy(); a[..., :3] *= [shade, shade, min(1, shade + .03)]; d = v.J[f'ankle_{s}'] - v.J[f'ankle_{o}']; v.L[f'leg_{s}'] = nd.shift(a, (-round(d[1]), round(d[0]), 0), order=0)
            top = int(v.oy - v.J['skirt_y'] - 80); v.L[f'leg_{s}'] = v.L[f'leg_{s}'].copy(); v.L[f'leg_{s}'][:max(0, top)] = 0      # nothing of the leg may look out above the skirt
            if f'arm_{s}' in v.L and 'jacket' in v.L and layer(v, s) == 'near': melt_cap(v, s)
    return cfg, V, f
def build(path, out):
    if os.path.exists(os.path.join(out, 'APPROVED.txt')): sys.exit(f'ERROR: {out} is approved. Give a new folder.')
    cfg, V, f = prepare(path); os.makedirs(os.path.join(out, 'images'), exist_ok=True); have = {s: {} for s in SLOTS}; use_heads(cfg, V, os.path.dirname(os.path.abspath(path)))
    if HD:
        for i, nm, a in [(i, n, HD.im[i]) for i, n in enumerate(HD.names())] + [(i, HD.names()[i] + '_blink', a) for i, a in HD.blink.items()]: m, im = head_mesh(i, a); have['hair'][nm] = m; Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(os.path.join(out, 'images', nm + '.png'))
    if HD and HD.neck is not None:      # a neck is a cylinder: one drawing for every angle, fixed on the neck bone, inside the jacket collar
        for v in V:      # seen from the front it is cut along the collar flaps ("neckline"): over the back of the collar, under the front; from behind it stays inside the jacket
            line = v.q.get('neckline'); half = v.q.get('neck_width', HD.neck.shape[1]) / 2; slot = 'neck_front' if line else 'neck'
            for c, (_, l, r) in enumerate([(None, -half, half)] + v.q.get('neck_steps', [])):      # near the side view the gap in the hair travels on while the neck stands: a wider neck behind the hair keeps it closed
                a = HD.neck.copy(); h, wide = a.shape[:2]; nm = f'{v.name}_neck' + (str(c) if c else '')
                if line: x = l + (np.arange(wide) + .5) / wide * (r - l); low = HD.neck_top - HD.y0 + np.interp(x, *np.array(line, float).T); a[..., 3] *= np.clip(low[None] - np.arange(h)[:, None], 0, 1)
                Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(os.path.join(out, 'images', nm + '.png')); have[slot][nm] = dict(type='mesh', uvs=[0, 0, 1, 0, 1, 1, 0, 1], triangles=[0, 1, 2, 0, 2, 3], vertices=[q for x, y in ((l, HD.neck_top), (r, HD.neck_top), (r, HD.neck_top - h), (l, HD.neck_top - h)) for q in (1, IX['neck'], round(x, 2), round(y - HD.y0, 2), 1)], hull=4, width=wide, height=h)
    for i, v in enumerate(V):
        inv = {n: np.linalg.inv(w) for n, w in still(f, v.angle).items()}; par = PAR[i % 2]
        for n, a in v.L.items():
            if HD and n in ('face', 'hair', 'back', 'blink'): continue
            slot = 'face' if n == 'blink' else n + '_' + layer(v, n[4]) if n.startswith('arm') else n + ('_far' if n.startswith('leg') and sind(v.angle) * (1 if n[4] == 'l' else -1) < -.1 else ''); m, im = mesh(v, 'face' if n == 'blink' else n, a, par, inv); nm = f'{v.name}_{n}'; have[slot][nm] = m; Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(os.path.join(out, 'images', nm + '.png'))
            if n.startswith('arm'):      # a side view next door may need this arm behind the body
                if any(n not in q.L and v in (lender(V, j, n, 1), lender(V, j, n, -1)) for j, q in enumerate(V)): have[f'{n}_far'][nm] = m
    W0 = still(f, 0); W0.update(head=M(W0['neck'][0, 2], HD.y0)) if HD else None; round_head(W0, 0) if HD else None; setup, bones = {}, []
    for n, p in TREE:
        l = np.linalg.inv(W0[p]) @ W0[n] if p else W0[n]; setup[n] = (l[0, 2], l[1, 2], ang((l[0, 0], l[1, 0]))); b = dict(name=n)
        if p: b.update(parent=p, x=round(float(l[0, 2]), 3), y=round(float(l[1, 2]), 3), rotation=round(setup[n][2], 3))
        bones.append(b)
        setup[n] = (b.get('x', 0), b.get('y', 0), b.get('rotation', 0))
    for s in SIDES:
        for n, a, b in (('up', 'shoulder', 'elbow'), ('fore', 'elbow', 'wrist'), ('hand', 'wrist', 'finger'), ('thigh', 'thigh', 'knee'), ('shin', 'knee', 'ankle')): bones[IX[f'{n}_{s}']]['length'] = round(float(np.linalg.norm(f(f'{b}_{s}', 0) - f(f'{a}_{s}', 0))), 2)
    clips = {'Turn360': (turn_loop(cfg), (.28, 3.40)), 'TurnLeft': (turn_once(cfg), (.12, 2.12)), 'TurnRight': (turn_once(cfg, True), (.12, 2.12))}; clips.update({f'Idle_{v.name}': (idle(cfg, v.angle), (1.9,)) for v in V}); an = {}
    for c, (m, bl) in clips.items(): Ws, F = bones_of(m, f, V, cfg); an[c] = dict(slots=switches(m, F, V, have, bl), bones=keyed(m, Ws, setup))
    first = an['Idle_' + V[0].name]['slots']; slots = [dict(name=s, bone='neck' if s.startswith('neck') else 'head' if s in ('face', 'hair', 'back') else 'hip' if s.startswith('leg') else 'torso', **({'attachment': first[s]['attachment'][0]['name']} if first[s]['attachment'][0]['name'] else {})) for s in SLOTS if s in first]
    if HD: pinned(cfg, V, out)
    rig = dict(skeleton=dict(spine='3.8.75', images='./images/'), bones=bones, slots=slots, skins=[dict(name='default', attachments={s: a for s, a in have.items() if a})], animations=an); p = os.path.join(out, cfg['name'] + '.json'); json.dump(rig, open(p, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'wrote {p}: {len(V)} views, {len(bones)} bones, {sum(len(a) for a in have.values())} meshes, clips {", ".join(an)}')
def pinned(cfg, V, out):      # for verify-turn-360: which way each drawing looks and where its neck or collar is painted (picture pixels)
    I = dict(heads={}, chests={})
    for i, a in enumerate(HD.im):
        for n, a in ((f'head_{i:02d}', a), (f'head_{i:02d}_blink', HD.blink.get(i))):
            if a is not None: x0, y0 = grid(a, 22)[2][:2]; I['heads'][n] = dict(angle=i * HD.step, seen=bool(HD.seen(i)), at=[float(HD.ax[i] - x0), float(HD.top + HD.crown - HD.y0 - 12 - y0)], mid=[float(HD.ax[i] - x0), float(HD.top + .48 * HD.h - y0)])
    for v in V:
        px, py = v.ox + v.J['collar'][0], v.oy - v.J['collar'][1]; inside = lambda n, y: v.L[n][int(y), int(px), 3] > 90; n, y = next((n, y) for y in np.arange(py, py + 90) for n in ('body', 'jacket') if n in v.L and inside(n, y)); x0, y0 = grid(v.L[n], CELL.get(n, 16))[2][:2]      # the first painted spot at or below the middle of the collar
        I['chests'][f'{v.name}_{n}'] = dict(angle=float(v.angle), at=[float(px - x0), float(y - y0)], below=float(y - py))
    if HD.neck is not None: I['necks'] = {f'{v.name}_neck' + (str(c) if c else ''): dict(angle=float(v.angle), at=[HD.neck.shape[1] * -l / (r - l), HD.neck_top - HD.y0]) for v in V for c, (_, l, r) in enumerate([(0, -1, 1)] + v.q.get('neck_steps', []))}
    json.dump(I, open(os.path.join(out, 'turn_info.json'), 'w'), indent=1)
def look(path, out):
    cfg, V, f = prepare(path); H = cfg.get('height', 1035); W, h = 560, H + 60; o = Image.new('RGB', (W * len(V), h), (110, 122, 138)); d = ImageDraw.Draw(o)
    for i, v in enumerate(V):
        for s in SLOTS:
            n = s[:5] if s[:3] in ('arm', 'leg') else s
            if n not in v.L or (s.startswith('arm') and layer(v, s[4]) != s[6:]) or (s.startswith('leg') and (sind(v.angle) * (1 if s[4] == 'l' else -1) < -.1) != s.endswith('far')): continue
            im = Image.fromarray(v.L[n].clip(0, 255).astype(np.uint8)); o.paste(im, (round(i * W + W / 2 - v.ox), round(H + 30 - v.oy)), im)
        q = lambda p: (i * W + W / 2 + p[0], H + 30 - p[1])
        for s, c in (('l', (255, 70, 70)), ('r', (60, 220, 255))):
            for L in (('shoulder', 'elbow', 'wrist', 'finger'), ('thigh', 'knee', 'ankle')): P = [q(v.J[f'{k}_{s}']) for k in L]; d.line(P, fill=c, width=3); [d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=c) for x, y in P]
        for k, e in (('head', 'head_e'), ('chest', 'chest_e'), ('hem', 'hem_e'), ('waist', 'waist_e'), ('skirt', 'skirt_e')): d.line([q((x, v.J[k][1])) for x in v.J[e]], fill=(255, 240, 60), width=2)
        x, y = q(v.J['neck']); d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(255, 0, 255)); x, y = q(v.J['collar']); d.line((x, y - 14, x, y + 14), fill=(40, 90, 255), width=4); d.text((i * W + 8, 6), f'{v.name} {v.angle:.0f}', fill='white')
    o.save(out); print('wrote', out)
_rig = {}
def shape(job):
    import cv2, spine_play as P; cv2.setNumThreads(1); path, c, t = job; R = _rig.setdefault(path, None) or P.Rig(path); _rig[path] = R; a = np.asarray(R.draw(c, t, [], (330, 570), (165, 548), .5, 1)).astype(np.float32); return a
def check(path, out=None):      # what can go wrong in a turn: a part that is missing, a planted foot that slides, a drawing that pops, a loop that jumps
    import spine_play as P; from multiprocessing import Pool; R = P.Rig(path); bad = 0
    def say(ok, msg): nonlocal bad; bad += not ok; print('ok   ' if ok else 'FAULT', msg)
    for c in [c for c in R.d['animations'] if c.startswith('Turn')]:
        T = P.clip_length(R, c); n = round(T * 60); t = np.linspace(0, T, n + 1); W = np.array([R.pose(c, x) for x in t]); g = np.abs(W[0] - W[-1])[:, :2].max(); say(g < .5, f'{c}: end meets start ({g:.2f})')
        for s in SIDES:
            q = W[:, R.ix[f'foot_{s}']]; f = q[:, :2, 2]; turned = np.abs(np.diff(f[:, 1])) + np.abs(np.degrees(np.diff(np.arctan2(q[:, 1, 0], q[:, 0, 0])))); down = turned < .05; slide = float(np.abs(np.diff(f[:, 0]))[down].sum()); say(slide < 6 and down.mean() > .2, f'{c}: {dict(l="left", r="right")[s]} foot stands {100 * down.mean():.0f}% of the time and slides {slide:.1f} units meanwhile')
        sh = [P.shown(R, c, x) for x in t]; have = lambda m, *k: any(m.get(q) for q in k); miss = {'hair': 0, 'body': 0, 'left leg': 0, 'right leg': 0, 'left arm': 0, 'right arm': 0}
        for m in sh:
            for k, q in (('hair', ('hair',)), ('body', ('body',)), *((f'{w} leg', (f'leg_{s}', f'leg_{s}_far')) for s, w in zip(SIDES, ('left', 'right'))), *((f'{w} arm', tuple(f'arm_{s}_{l}' for l in ('far', 'mid', 'near'))) for s, w in zip(SIDES, ('left', 'right')))): miss[k] += not have(m, *q)
        say(not any(miss.values()), f'{c}: every part is on screen all the time' if not any(miss.values()) else f'{c}: missing for some frames: {({k: v for k, v in miss.items() if v})}')
        cuts = sorted({round(k['time'], 4) for sl in R.d['animations'][c]['slots'].values() for k in sl['attachment'] if 0 < k['time'] < T}); J = [(path, c, x + d) for x in cuts for d in (-.004, .001)]
        with Pool(4) as pool: I = pool.map(shape, J)
        worst = sorted(((np.abs((I[2 * i][..., 3] > 128).astype(int) - (I[2 * i + 1][..., 3] > 128)).sum() / (I[2 * i][..., 3] > 128).sum(), x) for i, x in enumerate(cuts)), reverse=True); say(worst[0][0] < .12, f'{c}: outline changes by at most {100 * worst[0][0]:.1f}% when a drawing is swapped (at {worst[0][1]:.2f} s; also ' + ', '.join(f'{x:.2f} s {100 * v:.1f}%' for v, x in worst[1:4]) + ')')
    print('RESULT:', f'{bad} fault(s)' if bad else 'no faults in the numbers; now watch it'); sys.exit(bool(bad))
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('what', choices=('build', 'look', 'check')); p.add_argument('config'); p.add_argument('--out'); a = p.parse_args(); a.out or a.what == 'check' or p.error('--out is missing'); dict(build=build, look=look, check=check)[a.what](a.config, a.out)
