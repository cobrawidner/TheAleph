class_name WallBlock
extends Node2D
## A wall tile: its tier's wall image (a 64 x 88 block standing on the tile),
## shaded by the room's light. Next to the player and in front of him it
## swaps to the low cut-away image, D1's stand-in for see-through walls.
## Without art it draws a raised placeholder block.

const HEIGHT := 56.0
const ANCHOR := Vector2(32, 72)

## Top, left face, right face. Shared by every wall of a level.
var colors := PackedColorArray([Color(0.47, 0.37, 0.27), Color(0.34, 0.26, 0.19), Color(0.24, 0.18, 0.13)])
var tex: Texture2D
var tex_low: Texture2D
var _low := false


func _draw() -> void:
	if tex != null:
		draw_texture(tex_low if _low and tex_low != null else tex, -ANCHOR)
		return
	var up := Vector2(0, -HEIGHT)
	var n := Vector2(0, -Iso.TILE_H / 2)
	var e := Vector2(Iso.TILE_W / 2, 0)
	var s := Vector2(0, Iso.TILE_H / 2)
	var w := Vector2(-Iso.TILE_W / 2, 0)
	draw_colored_polygon(PackedVector2Array([w, s, s + up, w + up]), colors[1])
	draw_colored_polygon(PackedVector2Array([s, e, e + up, s + up]), colors[2])
	draw_colored_polygon(PackedVector2Array([n + up, e + up, s + up, w + up]), colors[0])


func apply_light(color: Color, see_through: bool) -> void:
	visible = color.v > 0.0
	if tex != null and tex_low != null:
		modulate = Color(color, 1.0)
		if see_through != _low:
			_low = see_through
			queue_redraw()
		return
	modulate = Color(color, 0.35 if see_through else 1.0)
