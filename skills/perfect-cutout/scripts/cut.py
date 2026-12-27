#!/usr/bin/env python
"""Cut a drawing off its flat green / magenta / blue background: wedges, hair, holes, edge colour, resize, checks and proof sheet in one go.

  python cut.py raw.png out.png [--height 1400] [--trim]

  --key auto|green|magenta|blue   background colour (default auto)
  --height N     final height; the only resize that may ever happen        --trim   crop empty space left, right, top
  --paint keep|remove   what to do with big areas painted in the key's own hue (asked for when there are any)
  --glow-ok      accept glow, smoke or shadow painted onto the background
  --islands PX   delete loose specks smaller than this (default 40)        --line 0..1  smoothing along outlines when enlarging (default 0.5)
Writes out.png (straight alpha, edge colour bled outward) and out_proof.png. Exit code 0 = every check passed, 1 = NOT usable, 2 = wrong input.
"""
import argparse, os, sys
import cv2
import numpy as np
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heal_edges as H
from matte import frame_lines, ink_blur, matte


def stop(t): print("WRONG INPUT:", t); sys.exit(2)


def tidy(m, islands):
    """Loose specks go, see-through dots inside solid paint close. An opening is never closed when the picture shows key colour in it."""
    a, k = m["a"], m["k"]; lab, n = nd.label(a > .15, np.ones((3, 3)))
    if n:
        ix = range(1, n + 1); size = nd.sum(a > .15, lab, ix); solid = nd.maximum(a, lab, ix); keep = np.isin(lab, np.where((size >= islands) & (solid > .5))[0] + 1); a = np.where(nd.binary_dilation(keep, iterations=2), a, 0)
    lab, n = nd.label(a < .97)
    if n:
        ix = range(1, n + 1); size = nd.sum(a < .97, lab, ix); most = nd.maximum(k, lab, ix); a = np.where(np.isin(lab, np.where((size <= 12) & (most < .12))[0] + 1), 1, a)
    m["a"] = a.astype(np.float32)


def finish(c, a, k, line, islands, keyed):
    """One resize with the edge colour carried outward first, then outlines smoothed along their own direction only when enlarged."""
    if abs(k - 1) > 1e-3: r = H.heal(c, a, None, round(a.shape[0] * k), .6, line if k > 1 else 0)
    else: r = np.dstack([c, a])
    # enlarging sharpens edges and could shut a narrow wedge again: the raw picture's own key colour has the last word
    K = cv2.resize(np.clip(keyed, 0, 1), (r.shape[1], r.shape[0]), interpolation=cv2.INTER_LINEAR); r[..., 3] = np.where(K > .5, np.minimum(r[..., 3], 1 - K + .15), r[..., 3])
    # bits that are not joined to anything: decided on the finished picture, where the check counts them too
    al = r[..., 3]; lab, n = nd.label(al > .1, np.ones((3, 3)))
    if n:
        size = nd.sum(al > .1, lab, range(1, n + 1)); keep = np.isin(lab, np.where(size >= islands * max(1, k * k))[0] + 1); r[..., 3] = np.where(nd.binary_dilation(keep, np.ones((3, 3)), iterations=3), al, 0)
        lab, n = nd.label(r[..., 3] > .1, np.ones((3, 3))); size = nd.sum(r[..., 3] > .1, lab, range(1, n + 1)); r[..., 3] = np.where(np.isin(lab, np.where(size < islands * max(1, k * k))[0] + 1), 0, r[..., 3])
    far = r[..., 3] < .02; ix = nd.distance_transform_edt(r[..., 3] < .3, return_distances=False, return_indices=True); r[..., :3] = np.where(far[..., None], r[..., :3][ix[0], ix[1]], r[..., :3]); r[..., 3][r[..., 3] < 2 / 255] = 0
    return r


def judge(r, m, key):
    """Compare the finished cut with the raw picture. -> {name: (value, limit, what it means)}, heat map in final size"""
    h, w = r.shape[:2]; a, k = m["a"], m["k"]; fit = lambda v: cv2.resize(v.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR); al = r[..., 3]; paint = fit(m["paint"]) > .05; s2 = h * w / a.size
    K = fit(np.clip(k, 0, 1)); shut = (K > .6) & (al > .55) & ~paint                      # the raw shows background, the cut is solid
    lab, n = nd.label(shut); size = nd.sum(shut, lab, range(1, n + 1)) if n else np.zeros(0); shut_n = int((size >= 3 * s2).sum())
    eaten = (cv2.erode((fit(k) < .03).astype(np.uint8), np.ones((5, 5))) > 0) & (al < .9); lab, n = nd.label(eaten); size = nd.sum(eaten, lab, range(1, n + 1)) if n else np.zeros(0); eaten_n = int((size >= 6 * s2).sum())
    amt = H.key_amount(r[..., :3], key); edge = (al > .1) & (nd.distance_transform_edt(al > .5) < 10 * max(1, s2 ** .5)) & ~paint; tint = edge & (amt * al > .1) & (H.key_hue(r[..., :3], key) > .3)
    soft = ((al > .05) & (al < .95)).sum(); rim = cv2.dilate((al > .5).astype(np.uint8), np.ones((3, 3))).astype(int) - (al > .5); hard = 100 * soft / max(1, rim.sum())
    lab, n = nd.label(al > .1, np.ones((3, 3))); size = nd.sum(al > .1, lab, range(1, n + 1)) if n else np.zeros(0); specks = int((size < 40 * s2).sum())
    run = [t for t, e in (("top", al[0]), ("left", al[:int(h * .9), 0]), ("right", al[:int(h * .9), -1])) if (e > .5).sum() > 3]
    out = {"wedges shut": (shut_n, 0, "gaps where the raw picture shows background but the cut is solid"), "holes eaten": (eaten_n, 0, "solid paint that became see-through"),
           "key tint %": (100 * float(tint.sum()) / max(1, edge.sum()), .8, "edge pixels still coloured like the background"), "loose specks": (specks, 0, "bits not joined to the figure"),
           "softness %": (hard, 60, "AT LEAST this much anti-aliasing; less = pixel stairs")}
    return out, shut * 3. + eaten * 3. + tint * 1., run


def proof(path, rgb, r, heat, key, spots=6):
    """Rows: the worst places by the checks first, then the busiest wedges and hair. Columns: raw, cut on dark, red, light, coverage."""
    h, w = r.shape[:2]; raw = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_CUBIC); al = r[..., 3]; win = max(60, h // 13); cell = 300; o = (al < .5).astype(np.float32)
    busy = cv2.blur(np.abs(cv2.Laplacian(cv2.GaussianBlur(al, (0, 0), 1.2 * max(1, h / 900)), cv2.CV_32F)), (win, win)); acc = cv2.blur(heat.astype(np.float32), (win, win)) * 50 + busy / max(busy.max(), 1e-6); rows = []; acc[h - win // 3:] = 0
    show = lambda p: (np.clip(cv2.resize(p.astype(np.float32), (cell, cell), interpolation=cv2.INTER_NEAREST), 0, 1) * 255).astype(np.uint8)[..., ::-1].copy()
    for _ in range(spots):
        y, x = np.unravel_index(np.argmax(acc), acc.shape); acc[max(0, y - win):y + win, max(0, x - win):x + win] = 0; y0, x0 = int(np.clip(y - win // 2, 0, h - win)), int(np.clip(x - win // 2, 0, max(0, w - win))); s = np.s_[y0:y0 + win, x0:x0 + win]; p = r[s]
        cells = [show(raw[s])] + [show(p[..., :3] * p[..., 3:] + np.array(b) / 255 * (1 - p[..., 3:])) for b in ((20, 14, 26), (150, 30, 20), (240, 236, 228))] + [show(np.repeat(p[..., 3:], 3, 2))]
        for q, t in zip(cells, (f"raw {x0},{y0}", "dark", "red", "light", "coverage")):
            for col, th in ((0, 0, 0), 4), ((255, 255, 255), 1): cv2.putText(q, t, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, .55, col, th, cv2.LINE_AA)
        rows.append(np.hstack(cells))
    cv2.imencode(".png", np.vstack(rows))[1].tofile(path)


def cut(rgb, key="auto", height=None, trim=False, paint="keep", islands=40, line=.5, crop=True):
    key = H.pick_key(rgb) if key == "auto" else key; t, b, l, r_ = frame_lines(rgb, key) if crop else (0, 0, 0, 0); h, w = rgb.shape[:2]; rgb = rgb[t:h - b, l:w - r_]
    m = matte(rgb, key, paint == "keep"); tidy(m, islands)
    if trim:
        v = m["a"] > .03; xs, ys = np.where(v.any(0))[0], np.where(v.any(1))[0]; s = np.s_[max(0, ys[0] - 6):, max(0, xs[0] - 6):xs[-1] + 7]; rgb = rgb[s]; m = {n: q[s] if isinstance(q, np.ndarray) else q for n, q in m.items()}
    return finish(m["c"], m["a"], height / rgb.shape[0] if height else 1.0, line, islands, np.where(m['paint'], 0, m['k'])), m, rgb, key, (t, b, l, r_)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("raw"); p.add_argument("out"); p.add_argument("--key", default="auto", choices=["auto", *H.KEYS]); p.add_argument("--height", type=int); p.add_argument("--trim", action="store_true")
    p.add_argument("--glow-ok", action="store_true"); p.add_argument("--paint", choices=["keep", "remove"]); p.add_argument("--islands", type=int, default=40); p.add_argument("--line", type=float, default=.5); q = p.parse_args()
    if os.path.abspath(q.raw) == os.path.abspath(q.out): stop("write to a new file, keep the raw picture")
    if not q.out.lower().endswith(".png"): stop("the result must be a .png")
    src = H.read(q.raw)
    if src.shape[2] == 4 and src[..., 3].min() < .98: stop("this picture is already cut out. Use the RAW one with the coloured background. Only if that is lost: heal_edges.py")
    r, m, rgb, key, fr = cut(src[..., :3], q.key, q.height, q.trim, q.paint or "keep", q.islands, q.line); H.write(q.out, r)
    v, heat, run = judge(r, m, key); sheet = os.path.splitext(q.out)[0] + "_proof.png"; proof(sheet, rgb, r, heat, key); bad = []
    print(f"key {key}, colour smear {m['smear']:.1f} px, {r.shape[1]}x{r.shape[0]}")
    if any(fr): print(f"  frame line cut away (top, bottom, left, right): {fr} px")
    for n, (x, lim, why) in v.items():
        ok = x >= lim if n.startswith("soft") else x <= lim; bad += [] if ok else [n]; print(f"  {'ok  ' if ok else 'FAIL'} {n:13} {x:7.2f}  limit {lim:<5} {why}")
    k = r.shape[0] / rgb.shape[0]
    if k > 1.6: bad.append("enlarged"); print(f"  FAIL enlarged {k:.1f}x: the raw picture is too small and will look pixelated or soft. Generate it bigger, never enlarge more than 1.6x")
    ink = ink_blur(rgb)
    if m["smear"] > 2.2 or ink > 1.32: bad.append("blurry raw"); print(f"  FAIL the raw picture is blurry or was enlarged before (line softness {ink:.2f}, limit 1.32). Use the original file from the generator")
    if m["paint"].any() and not q.paint: bad.append("key-coloured paint"); print("  FAIL the design has areas in the background's colour (kept for now). Look at them, then run again with --paint keep or --paint remove")
    ys, xs = np.where(cv2.erode(((m["a"] > .05) & (m["a"] < .85) & ~m["paint"]).astype(np.uint8), np.ones((7, 7)), borderValue=0))
    if len(ys) > 12 and not q.glow_ok: bad.append("glow or shadow"); print(f"  FAIL glow, smoke or shadow on the background around x {int(np.median(xs) * k)}, y {int(np.median(ys) * k)} ({len(ys)} px). It has no edge to cut. Generate the figure without it and add it in the engine (or accept it: --glow-ok)")
    if run: print("  look: the figure runs off the picture at", ", ".join(run), "- fine only if that side is meant to be hidden")
    print(("NOT USABLE: " + ", ".join(bad)) if bad else "CHECKS PASSED. Now open the proof sheet and look:", sheet); sys.exit(1 if bad else 0)
