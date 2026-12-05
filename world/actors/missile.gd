class_name Missile
extends Node2D
## A thrown charge (D1's arrow) flying in a straight line. Walls and closed
## doors stop it; it passes over monsters and only hits the player.
## Traps fire these too (launch_trap): D1 trap missiles, from a wall launcher
## or a trapped chest, with the trap's own damage and to-hit (Traps).

var room: Room
var source: Dictionary
var velocity: Vector2
var start_tile: Vector2i
var tile: Vector2i
var max_distance: float
var traveled := 0.0
var color := Color.WHITE
var rng: GameRng
var _draw_from := Vector2.ZERO
var _draw_to := Vector2.ZERO
## A trap's missile: its kind (Traps.KINDS) and fixed damage range.
var trap_kind := ""
var trap_damage := Vector2.ONE
## Nova balls share this so one nova hits the hero once.
var shared_hits: Dictionary = {}
## D1 missile lights: magic bolts and trap firebolts / lightning light their way.
var _light_r := 0


## D1 AddMissile(..., TARGET_PLAYERS, -1): a trap firing from `from` toward
## `target`. A nova bursts all round instead, 16 balls that hit once between them.
static func launch_trap(room: Room, kind: String, from: Vector2i, target: Vector2i) -> void:
	var damage := Traps.damage_range(kind, room.dlvl, room.trap_rng)
	if kind == "nova":
		var hits := {}
		for i in 16:
			var ball := Missile.new()
			ball.shared_hits = hits
			var dir := Vector2.from_angle(TAU * i / 16.0)
			ball._start_trap(room, kind, damage, from, Iso.to_world(from) + dir * 100.0)
		return
	var shot := Missile.new()
	shot._start_trap(room, kind, damage, from, Iso.to_world(target))


func _start_trap(new_room: Room, kind: String, damage: Vector2, from: Vector2i, toward: Vector2) -> void:
	room = new_room
	trap_kind = kind
	trap_damage = damage
	rng = room.trap_rng
	var spec: Dictionary = Traps.KINDS[kind]
	source = { "trap": kind }
	color = Color(spec["color"])
	start_tile = from
	tile = from
	_draw_to = Iso.to_world(from)
	_draw_from = _draw_to
	position = _draw_to
	var aim := toward - position
	if aim == Vector2.ZERO:
		aim = Vector2(1, 0)
	velocity = aim.normalized() * float(spec["speed"])
	max_distance = (6.0 if kind == "nova" else 20.0) * Iso.TILE_W / 2.0
	_set_light(LightFlash.radius_of("trap_" + kind))
	room.entities.add_child(self)


func launch(new_room: Room, thrower: Monster, target: Vector2i) -> void:
	room = new_room
	source = thrower.data
	rng = thrower.rng
	var spec: Dictionary = source["missile"]
	color = Color(spec["color"])
	start_tile = thrower.tile
	tile = start_tile
	_draw_to = Iso.to_world(start_tile)
	_draw_from = _draw_to
	position = _draw_to
	var aim := Iso.to_world(target) - position
	velocity = aim.normalized() * float(spec["speed"])
	max_distance = float(spec["range"]) * Iso.TILE_W / 2.0
	if spec.get("magic", false):
		var r := LightFlash.radius_of("monster_" + str(spec.get("element", "")))
		_set_light(r if r > 0 else LightFlash.radius_of("monster_magic"))
	room.entities.add_child(self)


func _set_light(r: int) -> void:
	_light_r = r
	if r > 0:
		add_to_group(Room.MOVING_LIGHT)


func light_spots() -> Array:
	return [[tile, _light_r, color]]


func _process(_delta: float) -> void:
	position = _draw_from.lerp(_draw_to, Engine.get_physics_interpolation_fraction())


func _physics_process(_delta: float) -> void:
	_draw_from = _draw_to
	_draw_to += velocity
	traveled += velocity.length()
	tile = Iso.to_tile(_draw_to)
	visible = room.shade_at(tile) > 0.0
	# A wall launcher's own tile is wall; chests let missiles pass (D1 MissilesPassThrough).
	var fixture := room.fixture_at(tile) if room.in_bounds(tile) else null
	var stopped := tile != start_tile and (room.is_opaque(tile) or (fixture != null and fixture.is_solid() and not fixture is LootContainer))
	if traveled > max_distance or not room.in_bounds(tile) or stopped:
		_end()
		return
	var player := room.occupant(tile) as Player
	if player != null and player.is_alive():
		var distance := maxi(absi(tile.x - start_tile.x), absi(tile.y - start_tile.y))
		if trap_kind != "":
			_trap_hit(player, distance)
			return
		var spec: Dictionary = source["missile"]
		var element: String = spec.get("element", "")
		var roll: Dictionary
		if spec.get("magic", false):
			roll = Combat.roll_monster_spell(source, element, player.stats, distance, room.dlvl, player.can_block(), rng)
		else:
			roll = Combat.roll_monster_missile(source, player.stats, distance, room.dlvl, player.can_block(), rng)
			roll["damage"] = Combat.resisted(roll["damage"], element, player.stats)
		if roll["blocked"]:
			player.on_blocked()
		elif roll["hit"]:
			player.receive_damage(roll["damage"])
		_end()
	queue_redraw()


func _trap_hit(player: Player, distance: int) -> void:
	_end()
	if shared_hits.has(player):
		return
	shared_hits[player] = true
	var roll := Traps.roll_hit(trap_kind, trap_damage, player.stats, distance, room.dlvl, player.can_block(), rng)
	if roll["blocked"]:
		player.on_blocked()
	elif roll["hit"]:
		var element: String = Traps.KINDS[trap_kind]["element"]
		if element in ["thermal", "arc"]:
			Sfx.play("sfx/impact_" + element, position, -4.0)
		player.receive_damage(roll["damage"])


func _draw() -> void:
	var lift := Vector2(0, -22)
	if trap_kind == "lightning":
		draw_line(lift, lift - velocity * 1.6, Color(color, 0.5), 3.0)
		draw_line(lift, lift - velocity * 1.6, Color.WHITE, 1.0)
		return
	if trap_kind in ["firebolt", "nova"]:
		draw_circle(lift, 5.0, Color(color, 0.35))
		draw_circle(lift, 3.0, color)
		return
	# Charge-Thralls throw blasting charges; the rest are bolts of their colour.
	if source.get("family", "") == "drill_thralls" and Art.draw_fx(self, Art.fx("thrown_charge"), int(traveled / 12.0), 0, lift):
		return
	draw_line(lift, lift - velocity * 0.8, Color(color, 0.4), 2.0)
	draw_circle(lift, 2.5, color)


## Gone: a lit missile's light dies away where it stopped (D1 ExpLight).
func _end() -> void:
	if _light_r > 0:
		LightFlash.burst(room, tile if room.in_bounds(tile) and not room.is_opaque(tile) else Iso.to_tile(_draw_from),
			LightFlash.radius_of("impact"), color, LightFlash.radius_of("impact_ticks"))
	queue_free()
