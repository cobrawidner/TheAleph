# THE ALEPH: tier sheets (DRAFT 2026-12-06, for the user to mark up)

What each place looks like and why. Read this together with `chatgpt/style_bible.md`. The bible sets the rules
for the whole game; this file says how each tier applies them. Sources: the GDD's act table and tier beats, the
art asset list, the bible, and the art built so far. Lines marked **[confirm]** are my reading, not a ruling yet.

## How to use it (every art task, every agent)

1. **Read the tier sheet before you design anything for that tier.** Look at its touchstones in game, at 1x.
2. **Prompt = bible preamble A + the tier's prompt block + what the object is and does.** Nothing else.
   Don't write surface detail into a brief or prompt (rust, rivets, hazard stripes, pipe rails, catwalks, lamps).
   The preamble and the tier block already carry the look. Spelling out detail is how the stairs went generic
   (art_log 2026-12-06).
3. **One idea per object.** The silhouette and the big value shapes carry it. Detail that doesn't change either is noise (bible rule 1).
4. **Build architecture from the tileset (user ruling 2026-12-06, every tier).** Fixtures that are part of the architecture (stairs, doors, walls,
   lifts) are built in code from the tier's own textures and shading (`tile_project.py`, `stairs_build.py`).
   They then match the tileset in angle, palette and light by construction. ChatGPT paints standalone objects
   (props, containers, monsters, items), not architecture.
5. **Review gate.** Each new asset's review image shows it at 1x, in game or among real tier tiles, beside two of
   that tier's touchstones, before it goes to the user.
6. **Check against the traps list.** If the result could sit in any sci-fi game, it fails.

The gradient (bible rule 5): every tier is a step further from human. The *place* changes first; the
*inhabitants* run one step ahead of it. A tier never borrows the next tier's look, except at its last level,
which foreshadows the next.

---

## Town: Kessler's Reach

- **Thesis:** the last lit place. A failing deuterium colony on a dead moon, under a black sky. Safe, but only just.
- **Strangeness:** none in the architecture. It creeps in later through story only: a sign in the alien script
  after Tier 3, and NPCs repeating lines from logs.
- **Signature forms:** habitat domes, walkways over regolith, the lift headframe, the grounded shuttle, the comms mast.
- **Light and accent:** sodium orange pools in a big darkness; the void beyond the shelf edge.
- **Touchstones [confirm]:** `world/town/` floor_dome and floor_plating sets, the shaft_head headframe, the transit cage, bunk_locker.
- **Traps:** a cosy village, bright windows, clean sci-fi domes, crowds.
- **Prompt block:**
  > This belongs to the colony town on the surface: the last inhabited place, habitat domes and walkways on
  > grey regolith under a black starless sky, worn, patched and underpowered, lit by a few sodium lamps.
  > Human-made and ordinary; nothing strange in it.

## Tier 1: The Workings (levels 1–4) — D1 Cathedral

- **Thesis:** the colony's own sublevels and mine: service corridors, machine rooms, bulkheads, the bore. The
  miners went down here and came back wrong.
- **Strangeness (user ruling 2026-12-06):** the architecture stays human. It is used, oily, patched and sodium-lit, the 1979
  *Alien* hardware the bible names. The wrongness lives in the inhabitants (Husks in overalls with name
  patches, Drill-Thralls fused to tools), in what's been left behind (lunch trays, issued supplies stacked for
  the dead, the Foreman's shift still digging), and in sound ("the hum"). Level 4 alone shows the first
  non-human thing: a wall of black alien stone, too smooth to be natural. Architecture pieces (stairs, doors,
  walls) are plain Workings construction, built from the tileset. Approved this way for the stairs on 2026-12-06.
- **Signature forms:** wall panels and cut rock side by side (a facility cut into the moon), deck plate and
  bare rock floors, bulkheads and mine gates, drill heads and ore carts, lockers and cargo crates.
- **Light and accent:** sodium orange #f09a18 lamps, rust #7a3a18; everything else crushed toward black.
- **Touchstones [confirm]:** `world/workings/` wall_panel, wall_rock, floor_plate, floor_rock, door_bulkhead,
  door_minegate; `decor/` wall_lamp, drill_head_db7, issue_counter, husk_kneel_*; `containers/` locker,
  cargo_crate; `stairs/` (the code-built pair, 2026-12-06).
- **Traps:** a generic industrial set (hazard stripes as the idea, yellow safety paint, catwalks, chrome, clean
  sci-fi); "big metal" anything; making every object eldritch (the horror needs ordinary ground to stand on).
- **Prompt block:**
  > This belongs to the Workings: the colony's own service sublevels and mine shafts, cut into dark rock two
  > kilometres down. Human-made, cheap and heavily used: oily steel panels, bare rock, bulkheads, mining
  > machinery, all patched and failing, lit by sodium lamps. Ordinary working hardware with the people gone; the
  > only strangeness is the silence and what's been left behind.

## Tier 2: Halcyon Labs (levels 5–8) — D1 Catacombs

- **Thesis:** the corporate research complex sealed under the mine. Clean, white, clinical, and wrong because
  of it. Halcyon knew before the miners did.
- **Strangeness [confirm]:** the architecture is still human, but a different kind: corporate, sterile, built to
  hide things. The horror is clinical, implied by what the rooms were for (restraint frames, cryo pods broken
  from the inside, specimen tanks). Level 8 foreshadows Tier 3: Varga's office covered in hand-written alien
  script, and stairs down of carved stone no human made.
- **Signature forms:** white wall panels and floor tile, security doors, cryo rows, specimen tanks, server racks, terminals.
- **Light and accent:** sterile cyan #4fe6f2 emergency light, dirty white surfaces; the dark presses in around the cyan.
- **Touchstones [confirm]:** `world/labs/` wall_lab, floor_tile, door_lab, door_security; `props/` cryo_pod_row,
  specimen_tank, restraint_frame, labs_wall_lamp, server_rack.
- **Traps:** a hospital or a bright modern lab; holograms; Apple-white sci-fi; gore splashed around; glowing green slime.
- **Prompt block:**
  > This belongs to Halcyon Labs: a sealed corporate research complex under the mine. Clinical and institutional:
  > off-white panels, tiled floors, steel fittings, security doors, cryo and specimen equipment, all abandoned
  > mid-use and lit only by cold cyan emergency lights. Clean surfaces gone grimy; the horror is in what the room
  > was for, never shown outright.

## Tier 3: The Antechamber (levels 9–12) — D1 Caves

- **Thesis:** the architecture under everything. Alien ruins that predate life on Earth, built at the wrong scale.
- **Strangeness [confirm]:** the first tier that isn't human. Nothing here was made for people: steps too tall,
  doorways too high, galleries that repeat (Borges), maps that don't match the walk. Human things appear only as
  intruders (the Choir's candles, wax and pyres, a Halcyon survey camp). Level 12 foreshadows Tier 4: the
  Threshold, a chasm ending in a wall of living tissue.
- **Signature forms:** black alien stone, carved tablets and spiral glyphs, pillars, chasms, glowing fluid
  rivers, the Choir's altars and candles.
- **Light and accent:** bioluminescent green #6ae04e from the fluid; candle and pyre light where the Choir has been.
- **Touchstones [confirm]:** `world/caves/` wall_cave, floor_cave, the fluid and banks; `props/` tablet_carved,
  tablet_spiral, pillar, altar, pyre, throne.
- **Traps:** a fantasy dungeon or Mayan temple; crystals and quartz spikes (bible: don't); runes that glow
  everywhere; anything human-scale or human-made that isn't an intruder.
- **Prompt block:**
  > This belongs to the Antechamber: ruins of alien architecture far older than life on Earth, deep inside the
  > moon. Smooth black stone, carved at the wrong scale for humans, in strange geometry that seems larger than it
  > is; chasms and glowing green fluid. Nothing here was made for people. Where humans have been, they left only
  > cult candles, wax and ash.

## Tier 4: The Dreaming Flesh (levels 13–16) — D1 Hell

- **Thesis:** inside the Sleeper. Living tissue that keeps whatever comes down.
- **Strangeness [confirm]:** fully rewritten. Giger's grammar at full strength: rib arches, vertebrae, tissue,
  bone plate, cable and nerve fused seamlessly together (bible rule 6: it grows *in*, never *on*). Human things
  survive only half-swallowed (a cryo pod, a rover, a suit). Faces of colonists in the walls whisper old log
  lines. Nothing is lost; it's kept.
- **Signature forms:** flesh walls and floors, bone-plate floors, rib spines, growth vats and pillars, nerve
  clusters, flesh sacs, swallowed hardware.
- **Light and accent:** deep red #7c1828 and violet #58247a; a wet sheen as the one accent (bible).
- **Touchstones [confirm]:** `world/flesh/` wall_flesh, wall_flesh_face, floor_flesh, floor_boneplate; `props/`
  rib_spine, growth_vat, nerve_cluster, rover_sunk, cryo_pod_sunk.
- **Traps:** stuck-on tentacles, googly or paired eyes, cartoon slime, splatter gore, the Alien franchise's
  creatures or Space Jockey (bible rule 9), Diablo's Hell.
- **Prompt block:**
  > This belongs to the Dreaming Flesh: the inside of something vast and alive that dreams. Biomechanical tissue,
  > bone and rib structures, sinew and cable grown seamlessly together, wet and dark red, with violet light;
  > human equipment half-swallowed and kept. Organic but architectural, never slimy or cartoonish; corruption
  > grows from inside the forms, never stuck on.

---

## Open questions for the user

1. ~~The Workings' strangeness level~~: settled 2026-12-06. Human architecture; wrongness in inhabitants, leftovers and level 4's stone.
2. **Touchstones:** replace any listed piece you don't love, and add the ones you do. They are the strongest anchor here.
3. ~~Building from the tileset~~: settled 2026-12-06. Yes, in every tier: stairs, doors, lifts and other architecture are code-built from the tier's own textures (rule 4).
