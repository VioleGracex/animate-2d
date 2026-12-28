#!/usr/bin/env python3
"""Range of motion of a flat (2D) human rig, pass or fail per joint.

python rom.py RIG.json CLIP [CLIP ...]            every frame of these clips against human limits
python rom.py RIG.json --all                      every clip in the rig
python rom.py RIG.json --sweep --out sheet.png    bends each joint through its range on the still pose and draws it: shows where the ART breaks
Options: --faces left|right (default left), --skins a,b, --bones shoulder:arm_L:chest,elbow:lower_L:arm_L (for rigs with other names), --json out.json

--side near: this arm goes out to the side (wave, arms spread), not behind the back; then the forearm may fold up as well. Say it only after looking; an arm that swings back stays without it.
Checks per joint: end of range (both ways), wrong-way bend, jump from one frame to the next (30 a second), joint slipping out of its place.
In the sweep, hands on a weapon and planted feet stay behind when their own bone is not a child of the limb: ignore the torn end there.
Exit 0 = every joint passes, 1 = a joint fails, 2 = nothing could be judged (that is NOT a pass). Limits: assets/rom_limits.json.
Needs numpy, opencv-python, Pillow."""
import argparse, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spine_play as S
LIM = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'rom_limits.json'), encoding='utf-8'))
KIND = (('wrist', r'hand', r'fore|lower_?arm'), ('elbow', r'fore|lower_?arm', r'(^|_)up|upper_?arm'), ('shoulder', r'(^|_)up_|upper_?arm', r'^torso$|chest|spine'), ('neck', r'^head$', r'^torso$|chest|spine'), ('torso', r'^torso$|^chest$|^spine', r'^hips?$|pelvis'), ('hip', r'thigh|upper_?leg', r'^hips?$|pelvis'), ('knee', r'shin|calf|lower_?leg', r'thigh|upper_?leg'), ('toes', r'toe', r'foot'), ('ankle', r'foot', r'shin|calf|lower_?leg'))
wrap = lambda x: (np.asarray(x) + 180) % 360 - 180
def side(n):
    m = re.search(r'near|far|front|back|left|right', n.lower()) or re.search(r'(?<=[_.])[lr]$', n.lower()); return m[0] if m else ''
def find(R, extra=''):
    N = [b['name'] for b in R.B]
    if extra:
        o = [tuple(x.split(':')) for x in extra.split(',')]
        for x in o:
            if len(x) != 3 or x[0] not in LIM or x[1] not in N or x[2] not in N: raise SystemExit(f'ERROR: --bones {":".join(x)}: need joint:bone:parent, joints are {[k for k in LIM if isinstance(LIM[k], dict)]}, bones are {N}')
        return o
    o = []
    for n in N:
        for k, c, p in KIND:
            if re.search(c, n, re.I):
                q = [m for m in N if re.search(p, m, re.I) and m != n and (side(m) == side(n) or not side(m))]; par = R.B[N.index(n)].get('parent'); q.sort(key=lambda m: (m != par, side(m) != side(n)))
                if q: o.append((k, n, q[0])); k == 'wrist' and o.extend((k, n, m) for m in q[1:] if S.painted_angle(R, n, m) is not None)      # one hand can have several painted arms
                break
    return o
def frames(R, clip):
    T = S.clip_length(R, clip); n = max(8, round(T * 30)); t = np.linspace(0, T, n + 1); return t, np.array([np.array(R.pose(clip, x)) for x in t])
def measure(R, J, W, W0, faces):      # degrees, + = forward (bend: + = the way it folds in the drawing)
    ix = R.ix; A = lambda X, b: np.degrees(np.arctan2(X[..., ix[b], 1, 0], X[..., ix[b], 0, 0])); f = 1 if faces == 'right' else -1; o = {}
    for k, c, p in J:
        m = LIM[k]['measured']; own = S.painted_angle(R, c, p) if k == 'wrist' else None; rest = float(wrap(A(W0, c) - A(W0, p) if own is None else own)); now = wrap(A(W, c) - A(W, p))
        if m == 'bend':
            way = np.sign(rest) if abs(rest) >= 12 else (-f if k == 'knee' else f); v = now * way + max(0, -way * rest)      # drawn nearly straight: the knee folds the foot back, the elbow brings the hand forward
        elif m == 'hang': v = wrap(A(W, c) - (A(W, p) - float(A(W0, p))) + 90) * f      # the parent as painted counts as upright
        else: v = wrap(now - rest) * (-f if k in ('neck', 'torso') else f)
        o[c if c not in o else f'{c}@{p}'] = (k, p, np.asarray(v, float))
    return o
def judge(R, clip, J, faces, side=()):
    t, W = frames(R, clip); W0 = np.array(R.pose('', 0)); M = measure(R, J, W, W0, faces); P = W[..., :2, 2]; H = max(np.ptp(W0[:, 1, 2]), 1); rows = []
    for c, (k, p, v) in M.items():
        key, c = c, c.split('@')[0]; on = S.seen(R, clip, t, c, p)      # an arm that is swapped out is not judged
        if not on.any(): continue
        full, v = v, np.where(on, v, np.median(v[on])); hi, lo = LIM[k]['forward'], LIM[k]['backward']; out = k in ('shoulder', 'elbow') and c.rsplit('_', 1)[-1] in side; lo = LIM['sideways'][k] if out else lo; a, b = float(v.max()), float(v.min()); note, bad = [], 0
        for val, (l, f), word, i in ((a, hi, 'forward', int(v.argmax())), (-b, lo, 'backward', int(v.argmin()))):
            if val > l: lv = 2 if val > f else 1; bad = max(bad, lv); note.append(f'{"bends the WRONG WAY" if LIM[k]["measured"] == "bend" and word == "backward" and not out else "too far " + ("sideways" if out and word == "backward" else word)} at {t[i]:.2f} s ({val:.0f}, normal {l}, stop {f})')
        d = np.abs(wrap(np.diff(full))) * (on[1:] & on[:-1]); j = float(d.max()); l, f = LIM['jump_per_frame']
        if j > l: bad = max(bad, 2 if j > f else 1); note.append(f'jumps {j:.0f} in one frame at {t[int(d.argmax())]:.2f} s')
        if k in ('shoulder', 'elbow', 'hip', 'knee', 'neck'):      # joint stays where the drawing has it on its parent
            loc = lambda X: np.einsum('...ji,...j->...i', X[..., R.ix[p], :2, :2] / np.linalg.norm(X[..., R.ix[p], :2, 0], axis=-1)[..., None, None], X[..., R.ix[c], :2, 2] - X[..., R.ix[p], :2, 2]); s = np.linalg.norm(loc(W) - loc(W0), axis=-1) * on; g = 100 * float(s.max()) / H; l, f = LIM['slip_percent_of_height']
            if g > l: bad = max(bad, 2 if g > f else 1); note.append(f'joint slips {g:.1f}% of her height out of its place at {t[int(s.argmax())]:.2f} s')
        rows.append(dict(joint=k, bone=key, lowest=round(b), highest=round(a), fastest=round(j), result=('PASS', 'LOOK', 'FAIL')[bad], note='; '.join(note + ['judged as lifted out sideways'] * out)))
    return rows
def show(clip, rows):
    n = [sum(r['result'] == x for r in rows) for x in ('PASS', 'LOOK', 'FAIL')]; print(f'\n{clip}: {len(rows)} joints, {n[0]} pass, {n[1]} look, {n[2]} fail'); print(f'{"":5}{"joint":9} {"bone":14} {"range used":>13}  {"per frame":>9}')
    for r in rows: print(f'{r["result"]:5}{r["joint"]:9} {r["bone"]:14} {r["lowest"]:>5} to {r["highest"]:>4}  {r["fastest"]:>9}  {r["note"]}')
    return n[2]
def sweep(R, J, skins, out, faces):      # each joint at both ends of what this drawing should take, all else still; driven limbs are freed first
    from PIL import Image, ImageDraw
    ik, R.d['ik'] = R.d.get('ik', []), []; keep = getattr(R, 'ik', None)
    if keep is not None: R.ik = []
    A = R.d['animations']; W0 = np.array(R.pose('', 0)); H = np.ptp(W0[:, 1, 2]); TRY = dict(wrist=(-28, 28), elbow=(-40, 40), shoulder=(-40, 40), neck=(-12, 12), torso=(-12, 12), hip=(-30, 30), knee=(-40, 40), ankle=(-25, 25), toes=(-25, 25)); rows = []
    for k, c, p in J:
        r = []
        for g in (TRY[k][0], 0, TRY[k][1]):
            A['_rom'] = dict(bones={c: dict(rotate=[dict(time=0, angle=g)])}); q = W0[R.ix[c], :2, 2]; z = 300 / (.42 * H); im = R.draw('_rom', 0, skins, (300, 300), (150 - q[0] * z, 150 + q[1] * z), z, 1); bg = Image.new('RGBA', im.size, (110, 122, 138, 255)); bg.alpha_composite(im.convert('RGBA')); ImageDraw.Draw(bg).text((8, 8), f'{k} {c} {g:+d}', fill='white'); r.append(bg.convert('RGB'))
        rows.append(r)
    A.pop('_rom', None); R.d['ik'] = ik
    if keep is not None: R.ik = keep
    n = (len(rows) + 1) // 2; s = Image.new('RGB', (1820, 300 * n), 'white')
    for i, r in enumerate(rows): [s.paste(m, (i // n * 920 + j * 300, i % n * 300)) for j, m in enumerate(r)]
    s.save(out); print(f'wrote {out}: middle = as painted. Look for creases, corners, gaps, a sleeve leaving the jacket')
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('rig'); p.add_argument('clips', nargs='*'); p.add_argument('--all', action='store_true'); p.add_argument('--sweep', action='store_true'); p.add_argument('--out', default='rom_sweep.png'); p.add_argument('--faces', choices=('left', 'right'), default='left'); p.add_argument('--skins', default=''); p.add_argument('--bones', default=''); p.add_argument('--json', default=''); p.add_argument('--side', default='', help='arms this clip lifts out to the SIDE, by the end of their bone name (near,far or l,r)'); a = p.parse_args()
    R = S.Rig(a.rig); S.complain(R); J = find(R, a.bones); C = list(R.d['animations']) if a.all else a.clips
    if not J: print('NOT JUDGED: no joint found by name, use --bones joint:bone:parent'); sys.exit(2)
    miss = {'shoulder', 'elbow', 'wrist', 'neck', 'torso', 'hip', 'knee', 'ankle'} - {j[0] for j in J}
    if miss: print('not judged, no such bone found:', ', '.join(sorted(miss)))
    if a.sweep: sweep(R, J, [s for s in a.skins.split(',') if s], a.out, a.faces)
    elif not C: raise SystemExit(f'ERROR: name a clip or use --all; this rig has {list(R.d["animations"])}')
    fails, rep = 0, {}
    for c in C:
        if c not in R.d['animations']: raise SystemExit(f'ERROR: no clip {c}; this rig has {list(R.d["animations"])}')
        rep[c] = judge(R, c, J, a.faces, a.side.split(',') if a.side else ()); fails += show(c, rep[c])
    if a.json: json.dump(rep, open(a.json, 'w'), indent=1)
    if C: print('\nRANGE OF MOTION:', f'FAIL, {fails} joint(s)' if fails else 'PASS' + (', but judge the joints named above by eye' if miss else ''))
    sys.exit(1 if fails else 0)
if __name__ == '__main__': main()
