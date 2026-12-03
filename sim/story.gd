class_name Story
extends RefCounted
## Puts the hero into story text. Logs, ARCHIVE, townsfolk lines and the
## ending can name whoever is playing: {name} and {class} (ARCHIVE shouts:
## {NAME}, {CLASS}). main sets the hero when it makes the player. The game
## has always known who would come down.

static var hero_name := ""
static var class_id := ""


static func set_hero(stats: CharacterStats) -> void:
	hero_name = stats.hero_name
	class_id = stats.class_id


static func class_text() -> String:
	if class_id == "" or not GameData.table("classes").has(class_id):
		return "Marine"
	return str(GameData.character_class(class_id)["name"])


## A hero saved before heroes had names goes by their class.
static func name_text() -> String:
	return hero_name if hero_name != "" else class_text()


static func fill(text: String) -> String:
	if not "{" in text:
		return text
	return text.replace("{name}", name_text()).replace("{class}", class_text()) \
		.replace("{NAME}", name_text().to_upper()).replace("{CLASS}", class_text().to_upper())
