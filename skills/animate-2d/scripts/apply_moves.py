#!/usr/bin/env python3
"""Write pieces that were moved on the web page (moves.json) into a NEW rig file. The old rig is never changed.

python apply_moves.py RIG.json moves.json --out NEW_RIG.json

dx, dy are pixels of the rig in its rest pose, y up. The whole picture moves; its joints stay where they are.
Needs numpy."""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spine_play
def apply(path, moves):
    R = spine_play.Rig(path); W = R.pose('', 0); bone = {s['name']: R.ix[s['bone']] for s in R.d['slots']}; local = lambda b, m: np.linalg.solve(np.asarray(W[b])[:2, :2], [m['dx'], m['dy']]); r = lambda x: round(float(x), 3)
    for m in moves['moves']:
        hits = [(s['attachments'][m['slot']][m['picture']]) for s in R.d['skins'] if m['picture'] in s['attachments'].get(m['slot'], {})]
        if not hits: raise SystemExit(f"ERROR: this rig has no picture {m['picture']} in slot {m['slot']}")
        for a in hits:
            if a.get('type') != 'mesh': q = local(bone[m['slot']], m); a['x'], a['y'] = r(a.get('x', 0) + q[0]), r(a.get('y', 0) + q[1]); continue
            V = a['vertices']
            if len(V) == len(a['uvs']):
                q = local(bone[m['slot']], m)
                for i in range(0, len(V), 2): V[i], V[i + 1] = r(V[i] + q[0]), r(V[i + 1] + q[1])
                continue
            j = 0
            for _ in range(len(a['uvs']) // 2):
                c = int(V[j]); j += 1
                for _ in range(c): q = local(int(V[j]), m); V[j + 1], V[j + 2] = r(V[j + 1] + q[0]), r(V[j + 2] + q[1]); j += 4
        print(f"{m['slot']} / {m['picture']}: {m['dx']:+.1f}, {m['dy']:+.1f}")
    return R.d
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('rig'); p.add_argument('moves'); p.add_argument('--out', required=True); a = p.parse_args()
    if os.path.abspath(a.out) == os.path.abspath(a.rig): raise SystemExit('ERROR: --out must be a new file; the old rig stays as it is')
    d = apply(a.rig, json.load(open(a.moves, encoding='utf-8'))); src = os.path.join(os.path.dirname(os.path.abspath(a.rig)), d['skeleton'].get('images') or './images/'); d['skeleton']['images'] = os.path.relpath(src, os.path.dirname(os.path.abspath(a.out))).replace('\\', '/') + '/'
    json.dump(d, open(a.out, 'w', encoding='utf-8'), indent=1); print('wrote', a.out)
