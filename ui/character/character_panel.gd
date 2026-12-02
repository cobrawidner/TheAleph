class_name CharacterPanel
extends Control
## Character sheet (C). Values raised or lowered by items show in blue or
## red, as in D1. With points to spend, a + beside each stat raises it.

const LABEL := Color(0.75, 0.72, 0.66)
const VALUE := Color(0.9, 0.88, 0.82)
const BOOSTED := Color(0.45, 0.55, 1.0)
const LOWERED := Color(0.9, 0.3, 0.25)

const STATS := ["str", "mag", "dex", "vit"]
const ROW := 13.0
const GAP := 8.0

var ui: UiState


func _ready() -> void:
	position = Vector2(10, 16)
	size = Vector2(300, 304)
	UiFrame.place(self, "character_panel")
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click == null:
		return
	accept_event()
	if click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		var stat := plus_at(click.position)
		if stat != "":
			ui.player.stats.spend_point(stat)
			ui.player.refresh_equipment()


## The stat whose + button is at `point`, or "" (none shown without points).
func plus_at(point: Vector2) -> String:
	var s := ui.player.stats
	if s.unspent_points <= 0:
		return ""
	for i in STATS.size():
		if s.can_raise(STATS[i]) and plus_rect(i).has_point(point):
			return STATS[i]
	return ""


## Baseline of the first row on the page.
func _top() -> float:
	return UiFrame.page("character_panel").position.y + 10


## Baseline of stat `index` (strength first): under Experience and Next level.
func _stat_y(index: int) -> float:
	return _top() + 2 * ROW + GAP + index * ROW


func plus_rect(index: int) -> Rect2:
	return Rect2(UiFrame.page("character_panel").end.x - 13, _stat_y(index) - 10, 13, 13)


func _draw() -> void:
	var s := ui.player.stats
	if not Art.draw_panel(self, "character_panel", size):
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.085, 0.08, 0.94))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.4, 0.38, 0.34), false, 1.0)
	# Rows sit inside the frame's inner page; class and level go in the title band.
	UiFrame.draw_title(self, "character_panel", "%s   Level %d" % [GameData.character_class(s.class_id)["name"], s.clvl], 12, Color(0.86, 0.7, 0.25))
	var y := _top()
	_row("Experience", str(s.xp), VALUE, y)
	_row("Next level", str(s.xp_for_next_level()), VALUE, y + ROW)
	_stat("Strength", s.base_str, s.strength(), _stat_y(0))
	_stat("Magic", s.base_mag, s.magic(), _stat_y(1))
	_stat("Dexterity", s.base_dex, s.dexterity(), _stat_y(2))
	_stat("Vitality", s.base_vit, s.vitality(), _stat_y(3))
	_row("Points to spend", str(s.unspent_points), VALUE, _stat_y(4))
	if s.unspent_points > 0:
		for i in STATS.size():
			if s.can_raise(STATS[i]):
				var r := plus_rect(i)
				draw_rect(r, Color(0.3, 0.26, 0.18))
				draw_rect(r, Color(0.86, 0.7, 0.25), false, 1.0)
				draw_string(UiFont.at(12), r.position + Vector2(3, 11), "+", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(0.95, 0.85, 0.5))
	y = _stat_y(4) + ROW + GAP
	_row("Life", "%d / %d" % [ceili(s.life), int(s.max_life())], VALUE, y)
	_row("Psi", "%d / %d" % [floori(s.mana), int(s.max_mana())], VALUE, y + ROW)
	_row("Armor class", str(s.armor_class()), VALUE, y + ROW * 2)
	_row("To hit", "%d%%" % clampi(s.ranged_to_hit() if ui.player.has_firearm() else s.melee_to_hit(), 5, 95), VALUE, y + ROW * 3)
	var lo := _with_bonuses(s, s.weapon_min_damage)
	var hi := _with_bonuses(s, s.weapon_max_damage)
	_row("Damage", "%d-%d" % [lo, hi], VALUE, y + ROW * 4)
	y += ROW * 5 + GAP
	_row("Resist thermal", "%d%%" % s.resistance("thermal"), VALUE, y)
	_row("Resist arc", "%d%%" % s.resistance("arc"), VALUE, y + ROW)
	_row("Resist void", "%d%%" % s.resistance("void"), VALUE, y + ROW * 2)
	_row("Light radius", str(s.light_radius()), VALUE, y + ROW * 3)


func _with_bonuses(s: CharacterStats, damage: int) -> int:
	return maxi(damage + damage * s.b("damage_percent") / 100 + s.b("damage_flat") + s.damage_mod(), 1)


func _row(label: String, value: String, color: Color, y: float) -> void:
	var page := UiFrame.page("character_panel")
	draw_string(UiFont.at(11), Vector2(page.position.x, y), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, LABEL)
	# Values right-aligned, clear of the + buttons.
	draw_string(UiFont.at(11), Vector2(page.end.x - 120, y), value, HORIZONTAL_ALIGNMENT_RIGHT, 100, 11, color)


func _stat(label: String, base: int, total: int, y: float) -> void:
	var color := VALUE
	if total > base:
		color = BOOSTED
	elif total < base:
		color = LOWERED
	_row(label, str(total), color, y)
