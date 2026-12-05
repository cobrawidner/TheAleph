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


## The prop whose glow layer to draw unshaded while lit ({} for none) and
## which frame of it; fixtures with a glow override these.
func glow_prop() -> Dictionary:
	return {}


func glow_frame() -> int:
	return 0


var _glow_layer: Node2D


## The room's light on this fixture. A fixture with a glow layer is shaded
## itself (self_modulate) while the glow, a child, is drawn at full light.
func apply_light(color: Color) -> void:
	var p := Art.glow_of(glow_prop())
	if p.is_empty():
		modulate = color
		if _glow_layer != null:
			_glow_layer.visible = false
		return
	modulate = Color.WHITE
	self_modulate = color
	if _glow_layer == null:
		_glow_layer = GlowLayer.new()
		_glow_layer.fixture = self
		add_child(_glow_layer)
	_glow_layer.visible = true
	_glow_layer.queue_redraw()


class GlowLayer extends Node2D:
	var fixture: Fixture

	func _draw() -> void:
		Art.draw_prop(self, Art.glow_of(fixture.glow_prop()), Vector2.ZERO, fixture.glow_frame())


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
