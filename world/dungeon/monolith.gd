class_name Monolith
extends Fixture
## A monolith (D1 shrine) or pool (D1 fountain). Its name shows before use;
## its effect only once the codex has it. A monolith works once, then goes
## dark; springs can be used again and again, other pools once.
## Effects follow the GDD table (data/monoliths.json), which follows D1.

var id := ""
var is_pool := false
var used := false
## A themed room's own shrine art ("folder:id" under art/game/world; the growth vat),
## and its art once used (dark). Empty: the monolith's own art.
var art_ref := ""
var art_used_ref := ""


func _art(ref: String) -> Dictionary:
	var parts := ref.split(":")
	return Art.prop("world/" + parts[0], parts[1])


## A themed shrine glows until used (the vat's fluid).
func glow_prop() -> Dictionary:
	if art_ref == "" or (used and not _reusable()):
		return {}
	return _art(art_ref)


func data() -> Dictionary:
	return GameData.table("monoliths")["pools" if is_pool else "monoliths"][id]


func display_name() -> String:
	var name: String = data()["name"]
	if used and not _reusable():
		return name + " (dark)"
	if (room != null and room.codex != null and room.codex.known_monoliths.has(id)) \
			or (Codex.active != null and Codex.active.knows("monoliths", id)):
		return "%s: %s" % [name, data()["known"]]
	return name


func is_solid() -> bool:
	return true


func _reusable() -> bool:
	return is_pool and not data().get("single_use", false)


func interact(player: Player) -> void:
	if used and not _reusable():
		return
	used = true
	if room.codex != null:
		room.codex.known_monoliths[id] = true
	Codex.record("monoliths", id)
	room.message.emit(data()["message"])
	Sfx.play("sfx/pool" if is_pool else "sfx/monolith", position)
	_apply(player)
	room.refresh_tile(tile)
	queue_redraw()


func _apply(player: Player) -> void:
	var d := data()
	var stats := player.stats
	var inv := player.inventory
	var rng := GameRng.new(hash("%d:%s:%s" % [room.dlvl, id, tile]) + stats.clvl)
	match d["effect"]:
		"reveal_map":
			room.reveal_map()
		"stat":
			stats.adjust_base(d["stat"], int(d["amount"]))
		"repair_all":
			for item in inv.equipped_items():
				item.durability = item.max_durability
		"shrouded":
			# D1 Hidden: +10 durability to everything worn, then one piece loses 20.
			var worn: Array[Item] = []
			for item in inv.equipped_items():
				if item.max_durability > 0 and not item.indestructible:
					item.max_durability += 10
					item.durability += 10
					worn.append(item)
			if not worn.is_empty():
				var unlucky := worn[rng.range_int(0, worn.size() - 1)]
				unlucky.max_durability = maxi(unlucky.max_durability - 20, 1)
				unlucky.durability = clampi(unlucky.durability - 20, 1, unlucky.max_durability)
		"identify_all":
			for item in inv.all_items():
				item.identified = true
		"fill_gold":
			# D1 Spiritual: a small pile in every empty cell.
			var tier := 1
			for y in inv.rows:
				for x in inv.columns:
					if inv.entry_at(Vector2i(x, y)).is_empty():
						inv.place(ItemGen.make_gold(5 * tier + rng.range_int(0, 10 * tier - 1)), Vector2i(x, y))
		"pattern":
			# D1 Fascinating / Sacred: +2 to the pattern (up to 15), and a tenth of max psi gone for good.
			var p: String = d["pattern"]
			stats.patterns[p] = mini(stats.pattern_base(p) + 2, Patterns.max_level())
			stats.max_mana_penalty += int(stats.max_mana()) / 10
			stats.mana = minf(stats.mana, stats.max_mana())
		"echoing":
			# D1 Cryptic: a Nova (Resonance Ring) at twice the tier, and psi refilled.
			player._make_effect("resonance_ring", 2 * room.tier_number, player.tile)
			stats.mana = stats.max_mana()
		"slip":
			player.slip(rng)
		"null_shell":
			player.null_shell = true
		"veiled":
			stats.life = stats.max_life()
			stats.mana = stats.max_mana()
			var full := room.dlvl >= 4
			room.drop_item(ItemGen.make_plain("full_healing_injector" if full else "healing_injector", rng), tile)
			room.drop_item(ItemGen.make_plain("full_mana_injector" if full else "mana_injector", rng), tile)
		"life_drip":
			stats.heal(1.0)
		"mana_drip":
			stats.restore_mana(1.0)
		"dark_sight":
			room.dark_sight_ticks = int(d["seconds"]) * int(GameData.combat()["ticks_per_second"])
		"faceless":
			# D1 Mysterious: +5 to one attribute at random, -1 to each of the others.
			var stats_ids := ["str", "mag", "dex", "vit"]
			var up: String = stats_ids[rng.range_int(0, 3)]
			for s in stats_ids:
				stats.adjust_base(s, 5 if s == up else -1)
		"recharge_all":
			# D1 Stone: every psi-staff, worn or carried, back to full charges.
			for item in inv.all_items():
				if item.family() == "psi_staff" and item.max_charges > 0:
					item.charges = item.max_charges
		"refill_containers":
			# D1 Thaumaturgic: the level's opened chests close again, full.
			for f in room.fixtures():
				if f is LootContainer and f.opened and f.kind in ["locker", "supply_cabinet", "strongbox"]:
					f.opened = false
					f.seed_value += 1
					room.refresh_tile(f.tile)
					f.queue_redraw()
		"shifting":
			# D1 Enchanted: one known pattern drops a level, every other one rises (up to 15).
			var known: Array = stats.patterns.keys().filter(func(p: String) -> bool: return stats.pattern_base(p) > 0)
			if known.size() > 1:
				var down: String = known[rng.range_int(0, known.size() - 1)]
				for p: String in known:
					if p == down:
						stats.patterns[p] = maxi(stats.pattern_base(p) - 1, 1)
					else:
						stats.patterns[p] = mini(stats.pattern_base(p) + 1, Patterns.max_level())
		"crowned":
			# D1 Weird: +1 max damage on every weapon worn or carried.
			for item in inv.all_items():
				if item.is_weapon():
					item.damage_bonus += 1
		"ossified":
			# D1 Gloomy: worn helmet, suit and shield +2 armor; worn weapons -1 max damage (never below min).
			for item in inv.equipped_items():
				if item.family() in ["helmet", "suit", "shield"]:
					item.armor += 2
				elif item.is_weapon() and item.max_damage() > item.min_damage():
					item.damage_bonus -= 1
		"dissolving":
			# D1 Eldritch: every healing and psi injector becomes a restore injector.
			for entry in inv.grid.duplicate():
				var item: Item = entry["item"]
				if item.is_usable() and item.base()["use"] in ["heal", "full_heal", "mana", "full_mana"]:
					_swap(inv, item, entry["cell"], "full_restore_injector")
			for i in inv.belt.size():
				var b: Item = inv.belt[i]
				if b != null and b.is_usable() and b.base()["use"] in ["heal", "full_heal", "mana", "full_mana"]:
					inv.belt[i] = ItemGen.make_plain("full_restore_injector", rng)
		"starving":
			# D1 Murphy's: a worn item at random loses half its durability; if none
			# does, a third of the credits carried vanish instead.
			var hit := false
			for item in inv.equipped_items():
				if not item.indestructible and item.max_durability > 0 and item.durability > 0 and rng.range_int(0, 2) == 0:
					item.durability /= 2
					hit = true
					break
			if not hit:
				inv.spend_gold(inv.gold() / 3)
		"tears":
			var all := ["str", "mag", "dex", "vit"]
			var up: String = all[rng.range_int(0, 3)]
			all.erase(up)
			stats.adjust_base(up, 1)
			stats.adjust_base(all[rng.range_int(0, 2)], -1)
		_:
			room.message.emit("Nothing happens. Not yet.")
	player.refresh_equipment()


## Replaces an item in the pack grid with a new base in the same cell.
func _swap(inv: Inventory, item: Item, cell: Vector2i, base_id: String) -> void:
	inv.remove(item)
	var fresh := ItemGen.make_plain(base_id, GameRng.new(hash(base_id)))
	if not inv.place(fresh, cell):
		inv.auto_place(fresh)


func _draw() -> void:
	var dark := used and not _reusable()
	if art_ref != "":
		if Art.draw_prop(self, _art(art_used_ref if dark else art_ref)):
			return
	var p :=Art.prop("world/workings/pools", "pool_" + id.split("_")[0]) if is_pool \
		else Art.prop("world/workings/monoliths", id)
	if Art.draw_prop(self, p, Vector2.ZERO, 0, Color(0.45, 0.45, 0.45) if dark else Color.WHITE):
		return
	if is_pool:
		var color: Color = { "biogel_spring": Color(0.55, 0.08, 0.06), "psi_spring": Color(0.15, 0.3, 0.75),
			"black_pool": Color(0.05, 0.05, 0.07), "weeping_pool": Color(0.4, 0.55, 0.6) }.get(id, Color.GRAY)
		draw_set_transform(Vector2(0, 0), 0.0, Vector2(1.0, 0.5))
		draw_circle(Vector2.ZERO, 22.0, Color(0.2, 0.2, 0.2))
		draw_circle(Vector2.ZERO, 18.0, color.darkened(0.6) if dark else color)
		draw_set_transform(Vector2.ZERO)
		return
	var stone := Color(0.12, 0.11, 0.13)
	draw_colored_polygon(PackedVector2Array([Vector2(-9, 0), Vector2(-6, -58), Vector2(6, -62), Vector2(9, 0)]), stone)
	draw_colored_polygon(PackedVector2Array([Vector2(-9, 0), Vector2(-6, -58), Vector2(-2, -60), Vector2(-3, 0)]), stone.lightened(0.12))
	if not dark:
		for i in 3:
			draw_line(Vector2(-3, -48 + i * 12), Vector2(4, -44 + i * 12), Color(0.55, 0.85, 0.75, 0.8), 1.0)
