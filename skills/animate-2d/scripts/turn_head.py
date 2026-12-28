"""The head of a 360 turn (used by turn.py when the settings have "heads"): many whole drawings of the head, 16 or more, on one round lattice.

Why not two layers and eight views like the body: a head is a ball with a face on it. Eight views leave 45 degrees between two drawings, and bending
a drawing that far shears the skull and pulls the nose into a snout. With 16 drawings each one is bent by 11 degrees at most.
How: five rows of bones from crown to hair ends. In each row the two outer bones follow the outline, which runs smoothly through the outlines of all
drawings; the middle slides by the amount MEASURED between two neighbouring drawings, so eyes and strands meet where one drawing replaces the next.
The slide is smaller where the skull is narrower: the crown stays on top."""
import os, sys
import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
LEVELS = (.04, .24, .48, .72, .96)      # rows, as a share of the way from the crown to the hair ends
near = lambda a: (np.asarray(a) + 180) % 360 - 180
smooth = lambda u: (lambda u: u * u * (3 - 2 * u))(np.clip(u, 0, 1))
def unspill(a, band=7):      # pictures painted on green: near the edge no colour may be greener than the cloth, skin and hair colours are; olive lines become brown again
    from scipy.ndimage import distance_transform_edt as D
    m = np.pad(a[..., 3] > 250, 1); near_edge = np.clip((band + 2 - D(m)[1:-1, 1:-1]) / 2, 0, 1); R, G, B = (a[..., i] for i in range(3)); lo, hi = np.minimum(R, B), np.maximum(R, B)
    cap = lo + np.where(R > B, .52, .68) * (hi - lo); a = a.copy(); a[..., 1] = G - np.maximum(G - cap, 0) * near_edge; return a
def even(D):      # painted angles are never exact: one drawing looks 15 degrees on, the next 30. Smooth the speed and give each drawing a small lasting shift instead, so the surface runs evenly and still meets at every swap
    from scipy.ndimage import gaussian_filter1d
    D = np.asarray(D, float); r = gaussian_filter1d(D, 1.4, mode='wrap'); o = np.concatenate([[0], np.cumsum(r - D)[:-1]]); return r, o - (o.max() + o.min()) / 2
def travel(slide, step, a, p):      # where the middle of family p (even or odd drawings) stands at angle a, measured from the middle of the outline; slide = (way from drawing i to i + 1, lasting shift of drawing i)
    way, off = slide; n = len(way); u = near(a - p * step) % 360 / step; k = 2 * int(np.floor((u + 1) / 2)); d = u - k; i = (k + p) % n; at = lambda i, d: off[i % n] + (way[i % n] if d >= 0 else way[(i - 1) % n]) * d
    if abs(d) <= .5: return at(i, d)
    q = abs(d) - .5; x0 = at(i, .5 * np.sign(d)); x1 = at(i + 2 * int(np.sign(d)), -.5 * np.sign(d)); return x0 + (x1 - x0) * q      # off screen: on its way to the next drawing
def chest_slides(V):      # the same measurement for the chest: how far buttons, seams and bow travel from each view to the next
    from scipy.ndimage import gaussian_filter as G
    S = []; step = 360 / len(V); N = np.linspace(-.8, .8, 65); f = np.linspace(0, 1, 44)[:, None]
    for v in V:
        C = np.zeros((*v.L['body'].shape[:2], 3), np.float32) + 128
        for n in ('jacket_far', 'body', 'jacket', 'bow'):
            if n in v.L: k = v.L[n][..., 3:] / 255; C = C * (1 - k) + v.L[n][..., :3] * k
        y0, y1 = v.J['chest'][1] + 60, v.J['hem'][1] + 20; y = y0 + (y1 - y0) * f; k = np.clip((v.J['chest'][1] - y) / (v.J['chest'][1] - v.J['hem'][1]), 0, 1); S.append((v, C, y, np.array(v.J['chest_e'])[None] * (1 - k) + np.array(v.J['hem_e'])[None] * k))
    def strip(s, slide, to):
        v, C, y, e = s; l0, r0, l1, r1 = e[:, :1], e[:, 1:], to[:, :1], to[:, 1:]; push = slide + (l1 + r1 - l0 - r0) / 2; want = (l1 + r1) / 2 + N * (r1 - l1) / 2; x = want.copy()
        for _ in range(8): n = np.clip((x - (l0 + r0) / 2) / ((r0 - l0) / 2), -1, 1); z = 1 - n * n; x = want - z * push - (1 - z) * np.where(n < 0, l1 - l0, r1 - r0)
        return C[np.clip(v.oy - y, 0, C.shape[0] - 1).astype(int), np.clip(x + v.ox, 0, C.shape[1] - 1).astype(int)]
    out = []
    for i in range(len(V)):
        a, b = S[i], S[(i + 1) % len(V)]; to = (a[3] + b[3]) / 2; full = np.mean(to[:, 1] - to[:, 0]) / 2 * np.sin(np.radians(step)); best = []
        for d in -full * np.linspace(.2, 1.7, 46): p, q = (G(strip(s, t, to), (1.2, 1.2, 0)) for s, t in ((a, d / 2), (b, -d / 2))); best.append((np.minimum(np.abs(p - q).sum(-1), 160).mean() * (1 + .35 * abs(-d / full - .8)), d))
        out.append(min(best)[1])
    return np.array(out)
class Heads:
    def __init__(s, c, base, crown, chin, resized):      # crown, chin: heights on the body, in rig units
        d = os.path.join(base, c['dir']); s.n = c.get('count', 16); s.step = 360 / s.n; k = s.k = c['scale']; s.axis, s.top, s.crown = c['axis'] * k, c['top'] * k, crown; s.chin = chin; s.ax = s.axis + k * np.array(c.get('neck', [0] * s.n), float)      # neck: how far the painted neck stands beside the axis, one number for each drawing
        s.neck = None
        if 'neck_picture' in c:      # one neck for all angles: width on the body, and how far it reaches up behind the jaw
            a = np.asarray(Image.open(os.path.join(d, c['neck_picture'])).convert('RGBA')).astype(np.float32); s.neck = resized(a, c.get('neck_width', 56) / a.shape[1]); s.neck_top = chin + c.get('neck_up', 30)
        if s.n % 2: sys.exit('ERROR: heads: give an even number of drawings')
        clean = unspill if c.get('unspill') else lambda a: a; get = lambda f: resized(clean(np.asarray(Image.open(f).convert('RGBA')).astype(np.float32)), k); s.im = [get(f'{d}/head_{i:02d}.png') for i in range(s.n)]
        s.blink = {i: get(f) for i in range(s.n) for f in [f'{d}/head_{i:02d}_blink.png'] if os.path.exists(f)}
        low = np.median([np.where((a[..., 3] > 90).sum(1) > 25)[0][-1] for a in s.im]); s.h = low - s.top; s.y = np.array([crown - f * s.h for f in LEVELS]); s.edge = np.array([[s.measure(a, f) - [s.ax[i] - s.axis] * 2 for f in LEVELS] for i, a in enumerate(s.im)])      # view, row, (left, right) from the axis
        A = np.arange(s.n + 1) * s.step; s.line = CubicSpline(A, np.concatenate([s.edge, s.edge[:1]]), bc_type='periodic'); s.half = (s.edge[..., 1] - s.edge[..., 0]).mean(0) / 2; s.half /= s.half.max(); s.slide = np.array([s.match(i, (i + 1) % s.n) for i in range(s.n)]); s.even = even(s.slide)
    def measure(s, a, f):
        y = int(s.top + f * s.h); w = max(3, int(.025 * s.h)); m = a[max(0, y - w):y + w, :, 3] > 90; e = np.array([(q[0], q[-1]) for q in (np.where(r)[0] for r in m) if len(q)], float); return np.median(e, 0) - s.axis
    def strip(s, i, slide, to):      # drawing i on a small grid, middle moved by slide, edges on the outline 'to'
        N = np.linspace(-.85, .85, 69); f = np.linspace(.2, .78, 48)[:, None]; r = lambda t: np.interp(f[:, 0], LEVELS, t)[:, None]; l0, r0, l1, r1, g = r(s.edge[i, :, 0]), r(s.edge[i, :, 1]), r(to[:, 0]), r(to[:, 1]), r(s.half)
        push = slide * g + (l1 + r1 - l0 - r0) / 2; want = (l1 + r1) / 2 + N * (r1 - l1) / 2; x = want.copy()
        for _ in range(8):      # the place in the drawing that lands on each wanted place
            n = np.clip((x - (l0 + r0) / 2) / ((r0 - l0) / 2), -1, 1); z = 1 - n * n; x = want - z * push - (1 - z) * np.where(n < 0, l1 - l0, r1 - r0)
        a = s.im[i]; return a[(s.top + f * s.h).astype(int), np.clip((x + s.ax[i]).round().astype(int), 0, a.shape[1] - 1), :3]
    def match(s, i, j):      # how far the middle travels from drawing i to drawing j (to the left = minus); plain hair has little to hold on to, so the true turn of a ball pulls gently
        from scipy.ndimage import gaussian_filter as G
        to = s.line((i + .5) * s.step); R = s.half.max() * (s.edge[i, 2, 1] - s.edge[i, 2, 0]) / 2; q = np.sin(np.radians(s.step)); best = []
        for d in np.linspace(-.5 * q, -1.5 * q, 27) * R: p, w = (G(s.strip(v, t, to), (1.2, 1.2, 0)) for v, t in ((i, d / 2), (j, -d / 2))); best.append((np.minimum(np.abs(p - w).sum(-1), 160).mean() * (1 + .6 * abs(d / R / q + 1)), d))
        return min(best)[1]
    def names(s): return [f'head_{i:02d}' for i in range(s.n)]
    def tree(s): return [(f'hd{r}_{q}', 'head') for r in range(len(LEVELS)) for q in 'lrab']
    def rest(s, i):      # where the bones stand for drawing i, from the axis
        return {f'hd{r}_{q}': (s.edge[i, r, 'lr'.index(q)] if q in 'lr' else s.edge[i, r].mean(), s.y[r]) for r in range(len(LEVELS)) for q in 'lrab'}
    def pose(s, a):      # where they stand when the head looks to angle a
        E = s.line(a % 360); o = {}
        for p in (0, 1):
            x = travel(s.even, s.step, a, p)
            for r in range(len(LEVELS)): o[f'hd{r}_{"ab"[p]}'] = (E[r].mean() + x * s.half[r], s.y[r])
        for r in range(len(LEVELS)): o[f'hd{r}_l'], o[f'hd{r}_r'] = (E[r, 0], s.y[r]), (E[r, 1], s.y[r])
        return o
    def weights(s, i, x, y):      # x from the axis, y height
        f = np.interp(-y, -s.y, np.arange(len(s.y))); r0 = min(int(f), len(s.y) - 2); o = {}; q = 'ab'[i % 2]
        for r, w in ((r0, 1 - (f - r0)), (r0 + 1, f - r0)):
            l, e = s.edge[i, r]; n = np.clip((x - (l + e) / 2) / ((e - l) / 2), -1, 1); z = 1 - n * n
            for b, v in ((f'hd{r}_{q}', z * w), (f'hd{r}_{"l" if n < 0 else "r"}', (1 - z) * w)): o[b] = o.get(b, 0) + v
        t = sum(v for v in o.values() if v > .004); return {b: v / t for b, v in o.items() if v > .004}
    def seen(s, i): return np.cos(np.radians(i * s.step)) > -.2      # from behind the hair hides the neck
    def pick(s, a): return np.round(np.asarray(a) / s.step).astype(int) % s.n
