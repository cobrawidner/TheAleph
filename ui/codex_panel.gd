class_name CodexPanel
extends Control
## The codex (GDD, key K): two pages above the belt. The left page has the
## categories and a list; the right page shows the chosen entry. Bestiary
## entries open up with kills (silhouette, then lore, resistances and tiers,
## full stats and a Halcyon note, then complete). Everything else lists what
## the shared codex (Codex.active) has recorded.

const TEXT := Color(0.82, 0.78, 0.68)
const DIM := Color(0.5, 0.48, 0.44)
const GOLD := Color(0.86, 0.7, 0.25)
const GREEN := Color(0.3, 0.85, 0.3)
const BLUE := Color(0.53, 0.53, 1.0)
const FRAME := "quest_panel"
const LEFT := Vector2(10, 16)
const RIGHT := Vector2(330, 16)
const ROW_H := 13
const TABS := [["bestiary", "Bestiary"], ["logs", "Logs"], ["people", "People"], ["relics", "Relics"],
	["sets", "Sets"], ["hronir", "Hronir"], ["recipes", "Recipes"], ["monoliths", "Monoliths"]]

var ui: UiState
var tab := "bestiary"
## The list rows: { text, color, id, header, right }.
var _rows: Array[Dictionary] = []
var _selected := -1
var _scroll := 0
var _detail_scroll := 0


func _ready() -> void:
	position = Vector2.ZERO
	size = Vector2(640, 322)
	mouse_filter = Control.MOUSE_FILTER_STOP


func codex() -> Codex:
	return Codex.active if Codex.active != null else Codex.new()


func open(which := "") -> void:
	if which != "":
		tab = which
	_rebuild()
	visible = true


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


# --- layout ---------------------------------------------------------------------

static func left_page() -> Rect2:
	var p := UiFrame.page(FRAME)
	return Rect2(p.position + LEFT, p.size)


static func right_page() -> Rect2:
	var p := UiFrame.page(FRAME)
	return Rect2(p.position + RIGHT, p.size)


func tab_rect(i: int) -> Rect2:
	var page := left_page()
	var w := floorf((page.size.x - 9) / 4.0)
	return Rect2(page.position.x + (i % 4) * (w + 3), page.position.y + (i / 4) * 17, w, 14)


func _list_top() -> float:
	return left_page().position.y + 50


func visible_rows() -> int:
	return int((left_page().end.y - _list_top()) / ROW_H)


func _row_at(point: Vector2) -> int:
	var page := left_page()
	if point.x < page.position.x or point.x > page.end.x or point.y < _list_top():
		return -1
	var i := int((point.y - _list_top()) / ROW_H)
	if i >= visible_rows():
		return -1
	i += _scroll
	return i if i < _rows.size() else -1


# --- input ----------------------------------------------------------------------

func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click == null or not click.pressed:
		return
	accept_event()
	var on_right := click.position.x >= RIGHT.x
	if click.button_index == MOUSE_BUTTON_WHEEL_DOWN or click.button_index == MOUSE_BUTTON_WHEEL_UP:
		var step := 1 if click.button_index == MOUSE_BUTTON_WHEEL_DOWN else -1
		if on_right:
			_detail_scroll = maxi(_detail_scroll + step, 0)
		else:
			_scroll = clampi(_scroll + step, 0, maxi(_rows.size() - visible_rows(), 0))
		return
	if click.button_index != MOUSE_BUTTON_LEFT:
		return
	for i in TABS.size():
		if tab_rect(i).has_point(click.position):
			tab = TABS[i][0]
			_rebuild()
			return
	var row := _row_at(click.position)
	if row >= 0 and not _rows[row].get("header", false):
		select(row)


func select(row: int) -> void:
	_selected = row
	_detail_scroll = 0


# --- the lists ------------------------------------------------------------------

func _rebuild() -> void:
	_rows.clear()
	_scroll = 0
	_detail_scroll = 0
	var c := codex()
	match tab:
		"bestiary":
			for id in bestiary_ids():
				var known := c.stage(id) > 0
				var color := GOLD if GameData.monster(id).get("unique", false) else TEXT
				_rows.append({ "id": id, "text": GameData.monster(id)["name"] if known else "???",
					"color": (GREEN if c.stage(id) >= 4 and color == TEXT else color) if known else DIM,
					"right": str(c.kills_of(id)) if known else "" })
		"logs":
			var by_speaker := {}
			var logs := GameData.table("logs")
			for id in GameData.ids("logs"):
				if c.knows("logs", id):
					var who := str(logs[id].get("speaker", "Unsigned"))
					if not by_speaker.has(who):
						by_speaker[who] = []
					by_speaker[who].append(id)
			for who: String in by_speaker:
				_rows.append({ "text": Story.fill(who), "color": GOLD, "header": true })
				for id: String in by_speaker[who]:
					_rows.append({ "id": id, "text": "  " + str(logs[id]["name"]), "color": TEXT })
		"people":
			for who: String in c.heard:
				_rows.append({ "id": who, "text": who, "color": TEXT, "right": str(c.heard[who].size()) })
		"relics":
			var relics := GameData.table("relics")
			for id in GameData.ids("relics"):
				if c.knows("relics", id):
					_rows.append({ "id": id, "text": relics[id]["name"], "color": GOLD })
		"sets":
			var sets: Dictionary = GameData.table("sets")["sets"]
			for id: String in sets:
				var got := 0
				for piece: String in sets[id]["pieces"]:
					if c.knows("set_pieces", piece):
						got += 1
				if got > 0:
					_rows.append({ "id": id, "text": sets[id]["name"], "color": GREEN, "right": "%d/%d" % [got, sets[id]["pieces"].size()] })
		"hronir":
			var all: Dictionary = GameData.table("glyphs")["hronir"]
			for id: String in all:
				var known := c.knows("hronir", id)
				_rows.append({ "id": id, "text": all[id]["name"] if known else "???", "color": GOLD if known else DIM })
		"recipes":
			for r: Dictionary in GameData.table("recipes")["recipes"]:
				var known := c.knows("recipes", r["id"])
				_rows.append({ "id": r["id"], "text": r["name"] if known else "???", "color": TEXT if known else DIM })
		"monoliths":
			var m := GameData.table("monoliths")
			for group in ["monoliths", "pools"]:
				for id: String in m[group]:
					if not id.begins_with("_"):
						var known := c.knows("monoliths", id)
						_rows.append({ "id": id, "group": group, "text": m[group][id]["name"], "color": TEXT if known else DIM })
	_selected = -1
	for i in _rows.size():
		if not _rows[i].get("header", false):
			_selected = i
			break


## Every monster the bestiary lists, shallowest first: the common types, then
## the named ones by the level they live on.
static func bestiary_ids() -> Array[String]:
	var common: Array[String] = []
	var named: Array[String] = []
	var table := GameData.table("monsters")
	for id in GameData.ids("monsters"):
		if table[id].get("ai", "") == "golem":
			continue
		if table[id].get("unique", false):
			named.append(id)
		else:
			common.append(id)
	var depth := func(id: String) -> int: return _levels(id)[0] if not _levels(id).is_empty() else 99
	common.sort_custom(func(a: String, b: String) -> bool: return depth.call(a) < depth.call(b))
	named.sort_custom(func(a: String, b: String) -> bool: return depth.call(a) < depth.call(b))
	common.append_array(named)
	return common


func progress_text() -> String:
	var c := codex()
	match tab:
		"bestiary":
			var ids := bestiary_ids()
			var seen := ids.filter(func(id: String) -> bool: return c.stage(id) > 0).size()
			var done := ids.filter(func(id: String) -> bool: return c.stage(id) >= 4 and not GameData.monster(id).get("unique", false)).size()
			return "%d of %d recorded, %d complete" % [seen, ids.size(), done]
		"logs":
			return "%d of %d logs found" % [c.found["logs"].size(), GameData.ids("logs").size()]
		"people":
			return "What people have told you"
		"relics":
			return "%d of %d relics identified" % [c.found["relics"].size(), GameData.ids("relics").size()]
		"sets":
			return "%d set pieces found" % c.found["set_pieces"].size()
		"hronir":
			return "%d of %d Hronir learned" % [c.found["hronir"].size(), GameData.table("glyphs")["hronir"].size()]
		"recipes":
			return "%d of %d recipes recorded" % [c.found["recipes"].size(), GameData.table("recipes")["recipes"].size()]
		"monoliths":
			return "%d monolith effects recorded" % c.found["monoliths"].size()
	return ""


# --- the entry ------------------------------------------------------------------

## The chosen entry as a title and paragraphs ({ text, color }).
func detail() -> Dictionary:
	if _selected < 0 or _selected >= _rows.size():
		return { "title": "", "lines": [{ "text": _empty_text(), "color": DIM }] }
	var id: String = _rows[_selected]["id"]
	match tab:
		"bestiary": return bestiary_detail(id, codex())
		"logs":
			var log: Dictionary = GameData.table("logs")[id]
			return { "title": log["name"], "lines": [{ "text": Story.fill(str(log.get("speaker", ""))), "color": GOLD }, { "text": Story.fill(log["text"]), "color": TEXT }] }
		"people":
			var lines: Array = []
			for t: String in codex().heard[id]:
				lines.append({ "text": t, "color": TEXT })
			return { "title": id, "lines": lines }
		"relics": return _relic_detail(id)
		"sets": return _set_detail(id)
		"hronir": return _hronir_detail(id)
		"recipes":
			if not codex().knows("recipes", id):
				return { "title": "Unrecorded", "lines": [{ "text": "The Zahir does something here that no one has written down.", "color": DIM }] }
			var r := {}
			for each: Dictionary in GameData.table("recipes")["recipes"]:
				if each["id"] == id:
					r = each
			return { "title": r["name"], "lines": [{ "text": "Put in: " + str(r["inputs"]), "color": TEXT }, { "text": "Get: " + str(r["result"]), "color": BLUE }] }
		"monoliths":
			var m: Dictionary = GameData.table("monoliths")[_rows[_selected]["group"]][id]
			if not codex().knows("monoliths", id):
				return { "title": m["name"], "lines": [{ "text": "You haven't touched one. What it does is unrecorded.", "color": DIM }] }
			return { "title": m["name"], "lines": [{ "text": str(m.get("message", "")), "color": DIM }, { "text": str(m.get("known", "")), "color": BLUE }] }
	return { "title": "", "lines": [] }


func _empty_text() -> String:
	return { "logs": "No logs found yet. Terminals, recorders and inscriptions are kept here once read.",
		"people": "No one has told you anything yet.",
		"relics": "No relics identified yet. Their lore is kept here once they are.",
		"sets": "No set pieces found yet." }.get(tab, "")


## A bestiary entry at its stage (GDD thresholds).
static func bestiary_detail(id: String, c: Codex) -> Dictionary:
	var m := GameData.monster(id)
	var stage := c.stage(id)
	var t := Codex.thresholds()
	var cd := Codex.data()
	var lines: Array = []
	if stage == 0:
		return { "title": "Unknown", "lines": [{ "text": "Kill one to record it.", "color": DIM }] }
	var unique: bool = m.get("unique", false)
	lines.append({ "text": "Killed: %d" % c.kills_of(id), "color": DIM })
	if unique:
		var u: Dictionary = cd["uniques"].get(id, {})
		lines.append({ "text": "\"%s\"  - %s" % [u.get("text", ""), u.get("speaker", "")], "color": TEXT })
	else:
		lines.append({ "text": str(cd["bestiary"].get(id, "")), "color": TEXT })
	if stage < 2:
		lines.append({ "text": "%d kills: what it resists, and where it lives." % int(t[1]), "color": DIM })
		return { "title": m["name"], "lines": lines }
	var imm: Array = m.get("immunities", [])
	var res: Array = m.get("resistances", [])
	lines.append({ "text": "Immune: %s.  Resists: %s." % [", ".join(imm) if not imm.is_empty() else "nothing",
		", ".join(res) if not res.is_empty() else "nothing"], "color": BLUE })
	lines.append({ "text": "Found in: " + _where(id), "color": BLUE })
	if stage < 3:
		lines.append({ "text": "%d kills: its full measure." % int(t[2]), "color": DIM })
		return { "title": m["name"], "lines": lines }
	var life := str(int(m["life_min"])) if int(m["life_min"]) == int(m["life_max"]) else "%d-%d" % [int(m["life_min"]), int(m["life_max"])]
	lines.append({ "text": "Life %s   Armour %d   To hit %d%%   Damage %d-%d   XP %d" % [life,
		int(m["armor_class"]), int(m["to_hit"]), int(m["min_damage"]), int(m["max_damage"]), int(m["xp"])], "color": TEXT })
	var ability := str(cd["abilities"].get(m.get("ai", ""), ""))
	if ability != "":
		lines.append({ "text": ability, "color": TEXT })
	var family: Dictionary = cd["families"].get(m.get("family", ""), {})
	if not unique and family.has("note"):
		lines.append({ "text": family["note"], "color": DIM })
	if unique:
		return { "title": m["name"], "lines": lines }
	if stage < 4:
		lines.append({ "text": "%d kills: entry complete." % int(t[3]), "color": DIM })
	else:
		lines.append({ "text": "Entry complete: +%d%% damage against %s." % [int(cd["complete_bonus_percent"]), family.get("name", "its kind")], "color": GREEN })
	return { "title": m["name"], "lines": lines }


## The dungeon levels a monster lives on: its range, a named one's level, or
## a quest monster's (codex.json boss_levels).
static func _levels(id: String) -> Array[int]:
	var m := GameData.monster(id)
	var dlvls: Array[int] = []
	if Codex.data()["boss_levels"].has(id):
		dlvls.append(int(Codex.data()["boss_levels"][id]))
	elif m.has("placed_dlvl"):
		dlvls.append(int(m["placed_dlvl"]))
	else:
		for d in range(maxi(int(m.get("min_dlvl", 0)), 1), int(m.get("max_dlvl", 0)) + 1):
			dlvls.append(d)
	return dlvls


static func _where(id: String) -> String:
	var dlvls := _levels(id)
	var names: Array[String] = []
	for d in dlvls:
		var tier := GameData.tier(d)
		if not tier.is_empty() and not str(tier["name"]) in names:
			names.append(str(tier["name"]))
	if names.is_empty():
		return "the deep places, alone"
	return ", ".join(names) + (" (level %d)" % dlvls[0] if dlvls.size() == 1 else " (levels %d-%d)" % [dlvls[0], dlvls[-1]])


func _relic_detail(id: String) -> Dictionary:
	var item := ItemGen.make_relic(id, GameRng.new(1))
	item.identified = true
	var lines: Array = [{ "text": item.base_name(), "color": TEXT }]
	for a in item.affixes():
		for text in Item.effect_text(a["data"], a["roll"]):
			lines.append({ "text": text, "color": Item.NAME_GOLD })
	var flavor := str(item.relic().get("flavor", ""))
	if flavor != "":
		lines.append({ "text": flavor, "color": DIM })
	return { "title": item.display_name(), "lines": lines }


func _set_detail(id: String) -> Dictionary:
	var s: Dictionary = GameData.table("sets")["sets"][id]
	var lines: Array = []
	for piece: String in s["pieces"]:
		var p: Dictionary = s["pieces"][piece]
		var base := str(GameData.item_base(p["base"])["name"])
		if codex().knows("set_pieces", piece):
			lines.append({ "text": "%s (%s)" % [p["name"], base], "color": GREEN })
			var effects: Array[String] = []
			for power: Dictionary in p["powers"]:
				effects.append_array(Item.effect_text(power, power))
			lines.append({ "text": "   " + ", ".join(effects), "color": BLUE })
		else:
			lines.append({ "text": "??? (%s)" % base, "color": DIM })
	return { "title": s["name"], "lines": lines }


func _hronir_detail(id: String) -> Dictionary:
	if not codex().knows("hronir", id):
		return { "title": "Unwritten", "lines": [{ "text": "Not yet expected, so it doesn't exist. Logs, data-cores and ARCHIVE teach them.", "color": DIM }] }
	var h: Dictionary = GameData.table("glyphs")["hronir"][id]
	var lines: Array = [{ "text": Hronir.describe(id), "color": TEXT }]
	for power: String in h["powers"]:
		for text in Item.effect_text({ "power": power }, { "value": h["powers"][power] }):
			lines.append({ "text": text, "color": BLUE })
	return { "title": h["name"], "lines": lines }


# --- drawing --------------------------------------------------------------------

func _frame(at: Vector2, title: String) -> void:
	draw_set_transform(at)
	if not Art.draw_panel(self, FRAME, Vector2(300, 304)):
		draw_rect(Rect2(Vector2.ZERO, Vector2(300, 304)), Color(0.09, 0.085, 0.08, 0.94))
		draw_rect(Rect2(Vector2.ZERO, Vector2(300, 304)), Color(0.4, 0.38, 0.34), false, 1.0)
	UiFrame.draw_title(self, FRAME, title, 13, GOLD)
	draw_set_transform(Vector2.ZERO)


func _draw() -> void:
	_frame(LEFT, "Codex")
	var d := detail()
	_frame(RIGHT, str(d["title"]))
	var font := UiFont.at(10)
	for i in TABS.size():
		var r := tab_rect(i)
		var active: bool = TABS[i][0] == tab
		draw_rect(r, Color(0.15, 0.13, 0.11) if active else Color(0.08, 0.075, 0.07))
		draw_rect(r, GOLD if active else Color(0.35, 0.32, 0.28), false, 1.0)
		draw_string(font, Vector2(r.position.x, r.end.y - 3), TABS[i][1], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 10, TEXT if active else DIM)
	var page := left_page()
	draw_string(font, Vector2(page.position.x, _list_top() - 6), progress_text(), HORIZONTAL_ALIGNMENT_LEFT, page.size.x, 10, DIM)
	for n in visible_rows():
		var i := _scroll + n
		if i >= _rows.size():
			break
		var row := _rows[i]
		var y := _list_top() + n * ROW_H
		if i == _selected:
			draw_rect(Rect2(page.position.x - 2, y, page.size.x + 4, ROW_H), Color(0.2, 0.17, 0.12, 0.8))
		draw_string(font, Vector2(page.position.x, y + ROW_H - 3), row["text"], HORIZONTAL_ALIGNMENT_LEFT, page.size.x - 34, 10, row["color"])
		if row.has("right"):
			draw_string(font, Vector2(page.end.x - 34, y + ROW_H - 3), row["right"], HORIZONTAL_ALIGNMENT_RIGHT, 34, 10, DIM)
	if _rows.size() > visible_rows():
		var bar := Rect2(page.end.x + 3, _list_top(), 2, visible_rows() * ROW_H)
		draw_rect(bar, Color(0.2, 0.19, 0.17))
		var h := bar.size.y * visible_rows() / _rows.size()
		draw_rect(Rect2(bar.position.x, bar.position.y + (bar.size.y - h) * _scroll / maxf(_rows.size() - visible_rows(), 1), 2, h), GOLD)
	_draw_detail(d)


func _draw_detail(d: Dictionary) -> void:
	var page := right_page()
	var y := page.position.y + 2
	if tab == "bestiary" and _selected >= 0:
		var id: String = _rows[_selected]["id"]
		_draw_portrait(id, Rect2(page.position.x, y, page.size.x, 60), codex().stage(id) > 0)
		y += 64
	var lines: Array = d["lines"]
	for i in range(mini(_detail_scroll, maxi(lines.size() - 1, 0)), lines.size()):
		var l: Dictionary = lines[i]
		var height := font_height(l["text"], page.size.x)
		if y + height > page.end.y + 4:
			draw_string(UiFont.at(10), Vector2(page.end.x - 120, page.end.y + 4), "scroll for more", HORIZONTAL_ALIGNMENT_RIGHT, 120, 10, DIM)
			break
		draw_multiline_string(UiFont.at(10), Vector2(page.position.x, y + 9), l["text"], HORIZONTAL_ALIGNMENT_LEFT, page.size.x, 10, -1, l["color"])
		y += height + 5


static func font_height(text: String, width: float) -> float:
	var s := UiFont.at(10).get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, width, 10)
	return s.y


## The monster's idle frame, or a dark silhouette before the first kill.
func _draw_portrait(id: String, box: Rect2, known: bool) -> void:
	var m := GameData.monster(id)
	var sprite := Art.sprite(id)
	if sprite.is_empty() and m.has("base"):
		sprite = Art.sprite(str(m["base"]))
	var tint := Color.WHITE if known else Color(0.14, 0.13, 0.12)
	var foot := Vector2(box.get_center().x, box.end.y - 4)
	if not sprite.is_empty():
		var frame: Vector2 = sprite["frame"]
		var scale := minf(1.0, minf(box.size.y / frame.y, box.size.x / frame.x) * 1.4)
		# Anchor at the frame's foot: scale the anchor so tall sheets still fit.
		Art.draw_frame(self, sprite, "idle", 0, 0, foot, scale, tint)
		return
	var color := Color(str(m.get("color", "#777777"))) if known else tint
	draw_circle(foot - Vector2(0, 18), 14 * float(m.get("body_scale", 1.0)), color)
