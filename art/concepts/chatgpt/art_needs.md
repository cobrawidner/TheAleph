# SUBSTRATA art needs (beyond inventory icons)

Source: GDD v3, `data/*.json` and the code as built (2026-11-15). Every visual in `world/` and `ui/` is a placeholder shape today.
Production method per asset class is in `style_bible.md` ("ChatGPT limits and workarounds").

## Engine facts that fix the formats
- **Render size.** The game renders at a true 640x480 (`project.godot`), shown at 2x (1280x960) with `canvas_items` stretch. Every number
  below is in 640x480 pixels. Art is drawn 1:1 and never resampled in game.
- **Isometric projection.** 2:1 dimetric. A floor tile is a 64x32 diamond (`Iso.TILE_W/H`). Screen position = ((x-y)*32, (x+y)*16).
- **Walls** are blocks 56 px tall standing on a tile (`wall_block.gd`): a left face, a right face and a top diamond. **Doors** are 50 px tall (`door.gd`).
- **Actors.** The body is 34 px plus a ~7 px head, about 46 px to the crown at `body_scale` 1.0 (`actor.gd`). The click box is 28x52 (`room.gd`).
  - Per-monster scale (`monsters.json`): scuttlers and snappers 0.7–0.78, thralls 0.92–1.08, husks 1.0–1.1, Quartermaster 1.45, Foreman 1.35,
    Weak One 0.9, Chitterjaw 0.95.
- **Lighting** is per tile (`Room.update_light`), with no lights in the shader. Sprites must be lit "neutral": upper-left key, dark, no baked
  coloured light. The game darkens them by tile.
- **UI.** Inventory panel 296x304 at (334, 16), 29-px cells (`inventory_panel.gd`). Belt cells 29 px. Life and psi vials 24x92 with a 30x6 cap
  (`hud.gd`).
- **Anchors.** Sprite origin = the point on the floor under the actor or prop (the diamond centre). Sprites are drawn upward from there.

## Format conventions (all sprites)
- PNG, RGBA with **binary alpha** (no soft edges, D1-style). No outline. Graded with `post_v3.grade()` so everything shares one value range.
- **8 directions in D1 order:** S, SW, W, NW, N, NE, E, SE. One horizontal strip per animation per direction. Sheet = rows of directions,
  columns of frames, a fixed frame size and a fixed anchor (stored in a sidecar `<name>.json`: frame w/h, anchor x/y, fps, frames per anim).
- **Recolours.** Monster variants inside a family are palette or hue swaps of one sheet, as in D1. The tool does this, not ChatGPT.

---

## P0: Milestone 6 vertical slice (Workings levels 1–4, town, two bosses)

### 1. Player classes (3). Sheet per class per weapon class later; the slice needs one look each
| Class | Look | Frame | Anchor | Animations (frames) |
|---|---|---|---|---|
| Marine | colonial security trooper, powered armour, shield | 64x80 | (32, 72) | idle 8, walk 8, attack 12, block 4, hit 4, death 12 |
| Scout | survey ranger, light armour, rifle | 64x80 | (32, 72) | idle 8, walk 8, attack (fire) 12, hit 4, death 12 |
| Psion | Halcyon test subject, scarred, staff | 64x80 | (32, 72) | idle 8, walk 8, attack 12, cast 12, hit 4, death 12 |

8 directions each, so 8 rows per animation. Character height is about 46 px at the crown; the extra frame room is for weapon swings and
death sprawl. Class-select screen: one 200x260 portrait per class (painted, not a sprite).

### 2. Monster families used in the Workings (one base sheet each, variants by recolour)
| Family (ids) | Fantasy | Scale | Frame | Animations |
|---|---|---|---|---|
| Husk (husk, gaunt, swollen, black) | changed miner, shambling toward light | 1.0–1.1 | 64x80 | idle 6, walk 8 (slow), attack 10, hit 4, death 12 |
| Scuttler (×4) | small skittering pack thing, flees when hit | 0.7–0.74 | 48x48 | idle 6, walk 8, attack 8, hit 4, death 10 |
| Snapper (×4) | Scuttler kin with a hooked jaw (fallen AI) | 0.75–0.78 | 48x48 | as Scuttler |
| Drill-Thrall (×4) | dead miner animated by the hum, swings a mining tool | 0.95–0.97 | 64x80 | idle 6, walk 8, attack 10, hit 4, death 12 |
| Charge-Thrall (×4) | ranged thrall that throws blasting charges | 0.92–0.94 | 64x80 | Drill-Thrall set plus throw 10 |
| Thrall Overseer (×4) | bigger thrall with a foreman's rig | 1.05–1.08 | 64x88 | as Drill-Thrall |
| Lamp-Eater (GDD tier 1) | fast, fragile swarm (not in data yet) | ~0.6 | 48x48 | P1 |

### 3. Unique monsters (slice)
| Unique | Look | Scale | Frame | Notes |
|---|---|---|---|---|
| The Quartermaster | storeroom clerk grown huge, issuing rations to the dead; cleaver plus ration scanner | 1.45 | 96x112, anchor (48, 102) | full own sheet (the Butcher's role) |
| The Foreman | Deep Bore 7 shift boss, fused into his rig, PA horn | 1.35 | 96x112 | own sheet, plus a "raise husk" cast animation |
| The Weak One | a talking Specimen begging for mercy | 0.9 | 64x80 | own sheet (Gharbad-style); talk and cower |
| Chitterjaw | Scuttler chieftain | 0.95 | 64x64 | Scuttler sheet recoloured plus a crest overlay (as D1 recoloured Snotspill) |

### 4. Workings tileset (tier 1: sodium orange and rust; dark rock; mine and colony sublevels)
| Asset | Pixel format | Variants | How it is cut and assembled |
|---|---|---|---|
| Floor tiles | 64x32 diamond, binary alpha | 8 base plus 4 detail overlays (grate, cables, blood, rubble) | tool projects seamless top-down textures onto the diamond |
| Wall blocks | 64x88 (32 diamond top plus 56 faces), left and right faces separable | 6 straight, 2 corner, 2 broken | tool maps front-elevation textures onto the faces; the top cap is a darkened rock diamond |
| Wall "cutaway" | 64x88 low version, 16 px tall | 1 per wall type | used when a wall hides the player (D1 transparency stand-in) |
| Doors | 64x82 (50 tall) per axis, closed and open | 2 axes × 2 states × 2 styles (bulkhead, mine gate) | separate faces like walls; open state shows the door slid into the frame |
| Stairs and lift | down: 64x48 hole into the diamond; up: 64x76 lift cage | down, up, town lift | single props |
| Containers (`levels.json`) | ≤ 64x64, anchor at the floor centre | locker, supply cabinet, strongbox, cargo crate, fuel drum, body bag; each closed and opened (crate/drum broken) | single props via the icon pipeline |
| Monoliths (24 named) | 48x80, anchor (24, 72) | 1 shared base plus 24 surface treatments (hollow, murmuring, twitching ...); used and inert states | base sprite plus per-name overlay; ChatGPT does the overlays as one sheet |
| Pools (4) | 64x40 diamond-ish puddle plus glow | biogel spring, psi-spring, black pool, weeping pool | top-down textures projected; glow as a separate additive layer |
| Decor and corpses | ≤ 64x48 | corpse ×4, rubble ×4, cable coils, ore carts, drill rigs, lamp posts (sodium), PA horns, ration crates, the storeroom "issue" counter | single props via the icon pipeline |
| Quest set pieces | props as above | storeroom shelves and rows of seated dead (Quartermaster), Deep Bore 7 drill head (Foreman), canteen sign on the wall (quest) | props |
| Ground items | ≤ 32x24 lying on the floor | one per item family (16) plus gold piles (3) | icon pipeline at ground scale, rotated to lie in iso |

### 5. Town: Kessler's Reach (`town.json`: 30x44 tile map; `#` wall, `.` floor, `~` void)
| Asset | Format | Notes |
|---|---|---|
| Regolith floor, walkway plating, dome floor | 64x32 diamonds, 8–10 variants | same projection tool |
| Habitat dome walls, prefab modules, lift shaft head | 64x88 wall blocks plus larger multi-tile props (lift frame 128x160) | ChatGPT does facade textures and props |
| Void edge (`~`) | 64x32 dark tiles fading to a starfield; the gas giant as a 640x480 parallax backdrop | backdrop is one ChatGPT painting, graded |
| Lamps, antennae, crates, the canteen, the Fabricator's bench, the Medic's bay, Crane's tent, the ARCHIVE terminal | props ≤ 128x128 | ARCHIVE is a terminal object, not a person |
| Townsfolk (8) | 64x80 frames, 8 dirs, idle 8 (talk 6 optional); the dying miner lies down (one 64x48 pose, death 8) | Bram Okafor, Dr. Nadia Reyes, Prof. Aldous Crane, Mags Delaney, Cpl. Dunn, Sister Ama, the dying miner; ARCHIVE is a prop |
| NPC portraits (dialogue) | 120x150 each | painted busts, 8 |

### 6. UI (`ui/`)
| Asset | Format | Notes |
|---|---|---|
| Inventory panel frame | 296x304 | worn steel and cracked glass; slot wells for head 58x58, body 58x87, hands 58x87, rings and amulet 29x29, 10x4 grid at (3, 184) |
| Character sheet, patterns book, quest log, store/dialogue panel | ~296x304 each (match the inventory) | same frame family |
| HUD bar | 640x~40 bottom band, belt wells 29x29 ×8 | plus the two vials |
| Vials | 24x92 glass plus a 30x6 cap; fill masks for red biogel and blue psi-fluid | glass highlight separate so the fill shows through |
| Cursor | 32x32 hand/pointer, 32x32 target reticle, item-held state | binary alpha |
| Fonts | not ChatGPT: a licensed bitmap or serif font, rasterised at 8/12/14 px | text stays engine-drawn |
| Title, class select, death and loading screens | 640x480 paintings | ChatGPT paintings, graded to the palette |

### 7. Spell and missile effects (`patterns.json`, `world/actors/*.gd`)
| Effect | Format | Frames |
|---|---|---|
| Ember lance (thermal bolt), arc spark, conduit bolt | 32x32 missile, 8 or 16 dirs | 6-frame loop plus 6-frame impact |
| Pulse burst | 96x48 iso ring | 10 |
| Threshold (wall) | 64x88 per tile segment | rise 6, loop 6, fade 6 |
| Mend, analyze (identify), recall portal | 64x96 portal loop; 48x64 overlays | 8–12 |
| Firearm muzzle flash and tracer, thrown charge, explosion | 16x16 / 32x32 / 64x64 | 3 / 4 / 10 |
| Hit sparks, blood spray (per monster family colour), death splats on the floor | ≤ 32x32 | 4–6 |

---

## Refresh 2026-11-22: what the game has grown into
Sources: `data/monsters.json` (112 entries), `data/levels.json` (3 tiers), `data/town.json`, `data/monoliths.json`, `CLAUDE.md`.
Every world visual (actors, walls, doors, props, effects) is still a placeholder primitive; only item icons are real art.

### Order of production (user, 2026-11-22)
1. **Proof:** one Husk, a Workings floor and wall set, the Quartermaster, plus the tools (puppet tool, tile projection tool). User judges before scaling.
2. Player classes (Marine, Scout, Psion).
3. Tier 1: Workings families and tiles (sections 2-4 above).
4. Tier 2: Halcyon Labs.
5. Tier 3: The Antechamber.
6. Town and townsfolk (section 5), then UI (6) and effects (7).

### Monster families as built (one base sheet each; variants are recolours by the tool, as in D1)
| Tier | Family (ids) | AI | Scale | Look |
|---|---|---|---|---|
| 1 | Husk (husk, gaunt, swollen, black) | zombie | 1.0-1.1 | dead miner in a torn coverall, shambling toward light |
| 1 | Scuttler / Snapper (8) | fallen | 0.7-0.78 | small skittering pack things; snappers have a hooked jaw |
| 1 | Drill-Thrall, Charge-Thrall, Thrall Overseer (12) | skeleton / skeleton_ranged | 0.92-1.08 | animated dead miners with tools; chargers throw blasting charges; overseers wear a foreman's rig |
| 1-2 | Lamp-Eater (lamp_eater, wick_gnawer, shadow_eater, bone_grinder) | scavenger | 0.8-0.86 | low, fast scavengers that go for light and corpses |
| 2 | Specimen (melee x4) and Spine Specimen / Spitter (ranged x4) | goat_melee / goat_ranged | 1.0-1.1 | escaped Halcyon test subjects, grafted, restrained, burnt |
| 2 | Security Drone (security, sentry, riot, night-watch) | skeleton_ranged | 0.75-0.81 | hovering colony security drones with a gun pod |
| 2 | Pale Researcher (researcher, analyst, doctor, director) | counselor | 0.95-0.99 | Halcyon staff in lab coats, changed; they cast and teleport |
| 2 | Cryo-Revenant (revenant, frost stalker, unseen, rime weaver) | sneak (fades) | 1.0-1.04 | thawed cryo sleepers, frosted, half-visible |
| 3 | Choir Acolyte (acolyte, penitent, blood penitent, elder) | gargoyle (turns to stone) | 1.05-1.12 | robed cultists who become statues to heal |
| 3 | Choir Chanter (chanter, ember, ash, high) | ranged_avoidance (magma) | 1.1-1.14 | cult singers casting fire |
| 3 | Deep One (deep one, spitter, matriarch) | ranged_avoidance (acid) | 1.0-1.06 | wet things from the glowing rivers |
| 3 | Geometry Wraith (geometry, angle, fractal, null) | rhino (charge) | 1.1-1.16 | wrong-angled shapes that charge and slam |

### Bosses (own sheets, 96x112 or larger)
| Boss | Tier | AI | Scale | Notes |
|---|---|---|---|---|
| The Quartermaster | 1 | butcher | 1.45 | storeroom clerk grown huge, cleaver and ration scanner (PROOF) |
| The Foreman | 1 | leoric | 1.35 | fused into his rig, raises husks |
| The Weak One | 1 | gharbad | 0.9 | talking Specimen; talk and cower poses |
| Chitterjaw | 1 | snotspill | 0.95 | Scuttler chief: recolour plus crest overlay |
| Warden-Unit SIGMA | 2 | sigma | 1.45 | security mech, arc bolts, shield phases |
| The Mad Archivist | 2 | zhar | 1.0 | archivist among the records |
| The Last Marine | 2 | lachdanan | 1.1 | a marine who held the line too long; talks |
| The Choirmaster | 3 | warlord | 1.5 | holds level 11 |

### Named random uniques (about 40: Pickhead Varro, Snipjaw, Weepsore ... Elder Ossian)
Recolours of their base family (`base` in monsters.json), done by the tool. A few big ones (scale 1.2-1.3: Bloatmouth, Steelgraft, The Obtuse Angle, The Last Corner) may need a bigger frame.

### Tilesets
| Tier | Generator | Needs |
|---|---|---|
| 1 Workings | rooms, pillars | rock and steel-plate floors, shored rock and corrugated-panel walls, bulkhead and mine-gate doors (section 4) |
| 2 Halcyon Labs | lab grid, long halls, many doors, cryo rows | sterile tile floors (dirty white, cyan light), clean panel walls gone wrong, lab doors, cryo pods (a row prop, open/closed/broken), terminals (log set pieces), SIGMA's vault |
| 3 Antechamber | caves, chambers, repeated pillared galleries with inscribed tablets, glowing fluid rivers with bridges | alien stone floors and cave walls, gallery pillars, tablets (abstract glyphs), a fluid tile (animated glow), bridge tiles, the Choirmaster's hall |

### Town, monoliths, containers (unchanged in kind)
- Townsfolk: Bram Okafor (fabricator), Dr. Nadia Reyes (medic), ARCHIVE (a terminal prop), Prof. Aldous Crane, Mags Delaney (canteen), Cpl. Dunn, Sister Ama (comms), the dying miner. Transit lift to levels 5, 9 (13 later).
- Monoliths: 24 named (hollow ... starving) plus 4 pools (biogel spring, psi-spring, black pool, weeping pool).
- Containers: locker, supply cabinet, strongbox, cargo crate, fuel drum, body bag (closed and opened/broken).

## Later (tier 4 and beyond)
- Dreaming Flesh tileset (red/violet); Dream Knights, Outer Hierophants, Spawn of the Sleeper; Dr. Ilse Varga and the Sleeper's Avatar.
- Weapon-class variants of the player sheets (D1 swapped the body sheet per weapon class and armour weight).
- Two cinematic still sequences (intro and ending) at 640x480.

### Tier 4: the Dreaming Flesh, levels 13-16 (coordinator 2026-11-23; produce after Tier 3, before town)
Palette: deep red and violet; walls and floors of living tissue.
| Actor | Role (D1) | Notes |
|---|---|---|
| Dream Knights | Black Knight | heavy armoured melee |
| Outer Hierophants | Counselor | robed void casters |
| Spawn of the Sleeper | Succubus | ranged void throwers |
| Dr. Ilse Varga | boss | human scientist turned cult leader |
| Her two Spawn sisters | uniques | one red, one dark green (recolours of Spawn) |
| The Sleeper's Avatar | final boss | body scale 1.9 |
Fixtures: pulsing nerve cluster (and torn), colonist's face pressed out of a wall, Halcyon crate/vehicle half-sunk in tissue.
Icons: gold_seal (gold-sealed medical serum, quest item; borrows stat_serum for now); unique_sealed_helm "The Last Watch"
(relic helm in D1 Veil of Steel's role, a novel design, not the base sealed helm).

---

## 2026-12-04 D1 research additions (art director; see `art/concepts/d1_art_research.md`)
Implied by the D1 research recommendations (the code side is a proposal to the coordinator). Same conventions as above: binary alpha,
upper-left key light, lit neutral, graded with `post_v3.grade()`. Lit/dead pairs share one drawing, and "lit" adds only the glowing part.

### Fixed tier lamps (rec L2: 4-8 per level, about half dead)
| Asset | Pixel format | Variants | How it is cut and assembled |
|---|---|---|---|
| Workings caged sodium wall lamp | wall-mounted prop ~20x28 on the 56-px face, L and R | lit, dead | props.py, mirrored for R; anchor on the wall face |
| Labs ceiling light panel (fallen-light floor decal) and emergency strip lamp | 64x32 decal; strip ~24x16 wall prop L/R | lit, flickering-dead, dead | decal via tile_project; strip via props.py |
| Antechamber brazier (candles already exist) | <= 32x40 | lit (3 frames), cold | props.py, frames side by side like burn_barrel |
| Flesh wall "lantern" growth (nerve_cluster_pulse exists) | wall prop ~24x32 L/R | lit, dead | props.py |

### Themed rooms (rec A1: D1 themes.cpp kits; only the burning ones give light)
| Asset | Pixel format | Variants | How it is cut and assembled |
|---|---|---|---|
| Last Shift: burn barrel (reuse town burn_barrel), seated dead (exists) | - | reuse | - |
| Vivisection restraint frame, instrument tray (Labs) | <= 48x56 | 2 each | props.py |
| Husk shrine figure: a husk kneeling to a wall (prop) | <= 40x48 | 3 poses | props.py |
| Choir pyre (Antechamber) | <= 48x64 | lit (3-4 frames), burnt out | props.py, frames side by side |
| Suit rack, a hardsuit on a stand (tiers 2+) | <= 40x60 | intact, looted | props.py |
| Armoury weapon locker or rack (tiers 2+) | <= 48x56 | full, looted | props.py |
| Growth vat (Flesh, D1 cauldron) | <= 56x56 | 1 plus a 4-frame bubble loop | props.py |
| Treasure cache, colony strongroom shelf | <= 48x56 | 1 | props.py |

### Level kit (recs A2, A3, A5)
| Asset | Pixel format | Variants | How it is cut and assembled |
|---|---|---|---|
| Second floor set: Labs grating, Antechamber packed silt, Flesh bone plate | 64x32 diamonds | 6 + wear each | tile_project.py, as the existing sets |
| Arch (open) and grille (barred: sight passes, feet don't) wall pieces | 64x88, low 64x48, L and R | 2 kinds x 4 tiers | tile_project.py faces plus cut-out opening |
| TEST ONLY: tall back wall, wall_rock at 88 px | 64x120 | 6 | tile_project.py; judge in tests/art_shot before any more |

### Tool work, no new ChatGPT art (recs S1, S2, C1, C2)
- Re-render actor sheets with death 16 (standard), 20-24 (big and bosses), hit 6, attack 12; walk stays 8.
- Low-shade silhouette contact sheets (shade 15/6/3 on black) for every family.
- Optional master-palette quantize with light ordered dither (A/B first); a saturation-budget check per tier.

## NEW 2026-12-04 review additions (art director; see `art/concepts/review_2026-12-04.md`)
New asks from the in-game review. They take priority over the rest of the 2026-12-04 D1 list above, in the order given.

| # | Asset | Pixel format | Variants | How it is cut and assembled |
|---|---|---|---|---|
| R1 | **NEW (stand-in masks done 2026-12-05: art/concepts/glow/). Glow layers for lit fixtures** (`<prop>_glow.png`: only the bulb, flame, screen or fluid, drawn unshaded by the engine, review 2.1). First cut from the stand-ins: workings lamp_post, labs floodlight, caves candles, flesh orb_stalks, town burn_barrel, archive lamp, reading console. Then every new lit prop ships with one. | same frame and anchor as the prop | 1 per lit state (flame props: 1 per frame) | mask cut from the prop in my tools; binary alpha |
| R2 | **NEW (procedural v2 done 2026-12-05: art/concepts/world/workings/floor_plate_v2/). `floor_plate` redo (Workings):** cold grey oiled deck steel, mean about (60,60,58), saturation 0.10 or less, heavy dark seams, bolt heads, rust only in the seams. Replaces the current set (same colour as floor_rock; 00=03 and 01=02 are duplicates). | 64x32 diamonds | 6 unique (mean L within ±2) + 2 wear | tile_project.py; new mean-match check |
| R3 | **NEW. Plate-to-rock sill strips:** a thin steel edge where a plated room meets rock. | 64x32 decal, edge only | 4 orientations x 2 | tile_project.py edge mask |
| R4 | **NEW (variant of themed items 9 and 10).** Suit rack and weapon locker in two looks: colony (Workings and Labs) and overgrown (Antechamber and Flesh: the same rack grown over), so the all-tier themes stop using Workings props. | <= 40x60 / <= 48x56 | 2 looks x (full, looted) | props.py |
| - | **Re-prioritised** (no change to the specs above): suit rack, weapon locker, Choir pyre, growth vat (its fluid gets an R1 glow layer), kneeling husk (match the living husks' palette and scale so the player can't tell which will rise), Workings caged wall lamp. | | | |

Tool work, no new ChatGPT art: C1 v2 in `tools/ramp_palette.py` (hand-seeded accent ramps, 4 per tier, chroma-weighted
matching; contrast-scaled dither; Bayer against error-diffusion A/B; quantize from untouched sources only; Workings
first). A floor-variant mean-match check (within ±3%) for every floor set.

### Phase 3 status (2026-12-05)
- Labs second floor (item 13): done procedurally, world/labs/floor_grating/. Antechamber silt and Flesh bone plate:
  prompts P3-D1/D2, cut by tools/theme_props_2.py.
- Overgrown armoury (R4): prompts P3-A1..A4. Labs and Flesh level lamps: P3-B, P3-C. Vivisection props: P3-E1.
- Still open: sill strips (R3), Antechamber brazier (low), arches and grilles (A3), signature set-piece props (A4).
