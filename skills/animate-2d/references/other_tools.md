# Which program gets the result

The rig is built once. Where it goes is the last step.

| Goes to | How | Tested? |
|---|---|---|
| **Spine** 3.8 and newer | the `.json` and `images/` from `stand.py build`: import in Spine, or load it with a Spine runtime | yes, this is the main road |
| **Unity's own 2D bones** (2D Animation package, no Spine, no licence) | `to_unity.py`, below | yes: Unity 6000.7 with 2D Animation 17.0.4; standing figures, a 360 turn and a moving background look the same there as in our player |
| **A web page** | `web_player.py` writes one HTML file | yes |
| **GIF, PNG frames** | `spine_play.py RIG.json CLIP --out frames --gif a.gif` | yes |
| Godot, DragonBones, Live2D, After Effects, Blender | from `NAME.rig2d.json`, below | **no. Say so to the person** before you start, and compare frames afterwards |

Ask the person which one they use before the last step. No answer: make the Spine file and offer the others.

## Unity without Spine
```
python scripts/to_unity.py RIG.json --out UnityReady/Ruby --name Ruby [--skins outfit/a,weapon/b]
```
1. Copy the folder `Ruby` into the project's `Assets`. The project needs Unity 6 and the package **2D Animation** (Package Manager, Unity Registry).
2. Click `Ruby.rig2d.json`, then **Tools > 2D Rig > Import selected**.
   Backgrounds (`scene.py`) and turns (`turn.py`) go the same way. The clips `Loop` and `Turn360` arrive as looping clips.
3. You get `Ruby.prefab` (bones, one Sprite Skin per picture), one Animation Clip per clip and an Animator Controller. Drag the prefab into the scene and press Play.

Good to know:
- Feet and hands that were held by targets (IK) are written into the clips as normal keys. Nothing is solved while the game runs.
- One rig unit is 0.01 Unity units: a figure 1100 high is 11 units tall. Scale the prefab's parent.
- Two characters in one project: keep only one `Editor/Rig2DImporter.cs`, or Unity complains about a double class.
- A new export overwrites the prefab and clips of the same name. Own changes belong in a prefab variant.
- The bones and weights work in the scene and in clips, but the sprites do not open in Unity's Skinning Editor. Change the rig here and export again.
- Not carried over: events, deform and draw-order timelines. The tool prints a line when a rig has them.

**Check it:** put Unity's frame next to `spine_play.py`'s frame of the same moment. Look at shoes, hands, and every moment where a picture is swapped (blink, mouth, second arm pair).

## Any other program
`NAME.rig2d.json` is plain numbers, no Spine terms:
- `bones`: name, parent number (-1 = none), `at` = x, y, turn in degrees, scale x, scale y, measured from the parent.
- `pictures`: file, drawing `order` (low = behind), `shown` at the start, `vertices` x y, `uvs` (0,0 = lower left), `triangles`, `bones` used; per vertex four entries in `index` and `weight`; `binds` = six numbers per bone (a b x c d y) that carry a vertex from the still picture into that bone.
- `clips`: `tracks` (bone, `what`: 0 x, 1 y, 2 turn, 3 scale x, 4 scale y; straight lines between the keys), `switches` (picture on or off), `colors`.

A point on screen = sum over its four bones of weight x bone matrix x bind x vertex. Write a converter from that, draw five frames, compare them with `spine_play.py`, and only then call it finished.
