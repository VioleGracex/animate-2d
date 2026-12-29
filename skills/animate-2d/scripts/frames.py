#!/usr/bin/env python3
"""Drawn frames to a clip: takes painted sheets (figures side by side), puts every figure on one canvas and one ground line, writes the animation.

python frames.py SHEET.png [SHEET2.png ...] --out DIR [--hold 200,60,60,400] [--order 1,2,3,2] [--shift 3:12] [--air 3:60] [--scale 3:0.95] [--count 4] [--height 512] [--once]

Sheets with a transparent background (cut out with perfect-cutout) give game art; a flat colour works too, but only as a preview.
--hold ms for each shown frame (the last value repeats)   --shift FRAME:px to the right   --air FRAME:px above the ground   --count figures expected in each sheet
Frame numbers count the figures from left to right through all sheets, from 1. DIR gets 01.png ..., sheet.png, clip.json, clip.gif, check.jpg.
Needs numpy, scipy, Pillow."""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
def load(p):
    a = np.asarray(Image.open(p).convert('RGBA')).copy()
    if (a[..., 3] < 10).mean() > .05: return a, True
    b = np.concatenate([a[:4].reshape(-1, 4), a[-4:].reshape(-1, 4), a[:, :4].reshape(-1, 4), a[:, -4:].reshape(-1, 4)])[:, :3]; d = np.abs(a[..., :3].astype(int) - np.median(b, 0)).max(2); a[..., 3] = np.clip((d - 40) * 5, 0, 255); return a, False
def figures(a, p, want):      # joined paint = one figure, also when an arm reaches over the neighbour's column; small loose parts go to the nearest figure
    m = a[..., 3] > 40; q = nd.binary_dilation(m[::2, ::2], np.ones((3, 3))); lab, n = nd.label(q, np.ones((3, 3))); size = np.bincount(lab.ravel(), minlength=n + 1); size[0] = 0; big = [i for i in range(1, n + 1) if size[i] > .15 * size.max()]
    if want and len(big) != want: sys.exit(f'{p}: {len(big)} figures found, {want} expected. Figures that touch: paint with wider gaps, or cut the sheet into single pictures')
    near = nd.distance_transform_edt(~np.isin(lab, big), return_distances=False, return_indices=True); own = lab[tuple(near)]
    for i in range(1, n + 1):      # a loose part belongs as a whole to one figure
        if size[i] and i not in big: k = lab == i; own[k] = np.bincount(own[k]).argmax()
    own = own.repeat(2, 0).repeat(2, 1)[:m.shape[0], :m.shape[1]]; o = []
    for i in big:
        k = m & (own == i); y, x = np.nonzero(k.any(1))[0], np.nonzero(k.any(0))[0]; y0, y1, x0, x1 = y[0], y[-1] + 1, x[0], x[-1] + 1
        if x0 < 2 or y0 < 2 or x1 > m.shape[1] - 2 or y1 > m.shape[0] - 2: print('WARNING', p, 'a figure touches the edge of the picture: it is probably cut off')
        c = a[y0:y1, x0:x1].copy(); c[..., 3] = np.where(own[y0:y1, x0:x1] == i, c[..., 3], 0); f = np.nonzero(k[y1 - max(3, (y1 - y0) // 16):y1].any(0))[0]; o.append(((f[0] + f[-1]) / 2, Image.fromarray(c)))
    return [im for _, im in sorted(o, key=lambda t: t[0])]      # left to right by the feet
def head(im):      # widest unbroken row in the upper third: raised arms beside the head do not count
    m = np.asarray(im)[..., 3] > 128; w = []
    for r in m[:max(1, int(len(m) * .4))]: e = np.flatnonzero(np.diff(np.r_[0, r, 0])); w.append((e[1::2] - e[::2]).max() if len(e) else 0)
    return float(np.percentile(w, 90))
def foot(im): m = np.asarray(im)[..., 3] > 128; x = np.nonzero(m[int(len(m) * .94):].any(0))[0]; return (x[0] + x[-1]) / 2 if len(x) else im.width / 2
def pairs(s, f): return {int(k): f(v) for k, v in (q.split(':') for q in s.split(',') if q)}
if __name__ == '__main__':
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('sheets', nargs='+'); A.add_argument('--out', required=True)
    for n in ('hold', 'order', 'shift', 'air', 'scale'): A.add_argument('--' + n, default='')
    A.add_argument('--count', type=int); A.add_argument('--height', type=int, default=0, help='height of the tallest figure in px, never larger than painted'); A.add_argument('--once', action='store_true', help='does not loop'); a = A.parse_args()
    F, clean = [], True
    for p in a.sheets: im, ok = load(p); clean &= ok; F += figures(im, p, a.count)
    if not F: sys.exit('no figure found')
    sc = pairs(a.scale, float); sh = pairs(a.shift, float); air = pairs(a.air, float); z = min(1, a.height / max(f.height for f in F)) if a.height else 1
    F = [f.resize((max(1, round(f.width * z * sc.get(i, 1))), max(1, round(f.height * z * sc.get(i, 1)))), Image.LANCZOS) if z * sc.get(i, 1) != 1 else f for i, f in enumerate(F, 1)]
    H = [head(f) for f in F]; mid = float(np.median(H)); odd = [f'{i}: {h / mid:.2f}' for i, h in enumerate(H, 1) if abs(h / mid - 1) > .06]
    L = [foot(f) - sh.get(i, 0) for i, f in enumerate(F, 1)]; left = max(L); right = max(f.width - l for f, l in zip(F, L)); top = max(f.height + air.get(i, 0) for i, f in enumerate(F, 1)); m = max(8, round(top * .04)); W, T = round(left + right) + 2 * m, round(top) + 2 * m; os.makedirs(a.out, exist_ok=True); C = []
    for i, (f, l) in enumerate(zip(F, L), 1): c = Image.new('RGBA', (W, T)); c.alpha_composite(f, (round(m + left - l), round(T - m - air.get(i, 0) - f.height))); c.save(f'{a.out}/{i:02d}.png'); C.append(c)
    order = [int(x) for x in a.order.split(',')] if a.order else list(range(1, len(C) + 1))
    if min(order) < 1 or max(order) > len(C): sys.exit(f'--order names a frame that does not exist, there are {len(C)}')
    hold = [int(x) for x in a.hold.split(',')] if a.hold else [100]; hold = (hold + [hold[-1]] * len(order))[:len(order)]
    s = Image.new('RGBA', (W * len(C), T)); [s.paste(c, (W * i, 0)) for i, c in enumerate(C)]; s.save(f'{a.out}/sheet.png')
    json.dump(dict(frame=[W, T], frames=len(C), pivot=[round((m + left) / W, 4), round(m / T, 4)], loop=not a.once, clip=[dict(frame=o, ms=h) for o, h in zip(order, hold)]), open(f'{a.out}/clip.json', 'w'), indent=1)
    def on(c, col=(236, 236, 236)): b = Image.new('RGB', c.size, col); b.paste(c, (0, 0), c); return b
    k = min(1, 480 / T); g = [on(C[o - 1]).resize((round(W * k), round(T * k)), Image.LANCZOS) for o in order]; all_ = Image.new('RGB', (g[0].width, g[0].height * len(g))); [all_.paste(q, (0, q.height * i)) for i, q in enumerate(g)]; pal = all_.quantize(255); q = [x.quantize(palette=pal, dither=0) for x in g]
    q[0].save(f'{a.out}/clip.gif', save_all=True, append_images=q[1:], duration=hold, disposal=1, **({} if a.once else dict(loop=0)))
    k = min(1, 300 / T); r = Image.new('RGB', (round(W * k) * len(C), round(T * k) + 14), 'white'); d = ImageDraw.Draw(r)
    for i, c in enumerate(C): r.paste(on(c).resize((round(W * k), round(T * k)), Image.LANCZOS), (i * round(W * k), 14)); d.text((i * round(W * k) + 3, 1), f'{i + 1}  head {H[i] / mid:.2f}', fill='black')
    y = 14 + round((T - m) * k); d.line((0, y, r.width, y), fill=(220, 40, 40)); r.save(f'{a.out}/check.jpg', quality=90)
    print(f'{len(C)} drawings, {len(order)} shown, {sum(hold)} ms, canvas {W}x{T}'); clean or print('PREVIEW ONLY: flat background removed roughly. Cut the sheets out with perfect-cutout for the game')
    print('HEAD SIZE differs (1.00 = the others), look at check.jpg: ' + ', '.join(odd) + '  (a side view, flying hair, or a raised arm or thing touching the head may explain it)' if odd else 'head sizes agree'); print('now look at check.jpg and play clip.gif')
