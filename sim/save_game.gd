class_name SaveGame
extends RefCounted
## JSON save for single player: the character, their gear, and every visited
## level as its seed plus what changed (D1 saves on quit and on entering town).

const VERSION := 1

## Where the game saves: the hero being played. Each hero has their own file
## in heroes_dir() (D1: a save per hero); the save from before heroes had
## names stays at legacy_path() and is listed with them. Tests and autoplay point this
## elsewhere so they never touch a real save.
## Where all real saves live; the front end's harness points it elsewhere.
static var root := "user://saves/"
static var path := "user://saves/hero.json"

## D1 hero names: up to 15 letters, digits, - or _.
const NAME_MAX := 15


static func legacy_path() -> String:
	return root + "hero.json"


static func heroes_dir() -> String:
	return root + "heroes/"


## A real hero's save (not a harness's): the shared tab and codex are the real ones.
static func is_real() -> bool:
	return path == legacy_path() or path.begins_with(heroes_dir())


## Every saved hero for Select Hero: { path, name, class, clvl, str, mag, dex,
## vit, difficulty, unlocked }, sorted by name.
static func list_heroes() -> Array[Dictionary]:
	var files: Array[String] = []
	if FileAccess.file_exists(legacy_path()):
		files.append(legacy_path())
	for f in (DirAccess.get_files_at(heroes_dir()) if DirAccess.dir_exists_absolute(heroes_dir()) else PackedStringArray()):
		if f.ends_with(".json"):
			files.append(heroes_dir() + f)
	var heroes: Array[Dictionary] = []
	for f in files:
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(f))
		if not parsed is Dictionary or not parsed.has("stats"):
			continue
		var s: Dictionary = parsed["stats"]
		heroes.append({ "path": f, "name": hero_name(s), "class": s["class"], "clvl": int(s["clvl"]),
			"str": int(s["str"]), "mag": int(s["mag"]), "dex": int(s["dex"]), "vit": int(s["vit"]),
			"difficulty": str(parsed.get("difficulty", "descent")), "unlocked": int(s.get("difficulty_unlocked", 0)) })
	heroes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return str(a["name"]).naturalnocasecmp_to(b["name"]) < 0)
	return heroes


## A saved hero's name; one saved before names existed goes by their class.
static func hero_name(stats: Dictionary) -> String:
	var n := str(stats.get("name", ""))
	return n if n != "" else str(GameData.character_class(stats["class"])["name"])


## Why a new hero can't have this name, or "" if they can (D1's rules).
static func name_problem(new_name: String) -> String:
	if new_name.strip_edges() == "":
		return "Enter a name."
	if new_name.length() > NAME_MAX:
		return "Names are at most %d characters." % NAME_MAX
	var ok := RegEx.create_from_string("^[A-Za-z0-9_-]+$")
	if ok.search(new_name) == null:
		return "Use letters, numbers, - and _ only."
	for h in list_heroes():
		if str(h["name"]).to_lower() == new_name.to_lower():
			return "A hero by that name already exists."
	return ""


## The file a new hero saves to.
static func new_hero_path(new_name: String) -> String:
	var base := heroes_dir() + new_name.to_lower()
	var p := base + ".json"
	var n := 2
	while FileAccess.file_exists(p):
		p = "%s_%d.json" % [base, n]
		n += 1
	return p


## A hero's save turned into a new game on `difficulty` (GDD; D1's New Game on
## an existing hero): the character, gear and personal stash carry over;
## quests, levels, stores and the seed start again.
static func fresh_game(data: Dictionary, difficulty: String, new_seed: int) -> Dictionary:
	return {
		"seed": new_seed, "difficulty": difficulty, "began_again": true,
		"deepest": 0, "portal_dlvl": -1, "store_visits": 0,
		"position": [0, -1, -1],
		"stats": data["stats"],
		"inventory": data["inventory"],
		"stores": TownStores.new().to_dict(),
		"relics_found": [],
		"stash": data.get("stash", []),
		"levels": {},
	}


static func exists() -> bool:
	return FileAccess.file_exists(path)


static func delete() -> void:
	if exists():
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path))


static func write(data: Dictionary) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	data["version"] = VERSION
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(data, "\t"))


static func read() -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return parsed if parsed is Dictionary else {}


## The locker's shared tab lives apart from any one hero (GDD: for moving items
## between characters). It follows `path`, so tests and autoplay that point
## `path` elsewhere get their own shared tab too.
static func shared_path() -> String:
	if is_real():
		return root + "shared_stash.json"
	return path.get_basename() + "_shared.json"


static func write_shared(tab: Inventory) -> void:
	DirAccess.make_dir_recursive_absolute(shared_path().get_base_dir())
	var file := FileAccess.open(shared_path(), FileAccess.WRITE)
	file.store_string(JSON.stringify({ "version": VERSION, "grid": Stash.grid_to_list(tab) }, "\t"))


static func read_shared() -> Inventory:
	if not FileAccess.file_exists(shared_path()):
		return Stash.new_grid()
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(shared_path()))
	if not parsed is Dictionary:
		return Stash.new_grid()
	return Stash.grid_from_list(parsed.get("grid", []))


## The codex is shared by every character (GDD). It follows `path` like the
## shared tab, so harnesses keep their own.
static func codex_path() -> String:
	if is_real():
		return root + "codex.json"
	return path.get_basename() + "_codex.json"


static func write_codex(codex: Codex) -> void:
	if codex == null:
		return
	DirAccess.make_dir_recursive_absolute(codex_path().get_base_dir())
	var file := FileAccess.open(codex_path(), FileAccess.WRITE)
	var d := codex.to_dict()
	d["version"] = VERSION
	file.store_string(JSON.stringify(d, "\t"))


static func read_codex() -> Codex:
	if not FileAccess.file_exists(codex_path()):
		return Codex.new()
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(codex_path()))
	return Codex.from_dict(parsed) if parsed is Dictionary else Codex.new()


static func stats_to_dict(s: CharacterStats) -> Dictionary:
	return {
		"class": s.class_id, "clvl": s.clvl, "xp": s.xp, "unspent": s.unspent_points,
		"str": s.base_str, "mag": s.base_mag, "dex": s.base_dex, "vit": s.base_vit,
		"life": s.life, "mana": s.mana,
		"patterns": s.patterns, "selected": s.selected, "hotkeys": s.hotkeys, "mana_penalty": s.max_mana_penalty,
		"hronir": s.hronir_known, "difficulty_unlocked": s.difficulty_unlocked, "name": s.hero_name,
	}


static func stats_from_dict(d: Dictionary) -> CharacterStats:
	var s := CharacterStats.new(d["class"])
	s.clvl = int(d["clvl"])
	s.xp = int(d["xp"])
	s.unspent_points = int(d["unspent"])
	s.base_str = int(d["str"])
	s.base_mag = int(d["mag"])
	s.base_dex = int(d["dex"])
	s.base_vit = int(d["vit"])
	s.life = float(d["life"])
	s.mana = float(d["mana"])
	if d.has("patterns"):
		s.patterns = {}
		for id: String in d["patterns"]:
			s.patterns[id] = int(d["patterns"][id])
		s.selected = d["selected"]
		s.hotkeys = d["hotkeys"]
	s.max_mana_penalty = int(d.get("mana_penalty", 0))
	for id in d.get("hronir", []):
		s.hronir_known.append(str(id))
	s.difficulty_unlocked = int(d.get("difficulty_unlocked", 0))
	s.hero_name = str(d.get("name", ""))
	return s


static func inventory_to_dict(inv: Inventory) -> Dictionary:
	var equipped := {}
	for slot: String in inv.equipped:
		equipped[slot] = inv.equipped[slot].to_dict()
	return {
		"grid": inv.grid.map(func(e: Dictionary) -> Dictionary:
			return { "item": e["item"].to_dict(), "cell": [e["cell"].x, e["cell"].y] }),
		"equipped": equipped,
		"belt": inv.belt.map(func(i: Variant) -> Variant: return i.to_dict() if i != null else null),
	}


static func inventory_from_dict(d: Dictionary) -> Inventory:
	var inv := Inventory.new()
	for e: Dictionary in d["grid"]:
		inv.grid.append({ "item": Item.from_dict(e["item"]), "cell": Vector2i(int(e["cell"][0]), int(e["cell"][1])) })
	for slot: String in d["equipped"]:
		inv.equipped[slot] = Item.from_dict(d["equipped"][slot])
	var belt: Array = d["belt"]
	for i in mini(belt.size(), inv.belt.size()):
		inv.belt[i] = Item.from_dict(belt[i]) if belt[i] != null else null
	return inv
