#!/usr/bin/env python3
"""Is this move painted for itself, or bent out of the standing parts?

python parts_check.py RIG.json --base STANDING_RIG.json [--share head,hair,...] [--limit 70]

Takes small textured spots of every picture the new rig uses and looks for the same paint in the standing rig's pictures, also mirrored, moved or sliced.
Body, arms, legs and clothes with more than --limit percent of their spots found again = REUSED = FAIL. Head, face, hair, hands and props may be shared.
Use it for every new pose family (walk, run, battle stance, attack, crouch, jump, sit). Not for more clips of the same family: those share their set.
A PASS only says the paint is new, not that it is good: look at it. Repainted-looking changes of colour or size are not found.
Tried 28 Dec 2026: a walk bent out of the standing rig 88 to 100 percent, an approved walk with its own paint 0 to 12, an approved battle rig up to 56 (its tie).
Exit code 0 pass, 1 fail, 2 wrong input. Needs numpy, opencv-python, Pillow."""
import argparse, json, os, re, sys
import cv2, numpy as np
from PIL import Image
SHARE = 'head,face,eye,mouth,brow,lash,blink,hair,fringe,bang,braid,ahoge,ear,hand,fist,weapon,wp,gun,pistol,bat,sword,shade,shadow'
PATCH, SPOTS, SAME = 28, 24, .97
def pictures(path):      # picture name -> slots that show it, for every picture file of a rig
    d = json.load(open(path, encoding='utf-8')); root = os.path.join(os.path.dirname(os.path.abspath(path)), d.get('skeleton', {}).get('images') or './images/'); o = {}
    skins = d.get('skins', []); skins = [k.get('attachments', {}) for k in skins] if isinstance(skins, list) else list(skins.values())
    for sk in skins:
        for slot, at in sk.items():
            for n, a in at.items():
                f = a.get('path', n); p = os.path.join(root, f + '.png')
                if a.get('type', 'region') in ('region', 'mesh', 'linkedmesh') and os.path.exists(p): o.setdefault(f, (p, set()))[1].add(slot)
    return o
def load(p):
    a = np.asarray(Image.open(p).convert('RGBA')); g = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2GRAY); m = a[..., 3] > 250; g = np.where(m, g, 0).astype(np.uint8); return g, m
def spots(g, m):      # the most textured spots that lie fully inside the paint, spread over the picture
    n = PATCH; h, w = g.shape
    if h < n or w < n: return []
    f = g.astype(np.float32); k = (n, n); full = cv2.boxFilter(m.astype(np.float32), -1, k, anchor=(0, 0), borderType=cv2.BORDER_CONSTANT) > .999; mu = cv2.boxFilter(f, -1, k, anchor=(0, 0)); sd = np.sqrt(np.maximum(cv2.boxFilter(f * f, -1, k, anchor=(0, 0)) - mu * mu, 0)); sd[~full] = 0; sd[h - n + 1:] = 0; sd[:, w - n + 1:] = 0; o = []
    while len(o) < SPOTS:
        y, x = np.unravel_index(np.argmax(sd), sd.shape)
        if sd[y, x] < 5: break
        o.append(g[y:y + n, x:x + n]); sd[max(0, y - n // 2):y + n // 2 + 1, max(0, x - n // 2):x + n // 2 + 1] = 0
    return o
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('rig'); ap.add_argument('--base', required=True); ap.add_argument('--share', default=SHARE); ap.add_argument('--limit', type=float, default=70); a = ap.parse_args(); cv2.setNumThreads(2)
    for f in (a.rig, a.base):
        if not os.path.exists(f): print('not found:', f); return 2
    new, old = pictures(a.rig), pictures(a.base)
    if not new or not old: print('no pictures found beside the rig'); return 2
    share = [s for s in a.share.lower().split(',') if s]; is_shared = lambda f, slots: any(w == s or w == s + 's' or (len(s) > 3 and w.startswith(s)) for s in share for x in [f, *slots] for w in re.split('[^a-z]+', x.lower()))      # whole words: 'near' is not an ear
    B = [load(p)[0] for f, (p, sl) in old.items() if not is_shared(f, sl)]; bad, seen, judged = [], 0, 0
    for f, (p, sl) in sorted(new.items()):
        if is_shared(f, sl): seen += 1; continue
        S = spots(*load(p))
        if len(S) < 4: print(f'look    {f}: too plain or small to judge, compare by eye'); continue
        judged += 1; hit = 0
        for s in S:
            hit += any(g.shape[0] >= PATCH and g.shape[1] >= PATCH and cv2.matchTemplate(g, q, cv2.TM_CCOEFF_NORMED).max() >= SAME for q in (s, s[:, ::-1].copy()) for g in B)
        r = 100 * hit / len(S); print(f'{"REUSED" if r > a.limit else "new   "}  {f} ({", ".join(sorted(sl))}): {r:.0f}% of the paint is in the standing rig')
        if r > a.limit: bad.append(f)
    print(f'{seen} head, hair, hand or prop pictures left out')
    if bad: print(f'FAIL: {len(bad)} pieces are the standing pictures again. Paint them for this move (references/parts.md, "A part set for every move"); do not tune bones instead.'); return 1
    if not judged: print('nothing could be judged: look yourself'); return 2
    print('PASS: this move has its own paint. Now look at it.'); return 0
if __name__ == '__main__': sys.exit(main())
