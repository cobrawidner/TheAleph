class_name ItemIcons
extends RefCounted
## Item art. Everything that shows an item calls draw(). The icons are the ChatGPT sheets after
## the art agent's 640x480 pipeline, copied into art/icons by tools/copy_icons.py, already at
## 29 px per inventory cell. An item without an icon falls back to a primitive shape per family.

const ICON_DIR := "res://art/icons/%s.png"
const RING_LOOKS := ["neural_ring_look_a", "neural_ring_look_b", "neural_ring_look_c"]
const SIGIL_LOOKS := ["bio_sigil", "glyph_sigil", "choir_sigil"]
const INJECTORS := { "heal": "healing_injector", "full_heal": "healing_injector",
	"mana": "mana_injector", "full_mana": "mana_injector", "full_rejuv": "full_restore_injector",
	"identify": "analysis_scan", "portal": "recall_beacon", "scroll": "pattern_scroll", "spectral": "stat_serum" }
const QUEST_ICONS := { "canteen_sign": "mags_s_canteen_sign", "zahir": "tesseract",
	"pure_crystal": "pure_crystal", "squad_recorder": "found_log", "fungal_sample": "living_fungal_sample",
	"power_coil": "alien_power_coil", "choir_gland": "dormant_cocoon",
	"gold_seal": "stat_serum" }
const DATA_CORES := { "thermal": "data_core_thermal", "arc": "data_core_arc", "void": "data_core_void" }

const STEEL := Color(0.62, 0.66, 0.7)
const DARK_STEEL := Color(0.38, 0.4, 0.43)
const GRIP := Color(0.36, 0.26, 0.18)
const CLOTH := Color(0.45, 0.42, 0.33)
const GOLD := Color(0.86, 0.7, 0.25)

static var _cache: Dictionary = {}


## The icon file name (art/icons/<name>.png) for an item.
static func icon_name(item: Item) -> String:
	var b := item.base()
	if item.relic_id != "" and item.relic().has("icon"):
		return item.relic()["icon"]
	match item.family():
		"ring":
			return RING_LOOKS[clampi(item.look, 0, 2)]
		"amulet":
			return SIGIL_LOOKS[clampi(item.look, 0, 2)]
		"gold":
			# D1 shows three pile sizes: under 1000, under 2500, and more.
			if item.quantity < 1000:
				return "gold_small_pile"
			return "gold_medium_pile" if item.quantity < 2500 else "gold_large_pile"
		"data_core":
			var element := "none"
			if item.pattern != "":
				element = Patterns.data(item.pattern).get("element", "none")
			return DATA_CORES.get(element, "data_core_utility")
		"usable":
			if b["use"] == "serum":
				return "stat_serum_" + str(b["stat"])
			return INJECTORS.get(b["use"], "")
		"quest":
			return QUEST_ICONS.get(item.base_id, "")
	return item.base_id


static func texture(item: Item) -> Texture2D:
	var file := icon_name(item)
	if not _cache.has(file):
		var path := ICON_DIR % file
		_cache[file] = load(path) if file != "" and ResourceLoader.exists(path) else null
	return _cache[file]


static func draw(canvas: CanvasItem, item: Item, rect: Rect2, tint := Color.WHITE) -> void:
	var tex := texture(item)
	if tex != null:
		# Native size, centred, scaled only by whole numbers so the 640x480 pixels stay crisp;
		# a rect smaller than the icon (ground items) shrinks it to fit, keeping its shape.
		var size := tex.get_size()
		var scale := minf(rect.size.x / size.x, rect.size.y / size.y)
		if scale >= 1.0:
			scale = floorf(scale)
		var drawn := (size * scale).floor()
		canvas.draw_texture_rect(tex, Rect2((rect.position + (rect.size - drawn) / 2.0).floor(), drawn), false, tint)
		return
	var r := rect.grow(-3.0)
	var c := r.get_center()
	match item.family():
		"blade":
			canvas.draw_line(Vector2(c.x, r.end.y - 6), Vector2(c.x, r.position.y), STEEL, 3.0)
			canvas.draw_line(Vector2(c.x - 6, r.end.y - 8), Vector2(c.x + 6, r.end.y - 8), DARK_STEEL, 2.0)
			canvas.draw_line(Vector2(c.x, r.end.y - 8), Vector2(c.x, r.end.y), GRIP, 3.0)
		"cutter":
			canvas.draw_line(Vector2(c.x, r.position.y), Vector2(c.x, r.end.y), GRIP, 3.0)
			canvas.draw_colored_polygon(PackedVector2Array([
				Vector2(c.x, r.position.y + 2), Vector2(r.end.x, r.position.y - 2),
				Vector2(r.end.x, r.position.y + r.size.y * 0.4), Vector2(c.x, r.position.y + r.size.y * 0.3)]), STEEL)
		"breaker":
			canvas.draw_line(Vector2(c.x, r.position.y + 6), Vector2(c.x, r.end.y), GRIP, 3.0)
			canvas.draw_rect(Rect2(c.x - 7, r.position.y, 14, 10), DARK_STEEL)
		"firearm":
			canvas.draw_rect(Rect2(r.position.x, c.y - 4, r.size.x, 7), DARK_STEEL)
			canvas.draw_rect(Rect2(c.x - 2, c.y + 2, 6, r.size.y * 0.3), GRIP)
		"psi_staff":
			canvas.draw_line(Vector2(c.x, r.position.y + 6), Vector2(c.x, r.end.y), DARK_STEEL, 3.0)
			canvas.draw_circle(Vector2(c.x, r.position.y + 5), 5.0, Color(0.55, 0.35, 0.85))
		"helmet":
			canvas.draw_circle(Vector2(c.x, c.y + 2), r.size.x * 0.38, DARK_STEEL)
			canvas.draw_rect(Rect2(c.x - r.size.x * 0.38, c.y + 2, r.size.x * 0.76, r.size.y * 0.3), DARK_STEEL)
			canvas.draw_rect(Rect2(c.x - r.size.x * 0.3, c.y, r.size.x * 0.6, 4), Color(0.25, 0.5, 0.55))
		"suit":
			canvas.draw_colored_polygon(PackedVector2Array([
				Vector2(r.position.x + 2, r.position.y + 4), Vector2(c.x - 6, r.position.y),
				Vector2(c.x + 6, r.position.y), Vector2(r.end.x - 2, r.position.y + 4),
				Vector2(r.end.x - 6, r.end.y), Vector2(r.position.x + 6, r.end.y)]), CLOTH)
		"shield":
			canvas.draw_colored_polygon(PackedVector2Array([
				Vector2(r.position.x + 2, r.position.y), Vector2(r.end.x - 2, r.position.y),
				Vector2(r.end.x - 2, c.y), Vector2(c.x, r.end.y), Vector2(r.position.x + 2, c.y)]), DARK_STEEL)
		"ring":
			canvas.draw_arc(c, minf(r.size.x, r.size.y) * 0.32, 0.0, TAU, 16, Color(0.7, 0.75, 0.8), 2.0)
		"amulet":
			var s := minf(r.size.x, r.size.y) * 0.4
			canvas.draw_colored_polygon(PackedVector2Array([c + Vector2(0, -s), c + Vector2(s, 0),
				c + Vector2(0, s), c + Vector2(-s, 0)]), Color(0.45, 0.7, 0.45))
		"data_core":
			# The item list: a data cartridge, its casing colored by the pattern's element.
			canvas.draw_rect(Rect2(c.x - 14, c.y - 10, 28, 20), _element_color(item))
			canvas.draw_rect(Rect2(c.x - 10, c.y - 6, 20, 8), Color(0.08, 0.08, 0.09))
			for i in 5:
				canvas.draw_rect(Rect2(c.x - 11 + i * 5, c.y + 6, 3, 4), GOLD)
		"usable":
			if item.base()["use"] == "scroll":
				canvas.draw_rect(Rect2(c.x - 7, c.y - 9, 14, 18), Color(0.78, 0.74, 0.6))
				for i in 3:
					canvas.draw_line(Vector2(c.x - 4, c.y - 4 + i * 4), Vector2(c.x + 3, c.y - 5 + i * 4), Color(0.45, 0.15, 0.4))
			elif item.base()["use"] == "identify":
				canvas.draw_rect(Rect2(c.x - 7, c.y - 9, 14, 18), Color(0.75, 0.82, 0.7))
				for i in 3:
					canvas.draw_line(Vector2(c.x - 4, c.y - 4 + i * 4), Vector2(c.x + 4, c.y - 4 + i * 4), Color(0.3, 0.4, 0.3))
			else:
				canvas.draw_rect(Rect2(c.x - 3, c.y - 9, 6, 18), _injector_color(item.base()["use"]))
				canvas.draw_rect(Rect2(c.x - 4, c.y - 11, 8, 3), DARK_STEEL)
		"gold":
			var piles := clampi(item.quantity / 1000 + 1, 1, 4)
			for i in piles:
				canvas.draw_circle(c + Vector2(-5 + i * 3, 3 - i * 2), 4.0, GOLD)


static func _element_color(item: Item) -> Color:
	if item.pattern == "":
		return Color(0.45, 0.45, 0.47)
	match Patterns.data(item.pattern).get("element", "none"):
		"thermal": return Color(0.62, 0.16, 0.1)
		"arc": return Color(0.16, 0.3, 0.62)
		"void": return Color(0.12, 0.1, 0.14)
	return Color(0.45, 0.45, 0.47)


static func _injector_color(use: String) -> Color:
	match use:
		"heal", "full_heal": return Color(0.75, 0.1, 0.08)
		"mana", "full_mana": return Color(0.15, 0.3, 0.85)
	return Color(0.6, 0.3, 0.75)
