# The surface turns without jumps

## Sub-features
Swaps that nobody notices; the surface never slips back; the speed is even.

## How to get to it (user POV)
Quarter speed, eyes on one strand of hair or one button.

## Driving it with verify_turn.py
`pop`: change at a swap against a normal 1/60 s step (limit 2.6). `back_*`: share of pictures in which the surface runs backwards (limit 4%). `speed_*`: how uneven it runs (limit 45%, only for the loop `Turn360`: a single turn speeds up and slows down on purpose). Proof: `swaps.png`, `speed.png`.

## Gotchas
- **Look at the hips first.** The surface is measured on the screen. Hips that swing 28 units left and right with the steps made the chest stop and rush (89%, slipping back 19%) although the drawings were fine. Keep the axis nearly still.
- Painted angles are never exact. The builder evens them out and prints the measured way per drawing; one that is under a third or over double the others was painted at another angle.
- Plain cloth and plain hair give the measurement little to hold on to: back views count less. Look at `swaps.png`.
- Pops with 22.5 degree steps: a drawing has another angle than its name says, or another size. Repaint it; do not blur or fade.
