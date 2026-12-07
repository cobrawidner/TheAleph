class_name Stairs
extends Fixture
## Way between levels. Walking onto it uses it. A sealed exit only shows a message.

enum Kind { UP, DOWN, SEALED }

var kind := Kind.DOWN
var label := ""
## A transit lift in town: the dungeon level it goes to (GDD), or -1 for plain stairs.
var target_dlvl := -1
## What a sealed exit says when tried ("" = its tier's sealed message).
var sealed_message := ""
## Big stairs (Room._big_stairs): the tier's stairs art, the footprint (this
## tile is its front corner) and whether the art is mirrored.
var art_folder := ""
var art_id := ""
var footprint := Vector2i.ONE
var flip := false


## Where the art's anchor goes, from this tile: the footprint's centre (in the
## mirrored frame when flipped).
func art_at() -> Vector2:
	var c := (Iso.to_world(Vector2i.ZERO) - Iso.to_world(footprint - Vector2i.ONE)) / 2.0
	return Vector2(-c.x, c.y) if flip else c


func display_name() -> String:
	return label


func used_from_tile() -> bool:
	return true


func _draw() -> void:
	# In town the transit lift is its cage; the shaft lift down to the Workings
	# is the shaft head (a hole in the floor until it has its own art).
	if room != null and room.is_town:
		# This tile draws its frame's front-corner strip; the frame's fillers
		# draw the rest (TownProp.slice, from Room.build_town). The transit
		# cage's open side faces down-left, into the town.
		var half := Iso.TILE_W / 2.0
		if target_dlvl >= 0 and Art.draw_prop_band(self, Art.prop("world/town/props", "transit_lift"), Vector2.ZERO, Vector2.ZERO, 0, -half, half):
			return
		# The headframe is 3 x 3 and this is its front corner tile: drawn at its centre.
		if target_dlvl < 0 and Art.draw_prop_band(self, Art.prop("world/town/props", "shaft_head"), Vector2.ZERO, Iso.to_world(Vector2i(-1, -1)), 0, -half, half):
			return
	if art_folder != "":
		var half := Iso.TILE_W / 2.0
		var lo := -TownProp.FAR if footprint.x <= 1 else -half
		var hi := TownProp.FAR if footprint.y <= 1 else half
		if Art.draw_prop_band(self, Art.prop(art_folder, art_id), Vector2.ZERO, art_at(), 0, lo, hi, flip):
			return
	if kind == Kind.DOWN and room != null:
		var t := Art.tex("world/workings/stairs_down_g00.png")
		if t != null:
			draw_texture(t, -Vector2(32, 16))
			return
	var steps := 4
	for i in steps:
		var t := float(i) / steps
		var shade := 0.55 - t * 0.4 if kind != Kind.UP else 0.25 + t * 0.4
		var size := 1.0 - t * 0.6
		var diamond := Iso.diamond(Vector2(0, (t - 0.3) * 8.0 if kind != Kind.UP else -t * 10.0))
		for j in diamond.size():
			diamond[j] *= Vector2(size, size)
		draw_colored_polygon(diamond, Color(shade, shade * 0.9, shade * 0.8))
	if kind == Kind.SEALED:
		var up := Vector2(0, -44)
		draw_rect(Rect2(Vector2(-22, -44), Vector2(44, 44)), Color(0.32, 0.34, 0.36))
		draw_rect(Rect2(Vector2(-22, -44), Vector2(44, 44)), Color(0.15, 0.15, 0.16), false, 2.0)
		draw_string(ThemeDB.fallback_font, up + Vector2(-20, 20), "HALCYON", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.75, 0.8, 0.82))
