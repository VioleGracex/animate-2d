"""Shared pieces of the standing-rig builder (stand.py): bones, meshes, limbs, knees on a curve, fitting a painting onto the still."""
import math
import numpy as np, cv2; from PIL import Image; from scipy import ndimage as nd
B = []; BW = {}; J = {}; W, H = 738, 1485      # filled by stand_build / stand
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
def bone(n, p=None, wx=0, wy=0, rot=0, length=0):
    px, py, pr = BW.get(p, (0, 0, 0)); r = math.radians(-pr); dx, dy = wx - px, wy - py; b = dict(name=n); 
    if p: b['parent'] = p
    b.update(x=round(dx * math.cos(r) - dy * math.sin(r), 2), y=round(dx * math.sin(r) + dy * math.cos(r), 2), rotation=round(rot - pr, 2), length=round(length, 2)); B.append(b); BW[n] = (wx, wy, rot)
def mesh(path, x0, y1, w, h, cols, rows, wf):      # weighted grid in world setup space
    P = [(c, 0) for c in range(cols + 1)] + [(cols, r) for r in range(1, rows + 1)] + [(c, rows) for c in range(cols - 1, -1, -1)] + [(0, r) for r in range(rows - 1, 0, -1)]; hull = len(P); P += [(c, r) for r in range(1, rows) for c in range(1, cols)]; I = {p: i for i, p in enumerate(P)}; N = [b['name'] for b in B]; uv = []; V = []; T = []
    for c, r in P:
        u, v = c / cols, r / rows; uv += [round(u, 5), round(v, 5)]; x, y = x0 + u * w, y1 - v * h; W = [(n, k) for n, k in wf(u, v) if k > .001]; V.append(len(W))
        for n, k in W: bx, by, br = BW[n]; q = math.radians(-br); V += [N.index(n), round((x - bx) * math.cos(q) - (y - by) * math.sin(q), 2), round((x - bx) * math.sin(q) + (y - by) * math.cos(q), 2), round(k, 4)]
    for r in range(rows):
        for c in range(cols): a, b, d, e = I[c, r], I[c + 1, r], I[c, r + 1], I[c + 1, r + 1]; T += [d, e, a, e, b, a]
    return dict(type='mesh', path=path, uvs=uv, triangles=T, vertices=V, hull=hull, width=round(w, 2), height=round(h, 2))
def limb(im, chain, joints, soft, cols, rows, wide=None, cap=0):      # weights slide from bone to bone around every joint
    n, x0, y1, W, H = im; pts = [np.array(J[j]) for j in joints]
    def wf(u, v):
        q = np.array([x0 + u * W, y1 - v * H]); ws = [1.]; 
        for i in range(1, len(pts)):
            d0 = pts[i] - pts[i - 1]; d1 = (pts[i + 1] - pts[i]) if i + 1 < len(pts) else d0; b = d0 / np.linalg.norm(d0) + d1 / np.linalg.norm(d1); b /= np.linalg.norm(b); ws.append(sm(-soft[i - 1], soft[i - 1], float((q - pts[i]) @ b)))
        if wide:      # a shoe sticks out sideways: everything beside the ankle belongs to the foot, or the toe is dragged by the shin
            d = pts[-1] - pts[-2]; d = d / np.linalg.norm(d); r = q - pts[-1]; ws[-1] = max(ws[-1], sm(wide, wide + 14, float(r[0] * d[1] - r[1] * d[0])) * sm(-60, -35, float(r @ d)))
        o = []; 
        for i, c in enumerate(chain): k = ws[i] * np.prod([1 - x for x in ws[i + 1:]]) if i + 1 < len(ws) else ws[i]; o.append((c, k))
        if cap: d = pts[1] - pts[0]; t = 1 - sm(-cap * .15, cap, float((q - pts[0]) @ (d / np.linalg.norm(d)))); o = [('torso', t)] + [(c, k * (1 - t)) for c, k in o]      # the top of the sleeve stays sewn to the chest and bends further down: one shoulder line at any angle
        s = sum(k for _, k in o); return [(c, k / s) for c, k in o]
    return mesh(n, x0, y1, W, H, cols, rows, wf)
def parts(a):      # separate figures of one layer, left to right
    l, k = nd.label(a[..., 3] > 30); z = nd.sum(np.ones(l.shape), l, range(1, k + 1)); ids = [i + 1 for i in range(k) if z[i] > 2000]; ids.sort(key=lambda i: np.where(l == i)[1].mean()); o = []
    for i in ids: q = a.copy(); q[~nd.binary_dilation(l == i, iterations=2)] = 0; o.append(q)
    return o
KT = (1 / 6, 2 / 6, 3 / 6, 4 / 6, 5 / 6); KL = 90      # five knee bones on a curve that starts KL before the joint and ends KL after it
def arc(l1, e, t, KL=KL):      # point and direction on that curve, in the thigh's own frame (x along the thigh), knee bent by e degrees
    e = np.radians(np.where(np.abs(e) < .5, .5, e)); r = KL / np.tan(e / 2); return l1 - KL + r * np.sin(e * t), r * (1 - np.cos(e * t)), np.degrees(e * t)      # part of a circle: the bend is spread evenly
def keys(P, t): return {b: dict(rotate=[dict(time=round(float(u), 4), angle=round(float(a), 3)) for u, a in zip(t, r + 0 * t)], translate=[dict(time=round(float(u), 4), x=round(float(a), 2), y=round(float(c), 2)) for u, a, c in zip(t, x + 0 * t, y + 0 * t)]) for b, (r, x, y) in P.items()}
def pre(q): q = q.astype(np.float32); return np.dstack([q[..., :3] * q[..., 3:] / 255, q[..., 3]]).astype(np.float32)
def warp(a, k, x, y, w=W, h=H): q = cv2.warpAffine(pre(a.astype(np.float32)), np.float32([[k, 0, x], [0, k, y]]), (w, h), flags=cv2.INTER_CUBIC); q[..., :3] /= np.maximum(q[..., 3:] / 255, 1e-3); return q.clip(0, 255)
def small(q, d): q = cv2.resize(pre(q), (q.shape[1] // d, q.shape[0] // d), interpolation=cv2.INTER_AREA); return q
def cost(a, s, sm, k, x, y, d):      # robust: how badly the layer's solid pixels disagree with the still; pixels outside her count as a full miss
    q = cv2.warpAffine(a, np.float32([[k, 0, x / d], [0, k, y / d]]), (s.shape[1], s.shape[0]), flags=cv2.INTER_LINEAR); m = q[..., 3] > 235; e = np.abs(q[..., :3] - s[..., :3]).mean(2); e[sm] = 60; return float(np.minimum(e[m], 60).mean()) if m.sum() > 50 else 99
def fit(a, still, start=None):
    k0 = W / a.shape[1]; best = (9e9, *(start or (k0, 0, (H - a.shape[0] * k0) / 2))); cx, cy = a.shape[1] / 2, a.shape[0] / 2
    for d, st, sk, n in ((6, 16, .02, 3), (6, 6, .008, 3), (3, 3, .004, 3), (3, 1, .0015, 3)):
        s, aa = small(still, d), small(a, d); sm = s[..., 3] < 128; _, k, x, y = best; best = min([(cost(aa, s, sm, k + i * sk, x + u * st - i * sk * cx, y + v * st - i * sk * cy, d), k + i * sk, x + u * st - i * sk * cx, y + v * st - i * sk * cy) for i in (-1, 0, 1) for u in range(-n, n + 1) for v in range(-n, n + 1)])
    return best
def dots(im):
    """Lone bright dots on the edge of any figure (at most 3 bright pixels in a 5x5 window) get the colour around them. A strand always has more, so hair, glasses and wires stay."""
    a = np.asarray(im).copy(); al = a[..., 3].astype(int); L = a[..., :3].mean(2) * (al > 24); pad = lambda v: np.pad(v, 2, mode='edge')
    near = (al > 24) & (nd.distance_transform_edt(pad(al >= 40))[2:-2, 2:-2] <= 6); y, x = np.nonzero(near); P = pad(L)
    win = np.stack([P[y + i, x + j] for i in range(5) for j in range(5)], 1); s = np.sort(win, 1); m = win > 0; n = m.sum(1)
    k = (n >= 8) & (win[:, 12] > s[:, 21] + 26) & (win[:, 12] > 60)      # brighter than all but its own two neighbours
    y, x = y[k], x[k]; o = a.copy()
    for Y, X, w in zip(y, x, win[k]):
        q = np.nonzero((w > 0) & (w < w[12] - 20))[0]
        if len(q) < 5: continue
        c = np.stack([a[min(max(Y + i // 5 - 2, 0), a.shape[0] - 1), min(max(X + i % 5 - 2, 0), a.shape[1] - 1), :3] for i in q]); o[Y, X, :3] = np.median(c, 0)
    return Image.fromarray(o, 'RGBA')
def dashes(im):
    """Pale dashes in the outermost pixels of thick DARK cloth, boots, guns and hair masses get the ink beside them. Thin strands, coloured or light parts and warm rim light are never touched (23 Dec: rim() on those blackened hair tips)."""
    a = np.asarray(im).copy(); al = a[..., 3]; c = a[..., :3].astype(int); L = c.mean(2); r, g, b = c[..., 0], c[..., 1], c[..., 2]
    pad = lambda v: np.pad(v, 12, mode='edge'); cut = lambda v: v[12:-12, 12:-12]; body = pad(al > 150); d = nd.distance_transform_edt(body)
    thick = nd.distance_transform_edt(~(d > 6)) <= 7.5; deep = ((d > 3) & (d < 12)).astype(float); w = nd.gaussian_filter(deep, 4)      # paint 3 to 12 px inside says how dark the part is
    inner = nd.gaussian_filter(pad(L) * deep, 4) / np.maximum(w, 1e-4); dark = cut(thick & (w > .02) & (inner < 72))
    edge = (al > 0) & cut(nd.distance_transform_edt(pad(al >= 40)) <= 1.6); warm = (r >= g) & (c.max(2) - c.min(2) > 22)
    ink = np.where(al > 150, L, 999); lo = nd.minimum_filter(ink, 5); k = edge & dark & ~warm & (lo < 50) & (L > lo + 14); H, W = al.shape
    for y, x in zip(*np.nonzero(k)):
        y0, x0 = max(y - 2, 0), max(x - 2, 0); q = ink[y0:y + 3, x0:x + 3]; i, j = np.unravel_index(q.argmin(), q.shape); a[y, x, :3] = c[y0 + i, x0 + j]
    return Image.fromarray(a, 'RGBA')
def crumbs(im, raw):
    """Clear leftovers of background in closed gaps: paint in the raw picture that is as bright as the background and leans to its colour, see-through and joined to an opening. Dark thin hairs stay."""
    a = np.asarray(im).copy(); p = np.asarray(raw.convert('RGB')).astype(int); al = a[..., 3]
    e = p[:max(4, len(p) // 100)].reshape(-1, 3).mean(0); hi = e > 128; lo = ~hi
    if not hi.any() or not lo.any() or p.shape[:2] != al.shape: return im
    c = (p[..., hi].min(-1) > 178) & (p[..., hi].min(-1) - p[..., lo].max(-1) > 34)
    lab, n = nd.label(c | (al < 14), np.ones((3, 3))); open_ = np.zeros(n + 1, bool); open_[np.unique(lab[al < 14])] = True; open_[0] = False
    c &= open_[lab] & (al < 150); core = nd.binary_opening(al > 170, np.ones((2, 2))); al[c & (nd.distance_transform_edt(~core) > 1.5)] = 0      # solid paint is never touched: light hair tips lean to the background too
    lab, n = nd.label(al > 8, np.ones((3, 3))); size = np.bincount(lab.ravel()); top = nd.maximum(al, lab, np.arange(n + 1))
    al[((size < 14) | (top < 40))[lab]] = 0      # single dots left floating
    return Image.fromarray(a, 'RGBA')
def strength(a, key):      # how strongly a pixel shows the background colour
    r, g, b = (a[..., i] for i in range(3)); return g - np.maximum(r, b) if key == 'green' else b - np.maximum(r, g) if key == 'blue' else np.minimum(r, b) - g
def unkey(a, key):      # background colour leaning into the edge; deeper paint is not touched
    e = nd.distance_transform_edt(np.pad(a[..., 3] > 128, 1))[1:-1, 1:-1] < 6; r, g, b = (a[..., i] for i in range(3))
    if key == 'blue': a[..., 2] = np.where(e, np.minimum(b, np.maximum(r, g) * 1.03 + 6), b)
    elif key == 'green': a[..., 1] = np.where(e, np.minimum(g, np.maximum(r, b)), g)
    else: s = np.where(e, np.maximum(0, np.minimum(r, b) - g - 6), 0); a[..., 0] -= s; a[..., 2] -= s
    return a
KEYS = dict(green=(0, 255, 0), blue=(0, 0, 255), magenta=(255, 0, 255))
