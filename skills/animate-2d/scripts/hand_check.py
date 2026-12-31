#!/usr/bin/env python3
"""Is the right side of the hand showing? python hand_check.py RIG.json [Clip ...]   (no clip = all)
FAULT: the drawing of the hanging hand is still shown although the forearm has turned far from where it was painted. That needs another hand drawing (references/hands.md).
LOOK: a swap that skips a view of the roll, or a drawing shown for less than one 30th of a second.
Needs bones fore_<side> and slots hand_<side> (empty = the hand painted on the arm). Exit 1 on a fault, 2 when it cannot judge."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spine_play
RING = ['palm', 'half', 'side', 'back']; FAR = 100      # degrees the forearm may turn with the drawing it was painted with
def main(path, *clips):
    R = spine_play.Rig(path); names = {b['name'] for b in R.B}; sides = [n[5:] for n in names if n.startswith('fore_') and not any(n.startswith(m + '_') for m in names if m != n and m.startswith('fore_'))]; sides.sort(); bad = 0      # fore_far_wave = a bent arm painted with its own hand, not a side
    if not sides: print('NOT JUDGED: no bones fore_<side>'); return 2
    ang = lambda W, b: math.degrees(math.atan2(W[R.ix[b]][1, 0], W[R.ix[b]][0, 0])); W0 = R.pose('', 0); slots = {s['name'] for s in R.d['slots']}
    for c in clips or R.d['animations']:
        T = spine_play.clip_length(R, c); n = max(8, round(T * 30)); P = [(T * i / n, R.pose(c, T * i / n)) for i in range(n + 1)]; S = R.d['animations'][c].get('slots', {})
        for s in sides:
            ks = [(k.get('time', 0), k['name'] or 'rest') for k in S.get('hand_' + s, {}).get('attachment', [])] or [(0, 'rest')]; view = lambda t: [v for a, v in ks if a <= t + 1e-6][-1] if ks[0][0] <= t + 1e-6 else 'rest'
            turn = lambda W: abs((ang(W, 'fore_' + s) - ang(W0, 'fore_' + s) + 180) % 360 - 180); on = spine_play.seen(R, c, [t for t, _ in P], 'fore_' + s); over = [(turn(W), t) for (t, W), o in zip(P, on) if o and view(t) == 'rest' and turn(W) > FAR]      # an arm that is swapped out is not judged
            if len(over) > 1: w, t = max(over); bad += 1; print(f'FAULT {c}, arm {s}: hanging hand shown on a forearm turned {w:.0f} degrees at {t:.2f} s ({len(over)} frames)' + ('' if 'hand_' + s in slots else '; this rig has no hand drawings yet'))
            for (a, u), (b, v) in zip(ks, ks[1:]):
                if b - a < 1 / 30 - 1e-3: print(f'LOOK  {c}, arm {s}: {u} is shown for only {b - a:.3f} s')
                i, j = (RING.index('back' if x == 'rest' else x) if x in RING + ['rest'] else None for x in (u, v))
                if i is not None and j is not None and abs(i - j) > 1 and 'hand_' + s in slots: print(f'LOOK  {c}, arm {s}: {u} to {v} at {b:.2f} s skips {abs(i - j) - 1} view(s)')
    print('HANDS:', f'FAIL, {bad} place(s)' if bad else 'PASS'); return int(bad > 0)
if __name__ == '__main__': sys.exit(main(*sys.argv[1:]))
