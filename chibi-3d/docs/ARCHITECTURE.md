# Chibi Studio: architecture

One browser app, one three.js scene, one character document. Everything the user sees or exports is rendered from that scene.

## Data flow
document (JSON) -> character model (skeleton + skinned meshes) -> proportion engine -> pose -> stage -> viewport or export

| Module | Folder | Job |
|---|---|---|
| Document, presets, undo, projects | `src/core` | Every setting of a character. Undo and save work on this alone. |
| Studio character | `src/character` | Builds real geometry from settings: body, face, hair locks, separate clothes. |
| Import, rig map, auto-rig, proportions, poses | `src/engine` | Turns any supported file into the same kind of model as the studio character. |
| Stage | `src/engine/stage.ts` | Renderer, lights, cameras, guides, capture. |
| Export | `src/export` | Turntable frames, GIF, video, sheets, 3D files. |
| Image analysis | `src/analyze` | Reads a drawing into document settings and says what was seen and what was guessed. |
| Interface | `src/ui` | React. Holds no 3D logic. |

## Decisions
- **three.js directly, not React Three Fiber.** The export needs exact control of when a frame is drawn. The engine has no React in it, so it can be tested and reused alone.
- **Proportions are one engine for both tools.** Each bone gets a length and width factor; every vertex is moved by the bones it belongs to. Hair and clothes follow because they carry the same weights.
- **Turntable = the model turns, camera and lights stay.** Framing comes from the widest radius over the whole turn, so size and position are the same in all frames.
- **Angles:** 0 front, 90 the character's own right side, 180 back, 270 its left.

## What needs something outside the app
| Feature | Needs | State |
|---|---|---|
| Colours from a drawing | nothing, runs in the browser | see README |
| Hair, face and clothes read from a drawing | MythicFrame running on this PC with a Gemini tab; the picture is sent to Google | see README |
| Raw AI mesh from a picture (TRELLIS, Hunyuan3D, Tripo, Meshy) | NVIDIA card with 12 GB or more, or a paid API key. This PC has Intel graphics only | not built; import the GLB such a service returns |
| FBX export | Blender or the Autodesk SDK | not built |
