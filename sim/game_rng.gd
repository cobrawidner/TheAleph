class_name GameRng
extends RefCounted
## Seeded RNG. One seed per game; derive() makes stable child streams
## (per level, per drop) so a bug can be replayed from its seed.

var seed_value: int
var _rng := RandomNumberGenerator.new()


func _init(new_seed: int = 0) -> void:
	seed_value = new_seed
	_rng.seed = new_seed


func derive(tag: String) -> GameRng:
	return GameRng.new(hash("%d:%s" % [seed_value, tag]))


## Uniform integer in [lo, hi], inclusive.
func range_int(lo: int, hi: int) -> int:
	return _rng.randi_range(lo, hi)


## Uniform float in [lo, hi].
func range_float(lo: float, hi: float) -> float:
	return _rng.randf_range(lo, hi)


## D1's GenerateRnd(100): 0..99.
func percent() -> int:
	return _rng.randi_range(0, 99)
