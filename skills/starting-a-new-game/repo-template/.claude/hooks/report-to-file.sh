#!/bin/bash
# SubagentStop hook: report contract. If the subagent's FIRST user message (its brief) has a line “REPORT → <path>” (or “->”)
# and that file does not exist, it blocks the stop once so the agent writes the full report there. Never loops, never fails.
# Usage: stdin = hook JSON (agent_type, agent_transcript_path, stop_hook_active).  --self-test: fake transcript, red (missing file: blocks) and green.
# Relative paths: $CLAUDE_PROJECT_DIR/<path> and $CLAUDE_PROJECT_DIR/.claude/worktrees/*/<path> are tried.
# Adapted from donchitos/claude-code-game-studios (MIT), its validate-agent-artifact.sh. Copyright (c) 2026 Donchitos
# Always exit 0.

JQ=/opt/homebrew/bin/jq
[ -x "$JQ" ] || JQ="$(command -v jq 2>/dev/null)"

exists() {   # path -> 0 if it exists (absolute, or relative in the project or in any worktree)
	local r="$1" p
	case "$r" in
	/*)
		[ -e "$r" ] && return 0
		# absolute path of the main root while the agent works in a worktree: try the same tail under .claude/worktrees/*/
		if [ -n "${CLAUDE_PROJECT_DIR:-}" ]; then
			case "$r" in "$CLAUDE_PROJECT_DIR"/*)
				local rest="${r#"$CLAUDE_PROJECT_DIR"/}"
				for p in "$CLAUDE_PROJECT_DIR"/.claude/worktrees/*/"$rest"; do [ -e "$p" ] && return 0; done ;;
			esac
		fi
		return 1 ;;
	esac
	[ -n "${CLAUDE_PROJECT_DIR:-}" ] || return 1
	[ -e "$CLAUDE_PROJECT_DIR/$r" ] && return 0
	for p in "$CLAUDE_PROJECT_DIR"/.claude/worktrees/*/"$r"; do [ -e "$p" ] && return 0; done
	return 1
}

decide() {   # stdin = hook JSON; prints the block or nothing
	[ -n "$JQ" ] || return 0
	local json type active tr text path
	json="$(cat)"
	active="$(printf '%s' "$json" | "$JQ" -r '.stop_hook_active // false' 2>/dev/null)"
	[ "$active" = "true" ] && return 0
	type="$(printf '%s' "$json" | "$JQ" -r '.agent_type // empty' 2>/dev/null)"
	[ -n "$type" ] || return 0
	tr="$(printf '%s' "$json" | "$JQ" -r '.agent_transcript_path // empty' 2>/dev/null)"
	[ -n "$tr" ] && [ -f "$tr" ] || return 0
	# first user message of the transcript (JSONL); content as text or as blocks
	text="$("$JQ" -rs '[.[] | select((.type // .message.role // .role) == "user")][0] | (.message.content // .content) | if type == "string" then . else (map(select(.type == "text") | .text) | join("\n")) end' "$tr" 2>/dev/null)"
	[ -n "$text" ] || return 0
	path="$(printf '%s\n' "$text" | grep -E '^[[:space:]]*REPORT[[:space:]]*(→|->)' | head -1 | sed -E 's/^[[:space:]]*REPORT[[:space:]]*(→|->)[[:space:]]*//' | awk '{print $1}' | tr -d '`"'"'")"
	[ -n "$path" ] || return 0
	exists "$path" && return 0
	"$JQ" -n --arg r "Report contract: write your full report to $path and then finish with the summary of ≤10 lines." '{decision:"block",reason:$r}'
}

self_test() {
	local d failures=0 out tr
	d="$(mktemp -d -t report-self)"
	export CLAUDE_PROJECT_DIR="$d/proj"
	mkdir -p "$CLAUDE_PROJECT_DIR/.claude/worktrees/w/docs/reports"
	tr="$d/t.jsonl"
	make_tr() {   # $1 = text of the first user message
		"$JQ" -nc --arg t "$1" '{type:"user",message:{role:"user",content:$t}}' >"$tr"
		"$JQ" -nc '{type:"user",message:{role:"user",content:[{type:"text",text:"REPORT → /must/not/be/read.md"}]}}' >>"$tr"
	}
	hook() { "$JQ" -nc --arg tr "$tr" --arg ty "$1" --argjson act "$2" '{agent_type:$ty,agent_transcript_path:$tr,stop_hook_active:$act}' | decide; }
	# red: absolute path that does not exist
	make_tr $'Do something.\nREPORT → '"$d/report.md"$'\nend'
	out="$(hook engineer false)"
	case "$out" in *'"decision": "block"'*"$d/report.md"*) ;; *) echo "  SELF-TEST failure (red): does not block with a missing report"; failures=$((failures + 1)) ;; esac
	# ASCII arrow
	make_tr $'REPORT -> '"$d/report.md"
	out="$(hook engineer false)"
	case "$out" in *block*) ;; *) echo "  SELF-TEST failure (red): does not accept ->"; failures=$((failures + 1)) ;; esac
	# green: stop_hook_active, empty agent_type, existing file
	out="$(hook engineer true)"; [ -z "$out" ] || { echo "  SELF-TEST failure (green): blocks with stop_hook_active"; failures=$((failures + 1)); }
	out="$(hook '' false)"; [ -z "$out" ] || { echo "  SELF-TEST failure (green): blocks with empty agent_type"; failures=$((failures + 1)) ;}
	echo ok >"$d/report.md"; out="$(hook engineer false)"; [ -z "$out" ] || { echo "  SELF-TEST failure (green): blocks with the report written"; failures=$((failures + 1)); }
	# no REPORT line
	make_tr $'Do something without a contract'
	out="$(hook engineer false)"; [ -z "$out" ] || { echo "  SELF-TEST failure (green): blocks without a contract"; failures=$((failures + 1)); }
	# relative: missing => blocks; in a worktree => passes
	make_tr $'REPORT → docs/reports/x.md'
	out="$(hook engineer false)"; case "$out" in *block*) ;; *) echo "  SELF-TEST failure (red): missing relative path does not block"; failures=$((failures + 1)) ;; esac
	echo ok >"$CLAUDE_PROJECT_DIR/.claude/worktrees/w/docs/reports/x.md"
	out="$(hook engineer false)"; [ -z "$out" ] || { echo "  SELF-TEST failure (green): existing relative path in a worktree blocks"; failures=$((failures + 1)); }
	# absolute path of the main root whose file lives in a worktree: passes (red first: missing in both places; green: written in the worktree)
	make_tr $'REPORT → '"$CLAUDE_PROJECT_DIR"$'/docs/reports/y.md'
	out="$(hook engineer false)"; case "$out" in *block*) ;; *) echo "  SELF-TEST failure (red): absolute path missing in root and worktree does not block"; failures=$((failures + 1)) ;; esac
	echo ok >"$CLAUDE_PROJECT_DIR/.claude/worktrees/w/docs/reports/y.md"
	out="$(hook engineer false)"; [ -z "$out" ] || { echo "  SELF-TEST failure (green): root absolute path with the report in a worktree blocks"; failures=$((failures + 1)); }
	# missing transcript / garbage => silence
	out="$(printf 'garbage' | decide)"; [ -z "$out" ] || { echo "  SELF-TEST failure: garbage must pass"; failures=$((failures + 1)); }
	rm -rf "$d"
	if [ "$failures" = 0 ]; then echo "SELF-TEST report-to-file: OK"; return 0; fi
	echo "SELF-TEST report-to-file: FAIL ($failures)"; return 1
}

if [ "${1:-}" = "--self-test" ]; then self_test; exit $?; fi
decide 2>/dev/null
exit 0
