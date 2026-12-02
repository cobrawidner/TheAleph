extends SceneTree
## Renders the whole town lit, at half size, to user://town_shot.png (and a 1:1
## crop around a tile given as args), to judge the layout. Not headless.
##   <godot> --path . -s res://tests/town_shot.gd [-- x y]

var _room: Room
var _frames := 0
var _crop := Vector2i(-1, -1)


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	_room = Room.new()
	_room.build_town(GameData.table("town"), GameRng.new(1))
	_room.set_light_radius(60)
	root.add_child(_room)
	var center := _room.size / 2
	_room.update_light(center)
	if args.size() >= 2:
		_crop = Vector2i(int(args[0]), int(args[1]))
		root.size = Vector2i(640, 480)
		root.canvas_transform = Transform2D(0.0, Vector2(320, 240) - Iso.to_world(_crop))
	else:
		root.size = Vector2i(1280, 800)


func _center_all() -> void:
	var s := Vector2(root.get_visible_rect().size)
	var c := Iso.to_world(_room.size / 2)
	root.canvas_transform = Transform2D(0.0, Vector2(0.48, 0.48), 0.0, s / 2.0 - c * 0.48)


func _process(_delta: float) -> bool:
	_frames += 1
	if _crop.x < 0 and _frames < 6:
		_center_all()
	if _frames == 8:
		var name := "town_shot" if _crop.x < 0 else "town_shot_%d_%d" % [_crop.x, _crop.y]
		root.get_texture().get_image().save_png("user://%s.png" % name)
		print("saved user://%s.png" % name)
		return true
	return false
