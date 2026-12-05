class_name ThresholdWall
extends Node2D
## Threshold (D1 Fire Wall): a line of burning plasma across the cast
## direction. It starts on the target tile and grows a tile a tick to each
## side until something blocks it, for up to six ticks. Each tile burns for
## 10 x (level + 1) x 16 ticks and burns whatever stands in it every tick.

var room: Room
var caster: Player
var level := 0
var _left: Vector2i
var _right: Vector2i
var _left_dir: Vector2i
var _right_dir: Vector2i
var _grow_ticks := 0
var _left_open := true
var _right_open := true
## Burning tiles: { tile, ticks, damage }.
var _flames: Array[Dictionary] = []


## Finds where the wall can stand: the target, or the nearest open tile back
## toward the caster that it can see. Vector2i(-1, -1) if there is none
## (the pattern fizzles and costs nothing, as in D1).
static func find_spot(room: Room, from: Vector2i, toward: Vector2i) -> Vector2i:
	var line := _line(from, toward)
	line.reverse()
	for t in line:
		if t != from and _can_burn(room, t) and room.clear_shot(from, t):
			return t
	return Vector2i(-1, -1)


static func _line(a: Vector2i, b: Vector2i) -> Array[Vector2i]:
	var points: Array[Vector2i] = []
	var steps := maxi(absi(b.x - a.x), absi(b.y - a.y))
	for i in steps + 1:
		var t := float(i) / maxf(steps, 1)
		points.append(Vector2i(roundi(lerpf(a.x, b.x, t)), roundi(lerpf(a.y, b.y, t))))
	return points


static func _can_burn(room: Room, t: Vector2i) -> bool:
	return room.in_bounds(t) and not room.is_opaque(t) \
		and not (room.fixture_at(t) != null and room.fixture_at(t).is_solid())


func start(new_room: Room, new_caster: Player, spot: Vector2i, new_level: int) -> void:
	room = new_room
	caster = new_caster
	level = new_level
	var cast_dir := Iso.step_toward(caster.tile, spot)
	var i := Iso.DIRECTIONS.find(cast_dir)
	_left_dir = Iso.DIRECTIONS[(i + 2) % 8]
	_right_dir = Iso.DIRECTIONS[(i + 6) % 8]
	_left = spot
	_right = spot
	_grow_ticks = int(Patterns.effects()["wall_reach"])
	_ignite(spot)
	z_index = 1  # spans many tiles, so it draws over the sorted scenery
	add_to_group(Room.MOVING_LIGHT)
	room.entities.add_child(self)


## D1 Fire Wall: each flame's light grows as it rises and dies down as it
## goes out (every wall_every-th flame, so a long wall stays cheap).
func light_spots() -> Array:
	var lights: Dictionary = GameData.combat()["missile_lights"]
	var lo := int(lights["wall_min"])
	var hi := int(lights["wall_max"])
	var every := maxi(int(lights["wall_every"]), 1)
	var full := Patterns.wall_ticks(level)
	var spots: Array = []
	for i in _flames.size():
		if i % every != 0:
			continue
		var flame: Dictionary = _flames[i]
		var age: int = full - int(flame["ticks"])
		var r := hi
		if age < 12:
			r = lo + (hi - lo) * age / 12
		elif int(flame["ticks"]) < 12:
			r = lo + (hi - lo) * int(flame["ticks"]) / 12
		spots.append([flame["tile"], r, Color(1.0, 0.45, 0.12)])
	return spots


func _ignite(t: Vector2i) -> void:
	_flames.append({
		"tile": t,
		"ticks": Patterns.wall_ticks(level),
		"damage": Patterns.threshold_damage_64(caster.stats, caster.rng) / 64.0,
	})


func _physics_process(_delta: float) -> void:
	if _grow_ticks > 0:
		_grow_ticks -= 1
		if _left_open:
			_left_open = _can_burn(room, _left + _left_dir)
			if _left_open:
				_left += _left_dir
				_ignite(_left)
		if _right_open:
			_right_open = _can_burn(room, _right + _right_dir)
			if _right_open:
				_right += _right_dir
				_ignite(_right)
	for flame in _flames:
		flame["ticks"] -= 1
		var monster := room.occupant(flame["tile"]) as Monster
		if monster != null and monster.is_alive():
			caster.psi_hit(monster, flame["damage"], "thermal", 0)
	_flames = _flames.filter(func(f: Dictionary) -> bool: return f["ticks"] > 0)
	if _flames.is_empty() and _grow_ticks <= 0:
		queue_free()
	queue_redraw()


func _draw() -> void:
	# fx threshold: frames 0-5 rise, 6-11 loop, 12-17 fade, one strip per tile.
	var f := Art.fx("threshold")
	if not f.is_empty():
		var full := Patterns.wall_ticks(level)
		for flame in _flames:
			var base := Iso.to_world(flame["tile"]) - position
			var age: int = full - int(flame["ticks"])
			var frame := 6 + (Engine.get_physics_frames() / 2 + absi(hash(flame["tile"]))) % 6
			if age < 12:
				frame = age / 2
			elif int(flame["ticks"]) < 12:
				frame = 12 + (11 - int(flame["ticks"])) / 2
			Art.draw_fx(self, f, frame, 0, base)
		return
	for flame in _flames:
		var base := Iso.to_world(flame["tile"]) - position
		var flicker := randf_range(0.8, 1.2)
		draw_colored_polygon(PackedVector2Array([
			base + Vector2(-12, 0), base + Vector2(0, -26 * flicker), base + Vector2(12, 0)]), Color(0.95, 0.35, 0.08, 0.75))
		draw_colored_polygon(PackedVector2Array([
			base + Vector2(-6, 0), base + Vector2(0, -15 * flicker), base + Vector2(6, 0)]), Color(1.0, 0.8, 0.35, 0.85))
