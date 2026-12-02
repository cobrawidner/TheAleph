extends Node
## Opens the codex in the running game (its own save and codex files) with
## some kills and lore recorded, and saves user://codex_shot_<tab>.png for the
## bestiary at two stages, logs, people and relics. Not headless.
##   <godot> --path . res://tests/codex_shot.tscn

var main: Node
var _ticks := 0
const SHOTS := [["bestiary", 2, "bestiary_unique"], ["bestiary", 6, "bestiary"], ["logs", 0, "logs"], ["people", 1, "people"], ["relics", 0, "relics"]]


func _ready() -> void:
	SaveGame.path = "user://saves/codex_shot.json"
	SaveGame.delete()
	main = load("res://world/main.tscn").instantiate()
	main.auto_class = "marine"
	add_child(main)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	if _ticks == 10:
		var c: Codex = Codex.active
		c.kills["husk"] = 260
		c.kills["scuttler"] = 120
		c.kills["drill_thrall"] = 30
		c.kills["snapper"] = 3
		c.kills["quartermaster"] = 1
		c.kills["specimen"] = 140
		for id in ["halcyon_entry", "halcyon_date", "varga_office", "survey_camp"]:
			c.note("logs", id)
		c.hear("Mags Delaney, Canteen", QuestLog.line("mags_foreman"))
		c.hear("Mags Delaney, Canteen", QuestLog.line("mags_t2"))
		c.hear("ARCHIVE", Codex.data()["archive"][0]["text"])
		c.hear("Corporal Dunn", QuestLog.line("dunn_halcyon"))
		c.note("relics", "the_vow")
		c.note("relics", "the_last_bell")
	var i := (_ticks - 20) / 15
	if _ticks >= 20 and (_ticks - 20) % 15 == 0 and i < SHOTS.size():
		main.codex_panel.open(SHOTS[i][0])
		var rows: Array = main.codex_panel._rows
		for r in rows.size():
			if not rows[r].get("header", false) and rows[r]["text"] != "???":
				main.codex_panel.select(r)
				break
		if SHOTS[i][0] == "bestiary":
			var want := "quartermaster" if SHOTS[i][2] == "bestiary_unique" else "specimen"
			for r in rows.size():
				if rows[r].get("id", "") == want:
					main.codex_panel.select(r)
					main.codex_panel._scroll = clampi(r - 5, 0, maxi(rows.size() - main.codex_panel.visible_rows(), 0))
	if _ticks >= 28 and (_ticks - 28) % 15 == 0 and (_ticks - 28) / 15 < SHOTS.size():
		var name: String = SHOTS[(_ticks - 28) / 15][2]
		get_viewport().get_texture().get_image().save_png("user://codex_shot_%s.png" % name)
		print("saved user://codex_shot_%s.png" % name)
	if _ticks == 28 + 15 * SHOTS.size():
		main.queue_free()
		await get_tree().process_frame
		SaveGame.delete()
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.shared_path()))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SaveGame.codex_path()))
		get_tree().quit()
