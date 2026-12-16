extends Node2D
## The game: Kessler's Reach above, generated levels of the Workings below.
## Left click: walk / attack / pick up / use doors, containers, stairs,
## portals and townsfolk. Hold: keep walking or attacking.
## Shift+click: attack in place. I: inventory. C: character. 1-8: belt.
## Right click: cast the readied pattern (hold to repeat). S: pattern selection.
## Q: quest log. B: pattern book. K: codex. F5-F8: readied-pattern keys (point at one in S to assign).
## Esc: cancel or close panels, else D1's game menu (Save Game, Options, New Game,
## Load Game, Quit). Enter after death: load the last save. Saves happen on
## entering town and on quit. Opened from the front end (ui/menu), which sets
## Launch and SaveGame.path; tests and autoplay set up main themselves.
## F9 (development): drop a random item of level 1-20 at your feet.
## F10 (development): delete the save and start a new game.

const TOWN := 0

var room: Room
var player: Player
var hud: Hud
var ui: UiState
var inventory_panel: InventoryPanel
var character_panel: CharacterPanel
var store_panel: StorePanel
var zahir_panel: ZahirPanel
var stash_panel: StashPanel
var codex_panel: CodexPanel
## The bunk locker: this character's tab and the shared one.
var stash := Stash.new()
var belt_bar: BeltBar
var quest_panel: QuestLogPanel
var automap: Automap
var quests := QuestLog.new()
var director := QuestDirector.new()
var pattern_menu: PatternMenu
var pattern_book: PatternBook
var class_select: ClassSelect
var difficulty_select: DifficultySelect
var game_menu: GameMenu
## Set before the scene enters the tree to skip class selection (tests and harnesses).
var auto_class := ""
## Test harnesses can replay a game: a fixed seed instead of a random one (-1).
var forced_seed := -1
var stores := TownStores.new()
var game_seed: int
var game_rng: GameRng
var loot_rng: GameRng
## Every level visited this game, by dungeon level (0 is the town). They keep their state.
var levels: Dictionary = {}
var deepest := 0
## Dungeon level the recall portal leads back to, or -1.
var portal_dlvl := -1
var _store_visits := 0
## The shaft lift was used after the Avatar died: the choice is showing.
var _lift_pending := false
var _held := false
var _held_target: Monster
## True when the held click started on a monster (keep attacking), false for walking.
var _held_attack := false
## Right button held: cast again whenever the player is free.
var _held_cast := false


func _ready() -> void:
	RenderingServer.set_default_clear_color(Color.BLACK)
	get_tree().auto_accept_quit = false
	get_window().title = MenuStyle.TITLE
	Settings.load_settings()
	_build_ui()
	fade = ScreenFade.new()
	add_child(fade)
	Codex.active = SaveGame.read_codex()
	var launch := Launch.mode
	Launch.mode = ""
	if launch == "new":
		_new_game(Launch.class_id, Launch.hero_name)
	elif SaveGame.exists():
		_load_game(SaveGame.read())
	elif auto_class != "":
		_new_game(auto_class)
	else:
		class_select.visible = true
	# D1 fades in on every game it starts (harnesses with auto_class skip it).
	if room != null and auto_class == "":
		fade.set_black()
		fade.from_black()


## The screen fade (D1 PaletteFadeOut / In; art research L8).
var fade: ScreenFade
var _changing := false


## A level change the player made (stairs, lift, portal): fade to black, go,
## fade back in, the game held still meanwhile. `then` runs on arrival, under
## the black. Harnesses call go_to_level directly and get no fade.
func change_level(dlvl: int, arrival: String, then := Callable()) -> void:
	if _changing:
		return
	_changing = true
	_held = false
	_held_cast = false
	var was_paused := get_tree().paused
	get_tree().paused = true
	await fade.to_black()
	go_to_level(dlvl, arrival)
	if then.is_valid():
		then.call()
	# Building the level is one long frame; let it pass so the fade in isn't
	# swallowed by it in a single step.
	await get_tree().process_frame
	await get_tree().process_frame
	await fade.from_black()
	hud.restart_message()  # the caption lands on the new level, not under the black
	get_tree().paused = was_paused
	_changing = false


## Fades to black, then reloads (Load Game, Enter after death, beginning again).
func _fade_then_reload() -> void:
	if _changing:
		return
	_changing = true
	get_tree().paused = true
	await fade.to_black()
	get_tree().paused = false
	get_tree().reload_current_scene()


## D1 hero creation: the class picked on the selection screen.
func _new_game(class_id: String, hero_name := "") -> void:
	class_select.visible = false
	GameData.difficulty = "descent"
	game_seed = randi() if forced_seed < 0 else forced_seed
	print("ALEPH new game (%s), seed: %d" % [class_id, game_seed])
	game_rng = GameRng.new(game_seed)
	loot_rng = game_rng.derive("dev-loot")
	zahir_panel.rng = game_rng.derive("zahir")
	quests.roll(game_rng.derive("quests"))
	ItemGen.relics_found.clear()
	stash = Stash.new()
	stash.shared = SaveGame.read_shared()
	stash_panel.stash = stash
	var stats := CharacterStats.new(class_id)
	stats.hero_name = hero_name
	_make_player(stats, null)
	_sync_codex()
	stores.update_premium(player.stats.clvl, game_rng.derive("premium"))
	_refresh_town_stock()
	go_to_level(TOWN, "lift")
	hud.show_message("Another one. The only way off this moon is down.")
	# D1 writes a new hero's file at once, so they're on Select Hero from now on.
	save_game()


func _load_game(data: Dictionary) -> void:
	game_seed = int(data["seed"])
	GameData.difficulty = str(data.get("difficulty", "descent"))
	print("ALEPH loaded game (%s), seed: %d" % [GameData.difficulty, game_seed])
	game_rng = GameRng.new(game_seed)
	loot_rng = game_rng.derive("dev-loot")
	zahir_panel.rng = game_rng.derive("zahir")
	ItemGen.relics_found.assign(data.get("relics_found", []))
	stash = Stash.new()
	stash.personal = Stash.grid_from_list(data.get("stash", []))
	stash.shared = SaveGame.read_shared()
	stash_panel.stash = stash
	if data.has("quests"):
		quests.load_dict(data["quests"])
	else:
		quests.roll(game_rng.derive("quests"))
	_make_player(SaveGame.stats_from_dict(data["stats"]), SaveGame.inventory_from_dict(data["inventory"]))
	_sync_codex()
	deepest = int(data["deepest"])
	director.deepest = deepest
	portal_dlvl = int(data.get("portal_dlvl", -1))
	_store_visits = int(data.get("store_visits", 0))
	stores.load_dict(data["stores"])
	stores.update_premium(player.stats.clvl, game_rng.derive("premium:%d" % player.stats.clvl))
	_refresh_town_stock()
	var saved_levels: Dictionary = data["levels"]
	for key: String in saved_levels:
		var level := _create_level(int(key))
		level.load_state(saved_levels[key])
		levels[int(key)] = level
	var here: Array = data["position"]
	go_to_level(int(here[0]), "saved", Vector2i(int(here[1]), int(here[2])))
	if data.get("began_again", false):
		hud.show_message("Another one. %s." % GameData.difficulty_data()["name"])


func _make_player(stats: CharacterStats, inventory: Inventory) -> void:
	player = Player.new()
	player.setup(stats, game_rng.derive("player"))
	if inventory != null:
		player.inventory = inventory
		player.refresh_equipment()
	player.died.connect(func() -> void: _held = false)
	player.leveled_up.connect(func(level: int) -> void:
		Sfx.play("sfx/level_up", null, -4.0)
		stores.update_premium(level, game_rng.derive("premium:%d" % level))
		hud.show_message("Level %d. %d stat points to spend." % [level, player.stats.unspent_points]))
	player.said.connect(func(text: String) -> void: hud.show_message(text))
	player.used_exit.connect(_on_used_exit)
	player.recall_requested.connect(_on_recall_requested)
	player.item_target_requested.connect(func(action: String) -> void:
		ui.begin_item_action(action)
		if not inventory_panel.visible:
			toggle_inventory())
	Story.set_hero(stats)
	ui.player = player
	hud.player = player
	director.quests = quests
	director.player = player
	director.said.connect(hud.show_message)
	director.ending.connect(_play_ending)
	player.picked_up.connect(director.on_picked_up)
	player.talked_to.connect(director.on_talked)


## The world is drawn at true 640x480 (plus a 2-pixel margin) in its own
## viewport, then shown at 2x with nearest-neighbor scaling. The camera moves
## in whole low-res pixels so the art stays crisp; the leftover fraction slides
## the scaled image, which keeps scrolling smooth.
const VIEW_SIZE := Vector2i(640, 480)
const VIEW_MARGIN := 2
## Interface render density: 1 renders it natively at 640x480 like the world
## (the lettering then matches the art's pixel size); 2 would render it at 1280x960.
const UI_DENSITY := 1
const CAMERA_LIFT := Vector2(0, -16)

var world_view: SubViewport
var world_image: TextureRect
var ui_view: SubViewport


## The codex is shared (GDD): a character knows every Hronir any character has
## learned, and what this one learned before the codex existed goes into it.
func _sync_codex() -> void:
	var codex := Codex.active
	if codex == null:
		return
	for id in player.stats.hronir_known:
		codex.note("hronir", id)
	for id: String in codex.found["hronir"]:
		if not id in player.stats.hronir_known:
			player.stats.hronir_known.append(id)
	for id: String in quests.known_monoliths:
		codex.note("monoliths", id)
	for item in player.inventory.all_items():
		codex.note_item(item)


func _build_world_view() -> void:
	world_view = SubViewport.new()
	world_view.size = VIEW_SIZE + Vector2i(VIEW_MARGIN, VIEW_MARGIN) * 2
	world_view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	world_view.snap_2d_transforms_to_pixel = true
	world_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(world_view)
	world_image = TextureRect.new()
	world_image.texture = world_view.get_texture()
	world_image.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	world_image.mouse_filter = Control.MOUSE_FILTER_IGNORE
	world_image.size = Vector2(world_view.size)
	add_child(world_image)


func _process(_delta: float) -> void:
	if player == null or world_view == null or room == null:
		return
	var target := player.visual_position() + CAMERA_LIFT
	var snapped := target.round()
	world_view.canvas_transform = Transform2D(0.0, Vector2(world_view.size) / 2.0 - snapped)
	Sfx.listen_at(target)
	world_image.position = -Vector2(VIEW_MARGIN, VIEW_MARGIN) - (target - snapped)


func _build_ui() -> void:
	_build_world_view()
	ui = UiState.new()
	# The interface is laid out in 640x480 coordinates like the world and
	# renders at UI_DENSITY times that (size_2d_override); at 1 it is native
	# 640x480, shown at 2x like the world. The container is scaled back to
	# cover 640x480 and forwards mouse input to the panels inside it.
	var ui_frame := SubViewportContainer.new()
	ui_frame.stretch = false
	ui_frame.size = Vector2(VIEW_SIZE * UI_DENSITY)
	ui_frame.scale = Vector2.ONE / UI_DENSITY
	ui_frame.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(ui_frame)
	ui_view = SubViewport.new()
	ui_view.transparent_bg = true
	ui_view.size = VIEW_SIZE * UI_DENSITY
	ui_view.size_2d_override = VIEW_SIZE
	ui_view.size_2d_override_stretch = true
	ui_view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	ui_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	ui_frame.add_child(ui_view)
	var layer := CanvasLayer.new()
	ui_view.add_child(layer)
	hud = Hud.new()
	layer.add_child(hud)
	ui.message.connect(hud.show_message)
	belt_bar = BeltBar.new()
	belt_bar.ui = ui
	layer.add_child(belt_bar)
	inventory_panel = InventoryPanel.new()
	inventory_panel.ui = ui
	inventory_panel.visible = false
	layer.add_child(inventory_panel)
	character_panel = CharacterPanel.new()
	character_panel.ui = ui
	character_panel.visible = false
	layer.add_child(character_panel)
	zahir_panel = ZahirPanel.new()
	zahir_panel.ui = ui
	zahir_panel.visible = false
	layer.add_child(zahir_panel)
	ui.open_zahir.connect(_open_zahir)
	stash_panel = StashPanel.new()
	stash_panel.ui = ui
	stash_panel.stash = stash
	stash_panel.visible = false
	layer.add_child(stash_panel)
	store_panel = StorePanel.new()
	store_panel.ui = ui
	store_panel.stores = stores
	store_panel.visible = false
	store_panel.closed.connect(func() -> void:
		if inventory_panel.visible:
			toggle_inventory())
	layer.add_child(store_panel)
	pattern_book = PatternBook.new()
	pattern_book.ui = ui
	pattern_book.visible = false
	layer.add_child(pattern_book)
	var readied := ReadiedButton.new()
	readied.ui = ui
	layer.add_child(readied)
	pattern_menu = PatternMenu.new()
	pattern_menu.ui = ui
	pattern_menu.visible = false
	layer.add_child(pattern_menu)
	readied.pressed.connect(pattern_menu.toggle)
	var buttons := HudButtons.new()
	buttons.ui = ui
	layer.add_child(buttons)
	buttons.pressed.connect(_on_hud_button)
	automap = Automap.new()
	automap.visible = false
	layer.add_child(automap)
	# Under the panels, over the game view (D1 draws the map beneath its panels).
	layer.move_child(automap, hud.get_index())
	quest_panel = QuestLogPanel.new()
	quest_panel.quests = quests
	quest_panel.visible = false
	layer.add_child(quest_panel)
	codex_panel = CodexPanel.new()
	codex_panel.ui = ui
	codex_panel.visible = false
	layer.add_child(codex_panel)
	store_panel.quest_talk = func(npc: Townsperson) -> String: return director.on_talk(npc)
	class_select = ClassSelect.new()
	class_select.visible = false
	class_select.chosen.connect(_new_game)
	layer.add_child(class_select)
	difficulty_select = DifficultySelect.new()
	difficulty_select.chosen.connect(_on_difficulty_chosen)
	layer.add_child(difficulty_select)
	game_menu = GameMenu.new()
	game_menu.chosen.connect(_on_game_menu)
	layer.add_child(game_menu)
	# The interface keeps working while the game menu pauses the world.
	ui_frame.process_mode = Node.PROCESS_MODE_ALWAYS
	world_view.audio_listener_enable_2d = true
	Sfx.setup(world_view, self)
	var overlay := CursorOverlay.new()
	overlay.ui = ui
	layer.add_child(overlay)


## Moves the player to level `dlvl` (0 = town), generating it on the first
## visit. `arrival` says where: "up_stairs", "down_stairs", "lift", "portal",
## or "saved" with an exact tile.
func go_to_level(dlvl: int, arrival: String, saved_tile := Vector2i.ZERO) -> void:
	var from_dungeon := room != null and not room.is_town
	if room != null:
		# The Exo-Golem stays behind and fades (D1 golems don't follow you between levels).
		if player.golem != null and is_instance_valid(player.golem):
			room.vacate(player.golem, player.golem.tile)
			player.golem.queue_free()
			player.golem = null
		room.remove_actor(player)
		room.player = null
		world_view.remove_child(room)
	if not levels.has(dlvl):
		levels[dlvl] = _create_level(dlvl)
	room = levels[dlvl]
	deepest = maxi(deepest, dlvl)
	director.deepest = deepest
	player.null_shell = false  # Null Shell lasts until the level changes
	world_view.add_child(room)
	room.quiet = false
	if from_dungeon or room.dlvl > 0:
		Sfx.play("sfx/stairs" if arrival != "portal" else "sfx/portal", null, -6.0)
	Sfx.ambient("ambient/town" if room.is_town else "ambient/workings")
	room.player = player
	var tile := saved_tile
	match arrival:
		"up_stairs": tile = room.arrival_tile(room.stairs_up)
		"down_stairs": tile = room.arrival_tile(room.stairs_down)
		"lift": tile = room.arrival_points["lift"]
		"portal": tile = room.arrival_tile(room.portal) if room.portal != null else room.arrival_points.get("portal", tile)
	if arrival == "saved" and not room.is_passable(tile) and room.is_town:
		# Saved in a town that has since been rebuilt (or on something solid): come up the lift.
		tile = room.arrival_points["lift"]
	room.add_actor(player, tile)
	player.clear_orders()
	ui.room = room
	automap.room = room
	automap.player = player
	if room.is_town:
		automap.visible = false
	room.relight()
	if room.is_town:
		if from_dungeon:
			_refresh_town_stock()
			director.on_town_arrival()
		hud.show_message(GameData.table("town")["name"])
		save_game()
	else:
		hud.show_message("%s, level %d" % [GameData.tier(dlvl)["name"], dlvl])
		director.on_arrived(room)


func _create_level(dlvl: int) -> Room:
	var new_room := Room.new()
	var level_rng := game_rng.derive("level:%d" % dlvl)
	new_room.codex = quests
	new_room.message.connect(func(text: String) -> void: hud.show_message(text))
	if dlvl == TOWN:
		new_room.build_town(GameData.table("town"), level_rng)
		new_room.talk.connect(_on_talk)
		new_room.open_stash.connect(_open_stash)
		director.attach_town(new_room)
		return new_room
	var tier := GameData.tier(dlvl)
	var layout: LevelLayout
	match tier["generator"]:
		"labs": layout = LabGen.generate(tier, level_rng.derive("layout"))
		"caves": layout = CaveGen.generate(tier, level_rng.derive("layout"))
		"flesh": layout = FleshGen.generate(tier, dlvl, level_rng.derive("layout"))
		_: layout = LevelGen.generate(tier, level_rng.derive("layout"))
	# Quest set pieces depend only on which quests are in this game, so a
	# level regenerates the same from its seed whatever their states.
	var piece_ids := quests.on_level(dlvl)
	# SIGMA guards level 6 in every game (the GDD; D1's Warlord slot). Found logs
	# belong to their level whatever quests are in the game.
	if dlvl == 6:
		piece_ids.push_front("sigma")
	# The Choirmaster is on level 11 in every game; his quest adds the full hall.
	if dlvl == 11 and not quests.is_available("choirmasters_hall"):
		piece_ids.push_front("choirmaster")
	# The Gold Seal serum the Last Marine asks for lies on level 15 (D1's Golden Elixir).
	if dlvl == 15 and quests.is_available("last_marine"):
		piece_ids.append("gold_seal")
	var logs := GameData.table("logs")
	for log_id: String in logs:
		if not log_id.begins_with("_") and int(logs[log_id]["level"]) == dlvl:
			piece_ids.append("log:" + log_id)
	var pieces := SetPieces.plan(layout, piece_ids, level_rng.derive("set_pieces"))
	new_room.build(layout, tier, dlvl, level_rng)
	new_room.populate(level_rng.derive("population"), pieces)
	director.attach_level(new_room)
	return new_room


## The Avatar is dead (GDD ending). A beat for the tissue to still, then the ending.
func _play_ending() -> void:
	# GDD: killing the Avatar unlocks the next difficulty for this character.
	var next := GameData.DIFFICULTIES.find(GameData.difficulty) + 1
	player.stats.difficulty_unlocked = clampi(maxi(player.stats.difficulty_unlocked, next), 0, GameData.DIFFICULTIES.size() - 1)
	save_game()
	await get_tree().create_timer(3.0).timeout
	if not is_inside_tree():
		return
	var ending := Ending.new()
	add_child(ending)
	ending.finished.connect(func() -> void:
		save_game()
		difficulty_select.open(player.stats.difficulty_unlocked, "Not yet"))


## The difficulty picked to begin again on, or "" to keep playing this game
## (from the shaft lift: ride down as usual).
func _on_difficulty_chosen(difficulty: String) -> void:
	if difficulty == "":
		if _lift_pending:
			_lift_pending = false
			change_level(room.dlvl + 1, "up_stairs")
		return
	_lift_pending = false
	begin_again(difficulty)


## GDD: the character carries over with level, gear, stash, codex and the
## Zahir; quests reset and every level is regenerated from a new seed. Written
## as a save and loaded fresh, so it goes through the same path as any load.
func begin_again(difficulty: String) -> void:
	save_game()
	SaveGame.write(SaveGame.fresh_game(SaveGame.read(), difficulty, randi() if forced_seed < 0 else forced_seed + 1))
	_fade_then_reload()


## D1's game menu.
func open_game_menu() -> void:
	game_menu.open(not player.is_alive())
	get_tree().paused = true


func _on_game_menu(action: String) -> void:
	get_tree().paused = false
	match action:
		"save":
			save_game()
			hud.show_message("Game saved.")
		"load":
			# The last save, as D1's Load Game (and Enter after death).
			_fade_then_reload()
		"new_game":
			# D1: back to the main menu, to pick a hero and a game.
			save_game()
			Launch.to_main_menu = true
			get_tree().change_scene_to_file("res://ui/menu/front_end.tscn")
		"quit":
			_quit()


func _refresh_town_stock() -> void:
	_store_visits += 1
	stores.refresh_basic(deepest, game_rng.derive("stock:%d" % _store_visits))


## Levels the player isn't on are outside the tree; free them with the game.
func _exit_tree() -> void:
	# The codex records discoveries, not a hero's progress: keep them even when
	# the game reloads the last save after a death.
	if Codex.active != null and player != null:
		SaveGame.write_codex(Codex.active)
	Codex.active = null
	for level: Room in levels.values():
		if level != room and is_instance_valid(level):
			level.free()


func save_game() -> void:
	if player == null or not player.is_alive():
		return
	var saved_levels := {}
	for dlvl: int in levels:
		saved_levels[str(dlvl)] = levels[dlvl].save_state()
	SaveGame.write({
		"seed": game_seed, "difficulty": GameData.difficulty, "deepest": deepest, "portal_dlvl": portal_dlvl, "store_visits": _store_visits,
		"position": [room.dlvl, player.tile.x, player.tile.y],
		"stats": SaveGame.stats_to_dict(player.stats),
		"inventory": SaveGame.inventory_to_dict(player.inventory),
		"stores": stores.to_dict(),
		"quests": quests.to_dict(),
		"relics_found": ItemGen.relics_found,
		"stash": Stash.grid_to_list(stash.personal),
		"levels": saved_levels,
	})
	SaveGame.write_shared(stash.shared)
	SaveGame.write_codex(Codex.active)


func _quit() -> void:
	save_game()
	get_tree().quit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		_quit()


func _on_used_exit(exit: Fixture) -> void:
	if exit is Portal:
		if exit.destination == "town":
			change_level(TOWN, "portal")
		else:
			# D1: coming back through the portal closes it.
			change_level(portal_dlvl, "portal", func() -> void:
				levels[TOWN].close_portal()
				room.close_portal()
				portal_dlvl = -1)
		return
	var stairs := exit as Stairs
	match stairs.kind:
		Stairs.Kind.DOWN:
			if stairs.target_dlvl > 0:
				# The deepest tier start reached on foot (GDD: levels 5, 9, 13).
				var target := -1
				for d in GameData.table("town")["transit"]["dlvls"]:
					if int(d) <= deepest and GameData.tier_id(int(d)) != "":
						target = int(d)
				if target < 0:
					hud.show_message("The transit lift won't go further than you have. Reach level %d on foot first." % stairs.target_dlvl)
					return
				change_level(target, "up_stairs")
				return
			# The Sleeper sleeps: the shaft lift offers to begin again (GDD).
			if room.is_town and director.flag("avatar_dead"):
				_lift_pending = true
				difficulty_select.open(player.stats.difficulty_unlocked, "Ride down (this game)")
				return
			change_level(room.dlvl + 1, "up_stairs")
		Stairs.Kind.UP:
			change_level(TOWN if room.dlvl == 1 else room.dlvl - 1, "lift" if room.dlvl == 1 else "down_stairs")
		Stairs.Kind.SEALED:
			var why := stairs.sealed_message if stairs.sealed_message != "" else str(GameData.tier(room.dlvl).get("sealed_message", "The way down is sealed."))
			hud.show_message(why)


## A recall beacon, or the Recall pattern (beacon null): a portal home.
func _on_recall_requested(beacon: Item) -> void:
	if room.is_town:
		hud.show_message("The beacon won't lock on up here.")
		return
	if beacon != null:
		player.inventory.remove(beacon)
	if portal_dlvl > 0 and levels.has(portal_dlvl):
		levels[portal_dlvl].close_portal()
	portal_dlvl = room.dlvl
	Sfx.play("sfx/portal", Iso.to_world(player.tile))
	room.open_portal(player.tile, "town")
	levels[TOWN].open_portal(levels[TOWN].arrival_points["portal"], "dungeon")


## The bunk locker: the stash opens on the left, beside the inventory.
func _open_stash() -> void:
	# Once a game, after the Flesh, something is in the bunkhouse first.
	if director.try_visit(player.room):
		return
	if store_panel.visible:
		store_panel.close()
	character_panel.visible = false
	pattern_book.visible = false
	quest_panel.visible = false
	zahir_panel.visible = false
	stash_panel.open()
	if not inventory_panel.visible:
		toggle_inventory()


func _on_talk(npc: Townsperson) -> void:
	character_panel.visible = false
	store_panel.open(npc)
	if not inventory_panel.visible:
		toggle_inventory()


## Right-clicking the Zahir: its box opens on the left, beside the inventory.
func _open_zahir(zahir: Item) -> void:
	if store_panel.visible:
		store_panel.close()
	character_panel.visible = false
	pattern_book.visible = false
	quest_panel.visible = false
	stash_panel.visible = false
	zahir_panel.open(zahir)
	if not inventory_panel.visible:
		toggle_inventory()


## D1's panel buttons do what their keys do.
func _on_hud_button(id: String) -> void:
	match id:
		"char": toggle_character()
		"quests": toggle_quest_log()
		"map": _toggle_map()
		"menu": open_game_menu()
		"inv": toggle_inventory()
		"patterns": toggle_pattern_book()
		"codex": toggle_codex()


func _toggle_map() -> void:
	if not automap.toggle() and room.is_town:
		hud.show_message("No map up here. You know the Reach by heart.")


func toggle_inventory() -> void:
	codex_panel.visible = false
	inventory_panel.visible = not inventory_panel.visible
	if not inventory_panel.visible:
		zahir_panel.visible = false
		stash_panel.visible = false
		ui.hovered_item = null
		ui.stow_cursor()


func toggle_character() -> void:
	if store_panel.visible:
		store_panel.close()
	pattern_book.visible = false
	quest_panel.visible = false
	zahir_panel.visible = false
	stash_panel.visible = false
	codex_panel.visible = false
	character_panel.visible = not character_panel.visible


func toggle_pattern_book() -> void:
	if store_panel.visible:
		store_panel.close()
	character_panel.visible = false
	quest_panel.visible = false
	zahir_panel.visible = false
	stash_panel.visible = false
	codex_panel.visible = false
	pattern_book.visible = not pattern_book.visible


func toggle_quest_log() -> void:
	if store_panel.visible:
		store_panel.close()
	character_panel.visible = false
	pattern_book.visible = false
	zahir_panel.visible = false
	stash_panel.visible = false
	codex_panel.visible = false
	quest_panel.visible = not quest_panel.visible


## The codex (K) takes the whole screen above the belt, so everything else closes.
func toggle_codex() -> void:
	if codex_panel.visible:
		codex_panel.visible = false
		return
	if store_panel.visible:
		store_panel.close()
	if inventory_panel.visible:
		toggle_inventory()
	character_panel.visible = false
	pattern_book.visible = false
	quest_panel.visible = false
	zahir_panel.visible = false
	stash_panel.visible = false
	pattern_menu.visible = false
	codex_panel.open()


## F5-F8: with pattern selection open and a row pointed at, put it on the key
## (D1); otherwise ready what the key holds.
func _hotkey(index: int) -> void:
	var stats := player.stats
	var pointed := pattern_menu.hovered_source()
	if not pointed.is_empty():
		for k in 4:
			if PatternMenu.same(stats.hotkeys[k], pointed):
				stats.hotkeys[k] = {}
		stats.hotkeys[index] = pointed
	elif not stats.hotkeys[index].is_empty():
		stats.selected = stats.hotkeys[index]


## Mouse position in viewport coordinates, taken from input events (so
## scripted test clicks work the same as a real mouse).
var _mouse_screen := Vector2.ZERO


func _input(event: InputEvent) -> void:
	if Settings.handle_key(event):
		get_viewport().set_input_as_handled()
		return
	var mouse_event := event as InputEventMouse
	if mouse_event != null:
		_mouse_screen = mouse_event.position
	# Tab is the automap (D1); take it here, before the interface uses it to move focus.
	var key := event as InputEventKey
	if key != null and key.pressed and not key.echo and player != null:
		match key.keycode:
			KEY_TAB:
				_toggle_map()
				get_viewport().set_input_as_handled()
			KEY_EQUAL, KEY_PLUS, KEY_KP_ADD:
				if automap.visible:
					automap.zoom(1)
			KEY_MINUS, KEY_KP_SUBTRACT:
				if automap.visible:
					automap.zoom(-1)
			KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT:
				if automap.visible:
					var dirs := { KEY_UP: Vector2(0, -1), KEY_DOWN: Vector2(0, 1), KEY_LEFT: Vector2(-1, 0), KEY_RIGHT: Vector2(1, 0) }
					automap.scroll(dirs[key.keycode])
					get_viewport().set_input_as_handled()


func _mouse_world() -> Vector2:
	return world_view.canvas_transform.affine_inverse() * (_mouse_screen - world_image.position)


## Where a world point shows on screen (in 640x480 layout coordinates).
func world_to_screen(world: Vector2) -> Vector2:
	return world_view.canvas_transform * world + world_image.position


func _unhandled_input(event: InputEvent) -> void:
	if player == null:
		return  # still on class selection
	var mouse := event as InputEventMouseButton
	if mouse != null and not mouse.pressed and mouse.button_index == MOUSE_BUTTON_RIGHT:
		_held_cast = false
	if mouse != null and ui_view.gui_get_hovered_control() != null:
		return  # a panel or the belt took this click; the interface layer doesn't mark it handled out here
	if mouse != null and mouse.button_index == MOUSE_BUTTON_RIGHT:
		if mouse.pressed and player.is_alive():
			if ui.is_targeting():
				ui.cancel_targeting()
			elif ui.cursor_item == null:
				_held_cast = true
				_cast_readied()
		return
	if mouse != null and mouse.button_index == MOUSE_BUTTON_LEFT:
		_held = mouse.pressed and player.is_alive() and ui.cursor_item == null and ui.identify_with == null
		if mouse.pressed and player.is_alive():
			if store_panel.visible:
				store_panel.close()
			if ui.identify_with != null:
				ui.identify_with = null
			elif ui.cursor_item != null:
				if ui.cursor_item.is_bound():
					hud.show_message("It won't let go of you.")
				else:
					room.drop_item(ui.cursor_item, player.tile)
					ui.cursor_item = null
			else:
				_issue_order(true, mouse.shift_pressed)
		return
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	match key.keycode:
		KEY_ENTER:
			if not player.is_alive():
				_fade_then_reload()
		KEY_I:
			toggle_inventory()
		KEY_C:
			toggle_character()
		KEY_B:
			toggle_pattern_book()
		KEY_Q:
			toggle_quest_log()
		KEY_K:
			toggle_codex()
		KEY_S:
			pattern_menu.toggle()
		KEY_F5, KEY_F6, KEY_F7, KEY_F8:
			_hotkey(key.keycode - KEY_F5)
		KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8:
			if player.is_alive():
				belt_bar.use_slot(key.keycode - KEY_1)
		KEY_F9:
			var item := ItemGen.generate(ItemGen.pick_base(20, loot_rng), loot_rng.range_int(1, 20), loot_rng)
			room.drop_item(item, player.tile)
		KEY_F10:
			SaveGame.delete()
			get_tree().reload_current_scene()
		KEY_ESCAPE:
			if difficulty_select.visible:
				difficulty_select.visible = false
				_lift_pending = false
			elif ui.is_targeting():
				ui.cancel_targeting()
			elif pattern_menu.visible:
				pattern_menu.visible = false
			elif store_panel.visible:
				store_panel.close()
			elif zahir_panel.visible:
				zahir_panel.visible = false
			elif stash_panel.visible:
				stash_panel.visible = false
			elif codex_panel.visible:
				codex_panel.visible = false
			elif inventory_panel.visible or character_panel.visible or pattern_book.visible or quest_panel.visible:
				if inventory_panel.visible:
					toggle_inventory()
				character_panel.visible = false
				pattern_book.visible = false
				quest_panel.visible = false
			else:
				open_game_menu()


func _physics_process(_delta: float) -> void:
	if player == null or room == null:
		return
	_update_hover()
	ui.aim_tile = _aim_tile()
	if room.dark_sight_ticks > 0:
		room.dark_sight_ticks -= 1
	director.tick(room)
	player.keep_attacking = _held
	if _held_cast and player.is_alive() and player.state == Actor.State.IDLE and not player.is_casting():
		_cast_readied()
	if _held and player.is_alive() and not Input.is_key_pressed(KEY_SHIFT):
		_issue_order(false, false)
	room.update_light(player.tile)


## Where a pattern aims: the monster under the cursor, else the tile.
func _aim_tile() -> Vector2i:
	if hud.hovered != null and hud.hovered.is_alive():
		return hud.hovered.tile
	return Iso.to_tile(_mouse_world())


## Right-click: cast the readied pattern at the cursor.
func _cast_readied() -> void:
	var selected: Dictionary = player.stats.selected
	var problem := "Nothing readied. Press S." if selected.is_empty() else player.cast_problem(selected)
	if problem != "":
		_held_cast = false
		hud.show_message(problem)
		return
	player.order_cast(selected, _aim_tile())


## What the cursor points at: a monster first, then a floor item, then a fixture.
func _update_hover() -> void:
	var point := _mouse_world()
	_layout_ground_labels()
	var labelled := _ground_label_at(_mouse_screen)
	hud.hovered = room.monster_at_point(point) if labelled == null else null
	hud.hovered_ground = labelled if labelled != null else (room.ground_item_at_point(point) if hud.hovered == null else null)
	hud.hovered_fixture = room.fixture_at_point(point) if hud.hovered == null and hud.hovered_ground == null else null
	# The item pointed at shows a yellow outline.
	if _outlined != hud.hovered_ground:
		if _outlined != null and is_instance_valid(_outlined):
			_outlined.set_highlight(false)
		_outlined = hud.hovered_ground
		if _outlined != null:
			_outlined.set_highlight(true)


var _outlined: GroundItem


## Hold Alt: every visible item on the ground gets its name in a label above
## it (pushed up so labels don't overlap); pointing at one picks that item.
func _layout_ground_labels() -> void:
	hud.ground_labels.clear()
	if not Input.is_key_pressed(KEY_ALT) or not player.is_alive():
		return
	var nodes: Array = room.ground_items().filter(func(n: GroundItem) -> bool: return n.visible)
	nodes.sort_custom(func(a: GroundItem, b: GroundItem) -> bool: return a.position.y > b.position.y)
	var placed: Array[Rect2] = []
	for node: GroundItem in nodes:
		var text := node.item.display_name()
		var w := UiFont.at(11).get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x + 8
		var at := world_to_screen(node.position) + Vector2(-w / 2.0, -34)
		var r := Rect2(at.round(), Vector2(roundf(w), 14))
		var tries := 0
		while placed.any(func(p: Rect2) -> bool: return p.intersects(r)) and tries < 30:
			r.position.y -= 15
			tries += 1
		placed.append(r)
		hud.ground_labels.append({ "node": node, "rect": r, "text": text, "color": node.item.name_color() })


func _ground_label_at(screen: Vector2) -> GroundItem:
	for label in hud.ground_labels:
		if label["rect"].has_point(screen) and is_instance_valid(label["node"]):
			return label["node"]
	return null


func _issue_order(first_click: bool, shift: bool) -> void:
	if first_click:
		_update_hover()  # judge the click by where the cursor is now, not last frame
	var mouse_tile := Iso.to_tile(_mouse_world())
	if shift:
		player.order_attack_in_place(mouse_tile)
		return
	if first_click:
		_held_target = hud.hovered
		_held_attack = _held_target != null
		if _held_target == null and hud.hovered_ground != null:
			player.order_pickup(hud.hovered_ground)
			_held = false
			return
		if _held_target == null and hud.hovered_fixture != null:
			player.order_interact(hud.hovered_fixture)
			_held = false
			return
	# D1 repeats the held action on whatever is under the cursor: an attack
	# moves on to the next monster you point at once the first one dies.
	if _held_attack:
		if hud.hovered != null:
			_held_target = hud.hovered
		if _held_target != null and _held_target.is_alive():
			player.order_attack(_held_target)
	else:
		player.order_move(mouse_tile)
