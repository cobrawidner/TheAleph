extends Node
## Spell lights on screen: an Ember Lance fired down the longest open line
## from the hero, out past the lamp, shot at a few points in its flight.
## Saves user://spell_light_<n>.png. Not headless.
##   <godot> --path . res://tests/spell_light_shot.tscn -- [dlvl] [lance|fireball|spark] [on|off]
## "off" turns every spell light off for a before / after.

var main: Node
var _ticks := 0
var _dlvl := 2
var _kind := Shot.Kind.LANCE
var _fired := -1
var _tag := ""
const SHOTS := [0, 6, 10, 14, 18]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	SaveGame.path = "user://saves/spell_light_shot.json"
	SaveGame.delete()
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		_dlvl = int(args[0])
	if args.size() > 1:
		_kind = { "lance": Shot.Kind.LANCE, "fireball": Shot.Kind.FIREBALL, "spark": Shot.Kind.SPARK }[args[1]]
	_tag = args[2] if args.size() > 2 else ""
	if _tag == "off":  # for a before/after: no spell lights at all
		var lights: Dictionary = GameData.combat()["missile_lights"]
		for k in lights:
			lights[k] = 0
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "psion"
	main.forced_seed = 1000
	add_child(main)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks == 5:
		main.game_rng = GameRng.new(1000)
		main.go_to_level(_dlvl, "up_stairs")
		var room: Room = main.room
		var p: Player = main.player
		p.stats.life = 99999.0
		# The longest straight run of floor on the level; the hero stands at its start.
		var best_dir := Vector2i(1, 0)
		var best := 0
		var start := p.tile
		for t in room.layout.floor_tiles():
			if not room.is_passable(t):
				continue
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var n := 0
				while room.layout.get_tile(t + d * (n + 1)) == LevelLayout.Tile.FLOOR and n < 22:
					n += 1
				if n > best:
					best = n
					best_dir = d
					start = t
		p.teleport(start)
		print("longest run %d toward %s" % [best, best_dir])
		for m in room.monsters():
			if maxi(absi(m.tile.x - p.tile.x), absi(m.tile.y - p.tile.y)) < 6:
				m.queue_free()
		room.relight()
		_fired = _ticks + 60
		set_meta("dir", best_dir)
		return
	if _fired < 0:
		return
	var p: Player = main.player
	if _ticks == _fired:
		var shot := Shot.new()
		var level := 5
		var to: Vector2i = p.tile + get_meta("dir") * 20
		shot.launch(main.room, p, _kind, to, Patterns.bolt_speed(level) if _kind != Shot.Kind.FIREBALL else Patterns.fireball_speed(level))
	var age := _ticks - _fired
	if age in SHOTS:
		get_tree().paused = true
		main.room.queue_redraw()
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var path := "user://spell_light_%s%d.png" % [_tag, age]
		get_viewport().get_texture().get_image().save_png(path)
		print("saved ", path)
		get_tree().paused = false
	if age > SHOTS[-1]:
		remove_child(main)
		main.free()
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
