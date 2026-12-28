#!/usr/bin/env python3
"""Make Spine 3.8 clips from a plain recipe, without a reference clip. Loose parts (hair, ribbon, hem, tail) swing by themselves.

python motion.py RIG.json RECIPE.json --out NEW_RIG.json        (never writes over RIG.json; a clip of the same name is replaced in the new file)

RECIPE.json:
{ "name": "Idle", "length": 2.4, "loop": true, "step": 0.04,
  "waves":  { "hip": { "y": [[-6, 1, 0.0]] },                  loops: [size, times per loop, delay as share of the loop], several are added
              "torso": { "r": [[0.8, 1, 0.06]] } },
  "base":   { "hip": { "y": -5 } },                             held all through: settle DOWN from rest, a leg that is nearly straight cannot reach up
  "poses":  [ { "t": 0, "bones": {} },                          actions: pose to pose. r = degrees, x / y = pixels, sx / sy = scale, all from the rest pose
              { "t": 0.25, "ease": "out", "bones": { "torso": { "r": -12 }, "hip": { "x": 14, "y": -10 } } } ],
  "delay":  { "head": 0.05, "fore_near": 0.04 },                seconds a bone runs behind the poses and waves
  "loose":  { "hair_l": { "length": 90, "hz": 2.2, "damp": 0.28, "follow": 1.0, "gain": 0.5, "max": 5 } },
  "slots":  { "head": [[0, "open"], [1.5, "blink"], [1.6, "open"]] } }

ease (how the pose is reached): "in" starts slow and arrives at speed (strikes), "out" leaves fast and settles (recoil, landing), "both" (default), "line", "hold" (jump cut), "over" (goes past, comes back).
A bone left out of a pose returns to rest at that pose; "keep": true on a pose leaves unnamed bones where they were.
loose: length px of the hanging part, hz its own beat, damp 0.2 lively to 0.5 heavy, follow 1 = stiff on its parent (hair) to 0 = hangs by gravity (ribbon ends), gain, max degrees.
List loose parents before their children. Needs numpy (and spine_play.py beside this file)."""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spine_play
CH = ('r', 'x', 'y', 'sx', 'sy'); REST = dict(r=0., x=0., y=0., sx=1., sy=1.)
def ease(kind, u):
    if kind == 'in': return u ** 2.4
    if kind == 'out': return 1 - (1 - u) ** 2.4
    if kind == 'line': return u
    if kind == 'hold': return 0. if u < 1 else 1.
    if kind == 'over': return 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2
    return u * u * (3 - 2 * u)
def from_poses(poses, bones, t):
    full, last = [], {}
    for p in poses:
        cur = {b: dict(v) for b, v in last.items()} if p.get('keep') else {}
        for b, v in p.get('bones', {}).items(): cur[b] = {**cur.get(b, {}), **v}
        full.append((p['t'], p.get('ease', 'both'), cur)); last = cur
    def at(b, c, x):
        g = lambda q: q[2].get(b, {}).get(c, REST[c])
        if x <= full[0][0]: return g(full[0])
        for p, q in zip(full, full[1:]):
            if x < q[0]: return g(p) + (g(q) - g(p)) * ease(q[1], (x - p[0]) / (q[0] - p[0]))
        return g(full[-1])
    return at
def sample(R, rec):
    T, loop, step = rec['length'], rec.get('loop', True), rec.get('step', .04); n = max(4, round(T / step)); t = np.linspace(0, T, n + 1); poses = sorted(rec.get('poses', []), key=lambda p: p['t']); waves = rec.get('waves', {}); names = {b for p in poses for b in p.get('bones', {})} | set(waves) | set(rec.get('base', {})); known = set(R.ix)
    bad = sorted((names | set(rec.get('delay', {})) | set(rec.get('loose', {}))) - known)
    if bad: raise SystemExit(f'ERROR: the rig has no bone {bad}. Bones: {sorted(known)}')
    if loop and poses and {b: v for b, v in poses[0].get('bones', {}).items() if v} != {b: v for b, v in poses[-1].get('bones', {}).items() if v}: raise SystemExit('ERROR: a loop must end on its first pose (same bones, last pose at the clip length)')
    at = from_poses(poses, names, t) if poses else None; P = {}
    for b in names:
        d = rec.get('delay', {}).get(b, 0); P[b] = {}
        for c in CH:
            v = np.array([at(b, c, (x - d) % T if loop else max(0, x - d)) for x in t]) if at else np.full(n + 1, REST[c])
            v = v + rec.get('base', {}).get(b, {}).get(c, 0)
            for size, k, lag in waves.get(b, {}).get(c, []):
                if loop and abs(k - round(k)) > 1e-6: raise SystemExit(f'ERROR: {b} {c}: a loop needs whole waves, not {k}')
                v = v + size * np.sin(2 * np.pi * (k * (t - d) / T - lag))
            P[b][c] = v
        if loop:
            for c in CH: P[b][c][-1] = P[b][c][0]
    return t, P
def timelines(t, P):
    out, tm = {}, [round(float(x), 4) for x in t]; f = lambda x, k: round(float(x), k)
    for b, v in P.items():
        o = {}
        if np.abs(v['r']).max() > .005: o['rotate'] = [dict(time=a, angle=f(r, 3)) for a, r in zip(tm, v['r'])]
        if max(np.abs(v['x']).max(), np.abs(v['y']).max()) > .01: o['translate'] = [dict(time=a, x=f(x, 2), y=f(y, 2)) for a, x, y in zip(tm, v['x'], v['y'])]
        if max(np.abs(v['sx'] - 1).max(), np.abs(v['sy'] - 1).max()) > .0005: o['scale'] = [dict(time=a, x=f(x, 4), y=f(y, 4)) for a, x, y in zip(tm, v['sx'], v['sy'])]
        if o: out[b] = o
    return out
def add_loose(R, name, rec, t, P):      # each hanging part is a damped swing driven by how its root really moves in this clip
    T, loop = rec['length'], rec.get('loop', True); fine = 8; dt = (t[1] - t[0]) / fine; n = (len(t) - 1) * fine; W0 = R.pose('', 0); ang = lambda M: math.atan2(M[1, 0], M[0, 0]); report = []
    for b, q in rec.get('loose', {}).items():
        i = R.ix[b]; par = R.par[i]; R.d['animations'][name] = dict(bones=timelines(t, P)); need = {i}; j = par
        while j >= 0: need.add(j); j = R.par[j]
        need = None if any(R.ix[n] in need for k in R.d.get('ik', []) for n in k['bones']) else need; Ws = [R.pose(name, x, only=need) for x in t]; pos = np.array([W[i][:2, 2] for W in Ws]); turn = np.unwrap([ang(W[par]) - ang(W0[par]) for W in Ws]); a0 = ang(W0[i])
        tf = np.arange(n) * dt; per = dict(period=T) if loop else {}; X, Y, F = (np.interp(tf, t, z, **per) for z in (pos[:, 0], pos[:, 1], turn)); w0, z, L, follow = 2 * math.pi * q.get('hz', 2.4), q.get('damp', .3), q.get('length', 90), q.get('follow', 1.)
        def smooth(v):      # 60 ms: keys are straight lines, their corners are not real forces
            k = max(1, int(.06 / dt)) | 1; ker = np.hanning(k + 2)[1:-1]; ker /= ker.sum(); return np.convolve(np.pad(v, k // 2, mode='wrap' if loop else 'edge'), ker, 'valid')
        X, Y = smooth(X), smooth(Y)
        acc = (lambda v: (np.roll(v, -1) - 2 * v + np.roll(v, 1)) / dt ** 2) if loop else (lambda v: np.r_[0, (v[2:] - 2 * v[1:-1] + v[:-2]) / dt ** 2, 0]); ax, ay = acc(X), acc(Y); th, om = follow * F[0], 0.; out = np.zeros(n)
        for lap in range(5 if loop else 1):
            for k in range(n): d = a0 + th; push = -(-math.sin(d) * ax[k] + math.cos(d) * ay[k]) / L; om += dt * (push - w0 * w0 * (th - follow * F[k]) - 2 * z * w0 * om); th += dt * om; out[k] = th
        r = np.degrees(out - F)[::fine]; r = np.r_[r, r[0] if loop else np.degrees(out[-1] - F[-1])]; hang = np.degrees((follow - 1) * turn); m = q.get('max', 8.); r = hang + m * np.tanh(q.get('gain', 1.) * (r - hang) / m)
        if loop: r[-1] = r[0]
        P.setdefault(b, {c: np.full(len(t), REST[c]) for c in CH}); P[b]['r'] = P[b]['r'] + r; report.append(f'{b} {r.min():.1f} to {r.max():.1f}')
    if report: print('loose parts, degrees:', ' | '.join(report))
def bend_knees(R, name, t, P):      # rigs from stand.py bend the leg on a curve of five small bones: set them to the bend the IK gives in this clip
    legs = [k for k in R.d.get('ik', []) if len(k['bones']) == 2 and f"knee1_{k['bones'][0].split('_')[-1]}" in R.ix]
    if not legs: return
    import stand_lib as Q
    R.d['animations'][name] = dict(bones=timelines(t, P)); W = [R.pose(name, x) for x in t]; W0 = R.pose('', 0); d = lambda M: math.degrees(math.atan2(M[1, 0], M[0, 0])); turn = lambda V, a, b: (d(V[b]) - d(V[a]) + 180) % 360 - 180
    for k in legs:
        a, b = (R.ix[n] for n in k['bones']); g = k['bones'][0].split('_')[-1]; l1 = math.hypot(R.B[b].get('x', 0), R.B[b].get('y', 0)); rest = turn(W0, a, b); e = np.array([turn(V, a, b) for V in W]); draw = [(R.B[R.ix[f'knee{i + 1}_{g}']].get('x', 0), R.B[R.ix[f'knee{i + 1}_{g}']].get('y', 0)) for i in range(5)]
        KL = min(range(20, 161), key=lambda K: sum(abs(x - p[0]) + abs(y - p[1]) for q, p in zip(Q.KT, draw) for x, y, _ in [Q.arc(l1, rest, q, K)]))      # length of the curve this rig was drawn with
        for i, q in enumerate(Q.KT):
            x, y, r = Q.arc(l1, e, q, KL); x0, y0, r0 = Q.arc(l1, rest, q, KL); n = f'knee{i + 1}_{g}'; P[n] = {c: np.full(len(t), REST[c]) for c in CH}; P[n]['r'], P[n]['x'], P[n]['y'] = r - r0 + 0 * t, x - x0 + 0 * t, y - y0 + 0 * t
        print(f'knee {g} bends {np.abs(e).min():.0f} to {np.abs(e).max():.0f} degrees')
def build(path, rec):
    R = spine_play.Rig(path); spine_play.complain(R); name = rec.get('name', 'Clip'); t, P = sample(R, rec); R.d.setdefault('animations', {}); add_loose(R, name, rec, t, P); bend_knees(R, name, t, P); A = dict(bones=timelines(t, P)); S = {}
    slots = {s['name'] for s in R.d['slots']}; at = {}
    for k in R.d['skins']:
        for sl, v in k['attachments'].items(): at.setdefault(sl, set()).update(v)
    for s, ks in rec.get('slots', {}).items():
        if s not in slots: raise SystemExit(f'ERROR: no slot {s}. Slots: {sorted(slots)}')
        miss = [n for _, n in ks if n is not None and n not in at.get(s, ())]
        if miss: raise SystemExit(f'ERROR: slot {s} has no picture {miss}; it has {sorted(at.get(s, ()))}')
        S[s] = dict(attachment=[dict(time=round(x, 4), name=n) for x, n in ks])
    if S: A['slots'] = S
    last = max([k['time'] for b in A['bones'].values() for v in b.values() for k in v] or [0])
    if last < rec['length'] - 1e-3: raise SystemExit('ERROR: nothing moves')
    R.d['animations'][name] = A; return R.d
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('rig'); p.add_argument('recipe'); p.add_argument('--out', required=True); a = p.parse_args()
    if os.path.abspath(a.out) == os.path.abspath(a.rig): raise SystemExit('ERROR: --out must be a new file; the approved rig stays as it is')
    d = build(a.rig, json.load(open(a.recipe, encoding='utf-8'))); src = os.path.join(os.path.dirname(os.path.abspath(a.rig)), d['skeleton'].get('images', './images/')); d['skeleton']['images'] = os.path.relpath(src, os.path.dirname(os.path.abspath(a.out))).replace('\\', '/') + '/' if os.path.splitdrive(src)[0] == os.path.splitdrive(os.path.abspath(a.out))[0] else src
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); json.dump(d, open(a.out, 'w', encoding='utf-8'), indent=1); print('wrote', a.out)
