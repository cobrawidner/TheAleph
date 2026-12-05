class_name Shot
extends Node2D
## A projectile the player sends: a firearm round, an Ember Lance (D1 Firebolt)
## or an Arc Spark (D1 Charged Bolt, which wanders). Walls and closed doors
## stop it. A monster it misses, or one immune to its element, lets it fly on;
## the first monster it hits ends it. Also: a Void Bolt (D1 Bone Spirit: a
## third of the target's life), a Nova Shell (D1 Fireball: bursts over the
## 3 x 3 where it stops) and Resonance Ring balls (D1 Nova: fly through
## monsters, hitting each once).

enum Kind { ROUND, LANCE, SPARK, VOID, FIREBALL, RING }

## D1 Charged Bolt's turning pattern: -1 turns left, 1 right, 0 straight on.
const SPARK_PATH := [-1, 0, 1, -1, 0, 1, -1, -1, 0, 0, 1, 1, 0, 1, -1, 0]

var kind := Kind.ROUND
var room: Room
var caster: Player
var velocity := Vector2.ZERO
var speed := 0.0
var start_tile: Vector2i
var tile: Vector2i
var damage := 0.0
var element := "none"
var ticks_left := 256
var color := Color.WHITE
var _draw_from := Vector2.ZERO
var _draw_to := Vector2.ZERO
var _spark_dir := 0
var _spark_step := 0
var _turn_in := 0
var _already_hit := {}
var _pierced := 0
var _light_r := 0


## Starts the shot from the caster toward `toward`, adds it to the room.
## `from` launches it from another tile (a Sentinel Drone's firebolts).
func launch(new_room: Room, new_caster: Player, new_kind: Kind, toward: Vector2i, new_speed: float, from := Vector2i(-9999, -9999)) -> void:
	room = new_room
	caster = new_caster
	kind = new_kind
	speed = new_speed
	start_tile = caster.tile if from == Vector2i(-9999, -9999) else from
	tile = start_tile
	_draw_to = Iso.to_world(start_tile)
	_draw_from = _draw_to
	position = _draw_to
	ticks_left = int(Patterns.effects()["max_flight_ticks"])
	var aim := Iso.to_world(toward) - position
	if toward == start_tile:
		aim = Iso.to_world(caster.facing)
	velocity = aim.normalized() * speed
	match kind:
		Kind.ROUND: color = Color(1.0, 0.86, 0.55)
		Kind.LANCE: color = Color(1.0, 0.45, 0.12)
		Kind.SPARK:
			color = Color(0.55, 0.75, 1.0)
			_spark_dir = Iso.DIRECTIONS.find(Iso.step_toward(start_tile, toward) if toward != start_tile else caster.facing)
			_spark_step = caster.rng.range_int(1, 15)
		Kind.VOID: color = Color(0.55, 0.3, 0.75)
		Kind.FIREBALL: color = Color(1.0, 0.55, 0.15)
		Kind.RING: color = Color(0.6, 0.8, 1.0)
	# D1 missile lights: a spell lights its way; rounds (arrows) and Ring balls (Nova) don't.
	_light_r = LightFlash.radius_of(LIGHT_KIND.get(kind, ""))
	if _light_r > 0:
		add_to_group(Room.MOVING_LIGHT)
	room.entities.add_child(self)


const LIGHT_KIND := { Kind.LANCE: "lance", Kind.SPARK: "spark", Kind.VOID: "void", Kind.FIREBALL: "fireball" }


func light_spots() -> Array:
	return [[tile, _light_r, color]]


func _process(_delta: float) -> void:
	position = _draw_from.lerp(_draw_to, Engine.get_physics_interpolation_fraction())


func _physics_process(_delta: float) -> void:
	_draw_from = _draw_to
	ticks_left -= 1
	if kind == Kind.SPARK:
		_wander()
	_draw_to += velocity
	tile = Iso.to_tile(_draw_to)
	if ticks_left <= 0 or not room.in_bounds(tile) or room.is_opaque(tile) \
			or (room.fixture_at(tile) != null and room.fixture_at(tile).is_solid()):
		if kind == Kind.FIREBALL:
			_explode(Iso.to_tile(_draw_from))
		else:
			_impact(_draw_from)
		queue_free()
		return
	var monster := room.occupant(tile) as Monster
	if monster != null and monster.data.get("ally", false):
		monster = null
	if kind == Kind.RING:
		if monster != null and monster.is_alive() and not _already_hit.has(monster):
			_already_hit[monster] = true
			_hit(monster)
	elif kind == Kind.FIREBALL:
		if monster != null and monster.is_alive():
			_explode(tile)
			queue_free()
			return
	elif monster != null and monster.is_alive() and not _already_hit.has(monster) and _hit(monster):
		if kind != Kind.ROUND:
			Sfx.play("sfx/impact_thermal" if element == "thermal" else "sfx/impact_arc", _draw_to, -6.0)
		_impact(_draw_to)
		# Signal: a round carries on through its first target.
		if kind == Kind.ROUND and _pierced == 0 and caster.stats.b("pierce") > 0:
			_pierced = 1
			_already_hit[monster] = true
		else:
			queue_free()
	queue_redraw()


func _hit(monster: Monster) -> bool:
	var distance := maxi(absi(tile.x - start_tile.x), absi(tile.y - start_tile.y))
	if kind == Kind.ROUND:
		return caster.shot_hit(monster, distance)
	if kind == Kind.VOID:
		return caster.psi_hit(monster, maxf(floorf(monster.life / 3.0), 1.0), element, distance)
	return caster.psi_hit(monster, damage, element, distance)


## D1 Fireball's burst: every monster on the 3 x 3 around `at` rolls to be hit.
func _explode(at: Vector2i) -> void:
	Sfx.play("sfx/explosion", Iso.to_world(at), -4.0)
	for dy in [-1, 0, 1]:
		for dx in [-1, 0, 1]:
			var m := room.occupant(at + Vector2i(dx, dy)) as Monster
			if m != null and m.is_alive() and not m.data.get("ally", false):
				tile = at + Vector2i(dx, dy)
				_hit(m)
	LightFlash.burst(room, at, LightFlash.radius_of("explosion"), color, LightFlash.radius_of("explosion_ticks"))
	if FxOnce.play(room, "explosion", Iso.to_world(at)) != null:
		return
	var flash := BurstFlash.new()
	flash.position = Iso.to_world(at)
	room.entities.add_child(flash)


## Each kind's flight strip (16 headings) and the burst where it stops.
const FX := { Kind.ROUND: "tracer", Kind.LANCE: "ember_lance", Kind.SPARK: "arc_spark",
	Kind.VOID: "void_bolt", Kind.FIREBALL: "ember_lance", Kind.RING: "arc_spark" }


func _impact(at: Vector2) -> void:
	var id: String = FX[kind] + "_impact" if kind != Kind.ROUND else "hit_sparks"
	if _light_r > 0:
		LightFlash.burst(room, Iso.to_tile(at), LightFlash.radius_of("impact"), color, LightFlash.radius_of("impact_ticks"))
	FxOnce.play(room, id, at + Vector2(0, -22))


## D1 Charged Bolt: every 16 ticks the spark picks a new heading from the
## turning pattern, one step left or right of its last.
func _wander() -> void:
	if _turn_in > 0:
		_turn_in -= 1
		return
	_spark_dir = (_spark_dir + SPARK_PATH[_spark_step] + 8) % 8
	_spark_step = (_spark_step + 1) % SPARK_PATH.size()
	velocity = Iso.to_world(Iso.DIRECTIONS[_spark_dir]).normalized() * speed
	_turn_in = int(Patterns.effects()["spark_turn_ticks"])


func _draw() -> void:
	var lift := Vector2(0, -22)
	var f := Art.fx(FX[kind])
	if not f.is_empty():
		Art.draw_fx(self, f, int(Engine.get_physics_frames() / 2), Art.dir16(velocity), lift, Color.WHITE,
			1.5 if kind == Kind.FIREBALL else 1.0)
		return
	match kind:
		Kind.ROUND:
			draw_line(lift, lift - velocity.normalized() * 10.0, Color(color, 0.6), 1.0)
			draw_circle(lift, 1.5, color)
		Kind.LANCE:
			draw_line(lift, lift - velocity.normalized() * 14.0, Color(color, 0.45), 3.0)
			draw_circle(lift, 3.5, color)
			draw_circle(lift, 1.8, Color(1.0, 0.9, 0.6))
		Kind.VOID:
			draw_circle(lift, 4.0, Color(0.15, 0.05, 0.2))
			draw_arc(lift, 4.5, 0.0, TAU, 12, color, 1.5)
		Kind.FIREBALL:
			draw_circle(lift, 5.0, Color(1.0, 0.35, 0.05, 0.8))
			draw_circle(lift, 3.0, Color(1.0, 0.85, 0.4))
		Kind.RING:
			draw_circle(lift, 3.0, Color(0.55, 0.75, 1.0, 0.8))
			draw_circle(lift, 1.5, Color(0.95, 0.98, 1.0))
		Kind.SPARK:
			var jag := Vector2(randf_range(-3, 3), randf_range(-3, 3))
			draw_line(lift - jag, lift + jag, color, 1.0)
			draw_circle(lift, 2.0, Color(0.85, 0.92, 1.0))



## A short burst of light where a Nova Shell goes off.
class BurstFlash extends Node2D:
	var ticks := 8

	func _physics_process(_delta: float) -> void:
		ticks -= 1
		if ticks <= 0:
			queue_free()
		queue_redraw()

	func _draw() -> void:
		draw_set_transform(Vector2(0, -10), 0.0, Vector2(1.0, 0.55))
		draw_circle(Vector2.ZERO, 40.0 * (1.0 - ticks / 10.0) + 10.0, Color(1.0, 0.5, 0.1, ticks / 10.0))
