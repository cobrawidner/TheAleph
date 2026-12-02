extends SceneTree
## Headless test runner. Runs every test_* method in every tests/test_*.gd file.
## Usage: godot --headless --path . -s res://tests/run_tests.gd

var failures: Array[String] = []
var current := ""
var _errors := ErrorCounter.new()


## Counts engine and script errors so a test that crashes can't pass.
class ErrorCounter extends Logger:
	var count := 0
	var last := ""

	func _log_error(_function: String, _file: String, _line: int, code: String, rationale: String,
			_editor_notify: bool, _error_type: int, _script_backtrace: Array[ScriptBacktrace]) -> void:
		count += 1
		last = rationale if rationale != "" else code


func _initialize() -> void:
	OS.add_logger(_errors)
	var passed := 0
	var total := 0
	for file in DirAccess.get_files_at("res://tests"):
		if not (file.begins_with("test_") and file.ends_with(".gd")):
			continue
		# Optional filter: run only files whose name contains the first user arg.
		var only := OS.get_cmdline_user_args()
		if not only.is_empty() and not (only[0] in file):
			continue
		var script: GDScript = load("res://tests/" + file)
		if script == null or not script.can_instantiate():
			total += 1
			failures.append("%s: failed to load (see the parse error above)" % file)
			continue
		var suite: Object = script.new()
		suite.set("runner", self)
		for method in suite.get_method_list():
			var method_name: String = method["name"]
			if not method_name.begins_with("test_"):
				continue
			total += 1
			current = "%s::%s" % [file, method_name]
			if "--verbose" in OS.get_cmdline_user_args():
				print("  running ", current)
			var before := failures.size()
			var errors_before := _errors.count
			suite.call(method_name)
			if suite.has_method("after_each"):
				suite.call("after_each")
			if _errors.count > errors_before:
				failures.append("%s: script error: %s" % [current, _errors.last])
			if failures.size() == before:
				passed += 1
	for failure in failures:
		printerr("FAIL ", failure)
	print("%d/%d tests passed" % [passed, total])
	quit(0 if failures.is_empty() else 1)


func check(condition: bool, message: String) -> void:
	if not condition:
		failures.append("%s: %s" % [current, message])


func check_eq(actual: Variant, expected: Variant, message: String) -> void:
	check(actual == expected, "%s (expected %s, got %s)" % [message, expected, actual])
