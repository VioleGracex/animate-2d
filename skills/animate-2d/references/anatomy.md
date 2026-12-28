# Body anatomy for chibi clips

A chibi is simplified, not boneless. Heads are big and limbs short, but joints sit where they sit on a person and bend the same way. Check this for every clip that moves arms, and always when hands hold something.

Contents: limits, wrist and grip, shoulder, elbow, knee and foot, neck and spine, how to look.

## Two limits, keep both
1. **The body's limit:** what a person can do.
2. **The drawing's limit:** how far one painting bends before it creases. It is usually the smaller one, and it counts from the pose that was **painted**, not from straight.

| Joint | A person (about) | One painted piece, away from its drawing | Beyond that |
|---|---|---|---|
| Wrist, bending toward palm or back | 70 each way | 28 look closely, 42 broken | turn the forearm with it, or swap the hand picture |
| Wrist, tilting to thumb or little finger | 20 to thumb, 35 to little finger | same | same |
| Elbow | 0 to 150, one way only | about 80 | split upper arm and forearm |
| Knee | 0 to 140, one way only | about 80 | split thigh and shin |
| Shoulder, arm forward and up | 170, collarbone lifts from 30 on | about 50 with a sewn sleeve | split arm, sleeve cap bone |
| Ankle | 20 up, 45 down, toes bend 60 | 45 with a toe bone | |
| Neck, tilt | 40 | 20 look, 32 broken | paint another head angle |
| Torso, bend | 30 back, 80 forward | 15 | split chest and belly |

Forearm twist (palm up to palm down, about 80 each way) **cannot** be shown by turning a flat picture: it shows another side of the hand. That always needs another hand painting: read [hands.md](hands.md), it has the set to paint, which side shows in which pose, and how to swap. `scripts/hand_check.py` finds the places where it is missing.

## Wrist and grip: the fault that slips through
A hand on a weapon follows the weapon; the forearm follows the elbow. Nothing ties the two together, so the wrist can fold right over while arm length, loop and grip are all "ok". It happened on our first bat swing: the bat turned 110 degrees, the hands went with it, the forearm did not, and the near wrist ended 105 degrees from its drawing with a black crease across it.

- **The forearm must turn with the weapon.** Rule of thumb: weapon turn minus forearm turn stays under 28 degrees. `rig_check.py` prints it per hand.
- **Get there by moving the hands, not by bending them.** To bring a raised bat round, the hands come **down to belly height and in front of the body**; elbows open, forearms sweep round. Hands left at chest height break the wrists.
- Let hips and chest take their share first: 20 to 25 degrees of the turn come from the body.
- One view of a fist covers about 90 degrees of swing. A flat or low follow-through needs a second pair of hands painted for the hit; swap them on the fastest frame, where nobody sees the change.
- Bat, sword, axe: wrists are cocked (thumb side up) in the wind-up, nearly straight at the hit, and roll over only after it.
- Two hands: both on the handle, touching or a fist apart, the top hand nearer the blade; thumbs point toward the blade; forearms do not cross through each other; both elbows stay bent.
- Fingers close round the handle: four knuckles in a row, thumb across them, no handle showing through the palm.
- Free hand: relaxed fingers curl a little, wrist hangs in line with the forearm and trails it by 5 to 15 degrees.

## Shoulder
It is a ball under a sliding collarbone. Arm lifts over 30 degrees: shoulder rises toward the ear. Arm comes forward: shoulder and chest edge come forward with it. The sleeve top never leaves the jacket.

## Elbow
Points down and out, or back; never up through the sleeve in a calm pose. Hand near the shoulder = elbow about 140; more than 155 means the forearm is folded into the upper arm. In a swing the elbow leads the hand.

## Knee and foot
Knees fold forward, toward the toes. Knee stays over the foot, not outside it. Landing: heel, sole, toe. A standing foot is flat: the whole sole lies on the floor line, both shoes on the same one, even when the drawing shows them from slightly above (`ground_feet.py --check`). Weight rests over the feet: drop a line from the head's middle, it falls between them unless she is falling or stepping.

## Neck and spine
The big head sits on a short neck, and the neck belongs to the body piece, so no gap can open under the chin. Head tilt comes with a small counter-tilt of the chest. The chest leads a turn, the head arrives late except when she looks at something: then eyes, head, chest.

## Range of motion check (run it, do not guess)
```
python scripts/rom.py RIG.json Walk Idle Swing        # or --all; add --faces right if she looks right
python scripts/rom.py RIG.json --sweep --skins outfit/denim,weapon/bat --out sweep.png
python scripts/test_rom.py RIG.json                   # after any change to the checker or its limits
```
- **When:** new rig: sweep first, before the first clip. Every clip: before the person sees it. `rig_check.py` runs the clip part by itself.
- **Judged, pass / look / fail per joint, every frame:** shoulder, elbow, wrist, neck, torso, hip, knee, ankle, toes. End of range both ways, bending the wrong way, a jump of more than 50 degrees in one frame, a joint slipping out of its place.
- **FAIL** is never shipped and never fixed by raising a limit: change the pose. **NOT JUDGED** (exit 2) is not a pass: name the bones with `--bones`.
- **Sweep** bends each joint a little both ways on the still pose. Look for creases, torn corners, gaps, shadows painted into the cloth below. Fix the piece or its weights before animating. Hands on a weapon and planted feet stay behind there, that torn end is not a fault.
- **An arm lifted out to the side** (wave, spread arms) looks like an arm swung behind the back to the check and fails as `WRONG WAY`. Look first; if it really goes sideways, run that clip with `--side near`. Never use it for a run or a swing.
- **What it cannot see:** twist (palm up or down), depth, a limb through the body, a hand painted wrong. That needs your eyes at 2x.
- Limits and their sources: `assets/rom_limits.json`.

## How to look
1. Run `rig_check.py`: joint lines first. `BROKEN WRIST`, `BACKWARDS` and `folded into itself` are never acceptable.
2. **Hands at 2x or more at the start, wind-up, fastest frame, hit, end of the follow-through.** The rest frame proves nothing.
3. On each: draw the line elbow, wrist, knuckles. Does it bend as your own arm can? Do the pose yourself with a stick.
4. A dark line, a pointed skin corner, or a cuff touching the fist means the limit was passed.

## Two hands on one handle
- Each hand is its own whole piece on its own bone along the weapon. Two fists in one painting can never be spaced, and the lower one hides half of the upper one.
- Leave a band of handle between the hands (about a fifth of a fist or more), and some handle below the lower hand.
- The handle runs through the palm, not under the fingertips: the finger curves reach a little past its far edge. If a dark rim of the handle shows beside the fingers, they look cut short. Move the weapon into the palm, 3 to 5 units on a 1250 unit figure, and measure it over the whole clip.
- Paint the far fist, wrist, cuff and sleeve as ONE straight forearm. Never join a new hand to an old sleeve: if the wrist points one way and the sleeve another, the wrist looks broken.
- **`rom.py` cannot see that fault.** It measures bending away from the drawing, so a kink inside the drawing passes. Before rigging, lay a line through wrist and forearm at rest: under 15 degrees apart. Look at the grip at 2.6x.
- When hands move apart, move the far elbow too. The forearm comes from the side to the handle (about 60 to 110 degrees between them), it does not run along it.
- **A hand on a handle is a sandwich, never one picture on top of the weapon.** Ask first which side of the hand faces the viewer:
  - Palm faces the viewer (usually the far hand): sleeve, wrist, palm and thumb BEHIND the weapon, then the weapon, then ONLY the four fingers in front. Two slots, `arm_far` and `fingers_far`, with the weapon slot between them. The handle must be seen crossing the palm, between fingertips and thumb.
  - Back of the hand faces the viewer (usually the near hand): the whole hand in front, the thumb hidden behind.
- Paint palm piece and finger piece as two whole pictures. Draw the handle as a plain bar over the reference first, at its true angle and width, so both fit. End the palm under the middle of the handle, or a lump shows beside the index finger.
- Order from the back: far arm with palm, weapon, far fingers, back hair, legs, shirt, jacket, head, front hair, near arm. The far hand is never in front of the hair or face.
- Check every weapon skin; a thicker handle needs its own offset.
