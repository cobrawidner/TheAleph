class_name QuestLogPanel
extends Control
## The quest log (Q): quests started this game, done ones dimmed, as D1's.

const LABEL := Color(0.82, 0.78, 0.68)
const DIM := Color(0.5, 0.48, 0.44)
const GOLD := Color(0.86, 0.7, 0.25)

var quests: QuestLog


func _ready() -> void:
	position = Vector2(10, 16)
	size = Vector2(300, 304)
	UiFrame.place(self, "quest_panel")
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		accept_event()


func _draw() -> void:
	if not Art.draw_panel(self, "quest_panel", size):
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.94))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	UiFrame.draw_title(self, "quest_panel", "Quests", 13, GOLD)
	var page := UiFrame.page("quest_panel")
	var entries := quests.entries() if quests != null else []
	if entries.is_empty():
		draw_string(UiFont.at(10), page.position + Vector2(0, 10), "No one has asked anything of you yet.", HORIZONTAL_ALIGNMENT_LEFT, page.size.x, 10, DIM)
		return
	var y := page.position.y + 10
	for e in entries:
		if y + 48 > page.end.y + 10:
			break  # the page is full
		draw_string(UiFont.at(12), Vector2(page.position.x, y), e["name"], HORIZONTAL_ALIGNMENT_LEFT, page.size.x, 12, DIM if e["done"] else LABEL)
		draw_multiline_string(UiFont.at(10), Vector2(page.position.x, y + 14), e["text"], HORIZONTAL_ALIGNMENT_LEFT, page.size.x, 10, 4, DIM)
		y += 60
