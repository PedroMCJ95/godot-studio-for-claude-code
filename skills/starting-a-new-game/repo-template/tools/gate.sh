#!/bin/bash
# SKELETON of the quality gates (generic pattern). One final line: “GATE <level>: OK|FAIL (<step>) in N s”.
# Levels: quick (after every change) | medium (before merging) | closing (before exporting or handing anything to the owner).
# Stops at the first failing step. Log in builds/gate/ (builds/ is ignored). Each game ADDS its real steps
# (curve, bot, feet, screenshots...) in the `case`; this template only ships the generic ones.
# Usage: tools/gate.sh quick|medium|closing      tools/gate.sh --self-test
set -u
# stale_base <repo-dir>: 0 (= stale base) if the current branch is not master and master is not an ancestor of HEAD; 1 otherwise.
# Lesson from an earlier game: a worktree born from a stale base gives false results.
stale_base() {
	local d="$1" branch
	git -C "$d" rev-parse --verify -q refs/heads/master >/dev/null 2>&1 || return 1
	branch="$(git -C "$d" rev-parse --abbrev-ref HEAD 2>/dev/null)"
	[ "$branch" = "master" ] && return 1
	git -C "$d" merge-base --is-ancestor master HEAD 2>/dev/null && return 1
	return 0
}
step() {   # <name> <command...>
	local name="$1"; shift; local t; t=$(date +%s)
	echo "=== $name: $*" >>"$LOG"
	if "$@" >>"$LOG" 2>&1; then echo "  ok   $name ($(( $(date +%s) - t )) s): $(tail -1 "$LOG" | cut -c1-120)"
	else
		echo "  FAIL $name ($(( $(date +%s) - t )) s): $(tail -1 "$LOG" | cut -c1-160)"
		echo "GATE $N: FAIL ($name) in $(( $(date +%s) - T0 )) s   (log: $LOG)"; exit 1
	fi
}
if [ "${1:-}" = "--self-test" ]; then
	good="$(bash -c "$(declare -f step); N=x; LOG=/dev/null; T0=\$(date +%s); step one true; step two true; echo GATE x: OK")"
	bad="$(bash -c "$(declare -f step); N=x; LOG=/dev/null; T0=\$(date +%s); step one true; step two false; step three true; echo GATE x: OK" 2>&1)"
	sbok=1; SB="$(mktemp -d)"
	( cd "$SB" && git init -q -b master . 2>/dev/null && git -c user.email=a@b -c user.name=a commit -q --allow-empty -m a && git checkout -q -b topic \
		&& git checkout -q master && git -c user.email=a@b -c user.name=a commit -q --allow-empty -m b && git checkout -q topic ) >/dev/null 2>&1
	stale_base "$SB" || { echo "self-test: master ahead is not detected as a stale base"; sbok=0; }
	( cd "$SB" && git merge -q --ff-only master ) >/dev/null 2>&1
	! stale_base "$SB" || { echo "self-test: up-to-date branch flagged as stale base"; sbok=0; }
	( cd "$SB" && git checkout -q master ) >/dev/null 2>&1
	! stale_base "$SB" || { echo "self-test: being on master flagged as stale base"; sbok=0; }
	rm -rf "$SB"
	if [ "$sbok" = 1 ] && echo "$good" | tail -1 | grep -q 'GATE x: OK' && echo "$bad" | tail -1 | grep -q 'GATE x: FAIL (two)' && ! echo "$bad" | grep -q 'three'; then
		echo "GATE SELF-TEST: OK"; exit 0; fi
	echo "GATE SELF-TEST: FAIL"; exit 1
fi
N="${1:?level quick|medium|closing}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
mkdir -p builds/gate
LOG="$ROOT/builds/gate/$(date +%Y%m%d_%H%M%S)_$N.log"
T0=$(date +%s)
if stale_base "$ROOT"; then echo "GATE $N: FAIL (stale base: run git merge --ff-only master)"; exit 1; fi
godot_ok() { [ -x "${GODOT:-/opt/homebrew/bin/godot}" ] || { echo "no Godot at ${GODOT:-/opt/homebrew/bin/godot}"; return 1; }; }
case "$N" in
	quick)
		step "godot present" godot_ok
		step "quick check" tools/check.sh --fast
		;;
	medium)
		step "godot present" godot_ok
		step "full check" tools/check.sh
		step "smoke" tools/smoke.sh
		step "seeds" tools/seeds.sh
		# ADD here: stuck units, edges, balance curve/bot...
		;;
	closing)
		step "godot present" godot_ok
		step "full check" tools/check.sh
		step "smoke" tools/smoke.sh
		step "seeds" tools/seeds.sh
		step "clean exit" tools/clean_exit.sh
		CK="$HOME/.claude/skills/godot-nodes-scenes/scripts/check_godot_project.py"
		if [ -f "$CK" ]; then step "project references" python3 -I "$CK" "$ROOT"; fi
		# ADD here: long-session bot, profiles, fps with fixed cameras, save test with a copy of the real one...
		;;
	*) echo "unknown level: $N (quick|medium|closing)"; exit 2 ;;
esac
echo "GATE $N: OK in $(( $(date +%s) - T0 )) s   (log: $LOG)"
