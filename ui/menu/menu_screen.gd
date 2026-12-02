class_name MenuScreen
extends Control
## The front end, after Diablo 1's: the title, the main menu (Single Player,
## Show Credits, Exit), credits, and single player's hero screens: Select Hero
## (portrait and stats left, heroes right, OK / Delete / Cancel), Choose Class,
## Enter Name, then Load Game / New Game for a saved hero, and the difficulty
## once a harder one is unlocked (DevilutionX's single player choice).
## Mouse or keyboard: arrows move, Enter picks, Esc goes back.

## The game to open (world/main.tscn), after Launch and SaveGame.path are set.
signal start_game

const MAIN_LINES := ["Single Player", "Show Credits", "Exit " + MenuStyle.TITLE]
const CLASSES := ["marine", "scout", "psion"]
## The select screens' regions (MenuStyle.draw_panel frames them; the
## unused painted select_bg.png has frames around the same rects).
const LEFT := Rect2(24, 82, 220, 330)
const PORTRAIT := Rect2(44, 98, 180, 100)
const RIGHT := Rect2(266, 82, 350, 330)
const BUTTONS := Rect2(266, 420, 350, 46)
const LIST_TOP := 128.0
const LIST_STEP := 24.0
const CREDITS_SPEED := 18.0

var state := "title"
var selected := 0
var heroes: Array[Dictionary] = []
var hero: Dictionary = {}
var class_id := "marine"
var typed := ""
var problem := ""
var _hover_button := -1
var _credits_start := 0
var _last_click := 0
var _last_click_line := -1


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	focus_mode = Control.FOCUS_ALL
	# Inside a SubViewport the full-rect preset gives it no size.
	size = get_viewport_rect().size if is_inside_tree() else Vector2(640, 480)
	if Launch.to_main_menu:
		Launch.to_main_menu = false
		go("main")


func _process(_delta: float) -> void:
	queue_redraw()


func go(new_state: String, keep_selection := false) -> void:
	state = new_state
	if not keep_selection:
		selected = 0
	problem = ""
	_hover_button = -1
	match state:
		"select_hero":
			heroes = SaveGame.list_heroes()
		"enter_name":
			typed = ""
		"credits":
			_credits_start = Time.get_ticks_msec()


# --- What each screen lists ------------------------------------------------

func lines() -> Array:
	match state:
		"main":
			return MAIN_LINES
		"select_hero":
			return heroes.map(func(h: Dictionary) -> String: return str(h["name"])) + ["New Hero"]
		"choose_class":
			return CLASSES.map(func(c: String) -> String: return str(GameData.character_class(c)["name"]))
		"load_or_new":
			return ["Load Game", "New Game"]
		"difficulty":
			return difficulty_ids().map(func(d: String) -> String: return str(GameData.difficulty_data(d)["name"]))
	return []


func difficulty_ids() -> Array[String]:
	var ids: Array[String] = []
	for i in mini(int(hero.get("unlocked", 0)), GameData.DIFFICULTIES.size() - 1) + 1:
		ids.append(GameData.DIFFICULTIES[i])
	return ids


func buttons() -> Array:
	match state:
		"select_hero":
			return ["OK", "Delete", "Cancel"]
		"choose_class", "enter_name", "load_or_new", "difficulty", "confirm_delete":
			return ["OK", "Cancel"]
	return []


func button_enabled(i: int) -> bool:
	return not (state == "select_hero" and buttons()[i] == "Delete" and selected >= heroes.size())


func line_rects() -> Array[Rect2]:
	if state == "main":
		return MenuStyle.line_rects(MAIN_LINES.size(), 214, 320, 320, 44)
	return MenuStyle.line_rects(lines().size(), LIST_TOP, RIGHT.position.x + RIGHT.size.x / 2.0, RIGHT.size.x - 70, LIST_STEP)


func button_rects() -> Array[Rect2]:
	var n := buttons().size()
	var rects: Array[Rect2] = []
	var w := 100.0
	var gap := (BUTTONS.size.x - n * w) / (n + 1)
	for i in n:
		rects.append(Rect2(BUTTONS.position.x + gap + i * (w + gap), BUTTONS.position.y + 8, w, 30))
	return rects


# --- Input --------------------------------------------------------------------

func _gui_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		_hover_button = -1
		var br := button_rects()
		for i in br.size():
			if br[i].has_point(motion.position):
				_hover_button = i
		if state == "main":
			var lr := line_rects()
			for i in lr.size():
				if lr[i].has_point(motion.position):
					selected = i
		return
	var click := event as InputEventMouseButton
	if click != null and click.pressed:
		accept_event()
		if click.button_index != MOUSE_BUTTON_LEFT:
			return
		if state in ["title", "credits"]:
			_back()
			return
		var br := button_rects()
		for i in br.size():
			if br[i].has_point(click.position) and button_enabled(i):
				_button(buttons()[i])
				return
		var lr := line_rects()
		for i in lr.size():
			if lr[i].has_point(click.position):
				# D1: a click picks a line on the main menu; in the hero lists it
				# selects, and a double click (or OK) picks.
				var again := i == _last_click_line and Time.get_ticks_msec() - _last_click < 450
				selected = i
				_last_click = Time.get_ticks_msec()
				_last_click_line = i
				if state == "main" or again:
					_pick()
				return
		return
	var key := event as InputEventKey
	if key == null or not key.pressed:
		return
	accept_event()
	if state == "title" or state == "credits":
		_back()
		return
	if state == "enter_name":
		match key.keycode:
			KEY_ENTER, KEY_KP_ENTER:
				_pick()
			KEY_ESCAPE:
				_back()
			KEY_BACKSPACE:
				typed = typed.left(-1)
				problem = ""
			_:
				var ch := char(key.unicode) if key.unicode >= 32 else ""
				if ch != "" and typed.length() < SaveGame.NAME_MAX:
					typed += ch
					problem = ""
		return
	var n := lines().size()
	match key.keycode:
		KEY_UP:
			if n > 0:
				selected = posmod(selected - 1, n)
		KEY_DOWN:
			if n > 0:
				selected = posmod(selected + 1, n)
		KEY_ENTER, KEY_KP_ENTER:
			_pick()
		KEY_ESCAPE:
			_back()
		KEY_DELETE:
			if state == "select_hero" and selected < heroes.size():
				_button("Delete")


func _button(label: String) -> void:
	match label:
		"OK":
			_pick()
		"Cancel":
			_back()
		"Delete":
			hero = heroes[selected]
			go("confirm_delete", true)


# --- Moving between screens ---------------------------------------------------

func _pick() -> void:
	match state:
		"main":
			match selected:
				0:
					heroes = SaveGame.list_heroes()
					go("select_hero" if not heroes.is_empty() else "choose_class")
				1:
					go("credits")
				2:
					get_tree().quit()
		"select_hero":
			if selected >= heroes.size():
				go("choose_class")
			else:
				hero = heroes[selected]
				go("load_or_new")
		"choose_class":
			class_id = CLASSES[selected]
			go("enter_name")
		"enter_name":
			problem = SaveGame.name_problem(typed)
			if problem == "":
				SaveGame.path = SaveGame.new_hero_path(typed)
				Launch.mode = "new"
				Launch.class_id = class_id
				Launch.hero_name = typed
				start_game.emit()
		"load_or_new":
			if selected == 0:
				_load(str(hero["path"]))
			elif int(hero.get("unlocked", 0)) > 0:
				go("difficulty")
			else:
				_new_game("descent")
		"difficulty":
			_new_game(difficulty_ids()[selected])
		"confirm_delete":
			DirAccess.remove_absolute(ProjectSettings.globalize_path(str(hero["path"])))
			go("select_hero")
			if heroes.is_empty():
				go("main")


func _back() -> void:
	match state:
		"title":
			go("main")
		"main":
			go("title")
		"credits":
			go("main", true)
		"select_hero":
			go("main")
		"choose_class":
			go("select_hero" if not SaveGame.list_heroes().is_empty() else "main")
		"enter_name":
			go("choose_class")
			selected = CLASSES.find(class_id)
		"load_or_new":
			go("select_hero")
		"difficulty":
			go("load_or_new")
			selected = 1
		"confirm_delete":
			go("select_hero")


func _load(hero_path: String) -> void:
	SaveGame.path = hero_path
	Launch.mode = "load"
	start_game.emit()


## D1's New Game on a saved hero: the same character in a new game.
func _new_game(difficulty: String) -> void:
	SaveGame.path = str(hero["path"])
	SaveGame.write(SaveGame.fresh_game(SaveGame.read(), difficulty, randi()))
	_load(SaveGame.path)


# --- Drawing ------------------------------------------------------------------

func _draw() -> void:
	match state:
		"title":
			MenuStyle.draw_backdrop(self, ["ui/menu/title_bg.png", "ui/title.png"], size)
			MenuStyle.draw_logo(self, Vector2(320, 196), 1.0)
			draw_string(UiFont.at(11), Vector2(0, 404), "Press any key", HORIZONTAL_ALIGNMENT_CENTER, size.x, 11, MenuStyle.DIM)
		"main":
			MenuStyle.draw_backdrop(self, ["ui/menu/menu_bg.png"], size)
			MenuStyle.draw_logo(self, Vector2(320, 70), 0.6)
			MenuStyle.draw_lines(self, MAIN_LINES, selected, line_rects(), 22)
		"credits":
			_draw_credits()
		_:
			_draw_select()


func _draw_select() -> void:
	var art := Art.tex("ui/menu/select_bg.png") if MenuStyle.textured else null
	MenuStyle.draw_backdrop(self, ["ui/menu/select_bg.png"], size)
	if art == null:
		MenuStyle.draw_panel(self, LEFT)
		MenuStyle.draw_panel(self, RIGHT)
	var heading := "New Single Player Hero" if state in ["choose_class", "enter_name"] else "Single Player Characters"
	draw_string(UiFont.at(20), Vector2(0, 46), heading, HORIZONTAL_ALIGNMENT_CENTER, size.x, 20, MenuStyle.GOLD)
	var titles := { "select_hero": "Select Hero", "choose_class": "Choose Class", "enter_name": "Enter Name",
		"load_or_new": str(hero.get("name", "")), "difficulty": "Select Difficulty", "confirm_delete": "Delete Hero" }
	draw_string(UiFont.at(15), Vector2(RIGHT.position.x, RIGHT.position.y + 28), titles.get(state, ""), HORIZONTAL_ALIGNMENT_CENTER, RIGHT.size.x, 15, MenuStyle.TEXT)
	_draw_left()
	match state:
		"enter_name":
			var box := Rect2(RIGHT.position.x + 40, LIST_TOP + 20, RIGHT.size.x - 80, 28)
			draw_rect(box, Color(0.02, 0.02, 0.02))
			draw_rect(box, MenuStyle.RULE, false, 1.0)
			var caret := "_" if int(Time.get_ticks_msec() / 400) % 2 == 0 else " "
			draw_string(UiFont.at(15), box.position + Vector2(8, 20), typed + caret, HORIZONTAL_ALIGNMENT_LEFT, box.size.x - 16, 15, MenuStyle.HOT)
			draw_string(UiFont.at(10), Vector2(RIGHT.position.x + 40, LIST_TOP + 70), "Letters, numbers, - and _, up to %d." % SaveGame.NAME_MAX,
				HORIZONTAL_ALIGNMENT_LEFT, RIGHT.size.x - 80, 10, MenuStyle.DIM)
		"confirm_delete":
			draw_multiline_string(UiFont.at(13), Vector2(RIGHT.position.x + 30, LIST_TOP + 30),
				"Delete %s for good?\nTheir gear and personal stash go with them. The shared locker and the codex stay." % hero.get("name", ""),
				HORIZONTAL_ALIGNMENT_CENTER, RIGHT.size.x - 60, 13, 6, MenuStyle.TEXT)
		_:
			MenuStyle.draw_lines(self, lines(), selected, line_rects(), 14)
			if state == "difficulty":
				var d := difficulty_ids()[selected]
				draw_multiline_string(UiFont.at(10), Vector2(RIGHT.position.x + 30, RIGHT.end.y - 60), DifficultySelect.LINES.get(d, ""),
					HORIZONTAL_ALIGNMENT_CENTER, RIGHT.size.x - 60, 10, 4, MenuStyle.DIM)
	if problem != "":
		draw_string(UiFont.at(11), Vector2(RIGHT.position.x, RIGHT.end.y - 16), problem, HORIZONTAL_ALIGNMENT_CENTER, RIGHT.size.x, 11, MenuStyle.RED)
	var br := button_rects()
	for i in br.size():
		MenuStyle.draw_button(self, br[i], buttons()[i], i == _hover_button, button_enabled(i))


## The left panel: the hero's (or class's) portrait and D1's five lines.
func _draw_left() -> void:
	var cls := ""
	var stats := {}
	if state == "select_hero" and selected < heroes.size():
		var h := heroes[selected]
		cls = str(h["class"])
		stats = { "Level": h["clvl"], "Strength": h["str"], "Magic": h["mag"], "Dexterity": h["dex"], "Vitality": h["vit"] }
	elif state in ["load_or_new", "difficulty", "confirm_delete"]:
		cls = str(hero.get("class", ""))
		stats = { "Level": hero.get("clvl", 1), "Strength": hero.get("str", 0), "Magic": hero.get("mag", 0),
			"Dexterity": hero.get("dex", 0), "Vitality": hero.get("vit", 0) }
	elif state == "choose_class" or state == "enter_name":
		cls = CLASSES[selected] if state == "choose_class" else class_id
		var base: Dictionary = GameData.character_class(cls)["base"]
		stats = { "Level": 1, "Strength": base["str"], "Magic": base["mag"], "Dexterity": base["dex"], "Vitality": base["vit"] }
	draw_rect(PORTRAIT, Color(0.02, 0.02, 0.02))
	if cls != "":
		var face := Art.tex("ui/menu/hero_%s.png" % cls)
		if face != null:
			draw_texture_rect(face, PORTRAIT, false)
		else:
			# Stand-in: the class card's top, cropped to the window.
			var card := Art.tex("portraits/%s_class.png" % cls)
			if card != null:
				var src := Rect2(0, card.get_height() * 0.08, card.get_width(), card.get_width() * PORTRAIT.size.y / PORTRAIT.size.x)
				draw_texture_rect_region(card, PORTRAIT, src)
	draw_rect(PORTRAIT, MenuStyle.RULE, false, 1.0)
	var y := 232.0
	for label: String in ["Level", "Strength", "Magic", "Dexterity", "Vitality"]:
		var v: Variant = stats.get(label, "--")
		var value := str(int(v)) if v is float or v is int else str(v)
		draw_string(UiFont.at(13), Vector2(LEFT.position.x + 26, y), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, MenuStyle.TEXT)
		draw_string(UiFont.at(13), Vector2(LEFT.position.x + 26, y), value, HORIZONTAL_ALIGNMENT_RIGHT, LEFT.size.x - 52, 13, MenuStyle.HOT)
		y += 30


func _draw_credits() -> void:
	MenuStyle.draw_backdrop(self, ["ui/menu/menu_bg.png"], size)
	var credits: Array = GameData.table("credits")["lines"]
	var scroll := (Time.get_ticks_msec() - _credits_start) / 1000.0 * CREDITS_SPEED
	var y := size.y + 10 - scroll
	for line: String in credits:
		var heading := line.begins_with("# ")
		var text := line.substr(2) if heading else line
		if y > -30 and y < size.y + 30:
			draw_string(UiFont.at(16 if heading else 12), Vector2(0, y), text, HORIZONTAL_ALIGNMENT_CENTER, size.x, 16 if heading else 12,
				MenuStyle.GOLD if heading else MenuStyle.TEXT)
		y += 30 if heading else 20
	if y < 0:
		_credits_start = Time.get_ticks_msec()
