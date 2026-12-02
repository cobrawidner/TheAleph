extends Node
## Opens the Zahir in the running game (its own save file) with some items
## inside and saves user://zahir_shot.png. Not headless.
##   <godot> --path . res://tests/zahir_shot.tscn

var main: Node
var _ticks := 0


func _ready() -> void:
	SaveGame.path = "user://saves/zahir_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "marine"
	add_child(main)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks == 10:
		var zahir := Item.create("zahir")
		main.player.inventory.auto_place(zahir)
		for id in ["flawed_static_shard", "flawed_static_shard", "flawed_static_shard"]:
			Zahir.put(zahir.zahir_box(), Item.create(id))
		var knife := ItemGen.generate("combat_knife", 12, GameRng.new(3), true)
		knife.communed = true
		knife.communion = { "power": "damage_percent", "value": 55 }
		main.player.inventory.auto_place(knife)
		main.ui.use(zahir)
	if _ticks == 30:
		main.zahir_panel.transmute()
	if _ticks == 40:
		get_viewport().get_texture().get_image().save_png("user://zahir_shot.png")
		print("saved user://zahir_shot.png")
		SaveGame.delete()
		get_tree().quit()
