# The neck stays on the chest

## Sub-features
The painted neck stands over the middle of the collar, at one height, in every frame. No background shows between them.

## How to get to it (user POV)
Play `Turn360` slowly and watch the collar. The same in `TurnLeft`, `TurnRight` and every idle.

## Driving it with verify_turn.py
`neck` (sideways, limit 5 units of 1035), `neck_y` (limit 8), `gap`; `seat` (jerk of the skull beside its neck in 1/30 s, limit 6) and `sway` (its swing in one turn, limit 50). The two points are painted pixels, followed through the mesh. From behind, hair hides a painted neck: there the neck bone stands for it. Proof: `necks.png`.

## Gotchas
- **The neck is the axis of the turn.** Everything on the front of a ball slides sideways while it turns; the axis does not. Our v5 let collar and neck slide with the surface: 57 units apart, seen at once by the person. The collar rim and the painted neck hang on one `neck` bone.
- A small constant offset: the neck was painted beside the axis. Set `heads.neck` for that drawing.
- A pale stub over the collar: the neck was painted too long.
- `gap` also finds see-through spots inside the collar V: a body painted with a neck was cut too deep. Keep the skin inside the V, take away only what stands above the collar.
- The neck needs a `neckline` in front and side views: over the back of the collar, under the front flaps.
- `sway` is not zero on a good rig: the skull lies behind the neck, so it swings to the other side when she faces the other way.
