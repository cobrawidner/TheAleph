class_name Art
extends RefCounted
## Loads the game's art from res://art/game (copied there from the art
## workspace by tools/copy_art.py) and draws sprite-sheet frames. Everything
## is cached; anything missing returns null or {} so the caller can fall back
## to its placeholder drawing.
##
## Actor sheets: art/game/actors/<id>/<id>.json gives the frame size, the
## anchor (the point that stands on the tile centre) and each animation's file
## and frame count; a sheet has one row per direction in D1 order (S, SW, W,
## NW, N, NE, E, SE: the same order as Iso.DIRECTIONS) and one column per frame.

const ROOT := "res://art/game/"
## ALEPH_ART_ROOT=res://art/game_c1/ (say) reads art from there first, falling
## back to ROOT for anything it lacks: to look at a reworked copy of the art
## (the C1 palette preview) without touching the real one.
static var alt_root := OS.get_environment("ALEPH_ART_ROOT")

static var _tex := {}
static var _json := {}
static var _sprites := {}


## ALEPH_NO_ART=1 in the environment draws every placeholder instead (to compare).
static var enabled := not (OS.has_environment("ALEPH_NO_ART") or OS.has_environment("SUBSTRATA_NO_ART"))


static func tex(path: String) -> Texture2D:
	if _tex.has(path):
		return _tex[path]
	var full := ROOT + path
	if alt_root != "" and ResourceLoader.exists(alt_root + path):
		full = alt_root + path
	var t: Texture2D = load(full) if enabled and ResourceLoader.exists(full) else null
	_tex[path] = t
	return t


static func json(path: String) -> Variant:
	if _json.has(path):
		return _json[path]
	var full := ROOT + path
	var doc: Variant = null
	if enabled and FileAccess.file_exists(full):
		doc = JSON.parse_string(FileAccess.get_file_as_string(full))
	_json[path] = doc
	return doc


## An actor's sprite set: { frame: Vector2, anchor: Vector2, recolour_of: String,
## anims: { name: { tex, frames } } }, or {} if it has no art.
static func sprite(id: String) -> Dictionary:
	if _sprites.has(id):
		return _sprites[id]
	var result := {}
	var doc: Variant = json("actors/%s/%s.json" % [id, id])
	if doc is Dictionary:
		var anims := {}
		for anim: String in doc["anims"]:
			var t := tex("actors/%s/%s" % [id, doc["anims"][anim]["file"]])
			if t != null:
				anims[anim] = { "tex": t, "frames": int(doc["anims"][anim]["frames"]) }
		if not anims.is_empty():
			result = {
				"frame": Vector2(doc["frame"][0], doc["frame"][1]),
				"anchor": Vector2(doc["anchor"][0], doc["anchor"][1]),
				"recolour_of": str(doc.get("recolour_of", "")),
				"anims": anims,
				"gear": _gear_textures(id, doc.get("gear", {})),
				"looks": doc.get("looks", {}),
			}
	_sprites[id] = result
	return result


## The hero's held gear and helmets (puppet.py render_gear): { family: { anim: tex } }, each drawn
## over the body on the same frame.
static func _gear_textures(id: String, files: Dictionary) -> Dictionary:
	var gear := {}
	for family: String in files:
		for anim: String in files[family]:
			var t := tex("actors/%s/%s" % [id, files[family][anim]])
			if t != null:
				if not gear.has(family):
					gear[family] = {}
				gear[family][anim] = t
	return gear


## An actor's sprite set in one of its armour looks (data/armor_looks.json): the same set with
## that look's body sheets and gear layers. A look it has no art for gives the plain set.
static func sprite_look(id: String, look: String) -> Dictionary:
	var plain := sprite(id)
	if look == "" or plain.is_empty() or not plain["looks"].has(look):
		return plain
	var key := id + ":" + look
	if _sprites.has(key):
		return _sprites[key]
	var doc: Dictionary = plain["looks"][look]
	var anims := {}
	for anim: String in doc["anims"]:
		var t := tex("actors/%s/%s" % [id, doc["anims"][anim]["file"]])
		if t != null:
			anims[anim] = { "tex": t, "frames": int(doc["anims"][anim]["frames"]) }
	var result := plain
	if not anims.is_empty():
		result = plain.duplicate()
		result["anims"] = anims
		result["gear"] = _gear_textures(id, doc.get("gear", {}))
	_sprites[key] = result
	return result


## The sheet row for a facing (D1 direction order).
static func dir_row(facing: Vector2i) -> int:
	var i := Iso.DIRECTIONS.find(Vector2i(signi(facing.x), signi(facing.y)))
	return maxi(i, 0)


## Row in a 16-direction effect strip (from S, clockwise on screen) for a screen-space heading.
static func dir16(v: Vector2) -> int:
	if v == Vector2.ZERO:
		return 0
	return posmod(roundi(atan2(-v.x, v.y) / (TAU / 16.0)), 16)


## Draws one frame of an actor animation with its anchor at `at`. Returns false
## if the set has no such animation.
## `gear`: held-gear families drawn over the body on the same frame (Art.sprite "gear").
static func draw_frame(ci: CanvasItem, set: Dictionary, anim: String, row: int, frame: int,
		at := Vector2.ZERO, scale := 1.0, color := Color.WHITE, gear: Array = []) -> bool:
	if set.is_empty() or not set["anims"].has(anim):
		return false
	var a: Dictionary = set["anims"][anim]
	var size: Vector2 = set["frame"]
	var t: Texture2D = a["tex"]
	row = mini(row, int(t.get_height() / size.y) - 1)
	frame = clampi(frame, 0, int(a["frames"]) - 1)
	var dest := Rect2(at - set["anchor"] * scale, size * scale)
	var src := Rect2(Vector2(frame * size.x, row * size.y), size)
	ci.draw_texture_rect_region(t, dest, src, color)
	for family in gear:
		var layer: Texture2D = set.get("gear", {}).get(family, {}).get(anim)
		if layer != null:
			ci.draw_texture_rect_region(layer, dest, src, color)
	return true


## Draws a single image with its anchor at `at`.
static func draw_image(ci: CanvasItem, t: Texture2D, anchor: Vector2, at := Vector2.ZERO, color := Color.WHITE) -> void:
	if t != null:
		ci.draw_texture(t, at - anchor, color)


## A prop from a folder's props.json: { tex, anchor, frames, size } or {}.
static func prop(folder: String, id: String) -> Dictionary:
	var key := folder + "#" + id
	if _json.has(key):
		return _json[key]
	var result := {}
	var doc: Variant = json(folder + "/props.json")
	if not doc is Dictionary:
		# Some folders name their sheet index after the folder (ground_items/ground_items.json).
		doc = json(folder + "/" + folder.get_file() + ".json")
	if doc is Dictionary and doc.has(id):
		var t := tex(folder + "/" + str(doc[id]["file"]))
		if t != null:
			result = { "tex": t, "anchor": Vector2(doc[id]["anchor"][0], doc[id]["anchor"][1]),
				"frames": int(doc[id].get("frames", 1)),
				"size": Vector2(doc[id]["size"][0], doc[id]["size"][1]) }
			# An emissive layer (art director review 2-1): X_glow.png beside X.png,
			# the same size, only the bulb / flame / screen / fluid.
			var g := tex(folder + "/" + str(doc[id]["file"]).get_basename() + "_glow.png")
			if g != null:
				result["glow"] = g
	_json[key] = result
	return result


static func draw_prop(ci: CanvasItem, p: Dictionary, at := Vector2.ZERO, frame := 0, color := Color.WHITE) -> bool:
	if p.is_empty():
		return false
	if int(p["frames"]) <= 1:
		ci.draw_texture(p["tex"], at - p["anchor"], color)
	else:
		var size: Vector2 = p["size"]
		ci.draw_texture_rect_region(p["tex"], Rect2(at - p["anchor"], size),
			Rect2(Vector2(posmod(frame, int(p["frames"])) * size.x, 0), size), color)
	return true


## The prop's glow layer as a prop of its own (same anchor and frames), or {}.
static func glow_of(p: Dictionary) -> Dictionary:
	if not p.has("glow"):
		return {}
	var g := p.duplicate()
	g["tex"] = p["glow"]
	return g


## Draws only the screen columns x0..x1 of a prop (both relative to `origin`,
## the tile the prop stands on), so a building can be drawn as vertical strips
## that each sort at their own tile, as Diablo draws big objects. `at` is the
## art's draw point from `origin`; `flip` mirrors the art about `origin`.
static func draw_prop_band(ci: CanvasItem, p: Dictionary, origin: Vector2, at: Vector2, frame: int,
		x0: float, x1: float, flip := false, color := Color.WHITE) -> bool:
	if p.is_empty():
		return false
	var tex: Texture2D = p["tex"]
	var size: Vector2 = p["size"] if int(p["frames"]) > 1 else tex.get_size()
	var anchor: Vector2 = p["anchor"]
	var left := at.x - anchor.x
	var lo := -x1 if flip else x0
	var hi := -x0 if flip else x1
	var a := maxf(lo, left)
	var b := minf(hi, left + size.x)
	if b > a:
		ci.draw_set_transform(origin, 0.0, Vector2(-1 if flip else 1, 1))
		ci.draw_texture_rect_region(tex, Rect2(a, at.y - anchor.y, b - a, size.y),
			Rect2(posmod(frame, int(p["frames"])) * size.x + a - left, 0, b - a, size.y), color)
		ci.draw_set_transform(Vector2.ZERO)
	return true


## Draws an interface panel's background (art/game/ui/<name>.png) stretched to
## `size`; false without the art (the caller draws its placeholder box).
static func draw_panel(ci: CanvasItem, name: String, size: Vector2) -> bool:
	var t := tex("ui/%s.png" % name)
	if t == null:
		return false
	ci.draw_texture_rect(t, Rect2(Vector2.ZERO, size), false)
	return true


## An effect from fx/fx.json: { tex, frame, frames, dirs, anchor, loop } or {}.
static func fx(id: String) -> Dictionary:
	var key := "fx#" + id
	if _json.has(key):
		return _json[key]
	var result := {}
	var doc: Variant = json("fx/fx.json")
	if doc is Dictionary and doc.has(id) and doc[id].has("file"):
		var t := tex("fx/" + str(doc[id]["file"]))
		if t != null:
			var d: Dictionary = doc[id]
			result = { "tex": t, "frame": Vector2(d["frame"][0], d["frame"][1]), "frames": int(d.get("frames", 1)),
				"dirs": int(d.get("dirs", 1)), "anchor": Vector2(d["anchor"][0], d["anchor"][1]),
				"loop": bool(d.get("loop", false)), "variants": int(d.get("variants", 1)) }
	_json[key] = result
	return result


static func draw_fx(ci: CanvasItem, f: Dictionary, frame: int, row := 0, at := Vector2.ZERO,
		color := Color.WHITE, scale := 1.0) -> bool:
	if f.is_empty():
		return false
	var size: Vector2 = f["frame"]
	var frames: int = f["frames"]
	frame = posmod(frame, frames) if f["loop"] else clampi(frame, 0, frames - 1)
	var t: Texture2D = f["tex"]
	row = clampi(row, 0, int(t.get_height() / size.y) - 1)
	ci.draw_texture_rect_region(t, Rect2(at - f["anchor"] * scale, size * scale),
		Rect2(Vector2(frame * size.x, row * size.y), size), color)
	return true
