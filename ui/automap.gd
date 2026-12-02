class_name Automap
extends Node2D
## D1's automap (Tab): the walls, doors and stairs the lamp has shown, drawn
## as thin isometric lines over the game, centred on the player. + and - zoom,
## the arrow keys pan, Tab again closes it. Not in town (D1).

const LINE_COLOR := Color(0.55, 0.62, 0.78, 0.9)
const DOOR_COLOR := Color(0.85, 0.6, 0.3, 0.95)
const SEALED_COLOR := Color(0.9, 0.2, 0.15, 0.95)
const STAIRS_COLOR := Color(0.85, 0.85, 0.55, 0.95)
const PLAYER_COLOR := Color(0.95, 0.95, 0.95)
## D1 AutoMapScale: 25 to 200 percent in steps of 5; this is the size of one
## walkable tile relative to the game view.
const SCALE_MIN := 10
const SCALE_MAX := 60
const SCALE_STEP := 5

var room: Room
var player: Player
var scale_percent := 25
var pan := Vector2.ZERO

# The four neighbours and the diamond edge each one shares (corner indices into
# Iso.diamond: 0 top, 1 right, 2 bottom, 3 left).
const SIDES := [[Vector2i(1, 0), 1, 2], [Vector2i(-1, 0), 3, 0], [Vector2i(0, 1), 2, 3], [Vector2i(0, -1), 0, 1]]


func toggle() -> bool:
	if room == null or room.is_town:
		visible = false
		return false
	visible = not visible
	pan = Vector2.ZERO
	queue_redraw()
	return visible


func zoom(steps: int) -> void:
	scale_percent = clampi(scale_percent + steps * SCALE_STEP, SCALE_MIN, SCALE_MAX)
	queue_redraw()


func scroll(direction: Vector2) -> void:
	pan += direction * Iso.TILE_W * 2.0
	queue_redraw()


func _physics_process(_delta: float) -> void:
	if visible:
		if room == null or room.is_town:
			visible = false
		queue_redraw()


func _draw() -> void:
	if room == null or player == null:
		return
	var view := get_viewport_rect().size
	var s := scale_percent / 100.0
	var origin := view / 2.0 - (player.visual_position() + pan) * s
	var to_screen := func(tile: Vector2i) -> Vector2: return origin + Iso.to_world(tile) * s
	var half := Vector2(Iso.TILE_W, Iso.TILE_H) * s / 2.0
	# Only the tiles that can land on screen.
	var center_tile := Iso.to_tile((view / 2.0 - origin) / s)
	var reach := int(view.x / (Iso.TILE_W * s)) + 4
	for y in range(center_tile.y - reach, center_tile.y + reach + 1):
		for x in range(center_tile.x - reach, center_tile.x + reach + 1):
			var t := Vector2i(x, y)
			if not room.is_explored(t):
				continue
			var p: Vector2 = to_screen.call(t)
			if p.x < -half.x * 2 or p.y < -half.y * 2 or p.x > view.x + half.x * 2 or p.y > view.y + half.y * 2:
				continue
			var corners := PackedVector2Array([p + Vector2(0, -half.y), p + Vector2(half.x, 0), p + Vector2(0, half.y), p + Vector2(-half.x, 0)])
			var fixture := room.fixture_at(t)
			if fixture is Door:
				_draw_door(fixture, corners)
				continue
			if room.is_wall(t):
				# A wall line wherever this wall faces seen open floor.
				for side in SIDES:
					var n: Vector2i = t + side[0]
					if room.is_explored(n) and not room.is_wall(n) and room.layout.is_walkable(n):
						draw_line(corners[side[1]], corners[side[2]], LINE_COLOR, 1.0)
			elif fixture is Stairs:
				var inner := PackedVector2Array()
				for c in corners:
					inner.append(p + (c - p) * 0.6)
				inner.append(inner[0])
				draw_polyline(inner, STAIRS_COLOR if fixture.kind != Stairs.Kind.SEALED else SEALED_COLOR, 1.0)
	_draw_player(origin + player.visual_position() * s, s)


func _draw_door(door: Door, corners: PackedVector2Array) -> void:
	# The door sits in a wall that runs along wall_axis; draw it across that line.
	var color := SEALED_COLOR if door.locked else DOOR_COLOR
	var a: Vector2
	var b: Vector2
	if door.wall_axis == Vector2i(1, 0):
		a = (corners[0] + corners[3]) / 2.0
		b = (corners[1] + corners[2]) / 2.0
	else:
		a = (corners[0] + corners[1]) / 2.0
		b = (corners[2] + corners[3]) / 2.0
	draw_line(a, b, color, 2.0 if not door.open else 1.0)


## The player: a small arrow pointing the way they face (D1 draws a cross-shaped arrow).
func _draw_player(at: Vector2, s: float) -> void:
	var dir := Iso.to_world(player.facing).normalized()
	var side := Vector2(-dir.y, dir.x)
	var size := maxf(Iso.TILE_H * s * 0.6, 3.0)
	draw_line(at - dir * size, at + dir * size, PLAYER_COLOR, 1.0)
	draw_line(at + dir * size, at + dir * size * 0.3 + side * size * 0.6, PLAYER_COLOR, 1.0)
	draw_line(at + dir * size, at + dir * size * 0.3 - side * size * 0.6, PLAYER_COLOR, 1.0)
