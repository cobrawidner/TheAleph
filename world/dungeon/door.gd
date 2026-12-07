class_name Door
extends Fixture
## A bulkhead door. Closed, it blocks movement and light; tier-1 monsters
## can't open doors (as in D1), so closing one buys time.

const HEIGHT := 50.0

var open := false
## Direction the wall runs through the door: (1, 0) or (0, 1).
var wall_axis := Vector2i(1, 0)
var color := Color(0.42, 0.4, 0.36)
## A sealed door (SIGMA's vault, Hale's last stand) won't open for anyone until
## its quest unlocks it. `lock_line` is what it says when tried (quests.json lines).
## `key_quest` names the quest whose items open it from the player's side.
var locked := false
var lock_line := ""
var key_quest := ""


func display_name() -> String:
	if locked:
		return "Sealed door"
	return "Open door" if open else trap_label("Door")


func is_solid() -> bool:
	return not open


func blocks_light() -> bool:
	return not open


func interact(player: Player) -> void:
	if locked:
		if player != null and room.door_key_used(self, player):
			return
		if player != null:
			room.message.emit(QuestLog.line(lock_line))
		return
	if open and (room.occupant(tile) != null or room.ground_item_at_tile(tile) != null):
		return
	open = not open
	Sfx.play("sfx/door_open" if open else "sfx/door_close", position)
	room.refresh_tile(tile)
	queue_redraw()
	if open:
		room.spring_trap(self)


## Which door style this door wears: door.json's "locked" for a sealed door,
## otherwise one of its "doors" picked by the tile (same door, same look, every
## time). Without those lists, the tier's art "door" / "door_locked".
func style(doc: Variant, a: Dictionary) -> String:
	if doc is Dictionary:
		if locked and doc.has("locked"):
			return str(doc["locked"])
		if not locked and doc.get("doors", []).size() > 0:
			var styles: Array = doc["doors"]
			return str(styles[posmod(tile.x * 92821 ^ tile.y * 68917, styles.size())])
	return str(a["door_locked"] if locked else a["door"])


func _draw() -> void:
	# The tier's door image: L stands in a wall running along x, R along y.
	if room != null and room.art.has("door"):
		var a: Dictionary = room.art
		var doc: Variant = Art.json(str(a["door_dir"]) + "/door.json")
		var key := "%s_%s_%s" % [style(doc, a), "open" if open else "closed",
			"L" if wall_axis == Vector2i(1, 0) else "R"]
		if doc is Dictionary and doc["files"].has(key):
			var t := Art.tex(str(a["door_dir"]) + "/" + str(doc["files"][key]))
			if t != null:
				draw_texture(t, -Vector2(doc["anchor"][0], doc["anchor"][1]), Color(a.get("door_tint", "#ffffff")))
				return
	var along := Iso.to_world(wall_axis) / 2.0
	var up := Vector2(0, -HEIGHT)
	if open:
		for side in [-1.0, 1.0]:
			var p: Vector2 = along * side * 0.9
			draw_line(p, p + up, color.darkened(0.2), 4.0)
		draw_line(-along * 0.9 + up, along * 0.9 + up, color.darkened(0.2), 4.0)
		return
	var thick := Iso.to_world(Vector2i(1, 1) - wall_axis) / 8.0
	draw_colored_polygon(PackedVector2Array([-along - thick, along - thick, along - thick + up, -along - thick + up]), color.darkened(0.25))
	draw_colored_polygon(PackedVector2Array([-along + thick, along + thick, along + thick + up, -along + thick + up]), color)
	draw_colored_polygon(PackedVector2Array([-along - thick + up, along - thick + up, along + thick + up, -along + thick + up]), color.lightened(0.15))
	draw_line(along * 0.0 + thick + Vector2(0, -6), thick + up * 0.85, Color(0.75, 0.55, 0.15), 1.0)
	if locked:
		draw_circle(thick + up * 0.92, 2.0, Color(0.9, 0.15, 0.1))
