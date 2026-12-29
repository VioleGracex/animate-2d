---
name: animate-2d
description: Plan, rig, animate and refine 2D characters and backgrounds for Spine, Unity 2D bones or a web page. Characters chibi or normally built (idle, walk, run, attack, hurt, dance), from a reference or without one, as bones, or as drawn frames when bones do not suit the move; full 360 turnarounds; looping backgrounds (wind, clouds, petals, parallax). Decides which body parts, hair and clothes become separate pieces, reads motion out of a GIF, video or earlier clip, compares rig and reference, finds the cause of a fault and makes the character feel alive. Use it whenever someone wants a drawing, chibi or 2D game character to move or turn round, wants a painted scene to move, asks what to cut into parts, wants a sprite sheet or frame-by-frame clip, says a clip looks stiff, floaty, dead or "not like the GIF", complains about a shoulder, wrist, hand, knee, sleeve, collar, skirt or hair while it moves, or about a loop that jumps, even if they never say "Spine".
---

# Animate 2D

Goal: a character that looks like the approved drawing in every frame and feels alive. Three things decide it, in this order:

1. **Parts.** What is one painting cannot move apart. Most "bad animation" is a missing piece, a cut one, or **a piece painted for another pose**.
2. **Motion.** Weight, overlap and timing, read from a clip or built from rules.
3. **The refining loop.** Compare, name the fault, fix its cause, compare again.

## Start here

**A standing character that breathes and blinks** (the base for design, size and face, **not** a box of parts for the other moves): follow [references/standing_idle.md](references/standing_idle.md) line by line. One command, `scripts/stand.py`, writes the painter prompts, cuts, places joints, rigs, animates and checks; it says after each step what is next and stops when something is wrong. Do not write your own builder for it: every rule in there was paid for with a rejected version.

**Anything else:** the routes below. Seven habits decide the quality, whoever does the work:
1. **The approved picture is the judge.** Put the same crop of picture and rig side by side at 3x. If they differ, the rig is wrong.
2. **Write down what you see before you decide.** "Left shoulder: two lines, 6 px apart" is a finding. "Looks good" is not.
3. **Passing numbers prove nothing about beauty.** In the last test four of four rigs passed and three had a fault anyone would see.
4. **Fix the cause, one thing at a time.** Wrong painting: paint again. Wrong place: move the number. Never hide it with layer order, blur or less movement.
5. **Every kind of move gets its own painted parts.** Walk, run, battle stance, attack, crouch, jump, sit: each is painted for its own pose. Idle legs bent into a walk do not fit, and everyone sees it. Do not save pictures here: quality comes before cost. Table and prompts: "A part set for every move" in [references/parts.md](references/parts.md).
6. **Do not invent motion, look at a reference.** First at what is there: approved clips, the same move of another character, earlier GIFs, frame sheets, videos. A new GIF only when nothing fits and it will probably work, or when the person asks for one: it costs quota. The person agrees to the reference before the bones start. [references/make_the_gif.md](references/make_the_gif.md)
7. **Bones are not the only way.** When a move is really a row of new drawings (the body turns in depth, limbs cross and point at the viewer) or two bone versions were rejected, offer drawn frames for that clip and let the person choose: [references/drawn_frames.md](references/drawn_frames.md).

## Pick the route

| You have | Do |
|---|---|
| Character picture and a GIF of the move | Steps 1 to 6; motion from [references/match_a_gif.md](references/match_a_gif.md) |
| Character picture, no GIF of this move | [references/make_the_gif.md](references/make_the_gif.md): something made earlier may do, or a GIF is worth making; then the row above |
| Nothing to look at and no GIF possible, or only breathing | Steps 1 to 6; motion from [references/without_a_gif.md](references/without_a_gif.md) |
| A move that is hard on bones, or a wish for frame-by-frame, sprite sheet, cartoon snap | [references/drawn_frames.md](references/drawn_frames.md), `scripts/frames.py` |
| A rig that moves badly | Step 5 first, then [references/faults.md](references/faults.md) |
| A character that must turn round, or be seen from all sides | [references/turn_360.md](references/turn_360.md), `scripts/turn.py` |
| A background, a scene, a menu picture that should live | [references/backgrounds.md](references/backgrounds.md), `scripts/scene.py` |
| A finished rig that must go to Unity or another program | [references/other_tools.md](references/other_tools.md) |
| Only the question "what do I separate?" | [references/parts.md](references/parts.md), answer with a filled part list; standing characters: the outfit table in [standing_idle.md](references/standing_idle.md) |

Only for breathing and blinking are the recipes enough; every other move needs something moving to look at. A generated GIF is a guide for **motion**, never for drawing: it is small, drifts off-model and often pauses or jumps at its loop.

## Steps

**1. Look before planning.** Open the picture large and write down: view (front, three-quarter, side), what is loose (hair ends, ribbon, open jacket, skirt, straps, tail, weapon), what is hidden and must be painted, near and far side. Then ask what the move will do to each: does it bend, slide over something, swing, or only ride along?

**2. Part list, per move.** First name the move's pose family and paint **its own key frame** of the whole character (a walk: the contact frame), approved picture beside it. Only then list the pieces of *that* frame; body, arms, legs and clothes are new, only head and hair may be shared, and only if the view is the same. Use the test in [references/parts.md](references/parts.md). Show the person the list with one reason per piece before painting anything.

**3. Paint whole pieces, in place.** Every piece is its own full painting on the same canvas and scale as the move's key frame, hidden areas completed, on a flat key colour that is not in it. Do not slice the finished picture and patch the holes: specks, streaks and doubled outlines appear the moment the piece moves. Cut out with the `perfect-cutout` skill.

**4. Rig.** [references/rigging.md](references/rigging.md). Gate: the rest pose must match the move's key frame, and for a standing rig the approved picture (outline match 0.95 or more), before any animation. Below that, fix pieces and joints; motion only hides it for a moment.

**5. Animate and check.** Make the clip, then run the checks, in this order, cheap ones first:
```
python scripts/parts_check.py RIG.json --base STANDING_RIG.json          FAILS when body, arms, legs or clothes are the standing pictures again
python scripts/rig_check.py RIG.json Clip [--walk | --oneshot]          joints, loop, reach, feet, stretch, stiffness: 2 seconds
python scripts/spine_play.py RIG.json Clip --out frames --gif a.gif --sheet all.png
python scripts/compare_clip.py --ref gif_frames --rig frames --output out/walk --zoom face,shoulders,arms,legs
python scripts/web_player.py RIG.json --out preview.html                 the page the person opens; they can drag a piece and send back moves.json
```
Look at every frame of the sheet, then at the zooms. Say what you see region by region and write the fault list **before** fixing anything.

**Anatomy pass, every clip with moving arms:** [references/anatomy.md](references/anatomy.md). **Range of motion:** `scripts/rom.py RIG CLIP` gives pass or fail per joint and must say PASS; `--sweep` on every new rig shows where the art breaks before you animate. Hands at 2x at the wind-up, the fastest frame, the hit and the follow-through. A weapon turns the hand, the elbow turns the forearm, and nothing but you keeps the wrist between them whole.

**Hands, every clip that raises or folds an arm:** [references/hands.md](references/hands.md). A forearm that rolls shows another side of the hand, so the hand is a set of drawings that swap, never one picture turned upside down. `scripts/hand_check.py RIG CLIP` must say PASS, then look at the thumb side at 2x.

**6. Refine.** One round = fault list, cause (look it up in [references/faults.md](references/faults.md)), fix, same pictures again. Show the person the moving clip beside the last version, and say honestly what is still off. Stop when a round finds nothing at 2x zoom, or when what is left needs new art, and say which.

## What the person's words usually mean

People point at where it hurts, not at the cause. Enlarge **their** crop beside the same crop of the reference, put the exact spot into words, and only then fix.

| They say | Look at first |
|---|---|
| "the legs do not fit", bent like rubber, trousers bulge, a standing man who slides | parts painted for another pose. Do not tune the bones: paint a set for this move ([parts.md](references/parts.md)) |
| "stop guessing", hands like worms, the dance is horrible | invented motion: find a reference, or make one ([make_the_gif.md](references/make_the_gif.md)) |
| stiff, robotic | one piece that should be several; joints that never straighten; everything turning on the same frame |
| "can hands rotate like that?", hand back to front | the hanging hand turned with the arm: needs another drawing ([hands.md](references/hands.md)) |
| broken wrist, twisted arm | bend between forearm and hand on the fast frames ([anatomy.md](references/anatomy.md)) |
| floaty | no weight: hip too smooth, feet slide, no settle after a stop |
| the shoulder is broken, something shows under it | sleeve sliding out of its socket; body painted with an armhole; two layers drawing the same outline |
| the loop is not seamless | speed at the seam, not only equal first and last pose |
| hair is a mess | one lock painted in two layers; swing too big |
| the turning head is scary, not smooth, not 3D | too few drawings: 16 whole heads traced from a reference GIF on 16 views of the body, [turn_360.md](references/turn_360.md) 1b |
| turning head, neck and chest not synced, neck wanders | the neck is painted on the head, or head and body have another number of drawings: one neck on its own bone, then the skill `verify-turn-360` |
| "I don't want her rotated, I want her to move while she turns", missing arm or face from behind | whole pictures swapped on stiff bones, pieces never painted for the back views: [turn_360.md](references/turn_360.md) |
| too much | halve it. Calm clips need 1 to 2 degrees on hair |

## Ground rules

- **The approved drawing wins** over the GIF, always. Change only the parts that were named.
- **No borrowed bodies.** A clip of another pose family built from the idle's body, arms or legs is a test of timing, never a result. Say so, do not show it as finished, and paint the set.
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
| `gif_check.py` | is a generated GIF usable: cut edges, a figure that grows, longer legs, floor shadow; sheet of ten frames per clip; cuts a clip to its best loop |
| `frames.py` | painted sheets of drawn frames to a clip: splits the figures, one ground line, hold times; PNGs, sprite sheet, GIF, check picture |
| `clip_frames.py` | GIF, WebP or MP4 to measuring frames; finds repeated frames, loop jumps and pauses, and the true cycle inside the clip |
| `compare_clip.py` | same camera, same step of the move; outline score, travel per body band, zoomed pairs, rhythm round the loop |
| `turn.py` | 360 turn from 16 painted views of the body and 16 of the head (`turn_head.py`): loop, one turn each way, an idle per view; `look` and `check` belong to it. Prove the result with the skill `verify-turn-360` |
| `scene.py` | animated background from painted layers, one loop without a seam; `film` makes a GIF or WebP, also with a character standing in it |
| `parts_check.py` | is the paint new? Finds pieces copied from the standing rig, also when sliced, moved or mirrored |
| `rig_check.py` | faults that need no reference |
| `hand_check.py` | raised arms that still show the hanging hand, swaps that skip a view |
| `to_unity.py` | the finished rig for Unity's own 2D bones, without Spine; also a plain numbers file for any other tool ([other_tools.md](references/other_tools.md)) |
| `ground_feet.py` | puts the soles flat on the floor line, on the frame where each foot carries the weight; `--check` only measures. `stand.py build` runs it by itself, for walks and attacks run it once on the finished clip |
| `motion.py` | clips from a recipe: waves for loops, poses for actions, and loose parts that swing by themselves from the body's real movement |
| `spine_play.py` | draws any clip without Spine, to frames, GIF and sheet |
| `web_player.py` | one web page that plays the rig: slow motion, zoom, bones (coloured or plain), weights in the bones' colours, mesh, hide or drag single pieces. Send this to the person instead of a GIF |
| `apply_moves.py` | writes the pieces the person dragged on that page into a new rig |

Run any of them with `-h`. Ready recipes: `assets/idle.json`, `assets/swing.json`. Final proof is always the import into Spine and the game itself; say so when that was not done.

## Keep the folders tidy
Final, waiting and old work never share a folder: `approved/`, `review/`, `archive/`, and `source/` for paintings and layers. New rigs, GIFs and comparisons go to `review/`. When the person approves, move the item to `approved/` and what it replaces to `archive/` in the same turn; never delete. An approved rig gets an `APPROVED.txt` and the build scripts refuse to write there.
