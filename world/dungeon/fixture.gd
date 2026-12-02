class_name Fixture
extends Node2D
## Something fixed to a tile that the player can use: doors, stairs, containers.
## The room asks it whether it blocks movement and light.

var tile: Vector2i
var room: Room


func display_name() -> String:
	return ""


func is_solid() -> bool:
	return false


func blocks_light() -> bool:
	return false


## True if the player uses it by stepping onto its tile rather than from next to it.
func used_from_tile() -> bool:
	return false


func interact(_player: Player) -> void:
	pass
