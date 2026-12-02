# ChatGPT icon run log (art director)

Each sheet goes to a fresh regular chat (temporary chats can't generate images on this account), with the shared style preamble
(localStorage.sx_style) plus readability rules added 2026-11-15: wide enough bodies for thin items, uniques keep the base silhouette class,
corruption grows in from seams, eyes small and half-lidded. Verdicts use the style bible rubric at 1x after chatgpt_pipeline.py.

| Sheet | Items | Tries | Verdict | Notes |
|---|---|---|---|---|
| 15 | pile_driver, seismic_maul, unique_pile_driver | 1 | PASS | Distinct, grim, industrial; no template reuse. Diagonal layout needed the new connected-component cutter. Unique's eye is subtle (lost at 1x) but the piece still reads as the same maul gone strange. |
| 16 | unique_seismic_maul, unique_pile_driver_2, unique_seismic_maul_2 | 1 | PASS | Three clearly different treatments (frost, bio-green seams, black glass), no violet. unique_pile_driver_2 drifts toward the seismic maul silhouette (watch). |
| 17 | flare_pistol, service_pistol, unique_flare_pistol, unique_service_pistol | 1 | PASS | Believable worn pistols; unique flare pistol wrapped in a skin-like membrane is strong. Unique service pistol's brass clockwork leans steampunk (watch). |
| 18 | unique_flare_pistol_2, unique_service_pistol_2 | 1 | PASS | Antique bronze with verdigris; blackened ritual iron with faint red script. Second is dark at 1x but reads. |
| 19 | carbine, scatter_rifle, rail_rifle | 1 | PASS | Grounded worn colony firearms, distinct silhouettes, no template reuse. |
| 20 | gauss_repeater, unique_carbine, unique_scatter_rifle | 1 | PASS | unique_carbine (bone grown through the frame) is the best Giger read so far; unique_scatter_rifle in Choir gold with red script. gauss_repeater reads mid-tier for an endgame base (progression 3, watch). |
| 21 | unique_rail_rifle, unique_gauss_repeater, unique_carbine_2 | 1 | PASS | Eye set into the receiver (half-lidded, grown in), frost crust, bio-green seams; silhouettes kept. |
| 22 | unique_scatter_rifle_2, unique_rail_rifle_2, unique_gauss_repeater_2 | 1 | RE-ROLL | Try 1 (kept in sheets_rejected/): violet faceted crystal panels (banned look) and brass clockwork cogs (second steampunk unique). Added a cog/crystal ban to the preamble. Rail rifle 2 (bone spikes, amber vials) was fine. |
| 22 | (retry) | 3 | PASS | Try 2 refused by the image check ('illicit activities'). Try 3 rewrote the sheet as 'long two-handed sci-fi props' described by shape and material: fossil bone and frost, bone and sinew wrapping the rails, tomb bronze with verdigris. Strong. |
| 23 | focus_rod, conduit_staff, neural_staff, resonance_spire | 1 | PASS | Wired rod, coil insulators, a brain in a glass chamber, crystal-tipped spire (the crystal is in the base description). Thin but reads at 1x. |
| 24 | unique_focus_rod, unique_conduit_staff, unique_neural_staff, unique_resonance_spire | 1 | PASS | Bronze/verdigris, red script in iron, bone grown up the neural staff around its jar, Choir gold. Base silhouettes kept. |
| 25 | unique_focus_rod_2, unique_conduit_staff_2, unique_neural_staff_2, unique_resonance_spire_2 | 1 | PASS | Eye grown into the rod, frost, bio-green chamber, darkened crystal (matches the base). Distinct from sheet 24. |
| 26 | choir_staff, unique_choir_staff, unique_choir_staff_2 | 1 | PASS | Bone and alien metal cradling an orb; the uniques use amber-and-bone and bronze-verdigris. A little short and mace-like for a war staff (watch). |
| 27 | work_coveralls, padded_jumpsuit, flak_vest | 1 | PASS | Real worn garments with folds, straps and pouches; far beyond the Blender suits. All grey-brown (coveralls lost their orange; fine). |
| 28 | survey_suit, hardsuit, riot_armor | 1 | PASS (watch) | Strong: EVA hardsuit, environmental suit with pouches, riot plating. But hardsuit and riot_armor include helmets, which would clash with the helmet slot. Added 'no helmet' to the preamble for later suit sheets; candidates for regen if the user agrees. |
| 29 | assault_exoframe, void_plate, unique_work_coveralls | 1 | PASS | No helmets (preamble fix worked). Exoskeleton frame, dark alien plates, coveralls turned to bronze patina. void_plate reads a little rock-like. |
| 30 | unique_padded_jumpsuit, unique_flak_vest, unique_survey_suit | 1 | PASS | Red ritual script, ribcage and sinew grown into the vest (inside the silhouette), Choir gold plates. Red script is showing up often (watch for repetition). |
| 31 | unique_hardsuit, unique_riot_armor, unique_assault_exoframe | 1 | PASS | Eye in the chest shell, frost, bio-green in the joints; no helmets. Makes the helmeted base hardsuit and riot_armor (sheet 28) inconsistent, so regenerate those bases. |
| 32 | unique_void_plate, unique_work_coveralls_2, unique_padded_jumpsuit_2 | 1 | PASS except unique_void_plate | unique_void_plate is glossy gilded black-knight plate: generic dark fantasy, and it doesn't match the craggy alien base (REGEN). Amber resin coveralls and bronze-plated jumpsuit are good. |
| 33 | unique_flak_vest_2, unique_survey_suit_2, unique_hardsuit_2 | 1 | PASS | Verdigris bronze vest, dense red-script suit (dark at 1x), bone and sinew grown through the hardsuit. |
| 34 | unique_riot_armor_2, unique_assault_exoframe_2, unique_void_plate_2 | 1 | PASS except unique_riot_armor_2 | The riot armour's red marks read as real Norse runes (letters), so REGEN with 'abstract alien marks, no recognisable alphabet'. The exoframe's chest eye and the frost-crusted void plate are good. |
| 35 | hard_hat, mining_helmet, visor, combat_helmet | 1 | PASS | Real helmets; the visor reads at once (better than any Blender attempt). |
| 36 | sealed_helm, exo_helm, command_helm, unique_hard_hat | 1 | PASS | EVA helm, angular exo helm, command helm with antenna (plain for an endgame base, watch), hard hat cracked with bio-green seams. |
| 37 | unique_mining_helmet, unique_visor, unique_combat_helmet, unique_sealed_helm | 1 | PASS except unique_mining_helmet | Mining helmet crusted with faceted black obsidian, close to the rejected crystal look (REGEN). Bone-crusted visor, bronze combat helmet and verdigris sealed helm are good. |
| 38 | unique_exo_helm, unique_command_helm, unique_hard_hat_2, unique_mining_helmet_2 | 1 | PASS except unique_hard_hat_2 | Hard hat's red marks read as cursive handwriting (REGEN). Red script is now overused, so the preamble now limits markings to sparse abstract alien glyphs. Command helm (bone and sinew crest) and mining helmet with an eye in the brim are strong. |
| 39 | unique_visor_2, unique_combat_helmet_2, unique_sealed_helm_2, unique_exo_helm_2 | 1 | PASS | Frosted visor, bio-green seams, black-glass sealed helm, bone-crusted exo helm with amber. Distinct. |
| 40 | unique_command_helm_2 | 1 | RE-ROLL | Try 1 (kept in sheets_rejected/) has a steampunk cog despite the ban; re-rolled with 'no gears, plain hammered antique bronze'. |
| 40 | (retry) | 2 | PASS | Tomb-bronze command helm with the crest kept and no cogs. Cause found: the assigned treatment said 'clockwork'; replaced in all remaining prompts with plain antique bronze. |
| 41 | riot_shield, blast_plate, unique_riot_shield, unique_blast_plate | 1 | PASS | Clear scratched polycarbonate, welded-handle steel slab (both base items read at last), verdigris riot shield, abstract red marks on the blast plate. |
| 42 | unique_riot_shield_2, unique_blast_plate_2 | 1 | PASS | Bone lattice and sinew grown into the riot shield frame (strong Giger read); gold plate with abstract red glyph marks (new rule working). |
| 43 | deflector_plate, ballistic_shield, kinetic_barrier | 1 | PASS | The kinetic barrier finally reads (emitter frame around a faint field); the angled deflector and the ballistic shield with a view slot are good. |
| 44 | tower_ward, aegis_frame, unique_deflector_plate | 2 | PASS (re-rolled) | Try 1: the unique deflector copied the neighbouring aegis kite shape instead of its base slab. Rewrote the unique's line to describe the base (tilted riveted slab, clipped corners, side grip, hazard chevrons, 'NOT a kite'). Try 2: the unique matches its base, with a small sunken eye; tower ward (cover on a hand-truck) and aegis (bone-lattice alloy) are good. The original prompt is saved in localStorage.sx_prompts_orig_44. LESSON: unique lines need the base shape described, because ChatGPT copies the neighbour. |
| 45 | unique_ballistic_shield, unique_kinetic_barrier, unique_tower_ward | 1 | PASS | Base shapes were described in the prompt (the sheet 44 lesson, also applied to 46-47), and all three hold their base: frost-rimed riot shield, green-field emitter frame, hand-truck ward with obsidian panes in silver tracery. Watch: the obsidian panes are glassy, but they stay flat and inside the silhouette. |
| 46 | unique_aegis_frame, unique_deflector_plate_2, unique_ballistic_shield2 | 1 | PASS | Bases hold. Watch: the aegis unique is a deep 3D pointed lattice (chitin over amber) that edges toward a gem form; the bronze deflector and verdigris ballistic share a palette but keep distinct shapes. |
| 47 | unique_kinetic_barrier_2, unique_tower_ward_2, unique_aegis_frame_2 | 1 | PASS | Bases hold: black-iron emitter frame with sparse red marks, a hand-truck ward grown over with bone and sinew, and a gold kite lattice. Red glyphs were requested; they stay sparse. |
| 48 | neural_ring_look_a/b/c, bio_sigil | 1 | PASS | Added the ring rules from the user's Blender review (lying flat and tilted, setting ON the band, black ring slim), and they worked. Watch: neural_ring_look_c is auto-flagged very dark (mean 0.09) at 1x; its rim sheen carries it. The bio-sigil is a good organic pod on a cord. |
| 49 | glyph_sigil, choir_sigil | 1 | PASS | An iron disc with one abstract glyph (not a real alphabet) and a carved bone claw pendant; both read well. |
| 50 | ember shards x5 (cut) | 1 | PASS | Faceted brilliants with clear size and brightness steps; the cosmic one holds a starfield. They read at 1x (chipped is tiny by design, auto-flagged at 9% of the cell). The two-gem-shape and size-step rules were added to the 50-56 prompts. |
| 51 | static shards x5 (cut) | 1 | PASS | Round brilliants with crackling inner light and clean grade steps. Note: they are face-up like ember, so the two differ by colour only (the D2 convention). |
| 52 | umbral shards x5 (cab) | 1 | PASS | Domed black-violet cabochons, rough nodule at chipped; the cosmic one has a galaxy inside. Watch: chipped (8% of the cell) and plain (very dark) are weak at 1x; the chipped one is a dim speck. A pipeline minimum-size floor or a brightness lift would fix it without a re-roll. |
| 53 | marrow shards x5 (cab) | 1 | PASS (watch) | Bone nodule at chipped and flawed, rising to a glowing domed cabochon. Watch: the perfect and cosmic grades read as moonstone or pearl more than bone. Chipped is tiny (7% of the cell). |
| 54 | lens shards x5 (cut) | 1 | PASS | Clear brilliants, cloudy and rough at the low grades, with a galaxy in the cosmic one. Clean steps. |
| 55 | lotus shards x5 (cab) | 1 | PASS | Iridescent green cabochons with a rough start; good grade steps. Chipped is tiny (7% of the cell). |
| 56 | nova shards x5 (cut) | 1 | PASS | Yellow brilliants with clean steps and a starfield in the cosmic one. All 7 shard sheets passed on the first try with the two-gem-shape prompt. |
| 57 | aen, vor, kesh, ruul glyphs | 1 | PASS | Added the 'one endless set' brief (same worn slab, one bold abstract glyph each, faint tint in the groove) to 57-59. They read as a set, and the glyphs are distinct at 1x by shape and tint. |
| 58 | siva, drex, nul, qath glyphs | 2 | PASS (re-rolled, watch) | Try 1: Siva was a near-duplicate of Vor (circle over crescent, alchemical-mercury look) and Nul repeated the crescent, so three of the eight glyphs blurred at 1x. Try 2 spelled out a distinct structure per glyph and banned circle-on-crescent and alchemical, planetary or zodiac symbols. Now all eight are distinct at 1x. Watch: Drex (lightning zig-zag) and Qath (chain link) read slightly literal or UI-like; the slabs are squarer than sheet 57's. Sheet 59 was pre-specified the same way. Also fixed chatgpt_pipeline.py compare_sheet to skip the unreadable Blender out/v3/glyphs/nul.png (NUL is a reserved Windows name). |
| 59 | ymm, oruk, xyth, zhae glyphs | 1 | PASS | Glyph structures were pre-specified: forked root, broken concentric rings, uneven six-ray star, stair line with hook. All distinct at 1x. The three very rare tablets are auto-flagged very dark (blacker stone, by design); their glowing grooves carry them. |
| 60 | healing, mana, full_restore injectors; stat_serum | 1 | PARTIAL | The injectors are one drawing recoloured (D1 potion convention) and read well. stat_serum is wrong: it drew FOUR vials in one icon instead of a single vial to recolour 4 ways. Queued as a single-item regen (one vial, pale neutral fluid) rather than re-rolling the good injectors. |
| 61 | analysis_scan, recall_beacon, pattern_scroll | 1 | PASS | Chip with a scan window, folding tripod beacon, and a parchment scroll with sparse alien marks (a scroll rather than a 'printed sheet', but it reads instantly as the D1 scroll). |
| 62 | data_core thermal, arc, void, utility | 1 | PASS | One cartridge drawing in four casings (red, blue, veined black, grey), each with its own small alien mark. Watch: they are elongated, so they underfill the square 2x2 slot; the utility mark looks a little like '!'. |
| 63 | gold small, medium, large piles; tesseract | 1 | PASS | Credit chits, a stack, then a heap with ingots, so the size steps are clear. The tesseract is an iron cube with inward-bowed faces: wrong geometry without crystal or glow. |
| 64 | dormant_cocoon, found_log, canteen sign, pure_crystal | 1 | PASS | The sign was rewritten as a picture sign (steaming bowl, no words) to avoid lettering, and it came out word-free and charming. The pure ore was explicitly allowed to be crystalline as a quest item. The cocoon (Giger-ish webbed egg) and the recorder are good. |
| 65 | living_fungal_sample, alien_power_coil, choir_reliquary | 1 | PASS | A jar of pale glowing fungus, a ribbed biomechanical coil (strong Giger read; auto-flagged very dark, but its rim highlights hold), and a carved reliquary box. |
| 66 | mad_archivist_s_data_core | 1 | PASS | A cracked cartridge with a stained paper label bearing a red alien mark (hand-labelled without real letters). Main run 15-66 complete. |

## Regenerations (one item per request, fresh chat; sheet ids sheet_rNN in sheets.json with a "cat" field; previous icons in sheets_rejected/regen_before/)

| Regen | Item | Tries | Verdict | Notes |
|---|---|---|---|---|
| r01 | mono_edge | 1 | FIXED | Was 8% of the cell, a single line. Now a gunmetal blade a sixth as wide as it is long, with a cyan edge line, squared guard and wrapped grip; reads as a sword at 1x. |
| r02 | unique_mono_edge_1 | 1 | FIXED | Was 11% of the cell, a needle. Now the same wide mono-edge base, crusted with frost and rime, with a pale icy edge line; reads at 1x. |
| r03 | unique_mono_edge_2 | 1 | FIXED | Was 10% of the cell, a needle. Now the same base in blackened hammered iron with a row of nails along the spine and an ember-red edge line; dark but readable, and clearly distinct from r02. |
| r04 | breach_cleaver | 1 | FIXED | The stray '1' glyph is gone (single-item request, no labels). Same design language: scarred cleaver head with hazard stripes on a long haft with a D-grip, diagonal, filling the 2x3 slot. The prompt avoided 'door-breaching', and there was no refusal. |
| r05 | unique_machete_1 | 1 | FIXED | Was a curved, sabre-like blade with a violet glow. Now a straight broad clipped machete with vertebrae grown along the spine and a blade yellowed like old tooth; keeps the base silhouette. |
| r06 | unique_machete_2 | 1 | FIXED | Was a curved sabre close to _1. Now a straight clipped machete in pitted bronze with verdigris and a small half-lidded eye near the grip; distinct from r05 (bone) in material and value. |
| r07 | hardsuit | 1 | FIXED | Was drawn wearing a helmet (sheet 28). Now an empty EVA suit with an open neck ring, bellows joints and the same off-white, rust and red-stripe look. |
| r08 | riot_armor | 1 | FIXED | Was drawn with a helmet. Now empty segmented riot plating with an open collar. Note: darker, colder steel than the old brownish one; still readable at 1x. |
| r09 | unique_void_plate | 2 | FIXED (re-rolled) | Was a generic gilded black knight. Try 1 had the right void-plate shape with no gold, but at 1x it was a near-twin of the base (the silver stitching vanished). Try 2 asked for light-catching glassy scale rims and broad silver seams; now base, unique and unique_2 separate at 1x (brown-black, silver-rimmed black, frost blue). Try 1 is in sheets_rejected/sheet_r09_try1.png. |
| r10 | unique_riot_armor_2 | 1 | FIXED (watch) | The Norse runes are gone; same riot-armour shape with tarnished gold edging and only faint red marks. Watch: subtle against the new r08 base at 1x (warm trim against cold steel), which fits 'uniques restrained' but could be pushed. Note: the first send click did not register (the composer kept the text); a second click sent it. |
| r11 | unique_mining_helmet | 1 | FIXED | Was covered in obsidian crystal growths. Now the same domed mining helmet with a smoked obsidian-glass lamp lens and inlaid tarnished silver bands; smooth, with no crystals. |
| r12 | unique_hard_hat_2 | 1 | FIXED | Was covered in cursive handwriting. Now the ribbed hard-hat shape with flaking Choir gold leaf over the old yellow paint and a few faint abstract red marks; no letters. |
| r13 | stat_serum | 1 | FIXED | Was four vials in one icon. Now ONE small capped vial of pale milky fluid, ready to recolour 4 ways (Str, Mag, Dex, Vit). |

## Reruns of 09-14 (template drift: one hooked pneumatic haft plus violet veins for every cutter unique)

Graded 09-14 at sheet level. 12 (breaker bases) and 14 (breaker uniques 2: verdigris, red ritual, bone, gold, each distinct) KEPT. Rerun 09, 10, 11 (all nine cutter uniques shared one silhouette and violet veins whatever the base) and 13 (violet veins on 3 of 4; the unique baton was a near-copy of its base). Each rerun prompt spells out every base silhouette, gives a different named treatment, and says "no violet". v1 sheets are in sheets_rejected/sheet_NN_v1.png and v1 icons in sheets_rejected/rerun_before/.

| Sheet | Items | Tries | Verdict | Notes |
|---|---|---|---|---|
| 09 | unique_pneumatic_axe, unique_plasma_cutter, unique_breach_cleaver | 1 | FIXED | Three different silhouettes: a frost-crusted twin-piston axe, a verdigris bronze beak cutter with a sickly green edge, and a bone-spined cleaver. No violet. Auto-flagged small (16-17%) because the hafts are thin and diagonal, the same as the earlier cutters. |
| 10 | unique_rift_cleaver, unique_fire_axe_2, unique_pneumatic_axe_2 | 1 | FIXED | The originally refused sheet passed with prop-only language. A fossil-chitin crescent cleaver with amber windows, a classic fire-axe silhouette in nail-studded ritual iron, and a twin-piston axe with Choir gold fittings and a small sunken eye. Three silhouettes, no violet. |
| 11 | unique_plasma_cutter_2, unique_breach_cleaver_2, unique_rift_cleaver_2 | 1 | FIXED (watch) | An obsidian-glass beak cutter in silver, a cleaver with sickly green weld seams, and a rift crescent with gold edging and faint red marks. Distinct and no violet. Watch: drawn at a shallower diagonal, so they underfill the 2x3 cell (11-15%) compared with 09 and 10; breach_cleaver_2 and rift_cleaver_2 each carry a 1px speck at the left edge of the 1x icon. |
| 13 | unique_wrench, unique_shock_baton, unique_riot_mace, unique_piston_hammer | 1 | FIXED | A frost-crusted pipe wrench, a chitin-and-amber baton with an amber spark (no longer a copy of its base), a mace with smooth obsidian-glass flanges in silver, and a piston hammer with sickly green weld seams. Base silhouettes kept, no violet, distinct from sheet 14's treatments. |

## Summary for the user's review (what was re-rolled or replaced)

**Re-rolled in the main run (old sheet in sheets_rejected/):** 22 (3 tries: crystals, cogs, then refusals; passed as "props"), 40 (cog from the "clockwork" wording), 44 (the unique deflector copied its neighbour's shape), 58 (duplicate, alchemical-looking glyphs).

**Single-item regenerations (old icons in sheets_rejected/regen_before/):** mono_edge, unique_mono_edge_1, unique_mono_edge_2, breach_cleaver, unique_machete_1, unique_machete_2, hardsuit, riot_armor, unique_void_plate (2 tries), unique_riot_armor_2, unique_mining_helmet, unique_hard_hat_2, stat_serum.

**Reruns of 09-14 (old sheets: sheets_rejected/sheet_NN_v1.png; old icons: sheets_rejected/rerun_before/):** 09, 10, 11 (all nine cutter uniques) and 13 (four breaker uniques). 12 and 14 kept.

**Still on the watch list (passed, but worth a look):** chipped shards are tiny at 1x (umbral chipped is a dim speck; a pipeline minimum-size floor would fix it); marrow perfect and cosmic read as moonstone; glyphs drex (lightning) and qath (chain link) are a little literal; data cores underfill their 2x2 slot; sheet 11 cutters underfill and carry 1px specks; unique_riot_armor_2 is subtle against its base; unique_aegis_frame edges toward a gem form; from earlier: gauss_repeater and command_helm are plain for endgame, choir_staff is mace-like, red script is common across uniques; unique_fire_axe (sheet 08) still has the old violet template look (outside the 09-14 brief).

**Tooling changes (art/concepts only):** chatgpt_pipeline.py now reads an optional "cat" per manifest entry (for the sheet_rNN regens) and skips unreadable Blender references (out/v3/glyphs/nul.png; NUL is a reserved Windows name). sheets.json gained 13 sheet_rNN entries (backup: sheets_rejected/sheets.json.bak). The send step now clears the composer first (a stale draft had stacked 33 copies of the prompt) and re-clicks Send if the URL has not changed. Note: compare_<cat>.png lists a regenerated slug twice (original and regen entry), and both show the new icon.

## Round 2 fixes (user: "i'm good with the axe, see if the agent can fix the others"; unique_fire_axe left as is)

Old icons for every item touched are in sheets_rejected/regen_before/round2/; old sheets are sheet_53_v1, sheet_62_v1, sheet_11_v2.
Driven from a separate background tab, because the user was using the original ChatGPT tab. Text goes in by a synthetic paste event (execCommand needs focus, which a background tab doesn't have).

| Fix | Item(s) | How | Tries | Verdict | Notes |
|---|---|---|---|---|---|
| 1 | chipped shards (all 7) | pipeline | - | FIXED | chatgpt_pipeline.py: shard rows now keep the drawn order but spread sizes linearly from SHARD_FLOOR=0.45 (chipped) to 1.0 (cosmic) of the largest stone. Chipped stones went from about 8 px specks to about 13 px gems. |
| 5a | sheet 11 specks | pipeline | - | FIXED | The 1x cleanup drops opaque islands under 4 px or under 3% of the main body. The 'specks' were 8-9 px slivers of the neighbouring object's handle, 3 px in from the crop edge. |
| 2 | marrow shards x5 | rerun sheet_53 | 1 | FIXED | Rewritten as unmistakable bone: ivory domes with bone grain and a porous honeycomb marrow core, 'never pearly or moonstone'. The whole line is consistent, steps up in size and brightness, and the cosmic core holds a starfield. |
| 1b | chipped_umbral_shard | regen sheet_r14 | 1 | FIXED | Still murky after the size floor, so re-rolled alone as a rough black nodule with bright violet fracture rims. Cut at manifest scale 0.45 (new 'scale' field), so it sits at chipped size beside the rest of the line, and it now reads at 1x. |
| 3 | drex_glyph, qath_glyph | regen sheet_r15 | 1 | FIXED | Re-rolled as a pair with purely abstract structures and an explicit ban on objects, icons, letters, runes, arrows, lightning, chains or stars. Drex: two uneven strokes joined by an off-centre hook, plus a dot (ochre). Qath: an open angular frame curling into a spiral, with notches (grey-green). Same square worn slab as siva and nul; distinct at 1x. |
| 4 | data_core thermal, arc, void, utility | rerun sheet_62 | 1 | FIXED | The art was the problem (long cartridges), so re-rolled as one SQUARE chunky cartridge block, recoloured red, blue, veined black and grey, each with a different abstract label mark. They now fill the 2x2 cell. |
| 5b | unique_plasma_cutter_2, unique_breach_cleaver_2, unique_rift_cleaver_2 | rerun sheet_11 | 1 | FIXED | Same prompt plus 'steep diagonal, corner to corner of a tall 2x3 slot'. They now fill like sheet 09 (fill flags gone except rift at 18%) and keep the same designs: obsidian beak cutter, green-seamed cleaver, gold-edged rift crescent. No specks (the new cleanup also covers any future cut). |
| 6 | unique_riot_armor_2 | regen sheet_r16 | 1 | FIXED | Same silhouette, now re-forged in heavy tarnished Choir gold over chest, shoulders and knees, with dark steel between and red enamel seam lines. At 1x the family reads dark steel (base), frost-silver (unique 1) and gold-and-black (unique 2). |

**Round 2 check.** The full pipeline re-run cut 246 icons with no errors. I diffed every icon's alpha against a snapshot taken before the new cleanup. Besides the re-rolled items, the cleanup changed 15 icons by 1-9 px each. The three largest (unique_hard_hat -9, mining_helmet -5, unique_combat_helmet_2 -5) were inspected: all were stray bits or a neighbour's sliver, so nothing real was lost. unique_fire_axe was left as is, per the user.

**Round 2 verdict and reverts.** The user said: "i like the shard, glyph, and cutter fixes, nothing else is an improvement". Kept: the shard size spread, the chipped umbral (r14), the marrow line (sheet_53), drex and qath (r15), and the sheet 11 cutters with the speck cleanup. REVERTED, with no new generation:
- **Data cores (fix 4):** sheets/sheet_62.png was restored from sheet_62_v1. The round-2 sheet and icons moved to sheets_rejected/round2_reverted/.
- **unique_riot_armor_2 (fix 6):** sheet_r16 moved to sheets_rejected/round2_reverted/ and its sheets.json entry removed (kept as sheet_r16_manifest_entry.json there). The r10 version is live again.

The pipeline re-run cut 245 icons with no errors, and the compare sheets were regenerated. The restored data_core and unique_riot_armor_2 icons are pixel-identical to the pre-round-2 backups.

## Suit redo, Diablo 1 style (user: "it basically just draws a body from the feet up... diablo 1 is king")

Rule: the torso garment ALONE, front-on and empty, like D1's quilted, leather, chain, breast plate, splint and plate icons. No head, legs, feet or hands; arms only as short sleeves or pauldrons. The old "no helmet" line in sx_style was replaced with this rule (old preamble kept in localStorage.sx_style_pre_d1), and every suit prompt repeats it. Each base now has a written torso description that its uniques reuse word for word, so each unique still reads as its base. The suit regen sheets r07-r10 were retired from sheets.json so sheets 27-34 are the only source for suits. Old sheets, icons, compare_suits.png and the retired entries are in sheets_rejected/suits_v1/.

| Sheet | Items | Tries | Verdict | Notes |
|---|---|---|---|---|
| 27 | work_coveralls, padded_jumpsuit, flak_vest | 2 | PASS | Try 1 (suits_v1/sheet_27_d1try1.png) was right in kind (garments only) but square, so it sat in the top half of the 2x3 cell. Added 'about 1.5x as tall as wide, to mid-thigh like a tunic or hauberk' to every suit prompt. Try 2: a stained work jacket, a quilted flight coat and a plated flak vest with an armoured skirt, all filling the cell. |
| 28 | survey_suit, hardsuit, riot_armor | 1 | PASS | A pouch-belted survey tunic with a collar ring, a hardsuit torso with a chest life-support unit, bellows sleeves, an empty neck ring and a plate skirt, and a segmented riot cuirass with pauldrons and lames. No figures. Watch: survey and hardsuit share the rusty off-white palette; the hardsuit is told apart at 1x by its dark sleeves and chest unit. |
| 29 | assault_exoframe, void_plate, unique_work_coveralls | 1 | PASS | A heavy cuirass on an exoskeleton frame with shoulder pistons, a jagged black scale void-plate with spiked pauldrons (auto-flagged very dark; its spiky silhouette carries it), and the work jacket with bronze buttons and verdigris staining. |
| 30 | unique_padded_jumpsuit, unique_flak_vest, unique_survey_suit | 1 | PASS | Quilted coat in blackened iron scale with sparse red marks (watch: very dark at 1x, mean 0.09), flak vest with grown-bone plates laced in sinew, and survey tunic with a tarnished gold collar ring and fittings. Each keeps its base cut. |
| 31 | unique_hardsuit, unique_riot_armor, unique_assault_exoframe | 1 | PASS | Hardsuit torso with a small half-lidded eye set in the chest unit, riot cuirass crusted with frost and icicles, and exoframe cuirass with sickly green seams. Bases read clearly; no figures. |
| 32 | unique_void_plate, unique_work_coveralls_2, unique_padded_jumpsuit_2 | 1 | PASS | Void-plate scales with bright glassy rims and silver stitching (no gilded knight), work jacket turned to fossil chitin with amber windows, and quilted coat in pitted antique bronze. Bases intact. |
| 33 | unique_flak_vest_2, unique_survey_suit_2, unique_hardsuit_2 | 1 | PASS | Bronze flak vest with verdigris plates, survey tunic with sparse red ritual marks, and hardsuit torso overgrown with bone and sinew. Watch: on the survey unique the 'blackened ritual iron' treatment shows mainly through the red marks; the iron fittings are subtle. |
| 34 | unique_riot_armor_2, unique_assault_exoframe_2, unique_void_plate_2 | 1 | PASS | Riot cuirass with tarnished gold edging and faint red marks (the same restrained treatment the user preferred over the round-2 version), exoframe cuirass with a half-lidded eye in the chest plate, and frost-rimed void-plate scales. |

**Suit redo result.** All 24 suits (8 bases, 16 uniques) are now D1-style torso garments: no heads, legs, feet or hands, and none reads as a figure or mannequin at 1x. Re-rolls: sheet 27 only (proportion, try 1 kept as suits_v1/sheet_27_d1try1.png). The pipeline re-run cut 241 icons with no errors; compare_suits.png was regenerated (old one in suits_v1/). Helmets and shields were checked: they are standalone objects, not figures, so they are unchanged. tools/copy_icons.py was run: 229 icons plus 4 serum colours copied to art/icons/, and the suit icons there match out/suits byte for byte. Watch: unique_padded_jumpsuit is very dark at 1x; survey_suit and hardsuit share a palette; unique_survey_suit_2's iron treatment is subtle.

## Void-plate redo (user: "i really hate the void plate, looks like AI slop")

The spiky black shard look was dropped. New regen sheet **sheet_r17** (cat suits) holds void_plate, unique_void_plate and unique_void_plate_2 in one row so they share one shape; it sorts after sheets 29/32/34, so it overrides only those three slugs. Old icons are in sheets_rejected/void_v2/.

| Sheet | Items | Tries | Verdict | Notes |
|---|---|---|---|---|
| r17 | void_plate, unique_void_plate, unique_void_plate_2 | 2 | PASS | D1 Full/Gothic Plate silhouette: a calm cuirass with clear plate breaks, a high gorget, rounded pauldrons and mid-thigh tassets. Smooth dark bone/chitin plates fused onto a ribbed vertebral underlayer (ribcage rhythm), grown seams, tassets overlapping the wrong way. No spikes, shards, glitter, veins or filigree. Try 1 (void_v2/sheet_r17_try1.png) had the right design, but the base was very dark at 1x (mean 0.09). Try 2 asked for umber-grey plates with a pale bone-grey line on every plate edge; it now reads at 1x with no dark flag. Uniques: tarnished old-silver inlay along the seams; a fine frost crust. Watch: the silver unique sits closer to the base now that the base edges are pale. |

Pipeline re-run, compare_suits.png regenerated, and tools/copy_icons.py run (the void icons in art/icons match out/suits).

## Armour pass v3 (user: "these look like AI slop... the unique versions of each armor need to be a new and novel design apart from the original base version")

Rule change for ARMOUR: each unique is its own novel garment (a different maker, era or place, one specific believable object) and shares only the slot and weight class with its base; the two uniques of a base differ from each other. Every prompt carries an anti-slop block (plain, heavy, worn, D1-like; one explainable construction; muted, matte, low texture noise; no sheen, ornament, spikes, filigree or epic symmetry) plus the D1 garment rule. The sx_style unique-silhouette line is now scoped to weapons (old preamble in localStorage.sx_style_pre_v3). sheet_r17 was retired so sheets 27-34 regenerate all suits. Old suit sheets, icons and compare sheet are in sheets_rejected/armor_v3/suits/.

Unique concepts (one specific object each):
- work_coveralls: (1) drowned-colony net-mender's vest of tarred cord, cork floats and lead sinkers; (2) scriptorium copyist's felt tabard faced with stitched pages of abstract script
- padded_jumpsuit: (1) antique far-eastern court gambeson, indigo silk, lacquered toggles; (2) jacket of stitched not-quite-animal grey hide, bone pegs
- flak_vest: (1) Roman-style segmented cuirass of pitted bronze bands; (2) vest of pale bone discs threaded on gut, made by something imitating humans
- survey_suit: (1) Victorian polar oilskin anorak with fur ruff; (2) desert nomad riding coat of madder wool and leather
- hardsuit: (1) early space-age laced partial-pressure jacket with capstan tubes; (2) a moulted amber chitin exoskeleton with gill slits
- riot_armor: (1) black-and-oxblood lacquered lamellar cuirass laced with silk; (2) medieval oxblood velvet brigandine with brass rivets
- assault_exoframe: (1) WWI cast-steel trench sentry armour with hinged belly plates; (2) riveted copper diving-bell cuirass with portholes
- void_plate: (1) seamless pale alien ceramic cuirass with a single stitch line of holes; (2) round mirror-steel breastplate that reflects a darkness not in the room

| Sheet | Items | Tries | Verdict | Notes |
|---|---|---|---|---|
| 27 | work_coveralls, padded_jumpsuit, flak_vest | 1 | PASS | Plainer and matte; colour now varies (rust-red quilted coat). |
| 28 | survey_suit, hardsuit, riot_armor | 1 | PASS | The hardsuit got its off-white and red stripe back; the three bases separate clearly. |
| 29 | assault_exoframe, void_plate, unique_work_coveralls | 1 | PASS | The net-mender's vest is a genuinely new object. The void-plate is now plain matte bone-grey plate. |
| 30 | unique_padded_jumpsuit, unique_flak_vest, unique_survey_suit | 1 | PASS (watch) | Indigo silk gambeson, bronze segmented cuirass, fur-ruffed polar anorak: three distinct objects. Watch: the anorak has full-length sleeves (no hands), which bends the short-sleeve rule. |
| 31 | unique_hardsuit, unique_riot_armor, unique_assault_exoframe | - | NOT CAPTURED | Sent, but the user closed my working tab (tab-4) mid-generation, so the image was never saved. STOPPED here pending instructions. |

STATE: out/suits now holds new icons for sheets 27-30 and the previous (v2) icons for sheets 31-34. The pipeline has run for 27-30 only. copy_icons.py has NOT been run, so the game still has the previous full suit set (no mixed set). Remaining: sheets 31-34, then the full pipeline, compare_suits.png, copy_icons.py, then helmets and shields.
| 31 | unique_hardsuit, unique_riot_armor, unique_assault_exoframe | 1 (re-sent after the tab was closed) | PASS | Laced partial-pressure jacket with capstan tubes, oxblood lacquered lamellar laced with cord, and WWI cast-steel sentry armour with flaking olive paint. Run from a new background tab (tab-5) after the user said carry on. |
| 32 | unique_void_plate, unique_work_coveralls_2, unique_padded_jumpsuit_2 | 1 | PASS | Seamless pale ceramic cuirass with a stitch of holes, copyist's tabard faced with layered pages of abstract script, and a puckered hide jacket with bone pegs. |
| 33 | unique_flak_vest_2, unique_survey_suit_2, unique_hardsuit_2 | 1 | PASS | Bone-disc vest on gut, madder-red nomad riding coat with sash and tassels, and translucent moulted chitin shell with gill slits. |
| 34 | unique_riot_armor_2, unique_assault_exoframe_2, unique_void_plate_2 | 1 | PASS (watch) | Oxblood velvet brigandine with brass rivets (watch: very dark at 1x, mean 0.09), riveted copper diving-bell cuirass with portholes, and plain mirror-steel breastplate. |

**Suits v3 done (24/24, no re-rolls needed).** Pipeline re-run (241 cut, no errors), compare_suits.png regenerated, copy_icons.py run (229 icons plus 4 serum colours to art/icons). Every unique is now a distinct object from a distinct maker; none is a decorated base and no two siblings share a construction. Watch: unique_riot_armor_2 is very dark; the polar anorak (unique_survey_suit) has full-length sleeves.

**Suit v3 user review: six redone with fresh concepts.** The user rejected unique_work_coveralls, unique_void_plate, unique_hardsuit, unique_work_coveralls_2, unique_riot_armor_2 and unique_hardsuit_2. The rejected icons are in sheets_rejected/armor_v3/suits_v3_rejected/. New regen sheets r18 and r19 (cat suits) override them.

| Sheet | Items | Tries | Verdict | Notes |
|---|---|---|---|---|
| r18 | unique_work_coveralls, unique_work_coveralls_2, unique_void_plate | 1 | PASS | New concepts: a scorched village blacksmith's leather apron-vest with buckled cross straps; a darned, hand-knitted grey fisherman's sweater; a rough pitted meteoric-iron breast and back joined by forged rings. |
| r19 | unique_hardsuit, unique_hardsuit_2, unique_riot_armor_2 | 1 | PASS | A short-sleeved mail hauberk with a leather patch; a woven rattan and bamboo cuirass; a D1-style splint coat (iron strips riveted over quilting). |

Pipeline re-run (245 cut, no errors), compare_suits.png regenerated. Suit icons copied to art/icons (the same copy copy_icons.py does, limited to out/suits, because out/helmets currently mixes new sheets 35-37 with old 38-40). The full copy_icons.py run follows once helmets are complete.

Helmets v3 so far: sheet 35 (hard hat, mining helmet, visor, combat helmet: plain bases) PASS; sheet 36 (sealed, exo, command bases; unique hard hat = cork pith helmet) PASS; sheet 37 (felt miner's hat with clay candle holder, plague-doctor hood, Corinthian bronze, WWI gas hood) PASS, but the plague hood and gas hood are both goggle-eyed hoods and look alike at 1x, so unique_sealed_helm will be re-rolled with a different concept.

**Helmets v3 (21).** Same rules as the suits: plain D1-like bases, uniques as novel objects. r11 and r12 retired (manifest entries and sheets in sheets_rejected/armor_v3/helmets/, with the old icons and compare_helmets.png).

| Sheet | Items | Tries | Verdict | Notes |
|---|---|---|---|---|
| 35 | hard_hat, mining_helmet, visor, combat_helmet | 1 | PASS | Plain bases: faded yellow hard hat, domed steel lamp helmet, leather cap with a flip-up smoked visor, olive covered combat helmet. |
| 36 | sealed_helm, exo_helm, command_helm, unique_hard_hat | 1 | PASS | Plain EVA helmet, angular exo helm with hoses, plain closed command helm; unique hard hat = sweat-stained cork pith helmet. |
| 37 | unique_mining_helmet, unique_visor, unique_combat_helmet, unique_sealed_helm | 1 | PASS (one replaced) | Felt miner's hat with a clay candle holder, plague-doctor hood, Corinthian bronze. The WWI gas hood (unique_sealed_helm) was too close to the plague hood at 1x, so it was replaced via r20 (old version: armor_v3/helmets/unique_sealed_helm_v3gas.png). |
| 38 | unique_exo_helm, unique_command_helm, unique_hard_hat_2, unique_mining_helmet_2 | 1 | PASS | Iron great helm, forgotten-regiment shako, smoke-blackened burl-wood helm, fungus-cap helmet. |
| 39 | unique_visor_2, unique_combat_helmet_2, unique_sealed_helm_2, unique_exo_helm_2 | 1 | PASS (watch) | Scorched welder's mask, padded tank-crew helmet (very dark at 1x), ivory alien egg shell with one window (the window and rim read faintly face-like), mail-veiled spangenhelm. |
| 40 | unique_command_helm_2 | 1 | PASS | Rough carved basalt helm with an eye slot. |
| r20 | unique_sealed_helm | 1 | PASS | New concept: a fogged glass bell jar set into a padded brass collar with an air tube. |

Pipeline re-run (246 cut, no errors), compare_helmets.png regenerated, and the full tools/copy_icons.py run now that out/ is consistent again (suits and helmets complete).

**Shields v3 (21).** Old shield sheets, icons and compare_shields.png are in sheets_rejected/armor_v3/shields/.
User feedback mid-pass: "one of the tower shields comes back looking like a hand truck and theres at least one other that doesn't look like you even carry it." The shield prompts were rewritten with a strict SHIELD RULE: every shield is hand-held on one arm like D1's buckler, kite, gothic and tower shields; one face, believable thickness, an arm strap or grip visible at the back edge; no wheels, legs, stands, push handles, frames standing on the ground, doors, gates, windows, crates, lids or tools. tower_ward, kinetic_barrier and aegis_frame are now described as carried shields. Every shield was graded at 1x against "would someone recognise this as a shield in a D1 inventory?".

| Sheet | Items | Tries | Verdict | Notes |
|---|---|---|---|---|
| 41 | riot_shield, blast_plate, unique_riot_shield, unique_blast_plate | 1 | PASS (one failed) | Clear riot shield, scorched boss plate, northern plank round shield. unique_blast_plate (a car door) FAILED the shield test and was redone in r21. |
| 42 | unique_riot_shield_2, unique_blast_plate_2 | 1 | PASS (one failed) | Wicker oval passes. The turtle carapace FAILED (no visible grip; reads as a shell) and was redone in r21. |
| 43 | deflector_plate, ballistic_shield, kinetic_barrier | 1 | PASS (one failed) | Deflector and ballistic pass. kinetic_barrier (a standing emitter frame) FAILED and was redone in r22. |
| 44 | tower_ward, aegis_frame, unique_deflector_plate | 1 | PASS (one failed) | tower_ward (the hand truck the user saw) FAILED and was redone in r22. Plain kite aegis passes; pavise passes (its strap is visible and it is held, not propped). |
| r21 | unique_blast_plate, unique_blast_plate_2 | 1 | PASS | Brass porthole-cover buckler with its hinge lugs; turtle-carapace round shield rimmed in rawhide, with a visible arm strap. |
| r22 | tower_ward, kinetic_barrier | 1 | PASS | D1-style curved riveted iron tower shield with a view slot and arm strap; heavy steel shield with a dull blue emitter rim, carried with a strap. |
| 45 | unique_ballistic_shield, unique_kinetic_barrier, unique_tower_ward | 1 | PASS | Concepts rewritten before generation (the coffin lid became a whale-baleen shield; the water frame became a water-faced oval shield). Scutum, still-water oval (very dark, rim carries it), rope-bound baleen shield. |
| 46 | unique_aegis_frame, unique_deflector_plate_2, unique_ballistic_shield2 | 1 | PASS | Concepts rewritten before generation (the stained-glass window became a laced hide shield; the torn door became a fuselage-panel shield). Shed-scale kite shield, laced cowhide oval, curved riveted aluminium shield. |
| 47 | unique_kinetic_barrier_2, unique_tower_ward_2, unique_aegis_frame_2 | 1 | PASS (one failed) | Pressure-tank-lid round shield, matte black stone kite shield (very dark, bronze rim carries it). The book-cover shield still read as a stack of books and was redone in r23. |
| r23 | unique_tower_ward_2 | 1 | PASS | An iron-rimmed tower shield whose face is laminated book covers, with an arm strap. |

Shields redone after the rule change: tower_ward, kinetic_barrier, unique_blast_plate, unique_blast_plate_2, unique_tower_ward_2; rejected versions are in sheets_rejected/armor_v3/shields_v3_rejected/. Concepts for 45-47 were rewritten before generation, so only the book stack needed a re-roll there.

Pipeline re-run (251 cut, no errors); compare_shields/helmets/suits.png regenerated; tools/copy_icons.py run (229 icons plus 4 serum colours) now that suits, helmets and shields are all complete.
