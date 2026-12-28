#!/usr/bin/env python3
"""Does a 360 turn read as ONE solid body? Plays the finished rig like the game does and measures what an eye would catch.

python verify_turn.py doctor RIG.json                      is this rig worth testing: files, clips, turn_info.json
python verify_turn.py run RIG.json --out PROOF [--clip Turn360] [--ref REF.gif]
python verify_turn.py compare OLD.json NEW.json --out PROOF the two in one table

PROOF gets report.md, report.json, necks.png (every angle, painted neck red, collar blue), turn.png (whole body all round),
swaps.png (before | after | difference of the worst swaps), speed.png (how fast head and chest surfaces travel).
Exit code 0 = every limit held, 1 = at least one FAULT, 2 = cannot be tested. The pictures still have to be looked at."""
import argparse, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for d in (os.path.join(HERE, '..', '..', 'animate-2d', 'scripts'),): sys.path.insert(0, os.path.abspath(d))
SZ, OR, S = (560, 1240), (280, 1150), .5      # picture, where 0,0 of the rig lies in it (rig units), drawing scale
LIM = dict(neck=5., seat=6., sway=50., neck_y=8., angle=12., apart=.05, step=23., pop=2.6, back=.04, speed=.45, skull=.14, crown=16., foot=6., gap=0.)
near = lambda a: (np.asarray(a, float) + 180) % 360 - 180
_R = {}
def rig(p):
    import spine_play as P, cv2; cv2.setNumThreads(1)
    if p not in _R: _R[p] = P.Rig(p)
    return _R[p]
def info(p):
    f = os.path.join(os.path.dirname(p), 'turn_info.json'); return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else None
def pin(a, pt, size):      # a point of the picture -> triangle and shares, so it can be followed through any pose
    U = np.array(a['uvs']).reshape(-1, 2) * size; F = np.array(a['triangles']).reshape(-1, 3); best = None
    for f in F:
        A, B, C = U[f]; d = (B - A)[0] * (C - A)[1] - (B - A)[1] * (C - A)[0]
        if abs(d) < 1e-6: continue
        q = np.asarray(pt, float) - A; u = (q[0] * (C - A)[1] - q[1] * (C - A)[0]) / d; v = ((B - A)[0] * q[1] - (B - A)[1] * q[0]) / d; w = np.array([1 - u - v, u, v]); bad = max(0, -w.min())
        if best is None or bad < best[0]: best = (bad, f, w)
        if bad == 0: break
    return best[1], best[2]
def points(job):      # neck of the head on screen and collar of the chest on screen, drawn angles, at each time
    import spine_play as P; p, clip, T = job; R = rig(p); I = info(p); AT = P.attachments(R); SB = {s['name']: s['bone'] for s in R.d['slots']}; memo = {}; out = []
    def at(kind, names, W, key='at'):
        for slot, n in names.items():
            q = I[kind].get(n)
            if q is None: continue
            a = AT[slot][n]
            if key == 'at' and q.get('seen') is False: M = W[R.ix['neck' if 'neck' in R.ix else 'head']]; return q['angle'], (np.asarray(M) @ [0, 0, 1])[:2]      # hidden behind hair: the neck bone stands for it
            if (n, key) not in memo: memo[n, key] = pin(a, q.get(key, q['at']), (a['width'], a['height']))
            f, w = memo[n, key]; o = np.asarray(P.outline_points(R, a, SB[slot], W))[f].T @ w; return q['angle'], (o[0], o[1] + q.get('below', 0))
        return None
    for t in T:
        W = R.pose(clip, t); n = {k: v for k, v in P.shown(R, clip, t).items() if v}; h, c = at('heads', n, W), at('chests', n, W); k = h[1] if h else None      # the neck: its own drawing, or painted on the head
        if h and I.get('necks'): k = at('necks', n, W)[1]
        out.append((h[0], *k[:2], c[0], *c[1][:2], at('heads', n, W, 'mid')[1][0]) if h and c else (np.nan,) * 7)
    return out
def picture(job):
    p, clip, t = job; return np.asarray(rig(p).draw(clip, t, [], (int(SZ[0] * S), int(SZ[1] * S)), (OR[0] * S, OR[1] * S), S, 1))
def flow(job):      # how far the painted surface in the middle of head and chest moves between two pictures
    import cv2; a, b, rows = job; g = [cv2.cvtColor((x[..., :3].astype(np.float32) * (x[..., 3:] / 255.) + 128 * (1 - x[..., 3:] / 255.)).astype(np.uint8), cv2.COLOR_RGB2GRAY) for x in (a, b)]; o = []
    f = cv2.calcOpticalFlowFarneback(g[0], g[1], None, .5, 4, 21, 4, 7, 1.5, 0)[..., 0]; tx = np.abs(cv2.Sobel(g[0], cv2.CV_32F, 1, 0, ksize=3))
    for y0, y1 in rows:
        m = a[y0:y1, :, 3] > 200; e = np.where(m.any(0))[0]
        if len(e) < 8: o.append(np.nan); continue
        c, r = (e[0] + e[-1]) / 2, (e[-1] - e[0]) / 2; X = np.arange(a.shape[1]); w = m * (np.abs(X - c) < .45 * r) * np.minimum(tx[y0:y1], 120); o.append(float((f[y0:y1] * w).sum() / max(w.sum(), 1) / S))
    return o
def doctor(p, say=print):
    if not os.path.exists(p): say(f'cannot test: no file {p}'); return False
    R = rig(p); d = os.path.join(os.path.dirname(p), 'images'); ok = True
    lost = [n for s in R.d['skins'] for a in s['attachments'].values() for n in a if not os.path.exists(os.path.join(d, n + '.png'))]
    for good, msg in ((not lost, f'{len(lost)} pictures missing'), ('Turn360' in R.d['animations'], 'clip Turn360'), (info(p) is not None, 'turn_info.json (written by turn.py build, or: turn.py info CONFIG.json --out FOLDER)')): say('ok     ' if good else 'NEEDED ', msg); ok &= bool(good)
    return ok
def run(p, out, clip='Turn360', ref=None, quiet=False):
    import spine_play as P; from multiprocessing import Pool; from PIL import Image, ImageDraw
    os.makedirs(out, exist_ok=True); say = (lambda *a: None) if quiet else print; R = rig(p); I = info(p); T = P.clip_length(R, clip); N = round(T * 60); t = np.arange(N + 1) / 60; Rr = []; val = {}
    def rule(key, v, ok, msg): val[key] = float(v); Rr.append((bool(ok), key, msg)); say('ok   ' if ok else 'FAULT', msg)
    with Pool(4) as pool:
        Q = np.array([x for c in pool.map(points, [(p, clip, list(q)) for q in np.array_split(t, 8)]) for x in c]); dx, dy = Q[:, 1] - Q[:, 4], Q[:, 2] - Q[:, 5]; dx, dy = dx - np.nanmedian(dx) * 0, dy - np.nanmedian(dy)
        k = int(np.nanargmax(np.abs(dx))); rule('neck', np.nanmax(np.abs(dx)), np.nanmax(np.abs(dx)) <= LIM['neck'], f'neck lock: painted neck is at most {np.nanmax(np.abs(dx)):.1f} units beside the collar (at {t[k]:.2f} s; limit {LIM["neck"]:.0f})'); rule('neck_y', np.nanmax(np.abs(dy)), np.nanmax(np.abs(dy)) <= LIM['neck_y'], f'neck lock: it rises or sinks at most {np.nanmax(np.abs(dy)):.1f} units (limit {LIM["neck_y"]:.0f})')
        off = np.abs(near(Q[:, 0] - Q[:, 3])); share = float(np.mean(off > 1)); rule('angle', off.max(), off.max() <= LIM['angle'], f'same direction: head and chest drawings are at most {off.max():.1f} degrees apart (limit {LIM["angle"]:.0f})'); rule('apart', share, share <= LIM['apart'], f'same direction: they show different angles {100 * share:.0f}% of the time (limit {100 * LIM["apart"]:.0f}%)')
        for kind in ('heads', 'chests'): A = np.sort(np.unique([v['angle'] % 360 for v in I[kind].values()])); g = np.diff(np.append(A, A[0] + 360)).max(); rule('step_' + kind, g, g <= LIM['step'], f'enough drawings: {len(A)} {kind}, biggest gap {g:.1f} degrees (limit {LIM["step"]:.0f})')
        pics = pool.map(picture, [(p, clip, x) for x in t[::2]], chunksize=4); al = np.array([a[..., 3] > 128 for a in pics]); cy = np.nanmedian(Q[:, 5]); row = lambda y: int((OR[1] - y) * S); crown = [int(np.where(a.sum(1) > 2)[0][0]) for a in al]; hd = row(cy) - int(np.median(crown)); rows = [(int(np.median(crown)) + int(.30 * hd), int(np.median(crown)) + int(.72 * hd)), (row(cy) + int(.10 * hd), row(cy) + int(.42 * hd))]
        W = np.array([np.ptp(np.where(a[c + int(.15 * hd):c + int(.28 * hd)].any(0))[0]) for a, c in zip(al, crown)], float); v = (W.max() - W.min()) / W.mean(); rule('skull', v, v <= LIM['skull'], f'round skull: its width changes by {100 * v:.0f}% round the turn (limit {100 * LIM["skull"]:.0f}%)')
        mid = np.array([np.mean(np.where(a[c + int(.15 * hd):c + int(.28 * hd)].any(0))[0][[0, -1]]) for a, c in zip(al, crown)]) / S - OR[0] - Q[::2, 1][:len(al)]; v = np.abs(np.diff(mid)).max(); k = int(np.argmax(np.abs(np.diff(mid)))); rule('seat', v, v <= LIM['seat'], f'head on the neck: the skull jerks at most {v:.1f} units beside its neck in 1/30 s (at {t[2 * k]:.2f} s; limit {LIM["seat"]:.0f})'); v = np.ptp(mid); rule('sway', v, v <= LIM['sway'], f'head on the neck: it swings {v:.0f} units round it in one turn (limit {LIM["sway"]:.0f})')
        v = np.ptp(crown) / S; rule('crown', v, v <= LIM['crown'], f'round skull: the crown moves {v:.0f} units up and down (limit {LIM["crown"]:.0f})')
        F = np.array(pool.map(flow, [(pics[i], pics[i + 1], rows) for i in range(len(pics) - 1)], chunksize=8)); base = np.array([x[1] for x in zip(F, F)]); way = np.sign(np.nanmedian(F))
        for j, n in enumerate(('head', 'chest')):
            f = F[:, j] * way; back = float(np.mean(f < -.8)); rule('back_' + n, back, back <= LIM['back'], f'turns one way: the {n} surface slips backwards in {100 * back:.0f}% of the pictures (limit {100 * LIM["back"]:.0f}%)')
            g = np.convolve(np.r_[f[-4:], f, f[:4]], np.ones(9) / 9, 'valid'); e = float(np.std(g) / max(abs(np.mean(g)), 1e-3)); clip != 'Turn360' or rule('speed_' + n, e, e <= LIM['speed'], f'even turn: speed of the {n} surface varies by {100 * e:.0f}% (limit {100 * LIM["speed"]:.0f}%)')
        cuts = sorted({round(kk['time'], 4) for sl, v in R.d['animations'][clip]['slots'].items() if sl in ('hair', 'face', 'body', 'jacket') for kk in v.get('attachment', []) if 0 < kk['time'] < T and 'blink' not in str(kk['name'])}); J = [(p, clip, c + d) for c in cuts for d in (-.018, -.002, .0008)]; X = pool.map(picture, J, chunksize=3)
        up = np.s_[:row(cy - 260)]; dif = lambda a, b: np.abs(a[up].astype(float) * (a[up][..., 3:] / 255.) - b[up].astype(float) * (b[up][..., 3:] / 255.)).mean(); rat = [(dif(X[3 * i + 1], X[3 * i + 2]) / max(dif(X[3 * i], X[3 * i + 1]), .3), c, i) for i, c in enumerate(cuts)]; rat = [r for r in rat if 'blink' not in str(P.shown(R, clip, r[1]).get('hair')) or True]; rat.sort(reverse=True); rule('pop', rat[0][0], rat[0][0] <= LIM['pop'], f'no pops: the worst swap changes the picture {rat[0][0]:.1f} times as much as one normal 1/60 s step (at {rat[0][1]:.2f} s; average {np.mean([r[0] for r in rat]):.1f}; limit {LIM["pop"]})')
        from scipy import ndimage as nd; miss = 0      # see-through places shut in by hair, face, neck and collar
        for q, x in zip(Q[::2], al):
            y0, y1, xx = row(q[5] + 130), row(q[5] - 20), int((OR[0] + q[4]) * S); hole = nd.binary_fill_holes(x[y0 - 40:y1 + 40]) & ~x[y0 - 40:y1 + 40]; hole[:, :max(0, xx - 45)] = 0; hole[:, xx + 45:] = 0; miss = max(miss, int(hole.sum()))
        rule('gap', miss, miss <= 12, f'no hole beside the neck: {miss} see-through pixels in the worst picture')
        slide = 0
        for s in 'lr':
            if f'foot_{s}' in R.ix:
                f = np.array([(lambda M: (M[0, 2], M[1, 2], math.degrees(math.atan2(M[1, 0], M[0, 0]))))(R.pose(clip, x)[R.ix[f'foot_{s}']]) for x in t]); d = np.abs(np.diff(f, axis=0)); slide = max(slide, d[(d[:, 1] + d[:, 2]) < .05, 0].sum())
        rule('foot', slide, slide <= LIM['foot'], f'feet: a standing foot slides {slide:.1f} units (limit {LIM["foot"]:.0f})'); a, b = R.pose(clip, 0), R.pose(clip, T); g = max(np.abs(np.array(x) - np.array(y))[:2].max() for x, y in zip(a, b)); rule('loop', g, g < .5, f'loop: end meets start ({g:.2f})')
    BG = (110, 122, 138); W_, H_ = int(SZ[0] * S), int(SZ[1] * S)
    def flat(a, z=1): im = Image.fromarray(a); o = Image.new('RGBA', im.size, BG + (255,)); o.alpha_composite(im); return o.convert('RGB').resize((int(im.width * z), int(im.height * z)), Image.LANCZOS)
    K = [round(i * (len(pics) - 1) / 24) for i in range(24)]; o = Image.new('RGB', (12 * 210, 2 * 465)); n = Image.new('RGB', (8 * 300, 3 * 300))
    for c, i in enumerate(K):
        o.paste(flat(pics[i], .75), (c % 12 * 210, c // 12 * 465)); q = Q[2 * i]; big = np.asarray(rig(p).draw(clip, float(t[2 * i]), [], (300, 300), (150 - q[4] * .9, 175 + q[5] * .9), .9, 2)); im = flat(big); d = ImageDraw.Draw(im); d.line((150, 175, 150, 245), fill=(40, 90, 255), width=2); x = 150 + (q[1] - q[4]) * .9; d.line((x, 105, x, 175), fill=(255, 40, 40), width=2); d.text((6, 4), f'head {q[0]:.0f}  chest {q[3]:.0f}', fill='white'); n.paste(im, (c % 8 * 300, c // 8 * 300))
    o.save(f'{out}/turn.png'); n.save(f'{out}/necks.png'); o = Image.new('RGB', (3 * W_, 3 * row(cy - 260)))
    for r, (v, c, i) in enumerate(rat[:3]):
        A, B = X[3 * i + 1], X[3 * i + 2]; D = np.abs(np.asarray(flat(A)).astype(int) - np.asarray(flat(B))).clip(0, 255).astype(np.uint8)
        for q, im in enumerate((flat(A), flat(B), Image.fromarray(D))): o.paste(im.crop((0, 0, W_, row(cy - 260))), (q * W_, r * row(cy - 260)))
    o.save(f'{out}/swaps.png'); o = Image.new('RGB', (1200, 320), 'white'); d = ImageDraw.Draw(o); top = max(12, np.nanpercentile(np.abs(F), 99)); d.line((0, 160, 1200, 160), fill=(180, 180, 180))
    for j, c in ((0, (220, 60, 40)), (1, (40, 80, 220))): d.line([(i * 1200 / len(F), 160 - 150 * float(np.clip(y * way / top, -1, 1))) for i, y in enumerate(F[:, j])], fill=c, width=2)
    d.text((8, 6), f'surface speed, red head, blue chest; the line in the middle = standing still, below = backwards; top = {top:.0f} units per 1/30 s', fill='black'); o.save(f'{out}/speed.png')
    if ref:
        g = Image.open(ref); m = getattr(g, 'n_frames', 1); o = Image.new('RGB', (12 * 210, 465))
        for c in range(12): g.seek(round(c * m / 12) % m); im = g.convert('RGB'); k = 465 / im.height; im = im.resize((int(im.width * k), 465)); o.paste(im.crop((im.width // 2 - 105, 0, im.width // 2 + 105, 465)), (c * 210, 0))
        o.save(f'{out}/reference.png')
    bad = [m for ok, _, m in Rr if not ok]; open(f'{out}/report.md', 'w', encoding='utf-8').write(f'# {os.path.basename(p)}, {clip}\n\n' + '\n'.join(('- ok: ' if ok else '- **FAULT:** ') + m for ok, _, m in Rr) + f'\n\n**{"PASS" if not bad else str(len(bad)) + " fault(s)"}** in the numbers. Look at necks.png, turn.png, swaps.png, speed.png before saying it is good.\n'); json.dump(dict(rig=p, clip=clip, values=val, faults=bad), open(f'{out}/report.json', 'w'), indent=1); say('RESULT', 'PASS in the numbers, now look at the pictures in ' + out if not bad else f'{len(bad)} fault(s), pictures in {out}'); return val, bad
if __name__ == '__main__':
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument('what', choices=('doctor', 'run', 'compare')); q.add_argument('rigs', nargs='+'); q.add_argument('--out', default='proof'); q.add_argument('--clip', default='Turn360'); q.add_argument('--ref'); a = q.parse_args()
    if not all([doctor(p) for p in a.rigs]): sys.exit(2)
    if a.what == 'run': sys.exit(bool(run(a.rigs[0], a.out, a.clip, a.ref)[1]))
    if a.what == 'compare':
        V = [run(p, os.path.join(a.out, n), a.clip, None, True) for p, n in zip(a.rigs, ('old', 'new'))]; print(f'{"":14}{"old":>9}{"new":>9}')
        for k in V[0][0]: print(f'{k:14}{V[0][0][k]:9.2f}{V[1][0][k]:9.2f}')
        print('faults', len(V[0][1]), len(V[1][1])); sys.exit(bool(V[1][1]))
