# A background that moves

`scripts/scene.py` turns a few painted layers into one rig with one clip, `Loop`, that has no seam. Finished example: `example/meadow` in the repository.

## 1. Choose the layers
Ask of each thing: does the wind, a motor or the camera move it alone? Then it is a layer. Everything else stays on the plate. Five to nine layers are enough.

| Layer | Painting | `move` |
|---|---|---|
| Plate: sky, sea, far hills, ground | whole picture, **empty**: no clouds, trees or flowers | none |
| Clouds, birds, far ships | each alone and whole | `drift` |
| Tree, sign, flag, curtain | whole, with its foot | `sway`, `columns` 1 |
| Strip of grass, reeds, crowd | runs off the picture left and right | `sway`, `columns` 8 |
| Sails, wheel, fan | **exactly from the front**, hub in the middle; the tower without them | `spin` |
| Boat, lantern, balloon | whole | `float` |
| Lamp glow, windows, stars | the glow alone | `pulse` |
| Petals, leaves, snow, sparks | ONE small piece | `fall` |

Paint the plate first, then give it as the reference picture for every other layer, so light, line and colour agree. Prompt:
> BACKGROUND: one perfectly flat pure magenta #FF00FF. ONE leafy round summer tree alone, whole, trunk and full crown, standing upright. Same art style as the reference: clean dark outlines, soft cel shading. No character, no text.

Magenta for green things. **Red or pink flowers: use blue**, and add "every blade solid and opaque, no faded blades behind", or pale blades keep the key colour. Cut with `perfect-cutout`.

## 2. Place them
`SCENE.json`, everything in pixels from the upper left corner, layers from back to front:
```json
{"name": "meadow", "width": 1344, "height": 756, "seconds": 8, "camera": 14, "stand": [560, 668], "stand_depth": 0.7,
 "layers": [
  {"name": "sky", "file": "layers/sky.png", "x": 672, "y": 378},
  {"name": "cloud", "file": "layers/cloud1.png", "x": 300, "y": 165, "scale": 0.5, "depth": 0.1, "move": {"type": "drift", "turns": -1}},
  {"name": "sails", "file": "layers/sails.png", "x": 1040, "y": 350, "scale": 0.4, "depth": 0.25, "move": {"type": "spin", "turns": 0.5, "steps": 4}},
  {"name": "grass", "file": "layers/grass.png", "x": 672, "y": 677, "depth": 1, "move": {"type": "sway", "columns": 8, "angle": 2.6, "cycles": 2}}]}
```
- `depth` 0 = far, 1 = close to us: how much the slow camera (`camera`, in pixels) shifts the layer.
- `stand` = where the character's feet are. Layers with more depth than `stand_depth` cover the feet: grass does.
- `cycles` and `turns` are whole numbers, so the loop closes. `steps` 4 = four equal arms, so half and quarter turns close too.
- `python scripts/scene.py -h` lists every move with its numbers.

## 3. Build and film
```
python scripts/scene.py build SCENE.json --out review/meadow
python scripts/scene.py film  review/meadow/meadow.json --out loop.webp [--with RIG.json:CLIP:HEIGHT]
python scripts/web_player.py  review/meadow/meadow.json --out preview.html
```
`--with` puts a character on the ground with a soft shadow. Its clip should fit into the loop a whole number of times (2 or 4 s in 8 s).

In Spine or Unity, put the character on the bone `stand`. The empty slot `stand` marks its place in the drawing order.

## What makes it good
- **Calm.** The character is the show. Tree 1 to 2 degrees, grass 2 to 3, clouds one crossing per loop at most.
- **Not in step.** The wind reaches the right side later; two clouds have different speeds.
- **Everything stands on something:** the foot of tree and tower is covered by grass or lies on the ground, the grass runs out of the lower edge of the picture.
- **Same world.** Line width and light as on the character. Put her in and look, before you call it finished.
- Watch the loop three times and look only at the seam.
