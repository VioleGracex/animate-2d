#!/usr/bin/env python3
"""One command for a 2D character's standing rig and idle, from an approved picture to a finished Spine 3.8 file. Do the steps in this order; each one checks itself and says what comes next.

  python stand.py init    CHAR --still picture.jpg --key green --who girl --mood calm     new folder with character.json
  python stand.py prompts CHAR          exact painter prompts, one per piece -> CHAR/prompts.md (paint, save as CHAR/paintings/<piece>.jpg)
  python stand.py layers  CHAR          cuts the paintings out and lays them on the still -> CHAR/layers/, layers.png
  python stand.py guess   CHAR          joints, hair locks and cloth settings from the pieces themselves -> character.json (keeps what is already there; --again replaces)
  python stand.py joints  CHAR          picture with a pixel grid and the skeleton -> joints.png, says which joint is off
  python stand.py build   CHAR 1        rig_v1/ with the clip Idle
  python stand.py check   CHAR 1        all checks in one list + close-ups with the questions to answer -> check_v1/
  python stand.py preview CHAR 1        full-colour moving picture for the person -> preview_v1.webp

CHAR = the character's folder. Exit code 0 = go on, 1 = something must be fixed first (it says what). Every setting: references/standing_idle.md
Needs numpy, scipy, opencv-python, Pillow and the perfect-cutout skill."""
import argparse, functools, glob, json, os, re, shutil, subprocess, sys
os.environ.setdefault('OMP_NUM_THREADS', '1'); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2; from PIL import Image, ImageDraw, ImageFont; from scipy import ndimage as nd
import stand_lib as R

ORDER = ('coatback', 'back', 'arms', 'legs', 'body', 'apron', 'tie', 'jacket', 'coat', 'bow', 'tails', 'face', 'hair', 'goggles')      # back to front; arms are sorted before or behind the jacket by the builder
NEED = ('arms', 'legs', 'body', 'face', 'hair'); FACES = ('blink', 'mouth', 'half'); HIDDEN = ('back', 'coatback', 'blink', 'face', 'tie', 'coat', 'mouth', 'half')      # HIDDEN: too little of it shows in the still to search its place by
MOODS = dict(      # one loop, sizes in pixels and degrees for a figure of about 1000 px; all from approved or tested idles
    calm=dict(D=3.0, hx=2.6, hy=1.1, beats=1, tor=.45, head=.9, follow=.9, br=1.1, arm=[1.4, 1., .8], blink=[1.9]), lively=dict(D=2.6, hx=5, hy=1.6, beats=1, tor=.4, head=1.4, follow=1.8, br=1., arm=[2.6, 2., 1.8], blink=[1.1]),
    sweet=dict(D=2.8, hx=4, hy=1.2, beats=1, tor=.35, head=.8, follow=.9, br=1., arm=[3., 2., 1.6], blink=[1.1]), heavy=dict(D=3.2, hx=3.2, hy=1.2, beats=1, tor=.35, head=.6, follow=.7, br=1.4, arm=[2.4, 1.4, 1.], blink=[2.1]),
    proud=dict(D=3.4, hx=2.6, hy=1., beats=1, tor=.3, head=.7, follow=.9, br=1., arm=[1.4, 1., .8], blink=[2.3]))
class Stop(SystemExit):
    def __init__(s, msg): print('STOP  ' + msg); super().__init__(1)
def load(c):
    f = f'{c}/character.json'
    if not os.path.exists(f): raise Stop(f'no {f}. Start with: stand.py init {c} --still <approved picture> --key green')
    try: return json.load(open(f, encoding='utf-8'))
    except json.JSONDecodeError as e: raise Stop(f'{f} is not valid JSON: {e}')
def dump(c, v):      # one line per setting, so it can be read and edited
    L = [f' {json.dumps(k)}: ' + (json.dumps(x, ensure_ascii=False) if not isinstance(x, dict) and not (isinstance(x, list) and x and isinstance(x[0], list)) else ('{\n' + ',\n'.join(f'  {json.dumps(a)}: {json.dumps(b, ensure_ascii=False)}' for a, b in x.items()) + '\n }') if isinstance(x, dict) else '[\n' + ',\n'.join('  ' + json.dumps(b, ensure_ascii=False) for b in x) + '\n ]') for k, x in v.items()]
    open(f'{c}/character.json', 'w', encoding='utf-8').write('{\n' + ',\n'.join(L) + '\n}\n')
def painting(c, n, must=True):      # newest one: hair.jpg < hair_v2.jpg < hair_v10.jpg
    f = [p for e in ('jpg', 'jpeg', 'png', 'webp') for p in glob.glob(f'{c}/paintings/{n}.{e}') + glob.glob(f'{c}/paintings/{n}_v*.{e}') if re.fullmatch(rf'{n}(_v\d+)?', os.path.basename(p).rsplit('.', 1)[0])]
    if not f and must: raise Stop(f'no painting {c}/paintings/{n}.jpg')
    return max(f, key=lambda p: int((re.search(r'_v(\d+)\.', p) or [0, 0])[1])) if f else None
def pieces(v): return [n for n in v.get('order', ORDER) if v['parts'].get(n)]
def arr(p): return np.asarray(Image.open(p).convert('RGBA')).astype(np.float32).copy()
def font(s):
    for f in ('arialbd.ttf', 'DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(f, s)
        except OSError: pass
    return ImageFont.load_default()

# ---------------------------------------------------------------- init, prompts
def init(a):
    c = a.char
    if os.path.exists(f'{c}/character.json'): raise Stop(f'{c}/character.json is already there')
    if not a.still or not os.path.exists(a.still): raise Stop('--still <approved picture> is needed')
    os.makedirs(f'{c}/paintings', exist_ok=True); shutil.copy(a.still, f'{c}/paintings/still' + os.path.splitext(a.still)[1].lower())
    v = dict(name=re.sub(r'\W+', '_', os.path.basename(os.path.abspath(c))).lower(), who=a.who, figure=a.figure, key=a.key, parts={n: '' for n in ORDER}, MOVE=MOODS[a.mood]); dump(c, v)
    print(f'wrote {c}/character.json\nNEXT  open the still large, then fill "parts": one plain sentence per piece this character HAS, "" for pieces it does not have. Example:\n   "tie": "his loose red TIE: the band at the collar, the knot and the blade down to its point"\n   face = only the hair colour, for example "white-grey"\n   body = torso with neck, shirt, belt, skirt; WITHOUT the jacket, tie or bow that are their own pieces\nReasons and more examples: references/parts.md. Then: stand.py prompts {c}')
FULL = 'Where something erased was covering it, the hidden part is painted complete with a clean closed dark outline.'
def prompt(v, n):
    K = {'green': 'pure green #00FF00', 'blue': 'pure blue #0000FF', 'magenta': 'pure magenta #FF00FF'}[v['key']]; BG = f'BACKGROUND: one perfectly flat {K} everywhere else, no shadow, no glow, no text. '; who = v['who']; kind = 'chibi ' if v.get('figure', 'chibi') == 'chibi' else ''; d = v['parts'].get(n, ''); on = lambda q: bool(v['parts'].get(q))
    if n == 'blink': return 'face', BG + 'Edit the picture: exactly the same head, same place, same size, same lines, same colours. Only one thing changes: both eyes are softly closed, each a simple dark curved lash line at the height where the lower half of the eye was, with clean skin above it. Brows, nose, mouth, ears, forehead, hair cap and outline stay exactly as they are. ' + BG
    if n in ('mouth', 'half'):
        m = 'The new mouth is CLOSED and very small: narrower than one of the eyes, two short thin dark brown strokes that are darkest at the two corners and fade out toward the middle, where the line is almost gone, with a tiny soft shadow under the lower lip. The mouth is FLAT: almost a straight level line, the corners at most a hair higher than the middle. Never a U shape, never a banana or half-moon curve. ' if n == 'mouth' else 'The new mouth is a very small, slightly open friendly mouth, as in the middle of a word: narrower than one of the eyes, a little soft rounded opening, thin dark brown outline that is strongest at the upper lip and corners, soft warm red inside, no teeth. '
        return 'face', BG + f'Edit the picture, the bald head of a {kind}{who}. Change ONLY the mouth: the old open mouth is gone, clean soft skin is in its place. ' + m + 'It sits in the middle under the nose, a little nearer to the nose than to the chin. No long unbroken curve, no wide smile, no thick line, no teeth. Everything else stays exactly the same: same head, same place, same size, eyes open, brows, nose, ears, cheeks, chin, hair cap, outline, colours and painting style. ' + BG
    names = dict(jacket='jacket', coat='coat', tie='tie', bow='bow', apron='apron', goggles='goggles', tails='tied-up tails'); off = [w for q, w in names.items() if on(q)]; no = (', without the ' + ', the '.join(q for q in off if q not in ('goggles', 'tied-up tails'))) if set(off) - {'goggles', 'tied-up tails'} else ''
    T = dict(
        face=(f'the HEAD WITHOUT the loose hair: the whole face with brows, eyes, nose and mouth, the ear, the complete bare forehead and temples, and a smooth round skull covered by a flat, plain, very short {d} hair-coloured base like a close-fitting cap with a clean outline', 'No fringe, no strands, no locks, no ribbons: forehead, both temples and both cheeks are fully visible and painted complete. Eyes, brows, nose and mouth stay exactly as they are. No neck, no collar, no body: chin and jaw end in one clean closed outline.'),
        hair=(d + ', as one hairpiece like a wig without a face', ('No tied-up tails: there the side of the crown is closed and smooth. ' if on('tails') else '') + ('No goggles: where they were, the hair is painted complete. ' if on('goggles') else '') + 'No hair behind the neck. No face, no eyes, no ear, no skin: flat background shows where the face was. Every lock is whole and has a finished pointed tip and a closed outline.'),
        back=(d + ', one closed flat curtain with pointed tips, a little darker because it lies in shade, painted complete also where head, neck and collar covered it', 'No fringe, no crown, no face, no body.'),
        body=(d + no + '; what those covered is painted complete, with a plain front', 'WITHOUT ANY ARMS and without sleeves: where the arms were, both sides are painted complete with a plain, smooth, round closed shoulder, no armhole. The neck goes on up a little to where the chin was and ends in a round top. No head, no hair, no legs.'),
        arms=('both ARMS, separate from each other: on the viewer\'s left and on the viewer\'s right the complete arm from the shoulder down to the hand with its five fingers: ' + d, 'Each arm ends at the top in a smooth, round, closed shoulder with a dark outline, with no hole and no body attached. Both arms stay as small as they are in the picture, at the same height and the same distance from each other, not enlarged and not spread apart; between them is only flat background. No torso, no collar, no straps, no head, no legs.'),
        legs=(d + ', with both legs and both shoes, one complete pair, with a plain straight upper edge at the waist', 'Both legs are complete up to the waist, also the part that clothes covered. No belt, no upper body, no arms.'),
        coatback=(d + ': the INSIDE BACK, one flat, plain, dark piece of cloth that hangs behind body and legs, a little narrower than the coat', 'No front halves, no sleeves, no body, no legs.'))
    for q in ('jacket', 'coat'): T[q] = (d + ', as an empty shell without sleeves: both front halves with everything on them', 'Both front edges stay open at exactly the same place and in the gap between them is flat background, no shirt, no tie, no neck. Where the sleeves were, it is painted complete with a plain, smooth, round closed shoulder on both sides, no armhole. Only the front is seen, no inner back.')
    o, x = T.get(n, (d, 'Nothing else: no head, no hair, no body, no arms, no legs, no other clothes.'))
    return 'still', BG + f'Edit the picture: this is one LAYER for a 2D puppet of the same {kind}{who}. The new picture shows ONLY {o}. Everything else is erased to the flat background colour. What stays keeps EXACTLY its place in the frame, size, angle, pose, line thickness, colours and shading of the picture, as if traced: do not move, scale, centre, straighten or redesign it, same canvas and framing. {FULL} {x} ' + BG
def prompts(a):
    v = load(a.char); lack = [n for n in NEED if not v['parts'].get(n)]
    if lack: raise Stop(f'"parts" in character.json has no text yet for {", ".join(lack)}: every character needs them')
    odd = [n for n in v['parts'] if v['parts'][n] and n not in ORDER and n not in v.get('extras', {})]
    if odd: raise Stop(f'unknown piece {odd}: name it in "extras" too, for example "extras": {{"{odd[0]}": {{"bone": "torso"}}}}, and give "order" (see references/standing_idle.md)')
    todo = pieces(v) + ['blink', 'mouth', 'half']; o = [f'# Painter prompts for {v["name"]}\n\nOne picture per prompt, portrait format like the still, one reference picture, nothing else attached. Paint `face` first: blink and mouths are edits of it.\nSave each as `paintings/<piece>.jpg`, a better one later as `<piece>_v2.jpg`. The original files, never screenshots or previews.\n']
    for n in sorted(todo, key=lambda n: n != 'face'): r, p = prompt(v, n); have = painting(a.char, n, False); o.append(f'## {n}{"  (have it: " + os.path.basename(have) + ")" if have else ""}\nReference: `paintings/{r}.*`\n\n```\n{p.strip()}\n```\n')
    open(f'{a.char}/prompts.md', 'w', encoding='utf-8').write('\n'.join(o)); left = [n for n in todo if not painting(a.char, n, False)]
    print(f'wrote {a.char}/prompts.md, {len(todo)} pieces: {", ".join(todo)}\nstill to paint: {", ".join(left) or "nothing"}\n(pieces that exist already: copy them to {a.char}/paintings/<piece>.jpg. mouth and half are optional, but without them the drawn mouth stays as it is)\nNEXT  paint them, look at each one for the faults in references/standing_idle.md (step 3), then: stand.py layers {a.char}')

# ---------------------------------------------------------------- layers
def cutter():
    for p in [os.environ.get('PERFECT_CUTOUT', ''), f'{HERE}/../../perfect-cutout/scripts/cut.py'] + [os.path.expanduser(f'~/{d}/skills/perfect-cutout/scripts/cut.py') for d in ('.agents', '.claude', '.codex', '.gemini', '.cursor', '.copilot')]:  # the copy next to this skill first, then the usual skill folders of the different agents
        if p and os.path.exists(p): return p
    raise Stop('the perfect-cutout skill is missing: put its folder next to animate-2d (or set PERFECT_CUTOUT to its scripts/cut.py)')
def cut(c, n, paint_keep=False):
    f = painting(c, n); q = f'{c}/cut/{n}.png'; os.makedirs(f'{c}/cut', exist_ok=True); st = f'{q}.from'; mark = f'{os.path.basename(f)} {int(os.path.getmtime(f))}'
    if not (os.path.exists(q) and os.path.exists(st) and open(st).read() == mark):
        p = subprocess.run([sys.executable, cutter(), f, q] + (['--paint', 'keep'] if paint_keep else []), capture_output=True, text=True, encoding='utf-8', errors='replace')
        if p.returncode == 2 or not os.path.exists(q): raise RuntimeError(f'{n}: cannot be cut: {(p.stdout + p.stderr)[-300:]}')
        R.dots(R.dashes(R.crumbs(Image.open(q).convert('RGBA'), Image.open(f)))).save(q); open(st, 'w').write(mark)
    return arr(q)
def layer(x):
    c, n, v = x
    try: q = cut(c, n)
    except RuntimeError as e: return n, 'FAIL', str(e)
    r = arr(f'{c}/layers/still.png'); H, W = r.shape[:2]; R.W, R.H = W, H; k, x, y = W / q.shape[1], 0., 0.; w = R.warp(q, k, x, y, W, H); z = (w[..., 3] > 200) & (r[..., 3] > 200); under = n == 'body' and any(v['parts'].get(q) for q in ('jacket', 'coat')); fixed = n in HIDDEN or under or n in v.get('pinned', ())
    if not fixed and z.any() and (np.abs(w - r)[..., :3].mean(2) < 22)[z].mean() < .72: _, k, x, y = R.fit(q.astype(np.uint8), r.astype(np.uint8), (k, 0., 0.)); w = R.warp(q, k, x, y, W, H)
    m = (w[..., 3] > 250) & (r[..., 3] > 250) & (np.abs(w - r)[..., :3].mean(2) < 24); d = (w - r)[m][:, :3].mean(0) if m.sum() > 500 else np.zeros(3); w[..., :3] = np.clip(w[..., :3] - d, 0, 255); R.unkey(w, v['key']); w[..., 3][w[..., 3] < 8] = 0
    s = w[..., 3] > 200; z = s & (r[..., 3] > 200); ok = 100 * (np.abs(w - r)[..., :3].mean(2) < 22)[z].mean() if z.any() else 0; out = 100 * (s & (r[..., 3] < 60)).sum() / max(1, s.sum()); Image.fromarray(w.clip(0, 255).astype(np.uint8)).save(f'{c}/layers/{n}.png')
    want = 0 if n in ('back', 'coatback') else 15 if under else 25 if fixed else 45; bad = []
    if not s.any(): return n, 'FAIL', 'empty after the cut'
    if ok < want: bad.append(f'only {ok:.0f}% of it looks like the still: the painter moved, resized or redesigned it')
    if out > (12 if n in ('back', 'coatback', 'body', 'tie') else 8): bad.append(f'{out:.0f}% of it sticks out past the figure')
    if n == 'arms' and len(R.parts(w)) != 2: bad.append(f'{len(R.parts(w))} separate arms found, 2 needed: they touch, or one is missing')
    if abs(k * q.shape[1] / W - 1) > .06: bad.append(f'had to be resized by {100 * (k * q.shape[1] / W - 1):+.0f}%')
    return n, 'LOOK' if bad else 'ok', '; '.join(bad) or f'same as the still on {ok:.0f}% of what shows, {out:.1f}% outside it, moved {x:.0f},{y:.0f}'
def layers(a):
    from multiprocessing import Pool
    c = a.char; v = load(c); os.makedirs(f'{c}/layers', exist_ok=True)
    try: s = cut(c, 'still')
    except RuntimeError as e: raise Stop(str(e))
    R.unkey(s, v['key']); y, x = np.where(s[..., 3] > 128); H0 = y.max() - y.min(); k = 1 if 850 <= H0 <= 1250 else 1000 / H0
    if k > 1.4: raise Stop(f'the figure in the still is only {H0} px tall. Make a clean larger redraw of it first (1000 px or more)')
    if k != 1: s = R.warp(s, k, 0, 0, round(s.shape[1] * k), round(s.shape[0] * k)); print(f'still resized x{k:.2f}: figure 1000 px tall')
    if y.min() < 4 or y.max() > s.shape[0] / k - 5 or x.min() < 4 or x.max() > s.shape[1] / k - 5: print('LOOK  the figure touches the picture edge: something may be cut off')
    Image.fromarray(s.clip(0, 255).astype(np.uint8)).save(f'{c}/layers/still.png'); want = pieces(v) + ['blink'] + [q for q in ('mouth', 'half') if painting(c, q, False)]; miss = [n for n in want if not painting(c, n, False)]
    if miss: raise Stop(f'not painted yet: {", ".join(miss)} (stand.py prompts {c})')
    if a.only: want = [n for n in want if n in a.only]
    with Pool(4) as p: res = p.map(layer, [(c, n, v) for n in want], chunksize=1)
    for n, r, t in res: print(f'{r:4}  {n}: {t}')
    H, W = s.shape[:2]; names = [n for n in pieces(v) + ['blink', 'mouth', 'half'] if os.path.exists(f'{c}/layers/{n}.png')]; g = 300; gh = round(g * H / W); T = [(n, [n]) for n in names] + [('ALL TOGETHER', pieces(v)), ('THE STILL', ['still'])]; cols = 5; o = Image.new('RGB', (cols * g, -(-len(T) // cols) * (gh + 26)), (32, 36, 44)); dr = ImageDraw.Draw(o)
    for i, (t, L) in enumerate(T):
        q = Image.new('RGBA', (W, H), (110, 122, 138, 255)); [q.alpha_composite(Image.open(f'{c}/layers/{n}.png').convert('RGBA')) for n in L if os.path.exists(f'{c}/layers/{n}.png')]; X, Y = i % cols * g, i // cols * (gh + 26); o.paste(q.resize((g, gh), Image.LANCZOS).convert('RGB'), (X, Y + 26)); dr.text((X + 6, Y + 3), t, font=font(17), fill=(240, 240, 240))
    o.save(f'{c}/layers.png'); bad = [n for n, r, _ in res if r != 'ok']; print(f'NEXT  open {c}/layers.png. ALL TOGETHER must look like THE STILL. ' + (f'Look hard at {", ".join(bad)}: a piece the painter got wrong is painted again, never repaired by hand. ' if bad else '') + f'Then: stand.py guess {c}'); return 1 if any(r == 'FAIL' for _, r, _ in res) else 0

# ---------------------------------------------------------------- guess, joints
def mid(al, y, near=None):      # middle and width of the limb in one row
    x = np.where(al[int(np.clip(y, 0, len(al) - 1))] > 128)[0]
    if not len(x): return None
    run = np.split(x, np.where(np.diff(x) > 3)[0] + 1); r = max(run, key=len) if near is None else min(run, key=lambda q: 0 if q[0] <= near <= q[-1] else min(abs(q[0] - near), abs(q[-1] - near))); return float(r.mean()), len(r)
def rows(al): y = np.where((al > 128).sum(1) > 2)[0]; return int(y[0]), int(y[-1])
def raw_like(c, n, shape): r = Image.open(painting(c, n)).convert('RGB'); r = np.asarray(r.resize((shape[1], round(r.height * shape[1] / r.width)), Image.LANCZOS), np.float32)[:shape[0]]; o = np.zeros((*shape[:2], 3), np.float32); o[:len(r)] = r; return o
CHIBI, ADULT = dict(waist=.37, hip=.49, socket=.53, knee=.72, ankle=.90), dict(waist=.26, hip=.42, socket=.45, knee=.685, ankle=.945)      # height between chin (0) and ground (1): measured on six chibis of 3 heads; a normally built grown-up of 7.5 heads
def shares(face, gy):      # how many heads tall is the figure, and where its joints lie: slides from chibi to grown-up
    f0, f1 = rows(face); heads = (gy - f0) / max(1, f1 - f0); k = min(1, max(0, (heads - 3.1) / 4.4)); return heads, {j: CHIBI[j] + k * (ADULT[j] - CHIBI[j]) for j in CHIBI}
def guess(a):      # shares measured on six finished heroes: they differ by only a few percent
    c = a.char; v = load(c); P0 = v.get('P', {}); A = lambda n: arr(f'{c}/layers/{n}.png'); have = pieces(v)
    try: arms = R.parts(A('arms')); legs, face, body, hair, st = (A(n)[..., 3] for n in ('legs', 'face', 'body', 'hair', 'still'))
    except FileNotFoundError: raise Stop(f'no layers yet: stand.py layers {c}')
    if len(arms) != 2: raise Stop('the arms painting must show two separate arms')
    P = {}
    for s, q in zip('lr', arms):
        q = q[..., 3]; y0, y1 = rows(q)
        for j, f in (('sh', .12), ('el', .45), ('wr', .72)): y = y0 + f * (y1 - y0); m, wd = mid(q, y); P[f'{j}_{s}'] = [round(m + ((-.18 if s == 'l' else .05) * wd if j == 'sh' else 0)), round(y)]
    chin = rows(face)[1]; gy = rows(legs)[1] - 4; T = gy - chin; heads, F = shares(face, gy); print(f'ok    {heads:.1f} heads tall'); y = chin + (F['ankle'] - .05) * T; x = np.where(legs[int(y)] > 128)[0]; g = np.split(x, np.where(np.diff(x) > 3)[0] + 1); g = sorted(sorted(g, key=len)[-2:], key=lambda q: q[0])
    if len(g) < 2: raise Stop('the legs touch each other at shin height: give "P" by hand (hip_l, knee_l, ankle_l, ...)')
    for s, q in zip('lr', g):
        for j, f in (('ankle', F['ankle']), ('knee', F['knee'])): yy = chin + f * T; m, wd = mid(legs, yy, q.mean()); P[f'{j}_{s}'] = [round(m), round(yy)]
        if heads > 4.5:      # a normally built foot is long and the feet stand at different depths: measure from this foot's own sole, and take the middle of the leg above the shoe, not of the shoe
            cut = round(sum(z.mean() for z in g) / 2); own = legs.copy(); own[:, cut:] = 0 if s == 'l' else own[:, cut:]; own[:, :cut] = 0 if s == 'r' else own[:, :cut]; yy = rows(own)[1] - 4 - (1 - F['ankle']) * T; P[f'ankle_{s}'] = [round(mid(legs, yy - .06 * T, q.mean())[0]), round(yy)]
    kl, kr = P['knee_l'][0], P['knee_r'][0]; cx = mid(body, chin + (F['waist'] - .07) * T)[0]; half = (kr - kl) / 2 * .85
    for s, d in (('l', -1), ('r', 1)): P['hip_' + s] = [round(cx + d * half), round(chin + F['socket'] * T)]
    for s in 'lr': h, k, q = (P[f'{j}_{s}'] for j in ('hip', 'knee', 'ankle')); k[0] = round(h[0] + (q[0] - h[0]) * (k[1] - h[1]) / (q[1] - h[1]) - 7)      # knee a little to the toe side of the line hip to ankle, or it folds backwards
    P['hip'] = [round(cx), round(chin + F['hip'] * T)]; P['waist'] = [round(cx), round(chin + F['waist'] * T)]; P['neck'] = [round(mid(face, chin - .03 * T)[0]), chin]; P = {k: P[k] for k in ('hip', 'waist', 'neck', 'hip_l', 'knee_l', 'ankle_l', 'hip_r', 'knee_r', 'ankle_r', 'sh_l', 'el_l', 'wr_l', 'sh_r', 'el_r', 'wr_r')}
    sh = (P['sh_l'][1] + P['sh_r'][1]) / 2; wa = P['waist'][1]; sp = wa - sh; hy = P['hip_l'][1]; I = lambda *q: [round(float(x)) for x in q]
    N = dict(P=P, gy=gy, order=have, chest=I(sh - .14 * sp, sh + .26 * sp, sh + .57 * sp, sh + .87 * sp), seat=I(hy - 10, hy + 70), crotch=[round((P['hip_l'][0] + P['hip_r'][0]) / 2), hy, round(((P['ankle_l'][0] + P['ankle_r'][0]) - (P['hip_l'][0] + P['hip_r'][0])) / 2 / (P['ankle_l'][1] - hy), 3)]); bb = rows(body)[1]
    if bb > wa + 90: N['skirt'] = I(wa + 15, bb)
    h0, h1 = rows(hair); xs = np.where((hair > 128).any(0))[0]; fx0, fx1 = np.where((face > 128).any(0))[0][[0, -1]]; fw = fx1 - fx0; low = np.array([(np.where(hair[:, x] > 128)[0].max() if (hair[:, x] > 128).any() else 0) for x in range(hair.shape[1])]); K = []
    for n, x0, x1, lag, amp, sd in (('fl', xs[0], fx0 + .2 * fw, .12, 1.1, .5), ('fm', fx0 + .3 * fw, fx0 + .62 * fw, .09, .8, .2), ('fr', fx0 + .74 * fw, xs[-1], .14, 1.1, -.4)):      # side lock, fringe, side lock: the lowest tip of each zone
        z = low[round(x0):round(x1)]; tip = int(z.max())
        if tip > h0 + .3 * (h1 - h0): L = max(60, min(130, .45 * (tip - h0))); K.append([n, 'head', I((x0 + x1) / 2, tip - L - 10), I(x0 - 6, x1, 10, tip - L, tip), [-1, sd, lag, amp]])
    N['hair'] = K
    def chain(n, bones, parent, k, amp):      # a hanging piece: bones one below the other, each swings more and later than the one above
        al = A(n)[..., 3]; y0, y1 = rows(al); X = np.where((al > 128).any(0))[0]; q = []; ys = np.linspace(y0 + k * (y1 - y0), y1, bones + 1)
        for i in range(bones): m = mid(al, ys[i]) or (float(X.mean()), 0); q.append([f'{n[:2]}{i + 1}', q[-1][0] if q else parent, I(m[0], ys[i]), I(X[0] - 20, X[-1] + 20, 5, ys[i] + 5, ys[i + 1] - 5), [-1, .2, round(.12 + .12 * i, 2), round(amp * (1 + .3 * i), 1)]])
        return q
    for n, b, p, k, am in (('back', 1, 'head', .5, .7), ('tie', 3, 'torso', .3, 1.1), ('bow', 2, 'torso', .35, 1.4), ('apron', 1, 'hip', .3, .9), ('coatback', 1, 'hip', .45, .8)):
        if n in have: N[n] = chain(n, b, p, k, am)
    if 'tails' in have:
        N['tails'] = []
        for i, q in enumerate(R.parts(A('tails'))[:2]):
            al = q[..., 3]; y0, y1 = rows(al); X = np.where((al > 128).any(0))[0]; inner = i == 0; ys = np.linspace(y0 + .12 * (y1 - y0), y1, 4); pr = 'head'
            for j in range(3): n = f't{"lr"[i]}{j + 1}'; m = mid(al, ys[j]); px = m[0] if j else (X[-1] - .15 * len(X) if inner else X[0] + .15 * len(X)); N['tails'].append([n, pr, I(px, ys[j]), I(X[0] - 10, X[-1] + 10, 5, ys[j], ys[j + 1] - 10), [-1, .8 if inner else -.8, round(.12 + .12 * j + .03 * i, 2), 1.8 + .4 * j]]); pr = n
    for n in ('jacket', 'coat'):
        if n in have:
            al = A(n)[..., 3]; yy = int(sh + .5 * sp); x = np.where(al[yy] > 128)[0]; gp = np.diff(x); i = int(gp.argmax()) if len(gp) else 0; jb = rows(al)[1]
            if len(gp) and gp[i] > 20: N['opening'] = I(x[i], x[i + 1], 40, sh + 25, sh + .7 * sp); N['hem'] = I(max(sh + .75 * sp, jb - 250), jb)
            else: print(f'LOOK  {n}: no open gap found at chest height. A closed top belongs to "body"'); N['opening'] = I(x[0] + 40, x[-1] - 40, 40, sh + 25, sh + .7 * sp); N['hem'] = I(jb - 100, jb)
            J = A(n); yt = min(jb, wa + 80); far = lambda y: (lambda q: ((body[y] > 200) & (st[y] > 200) & ((np.arange(len(q)) < np.where(q)[0][0] - 4) | (np.arange(len(q)) > np.where(q)[0][-1] + 4))).sum() if q.any() else 0)(J[y, :, 3] > 200); show = [y for y in range(round(wa) - 20, round(yt)) if far(y) > 6]; N['tuck'] = [n] + I(sh - 38, min([yt] + show))      # a skirt or shirt that shows beside the jacket in the still stays
            dark = np.median(J[..., :3].min(2)[J[..., 3] > 250]) < 80; nb = mid(body, rows(body)[0] + 12)[0]
            if dark:      # a dark jacket is painted closed behind the neck: the still's light collar and neck lie over it
                N['collar'] = [n, [I(nb - 80, chin - 30), I(nb + 75, chin - 45), I(nb + 75, chin + 53), I(nb - 80, chin + 53)]]; N['erase'] = [[n, [I(nb - 46, chin - 60), I(nb + 50, chin - 60), I(nb + 50, chin - 20), I(nb + 44, chin + 20), I(nb - 40, chin + 20)]]]
            if n == 'coat': N['hood'] = chin - 30
    if 'tie' in have: N['knot'] = round(chin + .09 * T)
    F = raw_like(c, 'face', face.shape); ki = dict(green=1, blue=2, magenta=0)[v['key']]; inside = nd.distance_transform_edt(nd.binary_fill_holes(nd.binary_closing(face > 200, iterations=3))) > 12
    lost = nd.binary_opening((F[..., ki] - A('face')[..., ki] > 14) & inside, iterations=1).sum()
    if lost > 60: N['raw'] = ['face', 'blink']; print(f'LOOK  the eyes (or something in the face) have the background colour ({v["key"]}): their paint is taken from the uncut painting. Compare them closely')
    peek = [n for n in ('back', 'body') if n in have and ((A(n)[..., 3] > 200) & (st < 60)).sum() > 150]
    if peek: N['inside'] = peek      # painted a little too big: never past the still's outline
    sk = np.median(A('face')[..., :3][(face > 250) & (A('face')[..., 0] > A('face')[..., 2] + 25) & (A('face')[..., :3].min(2) > 90)], 0) if (face > 250).any() else None; S_ = A('still')
    top = [np.median(S_[y - 6:y + 7, x - 6:x + 7, :3].reshape(-1, 3), 0) for x, y in (map(round, P['sh_' + s]) for s in 'lr')]; N['bare'] = bool(all(np.abs(t - sk).max() < 24 for t in top))      # naked shoulders: no sleeve line may stay on the skin
    N['specks'] = True      # small creases and dots only the repainted piece has
    N['scalp'] = True      # bare head skin the painter got wrong is taken from the still
    N['sleeve'] = True      # where the arm lies behind the cloth, the still decides who draws the shoulder
    if v['key'] == 'blue':
        warm = [n for n in ('hair', 'back', 'goggles', 'tails') if n in have and (lambda z: np.median(z[..., 2][z[..., 3] > 250]) < .72 * np.median(z[..., 1][z[..., 3] > 250]))(A(n))]
        if warm: N['noblue'] = warm; N['shade'] = [122, 66, 52]
    kept = [k for k in N if k in v and not a.again]; v.update({k: x for k, x in N.items() if k not in kept}); dump(c, v); print(f'guessed: {", ".join(k for k in N if k not in kept)}' + (f'\nkept as they were: {", ".join(kept)} (--again replaces them)' if kept else '')); a.quiet = True; return joints(a)
def joint_faults(c, v):
    P = v['P']; A = lambda n: arr(f'{c}/layers/{n}.png')[..., 3]; arms = R.parts(arr(f'{c}/layers/arms.png')); legs, face = A('legs'), A('face'); chin = rows(face)[1]; T = v['gy'] - chin; bad = []; heads, F = shares(face, v['gy'])
    def on(j, al, lo, hi):
        x, y = P[j]; m = mid(al, y, x)
        if m is None or abs(x - m[0]) > m[1] / 2 + 3: bad.append(f'{j} [{x}, {y}] is not on its limb' + (f': the limb is at x {m[0]:.0f} in that row' if m else '')); return
        if abs(x - m[0]) > hi * m[1]: bad.append(f'{j} [{x}, {y}] lies near the edge of its limb: the middle is x {m[0]:.0f}')
    for s, q in zip('lr', arms):
        for j, h in (('sh', .45), ('el', .38), ('wr', .3)): on(f'{j}_{s}', q[..., 3], 0, h)
        for j in ('knee', 'ankle'): on(f'{j}_{s}', legs, 0, .3)
        y = [P[f'{j}_{s}'][1] for j in ('sh', 'el', 'wr')]; z = [P[f'{j}_{s}'][1] for j in ('hip', 'knee', 'ankle')]
        if not y[0] < y[1] < y[2]: bad.append(f'arm {s}: shoulder, elbow, wrist must go from top to bottom (hand on hip or raised? then this tool does not fit, see references/standing_idle.md)')
        if not z[0] < z[1] < z[2]: bad.append(f'leg {s}: hip, knee, ankle must go from top to bottom')
        h, k, q = (P[f'{j}_{s}'] for j in ('hip', 'knee', 'ankle')); toe = h[0] + (q[0] - h[0]) * (k[1] - h[1]) / max(1, q[1] - h[1]) - k[0]
        if not 3 <= toe <= 16: bad.append(f'knee_{s}: must lie 4 to 11 px LEFT (toe side) of the line from hip to ankle, now {toe:.0f}: x about {k[0] + toe - 7:.0f}. Otherwise it folds backwards or is bent all the time')
        for j, f in (('knee', F['knee']), ('ankle', F['ankle']), ('hip', F['socket'])):
            g = (P[f'{j}_{s}'][1] - chin) / T
            if abs(g - f) > .06: bad.append(f'{j}_{s} sits at {100 * g:.0f}% between chin and ground, {100 * f:.0f}% is usual for a figure of {heads:.1f} heads: look again')
    if abs(P['neck'][1] - chin) > .06 * T: bad.append(f'neck should be at the chin, y {chin}')
    return bad
def joints(a):
    c = a.char; v = load(c)
    if 'P' not in v: raise Stop(f'no joints yet: stand.py guess {c}')
    s = Image.open(f'{c}/layers/still.png').convert('RGBA'); b = Image.new('RGBA', s.size, (110, 122, 138, 255)); b.alpha_composite(s); b = Image.blend(b.convert('RGB'), Image.new('RGB', s.size, (255, 255, 255)), .35); k = 1.6; W, H = s.size; b = b.resize((round(W * k), round(H * k)), Image.LANCZOS); d = ImageDraw.Draw(b); f, g = font(15), font(19)
    for x in range(0, W, 50): d.line([x * k, 0, x * k, H * k], fill=(150, 160, 175) if x % 100 else (70, 80, 100), width=1); x % 100 or d.text((x * k + 2, 2), str(x), font=f, fill=(20, 30, 60))
    for y in range(0, H, 50): d.line([0, y * k, W * k, y * k], fill=(150, 160, 175) if y % 100 else (70, 80, 100), width=1); y % 100 or d.text((2, y * k + 1), str(y), font=f, fill=(20, 30, 60))
    P = {n: (x * k, y * k) for n, (x, y) in v['P'].items()}; line = lambda q, col: d.line([P[n] for n in q], fill=col, width=5); line(['hip', 'waist', 'neck'], (200, 40, 40))
    for s_ in 'lr': line([f'{j}_{s_}' for j in ('sh', 'el', 'wr')], (20, 90, 220)); line(['hip'] + [f'{j}_{s_}' for j in ('hip', 'knee', 'ankle')], (10, 140, 60))
    d.line([0, v['gy'] * k, W * k, v['gy'] * k], fill=(200, 40, 40), width=2)
    for n, (x, y) in P.items(): d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 255, 255), outline=(0, 0, 0), width=2); d.text((x + 10, y - 11), n, font=g, fill=(0, 0, 0), stroke_width=3, stroke_fill=(255, 255, 255))
    for grp in ('hair', 'tails', 'back', 'tie', 'bow', 'apron', 'goggles', 'coat', 'coatback', 'bodys') + tuple(v.get('extras', ())):
        for n, p, (jx, jy), (x0, x1, sf, y0, y1), m in v.get(grp, ()): d.rectangle([x0 * k, min(y0, y1) * k, x1 * k, max(y0, y1) * k], outline=(210, 60, 200), width=2); d.ellipse([jx * k - 5, jy * k - 5, jx * k + 5, jy * k + 5], fill=(210, 60, 200)); d.text((jx * k + 8, jy * k - 10), n, font=f, fill=(140, 0, 130), stroke_width=2, stroke_fill=(255, 255, 255))
    if 'opening' in v: [d.line([x * k, v['opening'][3] * k, x * k, v['hem'][1] * k], fill=(240, 130, 0), width=3) for x in v['opening'][:2]]
    b.save(f'{c}/joints.png'); bad = joint_faults(c, v)
    for q in bad: print('FAIL  ' + q)
    print(('NEXT  correct "P" in character.json, then: stand.py joints ' + c) if bad else f'ok    joints lie on their limbs\nNEXT  open {c}/joints.png: elbow and knee dots on the DRAWN bends, pink boxes round the loose hair and cloth (root line on top, tip below), orange lines on the open jacket edges. Correct the numbers in character.json by reading the grid. Then: stand.py build {c} 1'); return 1 if bad else 0

# ---------------------------------------------------------------- build, check, preview
def rig_path(a): v = load(a.char); return v, f'{a.char}/rig_v{a.version}/', f'{a.char}/rig_v{a.version}/{v["name"]}.json'
def build(a):
    import stand_build
    v, O, f = rig_path(a); bad = joint_faults(a.char, v)
    if bad and not a.force: [print('FAIL  ' + q) for q in bad]; raise Stop('joints are wrong; correct them, or --force when you have looked and are sure')
    if os.path.exists(f'{O}APPROVED.txt'): raise Stop(f'{O} is approved: use the next version number')
    r = stand_build.build(v, O, f'{a.char}/layers/', lambda n: painting(a.char, n)); o, k = r['outline'], 100 * r['colour']; g = 'FAIL' if o < .95 or k < 88 else 'LOOK' if o < .985 or k < 95 else 'ok'
    print(f'{g:4}  rest pose against the still: outline {o:.3f} (good .985, never under .95), colour {k:.1f}% (good 95)\nNEXT  ' + (f'open {O}rest.png beside the still and find the piece that is wrong; motion does not hide it' if g == 'FAIL' else f'stand.py check {a.char} {a.version}')); return int(g == 'FAIL')
@functools.lru_cache(2)
def rig(p): import spine_play; return spine_play.Rig(p)
def shot(x): p, t, size, o, k = x; return rig(p).draw('Idle', t, (), size, o, k, 1)
def on(im, bg=(110, 122, 138)): q = Image.new('RGBA', im.size, bg + (255,)); q.alpha_composite(im); return q.convert('RGB')
def check(a):
    from multiprocessing import Pool
    v, O, f = rig_path(a); c = a.char; out = f'{c}/check_v{a.version}/'; os.makedirs(out, exist_ok=True)
    if not os.path.exists(f): raise Stop(f'no {f}: stand.py build {c} {a.version}')
    d = json.load(open(f)); B = json.load(open(O + 'build.json')); D = d['animations']['Idle']['bones']['hip']['rotate'][-1]['time']; W, H = int(d['skeleton']['width']), int(d['skeleton']['height']); P = v['P']; org = (P['hip'][0], v['gy']); still = arr(f'{c}/layers/still.png'); fails = []
    if 'raw' in v: z = arr(f'{c}/layers/face.png')[..., 3]; z = nd.distance_transform_edt(nd.binary_fill_holes(nd.binary_closing(z > 200, iterations=3))) > 8; still[..., :3][z] = raw_like(c, 'still', still.shape)[z]; still[..., 3][z] = 255
    still = Image.fromarray(still.clip(0, 255).astype(np.uint8))
    say = lambda g, t: (print(f'{g:4}  {t}'), fails.append(t) if g == 'FAIL' else None)
    run = [subprocess.Popen([sys.executable, f'{HERE}/{s}.py', f, 'Idle'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace') for s in ('rig_check', 'rom')]; bl = v['MOVE']['blink'][0]; T = [0, D * .25, D * .5, D * .75, bl + .05]; n = 40
    with Pool(4) as p: big = p.map(shot, [(f, t, (W, H), org, 1.) for t in T], chunksize=1); small = p.map(shot, [(f, D * i / n, (W // 3, H // 3), (org[0] / 3, org[1] / 3), 1 / 3) for i in range(n)], chunksize=4)
    for r, s in zip(run, ('rig_check', 'rom')):
        t = r.communicate()[0]; open(f'{out}{s}.txt', 'w', encoding='utf-8').write(t); L = [l for l in t.splitlines() if re.match(r'(FAULT|FAIL|LOOK)', l)]; last = (t.strip().splitlines() or ['no answer'])[-1]; bad = r.returncode != 0 and s == 'rom' or any(re.match('FAULT|FAIL', l) for l in L) or 'Traceback' in t; say('FAIL' if bad else 'ok', f'{s}: {last}'); [print('      ' + l) for l in L[:8]]
    o, k = B['outline'], 100 * B['colour']; say('FAIL' if o < .95 or k < 88 else 'LOOK' if o < .985 or k < 95 else 'ok', f'rest pose: outline {o:.3f}, colour {k:.1f}%'); say('ok' if {'mouth', 'half'} <= set(B['mouths']) else 'LOOK', 'mouth: ' + ('closed, opens for a moment' if {'mouth', 'half'} <= set(B['mouths']) else 'only the drawn one. A mouth that stands open all the time looks wrong: paint "mouth" and "half"'))
    if v.get('soles', True):
        import ground_feet as G
        tall_, feet = G.ground(G.P.Rig(f), 'Idle', log=lambda *_: None); bad = [f'{n} {a:+.0f} units, {b:+.0f} degrees' for n, (a, b, _), _ in feet if abs(a) > .006 * tall_ or abs(b) > 3]; say('FAIL' if bad else 'ok', 'soles: ' + ('; '.join(bad) + ' off the floor: ground_feet.py' if bad else 'flat on the floor'))
    q = [np.asarray(x).astype(np.float32) for x in small]; E = [q_[..., 3] > 20 for q_ in q]; edge = any(e[0].any() or e[:, 0].any() or e[:, -1].any() for e in E); say('LOOK' if edge else 'ok', 'picture edge: ' + ('the figure touches it' if edge else 'free')); st = [np.abs(q[i] - q[i - 1]).mean() for i in range(1, n)]; seam = np.abs(q[0] - q[-1]).mean(); say('LOOK' if seam > 1.6 * max(st) else 'ok', f'loop: step at the seam {seam:.2f}, the others {min(st):.2f} to {max(st):.2f}')
    a0 = np.asarray(still).astype(np.float32); q0 = arr(O + 'rest.png'); both = (a0[..., 3] > 250) & (q0[..., 3] > 250); df = cv2.GaussianBlur(np.abs(a0 - q0)[..., :3].mean(2) * both, (0, 0), 2.); one = (a0[..., 3] > 128) != (q0[..., 3] > 128); one = nd.binary_opening(one, iterations=2); m = nd.binary_opening((df > 24) | one, iterations=1); lb, nn = nd.label(nd.binary_dilation(m, iterations=4)); sc = [(float((np.maximum(df, 60 * one) * (lb == i))[sl].sum()), sl) for i, sl in enumerate(nd.find_objects(lb), 1)] if nn else []; sc = [z for z in sorted(sc, key=lambda z: -z[0]) if z[0] > 6000][:5]; WORST = []
    for z, sl in sc: cy, cx = (sl[0].start + sl[0].stop) / 2, (sl[1].start + sl[1].stop) / 2; r = max(60, .75 * max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start)); WORST.append((f'DIFFERENCE {len(WORST) + 1} at x {cx:.0f}, y {cy:.0f}', (cx - r, cy - r * .7, cx + r, cy + r * .7), [('approved picture', still), ('rig at rest', Image.open(O + 'rest.png').convert('RGBA')), ('rig at 1/4', big[1])]))
    say('LOOK' if WORST else 'ok', f'{len(WORST)} places differ clearly from the approved picture' + (': ' + '; '.join(t for t, _, _ in WORST) + '. They are the first pictures to open: differences.png' if WORST else ''))
    x0, x1, y0, y1 = B['eyes']; hf = v.get('headfit'); hx, hy = (hf[3], hf[4]) if hf else (0, 0); mw = (x1 - x0) * .12; eye = (x0 - mw, y0 - .5 * (y1 - y0), x1 + mw, y1 + .25 * (y1 - y0)); chin = v['P']['neck']; near = lambda j, r: (P[j][0] - r, P[j][1] - r, P[j][0] + r, P[j][1] + r); S = 420
    R_ = WORST + [('1 eyes', eye, [('approved picture', still), ('rig, open', big[0]), ('rig, blinking', big[4])]), ('2 mouth and chin', (chin[0] - 130, chin[1] - 150, chin[0] + 130, chin[1] + 60), [('approved picture', still), ('rig', big[0]), ('half a loop later', big[2])])]
    R_ += [(f'{i} {t}', near(j, r), [('approved picture', still), ('rig at 1/4', big[1]), ('rig at 3/4', big[3])]) for i, t, j, r in ((3, 'shoulder left', 'sh_l', 85), (4, 'shoulder right', 'sh_r', 85), (5, 'hand left', 'wr_l', 85), (6, 'hand right', 'wr_r', 85), (7, 'knees', 'hip', 0), (8, 'feet', 'hip', 0)) if r] + [('7 waist and knees', (P['knee_l'][0] - 90, P['waist'][1] - 40, P['knee_r'][0] + 90, P['knee_l'][1] + 70), [('approved picture', still), ('rig at 1/4', big[1]), ('rig at 3/4', big[3])])]
    Z = []
    for t, bx, L in R_:
        h = round(S * (bx[3] - bx[1]) / (bx[2] - bx[0])); r = Image.new('RGB', (3 * S + 20, h + 28), (32, 36, 44)); e = ImageDraw.Draw(r)
        for i, (n_, im) in enumerate(L): r.paste(on(im).crop([round(q) for q in bx]).resize((S, h), Image.LANCZOS), (i * (S + 10), 28)); e.text((i * (S + 10) + 6, 4), f'{t}: {n_}' if i == 0 else n_, font=font(17), fill=(240, 240, 240))
        Z.append(r)
    def stack(L, p): o = Image.new('RGB', (L[0].width, sum(r.height + 8 for r in L)), (32, 36, 44)); y = 0; [(o.paste(r, (0, sum(q.height + 8 for q in L[:i])))) for i, r in enumerate(L)]; o.save(p)
    nw = len(WORST); (stack(Z[:nw], out + 'differences.png') if nw else os.path.exists(out + 'differences.png') and os.remove(out + 'differences.png')); Z = Z[nw:]; stack(Z[:4], out + 'closeups_1.png'); stack(Z[4:], out + 'closeups_2.png'); fw = Image.new('RGB', (3 * W * 2 // 3, H * 2 // 3)); [fw.paste(on(m).resize((W * 2 // 3, H * 2 // 3), Image.LANCZOS), (i * (W * 2 // 3), 0)) for i, m in enumerate((still, big[0], big[4]))]; fw.save(out + 'whole.png'); w, h = small[0].size; s = Image.new('RGB', (10 * w // 2, 4 * h // 2)); [s.paste(on(m).resize((w // 2, h // 2), Image.LANCZOS), (i % 10 * (w // 2), i // 10 * (h // 2))) for i, m in enumerate(small)]; s.save(out + 'all_frames.png')
    QS = (('differences.png: name each marked place and what is different there. Hidden under something in the picture, or a fault?',) if WORST else ()) + ('whole.png (approved, rig, rig blinking): compare from top to bottom: crown, forehead, bare skin, ears, clothes, hands, shoes. Any patch, line or hole that the left one does not have?', 'eyes: same colours and shape as the picture? In the blink: no lash, eye colour or bright dots left on the hair?', 'mouth and chin: head sits on the collar, neck shows no gap and no step in both moments?', 'shoulder left: ONE outline between chest and sleeve, no second shoulder, nothing pokes out?', 'shoulder right: the same?', 'hands: wrist straight, five whole fingers, no line across the wrist?', 'waist and knees: no gap between top and trousers, knees not pinched?', 'all_frames.png: does the head go WITH the body, do feet stand still, does nothing pop?')
    open(out + 'questions.md', 'w', encoding='utf-8').write('Answer each with what you SEE, not with yes. A fault: references/faults.md, fix the cause, build the next version.\n\n' + '\n'.join(f'{i + 1}. {q}\n   ANSWER:' for i, q in enumerate(QS)) + '\n')
    print(f'\n{"FAIL: " + str(len(fails)) + " to fix first" if fails else "NUMBERS PASS. That is not the end: numbers are blind to ugly"}\nNEXT  open in {out}: {'differences.png, ' if WORST else ''}whole.png, closeups_1.png, closeups_2.png and all_frames.png in that folder and answer {out}questions.md:'); [print(f'   {i + 1}. {q}') for i, q in enumerate(QS)]; print(f'Then: stand.py preview {c} {a.version}'); return int(bool(fails))
def preview(a):
    from multiprocessing import Pool
    v, O, f = rig_path(a); d = json.load(open(f)); D = d['animations']['Idle']['bones']['hip']['rotate'][-1]['time']; W, H = int(d['skeleton']['width']), int(d['skeleton']['height']); k = .8; n = round(D * 20); org = (v['P']['hip'][0] * k, v['gy'] * k)
    with Pool(4) as p: F = p.map(shot, [(f, D * i / n, (round(W * k), round(H * k)), org, k) for i in range(n)], chunksize=3)
    F = [on(x) for x in F]; q = f'{a.char}/preview_v{a.version}.webp'; F[0].save(q, save_all=True, append_images=F[1:], duration=50, loop=0, lossless=True, quality=40, method=1); print(f'wrote {q}, {n} pictures, full colour. Not a GIF: 256 colours turn eyes grey\nNEXT  watch it ten times, show it to the person beside the approved picture, and say first what is still not perfect'); return 0
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('step', choices=('init', 'prompts', 'layers', 'guess', 'joints', 'build', 'check', 'preview')); p.add_argument('char'); p.add_argument('version', nargs='?', default='1'); p.add_argument('--still'); p.add_argument('--key', choices=('green', 'blue', 'magenta'), default='green'); p.add_argument('--figure', choices=('chibi', 'tall'), default='chibi', help='tall = any normally built figure, from teenager to giant'); p.add_argument('--who', default='girl', help='one word for the painter: girl, boy, woman, man'); p.add_argument('--mood', choices=tuple(MOODS), default='calm', help='calm: serious, quiet; lively: young, cheeky; sweet: friendly; heavy: big, strong; proud: cold, noble'); p.add_argument('--only', nargs='*'); p.add_argument('--again', action='store_true'); p.add_argument('--force', action='store_true')
    a = p.parse_args(); a.char = a.char.replace('\\', '/').rstrip('/'); sys.exit({'init': init, 'prompts': prompts, 'layers': layers, 'guess': guess, 'joints': joints, 'build': build, 'check': check, 'preview': preview}[a.step](a) or 0)
