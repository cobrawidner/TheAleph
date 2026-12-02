class_name Codex
extends RefCounted
## The codex (GDD, key K): everything the player has discovered, shared by all
## of their characters and saved apart from any one hero. Kills fill the
## bestiary; logs, townsfolk lines, identified relics and set pieces, learned
## Hronir, Zahir recipes and monolith effects are recorded as found.
## Text lives in data/codex.json.

## The codex in use (main sets it from SaveGame.read_codex). Null in tests that
## don't make one: then nothing is recorded and every recipe counts as known.
static var active: Codex

## Kills by monster id.
var kills: Dictionary = {}
## Recorded ids by kind: "logs", "relics", "set_pieces", "hronir", "recipes", "monoliths".
var found: Dictionary = {}
## What townsfolk have said, by speaker name, in the order heard.
var heard: Dictionary = {}

const KINDS := ["logs", "relics", "set_pieces", "hronir", "recipes", "monoliths"]


func _init() -> void:
	for kind in KINDS:
		found[kind] = {}


static func data() -> Dictionary:
	return GameData.table("codex")


static func thresholds() -> Array:
	return data()["thresholds"]


## Counts a kill. Returns the entry's new stage if this kill revealed more
## (1-4), else 0.
func record_kill(monster_id: String) -> int:
	var before := stage(monster_id)
	kills[monster_id] = int(kills.get(monster_id, 0)) + 1
	var after := stage(monster_id)
	return after if after > before else 0


func kills_of(monster_id: String) -> int:
	return int(kills.get(monster_id, 0))


## How much of an entry is revealed: 0 (a silhouette) to 4 (complete). A
## unique monster's entry is whole after one kill.
func stage(monster_id: String) -> int:
	var n := kills_of(monster_id)
	if n > 0 and GameData.table("monsters").get(monster_id, {}).get("unique", false):
		return 4
	var s := 0
	for t in thresholds():
		if n >= int(t):
			s += 1
	return s


## The bestiary's reward (GDD): damage percent against a family once any of
## its entries is complete. It doesn't stack within a family.
func family_bonus(family: String) -> int:
	if family == "" or family == "bosses":
		return 0
	var need := int(thresholds()[-1])
	for id: String in kills:
		if int(kills[id]) >= need:
			var m: Dictionary = GameData.table("monsters").get(id, {})
			if m.get("family", "") == family and not m.get("unique", false):
				return int(data()["complete_bonus_percent"])
	return 0


func knows(kind: String, id: String) -> bool:
	return found[kind].has(id)


## Records `id` under `kind`. True if it was new.
func note(kind: String, id: String) -> bool:
	if id == "" or found[kind].has(id):
		return false
	found[kind][id] = true
	return true


## Remembers a line a townsperson said (People). True if it was new.
func hear(speaker: String, text: String) -> bool:
	if text == "":
		return false
	if not heard.has(speaker):
		heard[speaker] = []
	if text in heard[speaker]:
		return false
	heard[speaker].append(text)
	return true


## Relics and set pieces are recorded the first time they're seen identified.
func note_item(item: Item) -> bool:
	if item == null or item.needs_identify():
		return false
	if item.quality == Item.Quality.RELIC:
		return note("relics", item.relic_id)
	if item.quality == Item.Quality.SET:
		return note("set_pieces", item.set_piece)
	return false


## Whether a Zahir recipe can be used: recipes marked "discovered" in
## recipes.json only once learned.
static func recipe_known(id: String) -> bool:
	if active == null:
		return true
	for r: Dictionary in GameData.table("recipes")["recipes"]:
		if r["id"] == id:
			return not r.get("discovered", false) or active.knows("recipes", id)
	return false


# Shortcuts that do nothing without an active codex.

static func record(kind: String, id: String) -> bool:
	return active != null and active.note(kind, id)


static func record_item(item: Item) -> void:
	if active != null:
		active.note_item(item)


static func record_heard(speaker: String, text: String) -> void:
	if active != null:
		active.hear(speaker, text)


func to_dict() -> Dictionary:
	var lists := {}
	for kind in KINDS:
		lists[kind] = found[kind].keys()
	return { "kills": kills, "found": lists, "heard": heard }


static func from_dict(d: Dictionary) -> Codex:
	var c := Codex.new()
	for id: String in d.get("kills", {}):
		c.kills[id] = int(d["kills"][id])
	var lists: Dictionary = d.get("found", {})
	for kind in KINDS:
		for id in lists.get(kind, []):
			c.found[kind][str(id)] = true
	for speaker: String in d.get("heard", {}):
		c.heard[speaker] = Array(d["heard"][speaker]).map(func(t: Variant) -> String: return str(t))
	return c
