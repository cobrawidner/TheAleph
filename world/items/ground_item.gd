class_name GroundItem
extends Node2D
## An item lying on a dungeon tile. Hidden when its tile is unlit, like actors.
## Pointed at (or its Alt label pointed at), it shows a yellow outline.

const OUTLINE_COLOR := Color(1.0, 0.85, 0.25)

static var _silhouette: Shader

var item: Item
var tile: Vector2i
var _outline: Node2D


func _ready() -> void:
	_outline = Node2D.new()
	_outline.show_behind_parent = true
	_outline.visible = false
	var mat := ShaderMaterial.new()
	mat.shader = silhouette_shader()
	mat.set_shader_parameter("color", OUTLINE_COLOR)
	_outline.material = mat
	_outline.draw.connect(_draw_outline)
	add_child(_outline)


## A flat-colour silhouette of whatever is drawn (the outline is four of them, 1 px apart).
static func silhouette_shader() -> Shader:
	if _silhouette == null:
		_silhouette = Shader.new()
		_silhouette.code = "shader_type canvas_item;\nuniform vec4 color : source_color;\nvoid fragment() {\n\tCOLOR = vec4(color.rgb, texture(TEXTURE, UV).a * color.a);\n}\n"
	return _silhouette


func set_highlight(on: bool) -> void:
	if _outline != null and _outline.visible != on:
		_outline.visible = on
		_outline.queue_redraw()


func _prop() -> Dictionary:
	return Art.prop("world/ground_items", ItemIcons.icon_name(item))


func _draw_outline() -> void:
	var p := _prop()
	for d in [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1)]:
		if not Art.draw_prop(_outline, p, d):
			_outline.draw_set_transform(d)
			ItemIcons.draw(_outline, item, Rect2(-11, -20, 22, 22))
			_outline.draw_set_transform(Vector2.ZERO)


func _draw() -> void:
	# The item lying flat (art/game/world/ground_items, made from its inventory icon),
	# on a soft contact shadow so it sits on the floor instead of hovering over it
	# (gold piles are bright and small, and read as floating without one).
	var p := _prop()
	if not p.is_empty():
		var w: float = p["size"].x * 0.38
		var h: float = p["size"].y
		_draw_shadow(Vector2(0, h * 0.18 + 1), w)
		Art.draw_prop(self, p)
		return
	_draw_shadow(Vector2(0, 2), 10.0)
	ItemIcons.draw(self, item, Rect2(-11, -20, 22, 22))


func _draw_shadow(at: Vector2, radius: float) -> void:
	draw_set_transform(at, 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, radius, Color(0, 0, 0, 0.3))
	draw_circle(Vector2.ZERO, radius * 0.7, Color(0, 0, 0, 0.3))
	draw_set_transform(Vector2.ZERO)
