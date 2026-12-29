# The motion reference: look first, make a GIF only when needed

Do not guess how a character moves. Guessed clips came back as "worms", "trash", "horrible"; a clip read from a moving reference did not. So every clip starts from something you can **look at**. That need not be a new GIF: generated GIFs cost quota (accounts run dry for hours), time and rounds of remaking.

Learned from 440 GIFs for 13 chibi characters (Dec 2026): about 120 were rejected, a little over half of those by `gif_check.py`'s kind of test, the rest only by eye. Not proven yet: how well bones built from this batch match them.

## 1. What is there already?
Before spending anything, look through what the project has, newest and approved first:

| Reference | Good for |
|---|---|
| an approved clip of the same character (bones or frames) | the same family: walk to run, one attack to the next, hurt to knocked down |
| the same move of **another** character of similar build | weight, timing, order of parts. Change the acting: the shy one does not cheer like the loud one |
| earlier GIFs, also rejected ones | a clip rejected for its drawing or a cut edge can still show perfect motion |
| drawn frame sheets, key poses, videos, game captures, turnarounds made earlier | key poses and what the body looks like from that side |
| a video or clip the person likes or has the right to use | timing and poses; never copy its character |

Look at the candidate moving and as a sheet (`gif_check.py CLIP --sheet s.jpg`, `spine_play.py` for a rig) and answer three questions in writing: does it show **this** move, from **this** side, with a body that moves alike? Three times yes: use it. Two: use it and name what you must add yourself. Fewer: it is no reference.

Then tell the person in two lines what you found and what you will use, for example: "Her swing and the mechanic's wrench hit are both approved; I'll take the timing from the wrench and the bat grip from her swing. No new GIF needed." They may also point to something you made before ("use the dance from the video"): review that first, with the same three questions, and say honestly if it does not fit.

## 2. Is a new GIF worth it?
Make one when **the person asks for it**, or when nothing fits **and** a GIF is likely to work:

| Likely to work | Poor bet |
|---|---|
| one figure, one move, 1 to 3 seconds | several figures, long sequences, exact timing to music |
| everyday or clear action: walk, wave, swing, fall | very small motion (breathing, blinking): recipes do it better |
| the drawing already shows most of what moves | hands doing fine work, exact contact with things, many props |
| | a clip the service has refused, or that failed three times with changed texts |

For a poor bet choose another way: recipes ([without_a_gif.md](without_a_gif.md)), a sheet of 4 key poses painted once, or drawn frames ([drawn_frames.md](drawn_frames.md)). For many clips at once, first name the number and what each needs ("12 clips: 7 have a reference, 5 need a GIF"), make **one**, judge it, then the rest. If the person asked for GIFs of everything, do that, without arguing.

## 3. Order of work
1. List every clip: free moves, weapon moves, enemy moves, and beside each its reference: found, or GIF. The list is the plan and the review page.
2. One character at a time, so a finished one can be reviewed while the next is made.
3. For each GIF: `gif_check.py`, then your eyes on the sheet, then keep or remake with a **changed text**. The same text gives the same fault again. After three tries change the picture, or the way. The person says yes to the reference before bones start.
4. One page with all GIFs, play on hover only (hundreds at once choke the browser), OK / Redo / note for each, answers that can be copied.
5. Rejected ones go to `rejected/`, never deleted: they are the examples for the next text.

```
python scripts/gif_check.py *.gif --ref standing.png --sheet all.jpg      add --moves for knocked down, sit, get up
python scripts/gif_check.py tired.gif --loop tired_loop.gif --from 8      a calm loop that first has to get into its pose
```

## The first picture decides most of it
| Do | Because |
|---|---|
| Send the approved drawing, whole, on a flat colour that is not in it, as "the first frame" | the generator keeps what it sees and invents what you describe |
| Fill about 60 to 80 % of the height, less for jumps, swings and reaches | being cut at an edge was the most common fault by far (about 6 of 10 automatic rejects) |
| Tall picture for standing and walking; **wide** for long weapons, reaches, falls | a bat brought round to the front left the tall picture every time, and passed at once in the wide one |
| Start walks and runs from a painted step, not from standing | otherwise half the clip is getting going |
| Start a clip where the clip before it ends: getting up from the last knocked-down frame, a shot from the last aiming frame | a shot started from "ready" fired the wrong way |
| For start, stop, draw and get up, send a second picture: "the LAST frame" | without it legs grow and the end pose does not fit the next clip |
| Weapon hidden at the start of "draw" | else it is already in the hand |

## The text
Say in this order: first frame is the picture; keep the look (name hair length, clothes, weapon); the move in 3 to 5 beats; acting; framing; facing; anatomy; body only; background.
- **Which way it faces is per character.** Heroes looked left, enemies stood on the other side and looked right. With "toward the left" copied to all, an enemy reached away from its victim. Check the first frame, write the side in, and check the reach on the sheet.
- **Hair length in words with a limit** ("ends at the shoulders"), or it grows and gains a second braid.
- **Say what each hand does** when something is held: which one lets go, where the thing stays, that it ends in both hands. Unsaid, the weapon jumps from hand to hand, doubles or vanishes.
- **Say how a thing is worn.** "Lifts the stop sign" of a giant with signs strapped to his forearms produced a second sign on a pole. Better: "lifts the forearm with the sign strapped to it; exactly two signs; nothing in the fists".
- **Small words, small moves.** "Jump" made her 1.6 times as tall; "a small hop, soles a hand's width off the ground, legs stay short" worked.
- **Words that bring effects:** hit, impact, brake, breath, shake, tremble. They draw stars, dust, steam and shake lines even when forbidden. Describe the body instead: "stops, leans back, settles". Shake lines round a stunned enemy came back even so: ignore them, they never go into the rig.
- **Character in the acting line,** not only the emotion: the same "happy" for a big quiet man and a bubbly girl must be two moves. Men get their own poses, not the girl's.
- **If the service refuses a clip** (a figure that looks like a child in a fight), stop. No rewording to slip through and no second account. Tell the person and offer a grown-up design, or key that clip by hand.

## Judge: what only eyes find
Ten frames in a row for each clip, large enough to see the hands:
1. Right move, right way, toward the right side?
2. Legs in the last frame as short as in the first; head as big; hair as long?
3. Two arms, two legs, and the near and far leg really take turns?
4. The held thing: one of it, same hand, gripped, not through head or body, not across the face, whole?
5. Nothing new in the picture: strap, sign, box, floor, second weapon?
6. The acting is this character, and the face shows the feeling (no smile while hurt)?
7. Does the end fit the next clip? Does a loop close?

Fine to keep, and say so on the page: one frame of swoosh, shake lines, a speck of dust, soft faces and fingers. The GIF gives **motion and timing**, never drawing.

## Then the bones
[match_a_gif.md](match_a_gif.md). Paint a part set per pose family from the GIF's key frame ([parts.md](parts.md)): do not bend the idle's parts into it. While building, look at three things the GIF will not teach you: sleeve and hand read as one path, with the hand's outline ending inside the cuff; what is held lies over the palm with the fingers over it; hands stay in scale, also on a big, strong body (broad shoulders and arms, not giant fists).
