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
class Heads:
    def __init__(s, c, base, crown, chin, resized):      # crown, chin: heights on the body, in rig units
        d = os.path.join(base, c['dir']); s.n = c.get('count', 16); s.step = 360 / s.n; k = s.k = c['scale']; s.axis, s.top, s.crown = c['axis'] * k, c['top'] * k, crown
        if s.n % 2: sys.exit('ERROR: heads: give an even number of drawings')
        get = lambda f: resized(np.asarray(Image.open(f).convert('RGBA')).astype(np.float32), k); s.im = [get(f'{d}/head_{i:02d}.png') for i in range(s.n)]
        s.blink = {i: get(f) for i in range(s.n) for f in [f'{d}/head_{i:02d}_blink.png'] if os.path.exists(f)}
        low = np.median([np.where((a[..., 3] > 90).sum(1) > 25)[0][-1] for a in s.im]); s.h = low - s.top; s.y = np.array([crown - f * s.h for f in LEVELS]); s.edge = np.array([[s.measure(a, f) for f in LEVELS] for a in s.im])      # view, row, (left, right) from the axis
        A = np.arange(s.n + 1) * s.step; s.line = CubicSpline(A, np.concatenate([s.edge, s.edge[:1]]), bc_type='periodic'); s.half = (s.edge[..., 1] - s.edge[..., 0]).mean(0) / 2; s.half /= s.half.max(); s.slide = np.array([s.match(i, (i + 1) % s.n) for i in range(s.n)])
    def measure(s, a, f):
        y = int(s.top + f * s.h); w = max(3, int(.025 * s.h)); m = a[max(0, y - w):y + w, :, 3] > 90; e = np.array([(q[0], q[-1]) for q in (np.where(r)[0] for r in m) if len(q)], float); return np.median(e, 0) - s.axis
    def strip(s, i, slide, to):      # drawing i on a small grid, middle moved by slide, edges on the outline 'to'
        N = np.linspace(-.85, .85, 69); f = np.linspace(.2, .78, 48)[:, None]; r = lambda t: np.interp(f[:, 0], LEVELS, t)[:, None]; l0, r0, l1, r1, g = r(s.edge[i, :, 0]), r(s.edge[i, :, 1]), r(to[:, 0]), r(to[:, 1]), r(s.half)
        push = slide * g + (l1 + r1 - l0 - r0) / 2; want = (l1 + r1) / 2 + N * (r1 - l1) / 2; x = want.copy()
        for _ in range(8):      # the place in the drawing that lands on each wanted place
            n = np.clip((x - (l0 + r0) / 2) / ((r0 - l0) / 2), -1, 1); z = 1 - n * n; x = want - z * push - (1 - z) * np.where(n < 0, l1 - l0, r1 - r0)
        a = s.im[i]; return a[(s.top + f * s.h).astype(int), np.clip((x + s.axis).round().astype(int), 0, a.shape[1] - 1), :3]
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
            u = near(a - p * s.step) % 360 / s.step; k = 2 * int(np.floor((u + 1) / 2)); d = u - k; i = (k + p) % s.n; fw, bw = s.slide[i] / 2, s.slide[(i - 1) % s.n] / 2; at = lambda i, d: s.slide[i] * d if d >= 0 else s.slide[(i - 1) % s.n] * d
            if abs(d) <= .5: x = at(i, d)
            else: q = abs(d) - .5; x0 = at(i, .5 * np.sign(d)); x1 = at((i + 2 * int(np.sign(d))) % s.n, -.5 * np.sign(d)); x = x0 + (x1 - x0) * q      # off screen: on its way to the next drawing (q 0..1 lies in two halves)
            for r in range(len(LEVELS)): o[f'hd{r}_{"ab"[p]}'] = (E[r].mean() + x * s.half[r], s.y[r])
        for r in range(len(LEVELS)): o[f'hd{r}_l'], o[f'hd{r}_r'] = (E[r, 0], s.y[r]), (E[r, 1], s.y[r])
        return o
    def weights(s, i, x, y):      # x from the axis, y height
        f = np.interp(-y, -s.y, np.arange(len(s.y))); r0 = min(int(f), len(s.y) - 2); o = {}; q = 'ab'[i % 2]
        for r, w in ((r0, 1 - (f - r0)), (r0 + 1, f - r0)):
            l, e = s.edge[i, r]; n = np.clip((x - (l + e) / 2) / ((e - l) / 2), -1, 1); z = 1 - n * n
            for b, v in ((f'hd{r}_{q}', z * w), (f'hd{r}_{"l" if n < 0 else "r"}', (1 - z) * w)): o[b] = o.get(b, 0) + v
        t = sum(v for v in o.values() if v > .004); return {b: v / t for b, v in o.items() if v > .004}
    def pick(s, a): return np.round(np.asarray(a) / s.step).astype(int) % s.n
