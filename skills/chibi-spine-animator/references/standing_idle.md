# Standing rig and idle, step by step

Follow this from top to bottom. `scripts/stand.py` does the cutting, joints, rigging, motion and measuring; **you** do four things it cannot: describe the pieces, judge the paintings, correct the numbers, look at the close-ups. Tested on five finished characters (jacket and tie; twin tails, skirt and bow; long coat with hood; bare arms and tool belt; shaved side, beard and apron).

Contents: 1 look, 2 pieces, 3 paintings, 4 layers, 5 joints, 6 build, 7 look at it, 8 show it, settings, what the tool cannot do.

```
S=<this skill>/scripts
python $S/stand.py init    work/ruby --still ruby.jpg --key green --who girl --mood lively      # who: girl, boy, woman, man
python $S/stand.py prompts work/ruby        # after filling "parts"
python $S/stand.py layers  work/ruby        # after painting
python $S/stand.py guess   work/ruby
python $S/stand.py joints  work/ruby        # after every change of "P"
python $S/stand.py build   work/ruby 1
python $S/stand.py check   work/ruby 1
python $S/stand.py preview work/ruby 1
```
Every step prints `ok`, `LOOK` (open it and judge) or `FAIL`/`STOP` (fix before going on), and a line `NEXT`. Never skip a step and never change a limit to get past one.

## 1. Look at the picture
The still must be: approved, whole figure with room on all sides, about 1000 px tall or more, standing, **both arms hanging and not touching each other or the legs**, looking to the **viewer's left** (mirror it if not, and flip in the engine). Small or damaged: first one clean large redraw of it, nothing else changed.

Key colour (`--key`) = the one that is nowhere on the character: green normally; blue if there is green; magenta if there is green and blue. **Eyes count.** Eyes in the key colour can be saved, but another key is better.

Build (`--figure`): `chibi` is the default; `tall` for every normally built figure. The tool measures how many heads tall the picture is and slides the joints from chibi (3 heads) to grown-up (7.5 heads). The tall numbers come from normal anatomy and have **not been proven on a finished tall character yet**: look at `joints.png` twice as carefully.

Mood (`--mood`): it sets speed and size of every movement. calm = quiet, serious; lively = young, cheeky; sweet = friendly; **heavy = big, strong**; proud = cold, noble. Choose it on purpose: the default is calm.

## 2. Say which pieces there are
Fill `"parts"` in `character.json`: one plain sentence per piece that exists, `""` for the rest. Colour, material, and what belongs to it.

| Character wears | Give text to |
|---|---|
| T-shirt, vest, dress, closed jacket or armour | face, hair, body, arms, legs |
| Shirt and tie | + tie |
| Open jacket, blazer, cardigan | + jacket (the shirt stays in body) |
| Long open coat | + coat, coatback |
| Ribbon bow at the neck | + bow |
| Apron, also over a hoodie or trousers | + apron (its bow and pockets with it) |
| Hood lying on the back and shoulders, its lining, its cords | in body (closed hoodie) or coat (long coat), never in back |
| Skirt | in body, together with the shirt; say so |
| Overall top or jacket tied round the waist, belt, pouches, holster | in body |
| Hair short at the neck | + back only if any hair shows behind the neck |
| Long hair behind the shoulders | + back |
| Twin tails or one ponytail pair | + tails (with their ribbons) |
| Goggles, hat, headband above the hair | + goggles |
| Scarf, tail, wings, bag, sword on the back | an extra piece, see `extras` below |

**What to animate, and how much.** Size in degrees each way for a calm idle; everything later than the thing it hangs on.

| Piece | Moves? | Size |
|---|---|---|
| Hip | sideways 3 to 5 px, down 1 to 1.7 px | leads |
| Chest | breathes, 1% wider | right after |
| Head | **with** the body, same direction | under 1.5 |
| Arms, forearms, hands | out with the breath, each later than the one above | 1 to 3 |
| Fringe and side locks | tips only, roots stand still | 0.8 to 1.3 |
| Hair behind the neck | almost not | 0.7 |
| Ponytail, tails | three bones, each a bit more | 1.8 to 2.6 |
| Lone strand on top | the liveliest thing on her | 1.5 to 3 |
| Tie, bow tails | lower half more than the upper | 1 to 1.9 |
| Open jacket | edges slide 2 px, hem follows | |
| Skirt, coat back | hem only | 1 |
| Buttons, pockets, belt, shoes, printed things | never on their own | 0 |
| Eyes | one blink of 0.12 s per loop, not in the middle | |
| Mouth | closed; opens once for under a second | |

## 3. Paint the pieces
**The paintings exist already?** Allowed and faster: copy each to `paintings/<piece>.jpg` (names as in `parts`, plus `blink`, `mouth`, `half`), still look at each one with the table below, then go on with step 4. `mouth` and `half` are optional: without them everything works, the drawn mouth simply stays, and `check` keeps one `LOOK` about it. Say so in your report; that line is not a fault to repair.

`prompts.md` holds a finished prompt per piece. Use them word for word; attach only the picture named there. Paint `face` first (blink and mouths are edits of it). Then look at **each** painting at full size next to the still:

| Fault | Then |
|---|---|
| Piece moved, bigger, smaller, turned, other colours | paint again |
| Something of another piece is left on it (collar on the jacket, chin on the hair, strap on an arm) | paint again, add "no collar" and so on |
| Body has an armhole, a hole or a stump | again: "both sides closed, plain and round, no armhole" |
| Hair: a lock is cut off flat, tips missing, skin or an eye left inside | again: "every lock whole with a finished pointed tip" |
| Face: fringe or strands left on forehead or temples | again; leftovers stay on the skin when the hair moves |
| Blink: brows, ears or hairline changed | fine, only the eyes are taken from it |
| Arms: they touch, a hand has not five fingers | paint again |
| Background not one flat colour, or white | paint again |

Never repair a painting by erasing, cloning or drawing. **Never draw a face, an eye or a mouth with code**: it looks wrong at once.

## 4. Layers
`layers` cuts them (perfect-cutout) and lays them on the still. Open `layers.png`: ALL TOGETHER must look like THE STILL. A `LOOK` line names the piece and the reason. Hidden pieces (back hair, coat back) may differ.

## 5. Joints
`guess` places everything. It uses shares that hardly change between chibis:

| From chin (0) to ground (1) | | From the top of the arm (0) to the fingertips (1) | |
|---|---|---|---|
| waist | .37 | shoulder | .12 |
| hip | .49 | elbow | .45 |
| leg sockets | .53 | wrist | .72 |
| knees | .72 | | |
| ankles | .90 | **x: middle of the limb in that row** | |

Knees lie 4 to 11 px on the toe side (viewer's left) of the line from hip to ankle, or they fold backwards. The neck joint sits at the chin. `build` prints how far the knees bend while breathing, in degrees: 5 to 25 is normal, that is not the 4 to 11 px above.

Open `joints.png` (grid every 50 px, numbers every 100) and correct `character.json`:
1. Elbow and knee dots on the drawn bend, wrist dot on the cuff's edge.
2. A pink box per loose lock: its **top line** where the lock leaves the head or its neighbour, its **bottom line** at the tip, sides just past the lock. If a box takes in a piece of the crown or the ear, make it narrower. Lone strand on top: add `["ahoge","head",[x,y of its root],[x0,x1,8,y root,y tip],[-1,0.6,0.18,2.2]]` (root y larger than tip y).
3. Orange lines on the two open jacket edges.

## 6. Build
`build` also sets both soles flat on the floor and prints what it moved (`sole +13 units and +20 degrees off the floor -> +0.0`). `"soles": false` in `character.json` keeps the shoes as drawn: for high heels, tiptoe or bare hovering feet.

Outline .985 and colour 95% or better = `ok`. Under .95 = a piece is wrong or in the wrong place; open `rig_v1/rest.png`.

## 7. Look at it
`check` runs all measurements, then makes the pictures. Open them in this order:

1. `differences.png`: the places where the rig differs most from the approved picture, found by the tool, worst first. **Say for each one what is different.** Small shading differences are fine. A patch of another colour, a line, a dot row, a hole, a cut shape is a fault, also when it is small.
2. `whole.png`: approved, rig, rig blinking. Go down from crown to shoes.
3. `closeups_1.png`, `closeups_2.png`, then `all_frames.png`.

Answer each question in `questions.md` with **what you see** ("left shoulder: one line, sleeve runs under the lapel"), never with "yes". A cheaper model built a man with a bright red patch on his shaved head, passed all numbers and wrote "eyes fine, chin fine": it had only looked where the questions pointed. Look at the whole figure as somebody who has never seen it.

| You see | Setting |
|---|---|
| White collar or neck covered by a dark jacket | `collar` |
| Second shoulder line, or a pattern on the sleeve that breaks off | `sleeve: true` (set by `guess`) |
| Patch of hair colour or a wrong tone on bare head skin | `scalp: true` (set by `guess`) |
| Dark creases, dots, short lines the picture does not have | `specks: true` (set by `guess`) |
| Buttons, stitches or a pattern look rubbed out | the same setting took them for dirt. Name only the pieces it may clean: `specks: ["jacket", "legs"]` |
| Smears on a piece that was painted with other buttons, folds or shading than the picture | `own: ["body"]`: that piece keeps its own paint |
| Two shoulder lines, or the sleeve comes off, as soon as the arm swings more than 8 degrees | `sewn: 100`: the top of the sleeve stays with the chest and bends over this many pixels. Good up to about 20 degrees |
| Jacket edge beside a swinging arm has no outline | `sleeve: false`, if the resting picture still shows one shoulder line |
| Line or dots on a naked shoulder | `bare: true` (set by `guess` when it sees skin there) |
| Back hair or cloth peeking past the outline | `inside: ["back"]` |
| Skirt or shirt with a step beside the jacket | second number of `tuck` smaller: the row where it starts to show |
| Hair over a hood that should lie on top | `hood` |
| Eyes grey or see-through | `raw: ["face","blink"]`, or another key colour |
| Blue or purple rim on blond, brown or red hair | `noblue: ["hair"]` |
| Head sits beside or too far above the collar | `headfit` |
| Head looks crooked on a straight body, one eye clearly higher | `headfit` with a 7th number: degrees the whole head turns clockwise (eyes level, 3 to 6 is typical). Moving a tilted head sideways does not help |
| Lash corner or brow chopped where a lock crosses it | `lash: 26`: what the picture draws over the hair stays on top as its own thin piece and blinks along |
| Small mark on the cheek under a strand | `plainface`: [polygon, ...]: there the face painting is used as it is |
| Thin strand bitten through, or ending in a dark blob, seen best in the blink | `browhair=True`, and `plainhair`: [polygon, ...] round the strand: there the hair painting is used as it is |
| Blurred ghost line beside a thin strand | `clean_shade: true`: thin strands throw no shadow |
| One iris paler than the other in the picture | `iris`: [[box of the pale iris], [box of the good one]], each x0, x1, y0, y1; keep lid and lash out of the first box |
| Neck of a bare-necked figure stands still under a moving head | `nape` |
| Head bobs or slides | MOVE: `beats` 1, `head` under 1, `follow` about .9, `D` 2.6 or more |
| Too much, nervous | halve the size, never the time |

**Eyes and head are looked at first and last.** Crop both eyes 4x: approved picture, open, mid-motion, closed, in one sheet. Lashes and brows must be whole lines, no crumbs, no foreign rim. Then look at the whole figure small: head upright, chin over the collar. People see a wrong eye or head before anything else, and the match numbers do not (.996 with a broken lash).

**The fault is not in this table:** find out which piece carries it by opening `layers/<piece>.png`. In the painting too: paint that piece again. Only in the rig: a joint, a box or the order is wrong; else use `erase`. Still there: write it in your report as not solved, never leave it out.

One change per version, then `check` again. Three versions without progress: the painting is wrong, not the number.

## 8. Show it
You cannot watch a film? `all_frames.png` is the film: go through it row by row, head against feet, and compare the last picture with the first. Say in your report that nobody has watched it moving yet.

`preview` writes a full-colour WebP; a GIF has only 256 colours and turns eyes grey. Show it beside the approved picture and, with several characters, all of them at their real heights. First sentence: what is still not perfect. Then import: `Spine.com -i rig.json -o rig.spine -r Name` must print `Complete.`

## Settings of character.json
All numbers are pixels of `layers/still.png`, y down.

| Key | Meaning |
|---|---|
| `P`, `gy` | joints; ground line under the soles |
| `order` | pieces back to front. Arms go before or behind the clothes by themselves |
| `chest` | rows: breathing starts, full, full, ends |
| `seat`, `crotch` | rows where hip turns into legs; [x, y, slope] of the line between the legs |
| `skirt` | [row where it starts to swing, hem] |
| `opening`, `hem` | [left edge x, right edge x, softness, rows from, to]; [rows from, to] |
| `hair`, `back`, `tails`, `tie`, `bow`, `apron`, `coatback`, `goggles`, `bodys` | loose bits: [bone, parent, [joint], [x0, x1, softness, root row, tip row], [against sideways, against up-down, delay as share of the loop, degrees]]. `bodys` = things hanging on the body piece |
| `ribbon_front` | `"r"`, `"l"` or `"lr"`: tied-up tails hang behind the head, and the pale ribbon on that side is copied above the hair. Without it the head hair gets the ribbon's paint and a broken line shows in motion |
| `extras` | own pieces: `"extras": {"scarf": {"bone": "torso"}}`, text in `parts`, a place in `order`, and `"scarf": [...]` with loose bits. Bones: head, torso, hip |
| `tuck` | [piece, from row, to row]: body never sticks out past it there |
| `collar` | [piece, polygon]: light collar and neck inside it lie over that dark piece |
| `erase` | [[piece, polygon], ...]: paint to remove |
| `hood`, `inside`, `noblue`, `raw`, `sleeve`, `scalp`, `specks`, `bare`, `nape` [x0, x1, row bends, row still] | see the table above |
| `knot` | row of the tie's knot: above it only the band that the still shows |
| `sidecut`, `shaved` | polygons: hair short at the side belongs to the head; head skin taken from the still |
| `headfit` | [chin x, chin y, scale, move x, move y, [neck joint], degrees clockwise]: puts the head better on the body |
| `MOVE` | `D` length, `hx`/`hy` hip, `beats` breaths per loop, `tor`, `head` degrees, `follow` px the head goes along, `br` breath, `arm` upper, fore, hand, `blink` times, `say`/`hold` when and how long the mouth opens |

## What the tool cannot do
Hand on the hip, raised or crossed arms, a held weapon, sitting, long dresses that hide the legs, animals. For those take [parts.md](parts.md) and [rigging.md](rigging.md), build the rig yourself, and use `rig_check.py`, `rom.py` and the same questions. Walks, runs and actions: [without_a_gif.md](without_a_gif.md).
