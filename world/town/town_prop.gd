class_name TownProp
extends Decor
## Set dressing in Kessler's Reach (town.json "props": a map letter per prop
## in world/town/props). Solid, can't be used or selected. A prop bigger than
## one tile stands on its footprint's front corner tile (so it sorts in front
## of what's behind it) and draws at the footprint's centre. An empty id is the
## rest of a footprint or a lift's frame: on the footprint's front edges it
## draws its own vertical strip of the big prop (`band`), so whatever stands
## along a building's side sorts correctly against it, as in Diablo.

var id := ""
## Tiles it covers (x, y); its tile is the front corner.
var footprint := Vector2i.ONE
## A filler's strip of the big prop: { folder, id, origin (the prop's front
## corner, from here), at (its draw point from there), x0, x1, flip }.
var band := {}
## The fixture this filler is part of (big stairs): pointing at it points at that.
var part_of: Fixture

## How far a strip runs when it's the last one on its side.
const FAR := 100000.0


## Where the footprint's centre is, from the front corner tile's position.
func centre_offset() -> Vector2:
	return (Iso.to_world(Vector2i.ZERO) - Iso.to_world(footprint - Vector2i.ONE)) / 2.0


var _tick := 0


## Animated props (the fire barrel) step their frames at the props.json fps.
func _physics_process(_delta: float) -> void:
	if id == "" or not visible:
		return
	_tick += 1
	var p := Art.prop("world/town/props", id)
	if not p.is_empty() and int(p["frames"]) > 1 and _tick % 3 == 0:
		queue_redraw()


func _frame() -> int:
	var doc: Variant = Art.json("world/town/props/props.json")
	var fps := 8.0
	if doc is Dictionary and doc.has(id):
		fps = float(doc[id].get("fps", 8))
	return int(Time.get_ticks_msec() / 1000.0 * fps) + absi(hash(tile)) % 3


func is_solid() -> bool:
	return true


## The front corner's own strip of a footprint (the whole prop for one tile).
func corner_band() -> Vector2:
	return Vector2(-FAR if footprint.x <= 1 else -Iso.TILE_W / 2.0, FAR if footprint.y <= 1 else Iso.TILE_W / 2.0)


## Hands each filler on the footprint's front edges its strip of the art drawn
## at `at` from the front corner `corner` (TownProps and lifts both use this).
static func slice(room: Room, corner: Vector2i, size: Vector2i, folder: String, art_id: String, at: Vector2, flip := false) -> void:
	var half := Iso.TILE_W / 2.0
	for k in range(1, size.x):
		var f := room.fixture_at(corner + Vector2i(-k, 0))
		if f is TownProp and f.id == "":
			f.band = { "folder": folder, "id": art_id, "origin": -Iso.to_world(Vector2i(-k, 0)), "at": at,
				"x0": -FAR if k == size.x - 1 else -half * (k + 1), "x1": -half * k, "flip": flip }
			f.queue_redraw()
	for k in range(1, size.y):
		var f := room.fixture_at(corner + Vector2i(0, -k))
		if f is TownProp and f.id == "":
			f.band = { "folder": folder, "id": art_id, "origin": -Iso.to_world(Vector2i(0, -k)), "at": at,
				"x0": half * k, "x1": FAR if k == size.y - 1 else half * (k + 1), "flip": flip }
			f.queue_redraw()


func _draw() -> void:
	if id == "":
		if not band.is_empty():
			Art.draw_prop_band(self, Art.prop(band["folder"], band["id"]), band["origin"], band["at"], 0,
				band["x0"], band["x1"], band["flip"])
		return
	var cb := corner_band()
	if Art.draw_prop_band(self, Art.prop("world/town/props", id), Vector2.ZERO, centre_offset(), _frame(), cb.x, cb.y):
		return
	# Until the art exists: a dark slab the size of the footprint.
	var c := centre_offset()
	var poly := PackedVector2Array()
	for corner in Iso.diamond(Vector2.ZERO):
		poly.append(c + (corner - Vector2.ZERO) * Vector2(footprint.x + footprint.y, footprint.x + footprint.y) / 2.0)
	draw_colored_polygon(poly, Color(0.18, 0.17, 0.16))
	draw_rect(Rect2(c + Vector2(-12, -28), Vector2(24, 28)), Color(0.3, 0.28, 0.25))
