extends SceneTree
## Renders the font candidates (art/fonts) on the real interface art, one
## 640x480 frame per title/body pairing, to user://font_sheet/. Not headless.
##   <godot> --path . -s res://tests/font_sheet.gd [-- sc]
## "sc" renders the all-small-caps set (SC fonts, or EB Garamond with smcp on);
## "baked" renders the bitmap fonts from art/fonts/baked (tools/bake_font.py);
## "hires" with "baked" renders a 1280x960 interface layer with the 2x-density fonts.

const TITLES := [["Cinzel", "Cinzel.ttf", 700], ["Grenze Gotisch", "GrenzeGotisch.ttf", 600], ["UnifrakturMaguntia", "UnifrakturMaguntia.ttf", 0]]
const BODIES := [["IM Fell English", "IMFellEnglish.ttf", 0], ["Alegreya", "Alegreya.ttf", 500]]
## Small-caps set: [title spec, body spec]; spec = [name, file, weight (0 = as is), smcp].
const SC_PAIRS := [
	[["Alegreya SC Bold", "AlegreyaSC-Bold.ttf", 0, false], ["Alegreya SC", "AlegreyaSC-Regular.ttf", 0, false]],
	[["Cormorant SC Bold", "CormorantSC-Bold.ttf", 0, false], ["Cormorant SC Medium", "CormorantSC-Medium.ttf", 0, false]],
	[["EB Garamond SC", "EBGaramond.ttf", 700, true], ["EB Garamond SC", "EBGaramond.ttf", 500, true]],
]
## Baked set: [label, title 16, title 14, body].
const BAKED := [
	["Alegreya SC (baked, body 13)", "alegreya_sc_bold_16", "alegreya_sc_bold_14", "alegreya_sc_13"],
	["Cormorant SC (baked, body 14)", "cormorant_sc_bold_16", "cormorant_sc_bold_14", "cormorant_sc_14"],
	["EB Garamond SC (baked, semibold body 13)", "eb_garamond_sc_bold_16", "eb_garamond_sc_bold_14", "eb_garamond_sc_semi_13"],
]
const GOLD := Color(0.86, 0.7, 0.25)
const TEXT := Color(0.82, 0.78, 0.68)
const DIM := Color(0.6, 0.57, 0.5)
const BLUE := Color(0.5, 0.6, 1.0)

var _pairs: Array = []
var _i := 0
var _frames := 0
var _canvas: Node2D
var _title: Font
var _body: Font
var _label := ""
var _small_caps := false
var _baked := false
var _title_big: Font
var _hires := false


func _font(spec: Array) -> Font:
	var f := FontFile.new()
	f.load_dynamic_font(ProjectSettings.globalize_path("res://art/fonts/" + spec[1]))
	if int(spec[2]) == 0 and not (spec.size() > 3 and spec[3]):
		return f
	var ts := TextServerManager.get_primary_interface()
	var v := FontVariation.new()
	v.base_font = f
	if int(spec[2]) != 0:
		v.variation_opentype = { ts.name_to_tag("wght"): int(spec[2]) }
	if spec.size() > 3 and spec[3]:
		v.opentype_features = { ts.name_to_tag("smcp"): 1 }
	return v


func _initialize() -> void:
	_small_caps = OS.get_cmdline_user_args().has("sc")
	_baked = OS.get_cmdline_user_args().has("baked")
	_hires = OS.get_cmdline_user_args().has("hires")
	if _baked:
		_pairs = BAKED.duplicate()
	elif _small_caps:
		_pairs = SC_PAIRS.duplicate()
	else:
		for t in TITLES:
			for b in BODIES:
				_pairs.append([t, b])
	root.size = Vector2i(1280, 960) if _hires else Vector2i(640, 480)
	root.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_canvas = Node2D.new()
	if _hires:
		# The project stretches 640x480 content to the window, so a 1280x960 root already draws it 2x.
		root.content_scale_size = Vector2i(640, 480)
		root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	_canvas.draw.connect(_draw_frame)
	root.add_child(_canvas)
	_next()


func _next() -> void:
	var p: Array = _pairs[_i]
	if _baked:
		var sfx := "_2x" if _hires else ""
		_title_big = load("res://art/fonts/baked/%s%s.fnt" % [p[1], sfx])
		_title = load("res://art/fonts/baked/%s%s.fnt" % [p[2], sfx])
		_body = load("res://art/fonts/baked/%s%s.fnt" % [p[3], sfx])
		_label = p[0] + (" at 2x density" if _hires else "")
		_canvas.queue_redraw()
		return
	_title_big = null
	_title = _font(p[0])
	_body = _font(p[1])
	_label = "%s  +  %s" % [p[0][0], p[1][0]]
	_canvas.queue_redraw()


func _img(path: String) -> Texture2D:
	# Art keeps a reference; a texture only drawn from a local would be freed before it renders.
	return Art.tex(path)


## Text: at 2x density it is drawn at half scale, so the 2x glyphs land one texel per screen pixel.
func _str(c: CanvasItem, font: Font, at: Vector2, text: String, align: int, width: float, size: int, color: Color) -> void:
	if not _hires:
		c.draw_string(font, at, text, align, width, size, color)
		return
	c.draw_set_transform(at, 0.0, Vector2(0.5, 0.5))
	c.draw_string(font, Vector2.ZERO, text, align, width * 2.0 if width > 0 else width, size * 2, color)
	c.draw_set_transform(Vector2.ZERO)


func _ml(c: CanvasItem, font: Font, at: Vector2, text: String, align: int, width: float, size: int, lines: int, color: Color) -> void:
	if not _hires:
		c.draw_multiline_string(font, at, text, align, width, size, lines, color)
		return
	c.draw_set_transform(at, 0.0, Vector2(0.5, 0.5))
	c.draw_multiline_string(font, Vector2.ZERO, text, align, width * 2.0, size * 2, lines, color)
	c.draw_set_transform(Vector2.ZERO)


func _draw_frame() -> void:
	var c := _canvas
	c.draw_rect(Rect2(0, 0, 640, 480), Color(0.03, 0.03, 0.035))
	var floor := _img("world/labs/floor_tile_00.png")
	if floor != null:
		for y in 16:
			for x in 12:
				c.draw_texture(floor, Vector2(x * 64 - (y % 2) * 32 - 32, y * 16 - 16), Color(0.35, 0.35, 0.35))
	# A monster name and life bar, as hovered.
	_str(c, _title_big if _title_big != null else _title, Vector2(0, 24), "Chitterjaw", HORIZONTAL_ALIGNMENT_CENTER, 640, 16, GOLD)
	c.draw_rect(Rect2(270, 30, 100, 4), Color(0.62, 0.06, 0.05))
	# The shop.
	var store := _img("ui/store_panel.png")
	if store != null:
		c.draw_texture_rect(store, Rect2(10, 48, 300, 304), false)
	_str(c, _title, Vector2(20, 68), "Dr. Nadia Reyes, Medic", HORIZONTAL_ALIGNMENT_LEFT, 230, 14, GOLD)
	_ml(c, _body, Vector2(20, 86), "Sit. You're bleeding on my floor again. The gel won't hold you together forever.", HORIZONTAL_ALIGNMENT_LEFT, 280, 11, 3, TEXT)
	var y := 130.0
	for row in [["Talk", ""], ["Buy items", ""], ["Biogel injector", "50"], ["Psi-fluid injector", "50"], ["Stat serum", "750"], ["Leave", ""]]:
		_str(c, _body, Vector2(22, y), row[0], HORIZONTAL_ALIGNMENT_LEFT, 200, 12, TEXT)
		if row[1] != "":
			_str(c, _body, Vector2(230, y), row[1], HORIZONTAL_ALIGNMENT_RIGHT, 70, 12, GOLD)
		y += 16
	_str(c, _body, Vector2(20, 342), "Credits: 1,436", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, GOLD)
	# The inventory with a tooltip over it.
	var inv := _img("ui/inventory_panel.png")
	if inv != null:
		c.draw_texture(inv, Vector2(334, 48))
	_str(c, _body, Vector2(342, 66), "Credits: 1,436", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, GOLD)
	var box := Rect2(360, 230, 230, 106)
	c.draw_rect(box, Color(0.05, 0.05, 0.06, 0.94))
	c.draw_rect(box, Color(0.45, 0.42, 0.37), false, 1.0)
	_str(c, _title, box.position + Vector2(8, 18), "The Last Watch", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, GOLD)
	var lines := [["Sealed Helm", TEXT], ["Armor: 41", TEXT], ["+50% resist all", BLUE], ["+15 to strength and vitality", BLUE], ["-2 to light radius", BLUE], ["Requires 75 strength", DIM]]
	for i in lines.size():
		_str(c, _body, box.position + Vector2(8, 34 + i * 12), lines[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 11, lines[i][1])
	# The bottom bar and a message line.
	var bar := _img("ui/hud_bar.png")
	if bar != null:
		c.draw_texture(bar, Vector2(0, 420))
	_str(c, _body, Vector2(0, 412), "A face in the wall whispers: \"Come down.\"", HORIZONTAL_ALIGNMENT_CENTER, 640, 12, TEXT)
	_str(c, _body, Vector2(0, 472), "Marine    Level 12    XP 112,045 / 140,000", HORIZONTAL_ALIGNMENT_CENTER, 640, 12, TEXT)
	_str(c, _body, Vector2(6, 474), _label, HORIZONTAL_ALIGNMENT_LEFT, -1, 9, Color(0.4, 0.9, 0.5))


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames % 6 != 0:
		return false
	DirAccess.make_dir_recursive_absolute("user://font_sheet")
	var img := root.get_texture().get_image()
	if not _hires:
		img.resize(1280, 960, Image.INTERPOLATE_NEAREST)
	img.save_png("user://font_sheet/%s_%d.png" % [("hires" if _hires else "baked") if _baked else ("sc" if _small_caps else "pair"), _i])
	print("saved pair_%d: %s" % [_i, _label])
	_i += 1
	if _i >= _pairs.size():
		return true
	_next()
	return false
