---
name: verify-turn-360
description: Proves that a 360 turn (turnaround, rotating character) of a 2D bone rig reads as one solid 3D body. Plays the finished rig and measures neck lock on the chest, head and chest looking the same way, enough drawings, pops at swaps, surfaces that slip backwards, skull shape, holes at the collar, sliding feet and the loop, then writes proof pictures. Use after every build of a turn from animate-2d, before showing it to the person, and when someone says the turn is scary, not smooth, not 3D, not synced, the neck moves, the head floats, or asks for more frames.
---

# Verify a 360 turn

The rig is the app. The person looks at it turning, so the proof is the **finished rig being played**, never the settings or the builder's own numbers.

## Launch
Nothing to start. Python 3 with numpy, scipy, opencv-python and Pillow; the player is `spine_play.py` of the skill `animate-2d`, which must lie beside this skill's folder. A run takes one to two minutes on four cores. Work on the build in `review/`; the verifier only reads it.

## Doctor
```
python scripts/verify_turn.py doctor RIG.json
```
Must print three times `ok`. `NEEDED turn_info.json`: build again with the current `turn.py build`; it writes that file beside the rig (where neck and collar are painted, and which way each drawing looks).

## Drive
```
python scripts/verify_turn.py run RIG.json --out PROOF --ref REFERENCE.gif
python scripts/verify_turn.py run RIG.json --out PROOF_LEFT --clip TurnLeft
python scripts/verify_turn.py compare OLD.json NEW.json --out PROOF
```
Exit code 0 = all limits held, 1 = faults, 2 = cannot be tested. **Never raise a limit to get a pass.** A limit changes only when the person approved a turn that fails it, or rejected one that passes; write down which.

## Evidence
PROOF holds `report.md`, `report.json`, `turn.png`, `necks.png`, `swaps.png`, `speed.png`, `reference.png`. Then look, in this order, and write one finding per picture:
1. `necks.png`: red line = painted neck, blue = collar, one straight line in every tile. Chin, neck and bow point the same way.
2. `turn.png` against `reference.png`: every tile could be a photo of the same doll.
3. `swaps.png`: the third column is nearly black. A bright outline = the drawings do not meet.
4. `speed.png`: red and blue run together above the line.
5. The preview page at quarter speed, one full turn.

**Numbers alone are no proof.** v4 of our first turn passed every check of its time and its head was scary.

## Cleanup
Nothing keeps running. PROOF is the evidence: keep it beside the rig in `review/`, one folder per version. Delete only proof folders of builds that were never shown.

## Helpers
| Script | Does |
|---|---|
| `scripts/verify_turn.py` | `doctor`, `run`, `compare`; the only entry |
| `turn_info.json` beside the rig | written by `turn.py build`: painted angle, neck and collar of every drawing |
| `../animate-2d/scripts/spine_play.py` | draws the rig |

## What each check covers
[features/README.md](features/README.md): one file per thing the eye catches, with cause and fix.

## Learning
The person rejects a turn that passes here: that is a hole in this skill. Put their words in the right file under `features/`, add a check that **fails on the rejected rig**, and only then repair the rig. When the builder changes its slots or files, bring this skill up to date first (`/maintain-verification-skill` if you have it).
