#!/bin/bash
# SessionStart hook: studio status in <=15 lines (stage, branch, HEAD, lag against origin, dirty worktrees, live godot processes, SESSION.md).
# Usage: .claude/hooks/session-status.sh [--self-test]   (the self-test runs against a fake repo and ends with a line SELF-TEST: OK|FAIL)
# Adapted from donchitos/claude-code-game-studios (MIT), idea of its session-start.sh. Copyright (c) 2026 Donchitos
# Always exit 0, no error output.

GIT=/usr/bin/git
[ -x "$GIT" ] || GIT=git

status() {
	local root="$1" n
	cd "$root" 2>/dev/null || return 0
	if [ -f project.yaml ]; then
		local st au
		st="$(grep -E '^[[:space:]]*stage:' project.yaml | head -1 | sed -E 's/^[^:]*:[[:space:]]*//; s/[[:space:]]*(#.*)?$//')"
		au="$(grep -E '^[[:space:]]*automation:' project.yaml | head -1 | sed -E 's/^[^:]*:[[:space:]]*//; s/[[:space:]]*(#.*)?$//')"
		echo "Stage: ${st:-?} | automation: ${au:-?} (project.yaml)"
	else
		echo "project.yaml: does NOT exist (no stage or automation mode defined)"
	fi
	local branch head
	branch="$("$GIT" rev-parse --abbrev-ref HEAD 2>/dev/null)"
	head="$("$GIT" rev-parse --short HEAD 2>/dev/null)"
	echo "Branch: ${branch:-?} @ ${head:-?}"
	if "$GIT" rev-parse --verify -q origin/master >/dev/null 2>&1 && "$GIT" rev-parse --verify -q master >/dev/null 2>&1; then
		n="$("$GIT" rev-list --count origin/master..master 2>/dev/null)"
		echo "master ahead of origin: ${n:-?} commits (not pushed)"
	else
		echo "master/origin: no reference to compare"
	fi
	# worktrees with uncommitted changes (main one included); in parallel to stay under 1 s with dozens of worktrees
	local wt dirty=0 total=0 tmp
	tmp="$(mktemp -d -t status-wt)"
	while IFS= read -r wt; do
		[ -n "$wt" ] || continue
		total=$((total + 1))
		( [ -z "$("$GIT" -C "$wt" status --porcelain 2>/dev/null | head -1)" ] || : >"$tmp/$total" ) &
	done <<EOF
$("$GIT" worktree list --porcelain 2>/dev/null | sed -n 's/^worktree //p')
EOF
	wait
	dirty="$(ls "$tmp" 2>/dev/null | wc -l | tr -d ' ')"
	rm -rf "$tmp"
	echo "Worktrees: $total, with uncommitted changes: $dirty"
	n="$(pgrep -i -x godot 2>/dev/null | wc -l | tr -d ' ')"
	echo "Live godot processes: ${n:-0}"
	if [ -f docs/SESSION.md ]; then
		echo "--- docs/SESSION.md (last 8 lines) ---"
		tail -n 8 docs/SESSION.md | cut -c1-200
	fi
}

self_test() {
	local d failures=0 out
	d="$(mktemp -d -t status-self)"
	( cd "$d" && "$GIT" init -q -b master . && "$GIT" -c user.email=a@b -c user.name=a commit -q --allow-empty -m x ) >/dev/null 2>&1
	# case without project.yaml or SESSION
	out="$(status "$d" 2>&1)"
	case "$out" in *"project.yaml: does NOT exist"*) ;; *) echo "  SELF-TEST failure: without project.yaml it does not say so"; failures=$((failures + 1)) ;; esac
	# case with project.yaml and a 12-line SESSION, with an uncommitted change
	printf 'stage: production\nautomation: autonomous  # note\n' >"$d/project.yaml"
	mkdir -p "$d/docs"; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do echo "line $i"; done >"$d/docs/SESSION.md"
	out="$(status "$d" 2>&1)"
	case "$out" in *"Stage: production | automation: autonomous (project.yaml)"*) ;; *) echo "  SELF-TEST failure: stage/automation misread"; failures=$((failures + 1)) ;; esac
	case "$out" in *"with uncommitted changes: 1"*) ;; *) echo "  SELF-TEST failure: dirty worktree not counted"; failures=$((failures + 1)) ;; esac
	case "$out" in *"line 12"*) ;; *) echo "  SELF-TEST failure: end of SESSION.md not shown"; failures=$((failures + 1)) ;; esac
	case "$out" in *"line 4"*) echo "  SELF-TEST failure: shows more than 8 lines of SESSION.md"; failures=$((failures + 1)) ;; esac
	[ "$(printf '%s\n' "$out" | wc -l | tr -d ' ')" -le 15 ] || { echo "  SELF-TEST failure: more than 15 lines"; failures=$((failures + 1)); }
	rm -rf "$d"
	if [ "$failures" = 0 ]; then echo "SELF-TEST session-status: OK"; return 0; fi
	echo "SELF-TEST session-status: FAIL ($failures)"; return 1
}

if [ "${1:-}" = "--self-test" ]; then self_test; exit $?; fi
ROOT="${CLAUDE_PROJECT_DIR:-}"
[ -n "$ROOT" ] && [ -d "$ROOT" ] || ROOT="$(cd "$(dirname "$0")/../.." 2>/dev/null && pwd)"
status "$ROOT" 2>/dev/null
exit 0
