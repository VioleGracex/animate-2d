# A turn all the way round (360)

`scripts/turn.py` builds one rig that turns: a loop, one turn to each side, and an idle for every view.

**A turn is an animation, not eight pictures in a row.** Swapping whole drawings, or gliding the character sideways, gets rejected at once. While she turns, the feet step, the knees bend, the arms swing out and the hair and skirt trail behind and settle.

**And it is one solid body.** The turning axis runs up through hips, collar and neck. Three rules, each paid for with a rejected version:
1. **Neck fixed on the chest.** Only the surface slides while a body turns; its axis does not. Collar rim and neck hang on one `neck` bone.
2. **Head, chest and hips look the same way,** and have the same number of drawings that change at the same angles. 16 heads on 8 bodies disagree half of the time.
3. **22.5 degrees between two drawings at most.** 16 of the body and 16 of the head.

## 1. Sixteen views, every one in pieces
| Angle | Folder | We see |
|---|---|---|
| 0 | `front` | the approved picture |
| 45 | `frontleft` | she looks to the viewer's left |
| 90 | `left` | side view |
| 135 | `backleft` | mostly back, a sliver of cheek on the left |
| 180 | `back` | back |
| 225, 270, 315 | `backright`, `right`, `frontright` | the same on the other side |
| 22.5, 67.5, 112.5 ... | `v022`, `v067`, `v112` ... | the eight in between; paint them after the first eight, with the neighbour as style reference and a frame of a reference GIF as guide for the angle |

Do not mirror one side when something sits on one side only (braid, bag, scar, pocket). A piece of clothing that is the same left and right may be mirrored from the opposite view as a stand-in; say so when you show it.

First one whole picture per view (`still`), all at the same height and in the same style. **Look at all sixteen in a row before painting pieces:** same head size, hem height, shoe type, hair length. A view that is off stays off through everything that follows.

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

## 1b. The head: 16 whole drawings, traced from a reference turn
**A head built from the eight body views looks scary.** 45 degrees between two drawings is too far for a face: bent that much, the skull leans, the profile grows a snout, and every swap jumps. The head gets its own set of 16.

1. **Make a reference GIF first:** the approved front picture in, "only the head and shoulders, turning slowly and evenly all the way round on the spot, camera still, head stays round and the same size". Look at every frame. In a good one the face slides round the ball and disappears behind the edge, the skull keeps its width, and the profile is small and flat inside the hair.
2. Take the 16 frames nearest to 0, 22.5, 45 ... degrees. Put four at a time on one 2x2 sheet on flat green and have each sheet redrawn "as if traced: same angle, place, size and outline" in the style of the approved picture. Four to a sheet keeps size, light and colour equal.
3. **Check the angles against the guide.** The painter likes to turn "nearly front" into "front"; repaint that one alone and say what is visible (ear, which eye is narrower) and what is not (the braid on the far side).
4. Hair, face and ear stay in one picture, **without a neck**: have the finished sheet edited, "remove neck and shoulders completely, only background below the jaw and between the strands, every hair end whole". Never cut the neck off at a height: that chops the hair ends.
   **The neck is one drawing for all angles.** A neck is a cylinder and looks the same from every side: `heads/neck.png`, skin, dark line left and right, a soft chin shadow on top. It hangs on the `neck` bone. From behind it lies inside the jacket. From the front it must lie **over the back of the collar and under the front flaps**: give each front and side view a `neckline`, points read off the picture where the collar crosses the skin, and the builder cuts the neck along it. A side neck is wider than a front one: `neck_width` per view. Where the gap in the hair travels past the standing neck near the side view, `neck_steps` puts a wider neck behind the hair.
   Bodies painted with a neck: remove it above the collar line, and keep the dark line of the collar.
5. Closed eyes: have the open sheet edited, then take **only the eye area** from it. The rest of the drawing stays the open one, so nothing flickers in a blink.
6. Save as `heads/head_00.png` to `head_15.png` (and `head_00_blink.png` ...), all on one canvas size, crown at one height, turning axis at one x. Add to the settings:
```json
"heads": {"dir": "heads", "count": 16, "scale": 0.977, "axis": 300, "top": 60,
          "neck_picture": "neck.png", "neck_width": 56, "neck_up": 30, "neck": [4, 7, -3]}
```
`scale` = body units per pixel of the drawing, `axis` = x the head turns round, `top` = y of the crown, `neck_width` and `neck_up` = size of the neck and how far it reaches behind the jaw, `neck` = one number per head: how far its neck stands beside the axis in the drawing (the skull lies behind the neck, so it swings from one side to the other; keep the numbers a smooth wave). The front view still needs `hair.png` and `face.png` (they say where the head sits).

Before you show it, put the reference frames and the rig's frames at the same angles in two rows. `check` does not see an ugly head.

## 2. The settings
```json
{"name": "ruby_turn", "height": 1035, "views": [
  {"name": "front", "angle": 0, "dir": "front/layers"},
  {"name": "frontleft", "angle": 45, "dir": "frontleft/layers"}]}
```
and so on for all sixteen. Optional, whole rig: `loop_seconds` (4), `once_seconds` (2.6), `cloth` (1 = normal swing), `round` (`{"head": 0.8}`, how far the middle slides), `far_shade` (0.82). Optional, one view: `skip` (layers to leave out), `files` (`{"face": "other.png"}`), `axis` (x of the turning axis when the body is not centred on it), `joints`, `arm_layer` (`{"l": "far"}`), `far_leg`, `shift` (whole view sideways), `neckline` (`[[x, y], ...]` from the middle of the collar, y down), `neck_width`, `neck_steps` (`[[from angle, left, right], ...]`), `joints: {"collar": [x, y]}`, and for a view without its own `hair.png`: `still` (the cut-out whole figure, gives size and place) with `chin` (height of the chin in body units) once for the whole rig. `unspill: true` cleans green edges off all pieces.

## 3. Look, build, check, watch
```
python scripts/turn.py look  TURN.json --out look.png        every view put together with its joints: fix joints and views here
python scripts/turn.py build TURN.json --out review/ruby_turn_v1
python scripts/turn.py check review/ruby_turn_v1/ruby_turn.json
python scripts/web_player.py review/ruby_turn_v1/ruby_turn.json --out review/ruby_turn_v1/preview.html
```
Clips: `Turn360` (loop), `TurnLeft`, `TurnRight` (once round, from standing to standing), `Idle_<view>` for each view.

Then the skill **`verify-turn-360`**: neck lock, same direction, pops, surface that slips back, round skull, with proof pictures. `check` alone passed two versions the person rejected at first sight.

`check` finds parts that vanish, planted feet that slide, drawings that pop and a loop that jumps. `rig_check.py` and `rom.py` compare with the front picture only, so their knee and elbow messages mean nothing for a turn. Then watch it at quarter speed and at the two frames round every swap.

## How it holds together
- **Every view is bound at its own joints.** Between two views the skeleton stands between their joints, so at the swap both drawings are bent to the same body. That is why the outline hardly changes.
- **The middle slides, the edges stay.** Head, chest and skirt have bones for left edge, right edge and middle. The middle runs across while the surface turns: this reads as round.
- **The round head** (`turn_head.py`) has five rows of bones from crown to hair ends. The outline runs smoothly through all 16 outlines, the crown stays on top, and the middle slides by the amount measured between two neighbouring drawings, so eyes and strands meet at the swap. The chest is measured the same way, for buttons, seams and bow. Painted angles are never exact, so the measured ways are evened out and each drawing gets a small lasting shift instead: even speed, and still a meeting at every swap.
- **One direction.** Head and chest turn together; hips stay within two degrees. Life comes from steps, arms, hair and hem, not from a head that runs ahead.
- **Feet step.** A foot on the floor does not move and keeps its drawing. It changes view in the air.
- **Hair and hem** hang on springs, trail behind and swing past once when she stops.

## When it looks wrong
| See | Cause | Fix |
|---|---|---|
| looks like a slideshow | pictures swapped on stiff bones | this builder; never fade one drawing into the next |
| the head is scary, leans, grows a snout, turns in jerks | head taken from the eight body views | 16 whole heads traced from a reference turn (1b) |
| neck walks over the chest, head floats | neck painted on the head, collar sliding with the surface | one neck drawing on the `neck` bone, `heads.neck` per drawing |
| gap or cut beside the neck | no `neckline`, neck too narrow in the side view | `neckline`, `neck_width`, `neck_steps` |
| buttons and seams jump back at a swap | that view is painted at another angle than its number | repaint the view; the builder only evens out small errors |
| head and chest not synced | other angle or other number of drawings | 16 and 16, no leading head |
| arm or face missing in back views | the piece was not painted, or lies behind the jacket | paint it; in back views arms lie on top of the jacket |
| dark hole at the shoulder | armhole painted on the jacket | repaint the jacket with a closed shoulder |
| one view jumps in size | that view was painted at another scale | repaint the view; do not stretch it |
| neck or skirt jumps at one swap | joints of one view sit wrong | `look`, then `joints` for this view |
| shoes slide | feet moved by hand afterwards | build again; feet are planned by the builder |

## Tested on
One chibi girl with bob hair, open jacket, bow, skirt and tights, in Unity and in our own player. Not tested: long coats, tails, wings, weapons in the hand, tall figures. Say so before you start one of these. Walking while turning is not included.
