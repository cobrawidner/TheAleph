class_name Arch
extends Fixture
## A permanent open passage through a wall (D1 Cathedral's arches): where a
## corridor meets a room without a door. Never solid, never blocks light, not
## something to click. Drawn from the tier's door.json "arches" styles,
## picked by the tile.

const HEIGHT := 50.0

## Direction the wall runs through the arch: (1, 0) or (0, 1).
var wall_axis := Vector2i(1, 0)
var color := Color(0.42, 0.4, 0.36)


func _draw() -> void:
	if room != null and room.art.has("door"):
		var a: Dictionary = room.art
		var doc: Variant = Art.json(str(a["door_dir"]) + "/door.json")
		if doc is Dictionary and doc.get("arches", []).size() > 0:
			var styles: Array = doc["arches"]
			var style := str(styles[posmod(tile.x * 92821 ^ tile.y * 68917, styles.size())])
			var key := "arch_%s_%s" % [style, "L" if wall_axis == Vector2i(1, 0) else "R"]
			if doc["files"].has(key):
				var t := Art.tex(str(a["door_dir"]) + "/" + str(doc["files"][key]))
				if t != null:
					draw_texture(t, -Vector2(doc["anchor"][0], doc["anchor"][1]), Color(a.get("door_tint", "#ffffff")))
					return
	# Placeholder: two posts and a lintel.
	var along := Iso.to_world(wall_axis) / 2.0
	var up := Vector2(0, -HEIGHT)
	for side in [-1.0, 1.0]:
		var p: Vector2 = along * side * 0.9
		draw_line(p, p + up, color.darkened(0.2), 5.0)
	draw_line(-along * 0.9 + up, along * 0.9 + up, color.darkened(0.2), 5.0)
