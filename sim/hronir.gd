class_name Hronir
extends RefCounted
## Hronir are D2's runewords (GDD; Borges's Tlön: objects that exist because
## someone expects them). D2's rules: a Standard (white) item, exactly as many
## sockets as the Hronir has glyphs, an allowed base, the glyphs in the listed
## order. SUBSTRATA's rule on top: it only forms once the character has
## learned it; learning one transforms any carried item already holding it.
## Data: data/glyphs.json "hronir".


static func all() -> Dictionary:
	return GameData.table("glyphs")["hronir"]


static func data(id: String) -> Dictionary:
	return all()[id]


## Whether `item` is a base this Hronir accepts ("two_handed_melee": cutters and breakers held in both hands).
static func base_allowed(item: Item, bases: Array) -> bool:
	for b: String in bases:
		if b == "two_handed_melee":
			if item.family() in ["cutter", "breaker"] and item.is_two_handed():
				return true
		elif item.family() == b:
			return true
	return false


## The Hronir `item`'s glyphs spell, learned or not, or "".
static func spelled_by(item: Item) -> String:
	if item.quality != Item.Quality.NORMAL or item.hronir_id != "" or item.free_sockets() != 0:
		return ""
	var glyphs: Array[String] = []
	for id in item.socketed:
		if GameData.item_base(id)["family"] != "glyph":
			return ""
		glyphs.append(str(GameData.item_base(id)["glyph"]))
	for hid: String in all():
		var h: Dictionary = all()[hid]
		var want: Array = h["glyphs"]
		if item.sockets != want.size() or not base_allowed(item, h["bases"]):
			continue
		var same := true
		for i in want.size():
			if glyphs[i] != str(want[i]):
				same = false
		if same:
			return hid
	return ""


## Forms the Hronir if `item` spells one the character knows. True if it did.
static func form(item: Item, known: Array) -> bool:
	var hid := spelled_by(item)
	if hid == "" or not (hid in known):
		return false
	item.hronir_id = hid
	var charges: Dictionary = data(hid).get("charges", {})
	if not charges.is_empty():
		item.pattern = charges["pattern"]
		item.max_charges = int(charges["count"])
		item.charges = item.max_charges
	return true


## Forms every Hronir the character now knows among `items`; returns the items that changed.
static func form_all(items: Array, known: Array) -> Array[Item]:
	var changed: Array[Item] = []
	for item: Item in items:
		if form(item, known):
			changed.append(item)
	return changed


## How a learned Hronir reads to the player: "Lantern: Aen Siva, in a helmet".
static func describe(id: String) -> String:
	var h := data(id)
	var names: Array[String] = []
	for g: String in h["glyphs"]:
		for entry: Dictionary in GameData.table("glyphs")["glyphs"]:
			if entry["id"] == g:
				names.append(str(entry["name"]))
	var base_names := { "helmet": "a helmet", "firearm": "a firearm", "suit": "a suit", "psi_staff": "a psi-staff", "two_handed_melee": "a two-handed cutter or breaker" }
	var where: Array[String] = []
	for b: String in h["bases"]:
		where.append(base_names.get(b, b))
	return "%s: %s, in %s with %d sockets" % [h["name"], " ".join(names), " or ".join(where), names.size()]
