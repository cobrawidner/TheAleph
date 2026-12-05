class_name PulseBurst
extends Node2D
## Pulse (D1 Flash): for 19 ticks a burst strikes every tile around the
## caster each tick. The caster can't be hurt while it lasts, as in D1.

var room: Room
var caster: Player
var center: Vector2i
var damage := 0.0
var ticks := 0


func start(new_room: Room, new_caster: Player, new_level: int) -> void:
	room = new_room
	caster = new_caster
	center = caster.tile
	ticks = int(Patterns.effects()["pulse_ticks"])
	damage = Patterns.pulse_damage_64(caster.stats, new_level, caster.rng) / 64.0
	caster.invulnerable_ticks = ticks
	position = Iso.to_world(center)
	add_to_group(Room.MOVING_LIGHT)
	room.entities.add_child(self)


func light_spots() -> Array:
	return [[center, LightFlash.radius_of("pulse"), Color(0.6, 0.8, 1.0)]]


func _physics_process(_delta: float) -> void:
	ticks -= 1
	for d in Iso.DIRECTIONS:
		var monster := room.occupant(center + d) as Monster
		if monster != null and monster.is_alive():
			caster.psi_hit(monster, damage, "arc", 0)
	if ticks <= 0:
		queue_free()
	queue_redraw()


func _draw() -> void:
	var f := Art.fx("pulse_burst")
	if not f.is_empty():
		var total := int(Patterns.effects()["pulse_ticks"])
		Art.draw_fx(self, f, (total - ticks) * int(f["frames"]) / maxi(total, 1), 0, Vector2.ZERO, Color.WHITE, 1.4)
		return
	var r := 20.0 + (19 - ticks) * 2.5
	draw_set_transform(Vector2(0, -8), 0.0, Vector2(1.0, 0.5))
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 32, Color(0.55, 0.75, 1.0, clampf(ticks / 19.0, 0.2, 0.9)), 3.0)
	draw_arc(Vector2.ZERO, r * 0.7, 0.0, TAU, 24, Color(0.85, 0.95, 1.0, 0.5), 1.5)
	draw_set_transform(Vector2.ZERO)
