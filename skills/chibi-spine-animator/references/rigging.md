# Rigging

## Skeleton
```
root > hip > torso > chest > (jacket edges > hems), ribbon loops and tails
                   > head > hair pieces, fringe left / middle / right
                   > upper arm > forearm > hand
     > thigh > shin          > skirt > hem
     > foot targets (children of ROOT, so feet stay put while the hip moves) > toe
weapon > hands (two-handed: both hands belong to the weapon, arms reach them by IK)
```
- First guess for any standing chibi, share of the way from chin to ground: waist .37, hip .49, leg sockets .53, knees .72, ankles .90. Along the arm, top to fingertips: shoulder .12, elbow .45, wrist .72. Six characters differ from these by .07 at most. Then correct by eye.
- Place bones on the **drawn** joints. In a nearly straight limb, a joint a few pixels on the wrong side folds the wrong way: test at the lowest point of the breath.
- Hip bones of both legs equally long in a walk. If the step is too long, lower the leg tops under the skirt, not the body. Reach stays under 99.9%.
- Near-straight legs bend a lot for a small drop: 1.2% of the height gave a 19 degree knee, 0.6% gave 13. Keep idle dips small.

## Meshes
- Grid big enough where it bends: leg about 14 x 30, torso 8 x 14, head 12 x 12, small loose parts 6 x 8. Weights slide smoothly over a joint.
- **Knee and elbow:** two bones blended pinch. Put five helper bones on a curve through the bend and key them from the bend angle, or split the limb.
- **Shoulder:** the sleeve's top edge is "sewn" to the torso, the sleeve cap has its own bone turning about 0.6 of the arm, and the cap's edge fades softly into the jacket (about 1% of the height). Only **one** layer draws the shoulder outline: pull the body's own corner in by about 1%.
- **Shoe:** everything beyond the ankle belongs to the foot, or the shin drags the toe. A toe bone in front of the strap for walks.
- **Under-layers** (shirt below jacket) sit about 0.7% of the height inside the outer outline, or they peek out.
- A corner of the collar gets its own bone and follows the near shoulder a little (about 1%).

## Depth without 3D
Far leg about 20% darker and a little cooler, far arm about 12%, one more step while the near leg passes in front. Plain slot colour, works in every runtime. Keep skin warm: more blue than green there looks purple.

## Spine 3.8 notes
- JSON rotates in degrees from the rest pose; y is up. IK `bendPositive` left out means true for the constraint.
- Import: `Spine.com -i rig.json -o rig.spine -r Name` in a folder without an older `.spine` of that name; it must print `Complete.`
- Game runtime must match the editor version (3.8 data needs a 3.8 runtime). Settle that before the tenth character.
- Mix between clips over 0.15 to 0.3 s; start and end actions on the idle's pose.
