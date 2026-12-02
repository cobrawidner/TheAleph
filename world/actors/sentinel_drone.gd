class_name SentinelDrone
extends Node2D
## Sentinel Drone (D1 Guardian): a turret on the floor near the target. Every
## 16 ticks it fires a thermal bolt (D1 Firebolt) at a monster within 6 tiles
## it has a clear line to, for min(level + clvl / 2, 30) x 16 ticks.

var room: Room
var caster: Player
var level := 0
var tile: Vector2i
var ticks := 0
var _cooldown := 0


## Finds a free floor tile within 5 of `near` that the caster can see. Returns
## false (the pattern fizzles) if there is none.
func start(new_room: Room, new_caster: Player, near: Vector2i, new_level: int) -> bool:
	room = new_room
	caster = new_caster
	level = new_level
	var spot := Vector2i(-1, -1)
	for r in int(Patterns.effects()["teleport_search"]) + 1:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var t := near + Vector2i(dx, dy)
				if spot == Vector2i(-1, -1) and room.is_passable(t) and room.occupant(t) == null \
						and room.fixture_at(t) == null and room.clear_shot(caster.tile, t):
					spot = t
	if spot == Vector2i(-1, -1):
		return false
	tile = spot
	position = Iso.to_world(tile)
	ticks = Patterns.sentinel_ticks(caster.stats, level)
	room.entities.add_child(self)
	return true


func _physics_process(_delta: float) -> void:
	ticks -= 1
	_cooldown -= 1
	if ticks <= 0 or room == null:
		queue_free()
		return
	if _cooldown <= 0:
		_cooldown = int(Patterns.effects()["guardian_fire_ticks"])
		var target := _pick_target()
		if target != null:
			var bolt := Shot.new()
			bolt.damage = Patterns.sentinel_damage(caster.stats, level, caster.rng)
			bolt.element = "thermal"
			bolt.launch(room, caster, Shot.Kind.LANCE, target.tile, Patterns.bolt_speed(level), tile)
			Sfx.play("sfx/cast_thermal", position, -8.0)
	visible = room.shade_at(tile) > 0.0
	queue_redraw()


## The nearest live monster within range on a clear line.
func _pick_target() -> Monster:
	var best: Monster = null
	var reach := int(Patterns.effects()["guardian_range"])
	for m in room.monsters():
		if not m.is_alive() or m.data.get("ally", false) or m.faded:
			continue
		var d := maxi(absi(m.tile.x - tile.x), absi(m.tile.y - tile.y))
		if d <= reach and room.clear_shot(tile, m.tile) and (best == null or d < maxi(absi(best.tile.x - tile.x), absi(best.tile.y - tile.y))):
			best = m
	return best


func _draw() -> void:
	draw_set_transform(Vector2(0, -2), 0.0, Vector2(1.0, 0.5))
	draw_circle(Vector2.ZERO, 9.0, Color(0, 0, 0, 0.5))
	draw_set_transform(Vector2.ZERO)
	draw_rect(Rect2(-3, -20, 6, 18), Color(0.4, 0.42, 0.45))
	draw_circle(Vector2(0, -24), 6.0, Color(0.35, 0.37, 0.4))
	draw_circle(Vector2(0, -24), 2.5, Color(1.0, 0.5, 0.15) if _cooldown > 12 else Color(0.6, 0.25, 0.1))
