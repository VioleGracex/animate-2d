# Hands: one hand, several drawings

A person about a waving girl: "Can hands rotate like that?" The hanging hand had simply been turned upside down with the arm, so the viewer saw the back of the hand and the thumb on the outside.

## Why turning the picture is not enough
A joint turning **in the picture plane** (shoulder, elbow seen from the side, wrist tilt) may turn the picture. A **forearm rolling round its own length** (about 80 degrees each way) shows another side of the hand: that is a new drawing, never a rotation. Raising an arm nearly always rolls the forearm.
Toon Boom's cut-out guide works the same way: several hand drawings live on the hand layer, are swapped by exposure, and exist "to allow for quick hand rotations" ([About swapping drawings](https://docs.toonboom.com/help/harmony-21/premium/cut-out-animation/about-swap-drawing.html)). Unity's 2D guide lets one hand bone drive side, front and back hands ([How to animate 2D characters](https://learn.unity.com/article/how-to-animate-2d-characters)). Spine does not choose the drawing by itself; it is keyed as an attachment per clip ([Spine forum](https://en.esotericsoftware.com/forum/d/14363)).

## Which side shows (viewer's eyes)
| Pose | Drawing | Thumb |
|---|---|---|
| Arm hangs beside the body | rest (back or thumb side) | toward the front |
| Wave, stop, startled, hands up | **palm** | toward the head |
| Explaining, arms out for balance, shrug | **half** turned palm | up or toward the head |
| Hand on own chest, chin, belly, hip | **relaxed, back** seen | up |
| Hands over the head, ducking | **back** | toward the face |
| Cheer with raised fists | **fist, palm side** | across the fingers, toward the head |
| Fist forward, stamping, running | **fist, back** | up |
| Pointing up or away | **point, back** | toward the head |
Test for left and right: hold up your own hand. A left hand with its palm to the viewer has its thumb on the viewer's LEFT; its back has the thumb on the viewer's RIGHT. The right hand is the mirror picture.

## The set to paint (one sheet per character, one hand; mirror it for the other)
palm, half (45 degrees), side (thumb side), back, fist palm side, fist back, point, relaxed. All upright, same scale, on a key colour. Characters with something on one hand only (watch, plaster) need the other hand painted too.

**Check every drawing's thumb before cutting.** Picture generators draw the palm views right but often paint fist, pointing and relaxed hands seen from the back as the OTHER hand: 14 of 21 on our first seven sheets. For a left hand: palm side = thumb on the viewer's left, back = thumb on the viewer's right. A wrong one is only mirrored, no new picture needed (list it by name in the build script). Bare hands also need the character's own skin colour: match the typical light skin tone of the approved arm.

## Where to change it
At a natural edge: sleeve cuff, glove edge, bracelet. `under`: the hand slides behind the cuff. `over`: the glove or wrap lies on the bare arm. The approved arm stays untouched for the hanging hand; for all other views the arm slot shows the same picture without the hand and a slot `hand_<side>` beside it shows the view. Weight the hand's wrist end to the forearm bone and its fingers to the hand bone.

## How to key it
- Swaps are instant keys, never fades.
- **Roll through the drawings in order**: rest, side, half, palm (and back). About 0.045 s each, in the middle of the arm's move, when it is fastest. Rest straight to palm looks like a flicker.
- Fist and open hand: relaxed between them when seen from the back; side between hanging and a palm-side fist.
- Once up, keep the drawing. A wave moves the elbow, the hand trails 5 to 10 degrees; it does not change drawings every swing.
- Change back on the way down, not after the arm has landed.

## Raised arm, three more things to look at
- The sleeve's shade belongs to the hanging arm. Hide its slot while the arm is up, or it floats beside the elbow.
- Forearm folded more than about 80 degrees from its drawing tears the inside of the elbow. Lift the upper arm more and fold less: the hand ends equally high.
- Keep the raised hand clear of braids and side hair. If it must pass there, decide its layer on purpose.
- Test the swap with plain coloured stand-in hands before the art exists: size, thumb side, order and cuff show at once.

## Check
`python scripts/hand_check.py RIG.json [Clip ...]` lists every moment where the hanging hand is shown on a raised or folded forearm (FAULT), and swaps that skip a view or last under one frame (LOOK). `rom.py` cannot see any of this. Then look at each raised hand at 2x: count thumb and fingers, thumb side, wrist width, cuff edge.

## Weapons in painted hands
Paint the weapon alone, lying flat, with the grip free. Then:
- **One hand:** the weapon hangs on its own bone in the middle of the closed fist, drawn just behind the hand layer. State where the fist is and which way the weapon points; let a solver find shoulder, elbow and wrist. The handle must lie across the palm: turn the wrist at most about 30 degrees, the rest is the weapon slanting in the grip.
- **Two hands:** the weapon hangs on the torso and both arms reach for its grips again on EVERY frame. Two hands keyed separately always slip.
- **Far arm:** its shoulder was painted to be hidden. Put the sleeve behind the body, only the fist in front of the weapon, elbow tucked in behind the body. Brought to the front it shows a dark oval at the armpit.
- **Let the solver report** how far a fist misses its grip. Over 15 px means a hand floating beside the weapon: move the weapon, not the arm.
- **Hose, strap, cable:** a mesh on a chain of bones laid along a curve from grip to socket, recomputed every frame.
- **Strikes** take 0.12 s or more from wind-up to hit; a shoulder that turns over 60 degrees in one frame reads as a jump. Wind up beside the head, not above it: a chibi arm is too short.
- **Kneeling:** tip the back foot onto its toes (about 40 degrees), or the ankle bends back on itself.

## Arm swung across the body
The resting arm drawing is trimmed at the shoulder so it melts into the cloth. Swung forward more than about 16 degrees, that trimmed top turns into view: no ink line and a sharp spike. Keep the untrimmed painting with its round inked top as a second attachment (`whole`) on the same bones and swap at once when the angle passes 16.
Bare shoulders have no inked top at all: let the elbow do the reaching (upper arm at most about 55 degrees forward) and trim the body's own shoulder stump where the arm leaves it.
Always zoom on the shoulder at the furthest reach; the joint check passes and still shows none of this.

## Falling and lying
Turn the hip bone, not the root, so the feet can slide out by themselves. The near arm must land along the body: an arm that points down in the standing body points into the floor when it lies.
