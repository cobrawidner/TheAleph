class_name UiState
extends RefCounted
## State the item screens share: the item on the cursor, an Analysis scan
## waiting for a target, and what the mouse is pointing at.

signal message(text: String)
## Right-clicking the Zahir opens its box.
signal open_zahir(zahir: Item)

var player: Player
var room: Room
## The item picked up with the mouse, or null.
var cursor_item: Item
## An Analysis scan waiting for the player to click an item, or null.
var identify_with: Item
## The item under the mouse in any panel (for the tooltip), or null.
var hovered_item: Item
## A cast pattern or skill waiting for the player to click an item:
## "analyze", "repair" or "recharge" ("" when none).
var item_action := ""
## The world tile under the mouse, kept current by main (scrolls aim there).
var aim_tile := Vector2i.ZERO


## True while a click on an item is meant for a scan, Analyze, Field Repair or Recharge.
func is_targeting() -> bool:
	return identify_with != null or item_action != ""


func cancel_targeting() -> void:
	identify_with = null
	item_action = ""


func inventory() -> Inventory:
	return player.inventory


## Right-click on a carried item: inject it, read it, cast it, or start aiming a scan.
func use(item: Item) -> void:
	if item.is_zahir():
		open_zahir.emit(item)
		return
	if item.is_data_core():
		player.read_data_core(item)
		return
	if not item.is_usable():
		return
	if item.is_scroll():
		if not player.stats.meets_requirements(item):
			message.emit("I need more magic to read this.")
			return
		player.cast_scroll(item, aim_tile)
		return
	if item.base()["use"] == "identify":
		identify_with = item
		message.emit("Click an item to analyze it.")
	else:
		player.use_item(item)


## A click on an item while targeting: finishes a scan, Analyze, Field
## Repair or Recharge. Returns true if the click was used.
func target_item(target: Item) -> bool:
	if identify_with != null:
		return try_identify(target)
	if item_action == "":
		return false
	var action := item_action
	item_action = ""
	if target == null:
		return true
	if action == "analyze":
		if target.needs_identify():
			target.identified = true
			Codex.record_item(target)
			player.refresh_equipment()
			message.emit(target.display_name())
	elif not player.use_skill_on(action, target):
		message.emit("Nothing to do to that.")
	return true


## Starts waiting for an item click after a pattern or skill was cast.
func begin_item_action(action: String) -> void:
	identify_with = null
	item_action = action
	message.emit({ "analyze": "Click an item to analyze it.", "repair": "Click an item to repair it.",
		"recharge": "Click a psi-staff to recharge it." }.get(action, ""))


## Finishes an Analysis scan on `target`. Returns true if the click was used.
func try_identify(target: Item) -> bool:
	if identify_with == null:
		return false
	if target != null and target.needs_identify():
		target.identified = true
		Codex.record_item(target)
		inventory().remove(identify_with)
		message.emit(target.display_name())
	identify_with = null
	return true


## Puts the cursor item back somewhere: the inventory, else the floor.
func stow_cursor() -> void:
	if cursor_item == null:
		return
	if not inventory().auto_place(cursor_item):
		if cursor_item.is_bound():
			message.emit("It won't let go of you.")
			return  # the Zahir stays on the cursor until there's room
		room.drop_item(cursor_item, player.tile)
	cursor_item = null


## D2 socketing: the shard on the cursor goes into `target`'s next free socket
## and is gone; equipped or carried, the item's bonuses update at once.
func socket_cursor_into(target: Item) -> bool:
	if not target.add_shard(cursor_item):
		return false
	cursor_item = null
	Sfx.play("sfx/container_open", player.position, -6.0)
	# The last glyph in place: a learned Hronir forms (D2 runewords).
	if Hronir.form(target, player.stats.hronir_known):
		message.emit("It becomes %s." % target.display_name())
	player.refresh_equipment()
	return true


## Equips the cursor item into `slot` if it can go there.
func equip_cursor(slot: String) -> void:
	var item := cursor_item
	var inv := inventory()
	if not inv.slot_accepts(slot, item):
		return
	if not player.stats.meets_requirements(item):
		message.emit("I can't use this yet.")
		return
	cursor_item = null
	var displaced := inv.equip(item, slot)
	if not displaced.is_empty():
		cursor_item = displaced.pop_front()
	for extra in displaced:
		if not inv.auto_place(extra):
			room.drop_item(extra, player.tile)
	player.refresh_equipment()
