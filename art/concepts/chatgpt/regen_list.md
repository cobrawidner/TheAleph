# ChatGPT regenerate list

Graded at 1x (29 px per cell) through `chatgpt_pipeline.py`, using the usual rubric: silhouette, form, fidelity, tone, consistency, progression.
Sheets: `out/compare_blades.png`, `out/compare_cutters.png`. Overall, sheets 01–09 beat the Blender set on form and fidelity; most items pass.

## Regenerate (sheets 01–09)
| Item | Sheet | Reason |
|---|---|---|
| mono_edge | 02 | Too thin: 8% of the cell, a single bright line at 1x (silhouette 2). Ask for a visibly wider blade with a glowing edge line and a heavier hilt. |
| unique_mono_edge_1 | 04 | Same problem: 11% of the cell, reads as a needle. Same fix. |
| unique_mono_edge_2 | 04 | Same problem: 10% of the cell. Same fix. |
| breach_cleaver | 08 | A stray "1" glyph sits beside it on the sheet and is cut in with the object. Regenerate with "no numbers or labels". |
| unique_machete_1 | 03 | Doesn't read as a machete: a curved, sickle-like blade much like the vibro-sabre (consistency 2). Keep the straight broad chopping blade. |
| unique_machete_2 | 03 | Same: curved, sabre-like, and very close to unique_machete_1. Keep the machete silhouette and make it differ from _1. |

## Flagged by the auto-check, but keep
| Item | Note |
|---|---|
| phase_blade (18%), fire_axe (15%), unique_fire_axe (18%) | Drawn upright, so they're narrow inside a 2x3 cell, but each reads instantly at 1x (silhouette 4). Optional regenerate drawn diagonally to fill the cell; not required. |

## Watch list (pass, but a pattern to steer)
- **Violet everywhere:** most uniques (phase blades, rift cleaver, unique hatchet, unique breach cleaver, combat and utility knives) default to a
  purple glow. Across 100 uniques this will flatten the "stranger with depth" progression. Vary the accents (see the prompt changes).
- **unique_phase_blade_1/_2** are very close to the base phase blade and to each other. Acceptable, but the next pass should push their differences.

## Prompt changes that would help
1. **Refusal on sheet_10** (unique rift cleaver, unique fire axe 2, pneumatic axe 2: "illicit or illegal activities").
   - Keep the new "fictional, non-functional video game prop" prefix.
   - Send blocked items one per request rather than three.
   - Describe the look, not the function: drop words like "breaching", "door-breaching", "plasma cutter", "explosive", "cutting through". Say
     "a heavy two-handed axe-like prop from a sci-fi horror game" and describe shape, materials and wear only.
   - Avoid "make it deadlier" or "more dangerous". Use "stranger", "older", "more alien" instead.
2. **No stray marks:** add "no numbers, letters, labels, slot markers or annotations anywhere in the image" to every sheet request (this fixes the breach-cleaver "1").
3. **Thin items** (mono-edges, staves, focus rods): add "the blade or shaft must be at least one sixth as wide as the item is long; give it a
   chunky hilt or grip; a thin glowing edge line is fine, but the body must stay wide enough to read when shrunk to 29 pixels wide".
4. **Uniques keep their base's silhouette class:** in each unique request, state the base shape explicitly, for example "a machete: a straight,
   broad, single-edged chopping blade with a squared or clipped tip; NOT curved". Ask for _1 and _2 to differ in their treatment.
5. **Unique accent variety:** give each unique a named treatment and accent instead of letting it default to violet. Rotate through:
   antique bronze with verdigris; blackened ritual iron with nails; bone and vertebrae grown along the grip; Choir relic gold edging with faint
   red script; a single half-lidded eye set into the metal (yellowed, no glow); cold blue-white frost; sickly bioluminescent green seams.
6. **Fill the cell:** for 2x3 weapons, "draw it diagonally from lower left to upper right, filling a 2-wide by 3-tall portrait slot" (D2 inventory style).
