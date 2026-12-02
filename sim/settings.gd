class_name Settings
extends RefCounted
## D1's Options: music and sound volume, and fullscreen (Alt+Enter, as
## D1/DevilutionX; F11 too), kept in user://settings.cfg and shared by every
## hero. Sound is the master bus; music is the ambient loop.

const PATH := "user://settings.cfg"

static var sound := 1.0
static var music := 1.0
static var fullscreen := false
static var _loaded := false


static func load_settings() -> void:
	if _loaded:
		return
	_loaded = true
	var cfg := ConfigFile.new()
	if cfg.load(PATH) == OK:
		sound = clampf(float(cfg.get_value("audio", "sound", 1.0)), 0.0, 1.0)
		music = clampf(float(cfg.get_value("audio", "music", 1.0)), 0.0, 1.0)
		fullscreen = bool(cfg.get_value("display", "fullscreen", false))
	apply()
	apply_window()


static func save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "sound", sound)
	cfg.set_value("audio", "music", music)
	cfg.set_value("display", "fullscreen", fullscreen)
	cfg.save(PATH)


## Fullscreen keeps the 4:3 picture, letterboxed (the project's stretch keeps
## its aspect); windowed goes back to 1280 x 960.
static func apply_window() -> void:
	if DisplayServer.get_name() == "headless":
		return
	if fullscreen:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	else:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		DisplayServer.window_set_size(Vector2i(1280, 960))


static func toggle_fullscreen() -> void:
	fullscreen = not fullscreen
	apply_window()
	save_settings()


## Alt+Enter or F11, from any screen. True when it was the toggle.
static func handle_key(event: InputEvent) -> bool:
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return false
	if key.keycode == KEY_F11 or (key.keycode in [KEY_ENTER, KEY_KP_ENTER] and key.alt_pressed):
		toggle_fullscreen()
		return true
	return false


static func apply() -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(sound, 0.0001)))
	AudioServer.set_bus_mute(0, sound <= 0.001)
	Sfx.set_music_volume(music)
