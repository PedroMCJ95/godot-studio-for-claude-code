#!/bin/bash
# PreToolUse hook (matcher Read): refuses to read a whole docs/*.md larger than 40000 bytes (a 200 KB STATUS or BACKLOG
# costs ~50k tokens each) and returns the heading index so the retry uses offset/limit or grep. A read with offset or limit always passes.
# Usage: stdin = hook JSON.  .claude/hooks/read-in-chunks.sh --self-test  (red: whole large doc denied; green: with limit/small/other path passes)
# Adapted from donchitos/claude-code-game-studios (MIT), its validate-read.sh. Copyright (c) 2026 Donchitos
# Always exit 0; only prints output to deny.

JQ=/opt/homebrew/bin/jq
[ -x "$JQ" ] || JQ="$(command -v jq 2>/dev/null)"
THRESHOLD=40000

decide() {   # stdin = JSON; prints the deny JSON or nothing
	[ -n "$JQ" ] || return 0
	local json f off lim size
	json="$(cat)"
	f="$(printf '%s' "$json" | "$JQ" -r '.tool_input.file_path // empty' 2>/dev/null)"
	[ -n "$f" ] || return 0
	case "$f" in */docs/*.md) ;; *) return 0 ;; esac
	off="$(printf '%s' "$json" | "$JQ" -r '.tool_input.offset // empty' 2>/dev/null)"
	lim="$(printf '%s' "$json" | "$JQ" -r '.tool_input.limit // empty' 2>/dev/null)"
	[ -z "$off" ] && [ -z "$lim" ] || return 0
	[ -f "$f" ] || return 0
	size="$(wc -c <"$f" 2>/dev/null | tr -d ' ')"
	[ -n "$size" ] && [ "$size" -gt "$THRESHOLD" ] || return 0
	local index total reason
	total="$(grep -c '' "$f" 2>/dev/null)"
	index="$(grep -n '^#' "$f" 2>/dev/null | head -80)"
	reason="Whole read denied: $f is $size bytes (>$THRESHOLD) and has $total lines. Call Read again with offset and limit on the section you need, or use grep -n. Heading index (line:heading, max 80):
$index"
	"$JQ" -n --arg r "$reason" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$r}}'
}

self_test() {
	local d failures=0 out
	d="$(mktemp -d -t read-self)"
	mkdir -p "$d/docs" "$d/other"
	{ for i in $(seq 1 800); do echo "# Heading $i"; echo "filler text of section $i so that it weighs enough, plenty of real bytes ........................"; done; } >"$d/docs/BIG.md"
	echo "# small" >"$d/docs/SMALL.md"
	cp "$d/docs/BIG.md" "$d/other/BIG.md"
	[ "$(wc -c <"$d/docs/BIG.md")" -gt "$THRESHOLD" ] || { echo "  SELF-TEST failure: the fixture is not big enough"; failures=$((failures + 1)); }
	out="$(printf '{"tool_name":"Read","tool_input":{"file_path":"%s"}}' "$d/docs/BIG.md" | decide)"
	case "$out" in *'"permissionDecision": "deny"'*"Heading 1"*) ;; *) echo "  SELF-TEST failure (red): whole big doc NOT denied or without index"; failures=$((failures + 1)) ;; esac
	printf '%s' "$out" | "$JQ" -e . >/dev/null 2>&1 || { echo "  SELF-TEST failure: output is not valid JSON"; failures=$((failures + 1)); }
	[ "$(printf '%s' "$out" | "$JQ" -r .hookSpecificOutput.permissionDecisionReason | grep -c '^[0-9]*:#')" -le 80 ] || { echo "  SELF-TEST failure: index longer than 80 lines"; failures=$((failures + 1)); }
	out="$(printf '{"tool_input":{"file_path":"%s","limit":50}}' "$d/docs/BIG.md" | decide)"
	[ -z "$out" ] || { echo "  SELF-TEST failure (green): denied with limit"; failures=$((failures + 1)); }
	out="$(printf '{"tool_input":{"file_path":"%s","offset":10}}' "$d/docs/BIG.md" | decide)"
	[ -z "$out" ] || { echo "  SELF-TEST failure (green): denied with offset"; failures=$((failures + 1)); }
	out="$(printf '{"tool_input":{"file_path":"%s"}}' "$d/docs/SMALL.md" | decide)"
	[ -z "$out" ] || { echo "  SELF-TEST failure (green): small doc denied"; failures=$((failures + 1)); }
	out="$(printf '{"tool_input":{"file_path":"%s"}}' "$d/other/BIG.md" | decide)"
	[ -z "$out" ] || { echo "  SELF-TEST failure (green): denied outside docs/"; failures=$((failures + 1)); }
	mkdir -p "$d/.claude/worktrees/w/docs"; cp "$d/docs/BIG.md" "$d/.claude/worktrees/w/docs/"
	out="$(printf '{"tool_input":{"file_path":"%s"}}' "$d/.claude/worktrees/w/docs/BIG.md" | decide)"
	case "$out" in *deny*) ;; *) echo "  SELF-TEST failure (red): big doc inside worktrees/*/docs not denied"; failures=$((failures + 1)) ;; esac
	out="$(printf 'garbage, not json' | decide)"
	[ -z "$out" ] || { echo "  SELF-TEST failure: garbage input must pass silently"; failures=$((failures + 1)); }
	rm -rf "$d"
	if [ "$failures" = 0 ]; then echo "SELF-TEST read-in-chunks: OK"; return 0; fi
	echo "SELF-TEST read-in-chunks: FAIL ($failures)"; return 1
}

if [ "${1:-}" = "--self-test" ]; then self_test; exit $?; fi
decide 2>/dev/null
exit 0
