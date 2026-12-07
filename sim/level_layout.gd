class_name LevelLayout
extends RefCounted
## The tile map a level generator produces: what each tile is, where the
## rooms and stairs are. Rooms and population build on top of it.

## FLUID: the Antechamber's glowing rivers. Can't be walked; doesn't block sight or shots.
## ARCH: a permanent open passage through a wall (D1 Cathedral arches), where a
## corridor meets a room without a door. Walkable, never shut.
enum Tile { VOID, FLOOR, WALL, DOOR, FLUID, ARCH }

var size: Vector2i
var tiles: PackedByteArray
## Rooms in tile coordinates.
var rooms: Array[Rect2i] = []
var stairs_up: Vector2i
var stairs_down: Vector2i
## Which back wall the up stairs climb into: (0, -1) the up-right wall, (-1, 0)
## the up-left one (the art is mirrored), ZERO when no room had a free wall run
## (they stand in the open, one tile). Their footprint is 2 x 2 with stairs_up
## its front corner, its back row against that wall.
var stairs_up_wall := Vector2i.ZERO
## The down stairs' footprint, stairs_down its front corner: 2 x 2 (the art
## mirrored when stairs_down_flip), or ONE.
var stairs_down_size := Vector2i.ONE
var stairs_down_flip := false
## Set dressing the generator wants placed: [{ kind, tile }] (the galleries' tablets).
var decor: Array[Dictionary] = []


func _init(new_size: Vector2i = Vector2i.ZERO) -> void:
	size = new_size
	tiles.resize(size.x * size.y)


func in_bounds(t: Vector2i) -> bool:
	return t.x >= 0 and t.y >= 0 and t.x < size.x and t.y < size.y


func get_tile(t: Vector2i) -> int:
	return tiles[t.y * size.x + t.x] if in_bounds(t) else Tile.VOID


func set_tile(t: Vector2i, value: int) -> void:
	if in_bounds(t):
		tiles[t.y * size.x + t.x] = value


func is_walkable(t: Vector2i) -> bool:
	var v := get_tile(t)
	return v == Tile.FLOOR or v == Tile.DOOR or v == Tile.ARCH


func floor_tiles() -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	for y in size.y:
		for x in size.x:
			if tiles[y * size.x + x] == Tile.FLOOR:
				result.append(Vector2i(x, y))
	return result


## Walkable tiles reachable from `start` (doors count as open), with distances.
func reachable_from(start: Vector2i) -> Dictionary:
	var dist := { start: 0 }
	var queue: Array[Vector2i] = [start]
	var head := 0
	while head < queue.size():
		var t := queue[head]
		head += 1
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = t + d
			if not dist.has(n) and is_walkable(n):
				dist[n] = dist[t] + 1
				queue.append(n)
	return dist
