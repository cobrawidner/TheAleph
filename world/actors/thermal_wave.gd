class_name ThermalWave
extends Node2D
## Thermal Wave (D1 Flame Wave): a line of fire across the caster's aim,
## level / 2 + 2 segments each side of the centre, rolling forward at 16
## pixels a tick. Each segment burns every monster it passes over once (it
## doesn't stop on a hit) and dies at a wall.

var room: Room
var caster: Player
## Live segments: { pos: Vector2, hit: {} }.
var _segments: Array[Dictionary] = []
var _velocity := Vector2.ZERO
var _ticks := 0
var _damage := 0


func start(new_room: Room, new_caster: Player, toward: Vector2i, level: int) -> void:
	room = new_room
	caster = new_caster
	var dir := Iso.step_toward(caster.tile, toward) if toward != caster.tile else caster.facing
	var first := caster.tile + dir
	if not room.is_passable(first) and room.is_opaque(first):
		return
	_velocity = Iso.to_world(dir).normalized() * float(Patterns.effects()["wave_speed"])
	_damage = Patterns.wave_damage(caster.stats, caster.rng)
	_ticks = int(Patterns.effects()["max_flight_ticks"])
	var i := Iso.DIRECTIONS.find(dir)
	var left: Vector2i = Iso.DIRECTIONS[(i + 2) % 8]
	var right: Vector2i = Iso.DIRECTIONS[(i + 6) % 8]
	_add(first)
	for side in [left, right]:
		var t := first
		for k in Patterns.wave_segments(level):
			t += side
			if room.is_opaque(t) or not room.in_bounds(t):
				break
			_add(t)
	z_index = 1
	add_to_group(Room.MOVING_LIGHT)
	room.entities.add_child(self)


## Every other flame of the wave lights its way (the whole line would be one blaze anyway).
func light_spots() -> Array:
	var r := LightFlash.radius_of("wave")
	var spots: Array = []
	for i in _segments.size():
		if i % 2 == 0:
			spots.append([Iso.to_tile(_segments[i]["pos"]), r, Color(1.0, 0.5, 0.15)])
	return spots


func _add(t: Vector2i) -> void:
	_segments.append({ "pos": Iso.to_world(t), "hit": {} })


func _physics_process(_delta: float) -> void:
	_ticks -= 1
	for seg in _segments:
		seg["pos"] += _velocity
		var t := Iso.to_tile(seg["pos"])
		if not room.in_bounds(t) or room.is_opaque(t):
			seg["dead"] = true
			continue
		var m := room.occupant(t) as Monster
		if m != null and m.is_alive() and not m.data.get("ally", false) and not seg["hit"].has(m):
			seg["hit"][m] = true
			caster.psi_hit(m, _damage, "thermal", maxi(absi(t.x - caster.tile.x), absi(t.y - caster.tile.y)))
	_segments = _segments.filter(func(s: Dictionary) -> bool: return not s.get("dead", false))
	if _segments.is_empty() or _ticks <= 0:
		queue_free()
	queue_redraw()


func _draw() -> void:
	for seg in _segments:
		var p: Vector2 = seg["pos"]
		if room.shade_at(Iso.to_tile(p)) <= 0.0:
			continue
		var flick := randf_range(0.8, 1.0)
		draw_colored_polygon(PackedVector2Array([p + Vector2(-10, 0), p + Vector2(10, 0), p + Vector2(4, -26 * flick), p + Vector2(-4, -22 * flick)]), Color(1.0, 0.45, 0.1, 0.8))
		draw_colored_polygon(PackedVector2Array([p + Vector2(-5, 0), p + Vector2(5, 0), p + Vector2(0, -16 * flick)]), Color(1.0, 0.85, 0.4, 0.9))
