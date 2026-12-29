# Chibi 3D (work in progress)

Two things live here:

- `src/` : Chibi Studio, a web app with a 3D chibi editor, 360 turntable and exports.
- `base/` : plain chibi bodies (female, male, child) with a skeleton, to build characters and clothes on.
- `painted/` : turns painted views of one character into a real 3D model (`.glb`) that wears the paint.

**Continuing the work? Read [HANDOFF.md](HANDOFF.md) first.**

Celesia's paintings and model are included, but she is **not** free to use: see [LICENSE-CELESIA.md](LICENSE-CELESIA.md).

## Set up
1. Install Node 22+ and Python 3.12 with `pip install numpy scipy opencv-python pillow xatlas`.
2. In this folder: `npm install`
3. To see the finished model without building it (Git Bash): `mkdir -p public/_t/p && cp painted/celesia.glb painted/work/target_*.png public/_t/p/`

## Build the model (Git Bash)
```
cd painted
Q=.5 bash go.sh hair face ll lr bow wear    # quick draft
bash go.sh hair face                                     # full quality, changed parts only
```
`wear` is everything she wears, plus arms and hands. The first build needs every part.

The jacket is settled on her body by [NeDO](https://github.com/Ni-zav/nedo-blender), a cloth solver that is installed separately
(GPL-3.0-or-later; `painted/drape.py`, the one file that calls it, has the same licence). Set `NEDO_HOME` to its folder.
Without it the saved result `work/jacket_drape.npz` is used, or run `NODRAPE=nodrape bash go.sh wear`.

Light game version: `python light.py` turns `celesia.glb` into `celesia_light.glb` (needs `npm install` first). Triangles kept per part: `PAINT` and `HAIR` in that file.

Base bodies: `python base.py` (or `python base.py male`) writes `base/chibi_*.glb`.

## Look at it
`npm run dev`, then open http://localhost:5188/painted.html and in the browser console:
```
await load(); await sheet([0,45,90,135,180,225,270,315],212,[60,130,870,1600])
```
Paintings on top, model below. The app itself is at http://localhost:5188/

## Where to change what (`painted/build.py`)
- `HEAD` : head shape, row by row (half width, front, widest depth, back)
- `face()` : nose, lips, eye sockets, cheeks, and which area of the face painting is used
- `head_hair()` : hair shell, fringe and side locks; `LB` is the back edge of each side lock
- `limb()` : legs

Clothes, arms and hands (`painted/wear.py`, paint in `painted/wearpaint.py`):
- `jack`, `SLEEVE`, `OPEN` : jacket shape, sleeves, front opening. `collar()`, `cuff()`, `skirt()`, `PLEATS`, `hand_field()`
- `weigh()` in `painted/rig.py` : which bones move each part. Celesia uses the bones and names of `base/chibi_female.glb`, with the joints moved to her own arms and legs
- `KIND` in `painted/base.py` : proportions of each base body

Judge the head as plain clay first, then with paint. A good outline alone can hide a caved-in face.

## Known gaps
- The skirt has no bones of its own: with a thigh raised high, the leg comes through its front.
- The rest pose is one pose; the paintings change theirs between views.
- Hair tips hang straight, without the small flicks.
