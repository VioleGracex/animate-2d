# Without a GIF: build the motion

For breathing, blinking and small loose parts, or when there is nothing to look at: otherwise [make_the_gif.md](make_the_gif.md) comes first.

Contents: how to think, what makes it alive, idle, battle idle, walk, run, actions, personality, loose parts.

Sizes are for a figure 1000 px tall; scale them. **(m)** = measured on our approved or tested clips. Everything else is a starting value: try it, look, change.

## Think it through first
Four sentences before any key: What does she want? Where is her weight, and where does it go? What moves **first** and what is dragged along? What does she look like in the one frame a player remembers? Act the move yourself with a clock. Draw or describe 4 to 6 key poses that read as black shapes: a chibi's arms are short and vanish in front of the big head and body, so push hands clear of the outline.

## What makes a chibi feel alive
1. **She breathes from the hip up,** and the parts arrive one after the other: hip, chest, head, arms, hair (0.04 to 0.12 s apart). Everything on one frame = puppet. `rig_check.py` counts it.
2. **The head is heavy.** It is a third or more of her: it lags at the start, nods over at the stop, and turns little. Small head tilt reads more than a big arm wave.
3. **Down is weight, up is effort.** Drops quicker than rises. Knees give on every landing.
4. **Nothing is mirrored.** Left and right differ in size and delay; the weight rests on one leg.
5. **Eyes live.** Blink 0.1 to 0.15 s, every 2 to 6 s, never evenly; sometimes double; blink on a quick head turn.
6. **Holds move.** A held pose drifts 1 to 2 px or degrees.
7. **Quiet leads, loose follows.** Hair and cloth swing because the body moved, not on their own.
8. **Less than you think** for calm clips, **more than you think** for hits.

## Idle, relaxed (2.4 to 3 s): `assets/idle.json`
| Part | Size | Delay (share of the loop) |
|---|---|---|
| Hip sideways | 5 each way (m): a calm idle is mostly a slow shift of weight | 0 |
| Hip up and down | 1 to 1.5 (m), twice per loop, resting 3 **below** the drawing | .1 |
| Torso | 0.5 to 1 degree, height ± 0.6% | .1 to .3 |
| Head | 1.3 to 1.8 degrees each way (m) | .18 |
| Upper arms, forearms, hands | 2 to 6, 1.5 to 2, 1 degrees each way (m) | .12, .18, .24 |
| Hair | 1 each way (m) | swings by itself |
Feet do not move at all. Add one small event every second or third loop as its own clip (look aside, shift weight, touch hair) so the loop is not noticed.

## Battle idle (1.6 to 2.4 s)
Knees bent, chest towards the enemy, weapon alive. Hip 8 each way up and down and 6 sideways (m), shins about 15 degrees each way (m), weapon tip 2 to 4 degrees late by .1, hair about 7 each way (m). Weight on the balls of the feet: bounce from the knees, soles flat.

## Walk (1.0 to 1.15 s for two steps)
On its own painted set, never on the standing one ([parts.md](parts.md), "A part set for every move"). The same goes for run, battle idle and actions.
Phase 0 = this foot's heel touches. The other foot is half a cycle later. Knee and sole (m).

| Phase | 0 | .09 | .2 | .34 | .45 | .56 | .75 | .95 |
|---|---|---|---|---|---|---|---|---|
| Knee bend, degrees | 8 | 18 | 13 | 8 | 14 | 36 | 60 to 75 | 10 |
| Sole angle (+ = toe down) | -15 | -2 | 0 | 3 | 18 | 46 | 50 | -13 |
| Foot | heel lands | flat | flat | heel starts to lift | on toes | leaves | passes | reaches |

- On the ground the **contact point** (heel, sole, toe), not the ankle, moves back at one constant speed: stride length divided by cycle time. The game must move her exactly that fast.
- Body lowest just after contact, highest as the legs pass: 10 each way, twice per cycle (m).
- Arms against the legs, 0.08 s late; shoulder turns less than you think, elbow bends more when the hand comes forward. The near shoulder comes forward with the chest, 1.5 to 2.5% of the height at the open jacket edge.
- Hair 1 to 2 degrees, ribbon 3 to 4, jacket hem 3 to 4 each way.

## Run (0.5 to 0.65 s)
Lean 8 to 15 degrees, both feet off the ground twice per cycle, foot down about a third of the time, knee up to 100, elbows about 90, body up and down 25 to 35. Hair and cloth stream back and bob. Split limbs.

## Actions: `assets/swing.json`
| Beat | Time | Ease in recipe | Do |
|---|---|---|---|
| Wind-up | 0.2 to 0.35 s | both | go **against** the hit: weight on the back foot, chest turned away, hip down |
| Hold | 0.05 to 0.1 | line, drifting | lets the player read it |
| Strike | 0.06 to 0.12 | **in** (arrives fast) | hip leads, then chest, then arm, then weapon |
| Overshoot | 0.08 to 0.1 | **out** | 10 to 15% past the hit |
| Hold on the hit | 0.1 to 0.15 | line | the picture people remember; engine adds the stop, shake, flash |
| Recover | 0.3 to 0.45 | both | weight first, weapon last, back on the idle's pose |

- **Hurt** (0.4 to 0.6 s): full pose in 0.05 s, head snaps later than the chest, step or knee dip, slow return. No wind-up.
- **Down** (0.9 to 1.3 s): knees go, hip falls (ease in), body lands, one small bounce, hair and arms land 0.05 to 0.1 s later, end on a held, still pose.
- **Cast or skill:** hands gather in to the chest, rise, short hold, throw open; hair and hem lift during the hold.
- **Cheer:** crouch, jump with arms up (`over`), land with knee give, tiny second hop.
- Weight: heavy weapon = longer wind-up, body moves before it, big drag after. Light = short everything.

**For a game, the attack must also answer the button** (start values, tune in play):
- **Agree on four numbers first:** idle pose, hit pose, time of the hit, time from which the player may move again.
- **The first frame after the button already looks different.** Jump into the wind-up, then hold it; do not ease slowly into it.
- **The hit lands early:** in the first third or quarter of the clip, a light attack in the first fifth. The rest is follow-through, and because it is on screen longest it decides how the attack feels.
- **Do not hurry back to the idle.** Show what was just done, return on another path than the way in, and look ready to move from the cancel point on.
- **Judge the hit pose as a black silhouette at real game size.** Arm or weapon lost inside the body: change the pose. Twist the chest, avoid left-right symmetry, go further than feels right.
- **The first hurt frame is held by the engine's stop,** so make it extreme and unlike the idle.

Ideas from [sakurai-skill](https://github.com/kociden/sakurai-skill) (CC-BY-4.0, kociden: notes on Masahiro Sakurai's videos), in our own words.

**Wrists:** the weapon may turn only as far as the forearms turn with it, so in a swing the hands travel down and across the belly ([anatomy.md](anatomy.md)); `assets/swing.json` shows such a path, 27 degrees at most.

**A full swing needs a second pair of arms**. From ready to hit the weapon turns 110 to 130 degrees, one painted wrist takes about 40. So:
1. Animate body and weapon first, arms hidden. Render the hit frame large on green, weapon and front fingers in place.
2. Have both arms painted onto that frame, then each arm lifted out alone and whole. If the painter mixes them up, give it a reference where only that arm is left.
3. Give the hit arms their own bones and IK (`hit_up_`, `hit_fore_`, target `hit_wrist_` under the hand) and bind them in the pose of the hit, so they are not stretched there. Fingers over the handle stay the same picture.
4. Swap in the middle of the fast turn, where both wrists are equally bent, both ways; the weapon must pass that angle in 2 to 4 frames, also on the way back.
5. Feet: sit back on the rear leg, lift the front foot, step into the hit. A foot moves sideways only while it is in the air.
6. Check with `rig_check.py --oneshot`: it judges only the arms on screen, measures each wrist against its own painting, and finds sliding feet.

**A level swing round the body** (bat, sword, axe; tested with a bat): turning the weapon flat on the screen always looks like a chop. Think of it in space:
1. Give the weapon a direction with three numbers per key: right, up, **towards the viewer**. Path: up behind the head, out to one side, at the viewer, out to the other side, up behind the head again. Smooth the three numbers, then make their length 1.
2. Per key: turn on screen = angle of right and up; a point at distance d along the weapon sits at d x (length of right and up) x k and is k times as thick, with k = 1500 / (1500 - d x towards). Hang the weapon on eight or nine small bones in a row, so the near end grows. A round end face, squeezed by "towards", shows when it points at the viewer.
3. The hands ride on the same rule, so they move together when the weapon points at us.
4. Turning the body needs a second pair of arms. The mirrored paintings of guard and stretched pose do it: mirror them about the middle between the shoulders, swap which hand is on top, and change over on the frame where the weapon points at the viewer. The far elbow points outward in front of the body.
5. Weapon behind the head before and after, in front of the body in between: two slots.
6. Times: load 0.4 s, sweep from side to side 0.12 s, wrap 0.2 s, hold 0.3 s, back the same way about twice as slowly.
While the weapon points at the viewer, wrist and elbow angles measured on the flat picture mean nothing: judge those frames by eye. In the load and in the held end pose the checks do count.

**Hurt** (battle rig, 0.75 s): hip back 50 and down 26, torso 14 degrees away from the hit, head 12 and 0.03 s later, all within 0.12 s; hold to 0.3; the rear foot steps back 34 in the air, the front foot tips on its heel; small lean past the pose at 0.62, then still. Eyes squeezed shut and teeth clenched only while she is hit.

**Pistol shot, two hands** (1.3 s, shot at 0.42):
1. Aim 0.24 s: hip forward 9 and down 9, torso 2.5 degrees in, chin down 5, gun up 13; eyes narrowed, looking **at the target**. Hold still to 0.42.
2. Kick within 0.05 s: muzzle up 17 to 20 degrees, gun back 23 and up 13 more, torso 6 degrees back, hips 0.025 s and head 0.035 s later. No blink, or he looks like an amateur.
3. Slide back is a second painting of the whole gun, shown 0.02 to 0.08 s after the shot.
4. Muzzle comes down to 0.7, 2 degrees too far, back on the target at 0.82, then the idle pose at 1.3.
5. Flash, smoke and cartridge are effects: give the rig an event `fire` and a bone `muzzle`.
6. The far shoulder decides whether it looks real: see "Two shoulder outlines" in [faults.md](faults.md).

**Knocked out, kneeling on the weapon, tested** (1.5 s + a breathing loop):
1. Order of events: flinch, weapon sinks forward, its end hits the ground, **then** the knees give. The fall itself takes 0.24 s, one bounce of 10, the head nods after it.
2. A planted weapon is keyed in the **world**, not on the chest: place its end on the ground line and work the bone back from there every frame, or it slides when she breathes.
3. No standing leg folds into a kneel (over 80 degrees per painting). Paint kneeling legs whole up to the waistband and swap them halfway through the fall; thigh tops follow the hip, shins a ground bone.
4. The weapon turns about 190 degrees, so it takes three pairs of arms: ready, stretched (from the swing), leaning. Swap only on fast frames.
5. Keep hands below the chin: tilt the weapon and let the hands slip down the handle as her weight comes on. An arm across the mouth hides the acting.
6. Lifting an arm out: when two hands touch, the painter keeps both. Give it a reference where everything but that arm is already key colour, and **no second picture** of the whole figure, or it copies the other arm back. Then one more pass: "close the outline", because the cut reference has none on that side.
7. New expression: paste only eyes, brows and mouth of the new painting onto the approved face, so skull, ear and blush cannot flicker.

Check the grip: arms that cannot reach the weapon show up as a FAULT in `rig_check.py`. Move the weapon nearer or the chest further, never stretch the arm.

## Personality from the same skeleton
| Kind | Change |
|---|---|
| Calm, kind | slow, small, head tilts, hands low and open |
| Proud, tyrant | chest up, chin up, slow and late reactions, long holds |
| Shy | hands together, head down 3 to 5 degrees, quick small moves, looks away |
| Energetic | fast up, bouncy down, `over` on arrivals, short holds |
| Tired, wounded | longer lows, uneven breath, one side carries the weight |
| Giant | everything 1.5 to 2 times slower, long drag, tiny head movement |

## Loose parts
`loose` in a recipe gives each part a swing driven by how its root really moves. Starting values:
| Part | length | hz | damp | follow | max |
|---|---|---|---|---|---|
| Fringe | 90 | 3 | .35 | 1 | 2 |
| Side lock | 90 to 120 | 2.2 | .28 | 1 | 3 calm, 12 action |
| Ponytail, per bone | 80 | 1.8, lower towards the tip | .22 | .8 | 6, 20 |
| Ribbon tail | 60 | 2.7 | .28 | .6 | 5, 15 |
| Jacket hem, skirt hem | 120 | 2 to 2.6 | .33 | .6 | 4, 8 |
| Earring, charm | 30 | 3.5 | .15 | 0 | 15 |
Look at the printed range and turn `gain` until it fits. Parts next to each other get different hz, or they swing like one board. Long hair: root small, tip larger and later.

## Standing idles: what people corrected
- **Heads go with the body**, the same way as the hip and a little late, tilt about 1 degree or less. A head that slides against the body looks like a bobblehead.
- **One breath per loop** of 2.6 s or more. Two breaths in 2.2 s made the head bob.
- **A bare neck bends**: its top follows the head, its foot stays in the collar (`nape` in `stand.py`). A stiff neck under a moving head looks detached.
- **Mouth closed while idle, and it may open for a moment.** Nobody holds an open grin all the time. Closed, half open, open are separate small pieces over the face, so blinking stays free: closed for a breath and a half, half open about 0.1 s, open under a second, back the same way.
- **Never draw a mouth with code.** A plain curved line was rejected as creepy (26 Dec). Have every mouth painted as an edit of the bald head, with an approved resting face as second picture. What a good closed chibi mouth looks like, measured on approved art: narrower than one eye; two short thin strokes, darkest at the corners, fading out in the middle; a hint of shadow under the lip; a little nearer to the nose than to the chin; no teeth. **Flat, never a U:** almost a straight level line, corners a hair higher at most; a deep curve was rejected twice ("too curved, looks awful"). Friendliness comes from the eyes and brows. Size follows the mood: calm or shy small, loud and cheerful bigger. Set it beside the original face at 3x before anyone sees it.
- **Fringe tips round the eyes:** on any key colour the cutter chops thin tips and leaves green, blue or purple specks beside the eyes. Take the paint for hair over the face from the approved still. Round the eyes themselves do not: the still's lashes, or the eye seen through a lock, stick to the hair and stay behind in a blink. There use the colour of the same lock higher up. Where hair is painted over a hood or collar that lies on top in the still, the still decides (`hood` in `stand.py`).
- **Show eyes in full colour.** A GIF has 256 colours; small bright irises turn grey and blocky. Show a lossless animated WebP at double size, and compare still, rig and preview at 3x, open AND blinking, before blaming or trusting the rig.
- **Real heights side by side** before showing anyone; the head sits over the collar, not beside the neck.
- **Shirt collar over the jacket**, tie band under the collar, and no doubled line where an arm meets a bare shoulder.
- **Key colour in the design** (blue eyes on a blue background): put the painting's own colour back inside the face and check the eyes, open and blinking.
- **GIF colours lie.** 255 colours drop small ones: a yellow banana turned skin-coloured. Build the palette so small coloured things count, and compare with the rig before judging colour.
