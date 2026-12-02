extends SceneTree
## Renders one generated level around a spot and saves it to user://art_shot/,
## to look at tile art (shores, floors, walls) without playing there. Not headless.
##   <godot> --path . -s res://tests/art_shot.gd -- <dlvl> [seed]
## On cave levels it centres on the first brine shore it finds.

var _room: Room
var _frames := 0
var _name := ""


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var dlvl := int(args[0]) if args.size() > 0 else 10
	var seed_value := int(args[1]) if args.size() > 1 else 3
	var tier := GameData.tier(dlvl)
	var gen := GameRng.new(seed_value).derive("layout")
	var layout: LevelLayout
	match str(tier.get("generator", "")):
		"caves": layout = CaveGen.generate(tier, gen)
		"labs": layout = LabGen.generate(tier, gen)
		"flesh": layout = FleshGen.generate(tier, dlvl, gen)
		_: layout = LevelGen.generate(tier, gen)
	_room = Room.new()
	_room.build(layout, tier, dlvl, GameRng.new(seed_value))
	var center := layout.stairs_up
	for t in layout.floor_tiles():
		if _room._edge_tex.has(t):
			center = t
			break
	_room.set_light_radius(14)
	root.add_child(_room)
	_room.update_light(center)
	root.size = Vector2i(640, 480)
	root.canvas_transform = Transform2D(0.0, Vector2(320, 240) - Iso.to_world(center))
	_name = "level%d_seed%d" % [dlvl, seed_value]


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames == 8:
		DirAccess.make_dir_recursive_absolute("user://art_shot")
		root.get_texture().get_image().save_png("user://art_shot/%s.png" % _name)
		print("saved user://art_shot/%s.png" % _name)
		return true
	return false
