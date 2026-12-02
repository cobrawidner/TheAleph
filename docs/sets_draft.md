# Set items: draft for review

This draft has 15 sets: the GDD's 5 examples (kept, with fixes noted) plus 10 new ones. Each class gets a low set (tiers 1–2), a middle set and an endgame set (tier 4), and 6 sets are class-neutral. Nothing is built yet.

## Rules (from the GDD and D2)

- **Drops:** each piece is tied to one base and has its own quality level (qlvl). The quality roll checks Relic, then Set (D2 itemratio 160/2/5600), then Anomalous. The piece can drop only if its qlvl is at or below the ilvl. If there's no eligible piece on that base, the roll falls back to Anomalous.
- **Unidentified:** set pieces drop unidentified and show green.
- **Requirements:** a piece's level requirement is about ¾ of its qlvl, as in D2. The base's stat requirements still apply.
- **Bonuses:** the 2-, 3- and 4-piece bonuses add up, and the full-set bonus comes on top. Inactive bonuses are shown greyed out in the tooltip.
- **Sockets and Communion:** pieces can't have sockets (as in D2's set items). Communion accepts them.
- **Scale:** a piece is roughly one good affix and a half, weaker than a Relic on its own. The full set is where the power is. Numbers use our existing power names and D1-scale values (Relics give +65% damage, +10 Str, +2 light).
- **Tiers to qlvl:** tier 1 is qlvl 3–8, tier 2 is 9–15, tier 3 is 16–22 and tier 4 is 23–30. Monster levels top out at 30.

New powers this needs are marked **(new)**. All the others already exist in `CharacterStats`.

---

## Class-neutral

### 1. The Foreman's Rig: tier 1, 2 pieces (GDD)
*"Nobody leaves before the shift is done." The foreman's kit, as he's still wearing it on level 3.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| The Foreman's Lid | hard hat | 3 | +10 life, +1 light radius |
| The Foreman's Spanner | wrench | 3 | +3–9 damage, +5 Str |

- **Full set:** +2 light radius, +15% damage.

### 2. Deep Bore 7: tier 2, 3 pieces
*The drill crew that broke into the cavity. Their kit came back up without them.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Bore Crew Helmet | mining helmet | 10 | +15 armor %, half trap damage |
| Bore Crew Overalls | padded jumpsuit | 11 | +20 life, +10 thermal resistance |
| The Breaking Bit | pneumatic axe | 12 | +40% damage, knockback |

- **2 pieces:** +10 Vit.
- **Full set:** +30% damage, +2 light radius, +20 to hit.

### 3. Cryo Vault Nine: tier 2, 3 pieces
*Nine pods in the Halcyon vaults. Eight were occupied. Frost on the inside of the glass.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Vault Nine Visor | visor | 13 | +20 arc resistance, +10 mana |
| Vault Nine Thermal Liner | survey suit | 14 | +30 thermal resistance, −1 damage taken |
| Vault Nine Seal | neural ring | 13 | +15 life, +1 hit recovery |

- **2 pieces:** +15 resist all.
- **Full set:** +25 resist all, −2 damage taken, faster hit recovery.

### 4. The Forking Paths: tier 3, 3 pieces
*A Halcyon survey camp's maps, which show the levels as they were not. (Borges.)*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| The First Path | neural ring | 17 | +5 all stats |
| The Second Path | neural ring | 17 | +20 mana, +20 life |
| The Garden | sigil | 19 | +2 light radius, +20 resist all |

- **2 pieces:** +1 pattern level, +10 to hit.
- **Full set:** dark sight, +3 all stats, half trap damage.
- It's a jewellery-only set, so it pairs with any class's weapons and armor. Both rings can be worn at once.

### 5. The Sleeper's Tithe: tier 4, 3 pieces
*What the deep gives back. Strong, and it costs. Each piece carries a curse that the set bonuses outgrow.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Crown of the Tithe | exo helm | 26 | +60 armor %, +15 Vit, −3 light radius |
| The Tithe Shell | void-plate | 28 | +80 armor %, +40 life, +2 damage taken |
| The Tithe Mark | sigil | 25 | +5 life steal, +3 mana steal, −20 mana |

- **2 pieces:** +40 resist void, the curses halved.
- **Full set:** curses removed, +3 all stats, attackers take 6–12 void damage **(new: void thorns)**.

### 6. Halcyon Directorate: tier 3, 4 pieces
*Issued to senior staff. Every piece has the same badge number filed off.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Directorate Command Helm | command helm | 18 | +10 Mag, +10 Vit |
| Directorate Ring | neural ring | 18 | +25 mana |
| Directorate Sigil | sigil | 19 | +1 pattern level, +10 resist all |
| Directorate Hardsuit | hardsuit | 20 | +50 armor %, +20 life |

- **2 pieces:** +20 life.
- **3 pieces:** +10 to hit, +20 armor %.
- **Full set:** +1 pattern level, +40 resist all, cast speed.

---

## Marine

### 7. Halcyon Security Detail: tiers 1–2, 4 pieces (GDD)
*The guards who opened the blast door from the inside.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Detail Helmet | combat helmet | 12 | +20 armor %, +10 life |
| Detail Flak Vest | flak vest | 9 | +30 armor %, +10 arc resistance |
| Detail Riot Shield | riot shield | 8 | +20 armor %, faster block |
| Detail Shock Baton | shock baton | 10 | +2–8 arc damage, +15 to hit |

- **2 pieces:** +15 life.
- **3 pieces:** +10 Str.
- **Full set:** +30% armor, +20% arc resistance, faster hit recovery (as in the GDD).
- **Fix:** the GDD just says "helm". I chose the combat helmet (qlvl 12) because the hard hat already belongs to the Foreman's Rig.

### 8. SIGMA Response Team: tier 3, 3 pieces
*The ones SIGMA called down when the labs went dark. SIGMA is still calling.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Response Ballistic Shield | ballistic shield | 17 | +50 armor %, +20 resist all |
| Response Riot Armor | riot armor | 19 | +60 armor %, +25 life |
| Response Pile Driver | pile driver | 18 | +60% damage, knockback, +20 to hit |

- **2 pieces:** +15 Str, no knockback (you aren't pushed).
- **Full set:** +40% damage, +2 hit recovery, attackers take 3–9 damage.

### 9. Regalia of the Choir: tier 4, 6 pieces (GDD)
*The Choirmaster's guard. They knelt, and then they stood back up.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Choir Helm | sealed helm | 24 | +60 armor %, +15 Str |
| Choir Plate | assault exoframe | 27 | +80 armor %, +40 life |
| The Choir's Cleaver | rift cleaver | 28 | +100% damage, +5 life steal |
| Choir Ring of Silence | neural ring | 24 | +30 life, +20 void resistance |
| Choir Ring of Song | neural ring | 24 | +10 all stats |
| Choir Sigil | sigil | 25 | +30 resist all |

- **2 pieces:** +20 life.
- **3 pieces:** +20 to hit.
- **4 pieces:** +40 armor %.
- **5 pieces:** +20 Str.
- **Full set:** +40% damage, +30 life, attackers take void damage (as in the GDD; needs void thorns **(new)**).
- **Fix:** the GDD lists a shield and a cleaver together, but every cleaver is two-handed. I swapped the shield for a sigil. The other option is a one-handed blade, but the best of those is the phase blade at qlvl 10, which is weak for tier 4.

---

## Scout

### 10. Survey Corps Kit: tier 2, 3 pieces (GDD)
*Standard issue for the colony's survey rangers. The carbine has notches cut in the stock.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Surveyor's Visor | visor | 10 | +1 light radius, +10 Dex |
| Surveyor's Coveralls | work coveralls | 9 | +20 armor %, half trap damage |
| Surveyor's Carbine | carbine | 11 | +40% damage, +20 to hit |

- **2 pieces:** +10 Dex.
- **Full set:** +25 to hit, +1 light radius, Disarm never fails **(new: sure disarm)**, as in the GDD.

### 11. Survey Camp Theta: tier 3, 3 pieces
*An abandoned survey camp on the alien levels, with a meal half-eaten.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Theta Survey Suit | survey suit | 16 | +40 armor %, +15 Dex |
| Theta Rail Rifle | rail rifle | 18 | +60% damage, +2–12 arc damage |
| Theta Field Ring | neural ring | 17 | +2 light radius, +20 life |

- **2 pieces:** +30 to hit.
- **Full set:** shots pierce, faster attacks, +20 resist all.

### 12. The Map of the Empire: tier 4, 4 pieces
*A map so exact it covered the territory point for point. Later generations left its tatters in the desert. (Borges.)*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| The Cartographer's Gauss | gauss repeater | 27 | +80% damage, +40 to hit, ignore armor |
| The Cartographer's Eye | exo helm | 25 | +3 light radius, +20 Dex |
| The Cartographer's Tatters | assault exoframe | 26 | +60 armor %, +30 life |
| The Scale | sigil | 25 | +5 all stats, +20 resist all |

- **2 pieces:** +20 Dex.
- **3 pieces:** dark sight.
- **Full set:** +40% damage, shots pierce, +3 light radius, faster attacks.
- **Note:** the exoframe needs 65 Str, which is a real cost for a Scout. Swap it for the survey suit if that feels too punishing.

---

## Psion

### 13. Clean Room Protocol: tier 1, 3 pieces
*Halcyon's junior lab staff: gowned, gloved and sterile. It didn't help.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Clean Room Gown | work coveralls | 5 | +15 mana, +10 resist all |
| Clean Room Focus Rod | focus rod | 4 | +5 Mag, 50% more charges |
| Clean Room Badge | neural ring | 6 | +10 mana, +10 life |

- **2 pieces:** +10 mana.
- **Full set:** +1 pattern level, +5 Mag, cast speed.

### 14. Acolyte's Vigil: tier 3, 3 pieces
*What the Choir Acolytes carry as they kneel, all facing downward.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Vigil Resonance Spire | resonance spire | 18 | +1 pattern level, +20 Mag |
| Vigil Ring | neural ring | 17 | +30 mana, +3 mana steal |
| Vigil Sigil | sigil | 19 | +20 void resistance, +10 Mag |

- **2 pieces:** +30 mana.
- **Full set:** +1 pattern level, mana regeneration, +2–10 void damage on psi hits.

### 15. Varga's Vestments: tier 4, 5 pieces (GDD)
*She wrote the script on every wall by hand, and then on herself.*

| Piece | Base | qlvl | Powers |
|---|---|---|---|
| Varga's Hood | command helm | 24 | +15 Mag, +30 mana |
| Varga's Robe | survey suit | 26 | +50 armor %, +30 resist all |
| Varga's Choir Staff | choir staff | 28 | +2 pattern levels, +20 Mag |
| Varga's Ring | neural ring | 24 | +40 mana, +10 Vit |
| Varga's Sigil | sigil | 25 | +1 pattern level, cast speed |

- **2 pieces:** +30 mana.
- **3 pieces:** +20 Mag.
- **4 pieces:** +30 resist all.
- **Full set:** +2 to all patterns, and 10% of damage taken is drawn from mana **(new: mana shield)**, as in the GDD.
- **Fixes:**
  - There are no hood or robe bases. I used the command helm (no Str requirement) and the survey suit.
  - I swapped the neural staff (qlvl 6) for the choir staff (qlvl 12) so the weapon suits tier 4.

---

## For you to decide

1. **The roster:** keep, cut or rename sets. In particular:
   - The Sleeper's Tithe, the cursed set whose curses the bonuses outgrow, is the most "Communion-flavoured" one.
   - The Forking Paths and The Map of the Empire are the two Borges sets.
2. **The three new powers:**
   - void thorns, used by Regalia of the Choir and The Sleeper's Tithe;
   - sure disarm, used by Survey Corps Kit;
   - mana shield, used by Varga's Vestments.
3. **The GDD fixes:** Regalia drops the shield for a sigil, the Security Detail helm is the combat helmet, and Varga's set uses the command helm, the survey suit and the choir staff.
4. **Art:** the GDD gives Relics their own icons. For set pieces, I'd use the base icon with a green name, as D2 does, unless you want unique art for each piece. That would be 52 icons.
