# Handoff: what to do next

Read `README.md` for the set-up. Character art has its own terms: `LICENSE-CELESIA.md`.

## Where it stands (29 Dec 2026)
- Celesia v4: `painted/celesia.glb`, turn next to her paintings: `review/celesia_3d_vs_paintings_v4.gif`, posed: `review/pose_arms.png`, `review/pose_walk.png`. **Waiting for the owner's verdict.** v2 was rejected (clothes, dislocated shoulders).
- Base bodies: `base/chibi_female.glb`, `chibi_male.glb`, `chibi_child.glb`, 41 bones each with humanoid names, fingers included. **Also waiting for a verdict.**
- "Nedo" is NeDO, the cloth solver that came with Humanoit Studio. Only its core is used (`painted/drape.py`).

## What changed in v4
- Light game version `painted/celesia_light.glb`: 36,500 triangles, 4 materials, 5.8 MB, same skeleton (`painted/light.py`). The full one has 507,000 triangles and 44 MB.
- Skeleton: the 41 bones of the female base, joints moved to her own arms and legs (`painted/rig.py`). Clothes, hair and shoes follow it.
- Chin and jaw have their ink line all round, neck in shadow, no square patch under the ear.
- Hair tips are cut cleanly with a drawn line, without black crumbs. Her right ear is hidden from the front, as painted.

## What changed in v3
- Jacket is one surface: sleeves grow out of the shoulders, open front, real thickness. NeDO settles it on the body, then her layers are painted on.
- Separate collar, turned-up cuffs, 20 real pleats, hands with a thumb and four fingers.
- Legs and shoes are unchanged from v2.

## Next tasks
1. Owner's verdict on v4 and the base bodies.
2. Test the light version in Unity (URP, glTFast): import, look, pose, humanoid avatar. **Not done yet**, only checked in three.js.
3. Skirt bones, so it swings and stays over a raised thigh.
4. Head: hair ends at the far sides are thin streaks, the side locks hang straight, her left ear still shows more from the front than painted.

## Known faults
- Base bodies: a small knob behind the shoulder when the arm reaches straight forward. Faint rings on the lower legs.
- Celesia: with a thigh raised about 75 degrees the leg comes through the skirt front. Walking is fine.
- Paint stretches at the back of the shoulder with the arm raised.
- The sleeve's diamond fold shows twice from about 45 degrees.
- The pockets, buttons and seams are paint, not shapes.
- NeDO is only used to settle a still pose. Cloth does not move yet.

## Lessons already paid for
- Look at every shape as plain clay (`painted/look.py`) before putting paint on it. A 96% outline match hid a caved-in face.
- Use the true-angle heads (`work/parts/XX_hair.png`). The older hair-only side paintings are really about 60 degrees.
- Flat hair-tip cards were tried and looked like scratches.
- Her arms and legs change pose between the painted views, so a solid model cannot match them all.
- Give each piece as few painted views as possible (four). Blending eight drew pockets and folds twice.
- Which skin belongs to an arm must come from the shapes, not from a distance to bones: the hips followed the arms.
