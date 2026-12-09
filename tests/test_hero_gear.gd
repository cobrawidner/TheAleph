extends RefCounted
## The hero shows what's in their hands (playtest 2026-12-08: "only ever looks like he has a
## sword and shield"): an empty-handed body with one held layer per item family over it.

var runner


func _player(class_id: String) -> Player:
	var p := Player.new()
	p.setup(CharacterStats.new(class_id), GameRng.new(1))
	return p


func test_every_class_has_every_family() -> void:
	var families := ["blade", "cutter", "breaker", "firearm", "psi_staff", "shield"]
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
	runner.check(p._gear_layers() == ["shield", "blade"], "blade and shield, shield first (%s)" % str(p._gear_layers()))
	p.inventory.equipped.clear()
	p.inventory.equip(Item.create("fire_axe"), "left_hand")
	runner.check(p._gear_layers() == ["cutter"], "a two-handed axe alone (%s)" % str(p._gear_layers()))
	p.inventory.equipped.clear()
	p.inventory.equip(Item.create("carbine"), "left_hand")
	runner.check(p._gear_layers() == ["firearm"], "a carbine (%s)" % str(p._gear_layers()))
	p.free()
