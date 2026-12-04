extends Node2D
## Place the marine's shield and weapon by hand. Shows each view's body
## without them, in the poses the puppet tool blends between (shield: rest,
## block; weapon: rest, top of the wind-up, end of the strike), with the
## forearm the piece belongs to drawn in cyan. Saves where you put each one,
## relative to its forearm, so the puppet tool (art/concepts/tools/puppet.py)
## places it the same way in every frame.
##
## Make its data:  python art/concepts/tools/puppet.py art/concepts/classes/marine_puppet.json --shield-editor ../out/shield_editor
## Run:            Godot --path . res://tests/shield_editor.tscn
## Another class:  export to its own folder, then run with  -- --data res://art/concepts/out/scout_editor/
##                  (a class with no shield edits only its weapon)

const DATA := "res://art/concepts/out/shield_editor/"
const VIEWS := ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
const POSES := { "shield": ["rest", "block"], "weapon": ["rest", "windup", "strike"] }
const ZOOM := 6.0
const ORIGIN := Vector2(30, 40)
const PREVIEW := Vector2(450, 40)

var meta: Dictionary
var rel := { "shield": {}, "weapon": {} }    # tool -> view -> pose -> placement relative to its forearm
var bodies := {}
var tex := {}                                # "shield" / "weapon" -> texture
var pivot := { "shield": Vector2(0.5, 0.5), "weapon": Vector2(0.5, 0.0) }
var tool := "shield"
var tools: Array = ["shield", "weapon"]   # just ["weapon"] for a class without a shield
var view := "W"
var pose := "rest"
var dragging := false
var turning := false
var drag_from := Vector2.ZERO
var show_arm := true
var status := ""


func _ready() -> void:
	get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var args := OS.get_cmdline_user_args()
	var data := DATA
	if "--data" in args and args.find("--data") + 1 < args.size():
		data = args[args.find("--data") + 1]
	var dir := ProjectSettings.globalize_path(data)
	meta = JSON.parse_string(FileAccess.get_file_as_string(dir + "editor.json"))
	if meta.get("save_to") == null or not meta["views"]["S"]["rest"].has("shield"):
		tools = ["weapon"]
		tool = "weapon"
	else:
		tex["shield"] = _tex(dir + "shield.png")
	tex["weapon"] = _tex(dir + "item.png")
	pivot["weapon"].y = float(meta.get("item_grip", 0.0))
	for v in VIEWS:
		bodies[v] = {}
		for p in meta["views"][v]:
			bodies[v][p] = _tex(dir + meta["views"][v][p]["body"])
		for t in tools:
			rel[t][v] = {}
			for p in POSES[t]:
				rel[t][v][p] = _fill(meta["views"][v][p][t])
	if "--shot" in OS.get_cmdline_user_args():      # for checking the layout: save a picture and quit
		view = OS.get_cmdline_user_args()[-1] if OS.get_cmdline_user_args().size() > 1 else view
		await get_tree().process_frame
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_user_data_dir() + "/shield_editor_shot.png")
		get_tree().quit()
	status = "Loaded %s. Saves to %s" % [str(meta["name"]), ", ".join(tools.map(func(t: String) -> String:
		return str(meta["save_to"] if t == "shield" else meta["weapon_save_to"]).get_file()))]


func _tex(path: String) -> Texture2D:
	return ImageTexture.create_from_image(Image.load_from_file(path))


func _fill(q: Dictionary) -> Dictionary:
	var out := q.duplicate()
	for k in ["yaw", "pitch"]:
		out[k] = float(out.get(k, 0.0))
	for k in ["flip", "behind"]:
		out[k] = bool(out.get(k, false))
	return out


## The forearm a piece belongs to in a pose: [elbow, wrist] in frame px.
func _arm(t: String, p: String) -> Array:
	var a: Array = meta["views"][view][p][t + "_arm"]
	return [Vector2(a[0][0], a[0][1]), Vector2(a[1][0], a[1][1])]


## Which stored placement a piece uses in a pose (the shield rests through the swing; the weapon rests in a block).
func _rel_for(t: String, p: String) -> Dictionary:
	return rel[t][view][p] if p in POSES[t] else rel[t][view]["rest"]


func _absolute(arm: Array, q: Dictionary) -> Dictionary:
	var d: Vector2 = arm[1] - arm[0]
	var perp := Vector2(-d.y, d.x).normalized()
	var a := q.duplicate()
	a["center"] = arm[0] + d * float(q["along"]) + perp * float(q["across"])
	a["rot"] = d.angle() + float(q["rel"])
	return a


func _store(arm: Array, a: Dictionary) -> Dictionary:
	var d: Vector2 = arm[1] - arm[0]
	var perp := Vector2(-d.y, d.x).normalized()
	var off: Vector2 = a["center"] - arm[0]
	var q := a.duplicate()
	q.erase("center")
	q.erase("rot")
	q["along"] = off.dot(d) / maxf(d.length_squared(), 1e-6)
	q["across"] = off.dot(perp)
	q["rel"] = a["rot"] - d.angle()
	return q


func _edit(change: Callable) -> void:
	var arm := _arm(tool, pose)
	var a := _absolute(arm, rel[tool][view][pose])
	change.call(a)
	rel[tool][view][pose] = _store(arm, a)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			dragging = mb.pressed
			drag_from = mb.position
		elif mb.button_index == MOUSE_BUTTON_RIGHT:
			turning = mb.pressed
			drag_from = mb.position
		elif mb.pressed and mb.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			var s := 1.0 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else -1.0
			_edit(func(a: Dictionary) -> void:
				if mb.shift_pressed:
					a["sx"] = maxf(0.1, a["sx"] + 0.03 * s)
				elif mb.ctrl_pressed:
					a["sy"] = maxf(0.1, a["sy"] + 0.03 * s)
				else:
					a["rot"] += deg_to_rad(3.0) * s)
	elif event is InputEventMouseMotion and (dragging or turning):
		var mm := event as InputEventMouseMotion
		var dm := mm.position - drag_from
		drag_from = mm.position
		_edit(func(a: Dictionary) -> void:
			if dragging:
				a["center"] += dm / ZOOM
			else:
				# Turn it in depth: across = round its long axis, up/down = tip its top toward or away from you.
				a["yaw"] = clampf(a["yaw"] + dm.x * 0.01, -1.45, 1.45)
				a["pitch"] = clampf(a["pitch"] - dm.y * 0.01, -1.45, 1.45))
	elif event is InputEventKey and event.pressed:
		var k := event as InputEventKey
		match k.keycode:
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8:
				view = VIEWS[k.keycode - KEY_1]
			KEY_T:
				if tools.size() > 1:
					tool = "weapon" if tool == "shield" else "shield"
					pose = "rest"
			KEY_SPACE:
				var list: Array = POSES[tool]
				pose = list[(list.find(pose) + 1) % list.size()]
			KEY_LEFT: _edit(func(a: Dictionary) -> void: a["center"].x -= 0.25)
			KEY_RIGHT: _edit(func(a: Dictionary) -> void: a["center"].x += 0.25)
			KEY_UP: _edit(func(a: Dictionary) -> void: a["center"].y -= 0.25)
			KEY_DOWN: _edit(func(a: Dictionary) -> void: a["center"].y += 0.25)
			KEY_Q: _edit(func(a: Dictionary) -> void: a["rot"] -= deg_to_rad(1.0))
			KEY_E: _edit(func(a: Dictionary) -> void: a["rot"] += deg_to_rad(1.0))
			KEY_M: _edit(func(a: Dictionary) -> void: a["flip"] = not a["flip"])
			KEY_B: _edit(func(a: Dictionary) -> void: a["behind"] = not a["behind"])
			KEY_0: _edit(func(a: Dictionary) -> void:
				a["yaw"] = 0.0
				a["pitch"] = 0.0)
			KEY_F: show_arm = not show_arm
			KEY_ENTER, KEY_KP_ENTER: _save()
	queue_redraw()


func _save() -> void:
	for t in tools:
		var path := str(meta["save_to"] if t == "shield" else meta["weapon_save_to"])
		var f := FileAccess.open(path, FileAccess.WRITE)
		if f == null:
			status = "Couldn't save to " + path
			return
		f.store_string(JSON.stringify(rel[t], "\t"))
		f.close()
	status = "Saved %s for every view. Tell Claude it's ready." % " and ".join(tools)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, get_viewport_rect().size), Color(0.11, 0.1, 0.1))
	_draw_figure(ORIGIN, ZOOM, true)
	_draw_figure(PREVIEW, 2.0, false)
	var font := ThemeDB.fallback_font
	var cur: Dictionary = rel[tool][view][pose]
	var y := 560.0
	for line in [
		"Editing the %s   View %s   Pose %s   %s%s" % [tool.to_upper(), view, pose.to_upper(),
			"MIRRORED  " if cur["flip"] else "", "BEHIND BODY" if cur["behind"] else "IN FRONT"],
		"T: shield / weapon   1-8: S SW W NW N NE E SE   Space: next pose (%s)" % ", ".join(POSES[tool]),
		"Left-drag: move   Wheel: turn flat (Q/E fine)   Right-drag: turn in depth (perspective)   0: flat again",
		"M: mirror   B: behind / in front of the body   Shift+wheel: width   Ctrl+wheel: height   Arrows: nudge",
		"F: forearm line on/off   Enter: save everything   (the weapon turns at its grip)",
		status]:
		draw_string(font, Vector2(30, y), line, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(0.9, 0.85, 0.75))
		y += 28
	draw_string(font, PREVIEW + Vector2(0, -12), "2x (as in game)", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.7, 0.7, 0.7))
	for i in VIEWS.size():
		var o := PREVIEW + Vector2(i * 100 - 30, 200)
		var keep: String = view
		view = VIEWS[i]
		_draw_figure(o, 2.0, false)
		if VIEWS[i] == keep:
			draw_rect(Rect2(o + Vector2(30, 0), Vector2(68, 160)), Color(0.9, 0.8, 0.4, 0.5), false)
		draw_string(font, o + Vector2(50, 175), VIEWS[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.7, 0.7, 0.7))
		view = keep


func _draw_figure(origin: Vector2, z: float, overlay: bool) -> void:
	var body: Texture2D = bodies[view][pose]
	var pieces := []
	for t in tools:
		if meta["views"][view][pose].has(t + "_arm"):
			pieces.append([t, _absolute(_arm(t, pose), _rel_for(t, pose))])
	for pc in pieces:
		if pc[1]["behind"]:
			_draw_piece(origin, z, pc[0], pc[1])
	draw_texture_rect(body, Rect2(origin, body.get_size() * z), false)
	for pc in pieces:
		if not pc[1]["behind"]:
			_draw_piece(origin, z, pc[0], pc[1])
	if overlay:
		draw_rect(Rect2(origin, body.get_size() * z), Color(1, 1, 1, 0.15), false)
		if show_arm:
			var arm := _arm(tool, pose)
			draw_line(origin + arm[0] * z, origin + arm[1] * z, Color(0.3, 0.9, 1.0, 0.8), 2.0)
			draw_circle(origin + arm[0] * z, 4.0, Color(0.3, 0.9, 1.0, 0.8))


## Same sums as puppet.py shield_quad: turned in depth, mild perspective, scaled, mirrored, turned flat,
## around the piece's pivot (the shield's middle, the weapon's grip).
func _draw_piece(origin: Vector2, z: float, t: String, a: Dictionary) -> void:
	var tx: Texture2D = tex[t]
	var size := tx.get_size() * float(meta["part_scale"])
	var w := size.x
	var h := size.y
	var pv: Vector2 = pivot[t]
	var d := 2.5 * maxf(w, h)
	var l := -pv.x * w
	var r := (1.0 - pv.x) * w
	var top := -pv.y * h
	var bot := (1.0 - pv.y) * h
	var pts := PackedVector2Array()
	for c in [Vector2(l, top), Vector2(r, top), Vector2(r, bot), Vector2(l, bot)]:
		var x: float = c.x * cos(a["yaw"])
		var zz: float = c.x * sin(a["yaw"])
		var y: float = c.y * cos(a["pitch"])
		zz -= c.y * sin(a["pitch"])
		var f := d / (d - zz)
		var p := Vector2(x * f * a["sx"], y * f * a["sy"])
		if a["flip"]:
			p.x = -p.x
		pts.append(origin + (a["center"] + p.rotated(a["rot"])) * z)
	var shade := 0.7 + 0.3 * absf(cos(a["yaw"]))
	draw_polygon(pts, PackedColorArray([Color(shade, shade, shade)]),
		PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]), tx)
