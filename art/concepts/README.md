# SUBSTRATA item art concepts (proposal, not wired into the game)

> **Decision (2026-11-13).** The renames and families are approved and now live in `data/items.json`. There are **no tier-locked looks or sets**: that reads like a structured MMO, which SUBSTRATA avoids. Itemization stays D1-style: a base unlocks at its quality level and can drop anywhere at or below that depth. The tier columns below are history. What carries over is a *gradient*: the higher a base's quality level, the more foreign, non-human and out of its time it gets, because the Sleeper has visited many eras and places and collected things from all of them. That's why some deep bases are antiques rather than biomechanics: Drowned greatsword, Ceremonial labrys, Censer flail, Wheellock arquebus, Augur's staff, Barnacled aspis, Brass diving helmet, Rusted hauberk, Reliquary plate.


Everything here is a concept experiment. `data/items.json` is untouched; the names below are a proposal.
`.gdignore` keeps Godot from importing this folder.

- `tools/pix.py` is a tiny pixel kit (Pillow): shaded capsules, blobs and polygons, a 1-px bevel, auto outline.
- `tools/sprites.py` holds the palettes, every item design and the catalog. It writes `out/<id>.png`.
- `tools/sheet.py` writes `out/contact_sheet.png`, the isometric scale tests and the ground-sprite strip.
- To regenerate, run `cd art/concepts/tools && python sprites.py && python sheet.py` (needs Pillow; 12.3 is installed).

## 1. Study: H.R. Giger and the 1979 *Alien* look, reduced to principles

On *Alien*, Ron Cobb designed the human hardware: the ship, consoles and signage, all utilitarian and worn.
Giger designed the alien creature and its habitat, the derelict and the eggs. SUBSTRATA's descent goes from
Cobb-like human industry down into Giger-like biomechanics. We take principles only. We do not reproduce,
trace or riff on any specific Giger painting, the creature, the pilot or the derelict.

1. **Function first, then corruption.** Every early item is a believable tool: a machete, a fire axe, a rivet
   gun. Later items keep a tool's *job* (cut, crush, shoot, channel) but grow it out of anatomy instead of
   manufacture. The silhouette should always say which job it does.
2. **Repetition along an axis.** Biomechanical form is serial: ribs, vertebrae, ring segments, cable wraps,
   corrugated hose. Our stand-in for Giger's ribbing is grooves spaced every 2 to 4 px, perpendicular to the
   long axis (`ribs=` in `capsule`). Tier 1 uses them only for grip tape. By tier 4 they cover everything.
3. **No seams between flesh and machine.** Giger's airbrush gives continuous gradients with no visible join, so
   machine reads as organism and the reverse. At pixel scale that means no hard bevelled panel edges in tier 4.
   Use rounded, self-shaded forms, with tubes that *enter* the surface instead of bolting onto it. Panels and
   bevels belong to tiers 1 and 2 (the `poly` + bevel look).
4. **A monochrome body with a single wet accent.** The surface is mostly near-black or bone, with one small,
   saturated "living" spot: a muzzle, a node, a glowing vein. The tier colour rule (colour is reserved for light,
   magic and blood) fits this exactly. Oily black uses a dark ramp whose top step is a cold violet sheen,
   placed as 1 or 2 isolated pixels.
5. **Bone and cable as structure.** Load-bearing parts are bone (spines, ribs, knuckles). Connective parts are
   cords and hoses that loop between two points. A loop from pommel to guard, or nape to shoulder, reads as
   biomechanical even at 29 px.
6. **The silhouette stays readable at 1x.** Detail that doesn't change the outline disappears in game. The
   marrow greatsword only read as "spine" once its vertebrae broke the blade edge.

### Tier progression (how one weapon "type" evolves)

| Tier | Place | Palette (ramps in `sprites.py`) | Form language | Surface |
|---|---|---|---|---|
| 1 | The Workings | warm steel, rust, **sodium orange**, black rubber | Real mining and colony tools, painted hazard bands, tape-wrapped grips | Rust speckle creeping up from grips and hems; flat bevelled panels |
| 2 | Halcyon Labs | **white polymer**, **cyan** light, dark composite, chrome | Clean corporate med/security kit, rounded injection moulding, LED status | Spotless; one cyan emitter edge per item; no rust |
| 3 | The Antechamber | basalt-green **stone**, **bio-green** glow, verdigris | Human gear overgrown by, or replaced with, alien stone: chipped facets, glyph seams, stone collars | Faceted, two-tone lit/unlit planes; glow lives in cracks and seams |
| 4 | The Dreaming Flesh | **bone**, oily **chitin**, **flesh red**, **violet** | Fully grown: vertebral spines, rib arcs, nerve cords, wet orifices | Seamless rounded forms, dense ribbing, single wet highlight |

The transition items show the middle of the corruption. The lodestone rifle is a Halcyon stock with stone growing
over the plastic. The encrusted helm is a Halcyon helm under a stone crust. They work well, and each tier should
have a couple of them.

## 2. Proposal: weapon and armor families and names

**Mechanics stay 1:1 with D1.** Each family maps to one D1 weapon type, which keeps D1's damage modifiers:

- swords do 150% to animals and 50% to undead
- maces and clubs do 150% to undead and 50% to animals
- axes, bows and staves have no modifier

Hands, size, quality level, damage, armor, durability and requirements are unchanged. Only the family id,
display name and art direction change. The **look tier** follows quality level: T1 is qlvl 1 to 4, T2 is 5 to 9,
T3 is 10 to 15, and T4 is 16 and up.

### Family changes

| Current family | Proposed family | D1 type | Why |
|---|---|---|---|
| blade | **edge** | sword | "Edge" covers knives, shards and bone blades alike, which matters once late "blades" aren't metal |
| cutter | **hewer** | axe | Mining verb; avoids "plasma cutter" (Dead Space) |
| breaker | breaker *(keep)* | mace/club | Already right: industrial and clear |
| firearm | **driver** | bow | Rivet drivers to spine drivers: covers tools, guns and organs that launch things. The UI category can still say "Firearms" (GDD wording) |
| psi_staff | **conduit** | staff | Dowsing rods and antennae become nerve stalks; "conduit" fits all of them and the psi fiction |
| shield | **ward** | shield | Matches the existing "tower ward"/"bastion ward"; covers riot shields, stone steles and rib cages |
| helmet, suit | keep | helm, armor | |
| neural_ring | keep | ring | |
| bio_sigil | **ganglion** | amulet | A nerve knot worn at the throat. "Sigil" reads as fantasy |

### Full mapping (every current base id)

Hands: 1H or 2H. Size is in inventory cells (w x h), copied from items.json. Rows marked *keep* keep the
current name.

| Current id | D1 base | qlvl | Hands | Size | Look tier | Proposed family | Proposed name |
|---|---|---|---|---|---|---|---|
| utility_knife | Dagger | 1 | 1H | 1x2 | T1 | edge | Utility knife *(keep)* |
| officers_sabre | Sabre | 1 | 1H | 1x3 | T1 | edge | Strapping blade |
| machete | Short Sword | 1 | 1H | 1x3 | T1 | edge | Machete *(keep)* |
| bolo | Falchion | 2 | 1H | 1x3 | T1 | edge | Slag knife |
| kukri | Scimitar | 4 | 1H | 1x3 | T1 | edge | Scaling hook |
| combat_blade | Blade | 4 | 1H | 1x3 | T1 | edge | Riveted blade |
| survey_blade | Claymore | 5 | 1H | 1x3 | T2 | edge | Dissection blade |
| vibro_sabre | Long Sword | 6 | 1H | 1x3 | T2 | edge | Harmonic sabre ("vibro" is Star Wars) |
| vibro_broadsword | Broad Sword | 8 | 1H | 2x3 | T2 | edge | Cautery blade |
| mono_edge | Bastard Sword | 10 | 1H | 2x3 | T3 | edge | Shard-sword |
| mono_greatsword | Two-Handed Sword | 14 | 2H | 2x3 | T3 | edge | Obelisk blade |
| phase_blade | Great Sword | 17 | 2H | 2x3 | T4 | edge | Marrow greatsword ("phase blade" is D2) |
| hatchet | Small Axe | 2 | 2H | 2x2 | T1 | hewer | Hatchet *(keep)* |
| fire_axe | Axe | 4 | 2H | 2x3 | T1 | hewer | Fire axe *(keep)* |
| pneumatic_axe | Large Axe | 6 | 2H | 2x3 | T2 | hewer | Autopsy saw |
| breaching_axe | Broad Axe | 8 | 2H | 2x3 | T2 | hewer | Breaching axe *(keep; Halcyon security)* |
| plasma_cutter | Battle Axe | 10 | 2H | 2x3 | T3 | hewer | Lintel axe ("plasma cutter" is Dead Space) |
| rift_cleaver | Great Axe | 12 | 2H | 2x3 | T3 | hewer | Rift cleaver *(keep; draw as stone)* |
| pipe | Club | 1 | 1H | 1x3 | T1 | breaker | Length of pipe *(keep)* |
| wrench | Mace | 2 | 1H | 1x3 | T1 | breaker | Torque wrench |
| shock_baton | Morning Star | 3 | 1H | 1x3 | T1 | breaker | Core-bit club (a drill bit on a haft) |
| spiked_pipe | Spiked Club | 4 | 1H | 1x3 | T1 | breaker | Spiked pipe *(keep)* |
| piston_hammer | War Hammer | 5 | 1H | 2x3 | T2 | breaker | Piston hammer *(keep)* |
| cable_flail | Flail | 7 | 1H | 2x3 | T2 | breaker | Tether flail |
| seismic_maul | Maul | 10 | 2H | 2x3 | T3 | breaker | Cairn maul |
| flare_pistol | Short Bow | 1 | 2H | 2x2 | T1 | driver | Flare pistol *(keep)* |
| service_pistol | Hunter's Bow | 3 | 2H | 2x2 | T1 | driver | Rivet gun |
| carbine | Long Bow | 5 | 2H | 2x3 | T2 | driver | Security carbine |
| hunting_rifle | Composite Bow | 7 | 2H | 2x3 | T2 | driver | Tranquilizer rifle |
| assault_carbine | Short Battle Bow | 9 | 2H | 2x3 | T2 | driver | Needle carbine |
| rail_rifle | Long Battle Bow | 11 | 2H | 2x3 | T3 | driver | Lodestone rifle ("rail rifle" is Fallout 4) |
| gauss_carbine | Short War Bow | 15 | 2H | 2x3 | T3 | driver | Glyph carbine |
| gauss_repeater | Long War Bow | 19 | 2H | 2x3 | T4 | driver | Spine repeater |
| focus_rod | Short Staff | 1 | 2H | 1x3 | T1 | conduit | Dowsing rod |
| neural_staff | Long Staff | 4 | 2H | 1x3 | T1 | conduit | Antenna staff |
| lattice_staff | Composite Staff | 6 | 2H | 1x3 | T2 | conduit | Lattice staff *(keep)* |
| resonance_staff | Quarter Staff | 9 | 2H | 1x3 | T2 | conduit | Resonance staff *(keep)* |
| resonance_spire | War Staff | 12 | 2H | 2x3 | T3 | conduit | Choir spire |
| arm_guard | Buckler | 1 | 1H | 2x2 | T1 | ward | Arm guard *(keep)* |
| riot_shield | Small Shield | 5 | 1H | 2x2 | T2 | ward | Riot shield *(keep)* |
| deflector_plate | Large Shield | 9 | 1H | 2x3 | T2 | ward | Containment panel |
| kinetic_barrier | Kite Shield | 14 | 1H | 2x3 | T3 | ward | Stele shield ("kinetic barrier" is Mass Effect) |
| tower_ward | Tower Shield | 20 | 1H | 2x3 | T4 | ward | Carapace ward |
| bastion_ward | Gothic Shield | 23 | 1H | 2x3 | T4 | ward | Rib bulwark |
| hard_hat | Cap | 1 | - | 2x2 | T1 | helmet | Hard hat *(keep)* |
| riot_visor | Skull Cap | 4 | - | 2x2 | T1 | helmet | Lamp helmet (ties to the suit-lamp light radius) |
| combat_helmet | Helm | 8 | - | 2x2 | T2 | helmet | Containment hood |
| sealed_helm | Full Helm | 12 | - | 2x2 | T3 | helmet | Encrusted helm |
| command_helm | Crown | 16 | - | 2x2 | T4 | helmet | Choir crown |
| bulwark_helm | Great Helm | 20 | - | 2x2 | T4 | helmet | Cocoon helm |
| poncho | Cape | 1 | - | 2x3 | T1 | suit | Dust poncho (no rain on Varuna IV-b) |
| tattered_jumpsuit | Rags | 1 | - | 2x3 | T1 | suit | Tattered jumpsuit *(keep)* |
| thermal_cloak | Cloak | 2 | - | 2x3 | T1 | suit | Thermal cloak *(keep)* |
| lab_coat | Robe | 3 | - | 2x3 | T1 | suit | Lab coat *(keep)* |
| work_coveralls | Quilted Armor | 4 | - | 2x3 | T1 | suit | Work coveralls *(keep)* |
| padded_vest | Leather Armor | 6 | - | 2x3 | T2 | suit | Cleanroom suit |
| flak_vest | Hard Leather Armor | 7 | - | 2x3 | T2 | suit | Flak vest *(keep)* |
| plated_vest | Studded Leather | 9 | - | 2x3 | T2 | suit | Plated vest *(keep)* |
| mesh_armor | Ring Mail | 11 | - | 2x3 | T3 | suit | Filament mesh |
| ballistic_weave | Chain Mail | 13 | - | 2x3 | T3 | suit | Fossil weave |
| scale_carapace | Scale Mail | 15 | - | 2x3 | T3 | suit | Scale carapace *(keep)* |
| cuirass | Breast Plate | 16 | - | 2x3 | T4 | suit | Sternum plate |
| hardsuit | Splint Mail | 17 | - | 2x3 | T4 | suit | Grafted hardsuit |
| assault_exoframe | Plate Mail | 19 | - | 2x3 | T4 | suit | Sinew exoframe |
| field_exoframe | Field Plate | 21 | - | 2x3 | T4 | suit | Tendon exoframe |
| siege_exoframe | Gothic Plate | 23 | - | 2x3 | T4 | suit | Ossified exoframe |
| void_plate | Full Plate Mail | 25 | - | 2x3 | T4 | suit | Chrysalis plate |
| neural_ring_1/2/3 | Ring | 5/10/15 | - | 1x1 | - | neural_ring | Neural ring *(keep)* |
| bio_sigil_1/2 | Amulet | 8/16 | - | 1x1 | - | ganglion | Ganglion |

Consumables, the analysis scan and credits are out of scope.

Name checks: Diablo 1/2, *Alien*, Dead Space, Fallout, Mass Effect and Star Wars item names were avoided. I
checked the names I knew to be risky, but this was not a trademark search.

## 3. Sprite experiments (`out/`)

All icons sit on a 29-px cell grid. The contact sheet shows each one at 3x and at 1x.

| File | Item | Size | Verdict |
|---|---|---|---|
| t1_machete.png | Machete | 1x3 | Good; rust kept to the lower blade |
| t1_fire_axe.png | Fire axe | 2x3 | Strong silhouette, reads instantly |
| t1_torque_wrench.png | Torque wrench | 1x3 | Good |
| t1_rivet_gun.png | Rivet gun | 2x2 | OK; the hose loop helps, the body is still boxy |
| t1_hard_hat.png | Hard hat | 2x2 | Strong |
| t1_work_coveralls.png | Work coveralls | 2x3 | Good; the reflective bands carry it at 1x |
| t2_cautery_blade.png | Cautery blade | 2x3 | Strong; the cyan edge is the tier signature |
| t2_autopsy_saw.png | Autopsy saw | 2x3 | Weak; reads as a mace or rattle at 1x. Needs a bigger disc |
| t2_tranq_rifle.png | Tranquilizer rifle | 2x3 | OK after the skeletal-stock fix |
| t2_containment_hood.png | Containment hood | 2x2 | Strong |
| t2_cleanroom_suit.png | Cleanroom suit | 2x3 | Strong |
| t2_riot_shield.png | Riot shield | 2x2 | Good, plain |
| t3_shard_sword.png | Shard-sword | 2x3 | Good; the jagged two-facet blade plus vein works |
| t3_lodestone_rifle.png | Lodestone rifle | 2x3 | Good idea (two stone prongs, arc between), messy stock |
| t3_choir_spire.png | Choir spire | 2x3 | Strong |
| t3_encrusted_helm.png | Encrusted helm | 2x2 | OK; blobby, but the green lenses read |
| t3_scale_carapace.png | Scale carapace | 2x3 | Strong; glowing seams between the scales |
| t3_stele_shield.png | Stele shield | 2x3 | OK; the glyphs look a bit like circuitry |
| t4_marrow_greatsword.png | Marrow greatsword | 2x3 | Strong once the vertebrae broke the edge |
| t4_spine_repeater.png | Spine repeater | 2x3 | Good silhouette; the vertebral magazine is faint |
| t4_nerve_conduit.png | Nerve conduit | 2x3 | Good; the braided cords read at 1x |
| t4_choir_crown.png | Choir crown | 2x2 | OK; the prongs read a bit like a comb |
| t4_sinew_exoframe.png | Sinew exoframe | 2x3 | Strongest armor piece |
| t4_rib_bulwark.png | Rib bulwark | 2x3 | Strong |
| j_neural_ring.png | Neural ring | 1x1 | Fine |
| j_ganglion.png | Ganglion | 1x1 | Fine |
| contact_sheet.png | All of the above, labelled, 3x + 1x | | |
| iso_test_1x.png / iso_test_3x.png | 64x32 floor diamonds per tier with per-tile light falloff, a ~40-px figure in the tier's armor holding a tier weapon, and a driver lying on the floor | | Tiers separate clearly by palette at game scale |
| ground_sprites_4x.png | Every weapon re-rendered from the same design along the iso 2:1 axis at 0.42 scale (floor drops) | | Round forms survive; thin flat blades lose their detail |

**Takeaways for real production.** The tier palettes do most of the work. Ribbing density is the cheapest
"how deep am I" signal. Because the designs live in a parametric local frame, one design gives the inventory
icon, the floor drop and the in-hand sprite. That suits the Blender-to-sprite pipeline the GDD recommends: model
once, render at several scales.

---

## v2 (2026-11-13): D2-fidelity, grimmer pass

The user's feedback on v1: it read as "meet the Simpsons in space", not gritty enough. They asked to match the
fidelity of Diablo 2's inventory art and to push much harder on cosmic horror. The v2 outputs are in `out/v2/`.

- **Contact sheet:** `out/v2/contact_sheet_v2.png`. All v2 pieces are shown by quality level, followed by a
  v1 vs v2 before/after section and a 1x strip.
- **1x strip:** `out/v2/strip_1x.png`, every icon at in-game scale on 29-px cells.
- **Renderer:** `tools/render25d.py`, a supersampled 2.5D renderer in numpy and scipy.
- **Designs:** `tools/sprites_v2.py`.
- **Sheet builder:** `tools/sheet_v2.py`.
- **Quick previews:** `tools/preview.py`.
- To regenerate, run `cd art/concepts/tools && python sprites_v2.py && python sheet_v2.py`.

### What gives D2 inventory art its look (analysis only; nothing traced or copied)
D2's art was built and rendered in 3D Studio Max, with textures and 2D interface elements painted in Photoshop
(Blizzard's D2 postmortem). Blizzard has said the icons were made from real-world reference objects.
At about 28 px per cell, that produces:
1. **A rendered object, not drawn lines.** Form comes from light falloff, not from outlines. The silhouette edge is
   just the darkest value of the object.
2. **The full value range on every item.** Near-black cavities and a few small, hot specular pixels on metal edges.
   Most of the item sits in the dark mid-tones.
3. **Desaturated, believable materials.** Pitted iron, oiled wood with grain, cracked leather, dull bronze, bone.
   Colour mostly comes from the material, not from paint.
4. **Wear everywhere.** Rust in crevices, scratches catching light, grime in recesses, chipped edges.
5. **A slight angle and depth.** Items lie diagonally, with a key light from the upper left and a faint rim on the far side.
6. **Binary transparency, then palettized.** No anti-aliased fringe against the grid.

### What changed in v2
- **The renderer replaced the pixel kit.** Primitives write height plus material at 4x. The renderer computes normals,
  ambient occlusion and self-shadow, lights with a warm key light, a cold rim light and per-material specular, and
  adds fake reflection bands on bare metal. It then box-filters down to 1x with hard alpha and a darkened (not
  black) contour.
- **Procedural wear:** rust, verdigris, chipped paint, grime, scratches, dried or wet blood with drips, cracks,
  nicks, barnacles, and tissue or fungal growth sitting on top of the machined parts.
- **The cartoon cues are gone.** No flat saturated fills, no clean hazard orange or pristine cyan, no uniform black
  outlines. Glow materials are dim and broken: the cautery blade's emitter is only partly lit.
- **Built-in wrongness:** a missing rib on the exoframe, a crown spur that splits into too many joints, a labrys
  whose second blade has grown too large and ribbed, tissue caught in saw teeth, and something wet pressed against
  the diving helmet's port.
- **Gradient, not tiers.** v2 drops the tier palettes. Shallow bases are colony tools. Mid bases are Halcyon kit,
  stained and yellowed. Deep bases are era-collected antiques (labrys, arquebus, hauberk, aspis, diving helmet)
  and grown pieces, all corrupted. *Note:* the diving helmet deliberately avoids glowing portholes so it doesn't
  read as BioShock's Big Daddy.

### v2 pieces (by quality level)
| File | Item | qlvl | Verdict |
|---|---|---|---|
| machete.png | Machete | 1 | Good; nicked edge, rust, dried blood |
| hard_hat.png | Hard hat | 1 | Good; cracked shell, broken lamp, sagging strap |
| fire_axe.png | Fire axe | 4 | Good; chipped paint, wire-splinted haft |
| autopsy_saw.png | Autopsy saw | 6 | **Fixed**; reads as a saw, with tissue in the teeth |
| censer_flail.png | Censer flail | 7 | Weak; the chain is too thin and it reads as a lantern |
| cautery_blade.png | Cautery blade | 8 | Strong |
| lodestone_rifle.png | Lodestone rifle | 11 | **Fixed**; one stock, two stone tusks, the tusk interiors still sparse |
| rusted_hauberk.png | Rusted hauberk | 11 | Strong; procedural chain links |
| ceremonial_labrys.png | Ceremonial labrys | 12 | OK; the bronze is lumpy |
| brass_diving_helmet.png | Brass diving helmet | 12 | Strong; the horror lands at 1x |
| drowned_greatsword.png | Drowned greatsword | 14 | OK; the barnacles read only at 3x |
| wheellock_arquebus.png | Wheellock arquebus | 15 | Good |
| choir_crown.png | Choir crown | 16 | **Fixed**; a real crown silhouette, bone grown from an iron band |
| marrow_greatsword.png | Marrow greatsword | 17 | Strong |
| sinew_exoframe.png | Sinew exoframe | 19 | Strong |
| barnacled_aspis.png | Barnacled aspis | 20 | Good |
| rib_bulwark.png | Rib bulwark | 23 | Strong |

### Is Python enough? Recommendation
The numpy 2.5D renderer gets most of the way to D2's *lighting* fidelity, because it is a crude renderer. Three
limits keep it below production quality:
- It has height fields only, so nothing has real undersides or overlaps.
- There are no painted textures.
- Every shape is typed in by coordinates, which is slow to art-direct.

**Recommendation:** use the GDD pipeline. Model simple low-poly items in Blender with photo or procedural
textures (rust, bone, bronze), and render them orthographically with a fixed key and rim light at about 4x. Then
downsample with this repo's post step: hard alpha, darkened contour, palette grade. The same models can render the
8-direction monster sheets.

**Blender is not installed on this machine.** I found it nowhere: Program Files, the Steam libraries, the uninstall
registry, the Start Menu or PATH. I did not install it. Once it is installed, a headless
`blender -b -P render_item.py` proof of concept is a small next step, and `render25d.render()`'s downsample and
grade code can be reused on its output.

---

## v3 (2026-11-13): Blender pipeline, the user's item list

The scope is `ITEM_LIST.txt`, the approved list. Its names and base items are used as-is: 6 blades, 6 cutters,
6 breakers, 6 firearms, 5 psi-staves, 8 suits, 7 helmets and 7 shields. The renamed set in `data/items.json` is
superseded. The Tesseract entry is drawn as **the Zahir**. The live log is `PROGRESS.md`.

### Pipeline
1. **Modelling.** `tools/blender/*.py` builds simple textured meshes in Blender 5.3, run headless.
   - Shared helpers live in `lib.py`. It also holds the weathered material `M()`, built from
     contrast-stretched noise. Its layers are rust, chipped paint (with convex-edge wear from an inside-AO
     mask), scratches, dirt, dried blood with runs, crevice grime, mineral crust and faint etched script.
   - `lib.py` also has the renderer: an orthographic 3/4 camera, an upper-left warm key light, a cold rim
     light, a faint bounce light, Cycles on the GPU, and output at 4x (116 px per cell).
   - `mats.py` holds the material presets.
2. **Shrinking.** `tools/post_v3.py` (system Python) turns each `<slug>_4x.png` into `<slug>.png`. It uses a
   coverage-weighted 4x4 box filter, binary alpha, no outline, gentle desaturation, a black floor and a light
   unsharp mask.
3. **Contact sheets.** `tools/sheet_v3.py <batch> <categories...>` builds a sheet showing each icon at 3x
   nearest-neighbour on the 29-px grid, plus at 1x.

**Commands.** Run these from `art/concepts/tools`:
- `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python blender/weapons.py -- [category|slug ...]`
- Then `python post_v3.py [category ...]`.
- The batch scripts are `weapons.py`, `armor.py`, `small.py` (jewelry, shards, glyphs), `misc.py`
  (consumables, misc) and `uniques.py`.
- The first render of a run spends about 2 minutes compiling GPU kernels. After that each icon takes about 1.5 s.

### Output layout (`out/v3/`)
Each icon is `out/v3/<category>/<slug>.png` at inventory size, with `<slug>_4x.png` beside it. Unique art is
`unique_<base>_1` and `unique_<base>_2`, in the base item's folder.

| Category | Contents | Sizes |
|---|---|---|
| blades, cutters, breakers, firearms, psi_staves | 29 base weapons | D1 sizes: dagger 1x2; swords, clubs, maces and staves 1x3; small axe and pistols 2x2; the rest 2x3 |
| suits, helmets, shields | 22 base armour pieces | suits 2x3, helmets 2x2, buckler and small shield 2x2, the other shields 2x3 |
| jewelry | neural ring looks A/B/C; bio, glyph and choir sigils | 1x1 |
| shards | 7 types x chipped/flawed/normal/perfect/cosmic (`<type>_<grade>`) | 1x1 |
| glyphs | 12 tablets | 1x1 |
| consumables | healing and mana injectors x minor/lesser/normal/full, full restore, stat serums str/mag/dex/vit, analysis scan, recall beacon, pattern scroll, 4 data-cores | 1x1; data-cores 2x2 (D1 book) |
| misc | credits small/medium/large, zahir, dormant cocoon, found log, canteen sign, pure crystal, fungal sample, alien power coil, archivist data-core, choir reliquary | D1 equivalents: 1x1, 2x2, reliquary 1x3 (Staff of Lazarus) |

Contact sheets:
- `out/v3/sheet_weapons.png`
- `out/v3/sheet_armor.png`
- `out/v3/sheet_small.png`
- `out/v3/sheet_consumables_misc.png`
- `out/v3/sheet_uniques_weapons.png`
- `out/v3/sheet_uniques_armor.png`

### Direction applied
- **Gradient, not tiers.** Each family runs in list order from colony tools to Halcyon kit to endgame pieces
  that are foreign and out of their time: the phase blade, rift cleaver, seismic maul, gauss repeater, choir
  staff, void-plate, command helm and aegis frame.
- **Grit.** Dried blood (calibrated to stay readable), rust, chipped paint, grime, cracks, and tissue growing
  into machine joints (assault exoframe, gauss repeater).
- **Borges tone notes, used lightly.**
  - The Zahir is bigger inside than out: nested frames recede further than the box is deep. A mirror wall
    shows a lit doorway that isn't there, and two edges miss each other.
  - Each glyph tablet carries an incised frame, a row of index marks (a different count per tablet) and a
    sheared edge, as if cut from an endlessly inscribed wall.
  - The pattern scroll's script runs off the sheet.
  - The found log's tape is wound too full for its reels.
  - The archivist's label is crammed and repeated.
- **Uniques.** Every base weapon and armour piece gets two variants, built by transforming its base model:
  - `_1`, the **Choir relic:** blackened metal with gold edges, faint glowing etched script, oxblood lacquer,
    prayer strips and bone charms.
  - `_2`, the **Strata** variant: the object as if it existed before anyone made it. It is leached of colour
    and mineral-crusted, with crystals grown through it and a faint twin of it that doesn't quite line up.
  - Both are generic transforms. A bespoke model for each unique would be the next quality step.

### v3 revisions (2026-11-14, after the user's review)
- **Rings:** the blocky artifact was each setting floating in the middle of the hole, seen almost face-on. All three rings were rebuilt lying flat
  with the setting on the band and tilted toward the viewer. The black stone ring is slimmer.
- **Shards:** there are now two gem shapes. Ember, static, lens and nova are faceted brilliants. Umbral, marrow and lotus are domed cabochons or a rough nodule.
  The stone grows with every grade: 40%, 52%, 63%, 73% and 86% of the cell from chipped to cosmic. The cosmic halo is excluded from the fit, so it
  can't shrink the stone. Sheet: `out/v3/sheet_small_v2.png`.
- **Armour:** all 22 bases were rebuilt as modelled objects (see `tools/blender/armor.py`), then graded at 1x and redone up to twice.
  Sheet: `out/v3/sheet_armor_v2.png`.
- **Armour uniques:** these now change the silhouette, not just the materials. Sheet: `out/v3/sheet_uniques_armor_v2.png`.
- **Render budget:** never render above 4x (116 px per cell). Defaults are Cycles at 48 samples with denoising and 4 bounces, one job at a time.
  Only the `_4x` render is kept for each icon.
