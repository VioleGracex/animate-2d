# What to make separate

Contents: the test, hair, face, clothes, limbs, props, order, painting, enough parts per clip.

## The test
Make something its own piece if **any** answer is yes:
1. Does it move against what it lies on? (sleeve over jacket, fringe over forehead)
2. Does something slide out from behind it, or get uncovered? (shirt under an open jacket)
3. Does it swing on its own clock? (ribbon tail, braid, scabbard)
4. Must it stay on top while the thing under it moves? (collar over sleeve)
5. Will it be swapped? (outfit, weapon, eyes, mouth)

All no: leave it in. A pocket, a button row, a printed pattern ride along. Extra pieces cost painting, seams and checks, so each needs a reason. **Separate piece or only a bone?** If nothing shows behind it, a mesh with an extra bone is enough (skirt hem, cheek lock tips, belly of a sleeve).

## Hair: the biggest part of a chibi, so it sells the life
| Piece | Why | Notes |
|---|---|---|
| Back hair | behind neck, arms, collar | first in the order; painted as one closed curtain; barely moves |
| Crown with buns, braid, ears' strands | rides on the skull | no own swing except a loose braid end |
| Fringe and side locks | swing in front of the face | needs a full forehead, brows and ear painted below |
| Ponytail, twin tails, long braid | long swings | 3 to 5 bones each |
| Ahoge, loose wisps | cheap life | one bone |

One lock lives in **one** layer. Painted in two, it shows two outlines as soon as they part. Front pieces end in finished tips, never in a cut edge along the cheek.

## Face
Head with skin and plain hair-coloured base; eyes open, closed (and half for slow blinks); mouths; brows apart if she shows feelings. For small on-screen chibis whole-head swaps (open, blink, shout) work. If the head should turn a little: face features on one bone, moved a few pixels further than the skull, back hair the other way.

## Clothes
| Garment | Pieces | Why |
|---|---|---|
| Closed top | body with it painted on, **closed sides, no armhole** | an armhole shows behind a swinging arm |
| Open jacket, coat, cardigan | jacket as an empty shell, shirt complete beneath | the open edges slide when she turns, the hem trails |
| Collar, lapel, hood edge, scarf | own piece, drawn after the near sleeve | shoulder and collar meet there; it stays on the torso's bones |
| Skirt | with the body; bones for waist and hem; long or layered: front and back piece | hem opens over the step; legs show between |
| Long coat or cape | front left, front right, back; back is behind the legs | wind and stride |
| Ribbon, tie, belt end, strap, bag | own piece; loops and tails on own bones | tails swing more and later than loops |
| Sleeve with wide cuff | cuff bone, or cuff front and back piece | hand moves inside |
| Trousers | with the legs; wide ones get a hem bone | |
| Armour plates | own rigid pieces | metal must not bend |

Shadow that a moving piece casts (sleeve on jacket, fringe on forehead, open edge on shirt) = a dark see-through copy of **that piece's shape**, on the same bones, just below it. A shadow painted on the cloth beneath stays behind when the caster moves.

## Limbs
| Clip | Arms and legs |
|---|---|
| Idle, walk, small gestures (bend under about 80 degrees) | one picture per limb, bent as a mesh, helper bones at the knee |
| Run, attack, crouch, sit, fall | upper arm, forearm, hand; thigh, shin, shoe. Painted straight, round overlapping ends, outline kept on both sides of the joint |

Each leg is painted complete up to the hip, even under the skirt. Near and far limb are different paintings (thumb side, shoe side). Hands: swap pictures (relaxed, fist, grip, open). A hand on a weapon belongs to the weapon's bone. The knee is not a part; it is the round end of the thigh. (80 degrees is our own limit. Spine's advice: [cutting assets](https://en.esotericsoftware.com/blog/How-to-cut-your-assets-for-animation), [meshes at joints](https://esotericsoftware.com/forum/d/7673-best-practices-for-rigging-mesh-joints).)

## Props and creatures
Weapon alone, with its hidden handle; a slot in front and one behind the body. Tail 5 to 7 bones; wings upper, middle, tip; ears one bone each.

## Order, back to front (three-quarter view)
back hair, cape back, far arm, far leg, near leg, body or shirt, jacket shade, jacket, ribbon, sleeve shade, near arm, collar, head, fringe shade, crown, fringe. The weapon goes where the hands are.

## Painting the pieces
- One view per rig. A walk is seen more from the side than a front idle: paint its pieces over one sharp contact frame instead of bending the idle's.
- Prompt per piece: "same character, same size, same place on the canvas; ONLY the open jacket, empty, complete; flat blue #0000FF background" **and** what must not appear ("no buttons, no arms"). Blue key for blond hair and skin, green for navy, magenta for blue or grey cloth.
- Folds soft and neutral: a sharp fold fits one pose and becomes a wedge in the next. No stitching where the sleeve top slides over the jacket.
- Match each repainted piece's mean colour to the approved one, then look at it alone at 3x on a plain ground for leftovers of other parts.

### When the approved picture is small or damaged
- First make **one** clean, sharp, large redraw of it with only the damage repaired (torn muzzle, cut-off hair), and check pose and design against the original. Fit every part over that redraw, not over the small picture. Tell the person what was repaired.
- Trousers for a calm idle: one painting of both legs with two knee bones. Put each knee joint where the drawn knee is; a joint a little off bends the leg the wrong way.
- Painter keeps returning both arms? Give it a reference that shows only the wanted arm's visible bits, nothing else of the figure.
- Shaved side or undercut: let the long hair fade softly over it and keep that area rigid with the head. No hard hair edge there.
- Gun in a hand: the trigger finger is its own small piece behind the gun, or the trigger guard looks empty.
- Blink: take only the eyes from the closed-eye painting. Ears, brows and hairline change between paintings and would jump.

## Part list to show the person
| Piece | Why separate | Bones | Hidden area to paint | Key colour |
|---|---|---|---|---|

Typical count: calm idle 8 to 12 pieces, walk with an open jacket about 15, attack with split limbs 18 to 24.
