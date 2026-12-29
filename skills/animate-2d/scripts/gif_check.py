#!/usr/bin/env python3
"""Is a generated reference GIF worth looking at? Finds what a program can find, and draws the sheet for what only eyes find.

python gif_check.py CLIP.gif [more.gif ...] [--ref STANDING.png] [--moves] [--sheet all.jpg]
python gif_check.py CLIP.gif --loop looped.gif [--from 8]          cut a clip that has a lead-in to its best loop

Flat background only (its colour is read from the border). FAIL: figure cut at an edge, taller or shorter at the end than at the start, legs that grew
(--ref: hair width against body height, the drawing the clip must end in), a floor shadow. --moves: the clip may end in another height (knocked down, sitting, getting up).
Exit code 1 when a clip fails. PASS only means: now look at the sheet. Needs numpy, Pillow."""
import argparse, sys
import numpy as np
from PIL import Image, ImageDraw
def frames(p):
    im = Image.open(p); o = []
    for i in range(getattr(im, 'n_frames', 1)):
        im.seek(i); a = im.convert('RGBA'); b = Image.new('RGBA', a.size, (0, 255, 0, 255)); b.alpha_composite(a); o.append(np.asarray(b.convert('RGB')).astype(np.int16))
    return o, im.info.get('duration', 100)
def ground(a): return np.median(np.concatenate([a[:6].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)]), 0)
def figure(a, bg): return np.abs(a - bg.astype(np.int16)).max(2) > 70
def rows(m): y = np.nonzero(m.sum(1) > max(3, m.shape[1] / 120))[0]; return (y[0], y[-1] + 1) if len(y) else (0, 0)
def height(m): y0, y1 = rows(m); return (y1 - y0) / m.shape[0]
def head(m):      # hair width against the whole height: falls when the legs grow
    y0, y1 = rows(m); return np.percentile(m[y0:y0 + max(1, int((y1 - y0) * .28))].sum(1), 90) / max(1, y1 - y0)
def shadow(a, bg):      # the background's own hue, only darker, in the lower part
    q = a[int(len(a) * .6):]; on = bg > 128; v = q[..., on].min(-1) / 255; return ((v > .35) & (v < .75) & (q[..., ~on].max(-1) < 60)).mean() if on.any() and not on.all() else 0
def judge(p, ref, moves):
    F, _ = frames(p); bg = ground(F[0]); M = [figure(a, bg) for a in F]; bad = []
    if len(F) < 8: return F, [f'only {len(F)} frames']
    for n, e in (('top', lambda m: m[1:3]), ('bottom', lambda m: m[-3:-1]), ('left', lambda m: m[:, 1:3]), ('right', lambda m: m[:, -3:-1])):
        t = [i for i, m in enumerate(M) if e(m).sum() > 12]
        if t: bad.append(f'cut at the {n} edge in frames {t[:6]}')
    r = height(M[-1]) / max(height(M[0]), 1e-6)
    if not moves and not .84 < r < 1.15: bad.append(f'height at the end is {r:.2f} of the start')
    if ref and not moves:
        a = Image.open(ref).convert('RGBA'); q = np.asarray(a)[..., 3] > 128
        if q.all(): c = np.asarray(a.convert('RGB')).astype(np.int16); q = figure(c, ground(c))
        k = head(M[-1]) / head(q)
        if k < .89: bad.append(f'legs grew: head is {k:.2f} of the drawing')
    s0 = shadow(F[0], bg); n = sum(shadow(a, bg) > s0 + .004 for a in F)
    if n > 5: bad.append(f'floor shadow in {n} frames')
    return F, bad
def strip(p, F):
    q = [Image.fromarray(F[round(i * (len(F) - 1) / 9)].astype('uint8')) for i in range(10)]; w, h = q[0].size; q = [x.resize((250, round(250 * h / w)), Image.LANCZOS) for x in q]
    r = Image.new('RGB', (2500, q[0].height + 14), 'white'); [r.paste(x, (i * 250, 14)) for i, x in enumerate(q)]; ImageDraw.Draw(r).text((3, 1), f'{p[-70:]}  {len(F)} frames', fill='black'); return r
def loop(p, out, first):
    F, ms = frames(p); n = len(F); G = [x[::2, ::2] for x in F]; d = lambda i, j: np.abs(G[i] - G[j]).mean()
    if n - first < 11: sys.exit('too few frames after --from')
    _, i, j = min((d(i, j) - .03 * (j - i), i, j) for i in range(first, n - 10) for j in range(i + 10, n))      # frame j is the same picture as i, so it is left out
    seam, step = d(i, j), np.mean([d(k, k + 1) for k in range(i, j)]); im = [Image.fromarray(x.astype('uint8')) for x in F[i:j]]; pal = im[len(im) // 2].quantize(255, method=0, dither=0); q = [x.quantize(palette=pal, dither=0) for x in im]
    q[0].save(out, save_all=True, append_images=q[1:], duration=ms, loop=0, disposal=1); print(f'{out}: frames {i} to {j - 1}, seam {seam:.2f}, normal step {step:.2f}' + ('' if seam < 3 * step + .5 else '   SEAM JUMPS: this clip has no loop in it, make it again'))
if __name__ == '__main__':
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('clips', nargs='+'); A.add_argument('--ref'); A.add_argument('--moves', action='store_true'); A.add_argument('--sheet'); A.add_argument('--loop'); A.add_argument('--from', dest='first', type=int, default=0); a = A.parse_args()
    if a.loop: loop(a.clips[0], a.loop, a.first); sys.exit()
    R, no = [], 0
    for p in a.clips:
        F, bad = judge(p, a.ref, a.moves); no += bool(bad); print('FAIL' if bad else 'PASS', p, '; '.join(bad)); a.sheet and R.append(strip(p, F))
    if R:
        o = Image.new('RGB', (2500, sum(r.height for r in R))); y = 0
        for r in R: o.paste(r, (0, y)); y += r.height
        o.save(a.sheet, quality=88); print('look at every row of', a.sheet)
    sys.exit(bool(no))
