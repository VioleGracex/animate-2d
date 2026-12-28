# For AI agents

This folder holds two skills in the open `SKILL.md` format. They are plain Markdown and Python and work with any agent that can read files and run commands.

- `skills/animate-2d/SKILL.md`: rig and animate a 2D character (chibi or normally built) with bones, make it turn 360 degrees, or make a background move, for Spine, Unity or the web. **Read it completely before you start**, then follow the reference files it names.
- `skills/perfect-cutout/SKILL.md`: cuts a painting out of its flat key colour. The animator calls it by itself.

If the person gives you a character picture, or asks for a rig, an idle or a fix of a clip, start with the first file. A standing character always goes through `skills/animate-2d/scripts/stand.py`; its first command is:

```
python skills/animate-2d/scripts/stand.py init work/NAME --still PICTURE --key green --who girl --mood calm
```

A character that turns round: `skills/animate-2d/references/turn_360.md` and `scripts/turn.py`. A moving background: `skills/animate-2d/references/backgrounds.md` and `scripts/scene.py`.

Things to know:
- Needs Python 3.10 or newer and `pip install -r requirements.txt`. Use `python` or `python3`, whichever this computer has.
- The painter prompts are for an image generator that takes a reference picture. If you cannot make pictures, give the person `prompts.md` and wait for the paintings.
- Every step writes pictures to check. If you cannot open pictures, say so, name the files, and let the person look. Never report a picture as good without having seen it.
- New work goes to a new folder. Never write over an approved rig.
