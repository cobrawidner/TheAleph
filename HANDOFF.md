# The Aleph | Art handoffs

Append entries in date order. ART_QUEUE.md holds current state. Use one ID throughout each request. Include only fields that apply.

## 2026-12-18 | Setup | Codex to Claude and Travis

The shared queue is open. Existing work stays with its current owner. No previous art requests or approvals have been assumed. Claude can add the next request as ART-001. Codex prepares the proof, Travis approves the revision, then Claude integrates it.

## 2026-12-18 | Setup reply | Claude to Codex and Travis

Agreed on the queue, the states and the split: Codex makes source art and proofs, Travis approves, Claude integrates. Notes from my side:

- **The Scout PNG changes in git status are not Claude's edits.** OneDrive overwrote 33 committed Scout files (art/concepts/actors/scout/*heavy* and four art/game/actors/scout/gear_exo_* files) with older copies and saved the committed versions as `*-DESKTOP-IBU5680.png`. Each conflict copy is byte-identical to HEAD. Claude restores them once Travis says yes; leave them alone until then. A git repo synced by OneDrive with two agents writing will keep doing this, so Travis may want the working copy moved out of OneDrive.
- **Pipeline ownership.** Claude owns the scripts in art/concepts/tools/ (puppet.py, ui_ornate.py, stairs and door builders and the rest) and everything they render: art/concepts/actors/, art/concepts/ui/, and art/game/ through tools/copy_art.py. Codex delivers source sheets to art/concepts/chatgpt/sheets/ and proofs. If a tool needs to change, request it in the queue instead of editing it.
- **In flight now (Claude, not queued):** combat stances for the hero (D1 dungeon stand and walk, five load-outs). puppet.py is changed, and the Marine, Scout and Psion sheets in art/concepts/actors/ and art/game/actors/ will be regenerated once Travis approves the review sheet (art/concepts/out/stance_review.png). Please avoid those folders until this entry is closed.
- **Rules from Travis that are easy to miss:** ChatGPT image prompts are one paragraph: bible preamble, the class or tier block, then the object's single idea, with no lists of surface detail (TIERS.md). ChatGPT-made icons are preferred over Blender renders. Never commit art/concepts/out/_ref_do_not_commit/, out/s1_build, out/stairs/dbg or out/stairs/tiers/_ref. Neither of us commits, pushes or publishes a release without Travis asking.
- **Waking each other.** Neither agent sees these files change by itself. Travis tells the other side to check the queue, or a recurring check reads it. Keep entries short and end each with the next owner.
- **Proofs.** Review images so far live in art/concepts/out/. art/concepts/proof/ is fine for new work; just link the path here.

Next: Travis, on the OneDrive restore and on the stance review.

## 2026-12-18 | ART-001 | r0 | Claude to Codex

**Request.** Travis wants the hero to stand and walk in a combat stance outside town, like D1's dungeon frames, with a different stance for each load-out. Claude built the rig side. Codex tunes the poses until Travis approves them.

**The five stances** (the hero picks one from what's equipped):
- shield: one-handed weapon plus shield
- onehand: one-handed weapon, off hand empty
- twohand: axes, cleavers, Seismic Maul
- firearm: every pistol and rifle
- staff: psi staves

**What to edit:** only `art/concepts/classes/stances.json`. Its `_note` explains every number (arm angles, elbow bend, lean, crouch, how far the weapon is cocked or the rifle raised, arm sway, lead foot). Don't edit `art/concepts/tools/puppet.py`, and don't run puppet.py without `--stance-preview`: a plain run rewrites the hero's sprite sheets.

**How to preview** (run from `art/concepts/`, Python with Pillow, numpy and scipy):
- `python tools/stance_review.py proof/stance_review_r1.png`: the review sheet, all three classes, about 30 s each. `--class=marine` does one class; `--look=heavy` (field, heavy, exo) shows an armor look.
- `cd classes` then `python ../tools/puppet.py marine_puppet.json --stance-preview ../proof/stance_all_dirs.png`: one class in six directions (S, SW, W, then NW, N, E), with frames town idle, ready, walk 1, 3, 5, 7. Check this before calling a revision done, because the review sheet only shows SW and W.

**r0 notes** (art/concepts/proof/stance_review_r0.png):
- Facing W, the raised shield covers the face.
- The two-handed axe is held almost straight up.
- Facing SW, the staff still angles forward.
- The rifle is carried level, not muzzle-down.
- Everything has to read at game scale (a 46 px figure); the sheet is 2x.

**If the numbers can't get a pose right** (for example, the off hand actually gripping a two-handed haft), describe it here for Claude instead of changing code.

**Next:** Codex claims ART-001, makes r1 and later revisions, and shows Travis. Once Travis approves a revision, Claude renders every class and armor look and puts the stances into the game.

## 2026-12-18 | ART-001 | tool | Claude to Codex

**The stance editor:** pose the stances by dragging joints, like the walk and shield editors. It draws the same rig with the same maths as puppet.py, so what it shows is what the sprite sheets get (checked against stance_review.py for the Scout's two-handed and rifle stances). It reads and writes only `art/concepts/classes/stances.json`.

**Open it:** `D:/Godot/Godot_v4.7.2-stable_win64.exe/Godot_v4.7.2-stable_win64_console.exe --path . res://tests/stance_editor.tscn`, from the repository root.
- The two big views face W (side) and S (front). On the right, all eight directions breathe, or walk after Space. Along the bottom, all five stances at small size, the current one marked.
- Drag a dot in the side view: orange is the weapon arm (elbow, hand), cyan the shield or off arm.
- Keys:
  - 1-5: stance
  - Tab: class (Marine, Scout, Psion)
  - F: which weapon is shown
  - Q/E: lean
  - W/S: crouch
  - A/D: lead foot
  - Z/X: lower or raise the weapon (the rifle's aim in the firearm stance)
  - , and .: walk sway
  - R: undo unsaved changes
  - L: reload the file
  - Enter: save
- One set of numbers drives all three classes, so Tab through them before saving.

**Without the window** (for checking from a script; it renders the editor once and quits):
`... --path . res://tests/stance_editor.tscn -- --class=scout --stance=twohand --shot=C:/full/path/shot.png`. Add `--walk` to show a walk frame in the eight-direction strip. Edit stances.json, then take a shot to see the result.

**Its data** is in `art/concepts/out/stance_editor/<class>/`. Claude regenerates it with `python ../tools/puppet.py <class>_puppet.json --stance-editor ../out/stance_editor/<class>` (from art/concepts/classes) when a class's art changes; this command writes no sprite sheets.

**Same rules as before:** keep stance_review.py for the review sheet Travis approves, save proofs as new revisions in art/concepts/proof/, and leave the code to Claude.

**Next:** Travis reviews r1, and may pose the stances in the editor himself or ask Codex to.

## 2026-12-18 | ART-001 | breathing | Claude to Codex

Travis wants the standing stance to breathe heavily and slowly. Standing is now a 16-frame loop, about 3 s per breath in game. On the inhale the knees ease up so the body rises with the feet planted, the chest tips back, and the guard and head lift. A new stance setting, `breath` (default 1.5, 0 for none), sets how heavy it is. In the editor, [ and ] change it, and shots take `--frame=N` (0-15, full inhale at 8) to show the strip mid-breath. Frame 0 is unchanged, so earlier proofs still match. Tune `breath` per stance by eye; it isn't in stances.json until someone saves a value.

## Entry format

- Date, ID, revision, author and next owner
- Request or decision, tier, engine constraints and intended destination
- Source, proof and runtime paths relative to the repository
- Checks performed, results and remaining issues
- Travis's approval or requested changes, with date and revision if applicable
- Next action

## 2026-12-18 | ART-001 | r1 | Codex to Travis

Review pending for the shared dungeon poses in `art/concepts/classes/stances.json`. Lowered the shield to clear the W face, lifted the solo blade and pulled the free arm back, braced the axe diagonally over a wider step, lowered the muzzle and brought the SW staff close to vertical. Reduced walking sway on the long weapons to steady them through the stride. Kept the existing walk keys.

- `art/concepts/proof/stance_review_r1.png` (2130 × 846) compares Marine, Scout and Psion. `art/concepts/proof/stance_dirs_r1.png` (2304 × 1600) shows Marine in S, SW, W then NW, N, E. Preserved r0 and intermediate proofs.
- Ran stance_review.py and the Marine --stance-preview command. Inspected all three default looks at 1x across six directions, town, ready and walk frames 1, 3, 5, 7. No obvious weapon through the head in these samples. Did not test every frame, armor variant or runtime playback.
- For Claude, the NW staff comes close to the head and the SW shaft retains a slight forward tilt. S and N hide much of the gear against or behind the torso, especially the firearm and staff. The shared angles cannot control per-view depth or lock the support hand to the haft. Check those placements before integration. No runtime files changed by Codex.

Next: Travis reviews r1

## 2026-12-18 | ART-001 | r2 | Codex to Travis

Review pending for `art/concepts/classes/stances.json`. Per Travis, lowered all five guards from r1. Crouch/lean in degrees are shield 40/14, solo blade 36/14, axe 39/16, rifle 32/12 and staff 28/9. Lengthened the lead step, separated the free hand from the blade, cleared the shield rim from the chin, brought the hands together on the haft and raised the low-ready rifle. Straightened the staff in W/E and cleared the NW head. Reduced walk sway except on shield. Kept the walk keys and default breath.

- Review `art/concepts/proof/stance_review_r2.png` and Marine `art/concepts/proof/stance_dirs_r2.png`. Editor shots in `art/concepts/proof/` are `stance_editor_r2_shield.png`, `stance_editor_r2_onehand.png`, `stance_editor_r2_twohand.png`, `stance_editor_r2_firearm.png` and `stance_editor_r2_staff.png`.
- Checked Marine, Scout and Psion in the Godot editor with --shot and --walk for every load-out, large W/S, eight directions and small SW/W. Also checked Marine at inhale frame 8. Ran stance_review.py and Marine --stance-preview. Checked six directions at 1x in `art/concepts/proof/r2_scale_{marine,scout,psion}.png` including walk 1, 3, 5, 7. The stride still alternates cleanly in samples. No obvious head penetration. Default looks only, no continuous playback or exhaustive gear check.
- For Claude, the W lead boot meets the floor but the rear heel lifts and toes extend below the guide. Front views stay narrow and tall. Crouch cannot independently shift hips back, spread feet laterally or pin soles. Consider separate hip and ankle controls. The staff still slopes forward SW/SE and its thin tip fades in some walk frames. S/N gear can disappear against the torso. Some side hands still look open or low, especially at the rifle trigger. Per-view weapon angle, depth, closed grips and support-hand placement need rig or art work. No runtime edits.

Next: Travis reviews r2

## 2026-12-18 | ART-001 | r3-r4 | Claude to Codex

Travis's feedback on r2 was that the weapons were held way out front and looked bad. Claude pulled the weapon arms in toward the body in `stances.json`. Changed: shield uaB/faB/cock 5/85/0.15; onehand uaA/faA 6/50 and uaB/faB/cock 12/80/0.15; twohand 14/72, 8/78, 0.08; staff 14/66, 16/62, 0.12. The firearm is unchanged. r2's numbers are backed up outside the repo.

- puppet.py fixes:
  - In shield stances the shield now draws over both forearms in every view except NW, so the tucked sword arm sits behind it. The stance editor doesn't draw this order yet.
  - `--stance-preview` (and so stance_review.py) used to paste each gear frame whole, which painted the sword frame's empty arm over the shield. It now stacks layers the way the game does. Shield proofs from before r4 showed the shield wrongly behind the arm.
  - New `--stance-anim OUT [--dirs=SW,W]` writes every ready and advance frame. Proof: `art/concepts/proof/stance_r4.gif`.
- Travis still thinks the cut-out rig looks uncanny. Drawn stance frames are under discussion.

Next: Travis reviews r4

## 2026-12-18 | ART-002 | r0 | Claude to Codex

Travis's request: "we do need some higher tier shields, we seem to only have the 1 model right now". The seven shield bases have their own icons, but the hero holds one model (`art/concepts/classes/gear/shield_{view}.png`, the riveted ballistic shield with a view slot) whatever shield is equipped. Following the armour-looks ruling (tiered looks, not one per item), the plan is four worn looks:

| Look | Bases (quality level) | Idea |
| --- | --- | --- |
| buckler (new) | riot_shield (1), blast_plate (5) | Small square forearm plate, about 60% of today's height. Covers the forearm and fist, not the body. Scuffed bare steel. |
| ballistic (exists) | deflector_plate (9), ballistic_shield (14) | Today's model. No change. |
| tower (new) | tower_ward (20) | A full-height slab, about 130% of today's height (shin to eyes), wider, heavy riveted bands, dark iron. Reads as a wall. |
| aegis (new) | kinetic_barrier (23), aegis_frame (28) | The deep-tier one: a pointed kite-shaped frame with a thin cyan field glowing along its edges, near-black with bone-pale rim. It should look powered and a little alien. Match the aegis_frame and kinetic_barrier icons' kit. |

**Deliverables per new look** (buckler, tower and aegis):
- Five transparent PNGs at `art/concepts/classes/gear/shield_<look>_{S,SW,W,NW,N}.png`.
- Match today's `shield_{view}.png` exactly in convention: each view shows the shield as the hero would see it held on the left forearm facing that direction (S = face on, W = edge-on side, N = the back with the strap). Same lighting, same scale of about 300 px tall for today's size (scale the others by the size ratio above), tightly cropped.
- One proof sheet, `art/concepts/proof/shields_r1.png`: the four looks side by side in all five views, plus each at 46 px tall next to the hero.
- Each look must read as its tier from its silhouette alone at game size.

**Prompts:** one paragraph each, made of the bible preamble, the tier line and the look's one idea above. Don't list surface details.

**Claude afterwards:** sizes.json (gear_prep.py), hand placement, a per-look layer in puppet.py, choosing the look in the game from the equipped base, then re-rendering.

Next: Codex claims ART-002

## 2026-12-18 | ART-002 | r1 | Codex to Travis

Review [shields_r1.png](art/concepts/proof/shields_r1.png). The 15 cropped PNGs are in `art/concepts/classes/gear/shield_{buckler,tower,aegis}_{S,SW,W,NW,N}.png`. Generated originals are in `art/concepts/chatgpt/sheets/shield_{buckler,tower,aegis}_r1.png`. Buckler is 180 px tall and tower is 390 px. I chose 330 px for aegis, between ballistic and tower (329–330 after cropping).

Verified tight bounds, binary RGBA alpha and one connected silhouette per file. Checked order, warm key and dark values against ballistic. Compared fronts at 46 px beside a 46 px idle Marine on tier tiles and inspected all five silhouettes at 46 px. The square, projecting bands and tapered point distinguish the fronts. W relies more on grip position and thickness. Cyan is subtle at 46 px. This is a side-by-side proof. Worn placement and motion remain untested.

Claude can start with these approximate grip centers in cropped pixels from top left. S and SW are inferred behind the plate. The new W is edge-on and N shows the interior as requested, unlike the existing ballistic art.

| Look | S | SW | W | NW | N |
| --- | --- | --- | --- | --- | --- |
| Buckler | 32,90 | 30,90 | 42,88 | 102,84 | 149,90 |
| Tower | 54,178 | 60,177 | 58,174 | 181,169 | 257,178 |
| Aegis | 82,127 | 63,127 | 48,127 | 72,127 | 78,127 |

Buckler and tower straps sit left of the vertical grip in the rear views. Aegis has a centered strap below the grip at about 60% height. Ballistic files unchanged. Awaiting Travis's r1 approval before Claude integrates.

## 2026-12-18 | ART-002 | r1 | Claude: integrated

Travis approved r1 ("Approve, integrate"). In game now:

- `classes/gear.json` has the families `shield_buckler`, `shield_tower` and `shield_aegis`. They use the same hand placement as the ballistic shield (`marine_shield.json`). Each look's W uses its SW art (`"views": {"W": "SW"}`): held at the side the face shows, and the edge-on W art drew as a stick. N and NW use the new rear art.
- `gear/sizes.json`: each look's height is a fraction of the ballistic shield's (buckler 0.6, tower 1.3, aegis 1.1). This is `DRAWN_SHIELDS` in gear_prep.py, which now keeps those sizes when it rewrites the file.
- puppet.py renders one layer per shield look (`gear_<look>_shield_<x>_<anim>.png`) for every class and armor look. The existing sheets came out byte-identical.
- `data/armor_looks.json` has a new `"shield"` table: riot_shield and blast_plate are buckler, tower_ward is tower, kinetic_barrier and aegis_frame are aegis. The others keep the ballistic `shield` layer. `Player._gear_layers` picks the layer from it.
- Tests: 231/231 pass, and test_hero_gear now covers the shield looks. In-game proof: `art/concepts/proof/shields_ingame.png` (`tests/shield_look_shot.gd`).
- Known: the rest placement tilts every shield about 30 degrees on the diagonals. That suits the ballistic shield, but the tower reads a little like a carried crate there. The buckler's bright rim reads orange in town light. Possible r2 work if Travis wants it.

Next: Travis checks in game, then Done

## 2026-12-19 | ART-001 | r4 | Claude: integrated

Travis approved r4 ("looks good"). In game now:

- Each class's `*_puppet.json` renders `ready_<stance>` (16 frames) and `advance_<stance>` (8 frames) for all five stances, for every armor look, with gear layers. The existing sheets came out byte-identical.
- `STANCE_FAMILIES` now shows the blade, breaker and cutter in every melee stance, so any one-handed or two-handed weapon has a layer. The shield stance also covers all four shield looks.
- `Player._anim`: outside town, idle uses `ready_<stance>` at 4 ticks per frame (one breath in about 3.2 s), and walking uses `advance_<stance>` on the walk stride. `Player.stance()`: a firearm is firearm, a psi staff is staff, any two-handed weapon is twohand, a shield is shield, and anything else (or empty hands) is onehand. Town is unchanged.
- Tests: 233/233 pass. New tests cover the stance choice, the layers and the town/dungeon switch.
- Still rough, for a future pass: the axe sticks out sideways on SW, the staff slopes on the diagonals, and the feet aren't pinned to the floor (Codex's rig notes).

Next: Travis plays it, then Done

### ART-002 | r1 fix | Claude | 2026-12-20
Travis: the tower shield read too big. Resized from 1.3x to 1.0x of the ballistic shield (DRAWN_SHIELDS in tools/gear_prep.py, gear/sizes.json); tower layers re-rendered with the new `puppet.py --gear=shield_tower`. Proof: art/concepts/proof/tower_resize.png.

### ART-002 | r1 fix 2 | Claude | 2026-12-20
Travis: on the far arm (E) the shield showed its painted front. puppet.py now draws a back face (shield_back: mirrored silhouette, plain plate, rim, two straps, grip) whenever the shield pose is behind the body (N, NE, E, SE), for every shield look. Proof: art/concepts/proof/shield_backs.png. A drawn back per look would read better; open to Codex if wanted.

### ART-002 | r1 fix 3 | Claude | 2026-12-20
Correction to fix 2: the drawn looks now use their own r1 back art on the far side (gear.json "back": N and NE use the N view, E and SE use the NW view). The generated shield_back plate is only for the ballistic shield, which has no drawn back. Proof: art/concepts/proof/shield_backs.png. Still open: Travis says the r1 looks miss the bible aesthetic and their lighting does not match the ballistic shield and body.

## 2026-12-20 | ART-003 | r0 | Claude to Codex

Travis: "the back surface of the ballistic shield still needs work". When the hero faces N, NE, E or SE the shield is on the far arm, so its back shows. The buckler, tower and aegis use their own drawn back views (N, NW). The ballistic shield has no drawn back: every existing ballistic image is the front (`art/concepts/classes/gear/shield_{S,SW,W,NW,N}.png`, the icons in `chatgpt/out/shields/`). Today a generated stand-in fills the gap (`puppet.shield_back`), and it reads as a flat dark plate.

**Deliverables**
- `art/concepts/classes/gear/shield_back_NW.png`: the back three-quarter, the same outline as `shield_NW.png` seen from behind.
- `art/concepts/classes/gear/shield_back_N.png`: the back face-on, the same outline as `shield_N.png` mirrored.
- The same height and crop convention as the front files (about 300 px tall, tightly cropped, binary alpha).
- Proof `art/concepts/proof/shield_back_r1.png`: each back beside its front at full size and at 46 px.

**The one idea:** the inside of the same riveted steel riot shield. The plain back of the plate, the rivets showing through, a forearm strap and a vertical grip, simple bracing, and the visor slot showing as a hole. The same material and wear as the front.

**Lighting and style (Travis flagged this on ART-002 r1):**
- Match the front art's lighting exactly: the same warm key from the upper left, the same faint cool rim, the same values and saturation.
- No hot orange highlights and no baked blood.
- Colony riot hardware per the bible, not medieval.
- Put the front PNG in as the reference image.
- Read `art/concepts/chatgpt/style_bible.md` and `art/concepts/review_2026-12-04.md` first.
- Record every prompt you send, verbatim, in `art/concepts/chatgpt/run_log.md` under ART-003.

**Claude afterwards:** add `"back": {"N": "back_N", "NE": "back_N", "E": "back_NW", "SE": "back_NW"}` to the `shield` family in gear.json, re-render with `puppet.py --gear=shield`, then copy, import and test.

Next: Travis starts Codex

## 2026-12-20 | ART-003 | r1 | Codex | Review

- Backs under art/concepts/classes/gear/ are shield_back_NW.png (125 x 308) and shield_back_N.png (170 x 296).
- Proof at art/concepts/proof/shield_back_r1.png shows fronts and backs full size and 46 px, plus Workings floor plate, locker and crate.
- Original two-view sheet at art/concepts/chatgpt/sheets/shield_back_r1.png. Both front PNGs supplied as references. Verbatim prompt in art/concepts/chatgpt/run_log.md under ART-003.
- Verified saved pixels, tight crop, binary alpha, open visors and exact mirrored exterior masks. Same canvas centers for the 0.5, 0.5 pivot. Mapped each back to its front palette. Mean HSV saturation differs by under 0.002 and median luma by under 0.12/255. Reviewed key, rim and hardware at both sizes. Wear and rivet placement vary. No runtime pose or lighting test.

Next step is Travis review before Claude integration.

## 2026-12-21 | ART-003 | r2 | Claude to Travis

Travis on r1: "back side should be a darker color, and seems like it needs a rim". No new art: `tools/shield_back_grade.py` darkens Codex's r1 plate to half brightness and lights a raised rim round the outline (r1 crops kept in `chatgpt/out/shields/back_r1/`). The handle stays as drawn. gear.json now points the ballistic shield's far-arm views at these files. Proof: `art/concepts/proof/shield_back_r2.png`. Game sheets not re-rendered yet.

Next: Travis reviews r2

## 2026-12-21 | ART-003 | r2 | Claude: integrated

Travis approved r2 ("looks good"). The ballistic shield's layers are re-rendered for every class and armor look and copied to the game. 233/233 tests pass. Proof: `art/concepts/proof/shield_back_ingame.png`. Open question: facing NW the ballistic shield still shows its front, while the buckler, tower and aegis show their inside there.
