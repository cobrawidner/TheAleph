extends SceneTree
## Step 1 of baking a font for the 640x480 look: Godot renders every glyph at
## 4x (so OpenType small caps and variable weights apply as they would in
## game), with each glyph's advance and the kerning pairs, to
## art/fonts/bake/<id>_<size>_4x.png + .json. tools/bake_font.py then shrinks
## them through the same filter as the art (4x box filter, binary alpha) into
## a BMFont the game loads. Not headless (it needs the renderer).
##   <godot> --path . -s res://tools/font_bake.gd [-- <id prefix>]   (only specs whose id starts with it)

const SS := 4
const OUT := "res://art/fonts/bake/"

## [id, file, weight (0 = as is), smcp, sizes]
const SPECS := [
	["alegreya_sc", "AlegreyaSC-Regular.ttf", 0, false, [10, 11, 12, 13]],
	["alegreya_sc_bold", "AlegreyaSC-Bold.ttf", 0, false, [14, 16, 18, 28, 32]],
	["cormorant_sc", "CormorantSC-Medium.ttf", 0, false, [12, 13, 14]],
	["cormorant_sc_bold", "CormorantSC-Bold.ttf", 0, false, [14, 16]],
	["eb_garamond_sc", "EBGaramond.ttf", 500, true, [11, 12]],
	["eb_garamond_sc_semi", "EBGaramond.ttf", 620, true, [12, 13]],
	["eb_garamond_sc_bold", "EBGaramond.ttf", 700, true, [14, 16]],
]

var _jobs: Array = []
var _job := 0
var _frames := 0
var _view: SubViewport
var _canvas: Node2D
var _font: Font
var _size := 0
var _chars: Array[String] = []
var _cell := Vector2i.ZERO
var _cols := 16
var _ascent := 0.0


func _initialize() -> void:
	for code in range(32, 127):
		_chars.append(char(code))
	for c in ["’", "‘", "“", "”", "—", "–", "…", "é", "×", "·", "°"]:
		_chars.append(c)
	var only := OS.get_cmdline_user_args()
	for spec in SPECS:
		if not only.is_empty() and not str(spec[0]).begins_with(only[0]):
			continue
		for size in spec[4]:
			_jobs.append([spec, size])
	DirAccess.make_dir_recursive_absolute(OUT)
	_view = SubViewport.new()
	_view.transparent_bg = true
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_view)
	_canvas = Node2D.new()
	_canvas.draw.connect(_draw)
	_view.add_child(_canvas)
	_start()


func _make_font(spec: Array) -> Font:
	var f := FontFile.new()
	f.load_dynamic_font(ProjectSettings.globalize_path("res://art/fonts/" + spec[1]))
	f.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
	f.hinting = TextServer.HINTING_NONE
	var ts := TextServerManager.get_primary_interface()
	var v := FontVariation.new()
	v.base_font = f
	if int(spec[2]) != 0:
		v.variation_opentype = { ts.name_to_tag("wght"): int(spec[2]) }
	if spec[3]:
		v.opentype_features = { ts.name_to_tag("smcp"): 1 }
	return v


func _start() -> void:
	var job: Array = _jobs[_job]
	_font = _make_font(job[0])
	_size = int(job[1]) * SS
	_ascent = _font.get_ascent(_size)
	var h := ceili(_font.get_ascent(_size) + _font.get_descent(_size)) + SS * 4
	_cell = Vector2i(ceili(_size * 1.6) + SS * 4, h)
	_view.size = Vector2i(_cell.x * _cols, _cell.y * ceili(float(_chars.size()) / _cols))
	_frames = 0
	_canvas.queue_redraw()


func _draw() -> void:
	for i in _chars.size():
		var at := Vector2((i % _cols) * _cell.x + SS * 2, (i / _cols) * _cell.y + SS * 2 + _ascent)
		_canvas.draw_string(_font, at, _chars[i], HORIZONTAL_ALIGNMENT_LEFT, -1, _size, Color.WHITE)


func _advance(s: String) -> float:
	return _font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, _size).x


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 4:
		return false
	var job: Array = _jobs[_job]
	var name := "%s_%d" % [job[0][0], job[1]]
	_view.get_texture().get_image().save_png(OUT + name + "_4x.png")
	var glyphs := []
	for i in _chars.size():
		glyphs.append({ "code": _chars[i].unicode_at(0), "advance": _advance(_chars[i]) })
	# Kerning: how much a pair differs from its two advances, where it differs at 1x.
	var kerning := []
	for a in _chars:
		for b in _chars:
			if a == " " or b == " ":
				continue
			var k := _advance(a + b) - _advance(a) - _advance(b)
			if absf(k) >= SS * 0.5:
				kerning.append([a.unicode_at(0), b.unicode_at(0), k])
	var meta := { "id": job[0][0], "size": job[1], "ss": SS, "cell": [_cell.x, _cell.y], "cols": _cols,
		"origin": [SS * 2, SS * 2], "ascent": _ascent, "descent": _font.get_descent(_size),
		"glyphs": glyphs, "kerning": kerning }
	var f := FileAccess.open(OUT + name + "_4x.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(meta))
	f.close()
	print("baked ", name)
	_job += 1
	if _job >= _jobs.size():
		return true
	_start()
	return false
