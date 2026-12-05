extends SceneTree
## Determinism per seed (used by tools/seeds.sh). Replace it with the game's real bot/simulation as soon as it exists:
## same seed -> same fingerprint; different seeds -> different fingerprint.
## Usage: godot --headless --path <abs> --script res://tests/seed.gd -- --seed-n=N


func _initialize() -> void:
	var s := 1
	for a in OS.get_cmdline_user_args():
		if str(a).begins_with("--seed-n="):
			s = int(str(a).substr(10))
	var rng := RandomNumberGenerator.new()
	rng.seed = s
	var acc := 0
	for i in 50:
		acc = (acc * 31 + rng.randi()) % 1000000007
	print("FINGERPRINT %d" % acc)
	quit(0)
