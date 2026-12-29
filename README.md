# Animate 2D

**Turn drawings into 2D characters that bend, breathe, blink and turn all the way round, and into backgrounds that move.** In your agent the command is `/animate-2d`. A free skill for AI agents: Codex, Claude Code, Gemini CLI, Cursor, GitHub Copilot and any other agent that can read files and run Python. Every tool it uses and a finished example you can keep are included.

<p align="center"><img src="docs/demo.webp" width="720" alt="Pip: one drawing, twelve painted pieces, coloured bones and weights, and the finished animation"></p>

<p align="center"><a href="https://violegracex.github.io/animate-2d/"><b>Play with Pip in your browser</b></a> · <a href="docs/demo.mp4">Watch the video</a> · <a href="example/pip">Download the example</a></p>

## Three things it makes

| | From | You get |
|---|---|---|
| **A character** | one drawing | a rig with bones and clips: idle first, then walk, attack, hop, dance and more |
| **A 360 turn** | 16 painted views of the body and 16 of the head | one rig that turns as one solid body, neck fixed on the chest, with stepping feet and trailing hair, plus an idle for every side; the skill `verify-turn-360` checks the result ([guide](skills/animate-2d/references/turn_360.md)) |
| **A living background** | five to nine painted layers | one loop without a seam: wind, clouds, turning sails, petals, depth ([guide](skills/animate-2d/references/backgrounds.md)) |

<p align="center"><img src="docs/meadow.webp" width="600" alt="Pip stands in a meadow: the windmill turns, clouds pass, grass and tree move in the wind, petals fall"></p>

## What you get

- **Whole pieces, not cut-up pictures.** The skill writes one exact painter prompt per piece. Each piece is painted complete, also where something covers it, so nothing tears when it moves.
- **Art that bends.** Sleeves, knees, hair, skirt and jacket are weighted meshes. The jacket slides over the shirt and long hair swings later than the head.
- **Motion with weight.** Clips come from a reference GIF, or from a short recipe. Hair, ribbons and tails swing by themselves from how the body really moves.
- **Checks that catch what hurts.** Joint limits, broken wrists, sliding feet, stretched art and loops that jump. Each check says which joint, on which frame.
- **No guessed motion.** The skill first looks for a reference among the clips you already have, and only then spends quota on a new GIF. It knows which words spoil one, and `gif_check.py` finds cut edges, growing legs and floor shadows before you look.
- **Drawn frames when bones do not suit.** For a pirouette or a wild swing it offers a few painted frames instead; `frames.py` lines them up and writes the sprite sheet and the GIF.
- **A web page instead of a GIF.** One file that plays your rig with slow motion, frame steps and zoom. Show the skeleton in colours or plain, the mesh, and the weights: every spot in the colour of the bone that moves it. Drag a piece that sits wrong, save, and one command writes it into a new rig.
- **Spine or Unity's own bones.** The result is a Spine file. One more command turns it into a Unity prefab with Unity's own 2D bones, Sprite Skins and animation clips, no Spine needed. We compared Unity's frames with ours: a character turn and a background look the same. Notes for other tools are in [other_tools.md](skills/animate-2d/references/other_tools.md).
- **Shoes that stand on the floor.** Soles are turned flat and set on the ground line, even when the drawing shows them from slightly above.
- **A fault list from real work.** Every fault people pointed at while we animated a full game cast, with its cause and its fix.

## Meet Pip

Pip is made for this repository and is yours to use: games, videos, lessons, commercial or not. See [example/pip](example/pip).

| File | What it is |
|---|---|
| `pip.json`, `images/` | the rig, Spine 3.8 |
| `preview.html` | the web player with Pip inside; open it with a double click |
| `source/` | the drawing, the twelve painted pieces, the painter prompts and the settings |
| `clips/` | the recipes of the hop and the dance |

The meadow above is included too: [example/meadow](example/meadow) with its layers, paintings and `scene.json`.

## Paint the pieces with MythicFrame

The paintings for Pip were made with [MythicFrame](https://github.com/VioleGracex/mythicframe), our free, open-source 2D asset studio. It sends the prompts this skill writes to the image account you already have and saves every painting to a folder. Any other image tool, or a human painter, works too: the skill only needs the pictures.

## Install

You need Python 3.10 or newer.

```bash
git clone https://github.com/VioleGracex/animate-2d.git
cd animate-2d
pip install -r requirements.txt
```

Then copy **both** folders from `skills/` into the skills folder of your agent. Keep them side by side: the animator cuts its pieces out with `perfect-cutout`.

| Agent | For every project | Inside one project |
|---|---|---|
| Codex, Gemini CLI, Cursor, GitHub Copilot | `~/.agents/skills/` | `.agents/skills/` |
| Antigravity | `~/.gemini/config/skills/` | `.agents/skills/` |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Any other agent | nothing to install: open this folder with it | it starts at [AGENTS.md](AGENTS.md) |

The skill is plain Markdown and Python, in the open `SKILL.md` format. Nothing in it belongs to one AI. Folder names can change between versions of these agents; if yours does not list the skill, look up "skills" in its own guide. Best results come from a model that can **look at pictures**, because it has to judge the paintings and the close-ups. A model that only reads text can run every step, but then you do the looking.

Now ask:

> /animate-2d Here is my character `hero.png`. Rig her in Spine and give her a relaxed idle.
>
> /animate-2d Make her turn all the way round, and I want to see her move while she turns.
>
> /animate-2d Make this harbour a moving background for my menu.

You also need something that paints the pieces: any image generator that takes a reference picture, or a person with a tablet. You can do without Spine until the end. The rig is a plain Spine 3.8 JSON file that you import into the editor.

## Use the tools by hand

```bash
S=skills/animate-2d/scripts

# look at any Spine 3.8 rig in the browser
python $S/web_player.py example/pip/pip.json --out preview.html

# write the pieces you dragged on that page into a new rig
python $S/apply_moves.py example/pip/pip.json moves.json --out example/pip/pip_moved.json

# make a new clip from a recipe
python $S/motion.py example/pip/pip.json example/pip/clips/hop.json --out example/pip/pip_new.json

# Unity's own 2D bones: copy the folder into Assets, then Tools > 2D Rig > Import selected
python $S/to_unity.py example/pip/pip.json --out UnityReady/Pip --name Pip

# a moving background, and a film of it with Pip standing in it
python $S/scene.py build example/meadow/scene.json --out work/meadow
python $S/scene.py film work/meadow/meadow.json --out meadow.webp --with example/pip/pip.json:Idle:330

# set the soles flat on the floor
python $S/ground_feet.py example/pip/pip.json Idle --out example/pip/pip_flat.json

# check a clip
python $S/rig_check.py example/pip/pip.json Idle
python $S/rom.py example/pip/pip.json --all
```

The whole way from a drawing to a rig is `stand.py`, in eight steps: [standing_idle.md](skills/animate-2d/references/standing_idle.md).

## Good to know

- **People on two legs.** Chibis of about 3 heads are tested best (nine finished characters). Normally built figures work too: one grown man of 7 heads went through every step, with idle, hop and dance; start those with `--figure tall`. Not for animals.
- `stand.py` builds standing characters with hanging arms. Walks, runs and attacks need more pieces and more rounds. The guides show how; one command does not do it.
- The 360 turn is tested on one chibi girl. Long coats, tails, weapons in the hand and tall figures are not tested yet. You need every view painted in pieces, so it is much more work than an idle.
- The files are **Spine 3.8**. Newer editors can import them; test your own version. The player reads 3.8 only.
- The checks find technical faults. They cannot tell you whether it looks good, so always watch the clip.
- Spine is a product of Esoteric Software and needs its own licence. This project is not connected to them. The player here was written from scratch and contains no Spine Runtime code.

## Licence

- **Code and guides:** [MIT](LICENSE).
- **Pip** (everything in `example/pip`): [CC0](example/pip/LICENSE.md), no credit needed.
- **The meadow** (`example/meadow`): [MIT](LICENSE), like the code.
- **The other characters in the demo** are from the game [Sunset Refugee Camp](https://violegrace.itch.io/ssrc), © Ouiki. They show what the skill can do and are not part of the free files.

Pip's and the meadow's pictures were painted with an AI image generator from our prompts.
