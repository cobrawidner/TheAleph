# SUBSTRATA style bible (art direction for ChatGPT-generated art)

**Per-tier look:** `art/concepts/TIERS.md`. Read the tier sheet before any art task, and add its prompt block after preamble A.

## The direction in one paragraph
SUBSTRATA should look like a lost 1997 PC game: pre-rendered, dark and quiet, seen through a fixed isometric camera at 640x480.
A failing mining colony on a dead moon sits over something ancient and vast that dreams. The surface is **grim colony sci-fi**, in the
lineage of the 1979 *Alien* human hardware: used, oily, rusted, taped together, sodium-lit. The deeper you go, the more that hardware is
**rewritten**. **Giger's biomechanics** supply the grammar of the rewriting: bone, vertebrae, ribbing, cable and wet tissue fused seamlessly
into machined forms, in a monochrome body with one wet accent. **Lovecraft** supplies the scale and the dread: things older than life, too
big to see whole, never explained. **Borges** supplies a quieter vertigo, used lightly: spaces larger inside than out, galleries that repeat,
script that acts on the reader, mirrors and doubles slightly wrong, records that hold too much, objects that won't let go. **D1** supplies the
discipline: colour only for light, magic and blood; everything else crushed toward black; nothing celebratory.

## Core rules (apply to every asset)
1. **Readable at 1x, at 640x480.** A bold silhouette and big value shapes. Detail that does not change the outline or a major value shape is noise.
2. **Value first, then colour.** Most of the image sits in dark mid-tones, with true black in recesses and a few small hard highlights. Saturated colour is reserved for light sources, psionics and blood.
3. **One light.** A warm key from the upper left with a faint cool rim from behind right. No baked coloured lights; the game lights per tile.
4. **Believable, worn materials.** Pitted steel, scuffed polymer, oiled canvas, cracked enamel, rust in crevices, grime in seams, dried blood that settles and runs.
5. **Gradient of strangeness, not tiers of looks.** Shallow means human and industrial. Deeper means more foreign, older and out of its time:
   grown, grafted, antique, alien. The Sleeper collected things from many eras.
6. **Corruption grows *in*, never *on*.** Tissue, bone and eyes emerge from seams, joints and under plates, following the form inside the
   silhouette. Nothing reads as a separate object stuck in front.
7. **Unsettling, never goofy.** Eyes are small, few, half-lidded and wet, never googly and never in face-like pairs. Horror is implied, not gore-splattered.
8. **Borges as texture, not gimmick.** Repetition, recursion and doubling appear quietly in materials and set dressing. Never put his name or any quotation in the art.
9. **Original designs only.** No xenomorphs, Space Jockeys, face-huggers, Big Daddies, Diablo or Blizzard assets, or franchise logos.
10. **No text** in generated art. Lettering, numbers and UI text are added by the engine or by us.

## Palette discipline
- **Base:** near-black browns and blue-greys (#0b0a09 to #3a3632), bone (#7e6a66 to #ae9c8e), oily black (#140f17).
- **Tier accents** (light and set dressing only): Workings in sodium orange #f09a18 and rust #7a3a18; Halcyon in sterile cyan #4fe6f2 and dirty
  white; Antechamber in bioluminescent green #6ae04e; Dreaming Flesh in deep red #7c1828 and violet #58247a.
- **Fixed colours:** blood is dark red-brown (dried) or deep wet red; psionics are violet or blue; healing biogel is red, psi-fluid is blue.

## Do / don't
| Do | Don't |
|---|---|
| a slight 3/4 view, one object or figure, centred on pure black | perspective scenes, horizons, floor shadows, vignettes, frames |
| heavy silhouettes, chunky forms, wear on edges | thin spindly detail, filigree, lots of small floating parts |
| a muted, desaturated palette, crushed blacks | neon, rainbow, glossy toy plastic, bright white highlights everywhere |
| industrial logic (bolts, welds, hoses, stencils without letters) | clean sci-fi chrome, smooth hero armour, anime proportions |
| biomechanics fused at seams; ribbing; vertebrae; wet sheen accents | stuck-on tentacles, googly eyes, cartoon slime, crystals and quartz spikes |
| antique grafts (bronze, ritual iron) for deep items | generic fantasy runes, glowing tattoo lines everywhere |
| the same lighting and camera in every image of a set | changing light direction or camera height between images |

---

## ChatGPT limits and our workarounds
| ChatGPT can't reliably... | Workaround |
|---|---|
| keep a character identical across 8 directions and many frames | **Cut-out puppets:** ChatGPT draws the character as separated body parts on black (one sheet per view: S, SW, W, NW, N; E-side views mirrored, as D1 did for some sheets). Our PIL/Blender tool rigs the parts and generates the walk, attack and death frames, so every frame is consistent by construction. For bosses or anything that needs real volume: a ChatGPT turnaround as reference, then a quick low-poly Blender model rendered with our existing pipeline. |
| draw exact 2:1 isometric diamonds that tile and seam | ChatGPT draws **seamless square top-down textures** (floors) and **front elevations** (wall faces). The tool affine-projects them onto exact 64x32 diamonds and 56-px wall faces, then adds edge AO and variation. Grids and seams are guaranteed by code. |
| hit an exact pixel size or aspect | generate large on black; the pipeline crops, fits, anchors and shrinks to the exact frame (`chatgpt_pipeline.py`, extended with anchors). |
| keep one palette across a set | every output goes through `grade()` plus an optional tier palette map; out-of-palette results are flagged for regeneration. |
| keep the light direction | state it in every prompt; the grader rejects images lit from the wrong side, or the tool mirrors them where that's harmless. |
| render text, UI numbers, fonts | never ask; the engine draws text. UI frames are generated blank and composed with code. |
| transparency | always pure black (#000000) backgrounds; our cutter builds binary alpha (holes filled so dark parts stay solid). |
| animated effects (fire, arcs) | ChatGPT paints 3–4 key "phases" on one sheet; the tool tweens with blur, displacement and additive blending into 6–12 frames. |

---

## Reusable setup messages (paste once per ChatGPT conversation, then send item requests)

### A. Shared preamble (start of every setup message)
> You are painting production art for SUBSTRATA, a dark isometric sci-fi horror action RPG with the look of a lost 1997 pre-rendered PC game shown
> at 640x480. Setting: a failing deep-space mining colony on a dead moon, built over something ancient and vast that dreams. Style: grim, used
> colony sci-fi hardware (rusted, taped, oily, sodium-lit), increasingly rewritten by biomechanical growth (bone, vertebrae, ribbing, cable and
> wet tissue fused seamlessly into machinery), with Lovecraftian cosmic dread and a quiet, uncanny strangeness (repetition, doubling, spaces
> that seem larger than they are). Painterly but realistic; believable worn materials; a muted, desaturated palette crushed toward black,
> with colour only for light sources, psionic energy and blood. Lighting is always a single warm key light from the upper left with a faint
> cool rim light from behind right. Always a pure black (#000000) background, no floor, no cast shadow, no text, no logos, no border, no UI,
> no watermark. Original designs only: nothing resembling the Alien franchise creatures, Diablo, Warhammer or any existing game.

### B. Characters and monsters: concept turnaround
> Format: one image, five full-body views of the same character side by side on pure black, evenly spaced and not touching, all at the same
> scale and the same camera height (slightly above, as from an isometric game camera): front, front three-quarter, side, back three-quarter,
> back. Neutral standing pose, arms slightly away from the body so the silhouette reads. Identical design, colours and proportions in every view.

### C. Characters and monsters: cut-out parts (for the puppet tool)
> Format: one image showing the character's body parts laid out separately on pure black, not touching, for the [VIEW, e.g. front
> three-quarter facing down-right] view: head, torso with hips, upper arm L, forearm and hand L, upper arm R, forearm and hand R, thigh L,
> shin and foot L, thigh R, shin and foot R, and any held weapon or tool. Every part as it would look attached in that view, unrotated, with a
> little overlap at the joints (rounded joint ends), the same lighting as the turnaround. No part cut off.

### D. Floor and wall textures (for the projection tool)
> Format: a single square seamless tiling texture, viewed straight down (orthographic, no perspective), evenly lit by soft light from the upper
> left, no strong cast shadows, no objects standing up out of it. It must tile seamlessly on all four edges. [For walls: "a flat, front-on
> elevation of a wall surface, orthographic, seamless left to right, 1:1 height and width".]

### E. Props, containers, decor, monoliths
> Format: one image, one row of [N] separate objects on pure black, left to right in the order listed, not touching, each whole and centred
> in its slot, all seen from the same slightly-above three-quarter isometric angle (as from an isometric game camera, about 30 degrees down),
> at consistent scale relative to a human (I will give sizes). Bold, readable silhouettes; they will be shrunk to 30–80 pixels tall.

### F. Effects (key phases for tweening)
> Format: one row of 4 separate stages of the same effect on pure black, left to right: spawn, peak, decay, aftermath. Glowing energy painted
> as light (bright core, coloured falloff), restrained and quiet, not a fireworks display; no characters, no ground.

### G. UI
> Format: an empty user-interface frame for a game panel, front-on and flat, of worn dark steel with rivets, scratched enamel and cracked glass
> insets, with empty recessed wells where I describe them; no text, no icons, no numbers; pure black outside the frame. Proportions exactly
> [W x H].
