# Drawn frames instead of bones

Bones move paintings. Some moves are not moved paintings, they are **new drawings**: the body turns in depth, limbs cross and foreshorten, the outline changes completely. Forcing those into a rig costs days and still looks like paper. Then offer drawn frames: a few whole paintings of the character per move, shown one after the other with sharp cuts.

## When to offer it
Offer, with one sentence why, as soon as **two** of these are true, or after **two** rejected bone versions of the same clip:
- the body turns in depth during the move (pirouette, roll, falling over, a big swing seen from the front)
- arms or legs cross the body and point at the viewer, so nearly every piece would need another painting anyway
- the clip needs more than about three part sets, but plays short or rarely (finisher, emote, knockout, cutscene, trailer)
- cartoon timing is wanted: strong poses held, then snapped
- the clip is wanted once, not recoloured, not blended, no change of outfit or weapon

Stay with bones when it runs all the time, must be smooth or slow (idle, breathing, talking), must blend, must aim, or must work with many weapons and outfits: every outfit would need all drawings again.

A character may mix both: idle, walk and talk on bones, the spin attack as frames. Match line, head size and ground line, switch on an instant cut at a strong pose, never a fade.

How to put it to the person, with numbers for this case:
> "The spin turns the whole body, so on bones it needs about 40 new pieces and will still look flat. I suggest 8 drawn frames for this one clip (2 pictures to paint) and bones for the rest. It cannot change weapons afterwards. Which way?"

The choice is theirs: smoothness and swapping outfits against life and speed. Do not switch silently, and do not give up on bones only because a round failed for a reason that can be fixed ([faults.md](faults.md)).

## How many drawings
| Move | Drawings | Shown for |
|---|---|---|
| shake, clap, nod, laugh | 3 | 0.08 to 0.12 s each, back and forth |
| hit reaction, duck, point | 3 to 4 | the strongest one 0.3 s or more |
| jump, attack, spin | 4 to 8 | wind-up 0.15 to 0.25, fast part 0.04 to 0.08, end pose 0.3 or more |
| walk, run | 8 | even |
More drawings are not better by themselves: clear poses and uneven timing are. With a reference clip, count its **changes of drawing** and how many frames each is held, write them in a table, and copy that rhythm.

## Paint them
1. Write the frame table first: number, pose in one line, weight on which foot, hold time. Read it as black shapes: each pose clear without detail?
2. Order **3 or 4 drawings of one movement side by side in one picture**, not one picture per frame: inside one picture the generator keeps size, clothes and line the same. Say: same character, consecutive moments of ONE movement from left to right, same size, feet on the same height, wide empty gap, nothing touching or cut off, flat key colour, no motion lines.
3. Send the approved character drawing, and from the second sheet on **also the first good sheet** as "match its style, line and size exactly".
4. Longer moves: the next sheet begins with the last pose of the one before; keep the better of the two.
5. Style: flatter shading and fewer small details flicker less. Decide it once for all moves and show one finished move before painting the rest.
6. Turning round: a real front, side, back and other side. Never squeeze or rotate a flat picture to fake it. Changing sides at once may use the mirrored drawing, unless something sits on one side only (braid, one glove, two eye colours).

## Put them together
Cut every sheet out with the `perfect-cutout` skill, then:
```
python scripts/frames.py spin_a.png spin_b.png --out spin --hold 200,60,60,60,80,400
```
It finds the figures from left to right, puts all on one canvas and one ground line, lined up on the feet, and writes numbered PNGs, a sprite sheet with its numbers (`clip.json`), a GIF and `check.jpg`. `--order 1,2,3,2` reuses drawings, `--air 3:60` lifts a frame off the ground by 60 px. It never scales figures by itself; it reports a head that differs in width by more than 6 % (paint that one again, or correct a small slip with `--scale 3:0.95`).

## Look before showing
1. Play it: does the head jump, does the figure slide although the foot stands? The tool lines up on the middle between the lowest soles; when only one foot stands, correct with `--shift 3:12` until that foot stays put.
2. Same head size, hair length, clothes, colours, number of fingers in every drawing? Same hand holds the thing?
3. Each foot on the ground when it carries weight, with its own shadow under the real shoe?
4. Is there one pose held long enough to be remembered?
5. Blurring between two drawings looks like a mistake. Cut.
Show the moving GIF, not the sheet.

## Into the engine
Unity: the sheet as Sprite (Multiple) with one pivot at the feet for all, an animation clip that changes the sprite, constant keys. Spine: one slot, one attachment key per drawing; it can sit in the same skeleton as the bone clips. Trimmed sheets must keep the offsets, or the figure shakes.
