extends RefCounted
## Loads EVERY .gd of the game and its tools. Replaces the parse sweep of `--import` when tools/check.sh skips it
## (stamp unchanged): a file that does not compile returns null from load() and counts as a failure.
## Named a_ so it runs first alphabetically and a parse error shows up before the other cases.

const DIRS := ["res://core/", "res://view/", "res://ui/", "res://autoload/", "res://tools/", "res://tests/", "res://tests/cases/"]


func run(t) -> void:
	var n := 0
	var bad: Array = []
	for dir in DIRS:
		var d := DirAccess.open(dir)
		if d == null:
			bad.append(dir + " (cannot open)")
			continue
		for f in d.get_files():
			if not f.ends_with(".gd"):
				continue
			n += 1
			var sc = load(dir + f)
			if sc == null or not (sc is GDScript) or not (sc as GDScript).can_instantiate():
				# a .gd that does not compile: load() returns null (and Godot prints the SCRIPT ERROR, which check.sh also counts)
				bad.append(dir + f)
	t.ok(n >= 60, "load: the project's .gd files were found (%d)" % n)
	t.eq(bad, [], "load: every .gd compiles")
