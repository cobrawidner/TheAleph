class_name Fixture
extends Node2D
## Something fixed to a tile that the player can use: doors, stairs, containers.
## The room asks it whether it blocks movement and light.

var tile: Vector2i
var room: Room
## D1 _oTrapFlag: opening this springs a trap (a wall launcher wired to it, or
## for a trapped chest, `trap_kind` fired from the chest itself).
var trapped := false
var trap_kind := ""


func display_name() -> String:
	return ""


## D1 GetObjectStr: "Trapped ..." for a hero with trap sense (the Scout).
func trap_label(name: String) -> String:
	if trapped and room != null and room.player != null and Traps.senses_traps(room.player.stats):
		return "Trapped " + name
	return name


func shows_trapped() -> bool:
	return trap_label("") != ""


func is_solid() -> bool:
	return false


func blocks_light() -> bool:
	return false


## True if the player uses it by stepping onto its tile rather than from next to it.
func used_from_tile() -> bool:
	return false


func interact(_player: Player) -> void:
	pass
