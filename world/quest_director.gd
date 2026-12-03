class_name QuestDirector
extends RefCounted
## Runs the Workings quests (D1's first-tier quests) on top of the QuestLog:
## who starts them, what finishes them, the townsfolk's quest lines, rewards.
##   The Quartermaster (D1 Butcher): the dying miner by the lift starts it; killing him ends it.
##   The Foreman (D1 Skeleton King): Mags starts it; killing him ends it.
##   Feed Line (D1 Poisoned Water): Dr. Reyes starts it; clearing the fouled room ends it; she pays.
##   The Canteen Sign (D1 Ogden's Sign): Mags starts it; Chitterjaw guards the sign; Mags pays.
##   The Weak One (D1 Gharbad): starts when it first talks; ends when it dies.
## Halcyon Labs (Tier 2):
##   SIGMA (always on level 6): killing it lifts the lockdown and unseals its vault.
##   SIGMA's Vault (D1 Chamber of Bone): the vault's Void Bolt data-core ends it.
##   The Fold (always): taking the Zahir from its pedestal ends it.
##   Core Sample (D1 Magic Rock): Bram asks; bring him the pure crystal for a relic ring.
##   Dunn's Squad (D1 Valor): Dunn asks (or a recorder is found); three recorders open
##     Hale's sealed room; taking his plate ends it.
##   Blind Wing (D1 Halls of the Blind): starts on entering level 7; the sigil at its end ends it.
##   The Mad Archivist (D1 Zhar): starts when he talks; ends when he dies.
##   The Last Marine (D1 Lachdanan): starts when he talks; the Gold Seal serum (on level 15)
##     lets him die; he leaves his helmet.
## The Dreaming Flesh (Tier 4):
##   Varga's Ritual (D1 Lazarus, always): starts on level 15; the way down stays shut until she dies.
##   The Sleeper's Avatar (D1 Diablo, always): starts on level 16; tearing out the three nerve
##     clusters (D1's levers) unseals its chamber; its death is the ending.
## The theme (experiencers' accounts, under the Aleph): the game knew the hero
## before they came (Story.fill, the Halcyon roster log, ARCHIVE's file), time
## goes missing (slips on coming up to town), the codex holds notes in the
## hero's hand written before they happen (recollections), the Sleeper speaks
## without words, the town stops wanting to hear it, and once a game something
## stands in the bunkhouse (try_visit).
## Story flags (GDD beats: t2_entered, zahir_found, reyes_pod_seen, t2_complete, ...)
## live in quests.vars["story"]; found logs set them.

signal said(text: String)
## The Avatar is dead: main plays the ending.
signal ending

var quests: QuestLog
var player: Player
## Deepest dungeon level reached (Mags only mentions her sign once you've seen level 3).
var deepest := 0
## Lines waiting their turn behind the level's name, one every few seconds.
var _pending: Array[String] = []
var _pending_wait := 0


func _rng() -> GameRng:
	return player.rng


# --- levels ---------------------------------------------------------------------

## Hooks up a freshly made dungeon level and brings it in line with the quest states.
func attach_level(room: Room) -> void:
	for quest: String in room.set_pieces:
		for monster: Monster in room.set_pieces[quest]["monsters"]:
			monster.killed.connect(_on_killed.bind(quest))
	room.key_handler = _try_key
	room.log_read.connect(func(t: Terminal) -> void:
		Codex.record("logs", t.log_id)
		var flag: String = t.data().get("flag", "")
		if flag != "":
			set_flag(flag)
		# Some logs teach a Hronir (GDD: learned from logs, data-cores and ARCHIVE).
		var teaches: String = t.data().get("teaches_hronir", "")
		if teaches != "" and player != null:
			player.learn_hronir(teaches))
	if room.dlvl >= 5:
		set_flag("t1_complete")
	if room.set_pieces.has("the_fold"):
		quests.start("the_fold")
	if room.set_pieces.has("blind_wing"):
		quests.start("blind_wing")
	if room.dlvl >= 9:
		set_flag("t2_complete")
	if room.set_pieces.has("choirmasters_hall"):
		quests.start("choirmasters_hall")
	if room.dlvl >= 13:
		set_flag("t4_entered")
	if room.set_pieces.has("vargas_ritual"):
		quests.start("vargas_ritual")
		if not flag("varga_dead") and room.stairs_down != null:
			room.stairs_down.kind = Stairs.Kind.SEALED
			room.stairs_down.label = "Grown shut"
			room.stairs_down.sealed_message = QuestLog.line("fifteen_sealed")
	if room.set_pieces.has("sleepers_avatar"):
		quests.start("sleepers_avatar")
		for f in room.fixtures():
			if f is NerveCluster:
				f.torn.connect(_on_nerve_torn.bind(room))
	room.monster_died.connect(_on_any_death)
	if room.set_pieces.has("feed_line") and quests.is_done("feed_line"):
		room.clear_tint()
	if room.set_pieces.has("canteen_sign"):
		var monsters: Array = room.set_pieces["canteen_sign"]["monsters"]
		var chief: Monster = monsters[0] if not monsters.is_empty() else null
		if chief != null and chief.talk_state > 0:
			for i in range(1, monsters.size()):
				monsters[i].hold()


## Hooks up the town: the dying miner only lies by the lift if his quest is in this game (D1).
func attach_town(room: Room) -> void:
	var miner := _townsperson(room, "miner")
	if miner == null:
		return
	if not quests.is_available("quartermaster"):
		room.remove_fixture(miner)
	elif quests.get_var("quartermaster", "miner_dead", false):
		miner.dead = true


func _townsperson(room: Room, id: String) -> Townsperson:
	for f in room.fixtures():
		if f is Townsperson and f.data["id"] == id:
			return f
	return null


# --- events -----------------------------------------------------------------------

func _on_killed(monster: Monster, quest: String) -> void:
	match quest:
		"quartermaster", "foreman", "weak_one", "mad_archivist":
			if monster.is_unique():
				quests.finish(quest)
		"choirmaster", "choirmasters_hall":
			if monster.is_unique():
				set_flag("choirmaster_dead")
				quests.finish("choirmasters_hall")
		"vargas_ritual":
			if monster.monster_id == "varga":
				set_flag("varga_dead")
				quests.finish("vargas_ritual")
				said.emit(QuestLog.line("varga_dead"))
				_recollect("rec_eye")
				var down := monster.room.stairs_down
				if down != null and down.kind == Stairs.Kind.SEALED:
					down.kind = Stairs.Kind.DOWN
					down.label = "Stairs down to level %d" % (monster.room.dlvl + 1)
					down.sealed_message = ""
					down.queue_redraw()
		"sleepers_avatar":
			if monster.monster_id == "avatar":
				set_flag("avatar_dead")
				quests.finish("sleepers_avatar")
				said.emit(QuestLog.line("avatar_dead"))
				ending.emit()
		"sigma":
			if monster.is_unique():
				set_flag("sigma_dead")
				monster.room.unlock_set_piece("sigmas_vault")
				quests.start("sigmas_vault")
				said.emit(QuestLog.line("sigma_down"))
		"feed_line":
			var room := monster.room
			var left := (room.set_pieces["feed_line"]["monsters"] as Array).filter(func(m: Monster) -> bool: return m.is_alive())
			if left.is_empty() and not quests.is_done("feed_line"):
				quests.finish("feed_line")
				room.clear_tint()
				said.emit("Somewhere a pump coughs, then runs clean.")


## A talking monster was spoken to: the Weak One and Chitterjaw start their quests (D1).
func on_talked(monster: Monster) -> void:
	match monster.data.get("talk", ""):
		"weak_one": quests.start("weak_one")
		"chief": quests.start("canteen_sign")
		"archivist": quests.start("mad_archivist")
		"marine":
			quests.start("last_marine")
			if monster.talk_state == 31:
				# D1 Lachdanan drinks the elixir and dies, leaving the Veil of Steel.
				var serum := _carried("gold_seal")
				if serum != null:
					player.inventory.remove(serum)
				quests.finish("last_marine")
				monster.talk_state = 0
				monster.start_dying()
				monster.killed.emit(monster)


## The bestiary counts every kill (allies aside). A completed entry says so.
func _count_kill(monster: Monster) -> void:
	if Codex.active == null or monster.owner_player != null or monster.data.get("ai", "") == "golem":
		return
	if Codex.active.record_kill(monster.monster_id) == 4 and not monster.is_unique():
		var family: Dictionary = Codex.data()["families"].get(monster.data.get("family", ""), {})
		said.emit("Codex entry complete: %s. You strike %s %d%% harder." % [monster.data["name"],
			family.get("name", "its kind"), int(Codex.data()["complete_bonus_percent"])])


## Picking up Mags's sign sets Chitterjaw's gang on the thief.
func on_picked_up(item: Item) -> void:
	Codex.record_item(item)
	match item.base_id:
		"zahir":
			if quests.finish("the_fold"):
				set_flag("zahir_found")
				said.emit(QuestLog.line("fold_taken"))
			return
		"squad_recorder":
			quests.start("dunns_squad")
			return
		"fungal_sample":
			quests.start("cranes_request")
			return
		"power_coil":
			quests.start("forge_coil")
			return
	match item.relic_id:
		"dunns_plate": quests.finish("dunns_squad")
		"night_lens": quests.finish("blind_wing")
	if item.is_data_core() and item.pattern == "void_bolt" and quests.is_active("sigmas_vault"):
		quests.finish("sigmas_vault")
	if item.base_id != "canteen_sign":
		return
	quests.start("canteen_sign")
	var room := player.room
	if room != null and room.set_pieces.has("canteen_sign"):
		for monster: Monster in room.set_pieces["canteen_sign"]["monsters"]:
			if monster.is_alive():
				if monster.talk_state == 99:
					monster.release()
				else:
					monster.turn_hostile()


## Crane's gland (D1's brain): once he asks, the next Choir Acolyte killed drops one.
func _on_any_death(monster: Monster) -> void:
	_count_kill(monster)
	if quests.get_var("cranes_request", "gland_wanted", false) and not quests.get_var("cranes_request", "gland_dropped", false) \
			and monster.data.get("family", "") == "choir_acolytes":
		quests.set_var("cranes_request", "gland_dropped", true)
		monster.room.drop_item(ItemGen.make_plain("choir_gland", _rng()), monster.tile)


## Every tick: the Threshold on level 12 notices the player once (GDD), and in
## town the dying miner dies once the player walks away after talking (D1).
func tick(room: Room) -> void:
	if not _pending.is_empty():
		_pending_wait -= 1
		if _pending_wait <= 0:
			var text: String = _pending.pop_front()
			said.emit(text)
			_pending_wait = _gap(text)
	if room.dim_ticks > 0:
		room.dim_ticks -= 1
		if room.dim_ticks == 0:
			room.relight()
	if not room.is_town and room.dlvl == 12 and not flag("t3_complete") and room.stairs_down != null \
			and maxi(absi(player.tile.x - room.stairs_down.tile.x), absi(player.tile.y - room.stairs_down.tile.y)) <= 7:
		set_flag("t3_complete")
		room.dim_ticks = 3 * int(GameData.combat()["ticks_per_second"])
		room.relight()
		Sfx.play("sfx/boss_pa", null, 4.0)
		said.emit(QuestLog.line("threshold"))
		_recollect("rec_varga")
		return
	if not room.is_town or not quests.get_var("quartermaster", "miner_talked", false) \
			or quests.get_var("quartermaster", "miner_dead", false):
		return
	var miner := _townsperson(room, "miner")
	if miner != null and maxi(absi(player.tile.x - miner.tile.x), absi(player.tile.y - miner.tile.y)) > 5:
		miner.dead = true
		miner.queue_redraw()
		quests.set_var("quartermaster", "miner_dead", true)


## A nerve cluster on level 16 was torn out; the last of the three opens the Avatar's chamber.
func _on_nerve_torn(_cluster: NerveCluster, room: Room) -> void:
	for f in room.fixtures():
		if f is NerveCluster and not f.is_torn:
			return
	room.unlock_set_piece("sleepers_avatar")
	said.emit(QuestLog.line("nerves_open"))


## A sealed door was tried. Hale's room opens for three squad recorders (D1 Valor's
## blood stones); SIGMA's vault only opens when SIGMA dies.
func _try_key(door: Door, p: Player) -> bool:
	if door.key_quest != "dunns_squad":
		return false
	var recorders := p.inventory.all_items().filter(func(i: Item) -> bool: return i.base_id == "squad_recorder")
	if recorders.size() < 3:
		return false
	for i in 3:
		p.inventory.remove(recorders[i])
	p.room.unlock_set_piece("dunns_squad")
	quests.start("dunns_squad")
	said.emit(QuestLog.line("recorders_open"))
	return true


func flag(id: String) -> bool:
	return quests.get_var("story", id, false)


func set_flag(id: String) -> void:
	quests.set_var("story", id, true)


## A one-time line: true the first time `key` is asked for.
func _once(key: String) -> bool:
	if quests.get_var("story", "said_" + key, false):
		return false
	quests.set_var("story", "said_" + key, true)
	return true


# --- townsfolk --------------------------------------------------------------------

## What a townsperson says about quests right now, or "" for their usual line.
## Starting and rewarding happen here.
func on_talk(npc: Townsperson) -> String:
	match npc.data["id"]:
		"miner":
			if npc.dead:
				return QuestLog.line("miner_dead")
			quests.set_var("quartermaster", "miner_talked", true)
			if quests.start("quartermaster") or quests.is_active("quartermaster"):
				return QuestLog.line("miner_give")
			return QuestLog.line("miner_plain")
		"mags":
			var sign := _carried("canteen_sign")
			if sign != null and quests.is_available("canteen_sign") and not quests.is_done("canteen_sign"):
				player.inventory.remove(sign)
				quests.finish("canteen_sign")
				_give(ItemGen.make_relic("night_shift_cap", _rng()))
				return QuestLog.line("mags_sign_return")
			if quests.is_done("foreman") and not quests.get_var("foreman", "thanked", false):
				quests.set_var("foreman", "thanked", true)
				return QuestLog.line("mags_foreman_done")
			if quests.start("foreman"):
				return QuestLog.line("mags_foreman")
			if deepest >= 3 and quests.start("canteen_sign"):
				return QuestLog.line("mags_sign")
			if flag("zahir_found") and _once("mags_lost_time"):
				return QuestLog.line("mags_lost_time")
			if flag("t4_entered") and _once("mags_t4"):
				return QuestLog.line("mags_t4")
			if flag("t3_complete") and _once("mags_t3"):
				return QuestLog.line("mags_t3")
			if flag("t1_complete") and _once("mags_t2"):
				return QuestLog.line("mags_t2")
		"fabricator":
			var crystal := _carried("pure_crystal")
			if crystal != null and quests.is_available("core_sample") and not quests.is_done("core_sample"):
				player.inventory.remove(crystal)
				quests.finish("core_sample")
				_give(ItemGen.make_relic("lattice_band", _rng()))
				return QuestLog.line("bram_crystal_done")
			if deepest >= 5 and quests.start("core_sample"):
				return QuestLog.line("bram_crystal")
			var coil := _carried("power_coil")
			if coil != null and quests.is_available("forge_coil") and not quests.is_done("forge_coil"):
				player.inventory.remove(coil)
				quests.finish("forge_coil")
				_give(ItemGen.make_relic("brams_edge", _rng()))
				return QuestLog.line("bram_coil_done")
			if deepest >= 10 and quests.start("forge_coil"):
				return QuestLog.line("bram_coil")
		"dunn":
			if quests.is_done("dunns_squad") and _once("dunn_done"):
				return QuestLog.line("dunn_squad_done")
			if deepest >= 5 and quests.start("dunns_squad"):
				return QuestLog.line("dunn_squad")
			if flag("t1_complete") and _once("dunn_halcyon"):
				return QuestLog.line("dunn_halcyon")
			if flag("t4_entered") and _once("dunn_t4"):
				return QuestLog.line("dunn_t4")
			if flag("t3_complete") and _once("dunn_t3"):
				return QuestLog.line("dunn_t3")
		"crane":
			var sample := _carried("fungal_sample")
			if sample != null and quests.is_available("cranes_request") and not quests.get_var("cranes_request", "gland_wanted", false):
				player.inventory.remove(sample)
				quests.start("cranes_request")
				quests.set_var("cranes_request", "gland_wanted", true)
				return QuestLog.line("crane_fungus_done")
			if deepest >= 9 and quests.start("cranes_request"):
				return QuestLog.line("crane_fungus")
			if flag("t3_complete") and _once("crane_t3"):
				return QuestLog.line("crane_t3")
			if flag("t2_complete") and _once("crane_t2"):
				return QuestLog.line("crane_t2")
		"archive":
			return _archive_talk()
		"ama":
			if flag("t2_entered") and _once("ama_t2"):
				return QuestLog.line("ama_t2")
			if flag("t4_entered") and _once("ama_t4"):
				return QuestLog.line("ama_t4")
		"medic":
			var gland := _carried("choir_gland")
			if gland != null and quests.is_available("cranes_request") and not quests.is_done("cranes_request"):
				player.inventory.remove(gland)
				quests.finish("cranes_request")
				_give(ItemGen.make_plain("clear_serum", _rng()))
				return QuestLog.line("reyes_gland")
			if flag("reyes_pod_seen") and _once("reyes_pod"):
				return QuestLog.line("reyes_pod")
			if flag("zahir_found") and _once("reyes_lost_time"):
				return QuestLog.line("reyes_lost_time")
			if flag("t4_entered") and _once("reyes_t4"):
				return QuestLog.line("reyes_t4")
			if quests.is_done("feed_line") and not quests.get_var("feed_line", "rewarded", false):
				quests.set_var("feed_line", "rewarded", true)
				_give(ItemGen.make_relic("filtration_loop", _rng()))
				return QuestLog.line("medic_feed_line_done")
			if quests.start("feed_line"):
				return QuestLog.line("medic_feed_line")
	return ""


## ARCHIVE (GDD: tells lore about quest items; teaches Hronir and recipes):
## the first line in codex.json "archive" whose condition holds and that it
## hasn't said this game. What it teaches goes in the shared codex.
func _archive_talk() -> String:
	for entry: Dictionary in Codex.data()["archive"]:
		var when: Dictionary = entry["when"]
		var ok := true
		if when.has("flag"):
			ok = flag(when["flag"])
		if when.has("carrying"):
			ok = ok and _carried(when["carrying"]) != null
		if when.has("deepest"):
			ok = ok and deepest >= int(when["deepest"])
		if not ok or not _once(entry["id"]):
			continue
		if entry.has("teaches_hronir") and player != null:
			player.learn_hronir(entry["teaches_hronir"])
		if entry.has("teaches_recipe") and Codex.active != null and Codex.active.note("recipes", entry["teaches_recipe"]):
			said.emit("Codex: Zahir recipe recorded (%s)." % Zahir.recipe_name(entry["teaches_recipe"]))
		return Story.fill(entry["text"])
	return ""


## The player has just arrived on a dungeon level (its name is on screen).
func on_arrived(room: Room) -> void:
	if room.dlvl >= 5:
		_recollect("rec_fold")
	if room.dlvl >= 9:
		_recollect("rec_threshold")
	if room.dlvl >= 13 and _once("flesh_entered"):
		_later(QuestLog.line("flesh_entered"))
	if room.dlvl == 16 and _once("avatar_level"):
		_later(QuestLog.line("avatar_level"))


## Up in town from the dungeon: time went missing down there (once each).
func on_town_arrival() -> void:
	if flag("zahir_found") and _once("slip_fold"):
		_later(QuestLog.line("slip_fold"))
	elif flag("t3_complete") and _once("slip_threshold"):
		_later(QuestLog.line("slip_threshold"))


## A recollection (logs.json kind "recollection"): a note in the hero's own
## hand about what hasn't happened yet. Goes in the codex; said once a game.
func _recollect(id: String) -> void:
	if not _once("rec_" + id):
		return
	Codex.record("logs", id)
	_later(QuestLog.line("recollection"))


## Once a game, after the Flesh: the first use of the bunk locker finds
## someone very tall standing in the bunkhouse. The lights drop, the hero
## can't move for two seconds, then no one is there (ARCHIVE has no record).
## True if it happened; the stash stays shut this time.
func try_visit(room: Room) -> bool:
	if room == null or not room.is_town or player == null or not flag("t4_entered") or flag("visited"):
		return false
	var spot := _visit_spot(room)
	if spot == Vector2i(-1, -1):
		return false
	set_flag("visited")
	var tps := int(GameData.combat()["ticks_per_second"])
	var visitor := Visitor.new()
	visitor.position = Iso.to_world(spot)
	room.entities.add_child(visitor)
	visitor.face(player.tile - spot)
	room.dim_ticks = 3 * tps
	room.relight()
	player.hold(2 * tps)
	Sfx.play("sfx/monolith", visitor.position, -4.0)
	said.emit(QuestLog.line("bunk_visit"))
	return true


## A lit, empty floor tile 2-3 steps from the hero, in the open, toward the bunkhouse corner.
func _visit_spot(room: Room) -> Vector2i:
	var best := Vector2i(-1, -1)
	for dy in range(-3, 4):
		for dx in range(-3, 4):
			var t := player.tile + Vector2i(dx, dy)
			if maxi(absi(dx), absi(dy)) < 2 or not room.is_passable(t) or room.occupant(t) != null \
					or room.fixture_at(t) != null or room.shade_at(t) <= 0.0:
				continue
			# In the open, so it stands clear of walls and props in plain sight.
			if not Iso.DIRECTIONS.all(func(d: Vector2i) -> bool: return room.is_passable(t + d)):
				continue
			if best == Vector2i(-1, -1) or t.x + t.y < best.x + best.y:
				best = t
	return best


## Queues a line to show after whatever is on screen now.
func _later(text: String) -> void:
	if text == "":
		return
	if _pending.is_empty():
		_pending_wait = _gap()
	_pending.append(text)


## The next line waits until `showing` (a HUD message, 3 s or more) has had its time.
func _gap(showing := "") -> int:
	return int((Hud.message_seconds(showing) + 0.2) * float(GameData.combat()["ticks_per_second"]))


func _carried(base_id: String) -> Item:
	for item in player.inventory.all_items():
		if item.base_id == base_id:
			return item
	return null


## A reward goes into the pack, or at the player's feet if it's full.
func _give(item: Item) -> void:
	if not player.inventory.auto_place(item):
		player.room.drop_item(item, player.tile)
