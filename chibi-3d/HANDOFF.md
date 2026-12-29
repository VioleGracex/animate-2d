# Handoff: what to do next

Read `README.md` for the set-up. Character art has its own terms: `LICENSE-CELESIA.md`.

## Where it stands
- Celesia v2: `painted/celesia.glb`, turn next to her paintings: `review/celesia_3d_vs_paintings_v2.gif`.
- The owner's verdict on v2: **still bad, refine more; the clothes can be better; the shoulders are dislocated and broken.** Nothing is approved.
- No skeleton yet.

## Next tasks (from the owner)
1. **Clothes:** use the "nedo" model for the clothes. (Name written as the owner typed it. Ask which model it is if it is not already set up on this PC, and note its licence.)
2. **Base bodies:** make chibi 3D base models: male, female and so on, that characters and clothes can be built on.
3. Then refit Celesia on a base body, matching her paintings: outline, chin, ink lines, shading.

## What is wrong with the clothes now
- The jacket is one closed barrel (`jacket()`), the sleeves are separate tubes (`limb()`) that end in a pinched point beside it. Nothing joins at the shoulder.
- Collar, cuffs, pockets and bow are only painted on, or nearly flat. The jacket has no thickness.
- The skirt bulges like a barrel and its hem has spikes. The painting is a straight pleated cone.
- Hands are mitts with painted fingers.

## Planned fix, not started in code
Build the jacket as one volume: open front with real thickness, sleeves growing out of the shoulders, separate collar flaps and turned-up cuffs. Then project each painted layer straight onto it from front, sides and back. The layers in `painted/work/parts` are complete, also where something covers them, so they work as a sewing pattern.

Measured from her layers, in canvas pixels (middle x = 495, ground y = 1710, her height 1035; x and z below are from her middle, z forward):

| Part | Numbers |
|---|---|
| Jacket half width | 158 at y 740, 150 at y 850 to 950, 175 at y 1050, 190 at y 1100 |
| Jacket front depth | 45 at y 750, 95 at y 800, 105 at y 850, 117 at y 1100 |
| Jacket back depth | -110 at y 750, -127 at y 850, -122 at y 950, -150 at y 1050 |
| Shoulder top | y 733, about 138 from the middle |
| Arm middle, front to back | about -80, so the arms sit behind the middle |
| Cuff | y 985 to 1070, tilted with the arm, half depth about 58 |
| Skirt half width | 118 at y 1010, 226 at y 1270; hem y 1300 in front, about 1272 at the sides |

## Lessons already paid for
- Look at every shape as plain clay before putting paint on it. A 96% outline match hid a caved-in face.
- Use the true-angle heads (`work/parts/XX_hair.png`). The older hair-only side paintings are really about 60 degrees.
- Flat hair-tip cards were tried and looked like scratches.
- Her arms and legs change pose between the painted views, so a solid model cannot match them all.
