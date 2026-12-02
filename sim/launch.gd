class_name Launch
extends RefCounted
## What the front end asked the game to do when it opens world/main.tscn.
## main reads it once and clears it, so a reload (death, beginning again)
## just loads the hero's save. Empty: tests and autoplay, which set up main
## themselves.

## "" (nothing asked), "new" (a new hero) or "load" (the hero at SaveGame.path).
static var mode := ""
static var class_id := ""
static var hero_name := ""
## The front end opens on its main menu instead of the title (back from a game).
static var to_main_menu := false
