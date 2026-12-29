# Handoff: what to do next

Read `README.md` for the set-up. Character art has its own terms: `LICENSE-CELESIA.md`.

## Where it stands (29 Dec 2026)
- Celesia v3: `painted/celesia.glb`, turn next to her paintings: `review/celesia_3d_vs_paintings_v3.gif`. **Waiting for the owner's verdict.** v2 was rejected (clothes, dislocated shoulders).
- Base bodies: `base/chibi_female.glb`, `chibi_male.glb`, `chibi_child.glb`, 41 bones each with humanoid names, fingers included. **Also waiting for a verdict.**
- "Nedo" is NeDO, the cloth solver that came with Humanoit Studio. Only its core is used (`painted/drape.py`).

## What changed in v3
- Jacket is one surface: sleeves grow out of the shoulders, open front, real thickness. NeDO settles it on the body, then her layers are painted on.
- Separate collar, turned-up cuffs, 20 real pleats, hands with a thumb and four fingers.
- Head, hair, legs and shoes are unchanged from v2.

## Next tasks
1. Owner's verdict on v3 and the base bodies.
2. Put Celesia on the female base skeleton and carry the weights over to her clothes. Her legs are still the painted tubes from v2.
3. Head: hair tips are ragged, ears show too much from the front, the side locks hang straight.
4. Lighter mesh for games: 507,000 triangles, 38 MB now.

## Known faults
- Base bodies: a small knob behind the shoulder when the arm reaches straight forward. Faint rings on the lower legs.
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
