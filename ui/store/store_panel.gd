class_name StorePanel
extends Control
## A townsperson's screen, D1-style: a menu (Talk, Buy, Sell, Repair,
## Identify, Leave) and item lists with prices. Opens beside the inventory.

signal closed

const ROW_H := 15
## Rows that fit in the page between the greeting and the credits line.
const ROWS := 12
## The portrait's size on the page.
const FACE := Vector2(40, 50)
const LABEL := Color(0.75, 0.72, 0.66)
const GOLD := Color(0.86, 0.7, 0.25)
const TOO_DEAR := Color(0.6, 0.35, 0.3)

var ui: UiState
var stores: TownStores
## Asks the quest director what this townsperson has to say about quests ("" for nothing).
var quest_talk: Callable
var npc: Townsperson
var mode := "menu"
var _rows: Array[Dictionary] = []  # { text, color, item, price, action }
var _scroll := 0
var _line := ""


func _ready() -> void:
	position = Vector2(10, 16)
	size = Vector2(300, 304)  # the frame art's size
	UiFrame.place(self, "store_panel")
	mouse_filter = Control.MOUSE_FILTER_STOP


func open(who: Townsperson) -> void:
	npc = who
	mode = "menu"
	_line = _talk_line()
	if npc.role() == "medic":
		# D1: Pepin heals you whenever you talk to him.
		var s := ui.player.stats
		s.life = s.max_life()
	visible = true
	_rebuild()


func _talk_line() -> String:
	var line: String = quest_talk.call(npc) if quest_talk.is_valid() else ""
	line = line if line != "" else npc.data["greeting"]
	Codex.record_heard(npc.data["name"], line)  # the codex's People
	return line


func close() -> void:
	visible = false
	ui.hovered_item = null
	closed.emit()


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func _menu_entries() -> Array[Array]:
	var entries: Array[Array] = [["Talk", "talk"]]
	match npc.role():
		"fabricator":
			entries.append_array([["Buy basic items", "buy"], ["Buy premium items", "premium"], ["Sell items", "sell"], ["Repair items", "repair"]])
		"medic":
			entries.append_array([["Buy items", "buy"]])
		"crane":
			entries.append_array([["Buy items", "buy"], ["Sell items", "sell"], ["Recharge staves", "recharge"]])
		"archive":
			entries.append_array([["Identify an item", "identify"]])
	entries.append(["Leave", "leave"])
	return entries


func _rebuild() -> void:
	_rows.clear()
	_scroll = 0
	var inv := ui.inventory()
	match mode:
		"menu", "talk":
			for e in _menu_entries():
				_rows.append({ "text": e[0], "color": LABEL, "action": e[1] })
		"buy", "premium":
			for item in stores.list_for(npc.role(), mode == "premium"):
				var price := Pricing.buy_price(item)
				_rows.append({ "text": item.display_name(), "color": item.name_color(), "item": item, "price": price, "action": "buy_item" })
		"sell":
			for item in inv.all_items():
				if Vendors.buys(npc.role(), item) and inv.slot_of(item) == "":
					_rows.append({ "text": item.display_name(), "color": item.name_color(), "item": item, "price": Pricing.sell_price(item), "action": "sell_item" })
		"repair":
			for item in inv.all_items():
				var cost := Pricing.repair_cost(item)
				if cost > 0:
					_rows.append({ "text": item.display_name(), "color": item.name_color(), "item": item, "price": cost, "action": "repair_item" })
		"recharge":
			for item in inv.all_items():
				var cost := Pricing.recharge_cost(item)
				if cost > 0:
					_rows.append({ "text": item.display_name(), "color": item.name_color(), "item": item, "price": cost, "action": "recharge_item" })
		"identify":
			for item in inv.all_items():
				if item.needs_identify():
					_rows.append({ "text": item.display_name(), "color": item.name_color(), "item": item, "price": Pricing.identify_cost(), "action": "identify_item" })
	if mode != "menu" and mode != "talk":
		if _rows.is_empty():
			_rows.append({ "text": "Nothing.", "color": LABEL, "action": "" })
		_rows.append({ "text": "Back", "color": LABEL, "action": "back" })


func _gui_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		var row := _row_at(motion.position)
		ui.hovered_item = _rows[row].get("item") if row >= 0 else null
		return
	var click := event as InputEventMouseButton
	if click == null or not click.pressed:
		return
	accept_event()
	if click.button_index == MOUSE_BUTTON_WHEEL_DOWN:
		_scroll = clampi(_scroll + 1, 0, maxi(_rows.size() - ROWS, 0))
	elif click.button_index == MOUSE_BUTTON_WHEEL_UP:
		_scroll = maxi(_scroll - 1, 0)
	elif click.button_index == MOUSE_BUTTON_LEFT:
		var row := _row_at(click.position)
		if row >= 0:
			_act(_rows[row])


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and ui != null:
		ui.hovered_item = null


func _row_at(point: Vector2) -> int:
	var index := int((point.y - _list_top()) / ROW_H) + _scroll
	if point.y < _list_top() or index < 0 or index >= _rows.size() or index - _scroll >= ROWS:
		return -1
	return index


## The item list starts under the portrait and greeting.
func _list_top() -> float:
	return UiFrame.page("store_panel").position.y + FACE.y + 9


func _act(row: Dictionary) -> void:
	var inv := ui.inventory()
	var item: Item = row.get("item")
	match row["action"]:
		"talk":
			_line = _talk_line()
		"leave":
			close()
			return
		"back":
			mode = "menu"
		"buy", "premium", "sell", "repair", "identify", "recharge":
			mode = row["action"]
		"buy_item":
			var price: int = row["price"]
			if inv.gold() < price:
				_line = "You do not have enough credits."
			else:
				var list := stores.list_for(npc.role(), mode == "premium")
				var bought := stores.take(list, item)
				if inv.auto_place(bought):
					inv.spend_gold(price)
				else:
					if bought == item:
						list.append(item)
					_line = "You have no room for that."
		"sell_item":
			var price: int = row["price"]
			inv.remove(item)
			var leftover := inv.add_gold(price)
			if leftover > 0:
				inv.auto_place(item)
				inv.spend_gold(price - leftover)
				_line = "You have no room for the credits."
		"repair_item":
			var price: int = row["price"]
			if inv.spend_gold(price):
				item.durability = item.max_durability
				ui.player.refresh_equipment()
			else:
				_line = "You do not have enough credits."
		"recharge_item":
			# D1 Adria: a full refill, with no loss of maximum charges.
			if inv.spend_gold(row["price"]):
				item.charges = item.max_charges
			else:
				_line = "You do not have enough credits."
		"identify_item":
			if inv.spend_gold(row["price"]):
				item.identified = true
				Codex.record_item(item)
				ui.player.refresh_equipment()
				_line = item.display_name()
				# ARCHIVE tells a relic's lore (GDD).
				if item.quality == Item.Quality.RELIC and str(item.relic().get("flavor", "")) != "":
					_line += ". " + str(item.relic()["flavor"])
			else:
				_line = "You do not have enough credits."
	ui.hovered_item = null
	_rebuild()


func _draw() -> void:
	if not Art.draw_panel(self, "store_panel", size):
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.95))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	# Everything sits inside the frame's title bar and inner page (UiFrame).
	UiFrame.draw_title(self, "store_panel", npc.display_name(), 12, GOLD)
	var page := UiFrame.page("store_panel")
	# Their portrait at the top right of the page (art/game/portraits), the greeting beside it.
	var face := Art.tex("portraits/%s.png" % str(npc.data.get("id", "")))
	var text_w := page.size.x
	if face != null:
		var frame := Rect2(page.end.x - FACE.x, page.position.y, FACE.x, FACE.y)
		draw_texture_rect(face, frame, false)
		draw_rect(frame, Color(0.4, 0.38, 0.34), false, 1.0)
		text_w -= FACE.x + UiFrame.PAD
	draw_multiline_string(UiFont.at(10), page.position + Vector2(0, 10), _line, HORIZONTAL_ALIGNMENT_LEFT, text_w, 10, 4, LABEL)
	var rule := _list_top() - 5
	draw_line(Vector2(page.position.x, rule), Vector2(page.end.x, rule), Color(0.3, 0.28, 0.25))
	var gold := ui.inventory().gold()
	for i in mini(ROWS, _rows.size() - _scroll):
		var row: Dictionary = _rows[i + _scroll]
		var y := _list_top() + i * ROW_H + 11
		draw_string(UiFont.at(11), Vector2(page.position.x, y), row["text"], HORIZONTAL_ALIGNMENT_LEFT, page.size.x - 60, 11, row["color"])
		if row.has("price"):
			var color := GOLD if row["action"] != "buy_item" or row["price"] <= gold else TOO_DEAR
			draw_string(UiFont.at(11), Vector2(page.end.x - 60, y), str(row["price"]), HORIZONTAL_ALIGNMENT_RIGHT, 60, 11, color)
	draw_string(UiFont.at(11), Vector2(page.position.x, page.end.y), "Credits: %d" % gold, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, GOLD)
