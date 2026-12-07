# Art log (world, actors, proof)

## 2026-11-22 Proof: Workings tiles, Husk, Quartermaster
- ChatGPT project "Substrata art": empty instructions and no files (read, not changed). Every chat is in that project.
- Textures (chatgpt/sheets): w_floor_rock, w_floor_plate, w_wall_rock -> tools/tile_project.py -> world/workings/
  (floor_rock grid 4 shade 1.7, floor_plate 6 variants snap shade 1.6, wall_rock 6 variants top=floor_rock shade 1.7).
- Husk: one chat, turnaround (husk_turn) then parts sheets husk_S/SW/W/NW/N as follow-ups in the same chat.
  tools/puppet.py with proof/husk_puppet.json -> actors/husk (64x80, anchor 32,72, idle 6 / walk 8 / attack 10 / hit 4 / death 12, 8 dirs D1 order).
  N sheet drew the bone-growth arm on the wrong side: "swap_arms": ["N"].
- Quartermaster: one chat, qm_turn then qm_S..qm_N with a cleaver row; proof/qm_puppet.json -> actors/quartermaster
  (96x112, anchor 48,102, height 67 = 46 x 1.45, heavy style). N: swap_arms plus lead_A (cleaver in the A hand from behind).
- puppet.py changes: one uniform scale per view (keeps drawn proportions), per-config visible fractions, limb widening,
  shoulder offset, swap_arms, lead_A, death stays centred on its tile.
- Proof images in proof/: compare_room_1x/2x.png (before = mock_scene placeholder mode, after = new art, same room),
  compare_actors_3x.png, husk_anims_3x.gif, qm_anims_2x.gif, scene_*.png.
- Send scripts: follow-ups detect a new image by src not seen before sending (counts break when ChatGPT unmounts old images).

## 2026-11-23 Walk fix (user: S/N walks slid with no steps)
- puppet.py: front/back views now step by lifting. A leg whose knee is bent rises (hip joint up 12% of leg, shin
  foreshortened 30%); the forward-swinging foot drifts toward the camera in S/SW (lower, slightly larger) and away in N/NW;
  hips sway 1 px over the planted foot with a 3 degree torso counter-roll (half on the head); body dips 2.2 px on
  contact with the planted legs flexing so a planted foot never leaves the floor. Weighted by KFS (1 at S/N, 0.55 diagonals, 0 at W).
- Measured at 1x: Husk S lifted foot clears the floor by 8-9 px, planted foot stays at 71-73 (anchor 72);
  Quartermaster S/N lift 9-10 px. W view unchanged.
- Re-rendered actors/husk, actors/quartermaster, proof/husk_anims_3x.gif, qm_anims_2x.gif; new walk-only
  proof/husk_walk_3x.gif, qm_walk_2x.gif and husk_walk_SN_strip_4x.png.

## 2026-11-23 Walk fix reverted (user preferred the earlier walk)
- puppet.py: foot lift, foot drift, hip sway with torso/head counter-roll and the S/N contact dip removed; back to the
  pre-change walk (original 1.2 px passing bob in every view). Other puppet.py features unchanged.
- Re-rendered actors/husk/*, actors/quartermaster/*, proof/husk_anims_3x.gif, proof/qm_anims_2x.gif.
- Deleted proof/husk_walk_3x.gif, qm_walk_2x.gif, husk_walk_SN_strip_4x.png.

## 2026-11-23 Batch 1: player classes (Marine, Scout, Psion)
- One fresh chat each in the Substrata art project: turnaround, 5 parts sheets (S/SW/W/NW/N), bust portrait.
  Parts prompts now label limbs anatomically (A = the character's own right, B = left, in every view, with a per-view
  note where that falls); row 4 carries the weapon (and the Marine's shield).
- puppet.py additions: row 4 may hold two items (weapon, shield); "anatomical" (A/B on the picture's right in NW/N);
  "item_grip" (where the hand holds the item); shield strapped mid-forearm on the off arm, drawn in the right layer per
  view; anims "block" and "cast"; style "rifle" (shoulder, fire with kick). Limbs raised past horizontal in S/SW/NW/N
  now keep pointing forward (they flipped backward before); this changes the raised part of the Husk and Quartermaster
  attacks slightly; walk frames are byte-identical (checked).
- tools/portrait.py: bust -> 200x260 class-select portrait with the icon grade.
- Outputs: actors/marine (idle 8, walk 8, attack 12, block 4, hit 4, death 12), actors/scout (idle 8, walk 8,
  attack 12 rifle, hit 4, death 12), actors/psion (idle 8, walk 8, attack 12, cast 12, hit 4, death 12), all 64x80,
  anchor (32,72), 46 px figure, 8 dirs D1 order, json per actor. classes/: *_portrait.png, portraits_sheet.png,
  *_anims_3x.gif, scene_classes.png/_2x, *_puppet.json. Sources at full res in chatgpt/sheets (marine_*, scout_*, psion_*).
- Send script: new images are detected by their response id (data-response-body), not the blob src, since ChatGPT
  re-mounts old images with new blob URLs. Shipping handles up to 3 parts.
- Tier 4 (Dreaming Flesh) queued in chatgpt/art_needs.md after Tier 3, before town.

## 2026-11-23/24 Batch 2: Tier 1 families and Workings tiles
- Chats (Substrata art project, one per character): scuttler (turn, 5 parts, a heads sheet: Snapper + Chitterjaw),
  thrall (turn, 5 parts, blasting-charge item), overseer, foreman, weakone, lampeater (turn used; its parts sheets came
  out already pitched for a quadruped, so the limb rig could not use them). Tile/prop chats: w_wall_panel, w_doors,
  w_decals, w_pools, w_stairs, w_containers, w_decor1, w_decor2, w_mono1, w_mono2.
- Actors (actors/<id>/, json per actor, 8 dirs D1 order; walk = the approved original):
  scuttler 48x48 (32 px, skitter+hunch), snapper and scuttler_chief (head swap from the heads sheet; Chitterjaw 64x64),
  drill_thrall 64x80, charge_thrall 64x80 (+ throw), thrall_overseer 64x88, foreman 96x112 (+ raise), weak_one 64x80
  (+ talk, cower), lamp_eater 64x56 (new tools/creature_anim.py: whole-body trot/lunge/collapse from the turnaround).
- Family variants by tools/recolour.py (rewritten: tint toward the monsters.json colour, brightness damped; the
  multiply version made blue/red neon): gaunt/swollen/black husk; brood/red/dark scuttler and snapper; corpse/scorched/dread
  thrall, charger, overseer; wick_gnawer, shadow_eater, bone_grinder.
- puppet.py: row clustering by vertical overlap (parts of different heights in one row), head_sheet + head_scale,
  item_sheet + item_to_forearm, styles skitter (and an unused quad experiment), hunch, poses cower/talk/raise/throw.
  Husk walk still byte-identical.
- Tiles (world/workings/): wall_panel (6) + wall_panel_low / wall_rock_low (16 px cutaways, tile_project --wall-height),
  doors (bulkhead, mine gate; closed/open; L/R faces) via tile_project door kind, decals (8) via decal kind,
  stairs_down (1 tile) and stairs_down2x2 (grid), containers/ (6 closed + 6 opened), pools/ (4), decor/ (20 props incl.
  issue counter, shelves, seated dead, Deep Bore 7 drill head, canteen sign, lift cage), monoliths/ (all 24).
  New tools: props.py (sheet of iso props -> sprites + props.json anchors), ground_items.py (233 ground items from art/icons
  -> world/ground_items/).
- Review: tier1/scene_tier1.png/_2x, tier1/*_anims_*x.gif.
- ChatGPT showed "A temporary limit is preventing this chat from loading" a few times after the receiver hop; the
  send script now reloads the chat when the composer is missing.

## 2026-11-24 Batch 3: Tier 2, Halcyon Labs
- Chats (one per character, Substrata art project): specimen (pipe), spine (spine launcher arm), drone (turnaround only),
  researcher, revenant, sigma, archivist (data slate), lastmarine (long blade); tiles l_floor, l_wall, l_doors,
  l_props1, l_props2, l_decals.
- Actors: specimen 64x84; spine_specimen 64x80 (+ cast = spine volley); security_drone 56x64 (creature_anim, new
  "hover" style: floats 6 px up, bob, recoil, falls when killed); pale_researcher 64x80 (+ cast); cryo_revenant 64x80;
  sigma 96x112 (+ cast = arc bolt); mad_archivist 64x80 (+ cast, talk); last_marine 64x104 (+ talk; tall frame for the
  raised blade). Variants by recolour: grafted/burnt/night specimen + spitter, sentry/riot/watch drone,
  analyst/doctor/director, frost_stalker/unseen/rime_weaver.
- Random uniques: 29 made by recolour from their monsters.json `base` (Tier 1-2 bases); 25 later-tier uniques wait
  for their families.
- Tiles (world/labs/): floor_tile (6, 4x4 ceramic, seams on tile edges), wall_lab (6) + wall_lab_low (cutaway),
  door_{lab,security}_{closed,open}_{L,R}, decal_* (8), props/ (20: cryo pods closed/open/broken/row, terminal,
  log terminal, gurney, specimen tank + broken, lab bench, filing cabinet, office chair, SIGMA vault closed/open,
  checkpoint desk, autopsy table, server rack, medical cart, biohazard bin, lab sink) with props.json.
- Review: tier2/scene_tier2.png/_2x, tier2/*_anims_*x.gif.

## 2026-11-24 Batch 4: Tier 3, the Antechamber caves
- Chats (one per character, Substrata art project): acolyte, chanter, deepone, wraith (turnaround), choirmaster (staff);
  tiles c_floor, c_fluid, c_bridge, c_wall, c_props, c_decals.
- Actors: choir_acolyte 64x84 (shamble; + stone = D1 gargoyle turn-to-stone/wake, new tools/stone_anim.py);
  choir_chanter 64x88 (+ cast); deep_one 64x80 (+ cast); geometry_wraith 72x84 (creature_anim); choirmaster 96x120
  (heavy, staff, + cast). Variants by recolour: choir_penitent/blood_penitent/choir_elder, ember/ash/high_chanter,
  deep_spitter/deep_matriarch, angle/fractal/null_wraith.
- Random uniques (11, recolour of their monsters.json `base`, strength 0.6): brine_mother, the_cold_choir, cantor_brass,
  the_burning_hymn, the_drowned_voice, the_obtuse_angle, gilded_penitent, the_last_corner, the_tide_that_waits,
  the_cold_vertex, elder_ossian. 14 Tier 4 uniques wait for batch 5.
- Tiles (world/caves/): floor_cave (6), floor_bridge (2x2 grid, carved causeway slabs, seams on tile edges),
  fluid_still (4) + fluid_anim_g{00,01,10,11}.png (glowing brine, 2x2 grid, 8 looping frames @6 fps, fluid_anim.json,
  preview fluid_anim_preview.gif), wall_cave (6) + wall_cave_low (cutaway), decal_* (8: bones, blood, sigil, footprints,
  brine_pool, crack, wax_ring, fungus), props/ (12: pillar, pillar_broken, tablet_carved, tablet_spiral, tablet_fallen,
  stalagmites, bones, crystals, throne, altar, candles, corpse) with props.json.
- props.py: new --close N (closing iterations) so clustered pieces (the candle ring) cut as one object.
- Review: tier3/scene_tier3.png/_2x (proof/scene_tier3.json), tier3/*_anims_*x.gif, tier3/tier3_roster_2x.png.

## 2026-11-24 Batch 5: Tier 4, the Dreaming Flesh
- Chats (one per character, Substrata art project): dknight (greatsword), hiero, spawn, varga, avatar (turnaround;
  its parts sheets were refused twice by ChatGPT's violence filter, so it is animated whole); tiles f_floor, f_wall,
  f_wallface, f_props1, f_props2, f_decals ("flesh"/"tissue" wording tripped the filter on the props sheet: reworded
  as "dark red alien organic growth" and split into two sheets of six).
- Actors: dream_knight 72x112 (puppet, heavy, greatsword, 55 px = body_scale 1.2); outer_hierophant 64x88
  (creature_anim, new "glide" style: robed casters drift just above the floor with a swaying hem, rise to cast; the
  limb rig made the robe read as trousers, so the hiero_S..N parts sheets are kept as sources only);
  spawn_of_the_sleeper 64x84 (puppet, + throw); varga 64x88 (puppet, + cast, talk); avatar 128x160 (creature_anim
  trot, 87 px = body_scale 1.9, new "cast" move: rears up and swells). Variants by recolour: dread_knight,
  steel_dreamer, blood_dreamer; hierophant_magistrate/cabalist/advocate; pale_spawn, deep_spawn, soul_eater_spawn.
  Sisters: sister_open_eye (red) / sister_shut_eye (dark green) = the Spawn rig re-rendered at 51 px (body_scale 1.1,
  tier4/sisters_puppet.json -> tier4/_build/spawn_tall) and recoloured at strength 0.75.
- Random uniques (14): recoloured from the family root (dream_knight / outer_hierophant / spawn_of_the_sleeper) rather
  than from their variant base, so tints do not stack: the_bent_knight, rustweaver_kade, graywake, the_hunting_shell,
  sir_ossuary, hierophant_mute, the_last_judge, the_vizier_of_salt, the_unkind_dream, the_pale_mother, starve_eye,
  want, the_nerve_widow, fleshdancer (graywake and the_hunting_shell with darker --color overrides; the record colours
  washed them to white).
- Tiles (world/flesh/): floor_flesh (6), wall_flesh (6) + wall_flesh_low (cutaway), wall_flesh_face_L/_R (a colonist's
  face and hands pressed out of the wall, on the left or right face; relief boosted to survive 1x), decal_* (8: veins,
  stain, membrane, teeth, void_ooze, bone_shards, blisters, sigil), props/ (12 + 1: nerve_cluster, nerve_cluster_dead
  (the torn one), nerve_cluster_pulse (8-frame strip, glowing nodes), crate_sunk, rover_sunk, cryo_pod_sunk
  (the half-swallowed Halcyon equipment), growth_pillar, rib_spine, flesh_pod, orb_stalks, tendril_mound,
  growth_altar, suit_sunk) with props.json.
- tools: creature_anim.py "glide" style and "cast" anim (trot style).
- Not done here: the two Tier 4 icons (gold_seal, unique_sealed_helm "The Last Watch") belong to the icon pipeline
  (art/icons, which already holds a unique_sealed_helm.png); left for the coordinator to schedule.
- Review: tier4/scene_tier4.png/_2x (proof/scene_tier4.json), tier4/*_anims_*x.gif, tier4/tier4_roster_2x.png.

## 2026-11-24 Floor feedback: brine banks + less sterile floors (all four tiers)
- Gold Seal icon: icons/gold_seal.png (29x29, from the stat_serum 4x render: amber-gold serum, gold foil over the
  stopper, a gold wax seal in place of the paper tag; post_v3 grade, binary alpha) + icons/gold_seal_4x.png.
- Brine banks (new tools/brine_banks.py -> world/caves/banks/): overlays for LAND cells touching fluid. The engine draws
  the fluid tile on the cell, then the overlay: transparent where the brine reaches in, then murky scummed shallows,
  green slime lip, mottled mineral crust with salt rings, an eroded rock lip lit from the upper left, a darker damp band,
  then plain cave floor. Irregular shoreline inside the tile, fixed depth on tile boundaries so every variant joins.
  All 46 reduced 8-neighbour cases x 2 variants (brine_bank_MMM_V.png); brine_bank.json gives bits, the reduce rule,
  by_mask, and the 12 named pieces (edge_SE/SW/NW/NE, outer_S/E/N/W, inner_S/E/N/W).
- Brine itself murkier: fluid_anim_g* and fluid_still_* darkened x0.72 and desaturated 25%.
- Floor wear (new tools/floor_wear.py): per tier 8 worn tiles (3 busy) + 3 2x2 feature pieces painted in ground space,
  with <floor>_set.json weights (plain 10, worn 4, busy 2; features at feature_chance 6 per 100 2x2 blocks):
  workings/floor_rock_* (oil with sheen, rust bloom, gravel, cracks, scuffed paths), labs/floor_tile_* (missing and
  broken ceramic tiles with dark subfloor and chipped edges, grime in the grout, water-damage rings),
  caves/floor_cave_* (uneven rock relief, pebbles, damp patches, a fissure feature), flesh/floor_flesh_* (veins,
  wet sheen). Plain tiles stay the common base; decals unchanged.
- mock_scene.py: "floor_set" (weighted tiles + features) and "fluid" (cells + anim + bank overlays) keys.
- Re-rendered tier1..4/scene_tierN.png/_2x; scene_tier3 now has an irregular brine pool with banks.

## 2026-11-24 Batch 6: town (Kessler's Reach) and townsfolk
- Chats (one per person, Substrata art project): tn_<name>_turn + tn_<name>_portrait (same chat) for bram, reyes,
  crane, mags, dunn, ama; tn_miner (three lying poses), tn_miner_portrait, tn_archive_portrait; tiles t_regolith,
  t_plating, t_domefloor, t_wall, t_props1, t_props2, t_backdrop.
- Townsfolk (actors/, ids from data/town.json): fabricator (Bram Okafor), medic (Dr. Nadia Reyes), crane, mags, dunn,
  ama: 64x80, 8 dirs, idle 8 + talk 6, animated whole from the turnaround (creature_anim; new "talk" move: weight
  shift and nod; they never walk). miner: 64x48, all 8 rows the same lying pose: idle 8 (breathing), talk 6 (propped on
  an elbow reaching up), death 8 (sinks back, goes still). Configs town/*_anim.json.
- Portraits 120x150 (town/portraits/): fabricator, medic, crane, mags, dunn, ama, miner, archive (the terminal's
  scanline face). Sheet: town/portraits_sheet.png.
- Tiles (world/town/): floor_regolith (8) + _set (wear, 2 features), floor_plating (6, seams on tile edges) + _set,
  floor_dome (6) + _set, wall_module (6) + wall_module_low, void (4 starfield tiles) + void_edge/ (crumbling rock lip
  over the void, all 46 neighbour cases x 2, same auto-tile json as the brine banks: brine_banks.py --style void),
  void_anim.json (void as a 2x2 set for mock_scene).
- Props (world/town/props/, props.json): canteen, fabricator_bench, medic_bay, crane_tent, archive_terminal,
  transit_lift (106x110), lamp_post, floodlight, antenna_mast, sat_dish, crate_stack, crate, oil_drums, fuel_tank,
  sandbags, mine_cart, pipe_stack, crate_bench.
- Backdrop: ui/backdrop_gas_giant.png (640x480, graded).
- Review: town/scene_town.png/_2x (proof/scene_town.json), town/townsfolk_idle_3x.gif, town/portraits_sheet.png.

## 2026-11-24 Batch 7: UI and effects
- Chats (Substrata art project): ui_steel, ui_glass (material textures), ui_vial, ui_hand, ui_title, ui_death,
  ui_loading, ui_classbg.
- UI (new tools/ui_build.py -> ui/, geometry read from ui/inventory/inventory_panel.gd, ui/hud/*.gd): inventory_panel
  296x304 (wells exactly at SLOT_RECTS, 10x4 grid of 29 px at (3,184), smoked-glass wells in a worn riveted gunmetal
  frame), character/patterns/quest/store panels (same frame, title bar, recessed glass page; store has a divider),
  hud_bar 640x60 at y=420 (8 belt wells at screen (204,426), vial sockets), vials (vial_empty, vial_frame with the
  24x92 glass cut out, vial_fill_mask, vial_highlight, fill_biogel, fill_psi; draw order in ui.json), cursors
  (cursor_hand from the gauntlet painting with a 1 px dark outline, cursor_hand_held, cursor_target reticle; hotspots
  in ui.json), screens 640x480 (title, death, loading, class_select_bg), backdrop_gas_giant. Fonts stay engine-side
  (not ChatGPT), as planned. Review: ui/mock_screen.png/_2x (scene + HUD + vials + open inventory + cursor).
- Effects (new tools/fx.py -> fx/, 31, procedural additive glow at 4x, binary alpha; fx.json lists frame size,
  frames, dirs, anchors): ember_lance / arc_spark / conduit_bolt / void_bolt (16 dirs x 6, + 6-frame impacts),
  pulse_burst (96x48 iso ring, 10), threshold (64x88 fire wall on one tile: rise 6 / loop 6 / fade 6), recall_portal
  (64x96 loop 10), mend / analyze (48x64 rising motes, 8), muzzle_flash (16, 3), tracer (16 dirs), thrown_charge
  (16, 4), explosion (64, 10), hit_sparks + hit_sparks_psi (24, 5), blood_<family> sprays (32, 6) and splat_<family>
  floor decals (3 variants) for red/ichor/void/brine/oil/pale (family map in fx.json). Reviewed: threshold redone as
  dense tongues spread over the tile diamond (first pass read as two bonfires on a V), portal given a dark swirling
  fill, thrown charge darkened (read as a white bar), blood sprays enlarged. Contact sheet: fx/fx_contact_2x.png.

## 2026-11-24 UI frames redone (ornate: D1 x Giger x Borges)
- Chats (fresh each): uix_border (gunmetal moulding with ribbed tube, fused vertebrae, ossified cable, engraved
  meander), uix_corner (bone-and-steel corner boss with a labyrinth roundel), uix_glass (etched smoked glass), uix_vellum
  (dark vellum), uix_housing (biomechanical vial cradle). uix_field came back as a second corner boss (unused); the field
  is ui_steel with a procedural engraved hexagonal-gallery pattern instead.
- New tools/ui_ornate.py -> ui/: inventory_panel (296x304: 7 px mouldings, 50 px corner bosses, vertebra arms along the
  top, vertebral spines in the gaps beside the body slot, bone-knotted divider over the pack, bronze-lipped glass wells
  with bone rivets at SLOT_RECTS, carved pack cells at (3,184)); character_panel and store_panel (etched glass page;
  store has a divider at y=200), patterns_panel and quest_panel (dark vellum page): 300x304 (the game code's size; the
  old art was 296), blank title band y 7-25 for the new font, page from (9,32), meander marginalia inside the page
  edges, small bosses on the left (text starts at x=10), big boss and vertebrae top right. hud_bar is now 640x130 placed
  at y=350: the band (screen 416-480) with belt cells at (204,426), the readied-pattern plate at (440,426), a clean
  centre for the info line, and two biomechanical housings rising around the vials' 24x92 glass at (16,368)/(600,368);
  transparent elsewhere. ui.json updated (screen positions, sizes, title bands, pages).
- Review: ui/mock_screen.png/_2x (town, store + inventory open, HUD, vials, cursor), ui/frames_sheet.png/_2x.
- Text-fit pass (coordinator): store_panel divider removed (plain page; divider_y dropped from ui.json); title arm
  shortened to 30 px and the top-left boss cut to 12 px, so every text panel has "title_text" [14, 8, 200, 17] free of
  ornament (titles up to 13 px, left-aligned); inventory gets an engraved credits plate "credits" [98, 164, 100, 14]
  under the body slot between the rings (pack divider moved down 2 px to y=179, spines shortened 6 px; slots, grid
  and cells unchanged). Tested with 13/11 px text; mock_screen and frames_sheet re-rendered.
- Alignment pass (coordinator: "janky"): tools/ui_ornate.py rebuilt around one frame family for all five panels:
  8 px moulding on every edge, the same 22 px bone-and-steel boss on all four corners, a 2 px inner bevel, and an
  ornament mask that every ui.json rect is checked against (3 px lip clearance). inventory_panel grew to 316x336 at
  screen (318,8) so the whole panel, pack included, sits inside one continuous frame; slots re-laid (sizes unchanged):
  head (129,14), amulet (198,16), hands (30,50)/(228,50), body (129,80), rings (59,146)/(228,146), credits plate
  (108,172,100,14), grid origin (13,196); a full-width rib at y=189 divides paper-doll and pack. Text panels 300x304:
  title_text (24,11,251,17), page (12,34,276,246). Floating vertebra arms removed. hud_bar now 640x170 at y=310: band
  from y=412 (belt at (204,426) clears its moulding), housings scaled so their windows hold the vial glass (glass at
  (27,347) and (590,347)), the band's top moulding runs into each housing's flank, readied plate (440,426,123,29)
  stops short of the right housing. Check overlays (every rect in 1 px magenta, 1x and 3x): ui/check/*_rects_*.png;
  automated check reports 0 crossings and both vial glasses inside their windows.
- Paper-doll pass: the two spines are replaced by one engraved silhouette of an armoured colonist sunk into the plate
  (helmet round the head well, neck seal, cuirass with seams behind the body well, pauldrons, arms out to gauntlets
  behind the hand wells, thighs cut off by the rib), dark low relief with a cut upper-left edge and a lit lower-right
  catch. Slots re-laid on the figure (sizes unchanged): head (129,13), amulet (196,48) at the right collarbone, body
  (129,82) (6 px clear of the head well), hands (26,56)/(232,56), rings centred under the hands (40,150)/(247,150),
  credits plate centred (108,176,100,14) with the divider rib broken round it. One well style everywhere (carved
  bronze lip, no corner studs). Check: 0 crossings; ui/check/inventory_panel_rects_1x/3x.png and
  ui/check/inventory_items_1x/3x.png (helmet, riot armour, knife, ballistic shield, two neural rings, glyph sigil).
- Silhouette from ChatGPT (user: the code-drawn one looked bad): chats uix_figure (marine relief, arms down; hands too
  low for the slot layout, kept as a source) and uix_figure2 (same bas-relief marine, arms out level at chest height,
  used). Fitted at 0.2065 scale with the helmet inside the head well and the hands centred in the hand wells,
  graded toward the plate's gunmetal (dark, low contrast), 4x box filter + hard edge, a 1 px cut line round it, cropped
  above the pack divider. Slots moved to the figure: hands (17,29)/(241,29), rings (32,124)/(256,124), amulet (196,46);
  head (129,13), body (129,82), credits (108,176,100,14), grid (13,196) unchanged. Check: 0 crossings;
  ui/check/inventory_panel_rects_*, ui/check/inventory_items_*.
- Silhouette v3 (user: arms down, crop at mid-thigh, a human soldier, not a robot): uix_figure3 (human marine, arms
  close to the body; hands landed under the body well, so kept as a source) and uix_figure4 (same marine in a relaxed
  A-pose, worn vest and webbing, raised visor, breathing mask with hoses; used). The receiver stored the previous chat's
  image for uix_figure3 at first; re-fetched from the page and re-shipped (both sources checked by eye).
  Fitted at 0.1364 (helmet top y 15, mid-thigh at the divider), D1 layout: hand wells beside the torso over the arms
  (50,48)/(208,48) with the hands showing just below them, rings under the hands (65,150)/(222,150), amulet by the
  right shoulder (194,13), head (129,13), body (129,82), credits (108,176), grid (13,196). 0 crossings.

## 2026-11-25 The Zahir (tesseract) icon redone
- Chat sheet_zahir (fresh, Substrata art project, the standard icon style preamble): a hand-sized casket of pitted dark
  metal fused with old bone, one corner folding inward, a face receding into nested hexagonal frames, a dim depth, no
  glow. Stored from the page directly (the receiver's stale-image glitch), then tools/chatgpt_pipeline.py at 2x2
  (manifest chatgpt/manifest_zahir.json, out chatgpt/out_zahir/misc/): 4x render, box filter to 1x, binary alpha,
  the icon grade. New icons/tesseract.png (58x58) + tesseract_4x.png; the old art/icons/tesseract.png (29x29) kept as
  icons/tesseract_old.png. Ground version world/ground_items/tesseract.png (32x16, ground_items.lay; old kept as
  tesseract_old.png; ground_items.json updated). Comparison: icons/tesseract_compare.png (old, new, healing injector,
  cosmic ember shard, riot shield, stat serum at 1x and 3x; old/new ground versions).
- Zahir variants (user: casket didn't land). Fresh chats zahir_a/b/c, each source captured straight from the chat page
  (sx_js_cap) and checked by eye, then chatgpt_pipeline.py at 2x2 (manifest chatgpt/manifest_zahir_abc.json):
  A = worn iron-and-wood puzzle box, a panel slid open on an impossibly deep stair corridor; B = battered brass pocket
  compass, lid open, cracked glass, seven needles over a labyrinth dial; C = a bone-and-blackened-iron ammonite whose
  spiral winds inward to a bottomless hole, an iron band round it. icons/tesseract_a/_b/_c.png (+_4x).
  Comparison on inventory cells at 1x and 3x: icons/tesseract_variants_compare.png. tesseract.png not replaced.
- Zahir box variants 2 (user picked the box; the sliding door read cheesy): fresh chats zahir_d/e/f, closed boxes only.
  D = iron-banded dark-wood box whose bands and faces join in an impossible Escher way; E = reliquary box whose lid is
  carved with a square labyrinth that sinks below the surface, a tiny keyhole at its heart; F = box bound in riveted
  bands and rusted chain with bone ribs and vertebrae growing out of the seams over the iron. The transfer glitch
  struck again (F first came through as a byte-identical copy of D): sx_js_cap now fetches the image's own blob URL
  instead of redrawing the <img>, F re-captured and checked by md5 and by eye. icons/tesseract_d/_e/_f.png (+_4x);
  compare sheet icons/tesseract_variants_compare2.png (current, A, D, E, F, injector, shard, riot shield, serum).
- Zahir wrong-geometry iterations (push D): fresh chats zahir_g/h/i, simpler builds, strong lit-top / dark-side values.
  G = Penrose-loop iron frame (ChatGPT drew it nearly as a normal framed cube; the loop doesn't read at 1x);
  H = tesseract box: outer iron-and-wood shell, solid inner cube, diagonal iron struts corner to corner, dark gap;
  I = Escher box with the near corner turned inward (reads at 1x as a notched block). Sources captured from the chat
  page and md5-checked (all nine Zahir sources distinct). icons/tesseract_g/_h/_i.png (+_4x);
  icons/tesseract_variants_compare3.png (current, D, G, H, I, then neighbours, 1x and 3x). Pick: H.
- Zahir D aged/cosmic surfaces (user: D's geometry is fine): fresh chats zahir_j/k/l with D attached as the reference
  image (new sx_js_attach pastes the stored zahir_d sheet into the composer before the prompt), surface only:
  J = worn non-human glyphs along the iron bands catching a faint cold light; K = star chart of pinpricks and fine
  lines in tarnished silver inlay on the wood faces; L = concentric rings of minute script spiralling round a sigil on
  the top face, iron pitted with verdigris. Shape and impossible joins held close to D in all three. md5-checked, eyed.
  icons/tesseract_j/_k/_l.png (+_4x); icons/tesseract_variants_compare4.png. Pick at real size: L.
- Zahir final: L promoted. icons/tesseract.png (+_4x) = tesseract_l; the casket kept as icons/tesseract_casket_old.png
  (+_4x) and world/ground_items/tesseract_casket_old.png. New ground item world/ground_items/tesseract.png via
  ground_items.lay (same rotate/squash/0.9 darken/binary alpha as the rest), ground_items.json entry updated.
  Check: world/ground_items/check_tesseract.png/_3x (beside riot shield, healing injector, cosmic ember shard on cave floor).

## 2026-11-30 Bunk locker (player stash, Mags's canteen)
- Fresh chat t_locker (town-props preamble, same iso camera and upper-left key light): a tall single-door mining-camp
  crew locker, dented, louvred vents, padlock hasp, half-scraped stencil number, rust and grime at the foot, a faint
  organic stain at one seam, door open a crack. Captured from the chat page (md5-checked), cut with props.py at 56 px
  tall -> world/town/props/bunk_locker.png (18x56, anchor (8,50) = floor point at its foot) + props.json entry.
  Proof: world/town/props/check_bunk_locker.png/_3x (dome floor, beside crate, oil drums and Mags).

## 2026-11-30 Kessler's Reach large structures
- Fresh chats (town-props preamble, same iso camera / upper-left key light): t_shaft, t_dome, t_dome2, t_module,
  t_quonset, t_small (bunk, generator, cable drum, burn barrel). Each captured from the chat page and md5-checked.
- world/town/props/ + props.json (file, size, anchor = footprint floor centre, footprint for multi-tile):
  shaft_head 140x168 [3,3] (open riveted A-frame headframe, winding wheel, cables into a dark square shaft, grated
  landing with a hazard rail open at the front corner, caged lamp); hab_dome 192x122 [3,3] (segmented shell, round
  hatch, warm round window, conduits, banked regolith, stencil); hab_dome_2 192x180 [3,3] (older, taller, half-buried,
  salvaged patch plates, radio blister and bent aerial, dead lamp, square hatch); hab_module 159x114 [3,2] and
  hab_module_long 191x126 [4,2] (Quonset) mirrored so their long axis runs along x; bunk_bed 46x52 [1,2] (mirrored so
  it runs along y); generator 40x38; cable_spool 27x32; burn_barrel 21x40, 3 frames side by side ("frames": 3, fps 8),
  procedural flame flicker over the painted fire.
- Proof: world/town/props/check_structures.png/_2x (proof/scene_town_structures.json): shaft_head, hab_dome,
  hab_module beside transit_lift with burn barrel, generator, cable drum, bunk, crate, drums, Mags and Dunn.

## 2026-12-01 Transit lift redrawn in true 2:1
- Fresh chat t_lift2 (open cage, winch, lamp, control box, hazard floor plate; gate and threshold on the front-left /
  +y side). ChatGPT's camera was rotated off 45 deg (floor edges ~1:4.4 on the left, ~1:2.2 on the right), so new
  tools/iso_fix.py re-projects it from its three visible base corners: a separate horizontal scale each side of the
  front corner (verticals stay vertical) plus a matching vertical shear, giving an exact 128x64 base diamond, then the
  usual 4x box filter, binary alpha and prop grade. world/town/props/transit_lift.png 141x147, anchor (70,125) = centre
  of the footprint's front tile, footprint [2,2], base corners in props.json; old sprite kept as transit_lift_old.png.
  Checks: world/town/props/check_transit_lift_1x.png and _3x (on regolith tiles with a magenta 2:1 diamond overlay).
- Transit lift, no warp (user: iso_fix changed the proportions). New chat t_lift3 with a canvas-drawn 2:1 wireframe box
  attached as the camera reference ("classic 2:1 dimetric, like Diablo 1 / Fallout 1"). Raw base edges measured from
  the silhouette's bottom profile: left 1:2.06, right 1:1.93, spans 412 vs 403 px (t_lift2 had been 1:3.04 / 1:1.88,
  563 vs 351). Only a uniform scale (0.1569) to the 128 px base: transit_lift.png 128x147, anchor (64,130), footprint
  [2,2], base corners in props.json. The warped one kept as transit_lift_warped.png (entry transit_lift_warped).
  iso_fix.py stays in tools but is not used for this sprite. Check: check_transit_lift_1x/_3x.png (final on floor with
  the 2:1 overlay, the raw generation at the same scale, the old warped version).

## 2026-12-01 Transit lift at 0.7x
- User asked for the cage at 0.7x its size. transit_lift.png is t_lift3 (the uniform-scale version) resized to 0.7 (Lanczos, binary alpha), centred on its 2 x 2 footprint; the full-size one is transit_lift_full.png. Done by the main session.

## 2026-12-01 Front-end menus (D1 flow)
- Fresh chats m_title (near-black sky, far headframe with one lamp on the horizon), m_menu (dark smoke over rock strata),
  m_sigil (the Sleeper's sign: a 3-fold hooked spiral in tarnished gold), m_logo (ALEPH wordmark; logo on hold while
  the wording is decided, source kept). New tools/menu_build.py -> ui/menu/: title_bg, menu_bg (centre darkened for
  text), select_bg (ui_ornate moulding and bosses OUTSIDE each rect, dark etched glass inside: title band 24-616 x
  18-58, left panel 24-244 x 82-412 with a bronze-lipped portrait well 44-224 x 98-198 and stats area below, right
  panel 266-616 x 82-412, button strip 266-616 x 420-466), sigil (12 x 30x30, a 120-degree turn of the 3-fold sign so
  it loops), button / button_hot (100x30), hero_marine/scout/psion (180x100 from the class busts, padded with their
  black ground for head and shoulders). menu.json lists sizes, frames and the select rects.
  Mocks: ui/menu/check/mock_title, mock_menu, mock_select, sigil_4x. m_logo first came through as a copy of m_title
  (stale capture), re-captured and checked.
- Logo dropped (user: the texture reads as AI-generated; the wordmark becomes code-set small caps). No logo.png. A
  "THE ALEPH" lockup was generated in chat m_logo2 before the change but not captured or processed. menu.json updated.
  The delivered menu art stays in ui/menu/ for reference while the menus move to plain D1-flat backdrops and frames.

## 2026-12-01 Sigil recoloured cold cyan
- The user picked cold cyan as the menu accent. sigil.png is the gold sigil (kept as sigil_gold.png) with its brightness mapped onto a dark-teal / cyan / near-white ramp. Done by the main session.
- 2026-12-01: sigil.png recoloured again to the Ficciones cover duotone (#223545 / #5B7C92 / #C2E6F7), the user's palette reference.

## logo_fx (title wordmark ghost-fire)
- tools/logo_fx.py -> ui/menu/logo_fx.png: 16 frames of 480x200 in a horizontal strip (7680x200), 12 fps, transparent with soft alpha (max about 0.66). No letters, effect layer only; aligned to wordmark_mask.png and drawn behind the code-set type.
- Look: about 80 smooth tongues, one every 5 px along the tops of the ALEPH capitals. Each starts 3 px inside the letter top, rises 26-54 px with height-growing sway, and lengthens and shortens on a sine cycle that fits 1 or 2 times into 16 frames. A soft rising noise varies the brightness and loops every 64 px (4 px a frame). The loop is exact by construction, with no cross-fade.
- Colour: mauve #A868A7 at the roots to steel #A6C9DA at the tips, desaturated by 20%. The tongues pass behind THE and fade out above it; the top 30 rows are empty.
- An earlier stretched-noise version read as speckle and was replaced.
- menu.json: "logo_fx": {"frames": 16, "fps": 12, "frame": [480,200], "file": "logo_fx.png"}.
- Checks: ui/menu/check/mock_logo_fx.png (1x title_bg + fx + bronze mask letters at 80,60), logo_fx_contact.png, logo_fx_preview.gif.

## 2026-12-04 D1 art research
- Wrote d1_art_research.md: why D1's art and its tech work, from DevilutionX source (light_tables.cpp: 16 ramp-shift
  tables, the last pitch black, linear falloff (r+1)*8; lighting.cpp sub-tile origin; objects.cpp light radii 3/5/8;
  missiles.cpp firebolt 8 / lightning 4 / fire wall pulse 2-12; palette.cpp cycling and fades; themes.cpp 17 themes;
  monstdat.tsv frame counts), Brevik (X-Com origin; Gartner's smooth lighting), Craddock/GamesBeat, Boris the Brave's
  generator write-up, Arne Jansson's critique, Maher (filfre), Uelmen, the Darkening of Tristram and D2R. Reddit not used.
- Recommendations mapped to room.gd lighting, tier art, puppet sheets, UI, tagged P0-P2. Top: projectile/spell light,
  sparse tier lamps (half dead), longer deaths plus a low-shade silhouette gate, D1-kit themed rooms, lair light tint
  0.85 -> ~0.6 with tier accents only, then sub-tile light.
- Appended "2026-12-04 D1 research additions" to chatgpt/art_needs.md. No game code, data or art/game touched.

## 2026-12-04 Review of the D1 recommendations as built
- Wrote review_2026-12-04.md from the in-game shots (spell lights, C1, themes, plated floors, light_compare, archive,
  lairs). No lamp_shot_*.png exist in user://, so the lamps were reviewed from data and incidental shots.
- Main finding: Room.glow_tint multiplies by the light colour, so coloured lights (spells, lairs, themes) darken what
  they light. The spell on/off diff shows G/B down 2-3 levels with up to -8 around the hero, and it is a large part of
  why the Growth Vat is dark. Proposed a luminance-normalised tint applied by the share of light above the lamp.
- floor_plate measures the same colour as floor_rock ((65,55,41) vs (70,60,46)). 00=03 and 01=02 are duplicates, and
  the variants' value spread (L 53-61) makes a patchwork. A redo is asked (art_needs R2).
- Pushed for falloff 2.2 (per-tier override, after the tint fix and lamps); C1 adopt after a v2 (accent ramps, no
  Bayer grid on flat areas, Workings first); theme guard cap, per-tier theme dressing, L5 lair tints still pending.
- Appended "NEW 2026-12-04 review additions" (R1-R4) to chatgpt/art_needs.md. No game code, data or art/game touched.

## 2026-12-05 Acting on the review: glow masks, floor_plate v2, C1 v2, theme-prop prompts
- Glow layers (review 2.1/2.3, art_needs R1): new tools/glow_masks.py writes art/concepts/glow/<path under art/game>/X_glow.png
  (same size as X.png, whole strip for animations, binary alpha, emissive pixels only, brightened). Picked from the
  source: floodlight heads, burn_barrel flames (3 frames, holes filled), town lamp_post, archive_desk screen, cryo_pod
  open/broken indicators, crystals, checkpoint_desk screens, nerve_cluster_pulse nodes (8 frames). Painted where the
  stand-in has no lit part: Workings lamp_post globe (sodium ramp, hot spot upper left), candle flames on the 7 wicks,
  orb_stalks' 6 orbs (flesh-rose ramp). Check: out/glow_check.png.
- floor_plate v2 (review 7.1, art_needs R2): tools/deck_plate.py, procedural seamless deck steel, one plate per tile,
  seams on the tile edges, rust only in seams and at bolts; looks plain, split, hatch, tread, welded patch, quartered,
  plus worn oil and worn rust. Projected with tile_project.floor_tile and mean-matched. world/workings/floor_plate_v2/
  (floor_plate.json with tiles/weight/kind plus files[]). Mean (59,60,58), sat 0.03, spread 2.5%; colour distance
  15.4 from floor_rock (the old plate: 3.9). Preview: out/floor_plate_v2_preview.png.
- tools/floor_check.py (review 7.4): per-tile mean L vs the plain median (±3% plain, ±6% worn), duplicates, and contrast
  between sets. floor_rock_set fails: rock_02/06 +3.0/+3.9%, the worn tiles down to -18%. The old floor_plate fails:
  duplicates 00=03 and 01=02, spread 15%. v2 passes.
- C1 v2 (review 4): tools/ramp_palette_v2.py: v1's base ramps (steps packed toward dark, gamma 1.45), 4 hand-seeded
  accent ramps per tier, distance dL²+2.5·dab², dither by 3x3 local contrast (none on flat areas), modes bayer and
  ed (serpentine Floyd-Steinberg on L only, gain by texture, clamped). Rendered Workings + town + ground_items (+ plate
  v2) to out/game_c1_bayer and out/game_c1_ed. Means held within 1 level. The first v2 pass turned the plate brown (no
  cool ramp) and Labs blue-grey; fixed with a cold-steel Workings ramp and the measured Labs floor cast #6e7c72.
  Sheets: out/c1v2_compare_{workings,labs}.png, out/c1v2_closeup_{workings,labs}.png (tools/c1_compare.py).
- Theme-prop prompts (suit rack, weapon locker in colony and overgrown looks, pyre, growth vat, kneeling husks,
  Workings wall lamp) appended to chatgpt/proof_prompts.md, dated, with an edit-pass workflow for lit/dead pairs.
  Not run yet.

- 2026-12-05 (developer): user feedback "the lamps are just a giant orange ball". Replaced lamp_post_glow (workings/decor) and orb_stalks_glow (flesh/props) by hand: a hot core above centre fading out through the glass, semi-transparent alpha, dark 1-px rim kept. Rule for future masks: a lit globe is a bulb seen through glass, not a filled disc; rerunning tools/glow_masks.py would overwrite these two.

- 2026-12-05 (developer, art director's method): ran the theme-prop prompts in the "Substrata art" ChatGPT project
  (style bible preamble, one chat per group, lit/looted states as edits of the intact image). Sheets saved to
  chatgpt/sheets/aleph_*.png. tools/theme_props.py cuts them: suit_rack(+_open), weapon_locker(+_open)
  (workings/containers), husk_kneel_1..3 and wall_lamp(+_dead, _r mirrors, glow) (workings/decor), pyre (2-frame
  flicker from the lit sheet's phases 3-4; the sheet came back as an ignition sequence) + pyre_burnt (caves/props),
  growth_vat (lit) + growth_vat_dormant (flesh/props). Glows are soft-alpha from the lit sprite (smoothstep on
  brightness, warm or pink test), per the hand rule above. Wall lamp anchor puts its plate on the north-west wall
  face ~30 px up; the _r mirror is for a lamp on the north-east wall. Not done: the overgrown armoury variants.
  In-game: out/theme_props_ingame.png.

- 2026-12-05 (developer): user chose Bayer for C1. Rolled out to the Workings: tools/copy_art.py quantizes every
  art/concepts/world/workings PNG (not *_glow) into art/game with ramp_palette_v2's texture-aware Bayer, from the
  source each time (a quantized copy is newer than its source; copy2'd ones are requantized). The palettes are frozen
  in tools/c1_palette.json so quantized game art never feeds back into k-means. Other tiers, town, ground items and
  actors still to come (C1_FOLDERS in copy_art.py). Before/after: out/c1_workings_rollout.png.
- 2026-12-05 (developer): C1 Bayer rolled out to every world folder (labs, caves, flesh, town, ground_items too).
  Caves went brown: the floor is a near-grey with a faint cool cast (Oklab a -0.005) and fell onto a warm base ramp.
  Replaced the Antechamber's violet-grey accent with a cave-rock cast ramp (#43514c: the measured floor #202322 at
  4x chroma); copy_art now requantizes when c1_palette.json changes. Known small loss: the Labs chemical decal's
  yellow-green is a little duller. Actors are not quantized yet. Sheet: out/c1_all_tiers_rollout.png.
- 2026-12-05 (developer): C1 Bayer on the actors too. The base ramps alone greyed the violet glows (avatar
  chest, geometry wraith core), the drowned voice's and shaft drinker's greens and gilded/ignis orange. Measured the
  loss over every sheet (pixels whose chroma fell 40%+) and gave actors their own palette: base + 6 ramps
  (ramp_palette_v2.ACTOR_ACCENTS #c8883a brass, #a8582a hot rust, #e04848 hot red, #5e9a48 sea green, #6a8a4e moss,
  #7a4ad0 violet), frozen in tools/c1_palette_actors.json (its own file so a change requantizes only actors).
  Sheets: out/c1_actors_preview.png, out/c1_actors_closeup.png (base only), out/c1_actors_final.png.

## 2026-12-05 Phase 3 (art director)
- Floor regrade: new tools/floor_regrade.py (one uniform RGB gain per out-of-tolerance tile, landing just inside the
  limit; originals backed up to out/regrade_backup/world/workings/). world/workings/floor_rock_set: rock_02 and _06 (plain,
  +3.0/+3.9% -> +1.6/+2.3%), wear_00/_01/_02/_06/_07 (-8.7..-18.4% -> -5%). floor_check now passes. Other sets still
  fail and are untouched: caves floor_cave_set (wear_01 +21%), labs floor_tile_set (duplicates 00=03 and 01=02, busy tiles
  -23/-28%), flesh floor_flesh_set (worn tiles +9..+16%). Same tool when wanted.
- C1 Halcyon fifth accent: chem olive #303112 (decal_chemical's own colour #30311a with chroma x1.3), not the suggested
  #b8c84a. A bright ramp is never chosen by that decal's low-chroma pixels (tested: decal chroma unchanged at 0.0192);
  #303112 restores it (0.0259 vs 0.0257 in the source). Also picked by specimen_tank (15% of pixels), terminal (8%),
  specimen_tank_broken (4%); nothing else in labs over 2%. ACCENTS["halcyon"] has 5 entries; c1_palette.json's halcyon row
  grows 256 -> 272 by text insertion. Every other row is byte-identical (checked). Backup: out/c1_palette_before_chem.json.
- Labs second floor: tools/labs_grating.py -> world/labs/floor_grating/ (floor_grating_00..05 plain: straight, cross,
  drain, access plate, cable run, bent bar; floor_grating_wear_00..01: chem seep, missing bars; floor_grating.json).
  Open steel grating at a 4-px bar pitch over a dark service void, solid rim on the tile edges. Mean (49,55,57), spread
  2.5%, passes; colour distance 43.7 from floor_tile (L 85 vs 54). Preview: out/floor_grating_preview.png.
- Phase 3 prompts P3-A1..A4 (overgrown armoury, Antechamber and Flesh, as edits of the colony sheets), P3-B1/B2 (Labs
  emergency strip lamp), P3-C1/C2 (Flesh lantern growth), P3-D1/D2 (silt and bone-plate textures), P3-E1 (restraint
  frame and instrument tray) appended to chatgpt/proof_prompts.md with sheet names. tools/theme_props_2.py cuts them
  (skips missing sheets); smoke-tested on stand-in copies of the existing sheets in a scratch folder.

## 2026-12-05 Phase 3 cut review (read-only)
- Contact sheets: out/phase3_cuts_1x.png, out/phase3_cuts_3x.png (cut + glow + anchor dot).
- Labs strip lamp faces the wrong way in lamp_shot_5 (tube "/" on a "\" wall): base art belongs on the NE wall, _r on the NW wall. Swap the mapping; check flesh lantern + workings brackets.
- floor_boneplate reads as a pink checker / bathroom tile (theme_shot_weapon_locker): per-variant rot90/flip moves the dome highlight, sutures invisible at 1x. Fix: fixed orientation, snap offsets only, darker sutures. Contrast vs flesh is fine (L 45.9 vs 22.4, dE 34.3).
- floor_silt OK (L 46.1 vs cave 33.7, dE 20.9); flat, optional grain re-roll.
- Optional re-rolls: cave armoury (moss reads as tint only), instrument_tray (5-wheel base reads as an office chair).
- Sizes and anchors otherwise fine; vivisection bay and suit rack shots read correctly.

## 2026-12-05 Bone plate fix (floor_boneplate v2)
- theme_props_2.py: floor_from_texture gains fixed= (one orientation, the 4 plate cells cycled, no rot90/flip) and suture= (dark red-black rim, 2 px soft, so the seams read at 1x). Plains 4-5 reuse plates 0-1 with a hairline crack + low-frequency mottle (+-16%) to stay distinct.
- Recut world/flesh/floor_boneplate; floor_regrade lifted the two worn tiles. floor_check PASS: plain L 42.9-44.6 (median 43.8), worn -4.4%, spread 6.3%, no duplicates. vs floor_flesh: colour distance 33.3, L 43.8 vs 22.4. Preview: out/floor_boneplate_v2_check.png.
- Side effect: the --only D recut also rewrote floor_silt (unchanged code, but its regrade was lost); re-regraded, PASS (median 46.1, spread 4.5%).
- Note: floor_flesh_05 is +3.8% (over the 3% tolerance); this was already the case, base set left untouched.

## 2026-12-05 Phase 4: S2 silhouette gate + C2 saturation budget (analysis only)

### S2 (tools/silhouette_check.py -> out/silhouette_<tier>.png, _families.png = first member per family at 3x)
Model: C1-quantized game copies, modulate = lamp_tint * shade/15 * 1.12, sprite_scale applied; S/W/N idle + SW attack strike frame; "visible" at shade 3 = lit luma >= 6/255. Recolours inside a family share an outline by design (as in D1) and are not part of the gate.
Gate result: FAIL for the upright-humanoid block. At shade 3 these families are the same thin, arms-down, ~46 px figure (shape overlap 0.70-0.72 where they share a tier):
- Workings / Halcyon: husks, drill_thralls, cryo_revenants, pale_researchers, specimens (+ choir_acolytes, deep_ones in Halcyon).
- Antechamber: choir_acolytes, cryo_revenants, pale_researchers, specimens, sleeper_spawn.
- Dreaming Flesh: passes (knight / robe cone / thin spawn / Avatar all read).
Outline fixes (not made):
- choir_acolytes (Winged-Demon role): wings. Folded membrane wings rising above the head, opening in the attack. The biggest miss: a gargoyle with no wings.
- drill_thralls (Skeleton role): a big shoulder-slung drill or pick held out from the body, past the outline, plus a helmet-lamp bulge. The current pick is lost at shade 3.
- husks (Zombie): a deep hunch with arms forward in every view (it reads only in W now), uneven shoulders, a dragging leg.
- cryo_revenants (Hidden): move it off the husk pose. A low stalking crouch with long clawed arms, plus a broken cryo-collar or back-tank lump.
- pale_researchers (counselor-like): a long lab coat flaring to a cone at the hem, and one arm raised (clipboard or syringe). Now a stick.
- specimens (goat melee): bulk plus limb count. A third, oversized blade arm or a back hump, wider stance.
- deep_ones: the hunch and head crest nearly read. Push the crest and splay the arms (minor).
- sleeper_spawn (Succubus): thin works in Flesh; in Antechamber it needs wings or a tail to part it from pale_director (minor).
Too dark at shade 3 (under 50% of pixels visible; value, not outline, but they vanish): black_husk 35%, shadow_eater 43%, watch_drone 37%, null_wraith 23%, the_last_corner 16%, hierophant_mute 16%, hierophant_advocate 28%, soul_eater_spawn 19%, sister_shut_eye 31%. Fix: raise the recolour's darkest ramp step or add a 1 px rim, so the outline survives.
Re-run after S1: attack frame indices change with the new strip lengths.

### C2 (tools/saturation_check.py -> out/saturation_report.md, out/saturation_offenders.png)
Threshold: Oklab chroma > 0.10 and L > 0.30, on shipped copies, glow-mask pixels excluded. Budget: floor/wall 4%, prop/decal 12%. HSV S > 0.45 / V > 0.25 was tried first and rejected: it flagged 41 assets (34 of them Workings rust props) whose "saturated" pixels are rust highlights at chroma 0.05-0.07.
Result: 0 of 301 assets over budget, in either the shipped copies or the sources. The highest non-exempt asset is the caves pyre at 0.8%; everything else is at or under 1.1%.
The real finding is the inverse. The exempt colour carriers carry almost no colour either: blood decals have chroma p95 0.03 (they read brown-grey), pool_psi 0.009 shipped (0.066 source: C1 greys it), brine banks 0. Only pool_biogel (9.4% source / 0.7% shipped) and the lamps hold colour. Saturation now lives only in glow layers and lamp tints. Suggest C1 actor/world accents get a blood red and a psi violet ramp so blood and psionics can carry colour (C1 v3 item, not done).

- 2026-12-05 S1 done (tools/s1_rerender.py): 30 monster rigs re-rendered with attack 12, hit 6, death 16
  (big 20, quest bosses 24), each capped by the family's shortest ticks in monsters.json (snapper death 14,
  thrall_overseer 15, charge_thrall hit 5, dream_knight hit 4); never shorter than before (Avatar death stays 20).
  112 recolour variants carried over by a colour map fitted old-parent -> old-variant (exact on the old sheets).
  Only attack/hit/death changed; rig configs carry the new lengths. Re-run silhouette_check.py (attack frame moved).

- 2026-12-06 S2 outline fixes. puppet.py gained config keys: "pose" (joint offsets on every anim; fade out over
  the first 40% of a death; the striking arm keeps its attack curve), "attach" (a 5-view ChatGPT piece pinned to
  the torso, per-view pivot, drawn in front for NW/N), "hem" (a coat flare cut from the torso's own hem),
  "extra_arm" (a third arm copying the off arm, splayed out in front views), "limb_scale", "stance",
  "head_scale_all". Applied: husk deep hunch + arms forward; drill_thrall pick 1.45x carried out front + bigger
  helmet; cryo_revenant crouch, long arms, back tank (sheets/aleph_cryo_tank.png); pale_researcher flared coat +
  raised arm; specimen third blade arm + wide stance; choir_acolyte bone-and-sackcloth wings
  (sheets/aleph_acolyte_wings.png); deep_one head 1.2x. tools/outline_rerender.py re-rendered them and carried
  38 variants (colour maps fitted old->old) and rebuilt 7 stone sets. tools/dark_lift.py lifted the 9 flagged
  dark variants + humcrawler. silhouette_check: workings/halcyon/antechamber closest pairs now 0.67/0.64/0.56
  (were 0.70-0.72); no dark flags. Still CLOSE: sister_shut_eye vs fleshdancer 0.73 (both spawn recolours; the
  lift made the sister visible) - the spawn outline fix (tail or wings) was left as minor.

- 2026-12-06 Acolyte wings reverted (user ruling): these are not demons; wings do not fit the choir. The family keeps
  its original idle / walk / stone (restored from git) with only the S1 attack / hit / death lengths. The
  acolyte / pale_researcher outline overlap is accepted. aleph_acolyte_wings.png is kept unused, for a possible
  rare random winged variant only.

## 2026-12-06 Workings stairs (user playtest)
- Stairs up stand against a room's back wall (up-right or up-left, the walls the camera sees), two tiles wide:
  LevelGen.place_up_stairs picks the wall run nearest the room centre with floor in front; up-left walls draw the art
  mirrored. Stairs down are a 2x2 stairwell with open floor all round (LevelGen.place_down_stairs). Room._big_stairs
  puts solid TownProp fillers on the rest of the footprint (pointing at one points at the stairs) and slices the art
  like the town lifts. Tiers without <dir>/stairs/props.json keep the old one-tile stairs.
- Art: chatgpt/sheets/aleph_stairs_down_w.png (railed steel stairwell, 128x88) and aleph_stairs_up_w.png (four wide
  grated steps into a riveted doorway, 82x77) -> world/workings/stairs/ via props.py, anchors at the footprint centre.
  The first stairs-up roll (long one-wide flight, 3x wall height) is in sheets_rejected. Review: out/stairs_workings.png.
- Other tiers (labs, caves, flesh) still to do once the look is approved.
- Revised the same day (user): the stairwell had rails on only the two back sides and its steps hit the far wall.
  Now 2x4: open 2-tile end facing down-left (no rail), rails on both long sides and the far end, a long flight
  running 4 tiles up-right into darkness; LevelGen.place_down_stairs lays it along -y, or mirrored along -x (4x2).
  192x121, anchor (92, 72). Earlier rolls in sheets_rejected (_tworails, _2x2). Review: out/stairs_workings_down_2x4.png.
- Revised again (user: the steps never got low enough to clear the floor at the far end): a full-storey shaft, the
  far inner walls dropping into darkness, steep steps from the open end passing under the far rim. ChatGPT drew a few
  steps poking out below the near rim; chatgpt/sheets/aleph_stairs_down_w.png is the raw roll (_raw) masked below the
  rim's outer edge (the 2:1 lines through (230,660)-(610,850)-(1548,378)). Shallow and cut-away rolls in sheets_rejected.
- Fresh ChatGPT chat (the revision chat had lost the plot): a real-building stairwell, a straight steep flight from the
  open lower-left end that runs on under a floor slab at the far end, rails on both long sides and the far end.
  ChatGPT's projection is a little off 2:1 (opening about 1.4 x 4.6 tiles), so it is anchored at the opening's centre
  (96, 63) unwarped (an affine fit would tilt verticals 6 degrees). Review: out/stairs_workings_down_2x4.png and
  out/stairs_down_2x4_sprite_4x.png.

## 2026-12-06 Stairs down / up, art director: Blender detour stopped, ChatGPT prompts ready
- Built Blender models (tools/blender/stairs_down.py rewritten, tools/blender/stairs_up.py new; renders and review in
  out/stairs/, cutter tools/stairs_cut.py). The user then asked directly for ChatGPT, not Blender ("will not match our
  visual design"). The Blender cut of stairs_down was reverted: world/workings/stairs/stairs_down.png and props.json are
  back to the previous ChatGPT version (backups out/stairs/stairs_down_old_chatgpt.png, props_before.json). Nothing
  from Blender is wired.
- Kept as the useful finding: at the game camera a flight descending AWAY from the viewer collapses (sightline about 39
  degrees in that plane vs a 37-40 degree stair); steps read only with risers facing the viewer. So stairs down drop
  TOWARD the viewer (doorway -> catwalk -> back landing -> flight down along the left half, vanishing under the near
  wall); stairs up climb AWAY into a portal housing taller than the wall (headroom over the top step).
- Prompts ST-D and ST-U written to chatgpt/proof_prompts.md (2026-12-06 section). Not run: starting a ChatGPT chat from
  Chrome was refused by the session's permission check, so it needs the user's go-ahead in this session.

## 2026-12-06 Stairs down / up: ChatGPT sheets cut and wired (art director)
- ST-D and ST-U run in fresh chats in the "Substrata art" ChatGPT project, after the user's go-ahead.
  Prompt: style bible A + format block E + request, sent as one paragraph.
- Stairs down: chatgpt/sheets/aleph_stairs_down_w.png (the previous sheet is now sheets_rejected/aleph_stairs_down_w_box.png).
  - Squat enclosure with walls on all four sides, corner posts, hazard bands and an open top.
  - Doorway low in the down-left wall.
  - A catwalk runs along the right wall to a back landing with a rail.
  - Yellow-nosed steps drop toward the viewer into darkness under the near wall.
  - Cut with the new tools/stairs_sheet_cut.py: it measures the L/F/R base corners and scales x and y separately to a
    2x2 diamond. Result: world/workings/stairs/stairs_down.png, 128x100, anchor (64,68), tiles 2x2.
    The sheet is drawn at y/x 0.81 of 2:1.
- Stairs up: chatgpt/sheets/aleph_stairs_up_w.png (revision 2; it replaces the old sheet, now sheets_rejected/aleph_stairs_up_w_old.png).
  - Rejected rolls: roll1_narrow, roll2_headon.
  - The sheet has a fan base, a 6-7 step flight, a parapet on one side, and a portal housing with hazard lintel set
    into the wall line.
  - ChatGPT drew the wall direction too flat for an affine x/y scale to fix, so I wrote tools/stairs_sheet_fit.py.
    It applies a vertical-shear affine (verticals stay vertical; tile x and tile y edges go to slopes +0.5/-0.5).
  - Fit parameters: --m1 0.25 --m2 -0.71 --span 715 2 --ref 505,569 0,0 --tiles 2x2.
  - Result: world/workings/stairs/stairs_up.png, 100x100, anchor (29,82). Footprint 2 tiles along the wall x 2 deep.
    The housing paints over the 2 wall tiles behind it (tile y-1).
- Review images (C1-quantized, on floor_plate, beside the marine idle frame, at 1x and 3x, normal and mirrored):
  out/stairs/stairs_down_review.png and out/stairs/stairs_up_review.png. The stairs-up review includes the
  wall_panel row behind it.
- Open:
  - The wall-plate stubs either side of the stairs-up housing overlap the neighbouring wall faces a little.
  - The housing is about 65 px tall, under the "twice human height" asked for, but it still clears the wall top in
    the review.
- Parked and not wired: the Blender path (tools/blender/stairs_*.py, tools/stairs_cut.py). The user rejected it.

## 2026-12-06 Stairs on the exact 2:1 grid (art director), after in-game feedback "the isometricness doesn't line up"
- Cause: neither ChatGPT sheet was a consistent projection.
  - Stairs down: posts of different heights (front 241 sheet px, right 293, left 310), and a near-left wall lower than the near-right one.
  - Old stairs up: the shear fit used a wall slope of 0.25, but the sheet's steps measure 0.30. That left the nosings near 0.3 in game against a 0.47 lintel.
- New tool: tools/stairs_sheet_warp.py, a thin-plate-spline warp from control points, sampled at 4x, with coverage alpha, props.grade and unsharp at 1x.
  It accepts:
  - points and edges with true 3D positions (u, v in tiles, h in px), sent through X = 32(u-v), Y = 16(u+v) - h;
  - "interior" or "base"+"grid", which map regions by a plain affine;
  - "lines", which snap an edge to an exact slope;
  - "arcs", which snap points to 2:1 ellipses (plan circles);
  - "clip", which cuts exact silhouettes.
  Control files are in tools/stairs_ctrl/.
- Review overlay: out/stairs/grid_overlay.py NAME draws the sprite at 4x on the 2:1 tile grid with the footprint and the intended wireframe, normal and mirrored.
  Output: out/stairs/NAME_grid.png.
- Stairs down: world/workings/stairs/stairs_down.png, 128x99, anchor (64,67), tiles 2x2.
  - Posts and rims are pinned in 3D. Heights: side and back caps 35, front cap 30, back rims 33, near-left wall 20, near-right wall 27 (the sheet's own proportions, made level).
  - Alpha is clipped to the box outline.
  - The pit interior (rails, steps, catwalk) follows the plain axis scale, where ChatGPT's interior already read 2:1.
  - A first pass without interior pins bent the guard rail. The user saw mismatched handrails; fixed.
  - v1 kept as out/stairs/stairs_down_v1_scaled.png.
- Stairs up: replaced by the design the user supplied, chatgpt/sheets/aleph_stairs_up_user.png.
  - Source: a ChatGPT image supplied by the user. The user confirmed it is ChatGPT's, so it may be committed.
  - Design: portal frame, two parapets with pipe rails, six steps, two fan steps.
  - It is a clean parallel projection. Wall-direction edges measure +0.295..0.315; depth edges (both parapets and the floor line) measure -0.80..-0.82. Verticals are vertical.
  - The single affine y' = 0.224x + 0.905y sends those to ±0.5. Scale: 615 px = 2 tiles. Output: world/workings/stairs/stairs_up.png, 117x101, anchor (44,74), 2x2.
  - The fan comes out a true 2:1 ellipse with no pins.
  - The old ChatGPT stairs_up sheet moved to chatgpt/sheets_rejected/aleph_stairs_up_w_superseded_by_user.png.
  - Its warp control file is kept as tools/stairs_ctrl/stairs_up_chatgpt_sheet.json.
  - Earlier sprites: out/stairs/stairs_up_v1_shear.png and stairs_up_v2_chatgpt_warp.png.
- Open: in the user's design the portal frame is about 40 px tall, about 2/3 of the wall height. It reads as a doorway set in the wall, not one rising above it.

## 2026-12-06 Stairs built in code from the Workings tileset (art director)
- The user rejected the ChatGPT stairs as generic, with no basis in our art and design language. They clarified: match the Workings as built.
  The ST-D / ST-U prompts had themselves asked for the generic detail: rust, rivets, hazard bands, yellow nosings, pipe rails, a catwalk, a lamp.
- I tried and dropped a biomech pass (spine / throat forms) before shipping it. It was over-reading the brief.
- New tool: tools/stairs_build.py. It is a signed-distance ray-marcher on the exact engine projection:
  - X = 32(u - v), Y = 16(u + v) - 39.19z; 56 px wall = 1.43 tiles; 30 degree camera.
  - SS 4, box filter, tile_project.grade, binary alpha.
  - The light is fitted to the wall gains: floor 1.0, down-left face 0.92, down-right face 0.55.
  - Soft AO and a mild key-light shadow.
- Materials are only the existing Workings sheets, mapped like tile_project does:
  - wall_panel on vertical faces, texture bottom on the face's base like the walls and low cutaways, with the walls' dark top cap;
  - floor_plate on treads and decks at floor scale;
  - wall_rock on the cut shaft;
  - depth fades to black.
- No new ChatGPT textures or paintings, and no Blender.
- Readability: treads overhang the risers by 0.035 tile, so the shadow under each nosing marks every step. Lit tread vs lit riser alone (1.0 vs 0.92) did not read.
- **stairs_up:** world/workings/stairs/stairs_up.png, 103x108, anchor (40,87), tiles 2x2. The user's portal layout:
  - two curved fan steps and six straight steps, all plate;
  - two low panel parapets whose tops follow the flight;
  - two steel posts flush with the wall top, flanking an open black cut through the wall.
  - The lintel was removed at the user's request.
  - Anything inside the wall shows only through the cut. Mirrored for up-left walls.
- **stairs_down:** world/workings/stairs/stairs_down.png, 128x83, anchor (64,51), tiles 2x2. The approved ST-D layout:
  - low panel walls on all four sides (back 20 px, near 13 px), with a gap in the down-left wall of the front tile;
  - a plate ledge from the gap to a back landing;
  - steps dropping toward the viewer through cut rock into the black under the near wall.
  - The floor around it is transparent.
- Reviews:
  - out/stairs/stairs_up_review.png and stairs_down_review.png: C1, 1x and 3x, among wall_panel and floor_plate tiles with the marine, normal and mirrored.
  - Grid overlays: out/stairs/stairs_*_grid.png.
- Backups:
  - out/stairs/stairs_up_v3_user_affine.png, stairs_down_v2_warp.png, props_before_build.json.
  - Earlier control files renamed to tools/stairs_ctrl/*_chatgpt_sheet.json / *_user_sheet.json.

## 2026-12-06 Stairs for Labs, Antechamber and Flesh, built in code (art director)
- tools/stairs_build.py is generalised by tier: `python tools/stairs_build.py [workings|labs|caves|flesh] up|down`
  (output world/<tier>/stairs). The Workings path is untouched: both PNGs re-render byte-identical and props.json is equal in content.
- It keeps the approved method: the same SDF ray-marcher, exact engine projection, light fitted to the wall faces (0.92 / 0.55), SS 4, box filter, grade, binary alpha,
  treads overhanging their risers, stairs down dropping TOWARD the viewer, stairs up climbing AWAY into a cut through the back wall, and nothing above 56 px.
- Surfaces are the sheets that built each tileset, with no new textures and no ChatGPT prompts:
  - labs: l_wall and l_floor;
  - caves: c_wall and c_floor;
  - flesh: f_wall, f_floor and aleph_tex_boneplate;
  - wall caps are the floor sheet x 0.32, as tile_project --top makes them.
- Each sheet carries a gain to the level of the game tiles it built. Measured: caves walls 1.34, flesh walls 1.14, labs floor 0.875, bone plate 0.8 (the game's floor_boneplate is 0.56; raised so the bone carries the idea).
- **Labs** (the stair is built of the wall):
  - up: off-white panel returns frame the cut; a straight flight of floor-tile treads, grout on every nosing; panel balustrades carry the wall's grey stripe down the flight. No fan, no posts, nothing curved.
  - down: the Workings plan, with the low walls being wall_lab cut down like its cutaway walls; the shaft is lined with panel all the way down.
- **Antechamber** (wrong scale):
  - up: three black-stone steps across the whole footprint, risers 0.27 (about three human risers, over the marine's knee) and treads 0.62 deep, rising to a narrow slot that runs the wall's full height. No parapet or rail.
  - down: a plain opening that fills the footprint, with no kerb; giant steps (0.3 / 0.45). Fog is eased (0.4) so two steps show before the dark.
- **Flesh** (a stair grown as a spine):
  - up: bone-plate treads fused into one smooth tissue body (smin) that carries the flight, rises as its sides and stands as the jambs. A strip of tissue shows between plates.
  - down: a low rounded tissue lip swells out of the floor (gap on the front tile's down-left side); the opening's edge rounds down into tissue; bone treads.
- Sizes and anchors (tiles 2x2, anchor = footprint centre):
  - labs: up 124x118 (61,87), down 128x83 (64,51);
  - caves: up 123x111 (60,80), down 109x55 (58,26);
  - flesh: up 123x116 (60,86), down 128x74 (64,42).
- Review: out/stairs/tiers/<tier>_stairs_{up,down}_review.png (new out/stairs/tier_review.py).
  - Each shows the sprite C1-quantized (tier palette, Bayer) among the tier's game tiles (with the back wall row for up) and the marine, normal and mirrored, at 1x and 3x.
  - Touchstones beside it: labs specimen_tank and cryo_pod_row; caves tablet_spiral and pillar; flesh rib_spine and growth_vat.
  - Grid check: out/stairs/tiers/<tier>_stairs_*_grid.png (grid_overlay.py now takes an optional TIER). All six sit on the 2:1 grid, inside the footprint.
- Traps at 1x:
  - Labs: grimy off-white, not hospital-bright, no holograms.
  - Antechamber: plain, no runes or crystals. Watch: a stepped stone block can lean Mayan; kept unornamented.
  - Flesh: no tentacles, eyes, slime or gore. The flesh up side-swellings still read a little like parapets.
- Option, not built: GDD level 8 "stairs down of carved stone no human made". The caves stairs_down sprite could serve as Labs L8's stairs down as-is, but that needs a per-level art override in the game code.
- Ran tools/copy_art.py.

## 2026-12-06 Antechamber stairs revised (art director), after user feedback in game: "Antechamber is pretty... Plain?"
- Labs and Flesh left alone. The diagnosis was right idea, blank execution: bare blue-black blocks with none of the touchstones' carved character, and too dark to read in game.
- Material, both stairs: carved stone in the tablets' colour.
  - c_floor's own detail (luminance), recoloured to the warm stone of tablet_spiral / pillar / altar, pre-grade (0.20, 0.165, 0.14).
  - This is a little brighter than the cave floor, so the form reads, and it sits with the carved props rather than the natural rock.
  - Config key: TIERS["caves"]["stone"].
- **stairs_up** (the tablets' carving at a giant's scale): the same three giant steps, with the tablet spiral cut into every tread as real geometry.
  - Groove: pitch 0.16, width 0.046, depth 0.06, so it holds its shadow at 1x.
  - The same spiral three times over is the tier's quiet repetition.
  - It still climbs to the narrow full-height slot. 123x111, anchor (60,80).
- **stairs_down** (light from the deep): the same opening and giant steps, now lit by a green glow from below (#6ae04e, the fluid's colour), added after the depth fog.
  - It rises with depth from the rim (1.3 x depth/0.6), is aimed down the flight so it catches the risers facing the viewer, and has 30% ambient on the shaft.
  - The room light still dies with depth (fog 1.6), so the bottom is green, not grey. 109x55, anchor (58,26).
  - Tension noted: bible rule 3 says no baked coloured lights. This is the tier accent the coordinator asked for, kept to the stairwell's own interior. If the game ever renders stair glow masks, it should move to one.
- Considered and not used: "steps that don't agree", which risks reading as the off-grid error the user flagged before; and a slot taller than the wall, which breaks the 56 px rule.
- Review: out/stairs/tiers/caves_stairs_{up,down}_review.png and _grid.png (regenerated). Ran tools/copy_art.py.

## 2026-12-06 Door varieties and arches, all four tiers (art director)
- New tool: tools/door_build.py `<tier>`. It uses the stairs renderer and light (TIERS.md rule 4: architecture in code from the tier's own sheets).
  - Frame = a wall block's box, 64x88, anchor (32,72).
  - L is a door in a wall along x (the block's left face, plane v=1). R is the same scene with u and v swapped.
- Doors match the existing tile_project door kind: a 50 px panel in the face plane, its surround the tier's wall sheet mapped like the walls, and an opaque black opening when open.
- Arches are a whole wall block (56 px, the walls' cap) with a passage cut through along the corridor.
  - Past a 0.16-deep reveal, the passage's own walls and floor are transparent, so the floor and whatever stands beyond show through, as an open door does.
  - Without that, a one-tile-deep passage at this camera shows only its side wall.
- Brightness: calib (plain block vs the game's wall tiles) is within about 10%. Workings rock takes 1.25 to match wall_rock_low. Caves stone uses the tablets' colour, as on the stairs.
- door.json per tier now lists "doors" (normal styles), "locked" and "arches" for the game. The existing keys and PNGs are unchanged (md5-checked); the Workings and Labs door.json gained entries only. caves/ and flesh/ door.json are new.
- **Workings:** doors bulkhead, shutter (new); locked minegate; arches frame, bore.
  - shutter: a roll-up steel shutter, floor_plate ribbed across, rolled up under the head when open.
  - arch frame: a squared opening in the panel wall with two plate posts and a head beam.
  - arch bore: a round-topped tunnel mouth through wall_rock, no frame.
- **Labs:** doors lab, flush (new); locked security; arch frame.
  - flush: built to hide. The leaf is wall_lab itself, flush, stripe continuing, only a hairline seam showing; slid away when open.
  - arch frame: a squared opening, the panel and its stripe returning into the passage.
- **Antechamber:** doors slab, pivot; locked seal; arches slot, corbel. The openings are narrow and too tall, framed by planar cut-stone jambs in c_wall.
  - slab: one stone slab risen from the floor (a dark gap under the lintel shows it came up); sunk to a sill when open.
  - pivot: a monolith proud of the wall with slits at its sides; edge-on in the middle of the slot when open.
  - seal: the slab with the tablet spiral cut large in its face.
  - arch slot: the slot carried up through the wall's top (taller than the wall can hold), lined with cut stone.
  - arch corbel: the opening steps inward overhead in three giant courses, the stairs' steps upside down.
- **Flesh:** doors membrane, ribgate; locked fused; arch rib. Every frame has a rounded tissue lip swelling round the opening (one smooth body, smin).
  - membrane: tissue drawn taut across the opening, bellied slightly; drawn back into a thick lip when open.
  - ribgate: four bone ribs grown across as bars, bowed toward you; bowed apart into the jambs when open.
  - fused: the opening grown shut and swelling out round a bone plate; torn back to a ragged lip when opened.
  - arch rib: the passage carried on three bone ribs (front, middle, back) fused into the tissue wall; the ribs inside stay visible through the see-through passage.
- Review: out/doors/<tier>_doors_review.png (out/doors/door_review.py).
  - Every style closed and open, plus the arches, set into real wall runs of the tier (L along x, R along y), C1-quantized, with the marine and two touchstones, at 1x and 3x.
  - Grid check: out/doors/<tier>_doors_grid.png, each sprite at 4x in its tile diamond and 56 px block wireframe. All aligned.
- Traps check at 1x: none hit.
  - Watch: the Antechamber doors are narrow and dark at 1x (they read as tall slits); the flesh membrane closed is subtle; the fused bone plate could read as a plaque if made any more proud.
- Ran tools/copy_art.py.
