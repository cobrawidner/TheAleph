class_name Iso
extends RefCounted
## 2:1 isometric projection. One walkable tile is a 64 x 32 diamond, as in D1.

const TILE_W := 64
const TILE_H := 32

const DIRECTIONS: Array[Vector2i] = [
	Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0),
	Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, -1), Vector2i(1, 0),
]


static func to_world(tile: Vector2i) -> Vector2:
	return Vector2((tile.x - tile.y) * TILE_W / 2, (tile.x + tile.y) * TILE_H / 2)


static func to_tile(point: Vector2) -> Vector2i:
	var fx := point.x / (TILE_W / 2.0)
	var fy := point.y / (TILE_H / 2.0)
	return Vector2i(roundi((fy + fx) / 2.0), roundi((fy - fx) / 2.0))


static func diamond(center: Vector2) -> PackedVector2Array:
	return PackedVector2Array([
		center + Vector2(0, -TILE_H / 2), center + Vector2(TILE_W / 2, 0),
		center + Vector2(0, TILE_H / 2), center + Vector2(-TILE_W / 2, 0),
	])


static func is_adjacent(a: Vector2i, b: Vector2i) -> bool:
	var d := (a - b).abs()
	return maxi(d.x, d.y) == 1


## One of the 8 directions pointing from one tile toward another.
static func step_toward(from: Vector2i, to: Vector2i) -> Vector2i:
	var d := to - from
	var step := Vector2i(signi(d.x), signi(d.y))
	return step if step != Vector2i.ZERO else Vector2i(1, 1)


## Tiles on the line between two tiles, excluding both ends (Bresenham).
static func line_between(a: Vector2i, b: Vector2i) -> Array[Vector2i]:
	var points: Array[Vector2i] = []
	var d := (b - a).abs()
	var s := Vector2i(1 if a.x < b.x else -1, 1 if a.y < b.y else -1)
	var err := d.x - d.y
	var p := a
	while p != b:
		var e2 := 2 * err
		if e2 > -d.y:
			err -= d.y
			p.x += s.x
		if e2 < d.x:
			err += d.x
			p.y += s.y
		if p != b:
			points.append(p)
	return points
