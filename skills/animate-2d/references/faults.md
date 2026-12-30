# Fault, cause, fix

Find the row, but confirm the cause (part alone, tinted layers) before changing anything.

## Shoulder, sleeve, collar
| See | Cause | Fix |
|---|---|---|
| Legs bulge or bend like rubber, shoes point at the viewer, a standing figure slides | the clip borrows the idle's body and legs | paint a set for this move ([parts.md](parts.md)); `parts_check.py` finds it |
| Hole or second shoulder under the arm | pivot slides, body has an armhole | sew the sleeve top to the torso; closed body side |
| Far shoulder pokes out in front | far arm turns on a fixed point | slide its pivot behind the chest as it swings back |
| Sharp corner at the shoulder | body's own corner shows beside the sleeve | pull it in 1%; only the round cap draws the outline |
| Sleeve covers the collar | collar painted on the body, chest does not turn with the arm | collar piece above the sleeve **and** its corner follows the shoulder |
| Double line or extra paint under the collar | old copy still on the layer below | plain cloth under everything that moves |
| Sharp wedge on the sleeve | fold painted for another pose | repaint with soft folds |
| Pattern or line on the sleeve breaks off at the shoulder | the cloth over it was painted with its own closed shoulder and covers the sleeve | where the picture shows the sleeve, remove the cloth, not the sleeve |
| Skirt or shirt cut with a step beside the jacket | clean-up under the jacket reached too far down | stop it at the first row where the picture shows that cloth |
| Sleeve stretched | arm turns too far | turn 0.7, bend the elbow more, cap bone at 0.6 |

## Eyes, head
| See | Cause | Fix |
|---|---|---|
| Lash or brow broken into bits under the fringe | the hair piece covers a line that the picture draws over the hair | that line as its own thin piece above the hair, with a second version for the blink |
| Smudge beside a strand on the face | shadow of a strand thinner than the shadow's offset | shadow from the thick locks only |
| Dark drop at the end of a strand while the eyes are closed | the strand was cut out where it crosses a dark brow or lash | take that strand from the hair painting; always zoom on the blink, the open eye hides it |
| "Head is wrong, turned or the wrong size" | the head is tilted in the drawing and the body is not | turn the whole head (face, hair, ribbons) until the eyes are level; leave the size |

## Wrist, hand
| See | Cause | Fix |
|---|---|---|
| Wrist folded, dark crease, skin corner | weapon turned, forearm did not | move the hands so the forearm turns with it (down to the belly in a swing); under 28 degrees from the drawing |
| Hand looks back to front | palm side should show by now | another hand drawing, rolled through side and half views on the fast part of the move; [hands.md](hands.md), `hand_check.py` |
| Forearm folded into the sleeve | hands pulled to the shoulder | hands further out, elbow under 155 |

## Legs, feet
| See | Cause | Fix |
|---|---|---|
| Stiff legs | knee never straightens or folds | knee table; leg tops move under the skirt |
| Knee pinched or bulging | two blended bones | helper bones on a curve, or split the limb |
| Knee bends the wrong way | joint a few px off | move the joint, check `bendPositive` |
| Knees wobble in an idle | hip dips too far on straight legs | dip under 0.4% of the height |
| Foot slides | ankle at constant speed instead of the contact point; wrong game speed | build from the ground contact |
| Sole does not touch the floor, one shoe tilted or hanging | shoes painted in three-quarter view: heel higher than toe, far shoe higher than near one | `ground_feet.py RIG CLIP --out NEW.json`: turns each shoe flat about the ankle and sets it on the floor line. Draw a line at y = 0 and look at both shoes at 3x |
| Toe curled while standing | shoe painted at push-off | toe bone, straighten it |
| Legs look like one | same colour | far leg darker |

## Hair, cloth
| See | Cause | Fix |
|---|---|---|
| Doubled lock | painted in two layers | one layer per lock |
| Cut edge on the cheek | front piece has no finished tips | repaint whole |
| Looks like wind | swing too big | 1 to 2 degrees when calm |
| Cloth like cardboard | whole jacket moves | edges slide at the chest, hem trails on its own bone |
| Background between jacket and skirt | far panel slides at the waist too | slide at the chest only, swing inward only |
| Shirt peeks out | same outline as the jacket | 0.7% inside |
| Shadow stays behind | painted on the cloth below | see-through shade on the caster's bones |
| Looks afloat on a floor | no contact patch, or one oval on a fixed line while the far shoe is drawn higher | one patch per shoe at its own height + one soft oval, moved by the foot bones |
| Looks pasted on the background | light colour, contrast or shadow direction not the scene's | shadow in the floor's dark colour, figure 8 to 15 % toward the scene's light, only when compositing |
| Trouser leg crumples or steps at knee or ankle in a deep bend | helper knee bones not moved with the bend, or a hard border between shin and foot weights | set the five knee bones from this frame's bend, let the shin melt into the foot over about 80 px along the shin, no sideways rule |

## Timing
| See | Cause | Fix |
|---|---|---|
| Puppet | all parts turn on one frame | delays 0.04 to 0.12 s |
| Pause at the loop | GIF's own freeze; arms turn as the foot lands | even out both steps; arms 0.08 s late |
| Jump at the loop | wave count not whole; last key differs | whole waves; close the loop |
| Stutter | frame count and key steps do not divide | frames x whole number = key steps |
| Hit has no force | same speed in and out; no wind-up | strike `in`, then hold |
| Floaty | drops as slow as it rises, no settle | drop faster, add the settle |
| Attack feels late or heavy to control | slow ease into the wind-up; no point where the player may move again | jump into the wind-up; set a cancel point during the return |
| Jump in size or outline when a drawing is swapped | the two drawings differ in scale, pivot or ground line | compare the frames on both sides of every swap, also the one back to the idle; never fade two whole limbs, it doubles the outline |
| Weapon or hair cut off at the picture edge | canvas measured on the idle | measure the highest reach with the largest weapon |

## Drawing
| See | Cause | Fix |
|---|---|---|
| Specks and streaks | piece sliced and patched | paint it whole |
| Green, blue or pink rim | key leak | cut again with `perfect-cutout`; choose another key |
| Dotted outline | two outlines on nearly the same line | keep the hidden one 5 px inside |
| Holes in the preview only | the preview tool, not the rig | look in Spine before repainting |
| Face or proportions drift | GIF followed too closely | approved drawing wins |
| Repainted pieces look slightly off at rest | each painting comes back with small colour and line changes | where a piece is visible at rest and nearly equal, give it the approved picture's colours; smooth that mask, a per-pixel one leaves speckles |
| Skull cap or crown rim shows as a line | hidden edge of one hair piece lies over another | fade the hidden edge; the crown never covers skin seen in the approved picture |
| Cap, ear or blush flickers in a blink | second face painted separately | take only the eyes from it, keep the rest of the open face |
| Half an eye stays open in a blink | the eye mask is too small | mask down to the cheeks, over the whole convex face |
| Hand looks pasted on the weapon | whole hand in one slot above it | palm facing us: palm, weapon, fingers in three slots; see "Two hands on one handle" in anatomy.md (approved grip) |
| Wrist looks broken though rom.py passes | hand and sleeve drawn at different angles | paint fist to sleeve as one straight forearm |
| Repaint is worse than the first | newest version taken blindly | compare both with the approved picture, pin the better one |
| Hand or sleeve cuts through the clothes when the arm swings in | That arm lies between two pieces of clothing (under the jacket, over the skirt), or it swings into the body | Far arm behind ALL clothes, near arm in front of all. Swing an arm that hangs beside the body outward only. Look at every tenth of a second at hip height |
| A pigtail lands on the cheek when it swings in | tied-up tails drawn on top of everything | tails behind the face and hair (now the default order). The ribbon on the viewer's side stays above the hair as its own copy: `ribbon_front` |

## Before you show it
Every frame seen. Shoulders, knees, open edges, hands at 2x or more. Loop watched ten times. No loose bits. Import says `Complete.` Then list what is still not perfect, first.

## Two shoulder outlines, arm looks dislocated
A person saw it at once; no check did. The torso had been painted "without arms", so the painter closed it with its own round shoulder and outline. Lying over the far sleeve, that is a second shoulder, and raising the arm lifts the sleeve out above it.
1. Look at the approved drawing: is there a line between chest and sleeve? If the sleeve runs straight out from under a strap, collar or lapel, cut the torso's false shoulder away along that strap, so the sleeve itself is the shoulder.
2. Sew the sleeve's top to the torso bone (full at the joint, fading out over about half of the upper arm). Only the arm below it swings.
3. No shoulder shift upward in a recoil; a small push backward is enough.
4. Zoom on **both** shoulders at 3x at rest, at the highest arm and at the hit, before showing a clip. A faint doubled line at rest becomes a dislocated shoulder in the first big move.

## Arms look like stubs, wings or broken off
People called these clips "broken, squished". Nothing was squashed: no scale key, mesh numbers fine, joint check passed. The poses were wrong. A chibi arm is short, so a hand close to its shoulder folds the elbow up and out, and the arm reads as a stump.
1. **Keep a free arm long.** The hand sits at 84 % or more of the arm's length from the shoulder. If the pose wants it closer, move the hand outward, not the elbow.
2. **Elbow below the line from shoulder to hand** once the hand is raised or held out; outward only while the arm hangs. In between (hand about 50 degrees from hanging) the arm is straight, so the elbow can change side unseen.
3. **Hand on the chest:** upper arm only 7 to 14 degrees out, elbow bent 110 to 135. An upper arm at 30 or more sticks out like a wing.
4. **The far arm must be visible.** With a box or a big weapon the far elbow goes outward, away from the body, and the grip is on the far side of the thing. A glove on a box with no arm behind it looks cut off.
5. **Weapons stay above the floor** in kneeling and give poses, and never cross the face. Write weapon angles in world degrees and do not wrap them, or the weapon takes the long way round.
6. A hand behind an open jacket shows through the opening in shreds: move it out to the hip.
7. Two rigs of one character: compare the head width, scale one to the other, or the character changes size between clips.
Look at a sheet of six moments per clip of EVERY clip before sending anything; the numbers did not find one of these.
