extends "res://tests/walk_editor.gd"
## Pose the hero's combat stances by hand (D1's dungeon stand and walk, one per load-out).
## Same rig and sums as the walk editor and puppet.py, so what you see is what the
## sprite sheets get. Drag an elbow or hand in the big side view; keys set the rest.
## Enter writes art/concepts/classes/stances.json; nothing else changes until Claude
## renders the sheets.
##
## Make its data (once per class, again if a class's art changes), from art/concepts/classes:
##     python ../tools/puppet.py marine_puppet.json --stance-editor ../out/stance_editor/marine
## Run:   Godot --path . res://tests/stance_editor.tscn
## Picture without the window (for checking from a script):
##     Godot --path . res://tests/stance_editor.tscn -- --class=scout --stance=twohand --shot=C:/path/shot.png
##     (--walk shows walking in the strip; --frame=N picks its frame: 0-15 standing, mid-breath at 8; 0-7 walking)

const ROOT := "res://art/concepts/out/stance_editor/"
const CLASSES := ["marine", "scout", "psion"]
const STANCE_ORDER := ["shield", "onehand", "twohand", "firearm", "staff"]
const STANCE_NAMES := { "shield": "Shield + one-hander", "onehand": "One-hander", "twohand": "Two-handed",
	"firearm": "Firearm", "staff": "Psi staff" }
const SHOWN := { "shield": "blade", "onehand": "blade", "twohand": "cutter", "firearm": "firearm", "staff": "psi_staff" }
const KEY_ORDER := ["uaA", "faA", "uaB", "faB", "cock", "aim", "lean", "crouch", "lead_foot", "breath", "sway_ready", "sway_advance"]

var cls := 0
var stance := "shield"
var family := "blade"
var doc: Dictionary = {}           # stances.json as read
var saved_doc: Dictionary = {}     # what's on disk, for R
var walking := false
var dirty := false


func _ready() -> void:
	get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var shot := ""
	var shot_frame := -1
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--class="):
			cls = maxi(CLASSES.find(a.get_slice("=", 1)), 0)
		elif a.begins_with("--stance=") and a.get_slice("=", 1) in STANCE_ORDER:
			stance = a.get_slice("=", 1)
		elif a.begins_with("--shot="):
			shot = a.get_slice("=", 1)
		elif a == "--walk":
			walking = true
		elif a.begins_with("--frame="):       # which frame the eight-direction strip shows in a shot
			shot_frame = int(a.get_slice("=", 1))
	if shot_frame >= 0:
		clock = (shot_frame + 0.5) * (FRAME_SECONDS if walking else READY_SECONDS)
	_load_class()
	_load_doc()
	_pick_stance(stance)
	if shot != "":
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(shot)
		print("wrote ", shot)
		get_tree().quit()


func _load_class() -> void:
	var dir := ProjectSettings.globalize_path(ROOT + CLASSES[cls] + "/")
	var path := dir + "stance.json"
	if not FileAccess.file_exists(path):
		status = "No editor data for %s: run puppet.py --stance-editor (see the top of stance_editor.gd)" % CLASSES[cls]
		return
	meta = JSON.parse_string(FileAccess.get_file_as_string(path))
	tex = {}
	for v in meta["views"]:
		tex[v] = {}
		var parts: Dictionary = meta["views"][v]["parts"]
		for name in parts:
			tex[v][name] = ImageTexture.create_from_image(Image.load_from_file(dir + parts[name]))
	keys = []
	for k in meta["keys"]:
		keys.append((k as Dictionary).duplicate())


func _load_doc() -> void:
	doc = JSON.parse_string(FileAccess.get_file_as_string(str(meta["stances_path"])))
	saved_doc = doc.duplicate(true)
	dirty = false


func _pick_stance(s: String) -> void:
	stance = s
	var fams: Array = meta["stance_families"][s]
	if not family in fams or family == "shield":
		family = SHOWN[s]
	_use_family()


func _use_family() -> void:
	show_shield = stance == "shield"
	show_item = true
	for v in meta["views"]:
		tex[v]["item"] = tex[v]["item_" + family]
		meta["views"][v]["item_grip"] = meta["families"][family]["grip"]
	meta["weapon_pose"] = meta["families"][family]["pose"]


func st() -> Dictionary:
	return doc[stance]


func val(k: String) -> float:
	var s := st()
	if s.has(k):
		return float(s[k])
	return float(meta["stance_defaults"].get(k, 0.0))


const READY_FRAMES := 16          # puppet.py STANCE_FRAMES: one slow breath standing
const READY_SECONDS := 0.2        # per standing frame here: about 3 s a breath
const WALK_FRAMES := 8


## puppet.py stance_pose: standing ("ready", frame f of 16) or walking ("advance", f of 8).
func stance_pose(walk: bool, f: int) -> Dictionary:
	var P := { "thA": 0.0, "shA": 0.0, "thB": 0.0, "shB": 0.0, "uaA": 0.0, "faA": 8.0, "uaB": 0.0, "faB": 8.0,
		"lean": 0.0, "dx": 0.0, "dy": 0.0, "head": 0.0, "fall": 0.0, "squash": 1.0, "item": 0, "wrist": 0.0 }
	var p := TAU * f / float(WALK_FRAMES if walk else READY_FRAMES)
	var sway: float
	var b := 0.0
	if walk:
		var k := key_frame(f)
		for fld in FIELDS:
			P[fld] = float(k[fld])
		sway = val("sway_advance") * sin(p)
	else:
		sway = val("sway_ready") * sin(p)
		P["thA"] += val("lead_foot")
		P["thB"] -= val("lead_foot") * 0.8
		b = val("breath") * (1 - cos(p)) / 2
	var c := val("crouch") - 4.0 * b
	P["thA"] += c * 0.5
	P["thB"] += c * 0.5
	P["shA"] -= c
	P["shB"] -= c
	P["dy"] += c / 22.0 * 1.4
	P["uaA"] = val("uaA") - sway + 3.0 * b
	P["faA"] = val("faA")
	P["uaB"] = val("uaB") + sway + 3.0 * b
	P["faB"] = val("faB")
	P["lean"] += val("lean") - 2.0 * b
	P["head"] -= val("lean") * 0.5 + 3.0 * b
	return P


## The weapon part way from rest to the top of the wind-up (melee, staff) or to the shoulder (firearm).
func weapon_q(wq: Dictionary) -> Dictionary:
	var k := val("aim") if stance == "firearm" else val("cock")
	return _blend(wq["rest"], wq["windup"], clampf(k, 0.0, 1.0))


# ------------------------------------------------------------------ drawing ----

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, get_viewport_rect().size), Color(0.11, 0.1, 0.1))
	var font := ThemeDB.fallback_font
	if meta.is_empty():
		draw_string(font, Vector2(30, 60), status, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(1, 0.6, 0.5))
		return
	var cyc := (int(clock / FRAME_SECONDS) % WALK_FRAMES) if walking else (int(clock / READY_SECONDS) % READY_FRAMES)
	var still := stance_pose(false, 0)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var fsize := Vector2(meta["frame"][0], meta["frame"][1]) * ZOOM
	for o in [BIG_W, BIG_S]:
		draw_rect(Rect2(o, fsize), Color(1, 1, 1, 0.12), false)
		var floor_y: float = o.y + float(meta["anchor"][1]) * ZOOM
		draw_line(Vector2(o.x, floor_y), Vector2(o.x + fsize.x, floor_y), Color(1, 1, 1, 0.15))
	var fr := draw_dir("W", still, BIG_W, ZOOM)
	draw_dir("S", still, BIG_S, ZOOM)
	_draw_handles(fr)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var moving := stance_pose(walking, cyc)
	for i in DIRS.size():
		var o := STRIP + Vector2((i % 4) * 105 - 30, (i / 4) * 190)
		draw_dir(DIRS[i], moving, o, 2.0)
		draw_string(font, o + Vector2(56, 172), DIRS[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(0.7, 0.7, 0.7))
	# Every stance at game size x1.5, facing SW and W, the current one marked.
	var keep := [stance, family]
	for i in STANCE_ORDER.size():
		var s: String = STANCE_ORDER[i]
		stance = s
		family = SHOWN[s] if s != keep[0] else keep[1]
		_use_family()
		var o := Vector2(30 + i * 170, 520)
		draw_dir("SW", stance_pose(false, 0), o - Vector2(15, 0), 1.5)
		draw_dir("W", stance_pose(false, 0), o + Vector2(60, 0), 1.5)
		var col := Color(1, 0.85, 0.4) if s == keep[0] else Color(0.65, 0.65, 0.65)
		draw_string(font, o + Vector2(10, 138), "%d %s" % [i + 1, STANCE_NAMES[s]], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, col)
	stance = keep[0]
	family = keep[1]
	_use_family()
	var y := 690.0
	var aim_name := "aim" if stance == "firearm" else "cock"
	for line in [
		"%s  |  %s  |  holding %s%s   %s" % [CLASSES[cls].capitalize(), STANCE_NAMES[stance], family, " + shield" if stance == "shield" else "",
			"(unsaved changes)" if dirty else ""],
		"lean %.0f   crouch %.0f   lead foot %.0f   %s %.2f   breath %.1f   walk sway %.1f   arms: A %.0f/%.0f  B %.0f/%.0f" % [val("lean"),
			val("crouch"), val("lead_foot"), aim_name, val(aim_name), val("breath"), val("sway_advance"), val("uaA"), val("faA"), val("uaB"), val("faB")],
		"1-5: stance   Tab: class   F: weapon kind   Space: walk / breathe   Drag an elbow or hand in the side view (orange: weapon arm)",
		"Q/E: lean   W/S: crouch   A/D: lead foot   Z/X: lower / raise the weapon   [/]: breath   ,/.: walk sway   R: undo   L: reload",
		"Enter: save to stances.json   " + status]:
		draw_string(font, Vector2(30, y), line, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(0.9, 0.85, 0.75))
		y += 27


## Only the arms get dots: the legs follow crouch and lead foot.
func _draw_handles(fr: Dictionary) -> void:
	var anchor := Vector2(meta["anchor"][0], meta["anchor"][1])
	for name in fr["joints"]:
		if not (name.begins_with("uarm") or name.begins_with("farm")):
			continue
		var seg: Array = fr["joints"][name]
		var col: Color = HANDLE_COLORS[_key_limb(name.right(1))]
		var a: Vector2 = BIG_W + (anchor + seg[0]) * ZOOM
		var b: Vector2 = BIG_W + (anchor + seg[1]) * ZOOM
		draw_line(a, b, Color(col, 0.35), 2.0)
		draw_circle(b, 7.0 if grab == name else 5.0, Color(col, 0.9))


## Which stance arm (A off hand, B weapon hand) a drawn limb is: the side view swaps them when A leads.
func _key_limb(drawn: String) -> String:
	var lead: String = meta["views"]["W"]["lead"]
	return drawn if lead == "B" else ("B" if drawn == "A" else "A")


func _handle_at(pos: Vector2) -> String:
	var fr := frame("W", stance_pose(false, 0), meta["views"]["W"]["lead"], "W", true)
	var anchor := Vector2(meta["anchor"][0], meta["anchor"][1])
	var best := ""
	var bd := 14.0
	for name in fr["joints"]:
		if not (name.begins_with("uarm") or name.begins_with("farm")):
			continue
		var b: Vector2 = BIG_W + (anchor + fr["joints"][name][1]) * ZOOM
		if b.distance_to(pos) < bd:
			bd = b.distance_to(pos)
			best = name
	return best


## Point the grabbed bone at the mouse (side view: screen angle = joint angle), back into stance numbers.
func _drag_to(pos: Vector2) -> void:
	var lead: String = meta["views"]["W"]["lead"]
	var fr := frame("W", stance_pose(false, 0), lead, "W", true)
	var anchor := Vector2(meta["anchor"][0], meta["anchor"][1])
	var start: Vector2 = BIG_W + (anchor + fr["joints"][grab][0]) * ZOOM
	var m := pos - start
	var ang := rad_to_deg(atan2(-m.x, m.y))
	var drawn: String = grab.right(1)
	var kl := _key_limb(drawn)
	var s := st()
	if grab.begins_with("uarm"):
		s["ua" + kl] = roundf(ang)
	else:
		var fa := ang - val("ua" + kl)
		if drawn != lead and tex["W"].has("shield"):   # undo the shield arm's carry (Rig.frame)
			var kb := clampf(val("ua" + kl) / 65.0, 0.0, 1.0)
			fa -= float(meta["shield_rest_fa"]) * (1 - kb) - 20.0 * kb
		s["fa" + kl] = roundf(fa)
	dirty = true


func _nudge(k: String, d: float, lo: float, hi: float) -> void:
	st()[k] = snappedf(clampf(val(k) + d, lo, hi), 0.01)
	dirty = true


func _unhandled_input(event: InputEvent) -> void:
	if meta.is_empty():
		return
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		var mb := event as InputEventMouseButton
		grab = _handle_at(mb.position) if mb.pressed else ""
	elif event is InputEventMouseMotion and grab != "":
		_drag_to((event as InputEventMouseMotion).position)
	elif event is InputEventKey and event.pressed:
		var aim_name := "aim" if stance == "firearm" else "cock"
		match (event as InputEventKey).keycode:
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5:
				_pick_stance(STANCE_ORDER[(event as InputEventKey).keycode - KEY_1])
			KEY_TAB:
				cls = (cls + 1) % CLASSES.size()
				var keep_doc := doc
				var keep_dirty := dirty
				_load_class()
				doc = keep_doc
				dirty = keep_dirty
				_pick_stance(stance)
			KEY_F:
				var fams: Array = (meta["stance_families"][stance] as Array).filter(func(x): return x != "shield")
				family = fams[(fams.find(family) + 1) % fams.size()]
				_use_family()
			KEY_SPACE: walking = not walking
			KEY_Q: _nudge("lean", -1, -20, 30)
			KEY_E: _nudge("lean", 1, -20, 30)
			KEY_W: _nudge("crouch", -1, 0, 60)
			KEY_S: _nudge("crouch", 1, 0, 60)
			KEY_A: _nudge("lead_foot", -1, -10, 40)
			KEY_D: _nudge("lead_foot", 1, -10, 40)
			KEY_Z: _nudge(aim_name, -0.05, 0, 1)
			KEY_X: _nudge(aim_name, 0.05, 0, 1)
			KEY_COMMA: _nudge("sway_advance", -0.5, 0, 15)
			KEY_PERIOD: _nudge("sway_advance", 0.5, 0, 15)
			KEY_BRACKETLEFT: _nudge("breath", -0.1, 0, 3)
			KEY_BRACKETRIGHT: _nudge("breath", 0.1, 0, 3)
			KEY_R:
				doc[stance] = (saved_doc[stance] as Dictionary).duplicate()
				dirty = false
				status = "Undid unsaved changes to " + STANCE_NAMES[stance]
			KEY_L:
				_load_doc()
				status = "Reloaded stances.json"
			KEY_ENTER, KEY_KP_ENTER: _save()
	queue_redraw()


## Writes stances.json the way it's laid out by hand: the note, then one line per stance.
func _save() -> void:
	var lines := ["{", "\t\"_note\": " + JSON.stringify(doc["_note"]) + ","]
	var names := STANCE_ORDER.duplicate()
	for n in doc:
		if n != "_note" and not n in names:
			names.append(n)
	for i in names.size():
		var s: Dictionary = doc[names[i]]
		var parts := []
		for k in KEY_ORDER:
			if s.has(k):
				parts.append("\"%s\": %s" % [k, _num(float(s[k]))])
		for k in s:
			if not k in KEY_ORDER:
				parts.append("\"%s\": %s" % [k, JSON.stringify(s[k])])
		var pad := " ".repeat(maxi(0, 7 - names[i].length()))
		lines.append("\t\"%s\": %s{ %s }%s" % [names[i], pad, ", ".join(parts), "," if i < names.size() - 1 else ""])
	lines.append("}")
	var f := FileAccess.open(str(meta["stances_path"]), FileAccess.WRITE)
	if f == null:
		status = "Couldn't save to " + str(meta["stances_path"])
		return
	f.store_string("\n".join(lines) + "\n")
	f.close()
	saved_doc = doc.duplicate(true)
	dirty = false
	status = "Saved. Tell Claude (or note it in HANDOFF.md) when it's ready to render."


func _num(x: float) -> String:
	if is_equal_approx(x, roundf(x)):
		return str(int(roundf(x)))
	return str(snappedf(x, 0.01))
