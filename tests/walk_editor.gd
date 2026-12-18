extends Node2D
## Pose the marine's walk by hand. The puppet tool (art/concepts/tools/puppet.py)
## animates one skeleton in every direction; this draws that skeleton live with
## the same sums (Rig.bone / Rig.frame) so you can pose it: 4 keyframes for the
## first half of the stride, the second half is the same with the legs and arms
## swapped. Drag a knee, foot, elbow or hand in the big side view. All eight
## directions play underneath. Enter saves; Claude then renders the sheets.
##
## Make its data:  python art/concepts/tools/puppet.py art/concepts/classes/marine_puppet.json --walk-editor ../out/walk_editor
## Run:            Godot --path . res://tests/walk_editor.tscn

const DATA := "res://art/concepts/out/walk_editor/"
const DIRS := ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
const SIDE := ["SW", "W", "NW"]
const FIELDS := ["thA", "shA", "thB", "shB", "uaA", "faA", "uaB", "faB", "lean", "dy", "dx", "head"]
const SWAP := { "thA": "thB", "thB": "thA", "shA": "shB", "shB": "shA", "uaA": "uaB", "uaB": "uaA", "faA": "faB", "faB": "faA" }
const BIG_W := Vector2(30, 30)
const BIG_S := Vector2(440, 30)
const ZOOM := 6.0
const STRIP := Vector2(850, 40)
const FRAME_SECONDS := 0.1     # 8 frames over two tiles, as in the game

var meta: Dictionary
var keys: Array = []
var original: Array = []
var tex := {}                  # view -> part -> Texture2D
var key := 0
var playing := false
var clock := 0.0
var grab := ""                 # which joint end is being dragged
var status := ""
var _kb := 0.0
var show_shield := true        # the stance editor hides what a load-out doesn't hold
var show_item := true


func _ready() -> void:
	get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var dir := ProjectSettings.globalize_path(DATA)
	meta = JSON.parse_string(FileAccess.get_file_as_string(dir + "walk.json"))
	for v in meta["views"]:
		tex[v] = {}
		var parts: Dictionary = meta["views"][v]["parts"]
		for name in parts:
			tex[v][name] = ImageTexture.create_from_image(Image.load_from_file(dir + parts[name]))
	for k in meta["keys"]:
		keys.append((k as Dictionary).duplicate())
		original.append((k as Dictionary).duplicate())
	status = "Saves to " + str(meta["save_to"]).get_file()
	if "--shot" in OS.get_cmdline_user_args():      # for checking the layout: save a picture and quit
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_user_data_dir() + "/walk_editor_shot.png")
		get_tree().quit()


func _process(delta: float) -> void:
	clock += delta
	queue_redraw()


# ------------------------------------------------------------------ the walk ----

## Frame i of the 8-frame cycle: a posed key, or a posed key with A and B swapped.
func key_frame(i: int) -> Dictionary:
	i = posmod(i, 8)
	var k: Dictionary = keys[i % 4]
	if i < 4:
		return k
	var out := {}
	for f in FIELDS:
		out[f] = k[SWAP.get(f, f)]
	return out


func base_pose(k: Dictionary) -> Dictionary:
	var P := { "fall": 0.0, "squash": 1.0, "item": 0, "wrist": 0.0 }
	for f in FIELDS:
		P[f] = float(k[f])
	return P


# --------------------------------------------------------- the rig (puppet.py) ----

func krot(v: String) -> float:
	return float(meta["KROT"][v])


func kfs(v: String) -> float:
	return float(meta["KFS"][v])


func _rot(p: Vector2, deg: float) -> Vector2:
	var r := deg_to_rad(deg)
	return Vector2(p.x * cos(r) - p.y * sin(r), p.x * sin(r) + p.y * cos(r))


## Rig.bone: [end, PIL angle in degrees, length scale].
func bone(v: String, start: Vector2, ang: float, length: float) -> Array:
	var kr := krot(v)
	var kf := kfs(v)
	if kf > 0 and absf(ang) > 90:
		var sg := 1.0 if ang > 0 else -1.0
		var r9 := deg_to_rad(90 * kr) * sg
		var s9 := 1.0 - kf * 0.28
		var v9 := Vector2(-sin(r9) * s9, cos(r9) * s9)
		var t := minf(1.0, (absf(ang) - 90) / 90)
		var vv := Vector2(v9.x * (1 - t), v9.y * (1 - t) - t)
		var sc := maxf(0.3, vv.length())
		var a := rad_to_deg(atan2(-vv.x, vv.y))
		return [start + vv.normalized() * length * sc, -a, sc]
	var a2 := ang * kr
	var scale := 1.0 - kf * 0.28 * (1 - cos(deg_to_rad(ang)))
	var r := deg_to_rad(a2)
	return [start + Vector2(-sin(r), cos(r)) * length * scale, -a2, scale]


## Rig.placed: [size, pivot] in frame pixels.
func placed(v: String, name: String, scale_y: float) -> Array:
	var rv: Dictionary = meta["views"][v]
	var t: Texture2D = tex[v][name]
	var s := float(rv["s"])
	var kind := "arm" if "arm" in name else ("leg" if ("thigh" in name or "shin" in name) else name)
	var size := Vector2(t.get_width() * s * float(rv["widen"].get(kind, 1.0)), t.get_height() * s * maxf(0.3, absf(scale_y)))
	var base := name.trim_suffix("A").trim_suffix("B")
	var top := (1.0 - float(rv["k"].get(base, 0.9))) * 0.5 * size.y
	return [size, Vector2(size.x / 2, top)]


## Rig.frame: the draw ops for one view, back to front, plus where the joints are.
## Each op: { tex, size, pivot, rot (radians, Godot), at } or { piece, q, near, elbow, wrist }.
func frame(v: String, P: Dictionary, lead: String, dir: String, pieces_inside: bool) -> Dictionary:
	var rv: Dictionary = meta["views"][v]
	P = P.duplicate()
	if lead == "A":
		var t1: float = P["uaA"]; P["uaA"] = P["uaB"]; P["uaB"] = t1
		var t2: float = P["faA"]; P["faA"] = P["faB"]; P["faB"] = t2
	var has_shield: bool = tex[v].has("shield")
	var off := "B" if lead == "A" else "A"
	_kb = 0.0
	if has_shield and rv["grip"] != null:
		_kb = clampf(P["ua" + off] / 65.0, 0.0, 1.0)
		P["fa" + off] += float(meta["shield_rest_fa"]) * (1 - _kb) - 20.0 * _kb
	var u := float(rv["u"])
	var L: Dictionary = rv["L"]
	var lean: float = P["lean"] * krot(v)
	var hipc := Vector2(P["dx"] * u, P["dy"] * u + float(rv["hip_y"]))
	var tsy := 1.0 - kfs(v) * (1.0 - float(rv["hunch"]))
	var neck := hipc + _rot(Vector2(0, (float(rv["neck"]) - float(rv["hip_y"])) * tsy), -lean)
	var flip := -1.0 if (rv["anatomical"] and v in ["NW", "N"]) else 1.0
	var ops := {}
	var joints := {}
	for limb in ["A", "B"]:
		var jx := -1.0 if limb == "A" else 1.0
		var hipj := Vector2(hipc.x + flip * jx * float(rv["hx"]), hipc.y)
		var b1 := bone(v, hipj, P["th" + limb], L["thigh"])
		var b2 := bone(v, b1[0], P["th" + limb] + P["sh" + limb], L["shin"])
		ops["thigh" + limb] = _op(v, "thigh" + limb, b1[1], b1[2], hipj)
		ops["shin" + limb] = _op(v, "shin" + limb, b2[1], b2[2], b1[0])
		joints["thigh" + limb] = [hipj, b1[0]]
		joints["shin" + limb] = [b1[0], b2[0]]
	for limb in ["A", "B"]:
		var jx := -1.0 if limb == "A" else 1.0
		var sh := Vector2(neck.x + flip * jx * float(rv["sx"]), neck.y + float(rv["shoulder_y"]) * float(L["torso"]))
		var b1 := bone(v, sh, P["ua" + limb], L["uarm"])
		var b2 := bone(v, b1[0], P["ua" + limb] + P["fa" + limb], L["farm"])
		ops["uarm" + limb] = _op(v, "uarm" + limb, b1[1], b1[2], sh)
		ops["farm" + limb] = _op(v, "farm" + limb, b2[1], b2[2], b1[0])
		joints["uarm" + limb] = [sh, b1[0]]
		joints["farm" + limb] = [b1[0], b2[0]]
		if pieces_inside:
			if limb == lead and show_item and tex[v].has("item"):
				var wq := _place("weapon", dir)
				if not wq.is_empty():
					ops["item"] = { "piece": "item", "q": weapon_q(wq), "elbow": b1[0], "wrist": b2[0] }
			if limb != lead and has_shield and show_shield:
				var sq := _place("shield", dir)
				if not sq.is_empty():
					ops["shield"] = { "piece": "shield", "q": _blend(sq["rest"], sq["block"], _kb), "elbow": b1[0], "wrist": b2[0] }
	var tp := placed(v, "torso", tsy)
	ops["torso"] = { "tex": tex[v]["torso"], "size": tp[0], "pivot": Vector2(tp[1].x, tp[1].y * 0.4), "rot": -deg_to_rad(lean), "at": neck }
	var ht: Texture2D = tex[v]["head"]
	var hs := Vector2(ht.get_width(), ht.get_height()) * float(rv["s"])
	ops["head"] = { "tex": ht, "size": hs, "pivot": Vector2(hs.x / 2, hs.y * 0.93),
		"rot": -deg_to_rad(lean * 0.6 + P["head"] * krot(v)), "at": Vector2(neck.x, neck.y + 0.06 * float(L["torso"])) }
	var order: Array
	if v in SIDE:
		order = ["uarmA", "farmA", "thighA", "shinA", "torso", "thighB", "shinB", "head", "uarmB", "farmB", "item"]
		if v == "NW":
			order = ["item", "uarmB", "farmB", "uarmA", "farmA", "thighA", "shinA", "thighB", "shinB", "torso", "head"]
	else:
		order = ["thighA", "thighB", "shinA", "shinB", "torso", "uarmA", "uarmB", "farmA", "farmB", "head", "item"]
		if v == "N":
			order = ["item", "farmA", "farmB", "thighA", "thighB", "shinA", "shinB", "torso", "head", "uarmA", "uarmB"]
	if ops.has("shield"):
		if ops["shield"]["q"]["behind"]:
			order.push_front("shield")
		else:
			order.insert(order.find("farm" + off) + 1, "shield")
	if ops.has("item"):
		order.erase("item")
		if ops["item"]["q"]["behind"]:
			order.push_front("item")
		else:
			order.append("item")
	var list := []
	for k in order:
		if ops.has(k):
			list.append(ops[k])
	return { "ops": list, "joints": joints, "lead": lead, "kb": _kb }


func _op(v: String, name: String, a: float, sc: float, at: Vector2) -> Dictionary:
	var p := placed(v, name, sc)
	return { "tex": tex[v][name], "size": p[0], "pivot": p[1], "rot": -deg_to_rad(a), "at": at }


## A direction's hand placement for the shield or weapon ({} if none). NE/E/SE without one of their own
## start as the mirror image of the W-side one (as the gear editor does).
func _place(part: String, dir: String) -> Dictionary:
	var src: Dictionary = meta["shield_pose" if part == "shield" else "weapon_pose"]
	if src.has(dir):
		return src[dir]
	if not meta["mirror"].has(dir) or not src.has(meta["mirror"][dir]):
		return {}
	var out := {}
	var from: Dictionary = src[meta["mirror"][dir]]
	for pose in from:
		var q: Dictionary = (from[pose] as Dictionary).duplicate()
		q["across"] = -float(q["across"])
		q["rel"] = -float(q["rel"]) - PI
		q["flip"] = not bool(q.get("flip", false))
		if part == "shield":
			q["behind"] = not bool(q.get("behind", false))
		out[pose] = q
	return out


## Where the weapon sits on its forearm this frame (the walk carries it at rest; the stance editor raises it).
func weapon_q(wq: Dictionary) -> Dictionary:
	return _blend(wq["rest"], wq["rest"], 0.0)


func _blend(a: Dictionary, b: Dictionary, k: float) -> Dictionary:
	var q := {}
	for f in ["along", "across", "sx", "sy", "yaw", "pitch"]:
		q[f] = float(a.get(f, 0.0)) * (1 - k) + float(b.get(f, 0.0)) * k
	var r0 := float(a["rel"])
	q["rel"] = r0 + (fposmod(float(b["rel"]) - r0 + PI, TAU) - PI) * k   # turn the short way
	var near := a if k < 0.5 else b
	q["flip"] = bool(near.get("flip", false))
	q["behind"] = bool(near.get("behind", false))
	return q


# ------------------------------------------------------------------ drawing ----

## Draws direction `dir` with pose P at origin, z pixels per frame pixel. Returns the frame (for handles).
func draw_dir(dir: String, P: Dictionary, origin: Vector2, z: float) -> Dictionary:
	var anchor := Vector2(meta["anchor"][0], meta["anchor"][1])
	var mirrored: bool = meta["mirror"].has(dir)
	var v: String = meta["mirror"][dir] if mirrored else dir
	var rv: Dictionary = meta["views"][v]
	var lead: String = rv["lead"]
	if mirrored:
		lead = "B" if lead == "A" else "A"
	var fr := frame(v, P, lead, dir, not mirrored)
	var place := Transform2D(0.0, Vector2(z, z), 0.0, origin + anchor * z)
	var body := Transform2D(0.0, Vector2(-z if mirrored else z, z), 0.0, origin + anchor * z)
	var pieces := []
	if mirrored:
		var j: Dictionary = fr["joints"]
		var off := "B" if lead == "A" else "A"
		var sq := _place("shield", dir)
		if not sq.is_empty() and tex[v].has("shield") and show_shield:
			pieces.append({ "piece": "shield", "q": _blend(sq["rest"], sq["block"], fr["kb"]),
				"elbow": _mx(j["farm" + off][0]), "wrist": _mx(j["farm" + off][1]) })
		var wq := _place("weapon", dir)
		if not wq.is_empty() and tex[v].has("item") and show_item:
			pieces.append({ "piece": "item", "q": weapon_q(wq),
				"elbow": _mx(j["farm" + lead][0]), "wrist": _mx(j["farm" + lead][1]) })
		for pc in pieces:
			if pc["q"]["behind"]:
				_draw_piece(v, pc, place)
	for op in fr["ops"]:
		if op.has("piece"):
			_draw_piece(v, op, place)
		else:
			draw_set_transform_matrix(body * Transform2D(op["rot"], op["at"]))
			draw_texture_rect(op["tex"], Rect2(-op["pivot"], op["size"]), false)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	for pc in pieces:
		if not pc["q"]["behind"]:
			_draw_piece(v, pc, place)
	return fr


func _mx(p: Vector2) -> Vector2:
	return Vector2(-p.x, p.y)


## puppet.py shield_quad / piece_op: turned in depth, mild perspective, scaled, mirrored, turned flat.
func _draw_piece(v: String, pc: Dictionary, place: Transform2D) -> void:
	draw_set_transform_matrix(Transform2D.IDENTITY)
	var t: Texture2D = tex[v][pc["piece"]]
	var rv: Dictionary = meta["views"][v]
	var q: Dictionary = pc["q"]
	var w := t.get_width() * float(rv["s"])
	var h := t.get_height() * float(rv["s"])
	var pv := Vector2(0.5, 0.5) if pc["piece"] == "shield" else Vector2(0.5, float(rv["item_grip"]))
	var e: Vector2 = pc["elbow"]
	var d: Vector2 = pc["wrist"] - e
	var perp := Vector2(-d.y, d.x).normalized()
	var at: Vector2 = e + d * float(q["along"]) + perp * float(q["across"])
	var rot := d.angle() + float(q["rel"])
	var D := 2.5 * maxf(w, h)
	var pts := PackedVector2Array()
	for c in [Vector2(-pv.x * w, -pv.y * h), Vector2((1 - pv.x) * w, -pv.y * h), Vector2((1 - pv.x) * w, (1 - pv.y) * h), Vector2(-pv.x * w, (1 - pv.y) * h)]:
		var x: float = c.x * cos(q["yaw"])
		var zz: float = c.x * sin(q["yaw"])
		var y: float = c.y * cos(q["pitch"])
		zz -= c.y * sin(q["pitch"])
		var f := D / (D - zz)
		var p := Vector2(x * f * q["sx"], y * f * q["sy"])
		if q["flip"]:
			p.x = -p.x
		pts.append(place * (at + p.rotated(rot)))
	var shade := 0.7 + 0.3 * absf(cos(q["yaw"]))
	draw_polygon(pts, PackedColorArray([Color(shade, shade, shade)]),
		PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]), t)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, get_viewport_rect().size), Color(0.11, 0.1, 0.1))
	var cyc := int(clock / FRAME_SECONDS) % 8
	var shown: Dictionary = key_frame(cyc) if playing else keys[key]
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var fsize := Vector2(meta["frame"][0], meta["frame"][1]) * ZOOM
	draw_rect(Rect2(BIG_W, fsize), Color(1, 1, 1, 0.12), false)
	draw_rect(Rect2(BIG_S, fsize), Color(1, 1, 1, 0.12), false)
	var floor_y: float = BIG_W.y + float(meta["anchor"][1]) * ZOOM
	draw_line(Vector2(BIG_W.x, floor_y), Vector2(BIG_W.x + fsize.x, floor_y), Color(1, 1, 1, 0.15))
	draw_line(Vector2(BIG_S.x, floor_y), Vector2(BIG_S.x + fsize.x, floor_y), Color(1, 1, 1, 0.15))
	var fr := draw_dir("W", base_pose(shown), BIG_W, ZOOM)
	draw_dir("S", base_pose(shown), BIG_S, ZOOM)
	if not playing:
		_draw_handles(fr)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var font := ThemeDB.fallback_font
	for i in DIRS.size():
		var o := STRIP + Vector2((i % 4) * 105 - 30, (i / 4) * 190)
		draw_dir(DIRS[i], base_pose(key_frame(cyc)), o, 2.0)
		draw_string(font, o + Vector2(56, 172), DIRS[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(0.7, 0.7, 0.7))
	# Key strip: the 8 frames of the cycle in the side view, posed ones marked.
	for i in 8:
		var o := Vector2(30 + i * 100, 520)
		draw_dir("W", base_pose(key_frame(i)), o - Vector2(15, 0), 1.5)
		var lab := ("KEY %d" % (i + 1)) if i < 4 else ("mirror %d" % (i - 3))
		var col := Color(1, 0.85, 0.4) if (i == key and not playing) else Color(0.65, 0.65, 0.65)
		draw_string(font, o + Vector2(10, 138), lab, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, col)
	var k: Dictionary = keys[key]
	var y := 690.0
	for line in [
		"Key %d of 4 %s   lean %.0f   bob %.1f   head %.0f" % [key + 1, "(PLAYING)" if playing else "", k["lean"], k["dy"], k["head"]],
		"1-4: pick a key   Space: play / stop   Drag a dot in the side view: knee, foot, elbow, hand",
		"Q/E: lean back / forward   W/S: body up / down   A/D: head   C: copy this key to the next   R: undo all changes to this key",
		"Keys 5-8 are keys 1-4 with the legs and arms swapped. Big views: side (W) and front (S); right: every direction playing.",
		"Enter: save   " + status]:
		draw_string(font, Vector2(30, y), line, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(0.9, 0.85, 0.75))
		y += 27


const HANDLE_COLORS := { "A": Color(0.3, 0.9, 1.0), "B": Color(1.0, 0.55, 0.3) }


## Dots on the bone ends you can drag, in the big side view. Cyan: the far side (A), orange: the near side (B).
func _draw_handles(fr: Dictionary) -> void:
	var anchor := Vector2(meta["anchor"][0], meta["anchor"][1])
	for name in fr["joints"]:
		var seg: Array = fr["joints"][name]
		var col: Color = HANDLE_COLORS[name.right(1)]
		var a: Vector2 = BIG_W + (anchor + seg[0]) * ZOOM
		var b: Vector2 = BIG_W + (anchor + seg[1]) * ZOOM
		draw_line(a, b, Color(col, 0.35), 2.0)
		draw_circle(b, 7.0 if grab == name else 5.0, Color(col, 0.9))


func _handle_at(pos: Vector2) -> String:
	var fr := frame("W", base_pose(keys[key]), meta["views"]["W"]["lead"], "W", true)
	var anchor := Vector2(meta["anchor"][0], meta["anchor"][1])
	var best := ""
	var bd := 14.0
	for name in fr["joints"]:
		var b: Vector2 = BIG_W + (anchor + fr["joints"][name][1]) * ZOOM
		if b.distance_to(pos) < bd:
			bd = b.distance_to(pos)
			best = name
	return best


## Turn the grabbed bone to point at the mouse (side view: screen angle = joint angle), back into key terms.
func _drag_to(pos: Vector2) -> void:
	var k: Dictionary = keys[key]
	var lead: String = meta["views"]["W"]["lead"]
	var fr := frame("W", base_pose(k), lead, "W", true)
	var anchor := Vector2(meta["anchor"][0], meta["anchor"][1])
	var start: Vector2 = BIG_W + (anchor + fr["joints"][grab][0]) * ZOOM
	var m := pos - start
	var ang := rad_to_deg(atan2(-m.x, m.y))
	var limb: String = grab.right(1)
	var part := grab.left(grab.length() - 1)
	match part:
		"thigh":
			k["th" + limb] = ang
		"shin":
			k["sh" + limb] = ang - float(k["th" + limb])
		"uarm", "farm":
			# The side view draws key arm B on limb A when A leads (arms swap so the weapon is in the lead hand).
			var kl := limb if lead == "B" else ("B" if limb == "A" else "A")
			if part == "uarm":
				k["ua" + kl] = ang
			else:
				var fa := ang - float(k["ua" + kl])
				if limb != lead and tex["W"].has("shield"):   # undo the shield arm's carry (Rig.frame)
					var kb := clampf(float(k["ua" + kl]) / 65.0, 0.0, 1.0)
					fa -= float(meta["shield_rest_fa"]) * (1 - kb) - 20.0 * kb
				k["fa" + kl] = fa


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		var mb := event as InputEventMouseButton
		grab = _handle_at(mb.position) if (mb.pressed and not playing) else ""
	elif event is InputEventMouseMotion and grab != "":
		_drag_to((event as InputEventMouseMotion).position)
	elif event is InputEventKey and event.pressed:
		var k: Dictionary = keys[key]
		match (event as InputEventKey).keycode:
			KEY_1, KEY_2, KEY_3, KEY_4:
				key = (event as InputEventKey).keycode - KEY_1
				playing = false
			KEY_SPACE: playing = not playing
			KEY_Q: k["lean"] = float(k["lean"]) - 1.0
			KEY_E: k["lean"] = float(k["lean"]) + 1.0
			KEY_W: k["dy"] = float(k["dy"]) - 0.2
			KEY_S: k["dy"] = float(k["dy"]) + 0.2
			KEY_A: k["head"] = float(k["head"]) - 2.0
			KEY_D: k["head"] = float(k["head"]) + 2.0
			KEY_C:
				keys[(key + 1) % 4] = k.duplicate()
				key = (key + 1) % 4
			KEY_R: keys[key] = (original[key] as Dictionary).duplicate()
			KEY_ENTER, KEY_KP_ENTER: _save()
	queue_redraw()


func _save() -> void:
	var f := FileAccess.open(str(meta["save_to"]), FileAccess.WRITE)
	if f == null:
		status = "Couldn't save to " + str(meta["save_to"])
		return
	f.store_string(JSON.stringify(keys, "\t"))
	f.close()
	status = "Saved. Tell Claude it's ready."
