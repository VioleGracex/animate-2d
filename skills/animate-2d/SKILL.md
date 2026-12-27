---
name: animate-2d
description: Plan, rig, animate and refine full-body 2D characters, chibi or normally built, with bones for Spine, Unity 2D bones or a web page (idle, battle idle, walk, run, attack, hurt, down, cheer), with a reference GIF or without one. Decides which body parts, hair and clothes must be separate pieces, reads the motion out of a GIF, compares rig and GIF side by side joint by joint, finds the cause of a fault, and makes the character feel alive. Use it whenever someone wants a drawing, a chibi or any 2D game character to move, in Spine, in Unity or on bones, asks what to cut into parts, says a clip looks stiff, floaty, robotic, dead or "not like the GIF", complains about a shoulder, wrist, hand, grip, knee, sleeve, collar, jacket, skirt or hair while it moves, or about a loop that jumps or pauses, even if they never say "Spine skill".
---

# Animate 2D

Goal: a character that looks like the approved drawing in every frame and feels alive. Three things decide it, in this order:

1. **Parts.** What is one painting cannot move apart. Most "bad animation" is a missing piece or a cut one.
2. **Motion.** Weight, overlap and timing, read from a clip or built from rules.
3. **The refining loop.** Compare, name the fault, fix its cause, compare again.

## Start here

**A standing character that breathes and blinks** (the base of every other clip): follow [references/standing_idle.md](references/standing_idle.md) line by line. One command, `scripts/stand.py`, writes the painter prompts, cuts, places joints, rigs, animates and checks; it says after each step what is next and stops when something is wrong. Do not write your own builder for it: every rule in there was paid for with a rejected version.

**Anything else:** the routes below. Four habits decide the quality, whoever does the work:
1. **The approved picture is the judge.** Put the same crop of picture and rig side by side at 3x. If they differ, the rig is wrong.
2. **Write down what you see before you decide.** "Left shoulder: two lines, 6 px apart" is a finding. "Looks good" is not.
3. **Passing numbers prove nothing about beauty.** In the last test four of four rigs passed and three had a fault anyone would see.
4. **Fix the cause, one thing at a time.** Wrong painting: paint again. Wrong place: move the number. Never hide it with layer order, blur or less movement.

## Pick the route

| You have | Do |
|---|---|
| Character picture and a GIF of the move | Steps 1 to 6; motion from [references/match_a_gif.md](references/match_a_gif.md) |
| Character picture, no GIF | Steps 1 to 6; motion from [references/without_a_gif.md](references/without_a_gif.md) |
| A rig that moves badly | Step 5 first, then [references/faults.md](references/faults.md) |
| Only the question "what do I separate?" | [references/parts.md](references/parts.md), answer with a filled part list; standing characters: the outfit table in [standing_idle.md](references/standing_idle.md) |

A GIF is worth making when the move is new, complex or turns in depth (walk, big swing). For idle, blink, small reactions the recipes are enough. A generated GIF is a guide for **motion**, never for drawing: it is small, drifts off-model and often pauses or jumps at its loop.

## Steps

**1. Look before planning.** Open the picture large and write down: view (front, three-quarter, side), what is loose (hair ends, ribbon, open jacket, skirt, straps, tail, weapon), what is hidden and must be painted, near and far side. Then ask what the move will do to each: does it bend, slide over something, swing, or only ride along?

**2. Part list.** Use the test in [references/parts.md](references/parts.md). Show the person the list with one reason per piece before painting anything.

**3. Paint whole pieces, in place.** Every piece is its own full painting on the same canvas and scale as the approved picture, hidden areas completed, on a flat key colour that is not in it. Do not slice the finished picture and patch the holes: specks, streaks and doubled outlines appear the moment the piece moves. Cut out with the `perfect-cutout` skill.

**4. Rig.** [references/rigging.md](references/rigging.md). Gate: the rest pose must match the approved picture (outline match 0.95 or more) before any animation. Below that, fix pieces and joints; motion only hides it for a moment.

**5. Animate and check.** Make the clip, then run the checks, in this order, cheap ones first:
```
python scripts/rig_check.py RIG.json Clip [--walk | --oneshot]          joints, loop, reach, feet, stretch, stiffness: 2 seconds
python scripts/spine_play.py RIG.json Clip --out frames --gif a.gif --sheet all.png
python scripts/compare_clip.py --ref gif_frames --rig frames --output out/walk --zoom face,shoulders,arms,legs
python scripts/web_player.py RIG.json --out preview.html                 the page the person opens; they can drag a piece and send back moves.json
```
Look at every frame of the sheet, then at the zooms. Say what you see region by region and write the fault list **before** fixing anything.

**Anatomy pass, every clip with moving arms:** [references/anatomy.md](references/anatomy.md). **Range of motion:** `scripts/rom.py RIG CLIP` gives pass or fail per joint and must say PASS; `--sweep` on every new rig shows where the art breaks before you animate. Hands at 2x at the wind-up, the fastest frame, the hit and the follow-through. A weapon turns the hand, the elbow turns the forearm, and nothing but you keeps the wrist between them whole.

**6. Refine.** One round = fault list, cause (look it up in [references/faults.md](references/faults.md)), fix, same pictures again. Show the person the moving clip beside the last version, and say honestly what is still off. Stop when a round finds nothing at 2x zoom, or when what is left needs new art, and say which.

## What the person's words usually mean

People point at where it hurts, not at the cause. Enlarge **their** crop beside the same crop of the reference, put the exact spot into words, and only then fix.

| They say | Look at first |
|---|---|
| stiff, robotic | one piece that should be several; joints that never straighten; everything turning on the same frame |
| broken wrist, twisted arm | bend between forearm and hand on the fast frames ([anatomy.md](references/anatomy.md)) |
| floaty | no weight: hip too smooth, feet slide, no settle after a stop |
| the shoulder is broken, something shows under it | sleeve sliding out of its socket; body painted with an armhole; two layers drawing the same outline |
| the loop is not seamless | speed at the seam, not only equal first and last pose |
| hair is a mess | one lock painted in two layers; swing too big |
| too much | halve it. Calm clips need 1 to 2 degrees on hair |

## Ground rules

- **The approved drawing wins** over the GIF, always. Change only the parts that were named.
- **Physics before layer order.** Ask what would happen to real cloth or a real arm. Swapping which layer is on top usually moves the fault instead of removing it.
- **A number never says "good".** Our first walk scored 0.91 with a broken shoulder; the approved one scores 0.876. Numbers find slips, loops and stretch; eyes at 2x zoom find the rest. Never report a score as "x% the same".
- **Body only in the clip.** Slashes, sparks, shadows on the floor and shake are separate effects.
- **Shown on a floor or background, it needs its ground shadow:** a dark patch under each shoe at that shoe's own height plus one soft oval, both driven by the foot bones, fading in a hop and full again on the landing frame.
- **Never write over an approved rig or clip.** New version, new name. `motion.py` refuses to.
- Keep movement of the chest and hips natural and modest: the torso turns and breathes as one body.

## Scripts (Python with numpy, scipy, opencv-python, Pillow; Spine 3.8 JSON)

| Script | Does |
|---|---|
| `stand.py` | standing rig with idle, from picture to Spine file, in eight checked steps (`stand_build.py`, `stand_lib.py` belong to it) |
| `clip_frames.py` | GIF, WebP or MP4 to measuring frames; finds repeated frames, loop jumps and pauses, and the true cycle inside the clip |
| `compare_clip.py` | same camera, same step of the move; outline score, travel per body band, zoomed pairs, rhythm round the loop |
| `rig_check.py` | faults that need no reference |
| `to_unity.py` | the finished rig for Unity's own 2D bones, without Spine; also a plain numbers file for any other tool ([other_tools.md](references/other_tools.md)) |
| `ground_feet.py` | puts the soles flat on the floor line, on the frame where each foot carries the weight; `--check` only measures. `stand.py build` runs it by itself, for walks and attacks run it once on the finished clip |
| `motion.py` | clips from a recipe: waves for loops, poses for actions, and loose parts that swing by themselves from the body's real movement |
| `spine_play.py` | draws any clip without Spine, to frames, GIF and sheet |
| `web_player.py` | one web page that plays the rig: slow motion, zoom, bones (coloured or plain), weights in the bones' colours, mesh, hide or drag single pieces. Send this to the person instead of a GIF |
| `apply_moves.py` | writes the pieces the person dragged on that page into a new rig |

Run any of them with `-h`. Ready recipes: `assets/idle.json`, `assets/swing.json`. Final proof is always the import into Spine and the game itself; say so when that was not done.

## Keep the folders tidy
Final, waiting and old work never share a folder: `approved/`, `review/`, `archive/`, and `source/` for paintings and layers. New rigs, GIFs and comparisons go to `review/`. When the person approves, move the item to `approved/` and what it replaces to `archive/` in the same turn; never delete. An approved rig gets an `APPROVED.txt` and the build scripts refuse to write there.
