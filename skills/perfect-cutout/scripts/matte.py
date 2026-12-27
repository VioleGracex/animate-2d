"""Known-background matting for drawings on a flat green, magenta or blue key.

Why not "remove green, then shrink the mask": picture generators store colour at half size, so the key's colour is smeared 2-3 px over every
edge. In a wedge between two hair strands a gap that is really 90% open reads as only 60% key. A threshold there leaves green, a shrink eats hair.
So the smear is undone first:
  1. read the key colour at every place (it is never perfectly flat) and how much of it each pixel holds;
  2. sharpen that reading back by the measured smear, inside hard limits taken from brightness, which IS stored sharp:
     ink darker than the key and hair brighter than the key cannot be background;
  3. take the paint's own lean into account (red paint reads "less than no green", so a gap beside red looks too solid);
  4. rebuild the colour: hue from clean paint of the same strand, light and dark from the picture itself, so ink lines stay sharp and hold no key.
Nothing is thresholded, grown or shrunk.
"""
import cv2
import numpy as np
from scipy import ndimage as nd
from heal_edges import LUM, border, key_amount, key_hue, spread

G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)


TOE, TOP = .02, .65


def frame_lines(rgb, key):
    """Leftover panel line or frame at each side (top, bottom, left, right) in px: a thin strip that is not key, with key right behind it,
    along more than 40% of that side. A figure running off the picture never looks like that."""
    ok = key_hue(rgb, key) > .75; out = []
    for v in (ok, ok[::-1], ok.T, ok.T[::-1]):
        n = 0
        for i in range(min(max(12, len(v) // 25), len(v) - 10)):
            if (~v[i] & v[i + 1:i + 9].any(0)).mean() > .4: n = i + 1
        out.append(n + 3 if n else 0)
    return out


def ink_blur(rgb):
    """Width in px of the sharpest dark-to-light steps. Real generator files read 0.9 to 1.2; an enlarged or blurry copy reads more."""
    Y = (rgb @ LUM).astype(np.float32); g = np.hypot(cv2.Sobel(Y, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(Y, cv2.CV_32F, 0, 1, scale=1 / 8)); b = np.ones((9, 9)); r = cv2.dilate(Y, b) - cv2.erode(Y, b)
    q = (r > .35) & (g > .05) & (g >= cv2.dilate(g, np.ones((3, 3))) - 1e-6); return float(np.median(r[q] / g[q]) / 2.5066) if q.sum() > 200 else 1.0


def background(rgb, key):
    med = np.median(border(rgb), 0); sure = (np.abs(rgb - med).max(-1) < .16) & (key_hue(rgb, key) > .7)
    sure = nd.binary_erosion(sure, iterations=2, border_value=1).astype(np.float32); s = max(8, min(rgb.shape[:2]) / 40)
    w = G(sure, s); m = G(rgb * sure[..., None], s) / np.maximum(w, 1e-4)[..., None]; t = np.clip(w / .05, 0, 1)[..., None]
    return (m * t + med * (1 - t)).astype(np.float32)


def painted_key(rgb, key, k):
    """Paint of the design in the key's own hue (a green gem on green): a big closed area that is clearly not the background's colour."""
    lab, n = nd.label((k > .15) & (key_hue(rgb, key) > .35)); keep = np.zeros(k.shape, bool)
    for i, sl in enumerate(nd.find_objects(lab), 1):
        q = lab[sl] == i
        if q.sum() > max(300, k.size * .0004) and np.percentile(k[sl][q], 90) < .7: keep[sl] |= q
    return nd.binary_dilation(keep, iterations=2) & (k < .8) if keep.any() else keep


def smear(k):
    """Blur of the key's colour in px, read from its steepest clean edges."""
    k = np.clip(k, 0, 1).astype(np.float32); g = np.hypot(cv2.Sobel(k, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(k, cv2.CV_32F, 0, 1, scale=1 / 8)); b = np.ones((9, 9))
    hi, lo = cv2.dilate(k, b), cv2.erode(k, b); q = (hi > .95) & (lo < .05) & (g > .08) & (g >= cv2.dilate(g, np.ones((3, 3))) - 1e-6)
    return float(np.median((hi - lo)[q] / g[q]) / 2.5066) if q.sum() > 80 else 1.35


def matte(rgb, key, keep_paint=True, steps=16, margin=.02):
    """-> dict: a (coverage), c (paint colour), k (key amount as read), paint (key-hued design mask), smear (px)"""
    B = background(rgb, key); kB = np.maximum(key_amount(B, key), .2); k = np.clip(key_amount(rgb, key) / kB, -1, 1).astype(np.float32)
    paint = painted_key(rgb, key, k) if keep_paint else np.zeros(k.shape, bool); blur = smear(k); s = float(np.clip(blur + .1, 1.0, 3.0))
    Y, YB = (rgb @ LUM).astype(np.float32), B @ LUM; deep = ((k < .06) & (nd.distance_transform_edt(k < .3) > 2.5)).astype(np.float32); w = deep + .02 * np.clip(1 - k / .12, 0, 1); src = rgb
    for n in range(2):
        P = spread(src, w.astype(np.float32), 1.6); YP = P @ LUM; lean = np.clip(key_amount(P, key) / kB, -1, .6)
        if n: lean = np.where(lean > 0, lean, G((lean * np.clip(yF / np.maximum(YP, .05), 0, 1.2) * x).astype(np.float32), s) / np.maximum(G(x, s), .1))
        else: lean = np.clip(lean, 0, .6)
        o = np.clip((1 - k) / (1 - lean), 0, 1).astype(np.float32); top = np.maximum(cv2.dilate(np.where(k < .5, Y, 0).astype(np.float32), np.ones((5, 5))), YB + .08)
        low = np.maximum(1 - (Y + margin) / YB, (Y - YB - margin) / np.maximum(top - YB, .05)); low = np.where(k > .97, 0, np.clip(low, 0, 1))
        # brightness may not argue against plain key colour: where the picture reads mostly key, there is a gap
        low = np.where(k > .5, np.minimum(low, np.clip(1 - k, 0, 1) + .12), low).astype(np.float32); x = np.maximum(o, low)
        for _ in range(steps): x = np.clip(x + G(o - G(x, s), s * .5), low, 1)
        # colour is smeared, so it is unmixed with equally smeared coverage; brightness is sharp, so with the sharp one
        ab = np.maximum(G(x, 1.0), .12)[..., None]; hue = ((rgb - Y[..., None]) - (B - YB[..., None]) * (1 - ab)) / ab
        yF = np.clip((Y - (1 - x) * YB) / np.maximum(x, .12), 0, 1); src = np.clip(yF[..., None] + hue, 0, 1).astype(np.float32)
        w = deep + np.where(deep > 0, 0, .25 * np.clip(ab[..., 0] - .35, 0, 1) ** 4 * np.clip(yF * 3, .02, 1))
    x = np.where(k > .5, np.minimum(x, np.clip(1 - k, 0, 1) + .15), x); x = np.where(cv2.erode((k < .03).astype(np.uint8), np.ones((5, 5))) > 0, 1, x)
    a = np.where(x < .03, 0, np.where(x > .98, 1, x)).astype(np.float32); P = spread(src, w.astype(np.float32), 1.6); m = np.maximum(a, .1)
    q = np.clip((Y - (1 - m) * YB) / m, 0, 1) / np.maximum(P @ LUM, .05); c = np.clip(P * q[..., None], 0, 1)
    near = np.clip((3.5 * max(1, blur / 1.35) - nd.distance_transform_edt(k < .12)) / 1.5, 0, 1)[..., None]; c = rgb * (1 - near) + c * near
    t = np.clip((a - .3) / .4, 0, 1)[..., None]; c = c * t + (1 - t) * P * np.minimum(1, q)[..., None]
    # a pixel that is mostly background holds too little paint to read a colour from: it continues the outline (or strand) it belongs to.
    # Without this a pale line shows around dark ink on a dark game background.
    core = a > np.where(cv2.dilate(a, np.ones((5, 5))) > .85, .85, 2); core |= (a >= cv2.dilate(a, np.ones((3, 3))) - 1e-4) & (a > .3) & (cv2.dilate(a, np.ones((5, 5))) <= .85)
    if core.any():
        far, ix = nd.distance_transform_edt(~core, return_indices=True); t = (np.clip((TOP - a) / .3, 0, 1) * (far < 4))[..., None]; c = c * (1 - t) + G(c[ix[0], ix[1]].astype(np.float32), .6) * t
    # dots: a half covered pixel is never brighter than the brightest solid paint next to it
    Yc = c @ LUM; roof = cv2.dilate(np.where((a > .97) & (k < .1), Yc, 0).astype(np.float32), np.ones((5, 5))); f = np.where((roof > 0) & (a < .97), np.minimum(1, roof / np.maximum(Yc, .02)), 1); c = c * f[..., None]
    a = np.clip((a - TOE) / (1 - TOE), 0, 1)                      # faint dots of picture noise beside the edge
    a = np.where(paint, 1, a).astype(np.float32); c = np.where(paint[..., None], rgb, c).astype(np.float32)
    return dict(a=a, c=c, k=k, paint=paint, smear=blur)
