# Why Diablo 1 looks the way it does, and what THE ALEPH should take from it

Art director research, 2026-12-04. Sources are linked on each point. I quote at most one short phrase per source and
paraphrase the rest. Anything marked **[judgment]** is my own reading and is not stated by a source. Reddit was not used.
Some pages refused automated reading (PC Gamer article bodies, Destructoid, TechSpot, Fast Company, diablowiki.net). Where a
claim reached me only as a search-result excerpt, it is marked **(via search excerpt)** and should be treated as weaker.

---

## 1. Findings

### 1.1 Lighting is the look

- **The light is a 16-step lookup on the palette, not a multiply.** DevilutionX builds 16 "gradually darker" translation
  tables over the 256-colour palette. Each table moves every colour further along its own colour ramp (the palette is
  cut into ramps of mostly 16 entries, some 8). A colour that runs off the end of its ramp, or is white, becomes black.
  The last table (shade 15) is forced to pitch black. So darkening lowers value *and* moves along hand-made ramps, and the
  edge of the light is true black, not a dim version of the lit colour.
  [DevilutionX `Source/engine/light_tables.cpp`](https://github.com/diasurgical/devilutionX/blob/master/Source/engine/light_tables.cpp);
  constants `LightsMax = 15`, `NumLightingLevels = LightsMax + 1`, `MAXLIGHTS 32` in
  [`Source/engine/lighting_defs.hpp`](https://github.com/diasurgical/devilutionX/blob/master/Source/engine/lighting_defs.hpp).
- **The falloff is linear in 15 steps.** For a light of radius r, `maxDistance = (r + 1) * 8` sub-tile units and the
  darkness ramps linearly from 0 at the source to 15 at that distance. THE ALEPH's `1 - d/(r+1)` floored to 15 steps
  matches this. Hellfire's Crypt and Nest levels use a quadratic curve instead, keep their lava palette entries at full
  brightness at every shade, and are never fully black. Same file.
- **The light origin moves in sub-tile steps.** Lights carry an offset in 1/8-tile steps, and the distance table is
  built for every sub-tile offset, so the pool slides with the hero instead of jumping a tile at a time.
  [`Source/lighting.cpp`](https://github.com/diasurgical/devilutionX/blob/master/Source/lighting.cpp).
  Brevik's own account: lighting first changed only when the hero crossed a grid square. Doron Gartner rewrote it to
  update when the hero moved a couple of pixels, and Brevik credits that with a large gain in atmosphere.
  ([Destructoid, "The origin of Diablo"](https://destructoid.com/?p=133242), via search excerpt; the talk itself is
  [GDC 2016 "Classic Game Postmortem: Diablo"](https://gdcvault.com/play/1023469/), video page at
  [Game Developer](https://gamedeveloper.com/design/video-i-diablo-i-a-classic-game-postmortem)).
- **Light sources are few, fixed in radius, and nearly all steady.** In `AddObjectLight` story and Hellfire candles get
  radius 3. Cathedral wall lights (`OBJ_L1LIGHT`), the skeleton-room fire, candles, book candles and burning crosses get
  radius 5. Wall torches get radius 8. The only object whose light animates is the flame trap: its light starts at
  radius 1 and follows the burst's animation frame.
  [`Source/objects.cpp`](https://github.com/diasurgical/devilutionX/blob/master/Source/objects.cpp).
- **Spells and projectiles carry light.** Firebolt, fireball, magma ball, holy bolt, bone spirit and big explosions carry
  radius 8. Charged bolt carries 5 and lightning 4. Fire wall pulses through radii 2 to 12 as it rises. A fireball's light
  follows its impact animation, and a berserked monster gets its own light.
  [`Source/missiles.cpp`](https://github.com/diasurgical/devilutionX/blob/master/Source/missiles.cpp).
  [judgment] This is a big part of D1's drama: a firebolt flies off into the black and lights the corridor as it goes,
  and you see what was waiting there.
- **Cathedral levels scatter 5–10 decorative lamps.** [Boris the Brave, "Dungeon Generation in Diablo 1"](https://boristhebrave.com/2019/07/14/dungeon-generation-in-diablo-1).
- **Darkness hides threat and turns it into silhouette.** Pixel artist Arne Niklas Jansson notes that the light radius
  turns distant monsters into dark shapes, and that D1's chiaroscuro look comes from strong black shadows and terrain
  self-shadowing. He argues that low readability is part of the design, closer to Lovecraft's unseen evil than a flaw.
  He also wants ground items findable only inside the light.
  [androidarts.com, "Diablo"](https://androidarts.com/diablo/diablo.htm) (2011).
- **Palette cycling is the only "animated light" in the art.** Caves rotates palette entries 1–31 every update. The Crypt
  rotates lava (1–15, every other update) and glow (16–31). The Hive rotates bubbles and waves on every third update.
  Fades to and from black run through the palette (`PaletteFadeIn` / `PaletteFadeOut`), and the brightness option is a
  quadratic curve on the palette, not a lighting change.
  [`Source/engine/palette.cpp`](https://github.com/diasurgical/devilutionX/blob/master/Source/engine/palette.cpp).
  Boris the Brave calls the animated Caves lava one of the most striking sights in the game (link above).
- **Vision and lighting share the ray cast.** `DoVision` casts rays, stops at light-blocking tiles, marks tiles explored
  for the automap, and records which wall groups to draw transparent (`TransList`) when the hero is behind them.
  [`Source/lighting.cpp`](https://github.com/diasurgical/devilutionX/blob/master/Source/lighting.cpp).

### 1.2 Palette and colour discipline

- **One palette, somber and grey.** Phil Shenk, a Diablo II artist, wrote that D1 used one palette for all its art, which
  is where the somber, grey look comes from, and that this was both cool and limiting.
  [Phil Shenk on X](https://x.com/pshenk/status/1371815097576914946) (via search excerpt).
  [judgment] Technically each dungeon type loads its own palette file. The point that matters is that tiles, monsters and
  effects on a level share one set of ramps, so they cannot clash.
- **Noise and dithering are part of the texture.** Jansson describes the dithering as a rich, film-grain texture and wants
  any redo to keep the noise. He calls the palette a colour grade that holds the art together.
  [androidarts.com](https://androidarts.com/diablo/diablo.htm).
- **Recolours are cheap but weak.** Jansson dislikes the palette-swapped monster tiers and would rather vary skeletons by
  equipment and level than by hue. Same page.
- **Keep the grey when remaking.** For the Darkening of Tristram in Diablo III, Blizzard pushed the colour palette toward
  D1's grey graveyard hues.
  [PC Gamer](https://www.pcgamer.com/diablo-3s-darkening-of-tristram-update-is-a-clever-homage-that-left-us-wondering-about-diablos-future)
  (via search excerpt).

### 1.3 Level art

- **The look came from X-Com.** Brevik says the look and technology started as a screen grab of X-Com, with the same
  square tile basis.
  [GameBanshee, "David Brevik on the Making of Diablo"](http://www.gamebanshee.com/kuuqu).
- **Tall pieces on a 64x32 diamond.** A level square is 64x32. Dungeon, Catacombs, Caves, Nest and Crypt pieces hold 10
  32x32 frames and Town and Hell pieces hold 16.
  [d1-file-formats, MIN/TIL](https://github.com/savagesteel/d1-file-formats/blob/master/PC-Mac/MIN-TIL.md) (via search excerpt).
  [judgment] Ten frames in two columns allow a piece up to 160 px tall, so D1's walls can stand several times the hero's
  height. That is why it needs see-through walls, and it is much of the cramped, closed-in feeling.
- **Variety comes from substitution with spacing.** A typical level uses over a hundred tiles. Common floors and flat walls
  have the most variants, and a substituted variant is never reused too close to itself. "Minisets" find-and-replace
  patterns add fixes, stairs and variation.
  [Boris the Brave](https://boristhebrave.com/2019/07/14/dungeon-generation-in-diablo-1).
- **Openings are varied.** Cathedral dividing walls are a quarter arches, a quarter arches with bars, and the rest solid.
  The central rooms get free-standing columns and the central hall a colonnade. Caves walls are rough and wobbly, and
  theme rooms there are fenced with wood. Same article.
- **Each stage has its own generator and its own feel.** Cathedral looks deliberate partly because room dividers are thin,
  since opposing walls are not generated. Same article.
- **Floors can still get monotonous.** Jansson says one big floor chunk per level identifies the level but looks
  monotonous, and asks for more floor variation and room types.
  [androidarts.com](https://androidarts.com/diablo/diablo.htm).
- **Special places are authored chunks or themed rooms.** Set pieces (the Butcher's Den is the example) are pre-made chunks
  pasted into a random level, one per level. Theme rooms are walled rooms with a door and a preset kit of objects.
  [Boris the Brave](https://boristhebrave.com/2019/07/14/dungeon-generation-in-diablo-1).
  DevilutionX has 17 themes: barrel, shrine (with candles), monster pit, skeleton room (skeleton fire, banners), treasure,
  library (book candles, bookcases), torture, blood fountain, decapitated bodies, purifying fountain, armour stand, goat
  shrine, cauldron (Hell only), murky fountain, tear fountain, burning cross, weapon rack. Each has its own stage limits,
  and most fountains, stands and racks are one per level.
  [`Source/levels/themes.cpp`](https://github.com/diasurgical/devilutionX/blob/master/Source/levels/themes.cpp).
  Only the themes with fire or candles light their room (radius 5, from objects.cpp above).
- **Random levels are mostly rooms, corridors and monsters.** Jimmy Maher finds them thin next to hand-built dungeons.
  [The Digital Antiquarian, "Diablo"](https://www.filfre.net/2023/07/diablo/).

### 1.4 Sprites and animation

- **The sprites are pre-rendered 3D.** The team dropped claymation, built 3D models and rendered them to sprites. Blizzard
  sent two artists to set up a 3D pipeline and teach the Condor artists to model and animate.
  ([Stay Awhile and Listen excerpt on ModDB](https://www.moddb.com/news/stay-awhile-and-listen), via search excerpt;
  [Wikipedia](https://en.wikipedia.org/wiki/Diablo_(video_game)) for the claymation-then-3D-isometric change.)
- **Monsters are designed on paper first.** Michio Okamura worked by hand, and Erich Schaefer let artists draw freely,
  then combined the best parts of different sketches into one monster.
  [GamesBeat / David Craddock, "The perfect storm"](https://gamesbeat.com/the-perfect-storm-how-blizzard-north-channeled-chaos-to-design-the-original-diablo/).
  Okamura did the concept designs for most monsters, Diablo included.
  [Wikipedia, Michio Okamura](https://en.wikipedia.org/wiki/Michio_Okamura).
- **Frame counts: short walks, long deaths.** From
  [DevilutionX `monstdat.tsv`](https://github.com/diasurgical/devilutionX/blob/master/assets/txtdata/monsters/monstdat.tsv),
  columns stand/walk/attack/hit/death/special. The column order is my reading of the header.

  | Monster | Frame width | Stand | Walk | Attack | Hit | Death |
  |---|---|---|---|---|---|---|
  | Zombie | 128 | 11 | 24 | 12 | 6 | 16 |
  | Skeleton (axe) | 128 | 12 | 8 | 13 | 6 | 17 |
  | Fallen (spear) | 128 | 11 | 11 | 13 | 11 | 18 |
  | Scavenger | 128 | 12 | 8 | 12 | 6 | 20 |
  | Hidden | 128 | 16 | 8 | 12 | 8 | 24 |
  | Butcher | 128 | 10 | 8 | 12 | 6 | 16 |
  | Black Knight | 160 | 8 | 8 | 16 | 4 | 24 |
  | Succubus | 128 | 14 | 8 | 16 | 7 | 24 |
  | Diablo | 160 | 16 | 6 | 16 | 6 | 16 |

  Stand loops play slowly (rate 2–5) and the rest at rate 1.
- **Rigid, snappy motion is part of the feel.** Jansson calls D1's animation rigid and a bit stale but says it suits the
  grid. Without fancy idles the eye keeps scanning for threats, and overly smooth motion would feel wrong.
  [androidarts.com](https://androidarts.com/diablo/diablo.htm).
  Blizzard's own D1 homage played movement and combat animations at a lower frame rate on purpose.
  [PC Gamer](https://www.pcgamer.com/diablo-3s-darkening-of-tristram-update-is-a-clever-homage-that-left-us-wondering-about-diablos-future)
  (via search excerpt).

### 1.5 UI, sound and the whole

- **The UI is polished and stays out of the way.** Maher praises the care in every window, hotkey and mouse action, and
  singles out the automap as a transparent overlay on Tab rather than a separate screen.
  [The Digital Antiquarian](https://www.filfre.net/2023/07/diablo/).
- **Gothic means medieval Christian dread.** Maher puts the mood closer to *The Exorcist* and Bosch than to Tolkien, and
  calls the aesthetics "nothing short of masterful". Same article.
- **Sound carries half the atmosphere.** Uelmen used live instruments: twelve-string guitar for Tristram, and a heavily
  distorted electric guitar in almost every dungeon tune. He credits Glenn Stafford's monster and hero sounds with
  creating much of the game's atmosphere.
  [Game Developer, "Audio Content for Diablo and Diablo 2"](https://gamedeveloper.com/audio/audio-content-for-i-diablo-i-and-i-diablo-2-i-tools-teams-and-products).
  Forum players name the fit of music and art style as the reason no later game matched it.
  [AnandTech Forums thread](https://forums.anandtech.com/threads/why-arent-there-more-games-like-diablo-1-in-terms-of-atmosphere.2437315).

### 1.6 What remakes kept to "feel like Diablo"

- **The Darkening of Tristram (Diablo III, 2017):** a pixel filter over everything, the original camera angle, movement
  locked to 8 directions with no running, old-style animation and UI, and thinner, more repetitive sounds.
  [Gameranx](https://gameranx.com/updates/id/87256/article/all-16-levels-of-the-original-diablo-are-remade-in-new-diablo-3-dungeon/).
  It also got the greyer palette and lower-frame-rate animation (PC Gamer, above).
- **Diablo II: Resurrected:** the team said it was preserving the game, not fixing it. The original renderer runs
  underneath with a legacy toggle, and the new art was rebuilt from the originals so it would not feel like another game.
  [Inven Global](https://www.invenglobal.com/articles/15159/diablo-2-resurrected-devs-share-their-process-for-remaking-an-iconic-game-we-are-preserving-this-game),
  [TweakTown](https://www.tweaktown.com/news/77944/diablo-2-remaster-lets-you-swap-to-classic-visuals-at-any-time/index.html)
  (both via search excerpt).
- **A redo should keep D1's resolution and palette.** Jansson's view is that new assets should keep the old resolution and
  palette so they sit with the terrain, and that shadows, grain and closed, roofed spaces must survive.
  [androidarts.com](https://androidarts.com/diablo/diablo.htm).

---

## 2. Recommendations for THE ALEPH

The current state comes from the code and data as of today: `world/dungeon/room.gd` (per-tile light, `SHADE_STEPS` 15,
lamp radius 10, `update_light(center: Vector2i)` recomputed when the hero changes tile, uniques' radius-3 lights, archive
lamps and consoles, lair lights, fluid glow), `data/lairs.json` (a light per family, `light_tint` 0.85),
`data/levels.json` "archives" (lamp radius 5 `#ff9e3d`, tint 0.6), `art/game/world/<tier>/`, actor sheets from
`tools/puppet.py`, and `art/game/ui/`. I am the art director: everything outside `art/concepts/` below is a proposal for
the coordinator, not a change I made.

Priority: **P0** = biggest gain toward the D1 feel for the effort. **P1** = clear gain, more work. **P2** = experiment or polish.

### Lighting (`world/dungeon/room.gd`, `data/combat.json`, `data/patterns.json`)

| # | P | Recommendation | What it changes |
|---|---|---|---|
| L1 | **P0** | **Projectiles and spells carry light** (D1 missiles.cpp). Today a shot is hidden on unlit tiles (`missile.gd: visible = room.shade_at(tile) > 0`) and lights nothing, so a Scout's flare or an ember lance vanishes into the dark. Give each moving shot a transient light: ember lance / thermal and incendiary rounds radius 8, arc spark / charged-bolt types 5, conduit (lightning) 4. Threshold (fire wall) pulses through 2–12 as it rises, and blasts take radius = burst frame (fireball impact). Monster shots too. | A `light_radius` (and optional `light_color`) per kind in patterns.json, plus a transient light list in Room recomputed when a lit shot changes tile (the same path as `_add_unique_lights`). No new art. |
| L2 | **P0** | **A few fixed lights on every level, most of them dead.** D1 Cathedral places 5–10 radius-5 lamps, and Catacombs has radius-8 wall torches. THE ALEPH has fixed light only in archives, lairs and fluid, so ordinary rooms are dark even when nothing is in them. Per level, place 4–8 tier lamps on walls or floor at radius 5 (torch class 8 on tier 1 main halls), with about half of them dead (unlit art, no light). [judgment] Dead lamps say "the colony failed" and keep the lit ones precious. | A new `level_lights` block in levels.json per tier (count, radius, colour, dead fraction, art). Room places them like archive lamps. Art: section 3, items 1–4. |
| L3 | **P1** | **Sub-tile light origin** (Gartner's change, which Brevik singles out). Light from the hero's fractional position in 1/8-tile steps so the pool slides instead of snapping each tile. Keep the 15 steps and per-tile shading. Only the distance changes. | `update_light` takes a Vector2 centre and recomputes when the 1/8 step changes (or every 2–3 ticks while moving). Costs some CPU. Profile on the Caves first. |
| L4 | **P1** | **Darken like a ramp, not a dimmer.** D1's shade walks each colour down its ramp to black, and shade 15 is true black. `light_color()` multiplies by `lamp_tint * s * art_gain`. Add a canvas shader (or per-tier gradient LUT) that lowers saturation and slides hue toward the tier's shadow colour as shade falls, so dim tiles go toward one cold near-black instead of a dim copy of the lit colour. Keep `art_light_gain` 1.12 and add a D1-style brightness option (a quadratic curve applied globally) for players with dark screens, rather than raising the gain. | A shader parameter fed from shade, with one `shadow_color` per tier in levels.json. Options menu gains Brightness. |
| L5 | **P0** | **Coloured-light discipline.** D1's lights have no colour. All colour comes from the art (lava, blood, magic). THE ALEPH's coloured lights are a good addition, but lairs.json now has about 12 different hues, including magenta `#e05ad8` and violet `#b08cff`, at `light_tint` 0.85. [judgment, from Shenk's one-palette point and our style bible] Hold each tier to its accent (Workings sodium, Labs cyan, Antechamber green, Flesh red/violet) plus at most one "wrong" colour for the boss lairs. Lower lair `light_tint` to 0.55–0.6 to match the archives, and keep the lamp washing tint out up close (already done by `glow_tint`). | Data edits in lairs.json (`light`, `light_tint`, `by_tier`). No art. |
| L6 | **P2** | **Animate lights only for hazards.** In D1 only flame traps and fire walls change radius, and every lamp is steady. Keep fixed lights steady. Let traps (`WallTrap` firing), Threshold and explosions pulse. [judgment] One flickering dying lamp per tier as a set-dressing exception is fine. More than that cheapens it. | Rule for future light work. |
| L7 | **P2** | **Fluid is self-lit at full strength.** D1's Crypt and Nest keep lava entries fully bright at every shade, and Caves cycles them. Draw FLUID tiles in sight at shade 1.0 (the neighbours keep `fluid_glow` 0.6 falling off), so a river reads as a light source, not a lit floor. | Room shading for FLUID tiles. Art unchanged (`fluid_anim` already cycles). |
| L8 | **P1** | **Fade to black on level changes and death** (D1 PaletteFadeOut/In, about 0.25 s). I found no fade in `world/main.gd` or `ui/`. | A CanvasLayer black fade around stairs, lifts, recall and death. |

### Level art (`art/game/world/<tier>/`, `data/levels.json`, `data/lairs.json`)

| # | P | Recommendation | What it changes |
|---|---|---|---|
| A1 | **P0** | **More themed rooms with D1's kits, lit only by what burns.** Archives (D1 library) and lairs exist. Add these analogues, each with stage limits and a one-per-level cap as in themes.cpp: **Last Shift** (skeleton room: seated dead round a burn barrel, radius 5; Workings/Labs); **Vivisection Bay** (torture: autopsy table, gurneys, restraint frames; Labs; cold, no fire); **Husk Shrine** (decapitated: husks arranged facing a wall; Workings; dark); **Pyre** (burning cross: Choir pyre, radius 5; Antechamber); **Choir Altar** (goat shrine: altar plus acolytes; Antechamber); **Suit Rack / Armoury** (armour stand / weapon rack, one per level, not tier 1); **Growth Vat** (cauldron; Flesh only); **Treasure Cache** and **Pit** (monster pit: one item, many monsters). Fountains are already covered by pools and monoliths. | A themes block in levels.json generalising "archives". Art: section 3, items 5–12. |
| A2 | **P0** | **No repeat within 2 tiles, plus room-scale floor zones.** D1 never reuses a substituted variant too close to itself. Jansson's complaint is one floor per level. Add a spacing rule to the floor picker, and give rooms a second floor material from the tier's set while corridors keep the base (Workings already has floor_rock and floor_plate). | Floor picker in Room / `Art`. Art: a second floor set for Labs, Antechamber and Flesh (section 3, item 13). |
| A3 | **P1** | **Arches and grilles as well as doors.** D1 Cathedral room dividers are a quarter open arches and a quarter barred arches. Add per-tier arch and grille wall pieces. A grille blocks feet but not sight or light (like FLUID), so you see a lit room you can't yet reach. | New wall kinds in the generator and `WallBlock`. Art: section 3, item 14. |
| A4 | **P1** | **Every set piece gets one signature prop and one signature decal not used anywhere else.** D1 set pieces are authored chunks (the Butcher's Den). Check the Quartermaster issue room, Foreman's dig, SIGMA vault, Archivist, Last Marine and Choirmaster's hall against this rule. Gore and dressing concentrate toward the boss. | Audit plus small art (section 3, item 15). |
| A5 | **P2** | **Try taller back walls.** [judgment from the MIN format] D1 walls stand several times the hero's height. Ours are 56 px against a 46-px hero, which is less closed-in, and Jansson names closed, cramped crypts as part of the feel. Test 88-px variants of the walls the hero can never stand behind (back -x/-y edges), with front walls and the cut-away rule unchanged. Judge in `tests/art_shot.gd` before committing. | Art test only (section 3, item 16). Needs wall height per art set in `WallBlock` if adopted. |
| A6 | **P2** | **Light-only discovery of ground items.** Jansson asks that items be seen only inside the light, which is already true (hidden on unlit tiles). Keep it that way when Alt labels are pressed. Labels should not reveal items on dark tiles. | Check `main._layout_ground_labels`. |

### Actor sprites (`tools/puppet.py`, `art/game/actors/`)

| # | P | Recommendation | What it changes |
|---|---|---|---|
| S1 | **P0** | **Longer deaths and hits, same short walks.** D1 deaths run 16–24 frames (Hidden, Black Knight and Succubus 24), hits 6–8 and attacks 12–16, while walks stay 8. Ours: death 12 (scuttler 10, Foreman 16), hit 4, attack 10. Regenerate with death 16 for standard families, 20–24 for big ones and bosses, hit 6 and attack 12. Keep the frame rate low and the motion snappy, with no tweening or ease-in (Jansson; the Darkening of Tristram lowered frame rates on purpose). Bodies should end flat and stay readable on the floor. | puppet.py anim lengths in the configs. Re-render. No new ChatGPT art. |
| S2 | **P0** | **Silhouette test at low shade.** D1 monsters at the edge of the light read as dark shapes. For every sheet, render a contact sheet of S/W/N idle and attack at shade 15, 6 and 3 over black. If a family can't be told apart at shade 3 by outline alone, fix the outline (weapon, hunch, limb count), not the colour. | A check script in `art/concepts/tools/` (my workspace) and a gate in the art log. |
| S3 | **P1** | **Named uniques: overlay plus value shift, not a rainbow.** D1 recolours tiers, and Jansson finds that weak. For the ~40 named uniques, keep the recolour inside the tier palette (value and saturation, a small hue move) and give each one a silhouette mark (crest, extra growth, trophy, the Chitterjaw plan). The gold halo and radius-3 light already flag them. | recolour.py rules plus small overlay parts per unique. |
| S4 | **P2** | **Idle stays quiet.** D1 stand loops are 8–16 frames at a slow rate, with almost no motion. Keep idles subtle so motion means a threat. | Puppet idle amplitude. |

### Palette and grade (`art/concepts/tools/post_v3.py`, `tools/copy_art.py`)

| # | P | Recommendation | What it changes |
|---|---|---|---|
| C1 | **P1** | **One shared ramp set, quantized with light dithering.** D1's coherence comes from one palette of ramps. Its grain comes from dithering. Build a master palette (about 12 base ramps of 16 for browns, blue-greys, bone and oily black, plus 1–2 accent ramps per tier) and add an option to quantize every world and actor sprite to "base plus its tier's accents" with a light ordered dither, in my pipeline before copy_art. Compare A/B in `tests/art_shot.gd`. | A pipeline step in my tools. A/B before adoption. |
| C2 | **P0** | **Saturation budget audit.** Saturated colour only in light sources, psionics, blood, fluids, and item and UI accents (the style bible's rule, matching D1). Measure the share of saturated pixels per tier in an art_shot frame and flag props over budget. Lair colours are covered by L5. | A check script in my tools. Regenerate the offenders. |

### UI (`art/game/ui/`)

| # | P | Recommendation | What it changes |
|---|---|---|---|
| U1 | **P1** | **The lit circle is the brightest thing on screen.** [judgment] D1's panel is dark stone with two saturated orbs, and the play field's light pool is the focus. Check `hud_bar.png` and the panels: mean value below the lamp's full-lit floor, with the biogel and psi vials as the only saturated UI elements. Darken the frames where they compete. | Re-grade UI frames if needed. |
| U2 | **P2** | **Keep 640x480 and 4:3.** [judgment] Widening the view shows more of the dark around the light, which the light radius is balanced against. Never add widescreen without growing the darkness to match. | A rule, no change. |

### Sound and art

| # | P | Recommendation | What it changes |
|---|---|---|---|
| X1 | **P2** | **Every fixed light has a sound.** [judgment, building on Uelmen's credit to Stafford's sound effects] A burn barrel crackles, a sodium lamp buzzes, a Labs panel hums, a pyre roars, and a dead lamp is silent. The ear finds the light before the eye. | Short loops in `tools/make_sfx.py`, positional, tied to L2 and A1 fixtures. |

### Top 5, in order
1. **L1** projectile and spell light (P0, code only).
2. **L2** sparse fixed tier lamps, half dead (P0, small art).
3. **S1 + S2** longer deaths and hits, and the low-shade silhouette gate (P0, tool re-render).
4. **A1** D1-kit themed rooms lit only by what burns (P0, props).
5. **L5** coloured-light discipline: lair tint 0.85 to about 0.6, tier accents only (P0, data), then **L3** sub-tile light (P1).

---

## 3. Art needs these recommendations imply

Appended to `art/concepts/chatgpt/art_needs.md` under "2026-12-04 D1 research additions" in that file's table format.
Numbers below match those items.

| # | Asset | Pixel format | Variants | Rec |
|---|---|---|---|---|
| 1 | Workings caged sodium wall lamp | wall-mounted prop ~20x28 on a 56-px face, L and R | lit, dead | L2 |
| 2 | Labs ceiling light panel (floor decal of light fallen from above) and emergency strip lamp | 64x32 decal; wall prop ~24x16, L/R | lit, flickering-dead, dead | L2 |
| 3 | Antechamber candle cluster (exists: caves `candles`) plus a brazier | ≤ 32x40 | lit, cold | L2 |
| 4 | Flesh light: nerve cluster (exists: `nerve_cluster_pulse`) plus a wall "lantern" growth | wall prop ~24x32 L/R | lit, dead | L2 |
| 5 | Last Shift burn barrel (reuse town `burn_barrel`) and seated dead (exists) | — | reuse | A1 |
| 6 | Vivisection restraint frame, instrument tray | ≤ 48x56 | 2 each | A1 |
| 7 | Husk shrine: husk kneeling to a wall (prop, not an actor) | ≤ 40x48 | 3 poses | A1 |
| 8 | Choir pyre | ≤ 48x64, 3–4 frames of fire | lit, burnt out | A1 |
| 9 | Suit rack (hardsuit on stand) | ≤ 40x60 | intact, looted | A1 |
| 10 | Armoury weapon locker or rack | ≤ 48x56 | full, looted | A1 |
| 11 | Growth vat (Flesh cauldron) | ≤ 56x56 | 1 plus bubble loop 4 frames | A1 |
| 12 | Treasure cache (colony strongroom shelf) | ≤ 48x56 | 1 | A1 |
| 13 | Second floor set: Labs grating, Antechamber packed silt, Flesh bone plate | 64x32 diamonds, 6 variants plus wear | 3 sets | A2 |
| 14 | Arch and grille wall pieces per tier | 64x88 (low 64x48), L and R | arch, grille × 4 tiers | A3 |
| 15 | Signature set-piece props or decals where missing (audit first) | ≤ 64x64 | as found | A4 |
| 16 | Tall back-wall test: `wall_rock` at 88 px | 64x120 | 6 | A5 (test) |
| — | Actor re-renders: death 16–24, hit 6, attack 12 | existing frames | all families | S1 (tool only) |
