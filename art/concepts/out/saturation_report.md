# C2 saturation budget

Saturated = Oklab chroma > 0.1 and L > 0.3 (HSV S > 0.45 was rejected: it counts dark rust browns as saturated), unlit, opaque pixels of the shipped (C1-quantized) game copies; pixels under an asset's own _glow mask are the light source and are left out. Budget: floors and walls 4% of opaque pixels, props and decals 12%. Exempt by name: light, psionic, blood, fluid, accent (see tools/saturation_check.py). Written by tools/saturation_check.py.

## workings  (102 assets, 0 over budget)

| kind | asset | files | saturated (shipped) | source | budget | exempt | flag |
|---|---|---:|---:|---:|---:|---|---|
| decal | workings/decal_blood | 1 | 0.0% | 0.0% | 12% | blood |  |
| decal | workings/decal_bricks | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | workings/decal_cables | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | workings/decal_grate | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | workings/decal_oil | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | workings/decal_papers | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | workings/decal_rubble | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | workings/decal_scorch | 1 | 0.0% | 0.0% | 12% |  |  |
| floor | workings/floor_plate | 8 | 0.0% | 0.0% | 4% |  |  |
| floor | workings/floor_rock | 44 | 0.0% | 0.0% | 4% |  |  |
| prop | workings/decor/wall_lamp | 1 | 12.5% | 7.8% | 12% | light | over, exempt |
| prop | workings/containers/weapon_locker_open | 1 | 1.1% | 1.1% | 12% |  |  |
| prop | workings/decor/lift_cage | 1 | 1.0% | 0.5% | 12% |  |  |
| prop | workings/containers/fuel_drum_broken | 1 | 0.8% | 0.0% | 12% |  |  |
| prop | workings/pools/pool_biogel | 1 | 0.7% | 9.4% | 12% | fluid |  |
| prop | workings/decor/lamp_post | 1 | 0.7% | 0.2% | 12% | light |  |
| prop | workings/containers/weapon_locker | 1 | 0.6% | 0.7% | 12% |  |  |
| prop | workings/stairs_down2x2_g01 | 1 | 0.5% | 0.3% | 12% |  |  |
| prop | workings/containers/fuel_drum | 1 | 0.5% | 0.0% | 12% |  |  |
| prop | workings/stairs_down2x2_g10 | 1 | 0.4% | 0.1% | 12% |  |  |
| prop | workings/stairs_down2x2_g00 | 1 | 0.3% | 0.3% | 12% |  |  |
| prop | workings/decor/issue_counter | 1 | 0.3% | 0.2% | 12% |  |  |
| prop | workings/door_bulkhead_open_L | 1 | 0.2% | 0.1% | 12% |  |  |
| prop | workings/containers/weapon_locker_flesh | 1 | 0.2% | 0.0% | 12% |  |  |
| prop | workings/containers/suit_rack_open | 1 | 0.2% | 0.2% | 12% |  |  |
| prop | workings/containers/suit_rack_flesh_open | 1 | 0.2% | 0.3% | 12% |  |  |
| prop | workings/door_bulkhead_closed_L | 1 | 0.1% | 0.0% | 12% |  |  |
| prop | workings/containers/suit_rack | 1 | 0.1% | 0.1% | 12% |  |  |
| prop | workings/stairs_down2x2_g11 | 1 | 0.1% | 0.1% | 12% |  |  |
| prop | workings/stairs_down_g00 | 1 | 0.1% | 0.0% | 12% |  |  |
| prop | workings/containers/weapon_locker_flesh_open | 1 | 0.1% | 0.4% | 12% |  |  |
| prop | workings/containers/weapon_locker_cave_open | 1 | 0.1% | 0.0% | 12% |  |  |
| prop | workings/decor/drill_head_db7 | 1 | 0.1% | 0.0% | 12% |  |  |
| prop | workings/containers/body_bag | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/body_bag_open | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/cargo_crate | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/cargo_crate_broken | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/locker | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/locker_open | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/strongbox | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/strongbox_open | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/suit_rack_cave | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/suit_rack_cave_open | 1 | 0.0% | 0.2% | 12% |  |  |
| prop | workings/containers/suit_rack_flesh | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/supply_cabinet | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/supply_cabinet_open | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/containers/weapon_locker_cave | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/broken_crates | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/cable_coil | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/canteen_sign | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/corpse_1 | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/corpse_2 | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/corpse_3 | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/corpse_4 | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/drill_rig_toppled | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/fallen_girder | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/husk_kneel_1 | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/husk_kneel_2 | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/husk_kneel_3 | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/ore_cart | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/pa_horn | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/ration_crates | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/rubble_heap | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/rubble_small | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/seated_dead | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/storeroom_shelves | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/decor/wall_lamp_dead | 1 | 0.0% | 0.0% | 12% | light |  |
| prop | workings/door_bulkhead_closed_R | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/door_bulkhead_open_R | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/door_minegate_closed_L | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/door_minegate_closed_R | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/door_minegate_open_L | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/door_minegate_open_R | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/breathing | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/crowned | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/dissolving | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/echoing | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/faceless | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/folding | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/gilded | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/hollow | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/humming | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/hungering | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/lidless | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/murmuring | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/ossified | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/overflowing | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/shielding | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/shifting | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/shrouded | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/silent | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/starving | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/static | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/twitching | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/veiled | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/weeping | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/monoliths/whispering | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | workings/pools/pool_black | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | workings/pools/pool_psi | 1 | 0.0% | 0.0% | 12% | psionic |  |
| prop | workings/pools/pool_weeping | 1 | 0.0% | 0.0% | 12% | fluid |  |
| wall | workings/wall_panel | 12 | 0.0% | 0.0% | 4% |  |  |
| wall | workings/wall_rock | 12 | 0.0% | 0.0% | 4% |  |  |

## halcyon  (45 assets, 0 over budget)

| kind | asset | files | saturated (shipped) | source | budget | exempt | flag |
|---|---|---:|---:|---:|---:|---|---|
| decal | labs/decal_blood_hands | 1 | 0.0% | 0.0% | 12% | blood |  |
| decal | labs/decal_burnt | 1 | 0.0% | 0.0% | 12% | light |  |
| decal | labs/decal_ceiling_panel | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | labs/decal_chemical | 1 | 0.0% | 0.0% | 12% | fluid |  |
| decal | labs/decal_drain | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | labs/decal_frost | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | labs/decal_glass | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | labs/decal_papers | 1 | 0.0% | 0.0% | 12% |  |  |
| floor | labs/floor_grating/floor_grating | 8 | 0.0% | 0.0% | 4% |  |  |
| floor | labs/floor_tile | 26 | 0.0% | 0.0% | 4% |  |  |
| prop | labs/door_security_closed_L | 1 | 0.2% | 0.2% | 12% |  |  |
| prop | labs/door_security_open_L | 1 | 0.2% | 0.2% | 12% |  |  |
| prop | labs/door_lab_closed_L | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/door_lab_closed_R | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/door_lab_open_L | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/door_lab_open_R | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/door_security_closed_R | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/door_security_open_R | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/archive_desk | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/archive_desk_off | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/autopsy_table | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/biohazard_bin | 1 | 0.0% | 0.0% | 12% | accent |  |
| prop | labs/props/checkpoint_desk | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/cryo_pod_broken | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/cryo_pod_closed | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/cryo_pod_open | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/cryo_pod_row | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/filing_cabinet | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/gurney | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/instrument_tray | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/lab_bench | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/lab_sink | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/labs_wall_lamp | 1 | 0.0% | 0.0% | 12% | light |  |
| prop | labs/props/labs_wall_lamp_dead | 1 | 0.0% | 0.0% | 12% | light |  |
| prop | labs/props/log_terminal | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/medical_cart | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/office_chair | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/restraint_frame | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/server_rack | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/specimen_tank | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | labs/props/specimen_tank_broken | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | labs/props/terminal | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/vault_closed | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | labs/props/vault_open | 1 | 0.0% | 0.0% | 12% |  |  |
| wall | labs/wall_lab | 12 | 0.0% | 0.0% | 4% |  |  |

## antechamber  (126 assets, 0 over budget)

| kind | asset | files | saturated (shipped) | source | budget | exempt | flag |
|---|---|---:|---:|---:|---:|---|---|
| decal | caves/decal_blood | 1 | 0.0% | 0.0% | 12% | blood |  |
| decal | caves/decal_bones | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | caves/decal_brine_pool | 1 | 0.0% | 0.0% | 12% | fluid |  |
| decal | caves/decal_crack | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | caves/decal_footprints | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | caves/decal_fungus | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | caves/decal_sigil | 1 | 0.0% | 0.0% | 12% | accent |  |
| decal | caves/decal_wax_ring | 1 | 0.0% | 0.0% | 12% |  |  |
| floor | caves/floor_bridge | 4 | 0.0% | 0.0% | 4% |  |  |
| floor | caves/floor_cave | 26 | 0.0% | 0.0% | 4% |  |  |
| floor | caves/floor_silt/floor_silt | 8 | 0.0% | 0.0% | 4% |  |  |
| prop | caves/props/pyre | 1 | 0.8% | 2.1% | 12% |  |  |
| prop | caves/banks/brine_bank_001_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_001_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_002_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_002_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_004_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_004_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_005_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_005_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_008_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_008_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_009_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_009_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_010_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_010_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_016_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_016_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_017_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_017_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_018_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_018_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_020_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_020_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_021_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_021_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_032_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_032_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_033_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_033_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_034_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_034_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_036_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_036_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_037_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_037_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_040_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_040_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_041_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_041_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_042_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_042_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_064_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_064_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_065_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_065_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_066_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_066_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_068_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_068_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_069_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_069_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_072_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_072_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_073_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_073_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_074_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_074_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_080_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_080_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_081_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_081_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_082_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_082_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_084_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_084_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_085_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_085_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_128_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_128_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_130_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_130_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_132_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_132_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_136_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_136_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_138_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_138_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_144_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_144_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_146_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_146_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_148_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_148_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_160_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_160_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_162_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_162_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_164_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_164_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_168_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_168_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_170_0 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/banks/brine_bank_170_1 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/fluid_anim_g00 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/fluid_anim_g01 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/fluid_anim_g10 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/fluid_anim_g11 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/fluid_still_00 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/fluid_still_01 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/fluid_still_02 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/fluid_still_03 | 1 | 0.0% | 0.0% | 12% | fluid |  |
| prop | caves/props/altar | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/bones | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/candles | 1 | 0.0% | 0.0% | 12% | light |  |
| prop | caves/props/corpse | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/crystals | 1 | 0.0% | 0.0% | 12% | psionic |  |
| prop | caves/props/pillar | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/pillar_broken | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/pyre_burnt | 1 | 0.0% | 0.0% | 12% | light |  |
| prop | caves/props/stalagmites | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/tablet_carved | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/tablet_fallen | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/tablet_spiral | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | caves/props/throne | 1 | 0.0% | 0.0% | 12% |  |  |
| wall | caves/wall_cave | 12 | 0.0% | 0.0% | 4% |  |  |

## dreaming_flesh  (28 assets, 0 over budget)

| kind | asset | files | saturated (shipped) | source | budget | exempt | flag |
|---|---|---:|---:|---:|---:|---|---|
| decal | flesh/decal_void_ooze | 1 | 3.7% | 0.0% | 12% | psionic |  |
| decal | flesh/decal_blisters | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | flesh/decal_bone_shards | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | flesh/decal_membrane | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | flesh/decal_sigil | 1 | 0.0% | 0.0% | 12% | accent |  |
| decal | flesh/decal_stain | 1 | 0.0% | 0.0% | 12% | blood |  |
| decal | flesh/decal_teeth | 1 | 0.0% | 0.0% | 12% |  |  |
| decal | flesh/decal_veins | 1 | 0.0% | 0.0% | 12% |  |  |
| floor | flesh/floor_boneplate/floor_boneplate | 8 | 0.0% | 0.0% | 4% |  |  |
| floor | flesh/floor_flesh | 26 | 0.0% | 0.0% | 4% |  |  |
| prop | flesh/props/growth_vat_dormant | 1 | 0.8% | 0.3% | 12% | fluid |  |
| prop | flesh/props/growth_vat | 1 | 0.6% | 3.9% | 12% | fluid |  |
| prop | flesh/props/nerve_cluster | 1 | 0.5% | 0.0% | 12% | psionic |  |
| prop | flesh/props/nerve_cluster_pulse | 1 | 0.2% | 0.0% | 12% | psionic |  |
| prop | flesh/props/growth_altar | 1 | 0.2% | 0.1% | 12% |  |  |
| prop | flesh/props/rib_spine | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | flesh/props/crate_sunk | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | flesh/props/cryo_pod_sunk | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | flesh/props/flesh_pod | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | flesh/props/flesh_wall_lamp | 1 | 0.0% | 0.0% | 12% | light |  |
| prop | flesh/props/flesh_wall_lamp_dead | 1 | 0.0% | 0.0% | 12% | light |  |
| prop | flesh/props/growth_pillar | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | flesh/props/nerve_cluster_dead | 1 | 0.0% | 0.0% | 12% | psionic |  |
| prop | flesh/props/orb_stalks | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | flesh/props/rover_sunk | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | flesh/props/suit_sunk | 1 | 0.0% | 0.0% | 12% |  |  |
| prop | flesh/props/tendril_mound | 1 | 0.0% | 0.0% | 12% |  |  |
| wall | flesh/wall_flesh | 14 | 0.0% | 0.0% | 4% |  |  |

## Offenders

None over budget. out/saturation_offenders.png shows the 8 non-exempt assets nearest their budget instead (magenta = counted pixels).
