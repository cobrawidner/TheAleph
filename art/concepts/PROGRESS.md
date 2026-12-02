# SUBSTRATA item art: progress log (v3, Blender pipeline)

Pipeline: `tools/blender/*.py` (models, run with Blender 5.3 headless) -> `out/v3/<category>/<slug>_4x.png`
-> `python tools/post_v3.py` -> `out/v3/<category>/<slug>.png` (1x, 29 px/cell) -> `python tools/sheet_v3.py <batch> <cats...>`.
Render: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python tools/blender/weapons.py -- [category|slug ...]`
(the first render in a session compiles GPU kernels, about 2 minutes; then about 1.5 s per icon).

- 2026-11-13 batch 1 weapons: DONE, 29 bases (6 blades, 6 cutters, 6 breakers, 6 firearms, 5 psi-staves). Sheet: out/v3/sheet_weapons.png.
  Weak: plasma_cutter (head reads as a blob), phase_blade (purple flicker is loud), rift_cleaver (dark on dark), flare_pistol (clean).
  Next: batch 2 armor (suits, helmets, shields) in tools/blender/armor.py.
- 2026-11-13 batch 2 armor: DONE, 22 bases (8 suits, 7 helmets, 7 shields). Sheet: out/v3/sheet_armor.png. Weapons re-rendered with lighter blood calibration.
  Weak: kinetic_barrier (field reads as a slate plate, not energy), flak_vest (small in its cell), void_plate (purple seams loud).
  Next: batch 3 jewelry looks, shards x5 grades, glyphs (tools/blender/small.py).
- 2026-11-13 batch 3 jewelry/shards/glyphs: DONE. 6 jewelry looks, 35 shards (7 types x chipped/flawed/normal/perfect/cosmic, rendered per grade: size, chips, fracture, brightness, cosmic starfield), 12 glyph tablets (incised frame, per-tablet index marks and a sheared edge so each reads as one of an endless set). Sheet: out/v3/sheet_small.png.
  Weak: ember/nova shards are flat-bright (little facet read), neural_ring_c dark.
- 2026-11-13 batch 4 consumables/misc: DONE. 20 consumables (healing/mana injectors x minor/lesser/normal/full, full restore, 4 serums, scan, beacon, pattern scroll, 4 data-cores), 12 misc/quest (credits x3, zahir, cocoon, found log, canteen sign, pure crystal, fungal sample, alien power coil, archivist data-core, choir reliquary). Sheet: out/v3/sheet_consumables_misc.png.
  Zahir per the Borges brief: nested frames recede deeper than the box, a mirror wall shows a lit doorway that isn't there, two edges fail to meet.
  Weak: credits piles (chits read as small brass bits), alien_power_coil glow banding.
  Next: batch 5 uniques, two per base (tools/blender/uniques.py).
- 2026-11-13 batch 5 uniques: DONE, 102 icons (2 per base: 29 weapons + 22 armour), out/v3/<category>/unique_<base>_1|2.png.
  _1 Choir relic (blackened, gold edges, faint etched script, oxblood lacquer, prayer strips and bone charms); _2 Strata (as if it
  existed before anyone made it: mineral crust, crystals grown through, a faint dark twin slightly out of register).
  Sheets: out/v3/sheet_uniques_weapons.png, out/v3/sheet_uniques_armor.png.
  Weak: these are generic transforms of the base models, so a unique's silhouette matches its base; kinetic_barrier uniques
  still read as plates. Next step if wanted: bespoke models for the most important uniques, and revisit plasma_cutter,
  kinetic_barrier, credits piles, ember/nova shards.
- TOTAL v3: 238 icons (29 weapons, 22 armour, 6 jewelry, 35 shards, 12 glyphs, 20 consumables, 12 misc, 102 uniques), each with a _4x render.
- Render budget (user, 2026-11-13): final art is what shows at 640x480 (icons at 29 px/cell, floor drops and characters about 40 px). Never render
  above 4x (116 px/cell; 232x348 max). Defaults now Cycles 48 samples + denoise, 4 bounces, one Blender job at a time; keep only the
  _4x render per icon. Describe the look as "640x480 fidelity" (D1/D2), not pixel art.
- 2026-11-13 user review fixes:
  - Rings DONE: the "blocky artifact" was each ring's setting (port / circuit plate) floating in the middle of the hole and the near face-on
    view. Rebuilt all three lying flat with the setting on the band, tilted toward the viewer; black stone ring slimmed (band 0.05) with sheen.
  - Shards DONE: two gem shapes. CUT (faceted brilliant, 7/8/8/12/16 facets by grade): ember, static, lens, nova. CAB (domed cabochon or
    rough nodule): umbral (black with a violet rim), marrow (bone nodule), lotus (iridescent green). Per-facet sparkle from the flat normal;
    chipped = broken and dull, flawed = nick plus inclusion or crack, cosmic = starfield plus halo. Sheet: out/v3/sheet_small_v2.png.
  - Next: rebuild suits, helmets, shields as modelled objects (armor_v2), then their uniques.
- 2026-11-14 armor rebuild DONE (self-graded at 1x, max two redos each). 22 bases rebuilt from lathed profiles (helmet crowns, brims, rolled
  rims; contoured torsos and limbs with cloth folds), plates conforming to the body (abdominal lames, layered domed pauldrons, hardsuit bellows),
  straps and buckles, rivets, curved shield profiles with rims, impacts and welds, wire-lattice energy field. Sheet: out/v3/sheet_armor_v2.png.
  Flagged after 2 redos: visor (face opening still reads as a frown), blast_plate (grip bar reads as a slot), riot_shield (slab-like).
  Borderline: void_plate (oversized pauldron dark at 1x), exo_helm.
- 2026-11-14 armor uniques DONE (44). Both variants now change the silhouette: relic adds an iron and bone spike crown (helmets), a torn tabard and
  bone chain (suits), a spiked iron boss and hanging chains (shields); strata adds crystal spires at the silhouette's extremes. Unique fields dimmed.
  Sheet: out/v3/sheet_uniques_armor_v2.png. Flagged: strata spires repeat the same formula on every piece; shield chains break into dots at 1x;
  unique_deflector_plate_1 gold rim reads as a stray loop. Next if wanted: bespoke unique models; weapon uniques still use the older transform-only recipe.
- 2026-11-14 GPU: lib.setup_render now forces Cycles OPTIX on the RTX 4060 Ti (CUDA fallback), logs "RENDER DEVICE", and raises instead of
  falling back to the CPU. Blender user prefs saved with OPTIX (saved from a normal session so the user's other prefs were kept). Launch batches
  with tools/blender/render.ps1 <script.py> [items]: one process, below-normal priority, output in %TEMP%\substrata_render.log.
- 2026-11-14 armor uniques rework DONE: all crystal growths removed from armor uniques (weapon uniques untouched). Each strata (_2) piece has its
  own graft (GRAFT table in uniques.py): eyes (flak, riot, command helm, sealed helm, ballistic, aegis), antique bronze (padded, hardsuit,
  hard hat, visor, deflector, blast plate), pale alloy spirals (survey, void plate, combat helmet, riot shield, kinetic), ritual iron
  (coveralls, exoframe, mining helmet, exo helm, tower ward). Tendril growth was dropped: it read as an object floating in front of the
  armour; a twist warp was tried and dropped (it smeared the forms). Relic chains thickened; deflector relic rim kept plain.
  Sheet: out/v3/sheet_uniques_armor_v2.png. Flagged: ritual iron barely visible on coveralls_2 and exoframe_2, faint on mining/exo helm.
- 2026-11-14 eyes/spirals/iron pass (2 rounds, GPU): eyes are now small, uneven (one main plus one or two small), sunk into the surface, with heavy wrinkled
  half-closed lids, yellowed bloodshot sclera, slit pupils, no glow. Spirals are inlaid wire in a cut channel, snapped point by point onto the armour
  surface. Iron bands and cages are sized from the actual surface so they sit outside the silhouette, in rust-brown iron with bright edges.
  combat_helmet and kinetic_barrier strata switched to bronze. Base visor: wide faceplate opening (brow to jaw) with a dark padded interior;
  its two uniques re-rendered to match. Sheets: out/v3/sheet_armor_v2.png, out/v3/sheet_uniques_armor_v2.png.
  Flagged: void_plate_2 and riot_shield_2 (inlaid spiral lost at 1x), kinetic_barrier_2 (bronze boss floats in front of the lattice),
  eyes on flak_vest_2 and command_helm_2 (read as small dark lumps more than eyes).
- 2026-11-14 ChatGPT pipeline READY: tools/chatgpt_pipeline.py. Drop sheets in chatgpt/sheets/<sheet id>.png and run
  `python tools/chatgpt_pipeline.py [sheet ids]`. It cuts each one-row sheet into objects (column runs; specks attach only near their object;
  a count mismatch is reported in chatgpt/out/report.md, never guessed), then fits each object into its cell (28 px per cell, per the brief),
  renders it at 4x and shrinks to 1x with binary alpha and the post_v3 grade. Shard rows share one scale so grade sizes survive.
  Outputs go to chatgpt/out/<category>/<slug>.png and _4x.png, compare_<category>.png (ChatGPT next to Blender), and report.md with 1x
  auto-flags (small, very dark, flat contrast, stringy). Tested on fake sheets in chatgpt/test/.
  Cell size settled at 29 px (InventoryPanel.CELL); pipeline constant set to 29.
- 2026-11-15 ART DIRECTOR role (ChatGPT as generator). Wrote chatgpt/art_needs.md (every non-icon asset, P0 = Milestone 6 slice first, with exact
  640x480 formats from the engine: 64x32 tiles, 56-px walls, 50-px doors, ~46-px actors, 29-px UI cells), chatgpt/style_bible.md (direction,
  10 core rules, palette, do/don't, ChatGPT limits and workarounds, setup messages A-G) and chatgpt/proof_prompts.md (Husk, Workings floor/wall/door
  set, Quartermaster). Blender is stopped. Next: proof images via ChatGPT once the icon loop frees the browser tab; then the puppet and tile projection tools.
