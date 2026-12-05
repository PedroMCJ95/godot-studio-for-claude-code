#!/bin/bash
# Creates the repo of a new game from repo-template/ (skill starting-a-new-game).
# Usage: new-game.sh <name> <target-path>     (the path must not exist or must be empty)
#        new-game.sh --self-test              (creates one in a temp dir, checks files, git init, headless Godot start)
# Does: copies repo-template, replaces __NAME__ __SLUG__ __DATE__, copies templates to docs/templates, git init + initial commit with explicit paths (no push).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
# Initial commit (agents with a worktree need a HEAD). Explicit paths, never -A or "."; aborts if any .env other than .env.example gets in.
initial_commit() {
	local dest="$1" x
	command -v git >/dev/null 2>&1 || { echo "NEW-GAME: warning, no git, no initial commit"; return 0; }
	( cd "$dest" || exit 1
	  paths=()
	  for x in $(ls -A "$HERE/repo-template"); do [ "$x" = ".git" ] || paths+=("$x"); done
	  paths+=("docs/templates")
	  git add -- "${paths[@]}" || exit 1
	  if git ls-files | grep -i '\.env' | grep -vxF '.env.example' | grep -q .; then echo "NEW-GAME: FAIL, a .env would get into the commit"; git rm -rq --cached . ; exit 1; fi
	  ident=()
	  [ -n "$(git config user.name)" ] || ident+=(-c user.name=Studio)
	  [ -n "$(git config user.email)" ] || ident+=(-c user.email=studio@localhost)
	  git ${ident[@]+"${ident[@]}"} -c commit.gpgsign=false commit -q -m "Initial studio template (starting-a-new-game)" -- "${paths[@]}" ) || { echo "NEW-GAME: FAIL in the initial commit"; return 1; }
}
create() {
	local name="$1" dest="$2" slug date
	slug="$(printf '%s' "$name" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-|-$//g')"
	date="$(date +%Y-%m-%d)"
	[ -n "$slug" ] || { echo "invalid name"; return 1; }
	if [ -e "$dest" ] && [ -n "$(ls -A "$dest" 2>/dev/null)" ]; then echo "NEW-GAME: FAIL, $dest exists and is not empty"; return 1; fi
	mkdir -p "$dest" || return 1
	cp -R "$HERE/repo-template/." "$dest/" || return 1
	mkdir -p "$dest/docs/templates"; cp "$HERE"/templates/*.md "$dest/docs/templates/"
	find "$dest" -type f \( -name '*.md' -o -name '*.gd' -o -name '*.sh' -o -name '*.yaml' -o -name '*.godot' -o -name '*.tscn' \) -not -path '*/docs/templates/*' \
		-exec sed -i '' -e "s/__NAME__/$name/g" -e "s/__SLUG__/$slug/g" -e "s/__DATE__/$date/g" {} +
	chmod +x "$dest"/tools/*.sh
	( cd "$dest" && git init -q -b master 2>/dev/null || git init -q )
	initial_commit "$dest" || return 1
	echo "NEW-GAME: created $name in $dest (slug $slug)"
}
if [ "${1:-}" = "--self-test" ]; then
	T="$(mktemp -d -t new-game)"; trap 'rm -rf "$T"' EXIT; bad=0
	create "Test Game" "$T/tg" >/dev/null || { echo "SELF-TEST: FAIL creating"; exit 1; }
	D="$T/tg"
	for f in CLAUDE.md project.yaml project.godot .gitignore README.md docs/DESIGN.md docs/STATUS.md docs/BACKLOG.md docs/DECISIONS.md docs/SESSION.md docs/LOG.md \
		docs/templates/pillars.md docs/templates/steam-certification.md docs/reports docs/evidence docs/gates docs/adr prototypes \
		tools/check.sh tools/smoke.sh tools/clean_exit.sh tools/seeds.sh tools/gate.sh tests/selftest.gd tests/cases/a_load_cases.gd tests/cases/example_cases.gd \
		scenes/main.tscn .git .claude/settings.json .claude/hooks/session-status.sh .claude/hooks/read-in-chunks.sh .claude/hooks/report-to-file.sh \
		.claude/rules/core.md .claude/rules/data.md .claude/rules/view.md .claude/rules/ui.md .claude/rules/tests-tools.md .claude/rules/docs.md tools/studio/row_done.sh docs/CREDITS.md; do
		[ -e "$D/$f" ] || { echo "  missing $f"; bad=$((bad+1)); }
	done
	grep -rlE '__NAME__|__SLUG__|__DATE__' "$D" --include='*.md' --include='*.gd' --include='*.sh' --include='*.yaml' --include='*.godot' --include='*.tscn' 2>/dev/null | grep -v '/docs/templates/' | sed 's/^/  placeholder not replaced: /' | { read -r l && { echo "$l"; bad=$((bad+1)); }; }
	[ ! -e "$D/.claude/README-PENDING.md" ] || { echo "  leftover .claude/README-PENDING.md"; bad=$((bad+1)); }
	( cd "$D" && jq . .claude/settings.json >/dev/null 2>&1 ) || { echo "  .claude/settings.json is not valid JSON (jq .)"; bad=$((bad+1)); }
	for h in session-status read-in-chunks report-to-file; do
		[ -x "$D/.claude/hooks/$h.sh" ] || { echo "  hook $h not executable"; bad=$((bad+1)); continue; }
		o="$("$D/.claude/hooks/$h.sh" --self-test 2>&1 | tail -1)"; case "$o" in *"SELF-TEST"*": OK"*) ;; *) echo "  self-test of hook $h: $o"; bad=$((bad+1)) ;; esac
	done
	o="$("$D/tools/studio/row_done.sh" --self-test 2>&1 | tail -1)"; case "$o" in *"SELF-TEST"*": OK"*) ;; *) echo "  self-test of row_done: $o"; bad=$((bad+1)) ;; esac
	for k in name engine language platform stage automation always_ask decision_log max_godot_agents gates state money security irreversible new_product; do
		grep -qE "^[[:space:]]*$k:" "$D/project.yaml" || { echo "  project.yaml without key $k"; bad=$((bad+1)); }
	done
	grep -q '^max_godot_agents: 4' "$D/project.yaml" || { echo "  project.yaml: max_godot_agents is not 4"; bad=$((bad+1)); }
	for r in "$D"/.claude/rules/*.md; do grep -q '^paths:' "$r" && grep -q '"\*\*/' "$r" || { echo "  rule without double paths: $r"; bad=$((bad+1)); }; done
	grep -rliE 'example-game|Example Game' "$D/.claude" "$D/project.yaml" "$D/CLAUDE.md" 2>/dev/null | sed 's/^/  mentions Example Game: /' | { read -r l && { echo "$l"; bad=$((bad+1)); }; }
	grep -q '^stage: concept' "$D/project.yaml" || { echo "  project.yaml without stage concept"; bad=$((bad+1)); }
	grep -q 'name="Test Game"' "$D/project.godot" || { echo "  project.godot without name"; bad=$((bad+1)); }
	for e in .env '.env.*' '*.env' '!.env.example' .godot/ builds/ .claude/worktrees/ .claude/settings.local.json; do grep -qxF "$e" "$D/.gitignore" || { echo "  .gitignore without $e"; bad=$((bad+1)); }; done
	for g in docs/evidence/.gdignore docs/art/.gdignore; do [ -e "$D/$g" ] || { echo "  missing $g"; bad=$((bad+1)); }; done
	[ "$(cd "$D" && git log --oneline 2>/dev/null | wc -l | tr -d ' ')" = 1 ] || { echo "  git log does not have exactly 1 commit"; bad=$((bad+1)); }
	[ -z "$(cd "$D" && git status --short 2>/dev/null)" ] || { echo "  git status is not empty after the commit"; bad=$((bad+1)); }
	( cd "$D" && git ls-files | grep -i '\.env' | grep -vxF '.env.example' | grep -q . ) && { echo "  .env tracked in the commit"; bad=$((bad+1)); }
	( cd "$D" && git ls-files --error-unmatch docs/evidence/.gdignore docs/art/.gdignore >/dev/null 2>&1 ) || { echo "  .gdignore not committed"; bad=$((bad+1)); }
	( cd "$D" && touch .env && git check-ignore -q .env ) || { echo "  .env is not ignored"; bad=$((bad+1)); }
	for s in check smoke clean_exit seeds gate; do "$D/tools/$s.sh" --self-test >/dev/null 2>&1 || { echo "  self-test $s FAIL"; bad=$((bad+1)); }; done
	G=/opt/homebrew/bin/godot
	if [ -x "$G" ]; then
		H="$(mktemp -d)"; L="$(mktemp)"
		HOME="$H" "$G" --headless --path "$D" --import >"$L" 2>&1
		HOME="$H" "$G" --headless --path "$D" --quit-after 30 >>"$L" 2>&1
		HOME="$H" "$G" --headless --path "$D" --script res://tests/selftest.gd >>"$L" 2>&1
		n="$(grep -cE 'SCRIPT ERROR|Parse Error' "$L")"
		[ "$n" = 0 ] || { echo "  headless Godot: $n SCRIPT ERROR / Parse Error"; grep -E 'SCRIPT ERROR|Parse Error' "$L" | head -3; bad=$((bad+1)); }
		grep -q '^SELFTEST: 0 failure' "$L" || { echo "  selftest did not give 0 failures"; bad=$((bad+1)); }
		rm -rf "$H" "$L"
		GODOT_MSG="with Godot"
	else GODOT_MSG="WITHOUT Godot (start skipped)"; fi
	# seeded failure: a broken .gd must make check.sh FAIL
	if [ -x "$G" ]; then
		printf 'extends Node\nfunc x(:\n' > "$D/core/broken.gd"
		"$D/tools/check.sh" >/dev/null 2>&1 && { echo "  check.sh missed a broken .gd"; bad=$((bad+1)); }
		rm -f "$D/core/broken.gd"
	fi
	[ "$bad" = 0 ] && { echo "NEW-GAME SELF-TEST: OK ($GODOT_MSG)"; exit 0; }
	echo "NEW-GAME SELF-TEST: FAIL ($bad)"; exit 1
fi
[ $# -eq 2 ] || { echo "usage: new-game.sh <name> <target-path> | --self-test"; exit 2; }
create "$1" "$2"
