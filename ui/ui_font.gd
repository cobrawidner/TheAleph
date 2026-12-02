class_name UiFont
extends RefCounted
## The interface lettering: Alegreya SC (art/fonts, SIL Open Font License),
## drawn natively at the interface's 640x480 like the old default font: soft
## grey-antialiased edges, then doubled with the rest of the
## frame, so the letters share the art's pixel size. Regular up to 13 px, bold
## from 14 (titles and names). Without the font files it falls back to Godot's
## default font. (tools/font_bake.gd + bake_font.py can still make hard-edged
## bitmap versions; the game doesn't use them.)

const REGULAR := "res://art/fonts/AlegreyaSC-Regular.ttf"
const BOLD := "res://art/fonts/AlegreyaSC-Bold.ttf"
const BOLD_FROM := 14

static var _fonts := {}


static func at(size: int) -> Font:
	var path := BOLD if size >= BOLD_FROM else REGULAR
	if not _fonts.has(path):
		var font: Font = ThemeDB.fallback_font
		if Art.enabled and ResourceLoader.exists(path):
			var f: FontFile = load(path)
			f.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
			f.hinting = TextServer.HINTING_LIGHT
			# Glyphs may sit between pixels as the default font's do; rounding each
			# one to a whole pixel breaks the spacing ("bleedi ng").
			f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_AUTO
			f.oversampling = 1.0
			font = f
		_fonts[path] = font
	return _fonts[path]
