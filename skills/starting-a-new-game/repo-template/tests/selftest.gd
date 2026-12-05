extends SceneTree
## Windowless runner. Usage:
##   godot --headless --path <abs> --script res://tests/selftest.gd [-- --only=a,b --stop --fast]
## Every tests/cases/*_cases.gd file has `func run(t)` and uses t.eq / t.ok.
##   --only=a,b   only the files whose name starts with those prefixes (without “_cases.gd”)
##   --stop       stops at the first file with failures
##   --fast       skips the files that declare `const SLOW := true` (short edit loop)
## Prints the ms of each file and, at the end, the three slowest. The last line is always “SELFTEST: N failure(s)”.

var fails := 0
var checks := 0


func ok(cond: bool, label: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		print("FAIL: %s" % label)


func eq(got, want, label: String) -> void:
	checks += 1
	if typeof(got) != typeof(want) or got != want:
		fails += 1
		print("FAIL: %s -> got %s, expected %s" % [label, str(got), str(want)])


func _args() -> Dictionary:
	var d := {}
	for a in OS.get_cmdline_user_args():
		if str(a).begins_with("--"):
			var kv := str(a).substr(2).split("=", true, 1)
			d[kv[0]] = kv[1] if kv.size() > 1 else "1"
	return d


func _initialize() -> void:
	# The Game autoload (if the game has one) keeps processing (sim step, autosave) while the cases run and would write
	# to the user's REAL save. Cases that need Game drive it by hand.
	var g := root.get_node_or_null("Game")
	if g != null:
		g.set_process(false)
	# During `_initialize` the root is not inside the tree yet: a view case in the first file would see a null
	# `get_viewport()` (a SCRIPT ERROR the selftest does not count). One frame later the root is inside.
	await process_frame
	var a := _args()
	var only: Array = []
	for p in str(a.get("only", "")).split(","):
		if p.strip_edges() != "":
			only.append(p.strip_edges())
	var stop := a.has("stop")
	var fast := a.has("fast")
	var files: Array[String] = []
	var d := DirAccess.open("res://tests/cases")
	if d == null:
		print("FAIL: cannot open tests/cases")
		fails += 1
	else:
		for f in d.get_files():
			if f.ends_with("_cases.gd"):
				files.append(f)
		files.sort()
	var times: Array = []   # [ms, file]
	var skipped := 0
	var ran := 0
	for f in files:
		if not only.is_empty():
			var base: String = f.trim_suffix("_cases.gd")
			var take := false
			for p in only:
				if base.begins_with(p):
					take = true
			if not take:
				continue
		var sc = load("res://tests/cases/" + f)
		if sc == null or not sc.can_instantiate():
			fails += 1
			print("FAIL: cannot load %s" % f)
			continue
		if fast and bool(sc.get_script_constant_map().get("SLOW", false)):
			skipped += 1
			print("%s: skipped (SLOW)" % f)
			continue
		var before := fails
		var t0 := Time.get_ticks_msec()
		await sc.new().run(self)
		var ms := Time.get_ticks_msec() - t0
		times.append([ms, f])
		ran += 1
		print("%s: %s (%d ms)" % [f, "ok" if fails == before else "with failures", ms])
		if stop and fails > before:
			print("--stop: stopping at %s" % f)
			break
	if not only.is_empty() and ran == 0:
		fails += 1
		print("FAIL: --only=%s matches no file in tests/cases" % str(a.get("only", "")))
	times.sort_custom(func(x, y): return x[0] > y[0])
	var top: Array = []
	for k in mini(3, times.size()):
		top.append("%s %d ms" % [times[k][1], times[k][0]])
	if not top.is_empty():
		print("slowest: %s" % ", ".join(top))
	if skipped > 0:
		print("(%d file(s) skipped with --fast)" % skipped)
	print("(%d checks)" % checks)
	print("SELFTEST: %d failure(s)" % fails)
	quit(0 if fails == 0 else 1)
