# ChatGPT image prompts: batch 1 (comparison test)

Paste the **style preamble** first, then one item prompt. Generate each item in a fresh request.
Save each result as `art/concepts/chatgpt/batch1/<slug>.png`.

**Aspect ratios.** Request 1024x1536 for portrait (2x3 cells) and 1024x1024 for square (2x2 cells).
The blast plate and riot shield are small shields that use a 2x2 cell in the game data, so they are square, not 2x3.

## Style preamble (prepend to every prompt)

> A single inventory icon for a dark sci-fi horror action RPG, in the style of late-1990s pre-rendered PC game inventory art: one object only, centred, filling most of the frame, on a plain pure-black background, seen in a slight three-quarter view and lit from the upper left with a faint cool rim light. The look is painterly but realistic, with believable worn materials (pitted metal, scuffed polymer, grimy cloth, dried blood, rust), a full range of values from deep black to small hard highlights, and a muted, desaturated palette. The mood is grim cosmic horror: industrial gear from a doomed mining colony slowly being changed by something ancient underground. No text, no lettering, no logos, no border, no frame, no UI, no shadow box, no background scenery, no cartoon or anime styling.

---

## 1. `visor`: Visor (helmet), square 1024x1024

> Item: a battered open-face colony helmet with a flip-down visor. A rounded grey-green composite shell with a wide face opening from brow to jaw, a dark padded lining visible inside, and a smoked, tinted visor flipped up above the brow on two steel hinge bosses at the temples. It has a worn leather chin strap with a small buckle hanging loose, scuffed and chipped paint, grime in the seams and a few dried blood flecks. Show the whole helmet at a three-quarter angle from slightly above. Square composition.

## 2. `blast_plate`: Blast plate (small shield), square 1024x1024

> Item: a crude improvised shield, a rough-cut rectangular steel plate with a welded handle. The plate is thick, slightly bent and hammered-dented, with torch-cut uneven edges, bolt heads in the corners, and a heavy steel grip bar welded across the front with lumpy weld beads at its feet. There are a few deep impact craters from gunfire, rust blooming from the scratches, and grime and dried blood. Make it look like something a desperate miner made in a workshop. Show the whole plate at a slight three-quarter angle. Square composition.

## 3. `riot_shield`: Riot shield (small shield), square 1024x1024

> Item: a clear polymer riot shield, a compact curved panel of smoky, scratched transparent polycarbonate with a thick black rubber edge trim. A dark grip is visible through the plastic behind it, along with a faded pale stencil band near the top, a spider-web crack radiating from one impact point, and scuff marks, grime and a smear of dried blood. The shield bows toward the viewer. Show it whole at a slight three-quarter angle. Square composition.

## 4. `hardsuit`: Hardsuit (body armour), portrait 1024x1536

> Item: a pressurised EVA hardsuit, shown as a standalone suit of body armour with no person inside and no helmet, front three-quarter view, full length from collar ring to boots. It has a bulky off-white hard torso shell, yellowed and chipped, with a steel neck ring and a chest control box with three small indicator lights. Black rubber accordion bellows sit at the shoulders, elbows, waist and knees, between hard shell segments. Coiled life-support hoses run from the chest unit down the sides, and the boots are heavy. Add a long gouge across the chest, scuffed paint showing dark primer, grime in every joint and dried blood. Portrait composition.

## 5. `void_plate`: Void-plate (body armour), portrait 1024x1536

> Item: an endgame suit of armour made of dark alien plates, shown standalone with no person inside and no helmet, front three-quarter view, full length. Overlapping curved plates of near-black, oily alien metal sit like a carapace over a dark red, wet-looking under-layer, and the plates do not quite agree on a centre line. Each joint between plates leaks a faint violet light. The left pauldron has grown noticeably larger than the right, and thin ridges of bone run up the chest. It feels ancient and not made for a human body, but still wearable. Keep it grim and restrained, not shiny. Portrait composition.

## 6. `unique_riot_armor_2`: unique Riot armour, strata variant (eyes), portrait 1024x1536

> Item: a unique version of colony riot armour, full black polymer riot plating shown standalone with no person inside and no helmet, front three-quarter view, full length. It has a ridged chest plate, overlapping abdominal bands, layered domed pauldrons, thigh and shin guards, straps and buckles. Keep this silhouette. This specimen was dug out of rock far older than the colony, as if it existed before anyone made it. The surface is leached of colour and crusted with pale mineral deposits, and something has grown into it: one small eye, half-lidded and sunk into a seam of the chest plate, with a slit pupil and a yellowed, bloodshot sclera. Wrinkled lids look like they are part of the armour. Two even smaller eyes peer from a joint near the hip, in an uneven cluster, never arranged as a face. There is a faint dark double outline, as if a second copy of the armour sits slightly out of register behind it. It should be subtle and unsettling, not cartoonish, with no googly eyes and no bright highlights. Portrait composition.

## 7. `unique_deflector_plate_2`: unique Deflector plate, strata variant (bronze), portrait 1024x1536

> Item: a unique version of a tall angled armoured shield. Two flat steel faces meet at a raised central spine like a chevron, with a dark steel rim, rivets and gouges. Keep this silhouette. This specimen was dug out of rock older than the colony, so the steel is leached of colour and mineral-crusted. Grafted onto it are parts from another age: a large hammered antique bronze boss with concentric engraved rings, green verdigris in its recesses, fixed over the centre of the face, and a curved fragment of an ancient bronze rim riveted over the top edge. It should look like it comes from a far older civilisation that was never human. There is a faint dark double outline, as if a second copy of the shield sits slightly out of register behind it. Portrait composition.

---

### Notes for the comparison
- Our Blender versions of these seven are in `art/concepts/out/v3/` (`helmets/visor.png`, `shields/blast_plate.png`, `shields/riot_shield.png`,
  `suits/hardsuit.png`, `suits/void_plate.png`, `suits/unique_riot_armor_2.png`, `shields/unique_deflector_plate_2.png`).
- If ChatGPT adds text, a frame or a background, re-ask with "plain black background, no text, single object" restated at the end.
