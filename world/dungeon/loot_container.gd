class_name LootContainer
extends Fixture
## Lockers, cabinets, strongboxes, cargo crates, fuel drums and body bags
## (D1's chests, barrels and sarcophagi), and an archive's shelf and reading
## consoles (D1's library bookcase and book stands). Contents roll from the container's
## own seed when it is opened, so a level replays the same.

var kind: String
var seed_value: int
var opened := false


func data() -> Dictionary:
	return GameData.table("levels")["containers"][kind]


func display_name() -> String:
	return trap_label(data()["name"])


## Chests stay in the way once opened; crates and drums are smashed flat.
func is_solid() -> bool:
	return not (opened and kind in ["cargo_crate", "fuel_drum"])


func interact(player: Player) -> void:
	if opened:
		return
	opened = true
	if kind != "fuel_drum":
		Sfx.play("sfx/crate_break" if kind in ["cargo_crate", "body_bag"] else "sfx/container_open", position)
	room.open_container(self, player)
	room.refresh_tile(tile)
	queue_redraw()
	room.spring_trap(self)


## An unread reading console's screen glows.
func glow_prop() -> Dictionary:
	if kind == "reading_console" and not opened:
		return Art.prop("world/labs/props", "archive_desk")
	return {}


func _draw() -> void:
	if kind in ["archive_shelf", "reading_console"]:
		_draw_archive()
		return
	var id := kind
	# The rack and locker overgrown on the deep tiers (art director 2026-12-05).
	var grown: String = { "antechamber": "_cave", "dreaming_flesh": "_flesh" }.get(
		GameData.tier_id(room.dlvl) if room != null else "", "") if kind in ["suit_rack", "weapon_locker"] else ""
	var open_suffix := ""
	if opened:
		open_suffix = "_broken" if kind in ["cargo_crate", "fuel_drum"] else "_open"
	id += open_suffix
	if grown != "" and Art.draw_prop(self, Art.prop("world/workings/containers", kind + grown + open_suffix)):
		return
	if Art.draw_prop(self, Art.prop("world/workings/containers", id)):
		return
	# Without their own art the rack and locker borrow the locker and cabinet.
	id = id.replace("suit_rack", "locker").replace("weapon_locker", "supply_cabinet")
	if Art.draw_prop(self, Art.prop("world/workings/containers", id)):
		return
	match kind:
		"locker", "suit_rack":
			_box(Vector2(18, 10), 44.0, Color(0.42, 0.45, 0.4))
		"supply_cabinet", "weapon_locker":
			_box(Vector2(24, 14), 30.0, Color(0.45, 0.38, 0.28))
		"strongbox":
			_box(Vector2(22, 14), 18.0, Color(0.4, 0.38, 0.42))
		"cargo_crate":
			if opened:
				_rubble(Color(0.45, 0.33, 0.2))
			else:
				_box(Vector2(16, 10), 22.0, Color(0.5, 0.37, 0.22))
		"fuel_drum":
			if opened:
				_rubble(Color(0.2, 0.18, 0.16))
			else:
				draw_rect(Rect2(-8, -26, 16, 26), Color(0.55, 0.16, 0.1))
				draw_rect(Rect2(-8, -20, 16, 3), Color(0.8, 0.65, 0.2))
		"body_bag":
			draw_set_transform(Vector2(0, -2), 0.3, Vector2(1.0, 0.4))
			draw_circle(Vector2.ZERO, 16.0, Color(0.16, 0.18, 0.16) if not opened else Color(0.25, 0.12, 0.1))
			draw_set_transform(Vector2.ZERO)


## Archive pieces reuse the labs' and Workings' props: the shelf darkens once
## searched, the console (a desk with a monitor) goes dark once read.
func _draw_archive() -> void:
	if kind == "reading_console":
		if Art.draw_prop(self, Art.prop("world/labs/props", "archive_desk_off" if opened else "archive_desk")):
			return
		_box(Vector2(8, 6), 26.0, Color(0.4, 0.42, 0.4))
		draw_rect(Rect2(-5, -30, 10, 7), Color(0.1, 0.12, 0.1) if opened else Color(0.3, 0.85, 0.4))
		return
	var tiers: Dictionary = GameData.table("levels")["archives"]["tiers"]
	var tid := GameData.tier_id(room.dlvl) if room != null else ""
	var art := str(tiers.get(tid, tiers["workings"])["shelf_art"])
	var folder := "world/labs/props" if art == "server_rack" else "world/workings/decor"
	var shade := Color(0.6, 0.6, 0.6) if opened else Color.WHITE
	if Art.draw_prop(self, Art.prop(folder, art), Vector2.ZERO, 0, shade):
		return
	_box(Vector2(20, 10), 40.0, Color(0.42, 0.33, 0.24) * shade)


func _box(half: Vector2, height: float, color: Color) -> void:
	var w := Vector2(-half.x, 0)
	var e := Vector2(half.x, 0)
	var n := Vector2(0, -half.y)
	var s := Vector2(0, half.y)
	var up := Vector2(0, -height)
	draw_colored_polygon(PackedVector2Array([w, s, s + up, w + up]), color.darkened(0.15))
	draw_colored_polygon(PackedVector2Array([s, e, e + up, s + up]), color.darkened(0.4))
	var lid := 0.0 if not opened else -6.0
	var top := Vector2(0, lid) + up
	draw_colored_polygon(PackedVector2Array([n + top, e + top, s + top, w + top]), color.lightened(0.1) if not opened else color.darkened(0.6))


func _rubble(color: Color) -> void:
	for i in 4:
		var p := Vector2(-8 + i * 5, -2 + (i % 2) * 3)
		draw_rect(Rect2(p, Vector2(6, 3)), color)
