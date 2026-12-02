class_name MenuStyle
extends RefCounted
## Drawing shared by the front end and the in-game menu, after Diablo 1's: big
## centred lines, a spinning sigil either side of the one selected (D1's
## pentagrams), framed panels, plain button plates. Uses art/game/ui/menu art
## when it's there (menu.json gives frame counts) and draws stand-ins without.

const TITLE := "The Aleph"
## The palette of the 75th-anniversary Ficciones cover (the user's reference,
## 2026-12-01): muted khaki-bronze type and rules, neutral grey text, a warm
## plum-black ground, and pale steel blue.
const GOLD := Color("#a08b5c")
const TEXT := Color("#b4b2aa")
const HOT := Color("#c7b48a")
const DIM := Color("#77736b")
const OFF := Color("#4c4846")
const RED := Color(0.75, 0.2, 0.15)
const GROUND := Color("#241f21")
const RULE := Color("#807b65")
const SIGIL_FPS := 14.0
## The one colour that pops against the bronze-on-black: the selected line, the
## sigil and hot buttons. The cover's pale steel blue (the
## user picked a cold cyan accent, then this palette).
const CYAN := Color("#a6c9da")
static var accent := CYAN
## The wordmark's glow: the third colour on the wheel, at the middle of the
## wide arc between the bronze (41°) and the blue (200°): hue 301°, a muted
## mauve as desaturated as the cover's colours (user, 2026-12-01).
const MAUVE := Color("#a868a7")
static var glow := MAUVE
static var sigil_tint := Color.WHITE


## Frames in a menu art strip: menu.json "frames", else square frames for the
## sigil and one frame for anything else.
static func frames(name: String, tex: Texture2D) -> int:
	var doc: Variant = Art.json("ui/menu/menu.json")
	if doc is Dictionary:
		for key in [name, name + ".png"]:
			if doc.has(key) and doc[key] is Dictionary and doc[key].has("frames"):
				return maxi(int(doc[key]["frames"]), 1)
	if name == "sigil":
		return maxi(tex.get_width() / maxi(tex.get_height(), 1), 1)
	return 1


## The current frame of an animated strip, as a region of its texture.
static func frame_rect(name: String, tex: Texture2D, fps: float) -> Rect2:
	var n := frames(name, tex)
	var w := tex.get_width() / n
	var i := int(Time.get_ticks_msec() / 1000.0 * fps) % n
	return Rect2(i * w, 0, w, tex.get_height())


## The painted menu art (art/game/ui/menu): backdrops, frames, buttons and the
## sigil. Off draws the flat code versions. The wordmark is always set as type
## (the user rejected the painted logo's texture as AI-looking).
static var textured := true


static func draw_backdrop(ci: CanvasItem, names: Array, size: Vector2) -> void:
	ci.draw_rect(Rect2(Vector2.ZERO, size), GROUND)
	if textured:
		for n: String in names:
			var t := Art.tex(n)
			if t != null:
				ci.draw_texture_rect(t, Rect2(Vector2.ZERO, size), false)
				return
	# A faint falloff to black at the edges, no texture.
	for i in 24:
		var a := 0.05 * (1.0 - i / 24.0)
		ci.draw_rect(Rect2(0, i * 4, size.x, 4), Color(0, 0, 0, a * 4))
		ci.draw_rect(Rect2(0, size.y - (i + 1) * 4, size.x, 4), Color(0, 0, 0, a * 4))


## The wordmark's face: Cinzel Regular (art/fonts/Cinzel.ttf, a variable font
## at weight 400; SIL Open Font License, OFL_cinzel.txt), the user's choice. Its
## lower case is small capitals. Falls back to the interface font.
static var _wordmark: Font


static func wordmark_font() -> Font:
	if _wordmark == null:
		var path := "res://art/fonts/Cinzel.ttf"
		if Art.enabled and ResourceLoader.exists(path):
			var file: FontFile = load(path)
			file.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
			file.hinting = TextServer.HINTING_LIGHT
			var v := FontVariation.new()
			v.base_font = file
			v.variation_opentype = { TextServerManager.get_primary_interface().name_to_tag("wght"): 400 }
			_wordmark = v
		else:
			_wordmark = UiFont.at(20)
	return _wordmark


## Draws `text` with extra space between letters, centred on `centre_x`;
## returns its width. `font` defaults to the interface font.
static func draw_tracked(ci: CanvasItem, text: String, centre_x: float, baseline: float, px: int, tracking: float, colour: Color, face: Font = null) -> float:
	var font := face if face != null else UiFont.at(px)
	var widths: Array[float] = []
	var total := 0.0
	for ch in text:
		var w := font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		widths.append(w)
		total += w
	total += tracking * maxf(text.length() - 1, 0)
	var x := centre_x - total / 2.0
	for i in text.length():
		ci.draw_string(font, Vector2(x, baseline), text[i], HORIZONTAL_ALIGNMENT_LEFT, -1, px, colour)
		x += widths[i] + tracking
	return total


## The wordmark, set as type: a small tracked "the" between hairlines over
## "Aleph" in Cinzel (its lower case sets as small capitals), with
## a faint glow in the third colour (glow) behind it. `centre` is the middle of the
## word Aleph; `scale` 1 on the title, smaller on the menus.
static func draw_logo(ci: CanvasItem, centre: Vector2, scale: float) -> void:
	# D1's title burns; ours drifts: the art director's looping effect layer
	# (logo_fx.png, 480 x 200 frames whose point 240,150 is `centre`, made to
	# line up with art/concepts/ui/menu/wordmark_mask.png), behind the type.
	var fx := Art.tex("ui/menu/logo_fx.png")
	if fx != null:
		var doc: Variant = Art.json("ui/menu/menu.json")
		var fps := 12.0
		if doc is Dictionary and doc.get("logo_fx") is Dictionary:
			fps = float(doc["logo_fx"].get("fps", 12))
		var src := frame_rect("logo_fx", fx, fps)
		ci.draw_texture_rect_region(fx, Rect2(centre - Vector2(240, 150) * scale, src.size * scale), src)
	var face := wordmark_font()
	var big := int(round(52 * scale))
	var small := maxi(int(round(15 * scale)), 10)
	var ink := GOLD
	var base := centre.y + big * 0.32
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 1000.0 * 1.3)
	# The glow in the third colour, slowly breathing.
	# Rings of offset copies, fainter further out, so it reads as a soft halo.
	for ring in [[3.0, 0.07], [2.0, 0.12], [1.0, 0.2]]:
		var d: float = ring[0] * maxf(scale, 0.5)
		var halo := Color(glow, float(ring[1]) * (0.7 + 0.5 * pulse))
		for k in 8:
			var o := Vector2(cos(k * TAU / 8.0), sin(k * TAU / 8.0)) * d
			draw_tracked(ci, "Aleph", centre.x + o.x, base + o.y, big, 9 * scale, halo, face)
	var w := draw_tracked(ci, "Aleph", centre.x, base, big, 9 * scale, ink, face)
	var the_y := centre.y - big * 0.5 - 4 * scale
	var tw := draw_tracked(ci, "the", centre.x, the_y, small, 6 * scale, ink, face)
	var rule_y := the_y - small * 0.3
	var reach := maxf(w / 2.0 - tw / 2.0 - 12 * scale, 8.0)
	ci.draw_line(Vector2(centre.x - tw / 2.0 - 8 * scale - reach, rule_y), Vector2(centre.x - tw / 2.0 - 8 * scale, rule_y), Color(ink, 0.6), 1.0)
	ci.draw_line(Vector2(centre.x + tw / 2.0 + 8 * scale, rule_y), Vector2(centre.x + tw / 2.0 + 8 * scale + reach, rule_y), Color(ink, 0.6), 1.0)


## Where each centred line sits.
static func line_rects(count: int, top: float, centre_x: float, width: float, spacing: float) -> Array[Rect2]:
	var rects: Array[Rect2] = []
	for i in count:
		rects.append(Rect2(centre_x - width / 2.0, top + i * spacing, width, spacing))
	return rects


## D1's menu lines: centred, the selected one flanked by the spinning sigil.
## `enabled[i]` false greys a line out.
static func draw_lines(ci: CanvasItem, lines: Array, selected: int, rects: Array[Rect2], px: int, enabled: Array = []) -> void:
	var font := UiFont.at(px)
	for i in lines.size():
		var r := rects[i]
		var on := enabled.is_empty() or bool(enabled[i])
		var colour := (accent if i == selected else TEXT) if on else OFF
		var baseline := r.position.y + r.size.y / 2.0 + px * 0.35
		ci.draw_string(font, Vector2(r.position.x, baseline), str(lines[i]), HORIZONTAL_ALIGNMENT_CENTER, r.size.x, px, colour)
		if i == selected and on:
			var w := font.get_string_size(str(lines[i]), HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
			var mid := r.position + r.size / 2.0
			draw_sigil(ci, Vector2(mid.x - w / 2.0 - 22, mid.y), px)
			draw_sigil(ci, Vector2(mid.x + w / 2.0 + 22, mid.y), px)


static func draw_sigil(ci: CanvasItem, centre: Vector2, px: int) -> void:
	var side := clampf(px * 1.2, 12.0, 26.0)
	var t := Art.tex("ui/menu/sigil.png") if textured else null
	if t != null:
		var src := frame_rect("sigil", t, SIGIL_FPS)
		var s := side / maxf(src.size.y, 1.0)
		ci.draw_texture_rect_region(t, Rect2(centre - src.size * s / 2.0, src.size * s), src, sigil_tint)
		return
	# The Sleeper's sign as plain line work: three hooks turning about a point.
	var a0 := Time.get_ticks_msec() / 1000.0 * 1.6
	var r := side * 0.42
	var colour := Color(accent, 0.95)
	for k in 3:
		var a := a0 + k * TAU / 3.0
		var pts := PackedVector2Array()
		for j in 9:
			var f := j / 8.0
			var ang := a + f * 2.4
			pts.append(centre + Vector2(cos(ang), sin(ang)) * r * (0.25 + 0.75 * f))
		ci.draw_polyline(pts, colour, 1.5, true)
	ci.draw_circle(centre, 1.5, colour)


## A framed panel's stand-in (the select_bg art has these frames drawn in).
static func draw_panel(ci: CanvasItem, r: Rect2) -> void:
	var bronze := RULE
	ci.draw_rect(r, Color(0.035, 0.032, 0.03))
	ci.draw_rect(r, bronze, false, 1.0)
	ci.draw_rect(r.grow(-3), Color(0.16, 0.13, 0.1), false, 1.0)
	for c in [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]:
		ci.draw_rect(Rect2(c - Vector2(2, 2), Vector2(4, 4)), bronze)


static func draw_button(ci: CanvasItem, r: Rect2, label: String, hot: bool, on := true) -> void:
	var t := Art.tex("ui/menu/button_hot.png" if hot and on else "ui/menu/button.png") if textured else null
	if t != null:
		ci.draw_texture_rect(t, r, false)
	else:
		ci.draw_rect(r, Color(0.06, 0.055, 0.05))
		ci.draw_rect(r, (accent if hot and on else RULE), false, 1.0)
	ci.draw_string(UiFont.at(13), Vector2(r.position.x, r.position.y + r.size.y / 2.0 + 5), label,
		HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 13, (accent if hot else TEXT) if on else OFF)


## D1's volume bars: a groove with a knob; value 0..1.
static func draw_slider(ci: CanvasItem, r: Rect2, value: float, hot: bool) -> void:
	var groove := Rect2(r.position + Vector2(0, r.size.y / 2.0 - 3), Vector2(r.size.x, 6))
	ci.draw_rect(groove, Color(0.08, 0.07, 0.06))
	ci.draw_rect(groove, Color(0.4, 0.34, 0.26) if not hot else GOLD, false, 1.0)
	var x := r.position.x + clampf(value, 0.0, 1.0) * r.size.x
	ci.draw_rect(Rect2(x - 4, r.position.y, 8, r.size.y), Color(0.55, 0.45, 0.3) if not hot else GOLD)
