"""Builds a standing rig with its idle from fitted layers. Called by stand.py build; settings are explained in references/standing_idle.md.
Units = pixels of the still, y up, soles on 0. lock = bone, parent, joint, (x from, x to, softness, y root, y tip), (sideways, up-down, delay, degrees)."""
import os, json, math
import numpy as np, cv2, stand_lib as R; from PIL import Image; from scipy import ndimage as nd
G = Q = SM = R; sm = R.sm
def box(X, Y, x0, x1, s, y0, y1): return sm(x0 - s, x0 + s, X) * (1 - sm(x1 - s, x1 + s, X)) * sm(y0, y1, Y)      # y0 > y1: grows upward
SH = (52, 56, 86)
def build(v, O, layers, paint):      # v = character.json, O = output folder, layers = folder of the fitted layers, paint(name) = raw painting
    h, key = v['name'], v['key']; HF = v.get('headfit')      # (chin x, chin y, scale, move x, move y, neck joint): the head sits better on the body than in the still
    if HF:
        cx, cy, hk, hx_, hy_, nk = HF[:6]; tn = np.radians(HF[6] if len(HF) > 6 else 0); ca, sa = hk * np.cos(tn), hk * np.sin(tn); pt_ = lambda x, y: (cx + (x - cx) * ca - (y - cy) * sa + hx_, cy + (x - cx) * sa + (y - cy) * ca + hy_); v['P'] = dict(v['P'], neck=nk)      # 7th number: degrees the whole head turns clockwise (a tilted head is set upright)
        def bx(a): (mx, my), w_, h_ = pt_((a[0] + a[1]) / 2, (a[3] + a[4]) / 2), hk * (a[1] - a[0]) / 2, hk * (a[4] - a[3]) / 2; return (mx - w_, mx + w_, a[2], my - h_, my + h_)
        for g in ('hair', 'tails', 'back', 'goggles'):
            if g in v: v[g] = [(n, p, pt_(*j), bx(a), m) for n, p, j, a, m in v[g]]
    shc = v.get('shade', SH)
    P = v['P']; assert not os.path.exists(O + 'APPROVED.txt'), O + ' is approved: write a new version'; os.makedirs(O + 'images', exist_ok=True); ox, gy = P['hip'][0], v['gy']; w = lambda p: (p[0] - ox, gy - p[1]); J = {k: w(p) for k, p in P.items()}; G.J = J; KL = v.get('KL', 60); Q.KL = KL
    still = np.asarray(Image.open(layers + 'still.png').convert('RGBA')).astype(np.float32).copy(); H, W = still.shape[:2]; order = v['order']; L = {n: np.asarray(Image.open(f'{layers}{n}.png').convert('RGBA')).astype(np.float32).copy() for n in tuple(order) + ('blink',) + tuple(q for q in ('mouth', 'half') if os.path.exists(f'{layers}{q}.png'))}; YY, XX = np.mgrid[:H, :W].astype(np.float32); gb = lambda a, s: cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), s)
    SC = 1
    if 'sidecut' in v: m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(v['sidecut'])], 1); SC = 1 - gb(m, 6.); L['hair'][..., 3] *= SC      # shaved side: belongs to the head
    if 'knot' in v:      # the band of the tie runs UNDER the collar: above the knot only the red the still shows stays
        red = (still[..., 0] - still[..., 1:3].max(2) > 45) & (still[..., 3] > 250) & (L['tie'][..., 3] > 60); red = nd.binary_opening(red, iterations=1); lab, _ = nd.label(red); lab_ = np.unique(lab[int(v['knot']):][red[int(v['knot']):]]); red = np.isin(lab, lab_[lab_ > 0]); keep = gb(nd.binary_dilation(red, iterations=3), 1.); L['tie'][..., 3] *= np.where(YY < v['knot'], keep, 1)
    under = np.zeros((H, W), np.float32)      # shoulder caps: where the arm's closing line lies on cloth that is plain in the still, the arm fades into it
    for n in order: under = np.maximum(under, L[n][..., 3]) if n in ('body', 'jacket', 'coat') else under
    if 'shaved' in v:      # head skin that the bald painting got wrong: where no hair lies on it, the still's own paint
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(v['shaved'])], 1); free = nd.binary_erosion(L['hair'][..., 3] < 20, iterations=2); g = (gb((m > 0) & free, 1.2) * (still[..., 3] > 250) * (L['face'][..., 3] > 250))[..., None]
        for n in ('face', 'blink'): L[n][..., :3] += (still - L[n])[..., :3] * g
    if v.get('scalp'):      # head skin or shaved side that the bald painting got wrong: above the eyes, where no hair lies on it, the still's own paint
        ey = eyes(L['face'], L['blink'])[2]; free = nd.binary_erosion(L['hair'][..., 3] < 20, iterations=2) & (YY < ey) & (still[..., 3] > 250) & (L['face'][..., 3] > 250); m = nd.binary_opening(free & (gb(np.abs(L['face'] - still)[..., :3].mean(2), 1.) > 22), iterations=1); lb, k_ = nd.label(m); sz = nd.sum(m, lb, range(1, k_ + 1)); m = np.isin(lb, 1 + np.where(sz > 150)[0]); g = (gb(nd.binary_dilation(m, iterations=8) & nd.binary_erosion(L['hair'][..., 3] < 20, iterations=1), 1.2) * (still[..., 3] > 250) * (L['face'][..., 3] > 250))[..., None]
        for n in ('face', 'blink'): L[n][..., :3] += (still - L[n])[..., :3] * g
    if v.get('hood'):      # hair painted as if nothing lay over it: where the approved still shows the coat instead, the coat wins
        z = L['hair']; c = L['coat']; df = lambda q: gb(np.abs(q - still)[..., :3].mean(2), 1.); m = (c[..., 3] > 250) & (z[..., 3] > 20) & (YY > v['hood']) & (df(z) > df(c) + 8); m = nd.binary_opening(m, iterations=1); lb, k_ = nd.label(m); sz = nd.sum(m, lb, range(1, k_ + 1)); m = np.isin(lb, 1 + np.where(sz > 40)[0]); z[..., 3] *= 1 - gb(nd.binary_dilation(m, iterations=1), .8)
    for n in v.get('noblue', ()):      # blue key colour left in warm paint: ink and blond near the edge always have clearly less blue than green
        z = L[n]; rim = nd.distance_transform_edt(z[..., 3] > 128) < 6; z[..., 2] = np.where(rim, np.minimum(z[..., 2], z[..., 1] * .68), np.minimum(z[..., 2], z[..., 1]))
    if v.get('raw'):      # eyes painted in the key's own colour lose it in the cut-out: well inside the outline the painting itself is right (standing picture too)
        full = nd.distance_transform_edt(nd.binary_fill_holes(nd.binary_closing(L['face'][..., 3] > 200, iterations=3))) > 8
        for z, fn in [(still, 'still')] + [(L[n], n) for n in v['raw']]:
            r = Image.open(paint(fn)).convert('RGB'); r = np.asarray(r.resize((W, round(r.height * W / r.width)), Image.LANCZOS), np.float32)[:H]; pt = np.zeros((H, W, 3), np.float32); pt[:len(r)] = r
            m = full & ((pt[..., 2] - z[..., 2] > 10) | (z[..., 3] < 252)); m = gb(nd.binary_dilation(m, iterations=3) & full, .8)[..., None]; z[..., :3] = z[..., :3] * (1 - m) + pt * m; z[..., 3][full] = 255
    RAWF = {n: L[n][..., :3].copy() for n in ('face', 'blink')}
    if 'iris' in v:      # one eye painted paler than the other: its iris takes the other one's colours, rank by rank of brightness, so its drawing stays
        (a0, a1, b0, b1), (c0_, c1_, d0, d1) = v['iris']
        def red(z, x0, x1, y0, y1):      # the coloured disc only: skin, lash and lid lines stay out
            c = z[y0:y1, x0:x1]; m = nd.binary_opening((c[..., 0] - c[..., 1] > 48) & (c[..., 0] > 95) & (c[..., 1] < 185), iterations=2); lb, k_ = nd.label(m); return lb == 1 + int(np.argmax(nd.sum(m, lb, range(1, k_ + 1))))
        for z in (still, L['face']):
            m, q = red(z, a0, a1, b0, b1), red(z, c0_, c1_, d0, d1); p, t_ = z[b0:b1, a0:a1, :3][m], z[d0:d1, c0_:c1_, :3][q]; lum = lambda c: c @ np.float32([.3, .59, .11]); rk = np.argsort(np.argsort(lum(p))) / max(1, len(p) - 1); t_ = t_[np.argsort(lum(t_))]; n_ = np.float32([t_[max(0, i - 6):i + 7].mean(0) for i in (rk * (len(t_) - 1)).round().astype(int)]); full_ = np.zeros((H, W, 3), np.float32); w_ = np.zeros((H, W), np.float32); full_[b0:b1, a0:a1][m] = n_; w_[b0:b1, a0:a1] = m; e_ = gb(w_, .6)[..., None]; col_ = np.dstack([gb(full_[..., c], .6) for c in range(3)]) / np.maximum(e_, 1e-3); z[..., :3] = z[..., :3] * (1 - e_) + col_ * e_
    if v.get('tips', True):      # hair over the face, thin fringe tips: shape from the raw painting, paint from the approved still, un-mixed from the skin under it (the cutter chops and tints them)
        r = Image.open(paint('hair')).convert('RGB'); r = np.asarray(r.resize((W, round(r.height * W / r.width)), Image.LANCZOS), np.float32)[:H]; pt = np.zeros((H, W, 3), np.float32); pt[:] = R.KEYS[key]; pt[:len(r)] = r; z = L['hair']; z0 = z.copy()
        on = nd.binary_erosion((L['face'][..., 3] > 250) & (still[..., 3] > 250), iterations=3); al = 255 * (1 - ((R.strength(pt, key) - 12) / 215).clip(0, 1)); al = np.where(al < 26, 0, np.minimum(255, al * 1.6)) * SC; lb, k_ = nd.label(al > 40, np.ones((3, 3))); sz = nd.sum(al > 40, lb, range(1, k_ + 1)); al *= nd.binary_dilation(lb == 1 + int(np.argmax(sz)), iterations=1)
        fc = L['face']; dv = np.abs(still - fc)[..., :3].max(2); near = nd.binary_dilation(al > 40, iterations=2); a_ = np.where(al > 235, 1, (gb(dv, .5) / 70).clip(0, 1)) * near; a_ = np.where(a_ < .12, 0, a_)
        col = (fc + (still - fc) / np.maximum(a_, .25)[..., None])[..., :3].clip(0, 255); a_ = gb(a_, .5); ez = nd.binary_dilation(nd.binary_opening(np.abs(fc - L['blink'])[..., :3].max(2) > 24, iterations=1), iterations=4)      # round the eyes the still's lashes and the eye seen through a lock must not stick to the hair: they would stay behind in a blink
        if v.get('browhair'): ez |= nd.binary_dilation((fc[..., :3] @ np.float32([.3, .59, .11]) < 150) & on, iterations=3)      # a dark strand over a dark brow or lash differs from the face too little: there its shape comes from the painting, or the strand gets bitten through
        dp = nd.distance_transform_edt(al > 235); inn = (dp > 2.5) & ~ez & (still[..., 3] > 250); ii = nd.distance_transform_edt(~inn, return_distances=False, return_indices=True); own = still[..., :3][ii[0], ii[1]]; own = np.dstack([gb(own[..., c_], 1.5) for c_ in range(3)]) * (1 - .55 * (1 - (dp / 2.2).clip(0, 1)))[..., None]; e_ = (gb(ez, 1.) * (dp < 5))[..., None]; col = col * (1 - e_) + own.clip(0, 255) * e_; a_ = a_ * (1 - e_[..., 0]) + al / 255 * e_[..., 0]
        k = gb(on, 1.2); z[..., 3] += (255 * a_ - z[..., 3]) * k; z[..., :3] += (col - z[..., :3]) * k[..., None]
        for p_ in v.get('plainhair', ()):      # brow or lash ink of the still sticks to a thin strand: there the hair painting is used as it is, whole and pointed
            m_ = np.zeros((H, W), np.uint8); cv2.fillPoly(m_, [np.int32(p_)], 1); m_ = gb(m_, 1.5)[..., None]; z0[..., 1] = np.minimum(z0[..., 1], z0[..., 0]) if key == 'green' else z0[..., 1]; z[:] = z * (1 - m_) + z0 * m_
        lb, k_ = nd.label(z[..., 3] > 25, np.ones((3, 3))); sz = nd.sum(z[..., 3] > 25, lb, range(1, k_ + 1)); z[..., 3] *= ~(np.isin(lb, 1 + np.where(sz < 150)[0]) & on)      # crumbs of a strand that lost its middle
    if v.get('lash'):      # drawn over the hair in the still: lash corners and brows. They stay on top as their own thin piece, or the hair chops them into bits
        fc, bl_ = L['face'], L['blink']; x0, x1, y0, y1 = eyes(fc, bl_); zone = np.zeros((H, W), bool); zone[y0 - v['lash']:y1, x0 - 8:x1 + 8] = True; lu = still[..., :3] @ np.float32([.3, .59, .11])
        ink = zone & (np.abs(still - fc)[..., :3].max(2) < 60) & (still[..., 0] > still[..., 1] + 3) & (lu < 150) & (nd.maximum_filter(L['hair'][..., 3], 5) > 30) & (fc[..., 3] > 250); lb, k_ = nd.label(ink, np.ones((3, 3))); sz = nd.sum(ink, lb, range(1, k_ + 1)); ink = np.isin(lb, 1 + np.where(sz > 14)[0]); same_ = gb(np.abs(fc - bl_)[..., :3].max(2), 1.) < 18; print(h, 'lash over hair', int(ink.sum()), 'px')
        for n_, m in (('lash', ink), ('lash_blink', ink & same_)): L[n_] = np.dstack([still[..., :3], 255 * gb(m, .6).clip(0, 1)]).astype(np.float32)
    if 'hemfade' in v:      # trousers painted on the body end in the middle of the thigh: melt that cut into the legs below
        x0, x1 = v['hemfade']
        for x in range(x0, x1):
            y = np.where(L['body'][:, x, 3] > 100)[0]
            if len(y) and L['legs'][y[-1], x, 3] > 200: L['body'][y[-1] - 18:y[-1] + 6, x, 3] *= np.r_[np.linspace(1, 0, 18, endpoint=False), np.zeros(6)]
    for n in v.get('inside', ()): L[n][..., 3] *= gb(nd.binary_erosion(still[..., 3] > 200, iterations=2), .8)      # painted bigger than in the still: never past its outline
    for n, p in v.get('erase', ()): m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(p)], 1); L[n][..., 3] *= 1 - gb(m, .8)      # paint that would lie on the wrong side of the neck
    if 'tuck' in v:      # shirt under an open jacket: in the rows of the jacket's shoulders and sides nothing white may stick out past it
        nm, y0, y1 = v['tuck']; o = L[nm][..., 3] > 200; m = np.ones((H, W), np.float32)
        for y in range(y0, y1): x = np.where(o[y])[0]; m[y] = 0; m[y, x[0] + 6:x[-1] - 6] = 1
        L['body'][..., 3] *= cv2.GaussianBlur(m, (0, 0), .8)
    if 'collar' in v:      # shirt collar and neck lie over the jacket, as the still shows them: its own paint on the body, the jacket cleared there
        nm, p = v['collar']; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(p)], 1); red = still[..., 0] - still[..., 1:3].max(2) > 75; free = (still[..., 3] > 250) & (np.maximum(L['face'][..., 3], L['hair'][..., 3]) < 20); c = nd.binary_opening((m > 0) & free & (still[..., :3].min(2) > 95) & ~red, iterations=1)
        c = nd.binary_dilation(c, iterations=3) & (m > 0) & free & ~red; c = nd.binary_closing(c, iterations=2) & ~red; g = gb(c, .7)[..., None]; L['body'] = L['body'] * (1 - g) + np.dstack([still[..., :3], np.full((H, W), 255.)]) * g; L[nm][..., 3] *= 1 - g[..., 0]
    arm = L['arms']; pp = Q.parts(arm); assert len(pp) == 2, f'{len(pp)} arms found'; far = {}
    for s, q in zip('lr', pp):      # does this arm hang before or behind the jacket? the still decides
        cl = max((n for n in order if n in ('body', 'jacket', 'coat')), key=order.index); z = (q[..., 3] > 250) & (L[cl][..., 3] > 250) & (still[..., 3] > 250); ag = lambda a: (np.abs(a - still)[..., :3].mean(2)[z] < 26).mean() if z.any() else 0; far[s] = bool(ag(L[cl]) > ag(q)); print(h, 'arm', s, f'overlap {z.sum()} px, arm agrees {100 * ag(q):.0f}%, {cl} agrees {100 * ag(L[cl]):.0f}% ->', 'behind' if far[s] else 'before', cl)
    near = np.zeros((H, W), bool)
    for s in 'lr':
        if not far[s]: near |= np.hypot(XX - P['sh_' + s][0], YY - P['sh_' + s][1]) < v.get('cap', 85)
    top = 'arms_top' in v; bad = near & (gb(np.abs(arm - still)[..., :3].mean(2), 1.) > 20) & (under > 250) & (arm[..., 3] > 30); bad = nd.binary_dilation(nd.binary_opening(bad, iterations=1), iterations=3); arm[..., 3] *= 1 - gb(bad, 2.)
    if v.get('bare') and bad.any():      # bare shoulder in front of the body: along the opened edge arm and body both carry the still's own skin, so the seam has nothing to show; the arm's soft rim too, it is tinted by the key colour
        g = gb((nd.binary_dilation(bad, iterations=9) | nd.binary_dilation((arm[..., 3] > 3) & (arm[..., 3] < 250) & (under > 250), iterations=5)) & near & (still[..., 3] > 250) & (still[..., :3].min(2) > 90) & (still[..., 0] > still[..., 2] + 25), 2.)[..., None]
        for q in (arm, L[cl]): q[..., :3] += (still - q)[..., :3] * g * (q[..., 3:] > 8)
    if v.get('sleeve') and any(far.values()):      # arm behind the cloth: the cloth was painted with its own closed shoulder. Where the still shows the sleeve or skin there, the cloth goes
        z = L[cl]; df = lambda q: gb(np.abs(q - still)[..., :3].mean(2), 1.); m = (arm[..., 3] > 250) & (z[..., 3] > 20) & (still[..., 3] > 250) & (df(z) > df(arm) + 8) & np.any([(np.abs(XX - P['sh_' + s][0]) < 130) & (YY < P['wr_' + s][1]) for s in 'lr' if far[s]], 0); near = np.any([np.hypot(XX - P['sh_' + s][0], YY - P['sh_' + s][1]) < 130 for s in 'lr' if far[s]], 0); m = nd.binary_closing(m, iterations=6) & (arm[..., 3] > 250); lb, k_ = nd.label(m); sz = nd.sum(m, lb, range(1, k_ + 1)); m = np.isin(lb, 1 + np.where(sz > 40)[0]) & np.isin(lb, np.unique(lb[near & (lb > 0)])); z[..., 3] *= 1 - gb(nd.binary_dilation(m, iterations=2), .8)      # follows the seam all the way down, or it ends in a step
    # an arm behind the cloth lies behind ALL of it, jacket and skirt: between the two, the hand cuts through the clothes as soon as it swings in. Only a hand the still shows in front of the hip stays there
    draw = list(order); i = draw.index(v.get('arms_after', max((n for n in order if n in ('body', 'jacket', 'coat', 'tie', 'bow', 'apron')), key=order.index))); draw.remove('arms'); draw[i:i] = ['arms_' + s for s in 'lr' if not far[s]]; seen = (arm[..., 3] > 250) & (L['body'][..., 3] > 250) & (L[cl][..., 3] < 20) & (still[..., 3] > 250) & np.any([np.abs(XX - P['wr_' + s][0]) < 110 for s in 'lr' if far[s]] or [np.zeros((H, W), bool)], 0); df = lambda q: np.abs(q - still)[..., :3].mean(2)[seen].mean(); front = seen.sum() > 60 and df(arm) < df(L['body']); j = draw.index(cl if front else 'body'); draw[j:j] = ['arms_' + s for s in 'lr' if far[s]]
    for s, q in zip('lr', Q.parts(arm)): L['arms_' + s] = q.astype(np.float32).copy()
    if v.get('ribbon_front') and 'tails' in L:      # tied-up tails hang behind the head, but the ribbon on the viewer's side lies ON the hair: a copy of only the ribbon, on the same bones, above the hair
        z = L['tails']; pale = (z[..., 3] > 200) & (z[..., 1] > 165) & (z[..., 2] > 135); lb, k_ = nd.label(nd.binary_closing(pale, iterations=5)); sd = np.zeros((H, W), bool)
        for i in range(1, k_ + 1):
            m = (lb == i) & pale; sd |= m & bool(m.sum() > 400 and ('l' if np.where(m)[1].mean() < P['neck'][0] else 'r') in v['ribbon_front'])
        ink = (z[..., 3] > 3) & ((z[..., :3] @ np.float32([.3, .59, .11]) < 118) | (z[..., 3] < 250)); m = nd.binary_fill_holes(sd | (nd.binary_dilation(sd, iterations=5) & ink)); m = nd.binary_opening(m, iterations=1); L['ribbon'] = z.copy(); L['ribbon'][..., 3] *= np.where(m, 1, gb(m, .7)); draw.insert(draw.index('hair') + 1, 'ribbon')
    over = np.zeros((H, W), np.float32)
    full = nd.binary_erosion(still[..., 3] > 250, iterations=3)
    for n in draw[::-1]:      # what shows in the still takes the still's own colour
        a = L[n]; same = gb(np.abs(a - still)[..., :3].mean(2), 1.2) < 26; keep = nd.binary_opening(nd.binary_closing(same, iterations=2), iterations=2)
        if v.get('specks') and n in (v['specks'] if isinstance(v['specks'], list) else ('body', 'jacket', 'coat', 'legs', 'apron')):      # small creases and dots that only the repainted piece has: the still's paint, away from the edges of what lies above
            q = ~keep & (a[..., 3] > 250) & (still[..., 3] > 250) & (nd.binary_dilation(over > .04, iterations=4) == 0); lb, k_ = nd.label(q); sz = nd.sum(q, lb, range(1, k_ + 1)); keep |= np.isin(lb, 1 + np.where(sz < 900)[0]) & q
        ok = keep & (a[..., 3] > 250) & (still[..., 3] > 250) & (over < .04); g = (gb(ok, 1.2) * (a[..., 3] > 250) * (over < .3))[..., None]; g = g * (n not in v.get('own', ())); a[..., :3] += (still - a)[..., :3] * g
        low = np.max([L[k][..., 3] for k in draw[:draw.index(n)]] or [np.zeros((H, W))], 0) > 250      # a cut edge that lies on another piece: its soft rim is tinted by the key colour and shows as a thin line. It takes the still's paint
        soft = nd.binary_dilation((a[..., 3] > 3) & (a[..., 3] < 250) & low & full & (over < .04), iterations=3) & (a[..., 3] > 3) & low & full & (over < .04); g = gb(soft, .6)[..., None] * (soft | (a[..., 3] > 250))[..., None]; a[..., :3] += (still - a)[..., :3] * g; over = np.maximum(over, a[..., 3] / 255)
    for p in v.get('plainface', ()):      # bits of a strand's shadow copied from the still onto the face: there the face painting itself is clean
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(p)], 1); m = gb(m, 1.5)[..., None]
        for n in ('face', 'blink'): L[n][..., :3] += (RAWF[n] - L[n][..., :3]) * m
    pure = Image.new('RGBA', (W, H)); [pure.alpha_composite(Image.fromarray(L[n].clip(0, 255).astype(np.uint8))) for n in draw]; q = np.asarray(pure).astype(np.float32); a1, a0 = q[..., 3] > 128, still[..., 3] > 128; both = a1 & a0; rest = dict(outline=float((a1 & a0).sum() / (a1 | a0).sum()), colour=float((np.abs(q - still)[..., :3].mean(2)[both] < 25).mean())); pure.save(O + 'rest.png')
    if HF:
        for n in ('face', 'blink', 'mouth', 'half', 'hair', 'tails', 'ribbon', 'back', 'goggles', 'lash', 'lash_blink'):
            if n in L: al = L[n][..., 3:] / 255; q = cv2.warpAffine(np.dstack([L[n][..., :3] * al, al[..., 0]]), np.float32([[ca, -sa, cx - cx * ca + cy * sa + hx_], [sa, ca, cy - cx * sa - cy * ca + hy_]]), (W, H), flags=cv2.INTER_AREA if hk < .7 else cv2.INTER_CUBIC); q[..., 3] = q[..., 3].clip(0, 1); L[n] = np.dstack([(q[..., :3] / np.maximum(q[..., 3:], 1e-3)).clip(0, 255), q[..., 3] * 255]).astype(np.float32)
    def polish(a, smooth=True):
        a = a.clip(0, 255).astype(np.float32).copy()
        if smooth: al = a[..., 3:] / 255; pm = cv2.GaussianBlur(np.dstack([a[..., :3] * al, al[..., 0]]), (0, 0), 1.); far = pm[..., :3] / np.maximum(pm[..., 3:], 1e-3); a[..., :3] = np.where(al > .9, a[..., :3], far); a[..., 3] = np.clip((pm[..., 3] - .5) * 2. + .5, 0, 1) * 255
        return a.clip(0, 255).astype(np.uint8)
    def image(n, a, pad=4, **k): a = polish(a, **k); m = np.where(a[..., 3] > 8); x0, x1, y0, y1 = max(0, m[1].min() - pad), m[1].max() + pad, max(0, m[0].min() - pad), m[0].max() + pad; Image.fromarray(a[y0:y1, x0:x1]).save(f'{O}images/{n}.png'); c = a[y0:y1, x0:x1].shape; return n, float(x0 - ox), float(gy - y0), float(c[1]), float(c[0])
    def mesh(im, c, r, f): n, x0, y1, ww, hh = im; return R.mesh(n, x0, y1, ww, hh, c, r, lambda a, b: f(x0 + a * ww + ox, gy - y1 + b * hh))
    ang = lambda a, b: math.degrees(math.atan2(J[b][1] - J[a][1], J[b][0] - J[a][0])); dist = lambda a, b: math.dist(J[a], J[b]); R.B.clear(); R.BW.clear(); B = R.bone; at = lambda n, p, j, rot=0, ln=0: B(n, p, *J[j], rot, ln); B('root')
    for s in 'lr': at('foot_' + s, 'root', 'ankle_' + s)
    at('hip', 'root', 'hip')
    for s in 'lr':
        at('thigh_' + s, 'hip', 'hip_' + s, ang('hip_' + s, 'knee_' + s), dist('hip_' + s, 'knee_' + s)); at('shin_' + s, 'thigh_' + s, 'knee_' + s, ang('knee_' + s, 'ankle_' + s), dist('knee_' + s, 'ankle_' + s)); A = math.radians(ang('hip_' + s, 'knee_' + s)); e = (ang('knee_' + s, 'ankle_' + s) - math.degrees(A) + 180) % 360 - 180; p = J['hip_' + s]
        for i, t in enumerate(Q.KT): x, y, r = Q.arc(dist('hip_' + s, 'knee_' + s), e, t, KL); B(f'knee{i + 1}_{s}', 'thigh_' + s, p[0] + x * math.cos(A) - y * math.sin(A), p[1] + x * math.sin(A) + y * math.cos(A), math.degrees(A) + r)
    at('torso', 'hip', 'waist'); B('chest', 'torso', *w((ox, (v['chest'][1] + v['chest'][2]) / 2))); at('head', 'torso', 'neck')
    if 'skirt' in v: B('skirt_low', 'hip', *w((ox, v['skirt'][0])))
    if 'hold' in v: B('holster', 'torso', *w((v['hold'][1], v['hold'][3])))
    if 'opening' in v: xl, xr = v['opening'][:2]; [B(n, 'torso', *w((x, y))) for n, x, y in (('open_l', xl, v['opening'][3]), ('open_r', xr, v['opening'][3]), ('hem_l', xl, v['hem'][0]), ('hem_r', xr, v['hem'][0]))]
    SW = {}
    for g in ('hair', 'tails', 'back', 'tie', 'bow', 'apron', 'goggles', 'coat', 'coatback', 'body') + tuple(v.get('extras', ())):
        for n, p, j, area, move in v.get(g + 's' if g == 'body' else g, ()): B(n, p, *w(j)); SW[n] = move
    for s in 'lr': at('up_' + s, 'torso', 'sh_' + s, ang('sh_' + s, 'el_' + s), dist('sh_' + s, 'el_' + s)); at('fore_' + s, 'up_' + s, 'el_' + s, ang('el_' + s, 'wr_' + s), dist('el_' + s, 'wr_' + s)); at('hand_' + s, 'fore_' + s, 'wr_' + s, ang('el_' + s, 'wr_' + s))
    IK = [dict(name='leg_' + s, order=i, bones=['thigh_' + s, 'shin_' + s], target='foot_' + s, bendPositive=bool(np.cross(np.subtract(J['knee_' + s], J['hip_' + s]), np.subtract(J['ankle_' + s], J['knee_' + s])) > 0)) for i, s in enumerate('lr')]
    def locks(g, base):      # chains: the child takes over from its parent
        S_ = v.get(g, ())
        def f(X, Y):
            o = {}; 
            for n, p, j, a, _ in S_:
                k = box(X, Y, *a)
                if p in o: k = min(k, o[p]) ; o[p] -= k
                o[n] = k
            t = sum(o.values()); return [(n, k / max(1, t)) for n, k in o.items()] + [(base, max(0, 1 - t))]
        return f
    def side(s):
        hp, k, a_ = (np.array(J[j + s]) for j in ('hip_', 'knee_', 'ankle_')); d0, d1 = (k - hp) / np.linalg.norm(k - hp), (a_ - k) / np.linalg.norm(a_ - k); b = (d0 + d1) / np.linalg.norm(d0 + d1)
        def f(q): r = q - a_; foot = max(sm(-14, 14, float(r @ d1)), sm(34, 48, abs(float(r[0] * d1[1] - r[1] * d1[0]))) * sm(-40, -10, float(r @ d1))); t = np.clip((float((q - k) @ b) + KL) / (2 * KL), 0, 1) * 6; return [('thigh_' + s, max(0, 1 - t) * (1 - foot))] + [(f'knee{i}_{s}', max(0, 1 - abs(t - i)) * (1 - foot)) for i in range(1, 6)] + [('shin_' + s, max(0, 1 - abs(t - 6)) * (1 - foot)), ('foot_' + s, foot)]
        return f
    FL, FR = side('l'), side('r')
    def wl(X, Y): q = np.array(w((X, Y))); y0, y1 = v['seat']; seat = 1 - sm(y0 - 50, y1, Y); c = v['crotch'][0] + max(0, Y - v['crotch'][1]) * v['crotch'][2]; r = sm(c - 16, c + 16, X) if Y < y1 else float(X > c); return [('hip', seat)] + [(n, k * (1 - seat) * (1 - r)) for n, k in FL(q)] + [(n, k * (1 - seat) * r) for n, k in FR(q)]
    wy = P['waist'][1]; c0, c1, c2, c3 = v['chest']; extra = locks('bodys', '')
    def wb(X, Y):
        t = 1 - sm(wy - 22, wy + 22, Y); c = t * sm(c0, c1, Y) * (1 - sm(c2, c3, Y)); hs = sm(v['hold'][0], v['hold'][1], X) * sm(v['hold'][2], v['hold'][3], Y) * t if 'hold' in v else 0; l = sm(*v['skirt'], Y) * (1 - t) if 'skirt' in v else 0; o = [('hip', 1 - t - l), ('chest', c * (1 - hs)), ('torso', max(0, t - c * (1 - hs) - hs))] + [('skirt_low', l)] * bool(l) + [('holster', hs)] * bool(hs); e = [x for x in extra(X, Y) if x[0] and x[1]]; k = 1 - sum(x[1] for x in e); o = [(n, a * k) for n, a in o] + e
        if 'nape' in v: x0, x1, y0, y1 = v['nape']; g = (1 - sm(y0, y1, Y)) * sm(x0 - 14, x0 + 6, X) * (1 - sm(x1 - 6, x1 + 14, X)); o = [(n, a * (1 - g)) for n, a in o] + [('head', g)]      # the neck bends with the head, its foot stays in the collar
        return o
    def wj(X, Y):
        xl, xr, sp_, y0, y1 = v['opening']; h0, h1 = v['hem']; d = sm(y0, y1, Y); mid = (xl + xr) / 2; nm = 'l' if X < mid else 'r'; e = d * ((sm(xl - 2.2 * sp_, xl - .2 * sp_, X)) if X < mid else (1 - sm(xr + .2 * sp_, xr + 2.2 * sp_, X))); q = sm(h0, h1, Y); lo = q * (1 - e) * .7; c = sm(c0, c1, Y) * (1 - sm(c2, c3, Y)) * (1 - e) * (1 - lo) * .6; return [('open_' + nm, e * (1 - q)), ('hem_' + nm, e * q + lo), ('chest', c), ('torso', max(0, 1 - e - lo - c))]
    EX = v.get('extras', {}); D = {}; N = dict(**{n: q['bone'] for n, q in EX.items()}, hair='head', tails='head', ribbon='head', back='head', goggles='head', tie='torso', bow='torso', apron='hip', coatback='torso'); WF = dict(legs=wl, body=wb, jacket=wj, coat=wj, **{g: locks(g, b) for g, b in N.items()}, face=lambda X, Y: [('head', 1)]); GR = dict(legs=(30, 40), body=(18, 26), jacket=(26, 26), coat=(28, 34), hair=(34, 30), tails=(40, 26), back=(16, 10), tie=(6, 18), bow=(12, 12), apron=(16, 14), goggles=(8, 6), coatback=(18, 26), face=(4, 4), **{n: q.get('grid', (14, 18)) for n, q in EX.items()})
    WF['ribbon'], GR['ribbon'] = WF['tails'], (10, 12)
    def shade(src, dx, dy, blur, k, on, col=shc): al = gb(cv2.warpAffine(src[..., 3], np.float32([[1, 0, dx], [0, 1, dy]]), (W, H)), blur) * k * gb(on, 1.); z = np.zeros_like(src); z[..., :3] = col; z[..., 3] = al; return z
    def arms(tag, s, f, smooth=True):
        q = L['arms_' + s]; D[f'{tag}_{s}'] = G.limb(image(f'{tag}_{s}', f(q), smooth=smooth), ['up_' + s, 'fore_' + s, 'hand_' + s], ['sh_' + s, 'el_' + s, 'wr_' + s], (36, 14), 12, 26, cap=v.get('sewn', 0))
    SL = []; solid = np.zeros((H, W), bool)      # shade: a dark see-through copy of the caster, on its bones, only the thin rim that falls outside it on what lies below
    for n in draw:
        cast = v.get('cast', dict(arms=(0, 6, 5., .30), jacket=(0, 6, 3., .28), coat=(0, 6, 3., .28), tie=(5, 5, 2., .26), bow=(4, 5, 2., .26), apron=(0, 5, 2.5, .25), hair=(4, 8, 1., .38))).get('arms' if n[:5] == 'arms_' else n)
        if cast:
            on = nd.binary_erosion(solid, iterations=5)
            if n == 'hair': on = nd.binary_erosion((L['face'][..., 3] > 250) & (L['face'][..., 0] > 200) & (L['face'][..., 0] > L['face'][..., 2] + 15), iterations=2)
            col = (190, 105, 85) if n == 'hair' else shc
            z = L[n]
            if n == 'hair' and v.get('clean_shade'): z = z.copy(); z[..., 3] = gb(cv2.morphologyEx((z[..., 3] > 128).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))), 1.) * 255      # thin strands throw no shadow: it reads as a blurred ghost beside them
            sh = shade(z, *cast, on, col)      # no rim falls on anything: no shade layer
            if (sh[..., 3] > 10).sum() < 200: pass
            elif n[:5] == 'arms_': arms('arm_shade', n[-1], lambda q: shade(q, *cast, on), False); SL.append(('arm_shade_' + n[-1], 'up_' + n[-1]))
            else: D[n + '_shade'] = mesh(image(n + '_shade', sh, smooth=False), *GR[n], WF[n]); SL.append((n + '_shade', 'head' if n == 'hair' else 'torso'))
        if n[:5] == 'arms_': arms('arm', n[-1], lambda q: q); SL.append(('arm_' + n[-1], 'up_' + n[-1]))
        elif n == 'face': SL.append(('head', 'head'))
        else: D[n] = mesh(image(n, L[n]), *GR[n], WF[n]); SL.append((n, N.get(n, 'hip' if n == 'legs' else 'torso')))
        solid |= L[n][..., 3] > 200
        if n == 'hair' and 'lash' in L: SL.append(('lash', 'head'))
    fa, bl = L['face'], L['blink']; x0, x1, y0, y1 = v['eyes'] if 'eyes' in v else eyes(fa, bl); e = np.zeros((H, W), np.float32); e[y0:y1, x0:x1] = 1; e = gb(e, 2.5)[..., None]; bl = fa * (1 - e) + bl * e; print(h, 'eyes', (x0, x1, y0, y1)); bl[..., 3] = fa[..., 3]; faces = dict(open=('face', fa), blink=('blink', bl)); MO = {}
    for q in ('mouth', 'half'):      # generated mouths as their own piece over the face: closed, half open; no piece = the drawn open one. Blinking stays free
        if q not in L: continue
        mo = L[q]; ins = nd.binary_erosion(fa[..., 3] > 250, iterations=6); ins[:y1] = 0; d = (cv2.GaussianBlur(np.abs(fa - mo)[..., :3].mean(2), (0, 0), 1.5) > 14) & ins; l_, k_ = nd.label(nd.binary_dilation(nd.binary_opening(d, iterations=2), iterations=4)); z = nd.sum(d, l_, range(1, k_ + 1)); m = l_ == 1 + int(np.argmax(z)); yy, xx = np.where(m); print(h, q, 'patch', (int(xx.min()), int(xx.max()), int(yy.min()), int(yy.max())))
        m = nd.binary_dilation(nd.binary_fill_holes(m), iterations=5) & ins; tone = np.median((fa - mo)[..., :3][nd.binary_dilation(m, iterations=5) & ins & ~m], 0); a = np.dstack([(mo[..., :3] + tone).clip(0, 255), gb(m, 1.8) * 255]); MO[q] = mesh(image({'mouth': 'mouth_closed', 'half': 'mouth_half'}[q], a, smooth=False), 4, 4, WF['face'])
    head = {k: mesh(image(n, a, smooth=False), 4, 4, WF['face']) for k, (n, a) in faces.items()}; A = {s: {s: m} for s, m in D.items()}; A['head'] = head
    if 'lash' in L: A['lash'] = {k: mesh(image(n, L[n], smooth=False), 2, 2, WF['face']) for k, n in (('open', 'lash'), ('blink', 'lash_blink')) if (L[n][..., 3] > 30).sum() > 14}
    if MO: A['mouth'] = {{'mouth': 'closed', 'half': 'half'}[q]: m for q, m in MO.items()}; SL.insert(SL.index(('head', 'head')) + 1, ('mouth', 'head'))
    d = dict(skeleton=dict(spine='3.8.75', x=-W / 2, y=0, width=W, height=H, images='./images/', audio=''), bones=R.B, slots=[dict(name=s, bone=b, **({} if s == 'mouth' and 'mouth' not in L else dict(attachment={'head': 'open', 'mouth': 'closed', 'lash': 'open'}.get(s, s)))) for s, b in SL], ik=IK, skins=[dict(name='default', attachments=A)], animations=dict(Idle=talk(lashes(idle(v, J, SW, KL), A), v['MOVE'], MO))); json.dump(d, open(f'{O}{h}.json', 'w'), indent=1, default=lambda o: o.item()); flat = soles(f'{O}{h}.json') if v.get('soles', True) else []; json.dump(dict(rest, bones=len(R.B), slots=[x for x, _ in SL], eyes=[int(q) for q in (x0, x1, y0, y1)], mouths=list(MO)), open(O + 'build.json', 'w'), indent=1); return rest
def soles(f):      # the shoes are drawn in three-quarter view: set them flat on the floor (ground_feet.py). "soles": false in character.json keeps them as drawn
    import ground_feet as G; r = G.P.Rig(f); _, D = G.ground(r, 'Idle'); json.dump(r.d, open(f, 'w'), indent=1); [print(f'ok    {n}: sole {a:+.0f} units and {b:+.0f} degrees off the floor -> {c:+.1f} and {e:+.1f}') for n, (a, b, _), (c, e) in D]; return D
def eyes(fa, bl):      # where the closed-eye painting really differs: the eyes
    d = (cv2.GaussianBlur(np.abs(fa - bl)[..., :3].mean(2), (0, 0), 1.5) > 22) & (fa[..., 3] > 250) & (bl[..., 3] > 250); d = nd.binary_opening(d, iterations=2); l, k = nd.label(nd.binary_dilation(d, iterations=5)); z = nd.sum(d, l, range(1, k + 1)); ids = [i + 1 for i in np.argsort(-z)[:2]]; y, x = np.where(np.isin(l, ids)); return max(0, x.min() - 6), x.max() + 6, max(0, y.min() - 6), y.max() + 6
def idle(v, J, SW, KL):
    M = v['MOVE']; D = M['D']; t = np.linspace(0, D, round(D * 20) + 1); u = 2 * np.pi * t / D; Z = 0 * t; c = lambda lag=0, k=1: np.cos(k * (u - 2 * np.pi * lag)); br = lambda lag=0: .5 - .5 * c(lag, M['beats'] if M['beats'] < 3 else 1); vel = lambda y: np.gradient(np.r_[y[-2], y, y[1]])[1:-1]; un = lambda y: (y - y.mean()) / max(1e-6, np.abs(y - y.mean()).max()); lg = lambda y, a: np.interp((t - a * 1.) % D, t, y)
    b = M['beats']; hx = M['hx'] * np.sin(u); hy = -M['hy'] - 1 + M['hy'] * c(.1, b); tr = M['tor'] * np.sin(u - .7); B_ = M['br']; ax, ay, az = M['arm']; hd = -M['head'] * np.sin(u - 1.3); P = {'hip': (Z, hx, hy), 'torso': (tr, Z, 1.8 * B_ * br(.1)), 'chest': (Z, Z, 2.2 * B_ * br(.13)), 'head': (hd - .5 * tr, -.35 * hx, -.9 * B_ * br(.22) + M.get('nod', 0) * c(.3, b))}
    if 'follow' in M:      # the head goes WITH the body, a little late, and stays level while the chest rises
        tr = -M['tor'] * np.sin(u - .1); hd = -M['head'] * np.sin(u - .35); P['torso'] = (tr, Z, 1.8 * B_ * br(.1)); P['head'] = (hd, M['follow'] * np.sin(u - .7), -1.3 * B_ * br(.16))
    s, w = un(vel(hx - np.radians(tr) * 300 + np.radians(hd) * -120)), un(vel(hy)); f = lambda a, e, lag, k: k * un(lg(a * s + e * w, lag))
    for n, (a, e, lag, k) in SW.items(): P[n] = (f(a, e, lag, k), Z, Z)
    for g, d in (('l', 1), ('r', -1)):      # arms breathe out from the body and swing a little late
        P['up_' + g] = (-d * ax * .45 * br(.16) - .55 * ax * np.sin(u - .75) - .7 * tr, Z, 1.1 * B_ * br(.13)); P['fore_' + g] = (-.5 * ay * np.sin(u - 1.15 - .15 * d) - d * .3 * ay * br(.22), Z, Z); P['hand_' + g] = (-.6 * az * np.sin(u - 1.6 - .2 * d), Z, Z)
    if 'skirt' in v: P['skirt_low'] = (Z, f(-1, 0, .14, 2.2), f(0, -1, .1, .8))
    if 'hold' in v: P['holster'] = (f(-1, 0, .14, 1.), Z, Z)
    if 'opening' in v:
        o = M.get('slide', 1.8)
        for g, d in (('l', -1), ('r', 1)): P['open_' + g] = (Z, d * o * br(.14), .8 * br(.14)); P['hem_' + g] = (Z, d * .5 * o * br(.18) + f(-1, .3 * d, .16 + .03 * d, 1.5 * o), Z)
    for g in 'lr':      # knees on a curve, bent exactly as the IK bends them
        h, k, a = (np.array(J[j + g]) for j in ('hip_', 'knee_', 'ankle_')); l1, l2 = np.linalg.norm(k - h), np.linalg.norm(a - k); rest = (math.degrees(math.atan2(*(a - k)[::-1]) - math.atan2(*(k - h)[::-1])) + 180) % 360 - 180; X, Y = a[0] - h[0] - hx, a[1] - h[1]; r = np.hypot(X, Y - hy); dy = np.minimum(0, 0 * t); lim = (l1 + l2) * .9995; far = r > lim
        dy = np.where(far, np.sign(-1) * 0 + (Y - hy) + np.sqrt(np.maximum(lim ** 2 - X ** 2, 0)), 0); P['thigh_' + g] = (Z, Z, dy); Y2 = Y - hy - dy; e = np.degrees(np.arccos(np.clip((X * X + Y2 * Y2 - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1, 1))) * np.sign(rest); print({'l': 'left', 'r': 'right'}[g] + ' knee bends', np.abs(e).min().round(), 'to', np.abs(e).max().round(), 'degrees while she breathes (information, 5 to 25 is normal)')
        for i, q in enumerate(Q.KT): x, y, r_ = Q.arc(l1, e, q, KL); x0, y0, r0 = Q.arc(l1, rest, q, KL); P[f'knee{i + 1}_{g}'] = (r_ - r0, x - x0, y - y0)
    K = SM.keys(P, t); K['chest']['scale'] = [dict(time=round(float(a), 4), x=round(1 + .012 * B_ * float(q), 4), y=1) for a, q in zip(t, br(.13))]; H = [dict(time=0, name='open')]
    for q in M['blink']: H += [dict(time=q, name='blink'), dict(time=round(q + .12, 3), name='open')]
    return dict(bones=K, slots=dict(head=dict(attachment=H)))
def lashes(A, S):
    if 'lash' in S: A['slots']['lash'] = dict(attachment=[dict(q, name=q['name'] if q['name'] in S['lash'] else None) for q in A['slots']['head']['attachment']])
    return A
def talk(A, M, MO):      # two breaths: mouth closed, then in the second one it opens for a moment and closes again
    if not {'mouth', 'half'} <= set(MO): return A
    D = M['D']; sh = lambda k: [dict(q, time=round(q.get('time', 0) + D, 4)) for q in k]
    for b in A['bones'].values():
        for n, k in b.items(): b[n] = k[:-1] + sh(k)
    k = A['slots']['head']['attachment']; A['slots']['head']['attachment'] = k + sh(k[1:]); [A['slots']['lash'].update(attachment=q + sh(q[1:])) for q in [A['slots'].get('lash', {}).get('attachment')] if q]; t = D + M.get('say', .3 * D); A['slots']['mouth'] = dict(attachment=[dict(time=round(q, 3), name=n) for q, n in ((0, 'closed'), (t, 'half'), (t + .1, None), (t + .1 + M.get('hold', .8), 'half'), (t + .2 + M.get('hold', .8), 'closed'))]); return A
