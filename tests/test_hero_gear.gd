extends RefCounted
## The hero shows what's in their hands (playtest 2026-12-08: "only ever looks like he has a
## sword and shield"): an empty-handed body with one held layer per item family over it.

var runner


func _player(class_id: String) -> Player:
	var p := Player.new()
	p.setup(CharacterStats.new(class_id), GameRng.new(1))
	return p


func test_every_class_has_every_family() -> void:
	var families := ["blade", "cutter", "breaker", "firearm", "psi_staff", "shield", "shield_buckler", "shield_tower", "shield_aegis"]
	for class_id in ["marine", "psion", "scout"]:
		var set := Art.sprite(class_id)
		runner.check(set.has("gear"), "%s has gear layers" % class_id)
		for family in families:
			var anims: Dictionary = set["gear"].get(family, {})
			runner.check(anims.has("idle") and anims.has("walk") and anims.has("death"),
				"%s holds a %s standing, walking and falling" % [class_id, family])
		runner.check(set["gear"]["blade"].has("attack") and set["gear"]["firearm"].has("shoot"),
			"%s swings a blade and shoots a firearm" % class_id)
		runner.check(set["anims"].has("shoot") and set["anims"].has("block"), "%s has shoot and block" % class_id)


func test_layers_follow_equipment() -> void:
	var p := _player("marine")
	p.inventory.equipped.clear()
	runner.check(p._gear_layers().is_empty(), "empty hands: the bare body")
	p.inventory.equip(Item.create("machete"), "left_hand")
	p.inventory.equip(Item.create("riot_shield"), "right_hand")
	runner.check(p._gear_layers() == ["shield_buckler", "blade"], "blade and shield, shield first (%s)" % str(p._gear_layers()))
	p.inventory.equipped.clear()
	p.inventory.equip(Item.create("ballistic_shield"), "left_hand")
	runner.check(p._gear_layers() == ["shield"], "the ballistic shield is the plain shield layer (%s)" % str(p._gear_layers()))
	p.inventory.equipped.clear()
	p.inventory.equip(Item.create("fire_axe"), "left_hand")
	runner.check(p._gear_layers() == ["cutter"], "a two-handed axe alone (%s)" % str(p._gear_layers()))
	p.inventory.equipped.clear()
	p.inventory.equip(Item.create("carbine"), "left_hand")
	runner.check(p._gear_layers() == ["firearm"], "a carbine (%s)" % str(p._gear_layers()))
	p.free()


## Armour looks, D1-style tiers (data/armor_looks.json; user ruling 2026-12-15).
func test_armour_picks_a_look() -> void:
	var looks := GameData.table("armor_looks")
	var plain_body := ["work_coveralls", "padded_jumpsuit"]
	for id: String in GameData.table("items"):
		var base: Variant = GameData.table("items")[id]
		if base is Dictionary and base.get("slot") == "body":
			runner.check(looks["body"].has(id) or id in plain_body, "%s has a body look (or keeps the outfit)" % id)
		if base is Dictionary and base.get("slot") == "head":
			runner.check(looks["head"].has(id), "%s has a helmet look" % id)
		if base is Dictionary and base.get("family") == "shield" and looks["shield"].has(id):
			var fam := "shield_" + str(looks["shield"][id])
			runner.check(Art.sprite("marine")["gear"].has(fam), "%s's shield look %s has art" % [id, fam])
	var p := _player("marine")
	p.inventory.equipped.clear()
	runner.check(p.armor_look("body") == "" and p.armor_look("head") == "", "nothing worn: no look")
	p.inventory.equip(Item.create("riot_armor"), "body")
	p.inventory.equip(Item.create("combat_helmet"), "head")
	p.inventory.equip(Item.create("machete"), "left_hand")
	runner.check(p.armor_look("body") == "heavy" and p.armor_look("head") == "visor", "riot armour is heavy, a combat helmet a visor")
	runner.check(p._gear_layers() == ["helm_visor", "blade"], "the helmet layer comes first (%s)" % str(p._gear_layers()))
	p.refresh_equipment()
	runner.check(not p.sprite.is_empty() and p.sprite["anims"].has("idle"), "a look with or without art still draws")
	runner.check(Art.sprite_look("marine", "no_such_look") == Art.sprite("marine"), "an unknown look is the plain set")
	p.free()


## Outside town the hero stands and walks on guard, one stance per load-out (ART-001).
func test_stance_follows_loadout() -> void:
	var p := _player("marine")
	p.inventory.equipped.clear()
	runner.check(p.stance() == "onehand", "empty hands: one-hand guard (%s)" % p.stance())
	p.inventory.equip(Item.create("machete"), "left_hand")
	p.inventory.equip(Item.create("riot_shield"), "right_hand")
	runner.check(p.stance() == "shield", "blade and shield (%s)" % p.stance())
	p.inventory.equipped.clear()
	p.inventory.equip(Item.create("fire_axe"), "left_hand")
	runner.check(p.stance() == "twohand", "a two-handed axe (%s)" % p.stance())
	p.inventory.equipped.clear()
	p.inventory.equip(Item.create("carbine"), "left_hand")
	runner.check(p.stance() == "firearm", "a carbine (%s)" % p.stance())
	p.free()
	for class_id in ["marine", "psion", "scout"]:
		var set := Art.sprite(class_id)
		for s in ["shield", "onehand", "twohand", "firearm", "staff"]:
			runner.check(set["anims"].has("ready_" + s) and set["anims"].has("advance_" + s),
				"%s stands and walks in the %s stance" % [class_id, s])
		runner.check(set["gear"]["blade"].has("ready_shield") and set["gear"]["shield_tower"].has("advance_shield"),
			"%s holds blade and shield on guard" % class_id)
		runner.check(not set["gear"]["shield"].has("ready_firearm"), "%s has no shield layer in the rifle stance" % class_id)


func test_stance_only_outside_town() -> void:
	var p := _player("marine")
	p.inventory.equipped.clear()
	p.inventory.equip(Item.create("carbine"), "left_hand")
	p.refresh_equipment()
	var r := Room.new()
	p.room = r
	p.state = Actor.State.IDLE
	r.is_town = false
	runner.check(p._anim()[0] == "ready_firearm", "in the dungeon: on guard (%s)" % str(p._anim()))
	p.state = Actor.State.WALK
	runner.check(p._anim()[0] == "advance_firearm", "walking in the dungeon: advancing (%s)" % str(p._anim()))
	r.is_town = true
	p.state = Actor.State.IDLE
	runner.check(p._anim()[0] == "idle", "in town: at ease (%s)" % str(p._anim()))
	p.room = null
	r.free()
	p.free()
