#!/usr/bin/env python3
"""Turn a Spine 3.8 rig into ONE web page that plays it: clips, slow motion, frame steps, zoom, bones, mesh, hide or move single pieces. No server, no internet.

python web_player.py RIG.json --out preview.html [--name "Pip"] [--max 1400] [--quality 90]

--max shrinks pictures whose longer side is bigger. Pictures are packed as WebP with transparency, so a rig of 10 MB becomes a page of 1 to 3 MB.
Pieces moved on the page are saved as moves.json; apply_moves.py writes them into a new rig.
Needs Pillow."""
import argparse, base64, io, json, os
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
def page(path, name=None, most=1400, quality=90):
    d = json.load(open(path, encoding='utf-8')); src = os.path.join(os.path.dirname(os.path.abspath(path)), d['skeleton'].get('images') or './images/'); pics, sizes = {}, {}
    skins = d['skins'] if isinstance(d['skins'], list) else [dict(attachments=v) for v in d['skins'].values()]
    for n in sorted({a.get('path', n) for s in skins for v in s['attachments'].values() for n, a in v.items() if a.get('type', 'region') in ('region', 'mesh')}):
        f = os.path.join(src, n + '.png')
        if not os.path.exists(f): raise SystemExit(f'ERROR: picture {f} is missing')
        im = Image.open(f).convert('RGBA'); im.thumbnail((most, most), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'WEBP', quality=quality, method=4, exact=True); pics[n] = 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(); sizes[n] = im.size
    name = name or os.path.splitext(os.path.basename(path))[0].replace('_', ' '); safe = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('<!--', '<\\!--'); esc = name.replace('&', '&amp;').replace('<', '&lt;'); h = open(os.path.join(HERE, '..', 'assets', 'player', 'player.html'), encoding='utf-8').read()
    for k, v in (('__TITLE__', esc), ('__NAME__', safe(name)), ('__SIZES__', safe(sizes)), ('__IMAGES__', safe(pics)), ('__RIG__', safe(d))): h = h.replace(k, v)
    return h
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('rig'); p.add_argument('--out', required=True); p.add_argument('--name'); p.add_argument('--max', type=int, default=1400); p.add_argument('--quality', type=int, default=90); a = p.parse_args()
    h = page(a.rig, a.name, a.max, a.quality); open(a.out, 'w', encoding='utf-8', newline='\n').write(h); print(f'wrote {a.out}, {len(h) / 1e6:.1f} MB. Open it in a browser.')
