extends RefCounted
## Example case. Studio rule: every new logic row brings a case here that fails without the change.
## Delete this case once there is a real one; do not delete a_load_cases.gd.


func run(t) -> void:
	t.eq(1 + 1, 2, "example: arithmetic still works")
