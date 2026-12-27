# With a GIF: read it, then beat it

## 1. Read the clip
```
python scripts/clip_frames.py walk.gif --out ref_all            timing, copies, loop, best cycles
python scripts/clip_frames.py walk.gif --out ref --end 15       only the true cycle
```
It tells whether the clip is usable: cut by the edge, pausing or jumping at its loop, frames that repeat. The figure is usually a third of your art's size, so trust it to about 3 px and never copy its faces, fingers or folds.

Then write a **motion sheet** by eye, 8 moments of the cycle:

| Moment | Weight on | Hip | Chest and near shoulder | Head | Hands | Loose parts |
|---|---|---|---|---|---|---|

This catches what no fit finds: which leg is near, when the chest turns, what leads and what follows.

## 2. Take the motion over
By eye with the motion sheet for simple clips. For a close match, let the computer read it (analysis by synthesis): for every frame, search the bone offsets whose drawn rig looks most like the frame, small blurred pictures, coarse blur then fine. Rules that made it work:
- Give a first guess per frame from how the move works. Outlines cannot tell the near leg from the far one and will swap them.
- Limbs hidden behind the body cannot be read: replace wild frames by their neighbours.
- Smooth each channel with 2 waves (idle) or 3 (walk). That keeps the performance, drops the generator's jitter and closes the loop.
- **Feet are never copied.** Build them from ground contact (walk table in without_a_gif.md).
- Loose parts are not copied either; let them swing (`loose` in `motion.py`).
- Copy blink timing exactly.

## 3. Compare, always the same way
```
python scripts/compare_clip.py --ref ref --rig frames --output out/r3 --zoom face,shoulders,arms,waist,legs,feet
```
Zoom `arms` is not optional when something is held: look at the wrists on the fastest frames.

It scales and shifts the reference **once** for the whole clip and finds the matching step by itself. Use `--shift 0` for actions.

Order of looking:
1. Strip: same pose at the same moment? If not, timing or a swapped leg. Nothing else matters yet.
2. Zooms, reference above rig: shoulders, then legs, then arms, then face.
3. One part alone if the cause is unclear: both outlines on top of each other. They match = the drawing is at fault; they do not = the motion.
4. A **landmark** through the clip (collar tip, pocket, jacket edge, hem): measure its path in both. Ours needed 29 px and had 4: that was the whole "broken collar".
5. Tint the layers in strong colours when you cannot tell which piece owns a corner.
6. The clip moving, both side by side, at game size.

## 4. Read the numbers
| Number | Good | Means |
|---|---|---|
| Outline at rest, rig to approved picture | 0.95 or more | pieces and joints right |
| Outline over the clip | idle 0.92 or more, walk about 0.87 to 0.91 | a flat rig cannot turn the chest in depth |
| Travel per band | within 15 to 20% | much less = stiff |
| Same path | 0.8 or more in head and feet | moves at the same moments. Bands with little travel are noisy, look instead |
| Beat at the seam | like its neighbours | under 0.4 = pause, over 2 = jump |

A higher score with a worse look is common: do not bend good art to follow the GIF's drawing errors.

## 5. Where to leave the GIF behind
- It pauses at its loop point: average head, chest and hip of the two steps, so both bounce alike, and let arms trail the legs by 0.08 s.
- Its feet slide, limbs change length, the face drifts: yours must not.
- Its frames are 100 ms: key smooth curves, export at 25 or 30 pictures a second, with a frame count that divides the clip evenly.

## 6. Mark up a round
Red numbers on the figure, notes beside it. Each note: spot, what is wrong, cause, fix. Keep every round's sheet: the person sees progress and old faults do not come back.
