#!/usr/bin/env python3
"""Check a Spine 3.8 clip with numbers: loop, limb reach, feet, stretched art, stiff parts, everything moving at once.

python rig_check.py RIG.json CLIP [--feet foot_near,foot_far] [--walk] [--oneshot] [--skins a,b] [--joints hand_l:lower_l:25:40] [--faces right]

Joints: every hand, head, knee and elbow is compared with how it was DRAWN; one painting only bends so far before it creases.
Bones are found by name (hand/wrist with fore/lower, head with torso, shin with thigh, fore with up). For other names use --joints child:parent:look:fault.

FAULT = a player will see it. LOOK = zoom in there. The rest is information. It judges numbers, never beauty: watch the clip as well.
Needs numpy, opencv-python, Pillow."""
import argparse, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spine_play as S, rom
def joints(R, a, rot, t, say):      # bend of each joint away from the drawing, whoever drives it (a hand on a weapon is not a child of its forearm)
    W0 = R.pose('', 0); names = [b['name'] for b in R.B]; r0 = np.array([np.arctan2(W[1, 0], W[0, 0]) for W in W0]); deg = lambda x: (np.degrees(x) + 180) % 360 - 180; todo = []
    KIND = ((r'hand|wrist', r'fore|lower_?arm|elbow', 28, 42, 'wrist'), (r'^head$', r'torso|chest|spine', 20, 32, 'neck'), (r'shin|calf|lower_?leg', r'thigh|upper_?leg', 0, 0, 'knee'), (r'fore|lower_?arm', r'^up|upper_?arm', 0, 0, 'elbow')); side = lambda n: next((k for k in ('near', 'far', 'front', 'back', 'left', 'right') if k in n.lower()), (re.findall(r'[_.](l|r)\b', n.lower()) or [''])[0])
    if a.joints:
        for j in a.joints.split(','): c, q, lo, hi = j.split(':'); todo.append((c, q, float(lo), float(hi), 'joint'))
    else:
        for i, n in enumerate(names):
            for c, q, lo, hi, kind in KIND:
                if re.search(c, n, re.I) and not (kind == 'wrist' and 'wrist' in n and any(re.search('hand', m, re.I) and side(m) == side(n) for m in names)):
                    m = [k for k in names if re.search(q, k, re.I) and side(k) == side(n)]
                    m.sort(key=lambda k: k != R.B[i].get('parent')); todo += [(n, k, lo, hi, kind) for x, k in enumerate(m) if x == 0 or kind == 'wrist' and S.painted_angle(R, n, k) is not None]
                    break
    for c, q, lo, hi, kind in todo:
        i, j = names.index(c), names.index(q); now = deg(rot[:, i] - rot[:, j]); on = S.seen(R, a.clip, t, c, q); own = S.painted_angle(R, c, q) if kind == 'wrist' else None; rest = deg(r0[i] - r0[j]) if own is None else own; off = deg(np.radians(now - rest)) * on; k = int(np.abs(off).argmax()); now = np.where(on, now, now[on][0] if on.any() else 0); c = c if own is None else f'{c} on {q}'
        if not on.any(): continue
        if kind in ('knee', 'elbow'):
            if abs(rest) < 12: way = np.sign(now[np.abs(now).argmax()])
            else: way = np.sign(rest)
            back = now * way; m = float(back.min()); far = float(back.max()); say('FAULT' if m < -4 or far > 155 else 'ok', f'{kind} {c}: bent {max(0, m):.0f} to {far:.0f} degrees' + (f', bends BACKWARDS by {-m:.0f} at {t[int(back.argmin())]:.2f} s' if m < -4 else ', folded into itself' if far > 155 else ''))
        else:
            b = abs(off[k]); over = (np.abs(off) > hi).sum() * (t[1] - t[0]); quick = b > hi and b < 70 and over < .075 and a.oneshot
            if quick: say('LOOK', f'{kind} {c}: {b:.0f} degrees away from the drawing at {t[k]:.2f} s, but only for {over:.2f} s, in passing: look at that frame'); continue
            say('FAULT' if b > hi else 'LOOK' if b > lo else 'ok', f'{kind} {c}: up to {b:.0f} degrees away from the drawing at {t[k]:.2f} s' + (f'. BROKEN {kind.upper()}: turn the forearm with it (move the hands), or swap in a hand painted for this pose' if b > hi and kind == 'wrist' else ''))
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('rig'); p.add_argument('clip'); p.add_argument('--feet', default=''); p.add_argument('--walk', action='store_true'); p.add_argument('--oneshot', action='store_true'); p.add_argument('--skins', default=''); p.add_argument('--joints', default=''); p.add_argument('--faces', choices=('left', 'right'), default='left'); a = p.parse_args()
    R = S.Rig(a.rig); S.complain(R); names = list(R.d['animations'])
    if a.clip not in names: raise SystemExit(f'ERROR: no clip {a.clip}; this rig has {names}')
    skins = [s for s in a.skins.split(',') if s]; at = S.attachments(R, skins); T = S.clip_length(R, a.clip); n = max(24, min(96, round(T / .033))); t = np.linspace(0, T, n + 1); faults = 0
    def say(kind, msg):
        nonlocal faults; faults += kind == 'FAULT'; print(f'{kind:5} {msg}')
    lo, hi = S.bounds(R, a.clip, skins); H = hi[1] - lo[1]; Ws, reach = [], {}
    for x in t:
        Ws.append(np.array(R.pose(a.clip, x)))
        for k, v in R.reach.items(): reach.setdefault(k, []).append(v)
    for k in R.d.get('ik', []):      # a limb that is swapped out may not reach, nobody sees it
        on = S.seen(R, a.clip, t, k['bones'][1]); reach[k['name']] = [v for v, s in zip(reach[k['name']], on) if s] or [0]
    Ws = np.array(Ws); W0 = np.array(R.pose('', 0)); print(f'clip {a.clip}, {T:.2f} s, figure {H:.0f} units tall, {len(R.B)} bones, {len(R.d["slots"])} slots')
    if not a.oneshot:
        gap = np.abs(Ws[0] - Ws[-1]); worst = int(gap[:, :2, 2].max(1).argmax()); g = gap[worst, :2, 2].max(); say('FAULT' if g > .001 * H else 'ok', f'loop: largest jump from last to first pose {g:.2f} units ({R.B[worst]["name"]})')
    for k, v in reach.items(): m = max(v); say('FAULT' if m > .9995 else 'LOOK' if m > .9985 else 'ok', f'{k}: stretched to {100 * m:.1f}% of its length' + (' (100% = the limb snaps straight)' if m > .9985 else ''))
    A = R.d['animations'][a.clip].get('bones', {}); rot = np.unwrap(np.arctan2(Ws[:, :, 1, 0], Ws[:, :, 0, 0]), axis=0); own = rot - np.stack([rot[:, i] if i >= 0 else 0 * rot[:, 0] for i in R.par], 1); pos = Ws[:, :, :2, 2]
    joints(R, a, rot, t, say)
    J = rom.find(R)      # the drawing's limit is above, the body's own limit here
    for r in rom.judge(R, a.clip, J, a.faces) if J else []:
        if r['result'] != 'PASS': say({'FAIL': 'FAULT', 'LOOK': 'LOOK'}[r['result']], f'range of motion, {r["joint"]} {r["bone"]}: {r["note"]}')
    print(f'range of motion: {len(J)} joints judged' if J else 'LOOK  range of motion NOT judged: no joints found by name, run rom.py with --bones')
    children = set(R.par); drives = set()
    for sl in R.d['slots']:
        for v in at.get(sl['name'], {}).values():
            if v.get('type') == 'mesh' and len(v['vertices']) != len(v['uvs']):
                V, j = v['vertices'], 0
                for _ in range(len(v['uvs']) // 2):
                    c = int(V[j]); j += 1; drives |= {int(V[j + 4 * q]) for q in range(c) if V[j + 4 * q + 3] > .02}; j += 4 * c
            else: drives.add(R.ix[sl['bone']])
    legs = {R.ix[b] for k in R.d.get('ik', []) for b in k['bones'] + [k['target']]}      # limbs solved by IK and what hangs on them turn round together by nature
    def led(i):
        while i >= 0:
            if i in legs: return True
            i = R.par[i]
        return False
    still, turns = [], {}
    for i in sorted(drives):
        r, m = np.degrees(np.ptp(own[:, i])), np.ptp(pos[:, i], axis=0).max(); b = R.B[i]['name']
        if r < .15 and b not in A: still.append(b)
        if r > .4 and not led(i): v = np.diff(own[:, i]); turns[b] = [k for k in range(1, len(v)) if v[k - 1] * v[k] < 0]
    print('own turn, degrees:', ', '.join(f'{R.B[i]["name"]} {np.degrees(np.ptp(own[:, i])):.1f}' for i in sorted(drives) if np.degrees(np.ptp(own[:, i])) > .15)); print('own keys missing (only carried along):', ', '.join(still) or 'none')
    hits = np.zeros(n + 1)
    for v in turns.values():
        for k in v: hits[k] += 1
    if len(turns) >= 4:
        k = int(np.convolve(hits, [1, 1, 1], 'same').argmax()); c = sum(any(abs(q - k) <= 1 for q in v) for v in turns.values()); say('LOOK' if c >= .7 * len(turns) and not a.oneshot else 'ok', f'{c} of {len(turns)} turning parts change direction together near {t[k]:.2f} s' + ('. That reads as a puppet: let parts follow each other by 0.04 to 0.12 s' if c >= .7 * len(turns) and not a.oneshot else ''))
    feet = [f for f in a.feet.split(',') if f] or [k['target'] for k in R.d.get('ik', []) if 'foot' in k['target'] or 'ankle' in k['target']]
    for f in feet:
        if f not in R.ix: raise SystemExit(f'ERROR: no bone {f}')
        q = pos[:, R.ix[f]]
        if not a.walk and not a.oneshot: d = np.ptp(q, axis=0).max(); say('FAULT' if d > .002 * H else 'ok', f'{f}: moves {d:.1f} units while standing')
        elif a.oneshot:      # an action may step, never slide
            fl = np.percentile(q[:, 1], 20); dn = (q[:, 1] < fl + .004 * H); d = float((np.abs(np.diff(q[:, 0])) * (dn[1:] & dn[:-1])).sum()); say('FAULT' if d > .012 * H else 'LOOK' if d > .004 * H else 'ok', f'{f}: slides {d:.1f} units while on the ground')
        elif a.walk:
            r = np.degrees(rot[:, R.ix[f]]); low = q[:, 1] < q[:, 1].min() + .02 * H; m = np.median(r[low]); flat = np.abs(r - m) < 4; low &= flat; v = np.diff(q[:, 0]) / np.diff(t); both = low[1:] & low[:-1]; v = v[both]; s = np.median(v) if len(v) else 0; bad = np.mean(np.abs(v - s) > .25 * abs(s)) if len(v) else 1; say('LOOK' if bad > .25 else 'ok', f'{f}: flat on the ground {100 * low[:-1].mean():.0f}% of the cycle, moving back at {abs(s):.0f} units per second, uneven {100 * bad:.0f}%')
    worst = []
    show = [S.shown(R, a.clip, x) for x in t]
    for sl, pic in [(s, p) for s in R.d['slots'] for p in sorted({v[s['name']] for v in show if v[s['name']]})]:
        v = at.get(sl['name'], {}).get(pic); ts = [i for i in range(0, n + 1) if show[i][sl['name']] == pic][::2]
        if not v or v.get('type') != 'mesh' or not ts: continue
        tri = np.array(v['triangles']).reshape(-1, 3); uv = np.array(v['uvs']).reshape(-1, 2); im = R.img(v.get('path', pic))[..., 3]; c = uv[tri].mean(1); th, tw = im.shape; seen = np.array([im[max(0, int(y * th) - 6):int(y * th) + 7, max(0, int(x * tw) - 6):int(x * tw) + 7].max() > 60 for x, y in c])
        if not seen.any(): continue
        tri = tri[seen]; area = lambda P: (P[tri[:, 1], 0] - P[tri[:, 0], 0]) * (P[tri[:, 2], 1] - P[tri[:, 0], 1]) - (P[tri[:, 1], 1] - P[tri[:, 0], 1]) * (P[tri[:, 2], 0] - P[tri[:, 0], 0])
        a0 = area(uv * [v['width'], -v['height']] if 'width' in v and len(v['vertices']) != len(v['uvs']) else S.outline_points(R, v, sl['bone'], W0)); ok = np.abs(a0) > 1e-3; K = np.array([area(S.outline_points(R, v, sl['bone'], Ws[i]))[ok] / a0[ok] for i in ts]); i, j = np.unravel_index(K.argmin(), K.shape); lo_, hi_ = np.percentile(K, 1), np.percentile(K, 99); flip = (K < 0).mean(1).max(); worst.append((sl['name'] if pic == sl.get('attachment') else f"{sl['name']}:{pic}", lo_, hi_, flip, t[ts[i]]))
    for name, l, h, f, x in worst:
        if f > .03: say('LOOK', f'{name}: {100 * f:.0f}% of its painted mesh folds over at {x:.2f} s (inside of a joint is normal, an outline is not)')
        elif l < .6 or h > 1.5: say('LOOK', f'{name}: art squeezed to {l:.2f} and stretched to {h:.2f} of its area (worst near {x:.2f} s)')
        else: print(f'ok    {name}: art keeps {l:.2f} to {h:.2f} of its area')
    print('RESULT:', f'{faults} fault(s)' if faults else 'no faults in the numbers; now watch it and zoom in'); sys.exit(1 if faults else 0)
if __name__ == '__main__': main()
