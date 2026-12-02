# Proof batch: three high-value assets

Goal: show the user that ChatGPT plus our tooling can make game-ready, on-direction art beyond icons.
Each section is a short ChatGPT conversation. Paste the setup message once, then send the requests in order.
Save outputs to `art/concepts/chatgpt/proof/<name>.png`.

| # | Asset | Why it's in the proof | What we do with the output |
|---|---|---|---|
| 1 | Husk (the commonest monster) | proves the character route | turnaround → cut-out parts → puppet tool → an 8-direction walk at 64x80 |
| 2 | Workings floor and wall set | proves tiles that seam on the exact 64x32 grid | textures → projection tool → floor diamonds, wall blocks, a door |
| 3 | The Quartermaster (first boss) | proves a hero asset with the horror landing | turnaround and a boss portrait → judge the design, then puppet or Blender |

---

## 1. Husk

**Setup message:** paste Style bible A (the shared preamble), then B.

**Request 1a: turnaround** (landscape 1536x1024)
> The Husk: a colony miner who went down the shaft and came back wrong. A man in filthy orange-brown mining coveralls with reflective bands gone
> grey, a cracked hard hat whose headlamp still glows a weak sodium orange, heavy boots, one glove missing. He is too thin under the
> coveralls, with a slight forward hunch and the head tipped as if listening to a hum in the walls. Where the skin shows (the bare hand, the
> neck, the jaw), it is grey and waxy, and along the spine the coveralls are split where a ridge of fused vertebrae has pushed out from inside,
> grown into the fabric. Jaw slack, eyes clouded milky. No visible gore beyond dried dark stains. He should read as pitiable and wrong, not
> as a zombie cliché: no rotting flesh, no exposed brains, no arms-out zombie pose. Neutral standing pose for the turnaround.

**Request 1b: parts, front three-quarter facing down-right** (landscape 1536x1024)
> Now the same Husk, identical design, as separate body parts for a cut-out puppet: [paste Style bible C with VIEW = "front three-quarter,
> facing toward the lower right of the screen, as seen from an isometric game camera"]. Keep the hunch in the torso piece, the vertebra ridge
> visible on the back edge of the torso, and the glowing headlamp on the head piece.

*(Repeat 1b for the views "facing straight down the screen (front)", "facing left", "back three-quarter facing up-left" and "back (facing up)".
The east-side views are mirrored by the tool.)*

---

## 2. Workings floor and wall set

**Setup message:** paste Style bible A, then D.

**Request 2a: floor textures** (square 1024x1024, send four times, one per surface)
> Floor texture 1 of 4 for the colony mine sublevels: (1) raw cut rock floor of a mining tunnel, dark grey-brown basalt with drill-scored
> grooves, scattered grit and small rubble, oil stains, one faint smear of dried blood. Dark overall, mid-tones only on raised edges.
> Next requests: (2) heavy steel deck grating over darkness, with rust in the joins and grime-packed holes; (3) worn diamond-plate steel floor
> with scuffed paths, a hazard stripe fragment worn almost away (no letters) and puddled water reflecting faint orange; (4) poured concrete
> cracked into plates, with cable trenches, cracks seeping dark fluid, and rock dust.

**Request 2b: wall elevations** (square 1024x1024, send three times)
> Wall face 1 of 3, front-on elevation, seamless left to right: (1) a mine tunnel wall of rough blasted rock held back by rusted steel ribs
> (vertical I-beams every third of the width) and sagging wire mesh, with a sodium cable conduit running along the top.
> Next: (2) a colony sublevel wall of riveted grey-green steel panels with a horizontal pipe run, flaking paint and rust streaks, and a small
> dead caged lamp; (3) the same rock wall as (1), but something has grown out of the seams between the ribs: thin pale ridges like fused
> vertebrae following the cracks, staying flat against the wall, faint and wet. Restrained.

**Request 2c: bulkhead door** (portrait 1024x1536)
> A heavy colony bulkhead door, front-on elevation: a riveted steel slab in a thick frame, worn sodium-orange and black hazard chevrons
> (no letters) on the frame edges, a manual wheel lock, scorched and dented, with a smear of handprints in dried blood near the wheel.
> Pure black around it.

---

## 3. The Quartermaster

**Setup message:** paste Style bible A, then B.

**Request 3a: turnaround** (landscape 1536x1024)
> The Quartermaster: once the colony's storeroom clerk, now something huge that still does his job. Nearly half again as tall as a man and
> grotesquely broad, he still wears the stretched remains of a storeroom apron and a supply clerk's tabard, split at every seam over grey,
> swollen flesh. One arm ends in a heavy ration-crate cleaver fused into the forearm, blade and bone grown together. The other hand still
> clutches a handheld inventory scanner whose screen glows a sick orange, cable grown into the wrist. A ring of ration tags and ID chips hangs
> on wire round his neck like trophies. His head is too small for the body and tilted in polite attention; his mouth is stitched into a
> service smile. Along his back, a ridge of vertebrae and old shelving brackets has fused with him. He is terrifying and absurd at once, a
> clerk who never stopped issuing supplies to the dead. Neutral standing pose; the cleaver arm is held low.

**Request 3b: boss portrait** (square 1024x1024, used in dialogue and the quest log)
> A head-and-shoulders portrait of the same Quartermaster, three-quarter view, the stitched smile and small tilted head, the scanner's orange
> glow lighting his face from below, pure black background, same style.

---

### How we'll judge the proof
Grade every image at its in-game size after the pipeline (64x80 frames, 64x32 tiles, 96x112 boss) with the usual rubric: silhouette, form,
fidelity, tone, consistency and progression. Regenerate anything that fails rules 1, 6 or 7 of the style bible. The puppet tool and the
tile projection tool are the next code to write once the user approves the look.
