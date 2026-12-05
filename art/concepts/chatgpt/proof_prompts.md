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

---

# 2026-12-05: Theme-room and lamp props (review_2026-12-04 rank 9; art_needs "Themed rooms", "Fixed tier lamps", R1, R4)

Prompts are written ready to paste, but they have not been run yet (no ChatGPT access in the session that wrote them).
Run them in **one conversation per group** (A to C), so camera and light stay the same across a group.
Save the raw outputs to `art/concepts/chatgpt/out/theme_props/<asset>_<variant>.png`. They go through `props.py` (cut,
binary alpha, `post_v3` prop grade, anchor at the footprint centre), then `tools/glow_masks.py` for the lit part.

**Lit/dead and full/looted pairs.** Don't ask for both states in one image: ChatGPT drifts the design between copies.
Generate the **unlit / intact** state first, then send that image back as an edit with "same image, change only ...".
An edit keeps the drawing, so the pair diff contains only the glow and `glow_masks.py` can cut it cleanly.

**Sizes** (640x480 game pixels; generate large on black, the pipeline shrinks): suit rack <= 40x60, weapon locker
<= 48x56, pyre <= 48x64, growth vat <= 56x56, kneeling husk <= 40x48, Workings wall lamp about 20x28 on a 56-px wall
face. A human is about 46 px tall, so state sizes relative to a person, as below.

## A. Armoury group: suit rack and weapon locker (colony look, then overgrown look)

**Setup message:** paste Style bible A (the shared preamble), then E with N = 2.

**A1. Colony suit rack and weapon locker, intact** (landscape 1536x1024)
> Two separate objects, left to right. (1) A colony security hardsuit hanging empty on a heavy steel stand, as tall as a man: a boxy, scuffed
> olive-grey pressure suit with a cracked visor, the helmet hung on a hook above the shoulders, hoses looped at the waist, the stand a welded
> I-beam frame with a drip tray at its foot and a faded hazard-striped base plate (stripes, no lettering). (2) A tall wall-standing weapon
> locker, about chest height on a man and as wide as his arm span is half: a riveted steel cabinet with one door hanging open on a bent hinge,
> inside a rack of three heavy rifles with taped grips and a shelf of ammunition boxes (blank). Oily, rusty in the seams, a sodium-orange
> glint on the upper-left edges, cold rim behind right. Both must read as worth looting at 50 pixels tall: the suit's silhouette and the open
> door are the shapes that matter.

**A2. Edit: looted** (send A1's image back)
> Same image, same objects, same camera and light. Change only: the stand is empty except a torn hose and the helmet lying on the drip tray; the
> locker's rack is empty and one ammunition box is spilled on its shelf.

**A3. Overgrown look, intact** (new image, same conversation, landscape 1536x1024)
> The same two objects, same designs, same camera and light, but found deep below in the Sleeper's halls, where the hardware is being
> rewritten: ribbed bone-white growth and wet dark tissue have grown in through the seams and joints of the stand and the cabinet, fusing them
> to the floor at the base. Thin vertebra-like ridges follow the I-beam. The growth stays inside the silhouettes and grows from within, nothing
> stuck on the front. The suit is still recognisable. Palette: the same steel, plus bone (#ae9c8e) and an oily near-black with a faint wet
> sheen. No eyes.

**A4. Edit: overgrown, looted:** as A2, applied to A3's image.

## B. Fire and flesh: Choir pyre, growth vat

**Setup message:** paste Style bible A, then E with N = 1 (a fresh conversation for each object), then F for the flame phases.

**B1. Choir pyre, burnt out first** (square 1024x1024)
> One object: a ritual pyre built by a deranged colony choir in a cave, about one and a half times a man's height. A tall tripod of three
> scorched steel pipes lashed together with cable, and at its top a cradle of charred bones, broken tablets of dark carved stone and a cracked
> miner's hard hat, heaped and burnt black. Ash and wax drips run down the pipes; a ring of old candle stubs and wax at the foot. Burnt out, no
> fire, no glow: cold charcoal, grey ash, bone. Heavy, readable silhouette; it will be shrunk to 64 pixels tall.

**B2. Edit: lit, four flame phases** (send B1's image back)
> Same image, same pyre, camera and light. Make four copies side by side, left to right, identical except for the fire burning in the top
> cradle: flame phases 1 to 4 of a steady, slow burn (a tall core of deep orange #f09a18 to pale yellow at the base, ragged dark-red tips,
> a few sparks), the fire drawn as light, restrained, not a fireworks display. Only the fire changes between the four.
> *(If ChatGPT drifts the pyre between copies, keep one copy and use our tween tool on three flame-only phases instead: ask for "only the
> flame, four phases, on pure black, no pyre".)*

**B3. Growth vat, dormant** (square 1024x1024)
> One object: a Dreaming Flesh "cauldron", about as tall as a man and wider than it is tall. Once a colony bio-reactor vat, a riveted steel
> drum with a thick glass window, now grown into: its shell is wrapped in ribbed, wet, deep-red tissue (#7c1828) and pale bone struts that root
> it into the floor, with cables and tendons fused into the same mass. Through the cracked window, and through an opening on top ringed with
> soft membrane, you can see a dark, thick fluid, unlit. Something curled and indistinct is suspended in it, only a shape. No eyes, no face,
> no gore spill. Readable at 56 pixels: the round drum, the window and the opening on top are the shapes.

**B4. Edit: lit, bubble loop** (send B3's image back)
> Same image, same vat, camera and light. Make four copies side by side, identical except the fluid now glows from within with a pale
> amniotic flesh-white light (#ffc8b8 at the core, deep rose at the edges), seen through the window and at the opening on top, with a slow
> bubble rising in it: phase 1 to 4 of one bubble climbing and breaking at the surface. Only the glowing fluid and the bubble change.

## C. Husk shrine figures and the Workings wall lamp

**Setup message:** paste Style bible A, then E with N = 3 for C1, and N = 1 for C3.

**C1. Kneeling husks, three poses** (landscape 1536x1024)
> Three separate figures, left to right, the same character in three poses: a Husk, a colony miner who went down the shaft and came back
> wrong (filthy orange-brown mining coveralls with grey reflective bands, a cracked hard hat with a dead headlamp, heavy boots, one glove
> missing, too thin, grey waxy skin, and along the spine a ridge of fused vertebrae grown out through the split coveralls). (1) Kneeling
> upright, facing away from us and slightly to the left, forehead nearly touching an unseen wall, arms hanging. (2) Kneeling bowed forward,
> hands flat on the floor, facing away to the left. (3) Kneeling and sitting back on the heels, head tipped up and to the side as if
> listening, facing away to the left. Still, not dead: they must look exactly like the walking Husks, same palette and same scale (kneeling
> about two thirds of a standing man), so the player can't tell which ones will stand up. No gore, no zombie cliché.

**C2.** No edit pass. These have no lit state and no second state.

**C3. Workings caged wall lamp, dead first** (square 1024x1024)
> One object: a small industrial wall lamp of a failing mining colony, mounted on a flat wall that runs from the upper left to the lower right
> of the picture (we see the lamp from an isometric game camera, about 30 degrees down; the wall itself is not drawn, only the lamp and its
> bracket). A heavy cast-iron wall bracket with two bolts, a short arm, and a round sodium lamp globe inside a welded steel wire cage, a cable
> in a rusty conduit running down out of frame. The glass is grimy and dark, the lamp is off, a dead moth on the cage. About the size of a
> man's head; it will be shrunk to about 20x28 pixels, so the cage bars must be few and bold (four or five).

**C4. Edit: lit** (send C3's image back)
> Same image, same lamp, camera and light. Change only: the lamp is on, the globe glows a warm sodium orange (#f09a18, near-white at the
> filament), the cage bars silhouetted against it, a faint orange spill on the bracket. No light rays, no lens flare.
> *(We mirror the result for the other wall face, L and R. Keep the bracket symmetric enough that mirroring reads.)*

### How we judge these
- At 1x in `tests/art_shot.gd` on its tier floor and under the hero lamp at shade 0.5: the silhouette alone must say what it is.
- Lit and dead (or full and looted) states differ only in the changed part. `glow_masks.py` diff, then a check sheet.
- Under the style bible palette: saturated colour only in the flame, the vat glow and the lamp. Run the saturation-budget check (research rec C2).
- The kneeling husks against `actors/husk` idle at the same scale: they must look the same.
