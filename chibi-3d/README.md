# Chibi 3D (work in progress)

Two things live here:

- `src/` : Chibi Studio, a web app with a 3D chibi editor, 360 turntable and exports.
- `painted/` : turns painted views of one character into a real 3D model (`.glb`) that wears the paint.

**Continuing the work? Read [HANDOFF.md](HANDOFF.md) first.**

Celesia's paintings and model are included, but she is **not** free to use: see [LICENSE-CELESIA.md](LICENSE-CELESIA.md).

## Set up
1. Install Node 22+ and Python 3.12 with `pip install numpy scipy opencv-python pillow`.
2. In this folder: `npm install`
3. To see the finished model without building it (Git Bash): `mkdir -p public/_t/p && cp painted/celesia.glb painted/work/target_*.png public/_t/p/`

## Build the model (Git Bash)
```
cd painted
Q=.5 bash go.sh hair face body jacket al ar ll lr bow    # quick draft
bash go.sh hair face                                     # full quality, changed parts only
```
The first build needs every part. `go.sh` builds the head and the body side by side.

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
- `limb()` : arms and legs

Judge the head as plain clay first, then with paint. A good outline alone can hide a caved-in face.

## Known gaps
- No skeleton yet, so no poses.
- Legs and arms keep one pose; the paintings change theirs between views.
- Hair tips hang straight, without the small flicks. Fingers are painted, not separate.
