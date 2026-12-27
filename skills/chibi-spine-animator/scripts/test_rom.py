#!/usr/bin/env python3
"""Proves that rom.py sees faults: bends every joint of a good rig past its limit, both ways, and expects a FAIL on exactly that joint.
python test_rom.py RIG.json      exit 0 = every planted fault was caught and the untouched pose passes"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, rom
R = rom.S.Rig(sys.argv[1]); R.d['ik'] = []; J = rom.find(R); W0 = np.array(R.pose('', 0)); A = R.d['animations']; bad = 0
def pics(c, p):      # put the picture on screen that this joint belongs to
    if c is None: return {}
    i, j = R.ix[c], R.ix[p]; L = [(s, n) for s, n, a, u in rom.S.painted(R) if i in u and j in u and u[i]] or [(s, n) for s, n, a, u in rom.S.painted(R) if i in u and u[i]]; return {L[0][0]: dict(attachment=[dict(time=0, name=L[0][1])])} if L else {}
def run(b, g, x=0, c=None, p=None):
    A['_t'] = dict(slots=pics(c, p), bones={b: dict(rotate=[dict(time=0, angle=0), dict(time=2, angle=g)], translate=[dict(time=0, x=0, y=0), dict(time=2, x=x, y=0)])}); return {r['bone']: r for r in rom.judge(R, '_t', J, 'left')}
still = run(J[0][1], 0); U = []
for j in J: U.append((*j, j[1] if j[1] not in [u[1] for u in U] else f'{j[1]}@{j[2]}'))
still = still; b = [r['bone'] for r in still.values() if r['result'] == 'FAIL']; print('untouched pose:', 'passes' if not b else f'WRONG, fails on {b}'); bad += bool(b)
for k, c, p, key in U:
    for way in ('forward', 'backward'):
        got = False
        for s in (1, -1):      # find the turn that goes this way, then 8 degrees past the stop
            M = rom.measure(R, J, np.array([R.pose('', 0)] * 2), W0, 'left')[key][2][0]; stop = rom.LIM[k][way][1]; want = (stop + 8 - M) if way == 'forward' else (stop + 8 + M); r = run(c, s * want, 0, c, p)[key]; got |= r['result'] == 'FAIL' and ('forward' if way == 'forward' else 'backward' if rom.LIM[k]['measured'] != 'bend' else 'WRONG WAY') in r['note']
        bad += not got; print('caught' if got else 'MISSED', k, key, way)
    if k in ('shoulder', 'elbow', 'hip', 'knee', 'neck'): r = run(c, 0, .1 * np.ptp(W0[:, 1, 2]), c, p)[key]; got = 'slips' in r['note'] and r['result'] == 'FAIL'; bad += not got; print('caught' if got else 'MISSED', k, c, 'out of its place')
print('RESULT:', f'{bad} problem(s)' if bad else 'all planted faults caught'); sys.exit(1 if bad else 0)
