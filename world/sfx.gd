class_name Sfx
extends RefCounted
## Sound effects and ambient loops (placeholders from tools/make_sfx.py).
## Static so actors can call it without wiring; it does nothing until main
## calls setup(), so headless tests stay silent. World sounds are positional:
## the listener follows the player, and sounds fade out over about 12 tiles,
## so monsters can be heard before the lamp shows them (GDD audio rules).

const HEARING := 900.0
const POOL_SIZE := 24

static var _world: Node
static var _ui: Node
static var _listener: AudioListener2D
static var _players: Array[AudioStreamPlayer2D] = []
static var _next := 0
static var _ambient: AudioStreamPlayer
static var _ambient_name := ""
static var _cache: Dictionary = {}


static func setup(world: Node, ui: Node) -> void:
	_world = world
	_ambient_name = ""
	_ui = ui
	_listener = AudioListener2D.new()
	world.add_child(_listener)
	_listener.make_current()
	_players.clear()
	for i in POOL_SIZE:
		var p := AudioStreamPlayer2D.new()
		p.max_distance = HEARING
		p.attenuation = 1.6
		world.add_child(p)
		_players.append(p)
	_ambient = AudioStreamPlayer.new()
	ui.add_child(_ambient)
	set_music_volume(Settings.music)


## The ambient loop's level from the Options menu (0..1), around its usual -10 dB.
static func set_music_volume(level: float) -> void:
	if _ambient != null and is_instance_valid(_ambient):
		_ambient.volume_db = -10.0 + linear_to_db(maxf(level, 0.0001))
		_ambient.stream_paused = level <= 0.001


static func is_ready() -> bool:
	return _world != null and is_instance_valid(_world)


static func listen_at(world_position: Vector2) -> void:
	if is_ready():
		_listener.position = world_position


static func _stream(sound: String) -> AudioStream:
	if not _cache.has(sound):
		var path := "res://audio/%s.wav" % sound
		_cache[sound] = load(path) if ResourceLoader.exists(path) else null
	return _cache[sound]


## Plays `sound` (a path under audio/ without .wav, e.g. "sfx/door_open") at a
## world position, or flat (interface sounds) when `at` is null.
static func play(sound: String, at: Variant = null, volume_db := 0.0) -> void:
	if not is_ready():
		return
	var stream := _stream(sound)
	if stream == null:
		return
	if at == null:
		var flat := AudioStreamPlayer.new()
		flat.stream = stream
		flat.volume_db = volume_db
		_ui.add_child(flat)
		flat.finished.connect(flat.queue_free)
		flat.play()
		return
	var p := _players[_next]
	_next = (_next + 1) % _players.size()
	p.stream = stream
	p.volume_db = volume_db
	p.global_position = at
	p.play()


## Loops an ambient bed ("ambient/workings", "ambient/town").
static func ambient(sound: String) -> void:
	if not is_ready() or sound == _ambient_name:
		return
	_ambient_name = sound
	var stream := _stream(sound) as AudioStreamWAV
	if stream == null:
		return
	stream = stream.duplicate()
	stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	stream.loop_begin = 0
	stream.loop_end = stream.data.size() / 2
	_ambient.stream = stream
	_ambient.play()


## The drop sound for an item: by kind, plus a quality overlay (the GDD wants
## players to learn to hear a Relic drop).
static func drop(item: Item, at: Vector2) -> void:
	if not is_ready():
		return
	var kind := "drop_armor"
	if item.is_gold():
		kind = "drop_gold"
	elif item.is_weapon() or item.is_shield():
		kind = "drop_weapon"
	elif item.family() in ["ring", "amulet"]:
		kind = "drop_ring"
	elif item.is_scroll():
		kind = "drop_paper"
	elif item.is_usable():
		kind = "drop_glass"
	elif item.is_data_core():
		kind = "drop_core"
	play("sfx/" + kind, at, -4.0)
	match item.quality:
		Item.Quality.MAGIC: play("sfx/drop_magic", at, -10.0)
		Item.Quality.RELIC, Item.Quality.SET: play("sfx/drop_relic", at, -2.0)


## A monster family's sound: idle, attack, hit or death.
static func monster(m: Monster, what: String) -> void:
	if not is_ready():
		return
	var family: String = m.data.get("family", "husks")
	if not family in ["husks", "scuttlers", "drill_thralls", "bosses"]:
		family = "husks"
	var pitch_volume := -2.0 if what == "idle" else 0.0
	play("sfx/monster_%s_%s" % [family, what], m.position, pitch_volume)
