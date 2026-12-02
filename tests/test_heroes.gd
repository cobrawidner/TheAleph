extends RefCounted
## Named heroes (D1: a save per hero, picked on Select Hero), D1's name rules,
## New Game on a saved hero, and the front end's screens. Uses its own save
## root, never the real saves.

var runner
var _root := ""
var _path := ""


func _redirect() -> void:
	_root = SaveGame.root
	_path = SaveGame.path
	SaveGame.root = "user://test_heroes/"
	_clear()


func _restore() -> void:
	_clear()
	SaveGame.root = _root
	SaveGame.path = _path


func _clear() -> void:
	for dir in [SaveGame.heroes_dir(), SaveGame.root]:
		if not DirAccess.dir_exists_absolute(dir):
			continue
		for f in DirAccess.get_files_at(dir):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(dir + f))


func _write_hero(hero_path: String, hero_name: String, class_id: String, clvl: int) -> void:
	var stats := CharacterStats.new(class_id)
	stats.hero_name = hero_name
	stats.clvl = clvl
	SaveGame.path = hero_path
	SaveGame.write({ "seed": 5, "stats": SaveGame.stats_to_dict(stats), "inventory": SaveGame.inventory_to_dict(Inventory.new()),
		"stash": [], "levels": { "3": {} }, "deepest": 7, "stores": {}, "position": [3, 10, 10] })


func test_heroes_are_listed_by_name() -> void:
	_redirect()
	runner.check(SaveGame.list_heroes().is_empty(), "no heroes yet")
	_write_hero(SaveGame.new_hero_path("Vasquez"), "Vasquez", "marine", 12)
	_write_hero(SaveGame.legacy_path(), "", "psion", 4)
	var heroes := SaveGame.list_heroes()
	runner.check_eq(heroes.map(func(h: Dictionary) -> String: return h["name"]), ["Psion", "Vasquez"], "sorted; the old unnamed save goes by its class")
	runner.check_eq(heroes[1]["clvl"], 12, "with their level for the stats panel")
	runner.check(SaveGame.is_real() and SaveGame.shared_path() == SaveGame.root + "shared_stash.json", "every hero shares one locker tab and codex")
	_restore()


func test_name_rules() -> void:
	_redirect()
	_write_hero(SaveGame.new_hero_path("Ripley"), "Ripley", "scout", 1)
	runner.check(SaveGame.name_problem("") != "", "a name is needed")
	runner.check(SaveGame.name_problem("ripley") != "", "names are unique, ignoring case")
	runner.check(SaveGame.name_problem("Way Too Long Name X") != "", "15 characters at most (D1)")
	runner.check(SaveGame.name_problem("Bad!") != "", "letters, numbers, - and _ only")
	runner.check_eq(SaveGame.name_problem("Hicks-2"), "", "a good name")
	runner.check(SaveGame.new_hero_path("Hicks").ends_with("heroes/hicks.json"), "one file per hero")
	_restore()


func test_new_game_keeps_the_hero() -> void:
	_redirect()
	var p := SaveGame.new_hero_path("Bishop")
	_write_hero(p, "Bishop", "psion", 20)
	var fresh := SaveGame.fresh_game(SaveGame.read(), "stirring", 99)
	runner.check(fresh["stats"]["clvl"] == 20 and fresh["stats"]["name"] == "Bishop", "the character carries over")
	runner.check(fresh["levels"].is_empty() and fresh["deepest"] == 0 and fresh["difficulty"] == "stirring" and fresh["seed"] == 99, "a new game")
	runner.check(not fresh.has("quests"), "quests roll again")
	_restore()


func test_menu_screens() -> void:
	_redirect()
	var m := MenuScreen.new()
	m.size = Vector2(640, 480)
	m.go("main")
	runner.check_eq(m.lines(), MenuScreen.MAIN_LINES, "D1's main menu")
	m._pick()
	runner.check_eq(m.state, "choose_class", "no heroes: straight to Choose Class (D1)")
	m.selected = 1
	m._pick()
	runner.check(m.state == "enter_name" and m.class_id == "scout", "then Enter Name")
	m.typed = "Bad!"
	m._pick()
	runner.check(m.state == "enter_name" and m.problem != "", "a bad name is refused")
	_write_hero(SaveGame.new_hero_path("Drake"), "Drake", "marine", 3)
	m.go("select_hero")
	runner.check_eq(m.lines(), ["Drake", "New Hero"], "Select Hero lists heroes and New Hero")
	runner.check(not m.button_enabled(1) or m.selected == 0, "Delete needs a hero")
	m._pick()
	runner.check(m.state == "load_or_new" and m.lines() == ["Load Game", "New Game"], "a saved hero: Load Game or New Game")
	m.hero["unlocked"] = 1
	m.selected = 1
	m._pick()
	runner.check(m.state == "difficulty" and m.lines().size() == 2, "New Game asks the difficulty once one is unlocked")
	m._back()
	m._back()
	m._button("Delete")
	m._pick()
	runner.check(SaveGame.list_heroes().is_empty() and m.state == "main", "Delete removes the hero")
	for state in ["title", "main", "credits", "select_hero", "choose_class", "enter_name", "load_or_new", "difficulty", "confirm_delete"]:
		m.hero = { "name": "X", "class": "psion", "clvl": 1, "str": 1, "mag": 1, "dex": 1, "vit": 1, "unlocked": 2 }
		m.go(state)
		m.lines()
		m.buttons()
	m.free()
	var gm := GameMenu.new()
	gm.dead = true
	runner.check(not gm.enabled(0) and gm.enabled(3), "after death: no Save Game, but Load Game (D1)")
	gm.free()
	_restore()
