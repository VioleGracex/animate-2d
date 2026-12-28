# A turn all the way round (360)

`scripts/turn.py` builds one rig that turns: a loop, one turn to each side, and an idle for every view.

**A turn is an animation, not eight pictures in a row.** Swapping whole drawings, or gliding the character sideways, gets rejected at once. While she turns, the head leads, the feet step, the knees bend, the arms swing out and the hair and skirt trail behind and settle.

## 1. Eight views, every one in pieces
| Angle | Folder | We see |
|---|---|---|
| 0 | `front` | the approved picture |
| 45 | `frontleft` | she looks to the viewer's left |
| 90 | `left` | side view |
| 135 | `backleft` | mostly back, a sliver of cheek on the left |
| 180 | `back` | back |
| 225, 270, 315 | `backright`, `right`, `frontright` | the same on the other side |

Do not mirror one side when something sits on one side only (braid, bag, scar, pocket).

First one whole picture per view (`still`), all at the same height and in the same style. **Look at all eight in a row before painting pieces:** same head size, hem height, shoe type, hair length. A view that is off stays off through everything that follows.

Then the pieces of each view, painted whole and in place, cut with `perfect-cutout`, transparent PNG on the canvas of that view:

| File | Front views | Side views | Back views |
|---|---|---|---|
| `face.png` (bald head, neck, ear) | with eyes, plus `blink.png` | one eye, plus `blink.png` | **needed too:** the sliver of cheek and the ear, no eye |
| `hair.png` | yes | yes | yes, over everything |
| `back.png` (hair behind the head) | if the character has it | same | no |
| `body.png` (shirt, skirt) | closed, no armholes | same | same |
| `jacket.png` | yes | near half, **shoulder closed, no armhole** | yes |
| `jacket_far.png` | no | the far front edge that shows behind the shirt | no |
| `bow.png` | yes | yes | no |
| `arms.png`, or `arm_l.png` and `arm_r.png` | both | the near one is enough | both |
| `legs.png`, or `leg_l.png` and `leg_r.png` | both | one near leg alone, whole | both |

Missing in a side view: the far arm is hidden behind the body, the far leg is a darker copy of the near one.

Prompt that kept every piece in its place (still as reference picture):
> BACKGROUND: one perfectly flat pure green #00FF00. Edit the picture: this is one LAYER for a 2D puppet of the same girl in exact side view. The new picture shows ONLY [piece]. Everything else is erased to the flat background colour. What stays keeps EXACTLY its place in the frame, size, angle, line thickness, colours and shading, as if traced. Where something covered it, the hidden part is painted complete with a clean closed dark outline. [What must not be there.]

Two that go wrong: side-view legs come back as a pair (ask for ONE leg, one shoe), jackets come back with a dark armhole (ask for smooth closed cloth).

## 2. The settings
```json
{"name": "ruby_turn", "height": 1035, "views": [
  {"name": "front", "angle": 0, "dir": "front/layers"},
  {"name": "frontleft", "angle": 45, "dir": "frontleft/layers"}]}
```
and so on for all eight. Optional, whole rig: `loop_seconds` (4), `once_seconds` (2.6), `cloth` (1 = normal swing), `round` (`{"head": 0.8}`, how far the middle slides), `far_shade` (0.82). Optional, one view: `skip` (layers to leave out), `files` (`{"face": "other.png"}`), `axis` (x of the turning axis when the body is not centred on it), `joints`, `arm_layer` (`{"l": "far"}`), `far_leg`.

## 3. Look, build, check, watch
```
python scripts/turn.py look  TURN.json --out look.png        every view put together with its joints: fix joints and views here
python scripts/turn.py build TURN.json --out review/ruby_turn_v1
python scripts/turn.py check review/ruby_turn_v1/ruby_turn.json
python scripts/web_player.py review/ruby_turn_v1/ruby_turn.json --out review/ruby_turn_v1/preview.html
```
Clips: `Turn360` (loop), `TurnLeft`, `TurnRight` (once round, from standing to standing), `Idle_<view>` for each view.

`check` finds parts that vanish, planted feet that slide, drawings that pop and a loop that jumps. `rig_check.py` and `rom.py` compare with the front picture only, so their knee and elbow messages mean nothing for a turn. Then watch it at quarter speed and at the two frames round every swap.

## How it holds together
- **Every view is bound at its own joints.** Between two views the skeleton stands between their joints, so at the swap both drawings are bent to the same body. That is why the outline hardly changes.
- **The middle slides, the edges stay.** Head, chest and skirt have bones for left edge, right edge and middle. The middle runs across while the surface turns: this reads as round.
- **Own angles.** Head first, then chest, hips, feet. The pieces do not all change drawing on the same frame.
- **Feet step.** A foot on the floor does not move and keeps its drawing. It changes view in the air.
- **Hair and hem** hang on springs, trail behind and swing past once when she stops.

## When it looks wrong
| See | Cause | Fix |
|---|---|---|
| looks like a slideshow | pictures swapped on stiff bones | this builder; never fade one drawing into the next |
| arm or face missing in back views | the piece was not painted, or lies behind the jacket | paint it; in back views arms lie on top of the jacket |
| dark hole at the shoulder | armhole painted on the jacket | repaint the jacket with a closed shoulder |
| one view jumps in size | that view was painted at another scale | repaint the view; do not stretch it |
| neck or skirt jumps at one swap | joints of one view sit wrong | `look`, then `joints` for this view |
| shoes slide | feet moved by hand afterwards | build again; feet are planned by the builder |

## Tested on
One chibi girl with bob hair, open jacket, bow, skirt and tights, in Unity and in our own player. Not tested: long coats, tails, wings, weapons in the hand, tall figures. Say so before you start one of these. Walking while turning is not included.
