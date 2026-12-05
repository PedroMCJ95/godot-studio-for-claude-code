extends RefCounted
## Loads EVERY .gd of the game: a file that does not compile returns null from load() and counts as a failure.
## Named a_ so it runs first alphabetically and a parse error shows up before the other cases.

const DIRS := ["res://core/", "res://scenes/", "res://tools/", "res://tests/", "res://tests/cases/"]


func run(t) -> void:
	var n := 0
	var bad: Array = []
	for dir in DIRS:
		var d := DirAccess.open(dir)
		if d == null:
			continue   # folder does not exist yet: normal in a freshly created game
		for f in d.get_files():
			if not f.ends_with(".gd"):
				continue
			n += 1
			var sc = load(dir + f)
			if sc == null or not (sc is GDScript) or not (sc as GDScript).can_instantiate():
				bad.append(dir + f)
	t.ok(n >= 3, "load: the project's .gd files were found (%d)" % n)
	t.eq(bad, [], "load: every .gd compiles")
