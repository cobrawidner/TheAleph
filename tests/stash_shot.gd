extends Node
## Walks to the bunk locker in the running game (its own save files), opens
## it with some things inside and saves user://stash_shot_world.png and
## user://stash_shot.png. Not headless.
##   <godot> --path . res://tests/stash_shot.tscn

var main: Node
var _ticks := 0


func _ready() -> void:
	SaveGame.path = "user://saves/stash_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "marine"
	add_child(main)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks == 10:
		var p: Player = main.player
		p.room.vacate(p, p.tile)
		p.place(p.room, Vector2i(5, 5))
		var rng := GameRng.new(4)
		var tab: Inventory = main.stash.personal
		tab.auto_place(ItemGen.make_relic("the_reliquary", rng))
		tab.auto_place(ItemGen.make_relic("the_last_bell", rng))
		tab.auto_place(ItemGen.make_set_piece(ItemGen.make_plain("hard_hat", rng), "foremans_lid"))
		for id in ["cosmic_umbral_shard", "perfect_lens_shard", "ember_shard", "vor_glyph", "kesh_glyph"]:
			tab.auto_place(Item.create(id))
		tab.add_gold(23000)
	if _ticks == 30:
		get_viewport().get_texture().get_image().save_png("user://stash_shot_world.png")
		main._open_stash()
	if _ticks == 45:
		get_viewport().get_texture().get_image().save_png("user://stash_shot.png")
		print("saved user://stash_shot.png")
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		get_tree().quit()
