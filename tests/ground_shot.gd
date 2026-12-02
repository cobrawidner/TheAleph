extends Node
## Drops a few items by the player, holds Alt and points at one, and saves
## user://ground_shot.png (Alt labels and the hover outline). Not headless.
##   <godot> --path . res://tests/ground_shot.tscn

var main: Node
var _ticks := 0


func _ready() -> void:
	SaveGame.path = "user://saves/ground_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "marine"
	add_child(main)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks == 10:
		var p: Player = main.player
		var rng := GameRng.new(5)
		for id in ["combat_knife", "riot_shield", "perfect_ember_shard", "aen_glyph", "healing_injector", "hard_hat"]:
			var item := ItemGen.generate(id, 12, rng, id == "riot_shield") if GameData.item_base(id).has("slot") else Item.create(id)
			main.room.drop_item(item, p.tile + Vector2i(1, 1))
	if _ticks == 20:
		var key := InputEventKey.new()
		key.keycode = KEY_ALT
		key.pressed = true
		Input.parse_input_event(key)
		var target: GroundItem = main.room.ground_items()[1]
		var motion := InputEventMouseMotion.new()
		# Injected events are in window pixels: twice the game's 640x480 coordinates.
		motion.position = (main.world_to_screen(target.position) + Vector2(0, -8)) * 2.0
		Input.parse_input_event(motion)
	if _ticks == 30:
		get_viewport().get_texture().get_image().save_png("user://ground_shot.png")
		print("saved user://ground_shot.png")
		# Then without Alt, pointing straight at an item: its outline.
		var key := InputEventKey.new()
		key.keycode = KEY_ALT
		key.pressed = false
		Input.parse_input_event(key)
		var target: GroundItem = main.room.ground_items()[0]
		var motion := InputEventMouseMotion.new()
		motion.position = (main.world_to_screen(target.position) + Vector2(0, -4)) * 2.0
		Input.parse_input_event(motion)
	if _ticks == 40:
		get_viewport().get_texture().get_image().save_png("user://ground_shot_hover.png")
		print("saved user://ground_shot_hover.png")
		SaveGame.delete()
		get_tree().quit()
