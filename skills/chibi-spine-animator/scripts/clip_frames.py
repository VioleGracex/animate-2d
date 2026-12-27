#!/usr/bin/env python3
"""Split a reference clip (GIF, animated WebP, MP4) into transparent PNG frames for measuring, and report its timing and faults.

python clip_frames.py CLIP --out DIR [--start 0 --end N] [--tol 38]

The flat background is read from the picture's border and removed from the outside in. Good enough to MEASURE with, not for game art (use perfect-cutout there).
Prints: frame time, copies of the previous frame, how much changes per frame, whether the clip pauses at its loop point, and where a full cycle may start and end.
Needs numpy, opencv-python, Pillow."""
import argparse, os
import cv2, numpy as np
from PIL import Image
def read(path):
    if path.lower().endswith(('.mp4', '.mov', '.webm')):
        c = cv2.VideoCapture(path); fps = c.get(cv2.CAP_PROP_FPS) or 30; F = []
        while True:
            ok, f = c.read()
            if not ok: break
            F.append(np.dstack([f[..., ::-1], np.full(f.shape[:2], 255, np.uint8)]))
        return F, [1000 / fps] * len(F)
    im = Image.open(path); F, D = [], []
    for i in range(getattr(im, 'n_frames', 1)): im.seek(i); D.append(im.info.get('duration', 100)); F.append(np.asarray(im.convert('RGBA')).copy())
    return F, D
def cut(a, tol):
    if (a[..., 3] < 10).mean() > .05: return a      # already transparent
    b = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])[:, :3].astype(np.float32); bg = np.median(b, 0); spread = np.abs(b - bg).max(1); d = np.abs(a[..., :3].astype(np.float32) - bg).max(2)
    m = (d < tol).astype(np.uint8); n, l = cv2.connectedComponents(m); edge = np.unique(np.concatenate([l[0], l[-1], l[:, 0], l[:, -1]])); gone = np.isin(l, edge[edge > 0]) & (m > 0)
    hue = bg - bg.mean()
    if np.abs(hue).max() > 60: gone |= d < tol * .7      # a strong key colour is also removed inside closed gaps
    fig = (~gone).astype(np.uint8); n, l, st, _ = cv2.connectedComponentsWithStats(fig)
    if n > 1: big = st[1:, 4].max(); fig = np.isin(l, 1 + np.where(st[1:, 4] > big * .002)[0])
    if np.abs(hue).max() > 60:      # rim pixels that still lean to the key colour would count as figure
        rim = cv2.erode(fig.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0; c = a[..., :3].astype(np.float32); c -= c.mean(2, keepdims=True); fig = (fig > 0) & ~(rim & (c @ (hue / np.linalg.norm(hue)) > 14))
    o = a.copy(); o[..., 3] = np.where(fig, 255, 0); o[o[..., 3] == 0] = 0; cut.noisy = float((spread > tol).mean()); return o
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('clip'); p.add_argument('--out', required=True); p.add_argument('--start', type=int, default=0); p.add_argument('--end', type=int); p.add_argument('--tol', type=float, default=38); a = p.parse_args()
    F, D = read(a.clip); F, D = F[a.start:a.end], D[a.start:a.end]; os.makedirs(a.out, exist_ok=True)
    if any(f.endswith('.png') for f in os.listdir(a.out)): raise SystemExit(f'ERROR: {a.out} already holds PNG files; give an empty folder')
    cut.noisy = 0; C = [cut(f, a.tol) for f in F]
    for i, c in enumerate(C): Image.fromarray(c).save(os.path.join(a.out, f'{i:03d}.png'))
    n = len(C); print(f'{n} frames, {F[0].shape[1]} x {F[0].shape[0]}, {np.mean(D):.0f} ms each, {sum(D) / 1000:.2f} s')
    if cut.noisy > .15: print('WARNING: the border is not one flat colour, or the figure touches it. Look at the frames before measuring anything.')
    m = [c[..., 3] > 0 for c in C]; ys = [np.where(q)[0] for q in m]
    for i, q in enumerate(m):
        s = [k for k, e in dict(left=q[:, 0], right=q[:, -1], top=q[0], bottom=q[-1]).items() if e.any()]
        if s: print(f'WARNING: frame {i} is cut by the picture edge: {", ".join(s)}'); break
    H = max(y.max() - y.min() for y in ys); print(f'figure height {H} px. Rig art is usually 3 to 4 times that: read MOTION from this clip, not drawing detail')
    if n < 3: return
    s = [cv2.GaussianBlur(np.where(c[..., 3:] > 0, c[..., :3], 128).astype(np.float32), (0, 0), 2) for c in C]; diff = lambda i, j: float(np.abs(s[i] - s[j]).mean()); ch = [diff(i, (i + 1) % n) for i in range(n)]; med = float(np.median(ch[:-1]))
    print('change to the next frame:', ' '.join(f'{x:.1f}' for x in ch[:-1]), '| last to first:', f'{ch[-1]:.1f}')
    dup = [i + 1 for i, x in enumerate(ch[:-1]) if x < .15 * med]
    if dup: print('copies of the frame before (skip them when measuring speed):', dup)
    if ch[-1] > 2 * med: print('LOOP: the end jumps back to the start. Pick the cycle below, or use the clip only for its poses.')
    elif min(ch[-1], ch[0], ch[-2]) < .45 * med: print('LOOP: the clip nearly stands still at its loop point. In a loop, even that pause out in the rig; a one-time action rests there by nature.')
    P = np.array([[diff(i, j) for j in range(n)] for i in range(n)]); best = sorted((P[i, j] + abs(ch[i] - ch[j - 1]) * .3, i, j) for i in range(n) for j in range(i + 6, n))[:3]; print('best cycles inside the clip (first frame, frame that repeats it, difference):', [(i, j, round(float(P[i, j]), 1)) for _, i, j in best])
if __name__ == '__main__': main()
