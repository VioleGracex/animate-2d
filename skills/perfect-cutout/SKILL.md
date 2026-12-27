---
name: perfect-cutout
description: Remove the flat green, magenta or blue background from a drawing with clean hair, open wedges between strands, open holes, no colour fringe, no pixel stairs and no leftovers, and refuse the result when it is not clean. Use for EVERY background removal of a character, portrait, weapon, prop, icon or effect made on a flat colour (chroma key, green screen), and when someone says cut out, remove background, transparent PNG, holes in hair, leftover green, halo, pixelated or jagged edge, artifacts. Never write your own background removal code.
---

# Perfect cutout

One command does the whole job: reads the background, opens hair gaps and holes, rebuilds edge colour, resizes once, checks itself, draws a proof sheet.

```
python <this skill's folder>/scripts/cut.py raw.png out.png --trim
```

Add `--height 1400` for a final height (at most 1.6x the raw height). Needs `pip install numpy scipy opencv-python`.

Exit code **0** = checks passed. **1** = NOT usable, do not deliver it. **2** = wrong input.

## Rules (each one exists because breaking it gave bad pictures)

1. **Always run `cut.py`.** Do not write your own colour threshold, flood fill, `rembg`, PIL mask, alpha erode, blur or "despill". Those make pixel stairs, green hair gaps and eaten strands.
2. **Start from the raw picture with the coloured background**, the original file at full size. Never from an earlier cut-out, a screenshot, a preview, or a panel cropped from a sheet.
3. **Never enlarge.** A 500 px panel cannot become a 1400 px character. Generate it bigger. Never resize the result afterwards: use `--height`.
4. **Never edit the result** (no sharpening, feathering, repainting, saving as JPG).
5. **If it says NOT USABLE, it is not usable.** Fix the cause in the table and run again. Do not raise a limit, change the scripts, or deliver it with an excuse.
6. **Open `out_proof.png` and look at every row** before saying it is done. Tell the person the check lines and show the proof sheet.

## Steps

1. **Get a good raw picture.** Put this in the image prompt:
   > one single character, whole figure with space on every side, on a perfectly flat, evenly lit pure green #00FF00 background, no shadow, no glow, no smoke, no ground, no frame, no panel border, no text, background visible through every gap between hair strands, fingers, straps and wings

   Largest size the generator offers, one figure per picture. Choose the colour that is **not** in the design:

   | Design has | Background |
   |---|---|
   | no green | green `#00FF00` |
   | green, teal, lime | magenta `#FF00FF` |
   | green and pink, purple or red | blue `#0000FF` |

   Purple or violet hair: green, never blue or magenta (they are part of purple).
2. **Run `cut.py`.**
3. **Read the check lines**, then **look at the proof sheet**. Each row is one spot, worst first: raw, on dark, on red, on light, coverage (white = solid, black = see-through). On every row:
   - every bit of background you see in *raw* is black in *coverage*, up to the point of each wedge
   - strands stay whole down to the tip, and ink lines are not broken
   - no green, pink or blue rim on *dark* or *light*, and no loose dots
4. **Only then use it.** Save the raw picture next to it: it is the only way to cut again.

## When a check fails

| Line | Do this |
|---|---|
| wedges shut | look at that row. Usually a wrong background choice or a small raw picture: generate again, bigger |
| holes eaten | the design has the background's colour there: generate on another colour |
| key tint % | same as above, or coloured light painted onto the figure: ask for "neutral lighting, no coloured light from the background" |
| loose specks | dust smaller than the figure: `--islands 80`. Sparks that belong to the design: make them as a separate effect picture |
| softness % | the raw picture has hard pixel edges already: use the original file |
| enlarged | generate it bigger, or ask for a smaller `--height` |
| blurry raw | you used a preview or an enlarged copy: use the original |
| key-coloured paint | a gem or cloth has the background's colour. Look: design paint = `--paint keep`, background showing through = `--paint remove`, better = other background colour |
| glow or shadow | glow has no edge to cut. Generate the figure without it and make the glow in the engine. `--glow-ok` only when the person has seen it and says yes |
| not a flat green, magenta or blue | white, grey, gradient or scenery cannot be cut cleanly: generate on a flat colour. Do not repaint the background yourself |

Three tries still failing: stop, show the proof sheet, say which line fails.

## Limits, say them honestly

- No tool can bring back what the raw picture does not hold: gaps the generator painted shut, strands thinner than a pixel, anything on a scenic background.
- Already cut and the raw is lost? This skill cannot help. Use `scripts/heal_edges.py cut.png healed.png --band 3` and `scripts/check_edges.py healed.png --before cut.png --sheet proof.png`.
- Unity: import as Sprite, **Alpha Is Transparency on**, no mip maps for UI. The colour under the see-through part is already filled in, so filtering brings no dark or green rim.
