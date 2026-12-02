class_name FxOnce
extends Node2D
## Plays one effect strip from art/game/fx once where it is put, then goes:
## impacts, blood, sparks, explosions, muzzle flashes, the mend and analyze
## motes. Purely visual; without the art it does nothing.

## Ticks each frame shows (the game ticks at 20 Hz).
const TICKS_PER_FRAME := 2

## Which blood each family bleeds (fx.json "_blood_families").
const BLOOD := {
	"husks": "red", "drill_thralls": "red", "dream_knights": "red", "sleeper_spawn": "red", "lamp_eaters": "red",
	"scuttlers": "ichor", "specimens": "ichor",
	"geometry_wraiths": "void", "outer_hierophants": "void",
	"deep_ones": "brine",
	"security_drones": "oil",
	"cryo_revenants": "pale", "choir_acolytes": "pale", "pale_researchers": "pale",
}

var _fx: Dictionary
var _row := 0
var _tick := 0
var _color := Color.WHITE
var _scale := 1.0


## Plays `id` at world point `at` in `room`. Returns the node, or null without art.
static func play(room: Room, id: String, at: Vector2, row := 0, color := Color.WHITE, scale := 1.0) -> FxOnce:
	var f := Art.fx(id)
	if f.is_empty() or room == null or room.entities == null:
		return null
	var node := FxOnce.new()
	node._fx = f
	node._row = row
	node._color = color
	node._scale = scale
	node.position = at
	node.z_index = 2
	room.entities.add_child(node)
	return node


static func blood_of(monster: Monster) -> String:
	if monster.data.get("blood", "") != "":
		return monster.data["blood"]
	return BLOOD.get(str(monster.data.get("family", "")), "red")


func _physics_process(_delta: float) -> void:
	_tick += 1
	if _tick / TICKS_PER_FRAME >= int(_fx["frames"]):
		queue_free()
	queue_redraw()


func _draw() -> void:
	Art.draw_fx(self, _fx, _tick / TICKS_PER_FRAME, _row, Vector2.ZERO, _color, _scale)
