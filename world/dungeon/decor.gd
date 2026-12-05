class_name Decor
extends Fixture
## Set dressing on a quest set piece: the rows of dead in the Quartermaster's
## storeroom. Can't be used or selected; doesn't block.

var kind := "corpse"
## kind "prop": any prop, "folder:id" under art/game/world (a lair's dressing).
var prop_ref := ""
var solid := false
## A level lamp: lit gives light; a dead one is drawn this dark (until it has dead art).
var lit := true
var dead_shade := 1.0


## Each kind's prop images (folder, ids); one is picked by where it lies.
const PROPS := {
	"corpse": ["world/workings/decor", ["corpse_1", "corpse_2", "corpse_3", "corpse_4"]],
	"tablet": ["world/caves/props", ["tablet_carved", "tablet_spiral"]],
	"swallowed": ["world/flesh/props", ["crate_sunk", "rover_sunk", "cryo_pod_sunk", "suit_sunk"]],
	"camp": ["world/workings/decor", ["ration_crates"]],
	"archive_lamp": ["world/workings/decor", ["lamp_post"]],
}


## A lit prop's emissive layer; a dead lamp has none.
func glow_prop() -> Dictionary:
	if not lit:
		return {}
	if prop_ref != "":
		var parts := prop_ref.split(":")
		return Art.prop("world/" + parts[0], parts[1])
	if PROPS.has(kind):
		var ids: Array = PROPS[kind][1]
		return Art.prop(PROPS[kind][0], ids[absi(hash(tile)) % ids.size()])
	return {}


func glow_frame() -> int:
	return _prop_frame() if _anim == 1 else 0


## An archive's lamps stand in the way, like D1's book candles; so do a lair's solid props.
func is_solid() -> bool:
	return kind == "archive_lamp" or solid


## Animated props (a theme room's burn barrel) step at their props.json fps.
var _anim := -1
var _anim_tick := 0


func _physics_process(_delta: float) -> void:
	if _anim == 0:
		set_physics_process(false)
		return
	if prop_ref == "":
		return
	if _anim < 0:
		var parts := prop_ref.split(":")
		_anim = 1 if int(Art.prop("world/" + parts[0], parts[1]).get("frames", 1)) > 1 else 0
		return
	_anim_tick += 1
	if _anim_tick % 3 == 0:
		queue_redraw()
		if _glow_layer != null and _glow_layer.visible:
			_glow_layer.queue_redraw()


func _prop_frame() -> int:
	var parts := prop_ref.split(":")
	var doc: Variant = Art.json("world/" + parts[0] + "/props.json")
	var fps := 8.0
	if doc is Dictionary and doc.has(parts[1]):
		fps = float(doc[parts[1]].get("fps", 8))
	return int(Time.get_ticks_msec() / 1000.0 * fps) + absi(hash(tile)) % 3


func _draw() -> void:
	if prop_ref != "":
		var parts := prop_ref.split(":")
		var shade := Color(dead_shade, dead_shade, dead_shade)
		if Art.draw_prop(self, Art.prop("world/" + parts[0], parts[1]), Vector2.ZERO, _prop_frame() if _anim == 1 else 0, shade):
			return
		draw_rect(Rect2(-8, -16, 16, 16), Color(0.35, 0.3, 0.28))
		return
	if PROPS.has(kind):
		var ids: Array = PROPS[kind][1]
		if Art.draw_prop(self, Art.prop(PROPS[kind][0], ids[absi(hash(tile)) % ids.size()])):
			return
	match kind:
		"corpse":
			draw_set_transform(Vector2(0, -2), 0.3, Vector2(1.0, 0.45))
			draw_circle(Vector2.ZERO, 13.0, Color(0.25, 0.08, 0.06, 0.85))
			draw_set_transform(Vector2.ZERO)
			draw_rect(Rect2(-12, -6, 22, 7), Color(0.32, 0.3, 0.26))
			draw_circle(Vector2(12, -3), 4.0, Color(0.42, 0.36, 0.3))
		"tablet":
			# An inscribed tablet leaned against a gallery pillar (GDD: galleries lined with tablets).
			draw_colored_polygon(PackedVector2Array([Vector2(-7, 0), Vector2(7, 0), Vector2(6, -22), Vector2(-6, -24)]), Color(0.22, 0.2, 0.24))
			for i in 4:
				draw_line(Vector2(-4, -20 + i * 5), Vector2(4, -19 + i * 5), Color(0.45, 0.4, 0.5), 1.0)
		"kneeling":
			# A Choir Acolyte's empty robe, kneeling and facing down.
			draw_set_transform(Vector2(0, -6), 0.0, Vector2(1.0, 0.6))
			draw_circle(Vector2.ZERO, 9.0, Color(0.3, 0.26, 0.3))
			draw_set_transform(Vector2.ZERO)
			draw_circle(Vector2(0, -12), 4.0, Color(0.35, 0.3, 0.34))
		"swallowed":
			# Halcyon equipment half-sunk in tissue: a crate's corner and a wheel.
			draw_set_transform(Vector2(0, -2), 0.0, Vector2(1.0, 0.5))
			draw_circle(Vector2.ZERO, 16.0, Color(0.42, 0.14, 0.18, 0.9))
			draw_set_transform(Vector2.ZERO)
			draw_colored_polygon(PackedVector2Array([Vector2(-12, -2), Vector2(2, -2), Vector2(4, -16), Vector2(-10, -14)]), Color(0.55, 0.58, 0.6))
			draw_line(Vector2(-12, -2), Vector2(-10, -14), Color(0.85, 0.7, 0.2), 2.0)
			draw_arc(Vector2(9, -5), 6.0, PI, TAU, 10, Color(0.15, 0.15, 0.16), 3.0)
		"camp":
			# An abandoned Halcyon survey camp: a crate, a lamp, a plate.
			draw_rect(Rect2(-10, -10, 14, 10), Color(0.5, 0.45, 0.32))
			draw_circle(Vector2(8, -4), 3.0, Color(0.85, 0.75, 0.4))
			draw_set_transform(Vector2(-2, 2), 0.0, Vector2(1.0, 0.5))
			draw_circle(Vector2.ZERO, 4.0, Color(0.75, 0.75, 0.72))
			draw_set_transform(Vector2.ZERO)
