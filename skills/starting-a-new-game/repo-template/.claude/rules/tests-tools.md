---
paths:
  - "tests/**"
  - "**/tests/**"
  - "tools/**"
  - "**/tools/**"
---
# Tests and tools zone

Witness: WITNESS-TESTS

**Owner**: `godot-engineer` (`tests/`, `tools/*.sh`). Exports (`tools/export_*.sh`) belong to `steam-release-engineer`.

**Do not touch**: `core/` or `view/` from here, except for a test hook agreed with their owner.

**Pitfalls**
- Every test, capture or Godot start runs with `HOME=$(mktemp -d)`; exports run with the real HOME. The worktree guard rejects `HOME=…` in compound commands: use a wrapper script.
- A tool that does not fail on a seeded failure is worthless: every tool has a `--self-test` in red and in green.
- A temporary `.gd` in `tests/cases/` is run by the selftest: delete it before any gate.
- `until ! pgrep -f "pattern"` never ends if the loop itself contains the pattern: wait on a PID or a file.

**Minimum gate after touching the zone**: `tools/gate.sh quick` and the `--self-test` of the tool you touched.
