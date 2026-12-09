class_name Actor
extends Node2D
## Anything that stands on a tile and acts on D1's 20 Hz tick (the physics
## tick): the player and monsters. Walking occupies both tiles until the step
## ends, as in D1. Placeholder art is drawn in _draw.

enum State { IDLE, WALK, ATTACK, HIT_RECOVERY, DYING, DEAD }

const BODY_HEIGHT := 34.0

var room: Room
var tile: Vector2i
var facing := Vector2i(1, 1)
var state := State.IDLE
var state_tick := 0
var body_color := Color.WHITE
var eye_color := Color.WHITE
var body_scale := 1.0

var walk_ticks := 8
var attack_ticks := 16
var attack_action_tick := 9
var hit_recovery_ticks := 6
var death_ticks := 20

var _walk_from: Vector2i
# Where the actor was drawn at the last two ticks; frames blend between them.
var _draw_from := Vector2.ZERO
var _draw_to := Vector2.ZERO
var _pending_hit_recovery := false


func place(new_room: Room, start: Vector2i) -> void:
	room = new_room
	tile = start
	snap_position(Iso.to_world(tile))
	room.occupy(self, tile)


func is_alive() -> bool:
	return state != State.DYING and state != State.DEAD


## Jumps straight to a position with no blending (placing, dying, loading).
func snap_position(p: Vector2) -> void:
	_draw_from = p
	_draw_to = p
	position = p


## Where to draw this frame: between the last two ticks (the game ticks at 20 Hz).
func visual_position() -> Vector2:
	return _draw_from.lerp(_draw_to, Engine.get_physics_interpolation_fraction())


func _process(_delta: float) -> void:
	position = visual_position()


func _physics_process(_delta: float) -> void:
	_draw_from = _draw_to
	state_tick += 1
	_clock += 1
	match state:
		State.IDLE:
			_think()
		State.WALK:
			_stride += 1
			var t := minf(float(state_tick) / walk_ticks, 1.0)
			_draw_to = Iso.to_world(_walk_from).lerp(Iso.to_world(tile), t)
			if state_tick >= walk_ticks:
				room.vacate(self, _walk_from)
				if _pending_hit_recovery:
					_pending_hit_recovery = false
					_set_state(State.HIT_RECOVERY)
				else:
					_set_state(State.IDLE)
					_think()
		State.ATTACK:
			if state_tick == attack_action_tick:
				_on_attack_action()
			if state == State.ATTACK and state_tick >= attack_ticks:
				_set_state(State.IDLE)
				_think()
		State.HIT_RECOVERY:
			if state_tick >= hit_recovery_ticks:
				_set_state(State.IDLE)
				_on_hit_recovery_done()
				_think()
		State.DYING:
			if state_tick >= death_ticks:
				_set_state(State.DEAD)
	_update_light()
	queue_redraw()


func start_walk(to: Vector2i) -> void:
	_walk_from = tile
	facing = to - tile
	tile = to
	room.occupy(self, to)
	_set_state(State.WALK)


func start_attack(direction: Vector2i) -> void:
	facing = direction
	_set_state(State.ATTACK)


## Interrupts an attack. A step in progress finishes first.
func start_hit_recovery() -> void:
	if state == State.WALK:
		_pending_hit_recovery = true
	elif is_alive():
		_set_state(State.HIT_RECOVERY)


func start_dying() -> void:
	if state == State.WALK:
		room.vacate(self, _walk_from)
		snap_position(Iso.to_world(tile))
	room.vacate(self, tile)
	_set_state(State.DYING)


## Puts a dead actor straight into its corpse state (used when loading a level).
func become_corpse() -> void:
	room.vacate(self, tile)
	snap_position(Iso.to_world(tile))
	_set_state(State.DEAD)
	queue_redraw()


func _set_state(new_state: State) -> void:
	state = new_state
	state_tick = 0


# Overridden by Player and Monster.
func _think() -> void:
	pass


func _on_attack_action() -> void:
	pass


func _on_hit_recovery_done() -> void:
	pass


func _update_light() -> void:
	var shade := room.shade_at(tile)
	visible = shade > 0.0
	modulate = room.light_color(shade) * room.glow_tint(tile)


## Ticks per idle frame (idle animations loop on their own clock).
const IDLE_TICKS_PER_FRAME := 3

## This actor's sprite set (Art.sprite), or {} to draw the placeholder.
var sprite: Dictionary = {}
var sprite_scale := 1.0
## Colour multiplied into the sprite (stone, hit flash) on top of the light.
var sprite_tint := Color.WHITE
var _clock := 0
## Ticks spent walking, kept across steps: a walk cycle (both legs) spans
## STRIDE_TILES tiles, one step per tile, so figures don't scurry.
var _stride := 0
const STRIDE_TILES := 2


## The animation and frame to show now: [name, frame]. Player and Monster add theirs.
func _anim() -> Array:
	match state:
		State.WALK:
			return ["walk", _stride_frame()]
		State.ATTACK:
			return ["attack", _frame_of("attack", attack_ticks)]
		State.HIT_RECOVERY:
			return ["hit", _frame_of("hit", hit_recovery_ticks)]
		State.DYING:
			return ["death", _frame_of("death", death_ticks)]
		State.DEAD:
			return ["death", 999]
	return ["idle", _clock / IDLE_TICKS_PER_FRAME]


func _stride_frame() -> int:
	if not sprite["anims"].has("walk"):
		return 0
	var frames: int = sprite["anims"]["walk"]["frames"]
	var cycle := maxi(walk_ticks * STRIDE_TILES, 1)
	return (_stride % cycle) * frames / cycle


## The frame of `anim` reached after state_tick of `ticks`.
func _frame_of(anim: String, ticks: int) -> int:
	if not sprite["anims"].has(anim):
		return 0
	var frames: int = sprite["anims"][anim]["frames"]
	return mini(state_tick * frames / maxi(ticks, 1), frames - 1)


func _draw() -> void:
	if not sprite.is_empty():
		_draw_sprite()
		return
	_draw_placeholder()


func _draw_sprite() -> void:
	var a := _anim()
	var anim: String = a[0]
	var frame: int = a[1]
	if not sprite["anims"].has(anim):
		anim = "idle"
		frame = 0
	if anim == "idle":
		frame = posmod(frame, int(sprite["anims"]["idle"]["frames"])) if sprite["anims"].has("idle") else 0
	var color := sprite_tint
	if state == State.HIT_RECOVERY and state_tick <= 2:
		color = Color(1.6, 1.4, 1.4)
	Art.draw_frame(self, sprite, anim, Art.dir_row(facing), frame, Vector2.ZERO, sprite_scale, color, _gear_layers())


## Held-gear families drawn over the body (the hero's equipped weapon and shield).
func _gear_layers() -> Array:
	return []


func _draw_placeholder() -> void:
	var dir := Iso.to_world(facing).normalized()
	if state == State.DEAD:
		_draw_ellipse(dir * 6.0, 15.0, 0.4, body_color.darkened(0.55))
		return
	var offset := Vector2.ZERO
	var color := body_color
	var height := BODY_HEIGHT * body_scale
	var half_width := 8.0 * body_scale
	match state:
		State.ATTACK:
			offset = dir * 7.0 * sin(PI * state_tick / attack_ticks)
		State.HIT_RECOVERY:
			offset = -dir * 3.0
			if state_tick <= 2:
				color = color.lerp(Color.WHITE, 0.7)
		State.DYING:
			var t := float(state_tick) / death_ticks
			height = BODY_HEIGHT * body_scale * (1.0 - t)
			offset = dir * 6.0 * t
			color = color.darkened(0.55 * t)
	_draw_ellipse(Vector2.ZERO, 12.0, 0.45, Color(0, 0, 0, 0.5))
	draw_rect(Rect2(offset + Vector2(-half_width, -height + 6), Vector2(half_width * 2, height - 6)), color)
	if height > 10.0:
		var head := offset + Vector2(0, -height)
		draw_circle(head, 6.5 * body_scale, color.lightened(0.1))
		draw_circle(head + dir * 4.0 + Vector2(0, 1), 1.6, eye_color)


func _draw_ellipse(center: Vector2, radius: float, squash: float, color: Color) -> void:
	draw_set_transform(center, 0.0, Vector2(1.0, squash))
	draw_circle(Vector2.ZERO, radius, color)
	draw_set_transform(Vector2.ZERO)
