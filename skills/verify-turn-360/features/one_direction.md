# Head, chest and skirt look the same way

## Sub-features
Drawings on screen for head and chest have the same angle. Both sets have the same number of drawings.

## How to get to it (user POV)
Stop the turn anywhere. Nose, bow and shoe tips point the same way.

## Driving it with verify_turn.py
`angle` (biggest difference, limit 12 degrees), `apart` (share of the time, limit 5%), `step_heads` and `step_chests` (biggest gap between two drawings, limit 23 degrees). Proof: the angles printed in `necks.png`.

## Gotchas
- 16 heads on 8 bodies can never agree: half of the time they are 22 degrees apart. That is what "not synced" was in v5.
- A head that leads is good acting at the start of a turn and wrong in a steady one. Keep it below one drawing step.
