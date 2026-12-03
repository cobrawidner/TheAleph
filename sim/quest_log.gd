class_name QuestLog
extends RefCounted
## Quest states for one game, D1-style: at the start one quest of each group
## is ruled out (data/quests.json), the rest wait until a townsperson or an
## encounter starts them. Also keeps the codex of monolith effects seen.
## States: "unavailable", "waiting" (in this game, not started), "active", "done".

var states: Dictionary = {}
## Per-quest progress notes, e.g. { "weak_one": { "talk": 2 } }.
var vars: Dictionary = {}
## Monolith and pool ids whose effect the player has seen (the codex).
var known_monoliths: Dictionary = {}


static func cfg() -> Dictionary:
	return GameData.table("quests")


static func quest(id: String) -> Dictionary:
	return cfg()["quests"][id]


static func line(key: String) -> String:
	return Story.fill(cfg()["lines"].get(key, ""))


## D1 InitialiseQuestPools: every quest starts waiting, then one per group is ruled out.
func roll(rng: GameRng) -> void:
	states.clear()
	vars.clear()
	for id: String in cfg()["quests"]:
		states[id] = "waiting"
	for group: Array in cfg()["groups"]:
		states[group[rng.range_int(0, group.size() - 1)]] = "unavailable"


func state(id: String) -> String:
	return states.get(id, "unavailable")


func is_available(id: String) -> bool:
	return state(id) != "unavailable"


func is_active(id: String) -> bool:
	return state(id) == "active"


func is_done(id: String) -> bool:
	return state(id) == "done"


## Starts a waiting quest. True if it changed.
func start(id: String) -> bool:
	if state(id) != "waiting":
		return false
	states[id] = "active"
	return true


## Finishes a quest that is in this game (waiting or active). True if it changed.
func finish(id: String) -> bool:
	if not is_available(id) or is_done(id):
		return false
	states[id] = "done"
	return true


func get_var(id: String, key: String, fallback: Variant = 0) -> Variant:
	return vars.get(id, {}).get(key, fallback)


func set_var(id: String, key: String, value: Variant) -> void:
	if not vars.has(id):
		vars[id] = {}
	vars[id][key] = value


## Quests in this game whose set piece belongs on dungeon level `dlvl`.
func on_level(dlvl: int) -> Array[String]:
	var result: Array[String] = []
	for id: String in cfg()["quests"]:
		if is_available(id) and int(quest(id)["level"]) == dlvl:
			result.append(id)
	return result


## For the quest log: active and done quests, in the order they appear in data.
func entries() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for id: String in cfg()["quests"]:
		if is_active(id) or is_done(id):
			var q := quest(id)
			result.append({ "id": id, "name": q["name"], "done": is_done(id),
				"text": q.get("log_done" if is_done(id) else "log_active", "") })
	return result


func to_dict() -> Dictionary:
	return { "states": states, "vars": vars, "known_monoliths": known_monoliths }


func load_dict(d: Dictionary) -> void:
	states = d.get("states", {})
	vars = d.get("vars", {})
	known_monoliths = d.get("known_monoliths", {})
