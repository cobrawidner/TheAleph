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

---

# 2026-12-05 Phase 3: overgrown armoury, Labs and Flesh wall lamps, second floors, vivisection props

To run in the **"Substrata art"** ChatGPT project, as for the theme props. Use **one conversation per id group**. In
every conversation, paste **Style bible A** (the shared preamble from `style_bible.md`) first, then the format block
named below, then the request. Save each output under the sheet name given, in `art/concepts/chatgpt/sheets/`.
`python tools/theme_props_2.py` cuts whatever has arrived and skips the rest.

**Edit-pass rule.** Lit and looted states are edits of the image they come from: attach that image and say "same
image ... change only ...". The pair then differs only in the changed part, so the glow and the looted state cut
cleanly. Don't ask for both states in one image.

**Re-roll rule.** Re-roll anything whose silhouette doesn't read at the target size (shrink the PNG to the stated
height and look at it at 1x), anything with text or numbers, and anything lit from the wrong side (the key light is
always upper left).

| id | Output sheet | Objects (left to right) | Cut to |
|---|---|---|---|
| P3-A1 | `aleph_armoury_cave_intact.png` | suit rack, weapon locker | `suit_rack_cave`, `weapon_locker_cave` (56 / 50 px tall) |
| P3-A2 | `aleph_armoury_cave_looted.png` | suit rack, weapon locker | `..._cave_open` |
| P3-A3 | `aleph_armoury_flesh_intact.png` | suit rack, weapon locker | `suit_rack_flesh`, `weapon_locker_flesh` |
| P3-A4 | `aleph_armoury_flesh_looted.png` | suit rack, weapon locker | `..._flesh_open` |
| P3-B1 / B2 | `aleph_labslamp_dead.png` / `aleph_labslamp_lit.png` | 1 strip lamp | `labs_wall_lamp(_dead)` + `_r`, glow (about 26x16) |
| P3-C1 / C2 | `aleph_fleshlamp_dead.png` / `aleph_fleshlamp_lit.png` | 1 lantern growth | `flesh_wall_lamp(_dead)` + `_r`, glow (about 24x30) |
| P3-D1 | `aleph_tex_silt.png` | 1 seamless texture | `caves/floor_silt` set |
| P3-D2 | `aleph_tex_boneplate.png` | 1 seamless texture | `flesh/floor_boneplate` set |
| P3-E1 | `aleph_vivisection.png` | restraint frame, instrument tray | `restraint_frame` (52 px), `instrument_tray` (30 px) |

## P3-A: overgrown armoury (edits of the colony sheets)

**Setup:** Style bible A, then E with N = 2. Attach the colony sheet named in each request.

**P3-A1** (attach `aleph_armoury_intact.png`) → `aleph_armoury_cave_intact.png`
> Same image, same two objects, with exactly the same outlines, proportions, positions, camera and light. Change only the
> surfaces: these were found deep in the Antechamber caves, abandoned for years in wet stone halls. Dark green-black moss
> grows in the seams and on the drip tray; pale, flat shelf fungus grows from the suit's shoulders and the locker's
> hinge side; old candle wax has run down the stand and the locker door in long pale drips; mineral crust whitens the
> lower third; a few tiny specks of faint bio-green glow (#6ae04e) in the moss, very few and very small. The growth stays
> inside the silhouettes and grows from within; nothing hangs off the outline. No eyes, no text.

**P3-A2** (attach `aleph_armoury_looted.png` and the P3-A1 result) → `aleph_armoury_cave_looted.png`
> Same image as the first attachment (the looted rack and locker), with exactly the same outlines, positions, camera and
> light. Give it exactly the same moss, fungus, wax and mineral crust as the second attachment, in the same places.
> Change nothing else.

**P3-A3** (attach `aleph_armoury_intact.png`) → `aleph_armoury_flesh_intact.png`
> Same image, same two objects, with exactly the same outlines, proportions, positions, camera and light. Change only the
> surfaces: these stand in the Dreaming Flesh, where the hardware is being rewritten by living tissue. Wet, ribbed,
> deep-red tissue (#7c1828) has grown in through every seam, joint and rivet line, fusing the stand's base and the locker's
> feet into the floor; thin pale bone struts and vertebra-like ridges follow the I-beam and the door edges; a faint wet
> sheen and a little violet (#58247a) in the deepest folds. The suit and the rifles are still recognisable. The growth
> stays inside the silhouettes and grows from within; nothing is stuck on the front. No eyes, no faces, no gore spill.

**P3-A4** (attach `aleph_armoury_looted.png` and the P3-A3 result) → `aleph_armoury_flesh_looted.png`
> Same image as the first attachment (the looted rack and locker), with exactly the same outlines, positions, camera and
> light. Give it exactly the same tissue, bone struts and sheen as the second attachment, in the same places. Change
> nothing else.

## P3-B: Labs emergency strip lamp (Halcyon level lamp)

**Setup:** Style bible A, then E with N = 1.

**P3-B1** (square 1024x1024) → `aleph_labslamp_dead.png`
> One object: an emergency strip light from a failing sterile research lab in a mining colony, mounted on a flat wall
> that runs from the upper left to the lower right of the picture. We see it from an isometric game camera, about 30
> degrees down; the wall itself is not drawn, only the lamp. A long narrow steel housing, about as long as a forearm,
> with a frosted tube behind a guard of four or five bold bars, a small junction box at one end, and a short length of
> conduit running down out of frame. Off-white enamel chipped to bare steel, grimy, one end-cap cracked. The lamp is off:
> the tube is dark grey. It will be shrunk to about 26x16 pixels, so keep it bold and simple.

**P3-B2** (attach P3-B1) → `aleph_labslamp_lit.png`
> Same image, same lamp, camera and light. Change only: the tube is on, glowing a cold blue-white (#bfe8ff, near-white at
> the centre of the tube, fading to the tube's ends), with the guard bars silhouetted in front of it and a faint cold
> spill on the housing. No rays, no lens flare, no bloom past the housing.

## P3-C: Flesh lantern growth (Dreaming Flesh level lamp)

**Setup:** Style bible A, then E with N = 1.

**P3-C1** (square 1024x1024) → `aleph_fleshlamp_dead.png`
> One object: a growth on a wall in the Dreaming Flesh, on a flat wall that runs from the upper left to the lower right of
> the picture (isometric camera, about 30 degrees down; the wall itself not drawn). Out of the wall comes a short, ribbed
> stalk of deep-red tissue (#7c1828) that has swallowed an old colony lamp bracket (two bolts and a bent arm still show
> through), ending in a hanging, translucent sac of membrane the size of a man's head, veined, with thin bone ribs around
> it like a lantern cage. Dormant: the sac is dark, slack, the fluid inside murky. No eyes, no face. It will be shrunk to
> about 24x30 pixels, so the stalk, the cage ribs and the sac must be bold, simple shapes.

**P3-C2** (attach P3-C1) → `aleph_fleshlamp_lit.png`
> Same image, same growth, camera and light. Change only: the fluid inside the sac glows from within, a hot pale core
> (#ffc8b8) above its centre fading through rose (#e8606a) to a dark membrane at the rim, as if seen through skin. The
> bone ribs are silhouetted against it, with a faint rose spill on the stalk. No rays, no bloom past the sac.

## P3-D: second floor textures (for tile_project.py)

**Setup:** Style bible A, then D (the floor texture format: a square seamless tiling texture, straight down, even light
from the upper left, nothing standing up out of it).

**P3-D1** (square 1024x1024) → `aleph_tex_silt.png`
> The floor of a deep cave hall: packed grey-ochre silt pressed flat and hard by generations of bare feet. Faint ripple
> marks, a few small embedded stones and bone chips, shallow overlapping footprints, old wax drips gone grey, damp darker
> patches. Low contrast and even overall value (a dark-to-mid grey-ochre, never bright), with no single feature large
> enough to repeat visibly. It must tile seamlessly on all four edges. No cracks running edge to edge, no puddles, no text.

**P3-D2** (square 1024x1024) → `aleph_tex_boneplate.png`
> A floor of fused flat bone plates, like a vast skull's sutures or a tortoise's under-shell: exactly 2 by 2 roughly
> square plates in a regular grid, with seams along all four image edges and through the middle both ways (straight and
> evenly spaced, aligned with the image edges). Each plate is slightly domed, pale bone (#ae9c8e) darkened with age and
> grime, with fine wavy suture lines inside it. The seams between plates are deep and dark, with thin wet red tissue
> (#7c1828) showing in them. Even light; it must tile seamlessly on all four edges. No skulls, no faces, no text.

## P3-E: vivisection bay props (Halcyon Labs)

**Setup:** Style bible A, then E with N = 2.

**P3-E1** (landscape 1536x1024) → `aleph_vivisection.png`
> Two separate objects, left to right. (1) A restraint frame from a lab that experimented on people: an upright steel
> examination board on a heavy hydraulic pedestal, tilted a little back, as tall as a man, with thick leather and steel
> straps at wrist, ankle and chest height (open, empty), a padded head clamp, chipped off-white enamel, dark dried stains
> run down the board and pool on the pedestal foot. (2) A wheeled surgical instrument tray on a stand, waist high: a steel
> tray with a raised lip holding a bone saw, clamps, a rib spreader and scalpels laid out in a row, a drip of dried dark
> blood off one corner, a stained cloth half over the tools. Sterile white and steel, cold and clinical; dried blood
> dark red-brown only. No body, no gore, no text or numbers. Bold, readable silhouettes at 52 and 30 pixels tall.

# 2026-12-06 Workings stairs, art director (user: "talk to ChatGPT, not Blender")

Run in the **"Substrata art"** project, **one fresh chat per object**. Paste Style bible A, then E with N = 1, then the
request. Optional: attach the user's structure reference (out/_ref_do_not_commit/user_stairs_*_reference.png) with
"structure only: do NOT copy its stone style, its arches or its shapes; repaint the idea as our colony steel".
Save as `chatgpt/sheets/aleph_stairs_down_w.png` / `aleph_stairs_up_w.png` (move the current ones to sheets_rejected).
Cut with props.py-style crop to world/workings/stairs/, anchor = footprint centre.

Geometry lesson (worked out in the projection maths; keep it in the prompt): at this camera, steps that descend AWAY
from the viewer collapse into a flat ramp or disappear behind the near wall. Steps read only when their risers face the
viewer: stairs down must drop TOWARD the viewer; stairs up must climb AWAY from the viewer.

**ST-D** -> `aleph_stairs_down_w.png`
> A stairwell head standing on the floor of a mining-colony room, seen from the isometric game camera (about 30 degrees
> down, the square footprint drawn as a diamond: corners pointing up, down, left, right). Footprint 2 x 2 floor tiles
> (about two human body lengths on each side). Four solid walls of rusted, riveted steel plate on ALL FOUR sides, about
> waist high on a human, a heavy square steel post at each corner standing a little taller, a flat worn steel cap along
> the wall tops, a faded yellow-and-black hazard band under the cap. Open at the top, no roof, no railings on top.
> A narrow doorway in the LOWER-LEFT wall, close to its bottom corner, open down to floor level, with a hazard-striped
> threshold. Inside: from the doorway a grated steel catwalk at floor level runs along the inside of the right-hand wall
> to a landing across the back wall. From that back landing a steep flight of heavy steel steps with yellow-painted nosings
> drops DOWN TOWARD THE VIEWER along the left half of the interior, below the floor: the top three or four steps clearly
> visible with their risers facing us and lit, each one deeper, the rest sinking into black darkness and passing out of
> sight under the near (lower-left) wall. A pipe guard rail along the catwalk's open edge over the drop; a pipe handrail
> on the left inner wall following the steps down. A small caged sodium lamp on the inside of the back wall. Nothing
> drawn outside the walls, no floor around it. Bold value shapes: lit left faces, darker right faces, black depth.

**ST-U** -> `aleph_stairs_up_w.png`
> A stairway built INTO the back wall of a mining-colony room, seen from the isometric game camera (about 30 degrees
> down). The room's wall runs from lower left to upper right behind it. A substantial flight of heavy steel steps with
> yellow-painted nosings climbs AWAY from the viewer, toward the upper right, into a tall dark doorway cut into a massive
> riveted steel portal housing that stands in the wall line and rises higher than the room wall (about twice a human's
> height), with a heavy riveted girder lintel and a faded hazard band over the opening. Inside the doorway the steps keep
> climbing out of sight, faint warm light falling down them from the level above. On the left of the flight a solid
> full-height steel buttress wall; on the right a low steel parapet riding the steps with a pipe handrail, so the whole
> flight is visible. At the foot of the flight two wide curved steps fan out onto the floor in a half-round, an inviting
> entrance. Footprint: the flight and fan cover 2 x 2 floor tiles in front of the wall; the housing is 2 tiles wide.
> Risers face us and catch the key light. Rusted, riveted, oily steel; no text.

Re-roll if: the steps run the wrong way (down-stairs going away from us, up-stairs coming toward us), any railing stands
on top of the down-stairs walls, the walls are missing on any side, the lighting is from the right, or anything has text.
