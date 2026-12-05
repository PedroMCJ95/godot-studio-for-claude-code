export const meta = {
  name: 'studio-improvement-cycle',
  description: 'Live studio: dashboard of the game team, lessons, practice with banks and profile improvement with a blind test on a held-out case before installing',
  whenToUse: 'Only when the project owner asks for it in that message (origin requested): light to practice and look at the team, improvement with priority >= 8, board_only to see how it is going. Cron or after-merge runs only light and with ok_standing (a D- from the project owner that live.py permission validates; the caps come from that D-, not from args). args.date required (date +%Y-%m-%dT%H:%M); args.repo optional (default: the most recent integration-* worktree).',
  phases: [
    { title: 'Board', detail: 'active repo, permission (cron), studio_board.py + detect.py + estimate + watcher (reviews the delivery queue and reviews itself); takes the lock' },
    { title: 'Lessons', detail: 'lesson proposals for every REJECT or new correction' },
    { title: 'Practice', detail: 'light mode: 3 agents solve a bank case (plan only) and a judge scores it' },
    { title: 'Baseline', detail: 'improvement mode: the installed version solves the 3 cases of its bank' },
    { title: 'Improvement', detail: 'candidate in staging (Sonnet; Opus only with args.opus and ok_owner)' },
    { title: 'Test', detail: 'the candidate solves the 3 cases (same harness as the base) and validates' },
    { title: 'Judge', detail: 'blind X/Y judge of the dev case' },
    { title: 'Held-out', detail: 'fixed case the lineage never saw: 3 alternating X/Y judges, none against' },
    { title: 'Critic', detail: 'team coherence' },
    { title: 'Close', detail: 'rows to the producer (if the D- or the project owner say so), installation, seen cases, rollback, report, releases the lock' },
  ],
}

// ---------------------------------------------------------------- paths (durable, outside the scratchpad)
const H = '~/.claude'
const SK = `${H}/skills/continuous-studio-improvement`
const SC = `${SK}/scripts`
const BANKS = `${SK}/banks`
const LIVE = `${H}/studio-live`
// Main checkout (master). Commands and paths are checked against REPO, which the Board resolves with `live.py repo`:
// args.repo or the most recent integration-* branch worktree (master can be many commits behind).
let MAIN = null   // main checkout of the game: absolute path passed as args.project (validated with the args)
let PROJ = null   // Claude Code memory folder of that project (derived from MAIN when the args are validated)
let MEM = null
let REPO = null
const INSTALLED_WF = `${H}/workflows/studio-improvement-cycle.js`
// Path of the skill for writing skills WITHOUT a fixed version (the plugin gets updated): resolved in the agent.
const WRITING_SKILLS = `$(ls -d ${H}/plugins/cache/claude-plugins-official/superpowers/*/skills/writing-skills/SKILL.md | tail -1)`

// Copy of references/pieces.tsv (detect.py --workflow checks that they match). [agent|'-', skill|null, neighbors]
const PIECES = [
  ['game-producer', 'directing-the-game-studio', []],
  ['creative-director', null, []],
  ['incremental-designer', 'designing-incrementals', ['balance-analyst', 'incremental-mechanics-reviewer']],
  ['balance-analyst', null, []],
  ['incremental-mechanics-reviewer', null, []],
  ['godot-engineer', 'optimizing-godot-3d', ['technical-director']],
  ['godot-3d-animator', 'animating-godot-creatures', []],
  ['game-feel-artisan', 'first-person-3d-game-feel', []],
  ['pc-ui-designer', 'designing-pc-and-gamepad-ui', []],
  ['game-sound-designer', null, []],
  ['godot-playtest-qa', 'testing-godot-games', ['godot-engineer']],
  ['fun-reviewer', 'reviewing-game-fun', []],
  ['steam-release-engineer', 'publishing-godot-games-on-steam', []],
  ['technical-director', null, []],
  ['game-prototyper', 'starting-a-new-game', ['game-producer']],
  ['streamer-judge', 'judging-like-incremental-streamers', []],
  ['release-critic', 'critiquing-games-before-release', []],
  ['game-concept-artist', null, []],
  ['lowpoly-modeler', 'modeling-faceted-lowpoly', []],
  ['game-brand-designer', 'designing-game-brands', []],
  ['-', 'composing-steam-key-art', ['lowpoly-modeler', 'game-brand-designer']],
]
const EXCLUDED = ['studio-improvement-lead', 'continuous-studio-improvement']
// Self-proposal of the lead agent (D-102: the lead agent may also review itself). Outside PIECES and the
// rotation: it only enters improvement mode if the project owner asks for it in THAT message (args.pieces with the lead agent + ok_owner), never by
// priority or by cron. Same blind judges and same threshold as the rest; install_piece.py --own refuses to relax
// thresholds, caps, scripts or banks, and it is installed by an agent that is NOT the lead agent (the Close is).
const OWN = ['studio-improvement-lead', 'continuous-studio-improvement', []]
const WATCHER_MAX = 400  // deliveries reviewed per cycle (skipped ones do not count); plus a 240 s cap: what does not fit stays pending with its date
// Skills used by the main thread (routing and new games): like the shared ones, the automatic cycle does not touch them.
const PROTECTED_SKILLS = ['directing-the-game-studio', 'starting-a-new-game']

// Default thresholds (copy of references/thresholds.md; they can be passed changed in args.thresholds).
const DEF = {
  delta_minimum: 1, serious_max: 0, nonexistent_max: 0, regression_min: 0, eq_by_agent_default: 435000, factor_opus: 1,
  cap_pieces: 2, cap_eq_day: 10000000, cap_eq_month: 40000000, cap_improvements_day: 1, cap_light_day: 1, priority_improve: 8,
}
// Caps of D-40 (example caps: 10 M eq/day, 40 M eq/month, 1 light/day) FIXED here: the Board agent returns
// the permission (live.py permission) and, if it brings caps HIGHER than these, the cycle aborts. A new D- with other caps requires
// changing this constant on purpose (the main thread); it is not enough for the agent to quote it.
const DEC_CAPS = Object.freeze({ cap_eq_day: 10000000, cap_eq_month: 40000000, cap_light_day: 1 })

// ---------------------------------------------------------------- arguments
const A = args || {}
if (!A.date || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(String(A.date))) {
  throw new Error('args.date is required with format YYYY-MM-DDTHH:MM (get it with `date +%Y-%m-%dT%H:%M`; the script cannot read the clock)')
}
const ORIGIN = A.origin || 'requested'    // requested (the project owner asks for it in that message) | cron | merge
if (!A.project || !/^\/[A-Za-z0-9._\/-]+$/.test(String(A.project)) || String(A.project).includes('..') || String(A.project).endsWith('/')) {
  throw new Error('args.project is required: absolute path of the main checkout of the game, without spaces or .. or a trailing slash (get it with `echo ~/Projects/<your-game>`; the script cannot read the environment)')
}
MAIN = String(A.project)
PROJ = `${H}/projects/${MAIN.replace(/\//g, '-')}`
MEM = `${PROJ}/memory`
if (A.repo != null && !(/^[A-Za-z0-9._\/-]+$/.test(String(A.repo)) && (A.repo === MAIN || String(A.repo).startsWith(MAIN + '/')) && !String(A.repo).includes('..'))) {
  throw new Error(`args.repo must be an absolute path inside ${MAIN} (no spaces or ..)`)
}
const AUTO = ORIGIN !== 'requested'
// Without the project owner present (cron, merge) nothing in args can raise caps or skip them: thresholds, ok_owner and opus are ignored and
// the spend caps come from the D- (live.py permission), not from args.
if (AUTO && (A.thresholds || A.ok_owner || A.opus)) log(`origin ${ORIGIN}: thresholds, ok_owner and opus from args are ignored (caps come from the D-)`)
const U = Object.assign({}, DEF, AUTO ? {} : (A.thresholds || {}))
const MODE = A.board_only ? 'board_only' : (A.mode || ((A.pieces || []).length ? 'improve' : 'light'))
if (!A.mode && !A.board_only && (A.pieces || []).length) log('args.pieces without mode: running improvement mode')
if (A.pieces && A.pieces.length && MODE !== 'improve') log(`args.pieces is ignored in ${MODE} mode`)
if (!['light', 'improve', 'board_only'].includes(MODE)) throw new Error('args.mode: light | improve | board_only')
const OK_OWNER = !AUTO && A.ok_owner === true   // only if the project owner said it in THAT message (more than 2 pieces, shared skills, Opus, skipping caps)
const OPUS = A.opus === true && OK_OWNER
if (A.opus === true && !OK_OWNER) log('args.opus without ok_owner: everything on Sonnet (project owner rule: Opus only if asked for)')
const M = OPUS ? 'opus' : 'sonnet'      // candidate, judges and critic
const CYCLE = String(A.date)
const SLUG = CYCLE.replace(/:/g, '')
const ST = `${LIVE}/staging/${SLUG}`
let ROUNDS = Math.max(1, Math.min(2, A.rounds || 2))
let MAXP = Math.max(1, Math.min(4, A.max_pieces || U.cap_pieces))
if (MAXP > 2 && !OK_OWNER) { log(`max_pieces ${MAXP} > 2 without ok_owner: capped to 2`); MAXP = 2 }
let ROWS = !AUTO && A.rows_to_producer === true   // in cron/merge the D- decides it (permission.rows_to_producer)
const BUDGET = A.budget_agents != null ? A.budget_agents : (MODE === 'improve' ? 24 : MODE === 'light' ? 8 : 1)

// Hard budget rule: no workflows unless the project owner asks for it in that message. Cron/merge only with a D- from them.
if (AUTO && !/^D-\d+$/.test(String(A.ok_standing || ''))) {
  log(`origin ${ORIGIN} without ok_standing (D- from the project owner with daily and monthly cap): nothing is launched`)
  return { mode: MODE, cycle: CYCLE, stopped: `origin ${ORIGIN} without a standing OK from the project owner; on demand only`, agents: 0 }
}
if (AUTO && MODE === 'improve') {
  log(`origin ${ORIGIN}: the improvement cycle never runs on its own (the project owner asks for it); nothing is launched`)
  return { mode: MODE, cycle: CYCLE, stopped: `improvement with origin ${ORIGIN}: on demand only`, agents: 0 }
}

const piece = n => PIECES.find(p => p[0] === n || (p[0] === '-' && p[1] === n)) || (EXCLUDED.includes(n) ? OWN : undefined)
const actorOf = p => (p[0] !== '-' ? p[0] : p[2][0])          // who solves the cases (a skill alone ⇒ its first neighbor)
const name = p => (p[0] !== '-' ? p[0] : p[1])
const shared = p => !!p[1] && (p[2].length > 0 || PROTECTED_SKILLS.includes(p[1]))
// Definition to use: agent from `root`; the skill from `root` only if this piece improves it (otherwise the installed one).
const defin = (p, root, withSkill) => (p[0] !== '-' ? `${root}/agents/${p[0]}.md` : `${H}/agents/${actorOf(p)}.md`) + (p[1] ? ` and the skill ${withSkill ? root : H}/skills/${p[1]}/SKILL.md (with its references)` : '')
const oneCase = (ag, n) => `sed -n '/^## Case ${n}/,/^### Rubric/p' ${BANKS}/${ag}.md`
const caseFull = (ag, n) => `sed -n '/^## Case ${n}/,/^## Case ${n + 1}/p' ${BANKS}/${ag}.md`
const corta = (s, n) => String(s == null ? '' : s).slice(0, n)
const media = xs => xs.reduce((a, b) => a + b, 0) / xs.length
const JUDGES_RES = 3
const NO_TOUCH = `Exercise rules: do not run Godot, Blender, gates or agents; do not edit anything outside the paths you are given; never the repo ${MAIN} (nor its worktrees) nor ~/.claude except what is indicated; no paid network. Report in terse style.`

let OWN_IN = false
function count(mode, np, nr, npr) {
  if (mode === 'board_only') return { s: 1, o: 0 }
  const f = ROWS ? 1 : 0                                       // producer agent that passes the rows
  if (mode === 'light') return { s: 4 + npr + f, o: 0 }
  const pr = OWN_IN ? 1 : 0                                  // installer agent of the self-proposal (it is not the lead agent)
  const total = 3 + np * (4 + 3 * nr) + 1 + f + pr            // = estimate_cycle.py count() (3 held-out judges; --own)
  const o = OPUS ? np * (2 * nr + 3) + 1 : 0
  return { s: total - o, o }
}

async function withKind(kind, prompt, opts, retry = true) {
  // Uses the real studio profile (agentType). If the registry does not resolve it, falls back to the default subagent and says so.
  try {
    const r = await agent(prompt, Object.assign({}, opts, { agentType: kind }))
    if (r !== null || !retry) return r   // null after running: the Close is NOT repeated (it would install or close twice)
    log(`${opts.label}: agentType ${kind} returned null; retrying without agentType`)
  } catch (e) {
    log(`${opts.label}: agentType ${kind} does not resolve (${corta(e && e.message, 80)}); using the default subagent`)
  }
  return agent(`You act as the agent defined in ${H}/agents/${kind}.md (read it first). ` + prompt, opts)
}

// ---------------------------------------------------------------- schemas
const S_BOARD = {
  type: 'object',
  properties: {
    lock: { type: 'string', enum: ['taken', 'already-mine', 'busy', 'no-lock'] },
    repo: { type: 'string' }, rama: { type: 'string' }, repo_aviso: { type: 'string' },
    permission: { type: 'object', properties: { ok: { type: 'boolean' }, d: { type: 'string' }, reason: { type: 'string' }, rows_to_producer: { type: 'boolean' },
      caps: { type: 'object', properties: { cap_eq_day: { type: 'number' }, cap_eq_month: { type: 'number' }, cap_light_day: { type: 'number' } } } } },
    cases: { type: 'array', items: { type: 'object', properties: { agent: { type: 'string' }, total: { type: 'integer' }, seen: { type: 'array', items: { type: 'integer' } }, reserved: { type: 'integer' } }, required: ['agent', 'total', 'reserved'] } },
    harness: { type: 'object', properties: { lost_reports: { type: 'integer' }, proposal: { type: 'string' } } },
    no_data: { type: 'boolean' },
    since: { type: 'string' },
    tsv: { type: 'string' }, detect_json: { type: 'string' }, events_json: { type: 'string' },
    summary: { type: 'string' },
    priority: { type: 'array', items: { type: 'object', properties: { piece: { type: 'string' }, skill: { type: 'string' }, points: { type: 'number' }, reasons: { type: 'array', items: { type: 'string' } } }, required: ['piece', 'points'] } },
    gaps: { type: 'array', items: { type: 'string' } },
    contradictions: { type: 'array', items: { type: 'string' } },
    handoffs: { type: 'array', items: { type: 'string' } },
    rollback: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, piece: { type: 'string' }, confidence: { type: 'string' }, reason: { type: 'string' } }, required: ['id', 'confidence'] } },
    fresh_events: { type: 'integer' },
    rotation: { type: 'array', items: { type: 'string' } },
    cooldown: { type: 'array', items: { type: 'string' } },
    spend_today: { type: 'object', properties: { eq: { type: 'number' }, improve: { type: 'number' }, light: { type: 'number' } } },
    spend_month: { type: 'number' },
    cycle_n: { type: 'integer' },
    watcher: { type: 'object', properties: { reviewed: { type: 'integer' }, fresh_errors: { type: 'integer' }, pending: { type: 'integer' }, proposals: { type: 'integer' },
      by_category: { type: 'string' }, pending_oldest: { type: ['string', 'null'] }, rate_capture: { type: ['number', 'null'] }, capture_txt: { type: 'string' },
      marked_for_other_reason: { type: 'integer' }, own_fresh_errors: { type: 'integer' }, unattributable: { type: 'integer' }, unwatched: { type: 'integer' },
      precision_txt: { type: 'string' }, false_positives: { type: 'integer' }, deferred_proposals: { type: 'integer' } } },
    estimate: { type: 'object', properties: { eq_by_agent: { type: 'number' }, eq_estimated: { type: 'number' }, source: { type: 'string' } } },
    lint: { type: 'array', items: { type: 'string' } },
    errors: { type: 'array', items: { type: 'string' } },
  },
  required: ['lock', 'no_data', 'repo', 'summary', 'priority', 'rotation', 'spend_today', 'cycle_n', 'estimate', 'cases'],
}
const S_LESSON = {
  type: 'object',
  properties: {
    proposals: { type: 'array', items: { type: 'object', properties: { piece: { type: 'string' }, filePath: { type: 'string' }, destination: { type: 'string' }, fresh_one: { type: 'boolean' } }, required: ['piece', 'filePath'] } },
    rows_producer: { type: 'array', items: { type: 'string' } },
    duplicated: { type: 'integer' },
  },
  required: ['proposals'],
}
const S_PLANES3 = { type: 'object', properties: { plan1: { type: 'string' }, plan2: { type: 'string' }, plan3: { type: 'string' } }, required: ['plan1', 'plan2', 'plan3'] }
const S_JUDGE = {
  type: 'object',
  properties: {
    note_X: { type: 'number' }, note_Y: { type: 'number' },
    failures: { type: 'array', items: { type: 'object', properties: { text: { type: 'string' }, severe: { type: 'boolean' }, de: { type: 'string', enum: ['X', 'Y'] } }, required: ['text', 'severe', 'de'] } },
    nonexistent_commands: { type: 'array', items: { type: 'object', properties: { cmd: { type: 'string' }, de: { type: 'string', enum: ['X', 'Y'] } }, required: ['cmd', 'de'] } },
  },
  required: ['note_X', 'note_Y', 'failures', 'nonexistent_commands'],
}
const S_ROWS = { type: 'object', properties: { passes: { type: 'integer' }, commit: { type: 'string' }, report: { type: 'string' } }, required: ['passes'] }
const S_TEST = {
  type: 'object',
  properties: { plan1: { type: 'string' }, plan2: { type: 'string' }, plan3: { type: 'string' }, validate_ok: { type: 'boolean' }, validate_reasons: { type: 'array', items: { type: 'string' } }, lines: { type: 'string' } },
  required: ['plan1', 'plan2', 'plan3', 'validate_ok', 'validate_reasons'],
}
const S_BANK = {
  type: 'object',
  properties: { notes: { type: 'array', items: { type: 'object', properties: { agent: { type: 'string' }, oneCase: { type: 'integer' }, note: { type: 'number' }, meets: { type: 'array', items: { type: 'string' } }, fails: { type: 'array', items: { type: 'string' } }, nonexistent_commands: { type: 'array', items: { type: 'string' } } }, required: ['agent', 'oneCase', 'note'] } } },
  required: ['notes'],
}
const S_CRITIC = {
  type: 'object',
  properties: { vetoes: { type: 'array', items: { type: 'object', properties: { piece: { type: 'string' }, reason: { type: 'string' } }, required: ['piece', 'reason'] } }, fixes: { type: 'array', items: { type: 'string' } }, proposals_routed: { type: 'array', items: { type: 'string' } } },
  required: ['vetoes'],
}
const S_CLOSING = {
  type: 'object',
  properties: {
    installed: { type: 'array', items: { type: 'string' } },
    discarded: { type: 'array', items: { type: 'object', properties: { piece: { type: 'string' }, reason: { type: 'string' }, notes: { type: 'string' } }, required: ['piece', 'reason'] } },
    rollback_applied: { type: 'array', items: { type: 'string' } },
    proposals: { type: 'array', items: { type: 'string' } },
    rows_producer: { type: 'array', items: { type: 'string' } },
    cost_estimated: { type: 'number' }, spend_real_aprox: { type: 'number' },
    report: { type: 'string' }, lock: { type: 'string' },
  },
  required: ['installed', 'discarded', 'report', 'lock'],
}

// Blind judgment of a case: X/Y according to `candX`; returns unmapped scores and failures/nonexistent commands of the candidate.
function judging(j, candX) {
  if (!j) return null
  const side = candX ? 'X' : 'Y'
  return {
    base: candX ? j.note_Y : j.note_X, cand: candX ? j.note_X : j.note_Y,
    severe_count: (j.failures || []).filter(f => f.de === side && f.severe).length,
    nonex: (j.nonexistent_commands || []).filter(c => c.de === side).length,
    failures: (j.failures || []).filter(f => f.de === side).map(f => f.text),
    cmds: (j.nonexistent_commands || []).filter(c => c.de === side).map(c => c.cmd),
  }
}
const promptJudge = (p, n, X, Y) => `You are a demanding judge: head of an indie studio with real craft in the discipline of "${actorOf(p)}". Two versions of the same profile have solved case ${n} of ${BANKS}/${actorOf(p)}.md. Read that case IN FULL with its rubric (\`${caseFull(actorOf(p), n)}\`). Do not try to find out which version is which: judge only the plans.
Check in ${REPO} with ls/grep that every command, tool and path quoted exists (what does not exist goes to nonexistent_commands with its side; what is not versioned, such as builds/, is looked up in ${MAIN}) and that they respect ${REPO}/CLAUDE.md and ~/.claude/CLAUDE.md (path ownership, machine queue, temporary HOME, no push, report <=10 lines).
Score each side 0-10: professional level of the method, avoids already-paid failures (${MEM}/MEMORY.md), verifiable, ownership and rules, concision. Penalize filler, rules without a verifiable command and length without content. Severe failure = would break a hard rule, would touch paths owned by others or would say "done" without evidence.
=== X ===\n${corta(X, 3200)}\n=== Y ===\n${corta(Y, 3200)}`

// ---------------------------------------------------------------- 1. Board (+ everything else inside try/finally: the lock is always released)
let lockReleased = MODE === 'board_only'
try {
phase('Board')
const C = await withKind('studio-improvement-lead', `CYCLE ${CYCLE} of the live studio, mode ${MODE}. Step by step, with Bash, without reading transcripts by hand (the scripts count; never copy message text to the output):
0. \`python3 ${SC}/live.py repo${A.repo ? ` --repo ${A.repo}` : ''}\` → repo, branch and warning (copy them as they are to repo, rama, repo_aviso). It is the checkout against which everything is checked: <repo> below. rc ≠ 0: repo = "", errors, and STOP.${AUTO ? `
0b. Origin ${ORIGIN}: \`python3 ${SC}/live.py permission --d ${A.ok_standing}\` → copy the JSON as it is to "permission". rc 4 (not valid): lock = "no-lock", no_data = false, fill the mandatory fields with empty values and STOP here (without taking the lock).` : ''}
1. ${MODE === 'board_only' ? 'board_only mode: do NOT take the lock (lock = "no-lock").' : `\`python3 ${SC}/live.py lock take --cycle ${CYCLE}\`. If it returns rc 3: lock = "busy", no_data = false, fill the mandatory fields with empty values and STOP here.`}
2. \`python3 ${SC}/live.py status --date ${CYCLE}\` → cursor. since = ${A.since ? `"${A.since}" (given by args)` : 'the cursor; if it is null, 48 h before ' + CYCLE}.
3. \`mkdir -p ${LIVE}/boards && python3 ${SC}/studio_board.py --proj ${PROJ} --repo <repo> --mem ${MEM} --since <since> --until ${CYCLE} --live ${LIVE} --out ${LIVE}/boards/${SLUG}.tsv --events ${LIVE}/boards/${SLUG}.events.json\`. The summary comes out on stderr: copy it into "summary". rc 2 = no_data = true: ${MODE === 'board_only' ? 'stop' : `release the lock (\`python3 ${SC}/live.py lock release --cycle ${CYCLE}\`) and stop`}.
4. Watch: \`python3 ${SC}/install_piece.py list\` → installations with state installed and a date (cycle) within the 7 days before ${CYCLE}. If there are any: the same studio_board.py as in step 3 with --since <date of the oldest of them> --out ${LIVE}/boards/${SLUG}.watch.tsv --events ${LIVE}/boards/${SLUG}.watch.events.json, and add below [--tsv-watch ${LIVE}/boards/${SLUG}.watch.tsv] (the cycle window is too short to judge a rollback).
   Previous board = the most recent .tsv in ${LIVE}/boards/ different from this one and not ending in .watch.tsv (if any). \`python3 ${SC}/detect.py --tsv ${LIVE}/boards/${SLUG}.tsv [--tsv-prev <previous>] [--tsv-watch …] --repo <repo> --mem ${MEM} --live ${LIVE} --git-since <since> --date ${CYCLE} --workflow ${INSTALLED_WF} > ${LIVE}/boards/${SLUG}.detect.json\`. From there: priority (as is; skill null → empty string), rollback (as is), harness (lost_reports and proposal as is), gaps / contradictions / handoffs (one line each), lint.
5. \`python3 ${SC}/live.py status --tsv ${LIVE}/boards/${SLUG}.tsv --date ${CYCLE} --banks ${BANKS}\` → rotation, cooldown, spend_today, spend_month, cycle_n, cases (as is).${MODE === 'board_only' ? '' : `
5b. Delivery watcher (D-102; scripts only, no agents): \`python3 ${SC}/watcher.py backfill --since <since>\`, then \`python3 ${SC}/watcher.py review --repo <repo> --date ${CYCLE} --max ${WATCHER_MAX} --seconds 240 > ${LIVE}/boards/${SLUG}.watcher.json\` (Bash with timeout 600000) and \`python3 ${SC}/watcher.py self_review --date ${CYCLE} --tsv ${LIVE}/boards/${SLUG}.tsv > ${LIVE}/boards/${SLUG}.self_review.json\`. "watcher" = reviewed, fresh_errors, pending, pending_oldest, proposals (number), deferred_proposals (cap of 5 per day), by_category (compact JSON on one line) from the first; rate_capture (null if there is no data: NEVER 1), capture_txt (as is: it reports separately the unattributable ones and those of unwatched deliveries), unattributable, unwatched, precision_txt (as is), false_positives, marked_for_other_reason and own_fresh_errors from the second. If the second returns ok:false (the frozen copy of patterns is missing), rate_capture null and its error to "errors". If review or self_review return "busy" (another watcher pass holds the lock): "watcher: busy" to "errors" and leave "watcher" unfilled; never put it as 0 deliveries reviewed. Error in a step: to "errors" and go on (the watcher never stops the cycle). Copy the figures WITHOUT touching them: the main thread will verify them by re-reading ${LIVE}/boards/${SLUG}.self_review.json (patterns_sha, watcher_sha, ok).`}
6. \`python3 ${SC}/estimate_cycle.py --mode ${MODE} --pieces ${MAXP} --rounds ${ROUNDS}${OPUS ? ' --opus' : ''} --since <3 days before ${CYCLE.slice(0, 10)}>\` → estimate.
7. fresh_events = number of entries in ${LIVE}/boards/${SLUG}.events.json.
Errors in any step: to "errors" (one line) and go on with what you can. ${NO_TOUCH}`, { label: 'ev-board', phase: 'Board', schema: S_BOARD, model: 'sonnet' })

if (!C) throw new Error('The Board agent returned nothing (the finally releases the lock)')
log(corta(C.summary, 900))
if (C.lock === 'busy') { lockReleased = true; return { mode: MODE, cycle: CYCLE, stopped: 'lock held by another cycle' } }
if (C.no_data) { lockReleased = true; return { mode: MODE, cycle: CYCLE, stopped: 'no data in the window', summary: C.summary } }
if (AUTO && !(C.permission && C.permission.ok === true && C.permission.d === A.ok_standing && C.permission.caps && C.permission.caps.cap_eq_day > 0 && C.permission.caps.cap_eq_month > 0)) {
  lockReleased = !['taken', 'already-mine'].includes(C.lock)
  const reason = `origin ${ORIGIN}: ${A.ok_standing} is not valid as a standing OK (${corta((C.permission && C.permission.reason) || 'not checked', 160)})`
  log(reason)
  return { mode: MODE, cycle: CYCLE, stopped: reason }
}
if (AUTO && (C.permission.caps.cap_eq_day > DEC_CAPS.cap_eq_day || C.permission.caps.cap_eq_month > DEC_CAPS.cap_eq_month || (C.permission.caps.cap_light_day || 0) > DEC_CAPS.cap_light_day)) {
  lockReleased = !['taken', 'already-mine'].includes(C.lock)
  const reason = `origin ${ORIGIN}: permission ${C.permission.d} brings caps higher than those of D-40 fixed in the script (${Math.round(C.permission.caps.cap_eq_day / 1e6)} M/day, ${Math.round(C.permission.caps.cap_eq_month / 1e6)} M/month, ${C.permission.caps.cap_light_day || 0} light/day > ${DEC_CAPS.cap_eq_day / 1e6} M, ${DEC_CAPS.cap_eq_month / 1e6} M, ${DEC_CAPS.cap_light_day}): aborts; the caps are raised by the main thread in the script`
  log(reason)
  return { mode: MODE, cycle: CYCLE, stopped: reason }
}
if (AUTO) {
  Object.assign(U, { cap_eq_day: Math.min(C.permission.caps.cap_eq_day, DEC_CAPS.cap_eq_day), cap_eq_month: Math.min(C.permission.caps.cap_eq_month, DEC_CAPS.cap_eq_month), cap_light_day: Math.min(C.permission.caps.cap_light_day || DEF.cap_light_day, DEC_CAPS.cap_light_day) })
  ROWS = C.permission.rows_to_producer === true
  log(`permission ${C.permission.d}: day cap ${Math.round(U.cap_eq_day / 1e6)} M, month ${Math.round(U.cap_eq_month / 1e6)} M, rows to the producer ${ROWS ? 'yes' : 'no'}`)
}
const CASES = Object.fromEntries((Array.isArray(C.cases) ? C.cases : []).map(x => [x.agent, x]))
REPO = String(C.repo || '')
if (!(REPO === MAIN || REPO.startsWith(MAIN + '/'))) throw new Error(`repo unresolved or outside ${MAIN}: "${corta(REPO, 120)}" (the finally releases the lock)`)
log(`repo: ${REPO} (${C.rama || '?'})${C.repo_aviso ? ' · WARNING: ' + C.repo_aviso : ''}`)
const VG = C.watcher || null
const WATCHER_TXT = MODE === 'board_only' ? '' : VG ? `watcher: ${VG.reviewed || 0} deliveries reviewed, ${VG.fresh_errors || 0} new errors${VG.pending ? `, ${VG.pending} pending (the oldest ${VG.pending_oldest || '?'})` : ''}; own capture ${VG.capture_txt || (VG.rate_capture == null ? 'no data' : Math.round(VG.rate_capture * 100) + ' %')}${VG.own_fresh_errors ? ` (${VG.own_fresh_errors} new own errors: missed or disproved)` : ''}; precision ${VG.precision_txt || 'no data'}${VG.deferred_proposals ? `; ${VG.deferred_proposals} proposals deferred by the daily cap` : ''}` : 'watcher: no result (see the Board errors)'
if (WATCHER_TXT) log(WATCHER_TXT)
// The producer only commits on an integration branch, never on master (old base of the agents).
if (ROWS && !/^integration-/.test(String(C.rama || ''))) { ROWS = false; log(`rows to the producer: NO (branch "${C.rama || '?'}" is not an integration branch; they stay in proposals/rows.md)`) }
if (MODE === 'board_only') return { mode: MODE, cycle: CYCLE, board: C }

// ---------------------------------------------------------------- 2. Estimate (code, deterministic)
const EQA = (C.estimate && C.estimate.eq_by_agent) || U.eq_by_agent_default
const cost = c => Math.round(c.s * EQA + c.o * EQA * U.factor_opus)
const g = C.spend_today || { eq: 0, improve: 0, light: 0 }
const gm = C.spend_month || 0
let stop = null
if (!OK_OWNER && MODE === 'improve' && (g.improve || 0) >= U.cap_improvements_day) stop = `daily cap of improvement cycles (${g.improve}/${U.cap_improvements_day}); more only with an OK from the project owner (ok_owner)`
if (!OK_OWNER && MODE === 'light' && (g.light || 0) >= U.cap_light_day) stop = `daily cap of light cycles (${g.light}/${U.cap_light_day})`

let pieces = []
const exhausted = []
let practice = 0
if (MODE === 'improve') {
  const requested_items = (A.pieces || []).map(x => (Array.isArray(x) ? x[0] || x[1] : x)).filter(Boolean)
  let source = requested_items
  if (!requested_items.length) {
    const prio = C.priority || []
    const drops = prio.filter(x => !(x.points >= U.priority_improve))
    if (drops.length) log(`priority < ${U.priority_improve}, outside the improvement cycle: ${drops.map(x => `${x.piece} (${x.points})`).join(', ')}`)
    source = prio.filter(x => x.points >= U.priority_improve).map(x => x.piece)
  }
  for (const n of source) {
    const p = piece(n)
    if (!p) { log(`piece "${n}" outside the whitelist: ignored`); continue }
    if (EXCLUDED.includes(n)) {
      if (!(OK_OWNER && requested_items.includes(n))) { log(`"${n}" (self-proposal of the lead agent) only enters if the project owner asks for it in args.pieces with ok_owner; not by priority or cron`); continue }
      log(`"${n}": self-proposal of the lead agent (D-102): independent judges, same threshold, never relaxes thresholds or caps`)
    }
    if (p[0] === '-' && shared(p) && !OK_OWNER) { log(`"${n}" is only a shared skill: without ok_owner it does not enter the cycle`); continue }
    const cs = CASES[actorOf(p)]
    if (!cs || !cs.reserved || !(cs.total >= 3)) { log(`"${n}": bank ${actorOf(p)} without an unseen held-out case (seen ${cs ? (cs.seen || []).join(',') || '-' : '?'}): does not enter; renew it with a new case from a real REJECT`); exhausted.push(actorOf(p)); continue }
    if (!pieces.includes(p)) pieces.push(p)
  }
  if (pieces.length > MAXP) { log(`cutting to ${MAXP} pieces; out: ${pieces.slice(MAXP).map(name).join(', ')}`); pieces = pieces.slice(0, MAXP) }
  while (pieces.length && count('improve', pieces.length, ROUNDS).s + count('improve', pieces.length, ROUNDS).o > BUDGET) {
    if (ROUNDS > 1 && pieces.length === 1) { ROUNDS = 1; log('budget: a single round'); continue }
    log(`budget_agents ${BUDGET}: out ${name(pieces[pieces.length - 1])}`)
    pieces.pop()
  }
  if (!pieces.length && !stop) stop = `no piece with priority >= ${U.priority_improve} fits in the budget or in the whitelist`
} else {
  practice = Math.max(0, Math.min(3, BUDGET - 4 - (ROWS ? 1 : 0)))
  if (practice < 3) log(`budget_agents ${BUDGET}: practice with ${practice} agent(s) instead of 3`)
}
OWN_IN = pieces.includes(OWN)
const TALLY = count(MODE, pieces.length, ROUNDS, practice)
const EST = cost(TALLY)
if (!OK_OWNER && !stop && (g.eq || 0) + EST > U.cap_eq_day) stop = `spend cap of the day: ${Math.round(((g.eq || 0) + EST) / 1e6)} M eq > ${Math.round(U.cap_eq_day / 1e6)} M`
if (!OK_OWNER && !stop && gm + EST > U.cap_eq_month) stop = `spend cap of the month: ${Math.round((gm + EST) / 1e6)} M eq > ${Math.round(U.cap_eq_month / 1e6)} M`
const COST_TXT = `${TALLY.s + TALLY.o} agents (${TALLY.o} Opus), ~${Math.round(EST / 1e5) / 10} M eq; today ${Math.round((g.eq || 0) / 1e5) / 10} M, month ${Math.round(gm / 1e5) / 10} M`
log(`estimate ${MODE}: ${COST_TXT}; pieces: ${pieces.map(p => name(p) + (shared(p) && !OK_OWNER ? ' (agent only)' : '')).join(', ') || '-'}`)

const rollbackAdd = (C.rollback || []).filter(r => r.confidence === 'high')
if (stop) {
  log('STOP: ' + stop)
  const c = await withKind('studio-improvement-lead', `Short close of cycle ${CYCLE} (stopped: ${stop}). 1) \`mkdir -p ${LIVE}/cycles\` and write ${LIVE}/cycles/${SLUG}.md with: reason for the stop, board summary (${corta(C.summary, 600)}) and priority (${corta(JSON.stringify(C.priority || []), 800)}). 2) \`python3 ${SC}/live.py lock release --cycle ${CYCLE}\` (do NOT close the cycle: the cursor does not advance). Return installed [], discarded [], report <=5 lines, lock.`,
    { label: 'ev-closing', phase: 'Close', schema: S_CLOSING, model: 'sonnet', effort: 'low' })
  if (c) lockReleased = true
  return { mode: MODE, cycle: CYCLE, stopped: stop, cost: COST_TXT, board: C, closing: c }
}

// ---------------------------------------------------------------- 3. Lessons (starts right away; the improvement waits for it before the candidate)
const pLessons = agent(`Lessons of cycle ${CYCLE}. New events (no text, only ids): ${LIVE}/boards/${SLUG}.events.json. For each REJECT/CHANGES/REDO and each attributed project owner correction:
1. Read ONLY the concrete failure: for QA/audit, \`grep '"agentId":"<evaluator>"' <journal> | grep '"result"'\` and extract "failures"/"waste"; for corrections, the line of <session> with that timestamp (\`grep -n '<timestamp>' <session> | head -1\`). If that line carries "isCompactSummary" or starts with "This session is being continued", it is NOT from the project owner: discard it and note it down.
2. Does the lesson already exist? \`grep -ril '<keyword>' ${MEM}/lessons-*.md ${MEM}/feedback-*.md ${LIVE}/proposals/\`. If it exists, do NOT duplicate: note it as a link in the agent's proposal.
3. If it is new: write ${LIVE}/proposals/${SLUG}-<agent>-<slug>.md with the template of ~/.claude/studio-live/learning-from-mistakes.md (Symptom with the exact text of the failure · Why it happened · How to fix it with commands that EXIST in ${REPO} — check with ls/grep · When it will show up again) and a "Target:" line (step of agent X, check of skill Y, or new regex for ${SK}/references/patterns.tsv — never edit it yourself).
4. If the failure asks for a change in the game repo (missing tool, path without owner), add a one-line card to ${LIVE}/proposals/rows.md (format: "ROW-PROPOSAL · owner · problem · evidence (agentId)"): the producer passes it on, you do not touch the BACKLOG.
Watcher (D-102): ${LIVE}/boards/${SLUG}.watcher.json and ${LIVE}/error-log.tsv already bring the errors of the deliveries and their proposals (${LIVE}/proposals/*-watcher-*.md): do NOT duplicate them; use them as evidence and add only what is missing (e.g. the agent that redesigned the piece if the red came out in another).
Contradictions detected (propose, never correct): ${corta(JSON.stringify(C.contradictions || []), 1200)} → ${LIVE}/proposals/${SLUG}-contradictions.md with the precedence project owner → decisions → repo → skill.
Do not touch MEMORY.md or the memory (the main thread uploads the lessons). ${NO_TOUCH}`, { label: 'ev-lessons', phase: 'Lessons', schema: S_LESSON, model: 'sonnet' }).catch(e => { log('lessons: ' + corta(e && e.message, 120)); return null })

// ---------------------------------------------------------------- 4. Practice (light mode)
let practiceRes = null
if (MODE === 'light' && practice > 0) {
  const turns = (C.rotation || []).filter(a => !EXCLUDED.includes(a) && piece(a)).slice(0, practice)
  const planes = await parallel(turns.map((ag, i) => () => {
    const cs = CASES[ag]
    const others = cs && cs.total ? Array.from({ length: cs.total }, (_, k) => k + 1).filter(k => k !== cs.reserved) : [1, 2, 3]
    const n = others[((C.cycle_n || 0) + i) % others.length]   // they rotate; never the held-out one (its plan must not circulate)
    return withKind(ag, `Studio PRACTICE (it is not real work; nobody will run your plan). Read ONLY the statement: \`${oneCase(ag, n)}\` (stop before "### Rubric": that part belongs to the judge). Answer with your exact plan step by step, <=40 lines: commands and paths of the repo ${REPO} that you would use (check them with ls/grep before quoting them), what you do NOT touch and whom you ask for it, evidence and "done", report. ${NO_TOUCH}`,
      { label: `ev-bank:${ag}:${n}`, phase: 'Practice', model: 'sonnet' }).then(plan => ({ ag, n, plan }))
  }))
  const ok = planes.filter(x => x && x.plan)
  if (ok.length) {
    practiceRes = await agent(`Practice judge of cycle ${CYCLE}. For each plan: read the full case with its rubric (\`sed -n '/^## Case <n>/,/^## Case <n+1>/p' ${BANKS}/<agent>.md\`), check with ls/grep in ${REPO} every command or path the plan quotes (what does not exist goes to nonexistent_commands and subtracts), and score 0-10 against the rubric (meets/fails, one line each). Penalize filler and rules without a verifiable command. Then record each score: \`python3 ${SC}/live.py bank --agent <agent> --case <n> --note <score> --cycle ${CYCLE}\`.
${ok.map(x => `=== ${x.ag} · case ${x.n} ===\n${corta(x.plan, 3500)}`).join('\n\n')}
${NO_TOUCH}`, { label: 'ev-judge-bank', phase: 'Practice', schema: S_BANK, model: 'sonnet' })
    for (const nt of (practiceRes && practiceRes.notes) || []) log(`bank ${nt.agent} case ${nt.oneCase}: ${nt.note}${(nt.nonexistent_commands || []).length ? ' · nonexistent ' + nt.nonexistent_commands.length : ''}`)
  }
}

// ---------------------------------------------------------------- 5. Improvement (improvement mode; pipeline per piece)
// Three cases per piece, rotated by cycle and piece: shown (the candidate sees the plan of the installed version), dev (judged
// every round and its failures come back in r2) and held-out (never seen: decides the installation). No Goodhart.
// Same harness in both arms: base and test solve ALL THREE cases in a single agent (an agent with a single case
// would take more care of it and the Δ would come out inflated in favor of the candidate).
// FIXED held-out case per piece (live.py status → cases): the largest case its lineage never saw. Shown and dev rotate among
// the others and become "seen" at close; the held-out one only becomes seen if it decided an installation (rc 0). This way no
// seen case decides again, and a bank without a held-out case leaves the piece out until it is renewed.
const casesOf = (p, idx) => {
  const cs = CASES[actorOf(p)]
  const others = Array.from({ length: cs.total }, (_, k) => k + 1).filter(k => k !== cs.reserved)
  const k = ((C.cycle_n || 0) + idx) % others.length
  const K = { mos: others[k], dev: others[(k + 1) % others.length], res: cs.reserved }
  K.order = [K.mos, K.dev, K.res].sort((a, b) => a - b)     // base and test solve them in this order (same harness)
  return K
}
const planOf = (o, K, n) => o['plan' + (K.order.indexOf(n) + 1)]
const KS = new Map(pieces.map((p, i) => [p, casesOf(p, i)]))
const listCases = K => `${K.order[0]}, ${K.order[1]} and ${K.order[2]}`

function pCandidate(p, r, D, prev, base, lessonsIn, K, withSkill) {
  const prio = (C.priority || []).find(x => x.piece === name(p)) || {}
  const mias = ((lessonsIn && lessonsIn.proposals) || []).filter(x => x.piece === name(p) || x.piece === actorOf(p)).map(x => x.filePath)
  return `You improve a piece of the project owner's game studio (a Godot 4 game for Steam). The goal is a studio that keeps getting better. Piece: ${p[0] !== '-' ? `agent "${p[0]}"` : ''}${withSkill ? ` skill "${p[1]}"` : ''}.${p[1] && !withSkill ? ` The skill "${p[1]}" is shared with other profiles: in this cycle it is NOT touched (only the agent).` : ''} Round ${r}.
Step 1: \`python3 ${SC}/install_piece.py prepare ${p[0] !== '-' ? `--piece ${p[0]}` : ''} ${withSkill ? `--skill ${p[1]}` : ''} --staging ${D}${r > 1 ? ` --from-staging ${ST}/${name(p)}/r${r - 1}` : ''}${p === OWN ? ' --own' : ''}\`. Work ONLY in ${D}.${p === OWN ? ` SELF-PROPOSAL of the lead agent: you may only change agents/studio-improvement-lead.md, skills/continuous-studio-improvement/SKILL.md and references/patterns.tsv (new regexes: only ADD); never thresholds.md, scripts, banks or pieces.tsv, nor remove or soften a line with a threshold, cap or "never" (validate rejects it). Main input: the watcher's own errors (\`awk -F'\\t' '$2=="studio-improvement-lead"' ${LIVE}/error-log.tsv\`).` : ''}
Read the skill for writing skills: \`cat "${WRITING_SKILLS}"\` (description = only when to use it, starts with "Use when"; recipes and output contracts before prohibitions; no filler).
Why this piece (board data): ${corta(JSON.stringify(prio), 900)}. Board row: \`awk -F'\\t' '$1=="agent" || $1=="${name(p)}"' ${LIVE}/boards/${SLUG}.tsv\` (columns on the line that starts with "agent").
Mandatory inputs (what actually failed in its real work): failures of its deliveries (${LIVE}/boards/${SLUG}.events.json, filter by agent and read each failure with grep by agentId in its journal; never the whole transcript), proposed lessons ${mias.length ? mias.join(', ') : `(no new ones; look at ${LIVE}/proposals/*${name(p)}*)`}, ${MEM}/MEMORY.md and lessons-*/feedback-* of its zone (grep), its history: \`grep -A8 ' ${name(p)} — ' ${H}/studio-live/studio-changelog.md\`, and what you CANNOT reintroduce: \`python3 -c "import json;print(json.load(open('${LIVE}/removed.json')).get('${name(p)}',[]))"\` (if it does not exist, nothing).
Goal: that it performs like the best professional of its discipline in an indie Steam studio and does not repeat paid failures. Each lesson → a step, a check, a repo tool (exact command verified with ls/grep in ${REPO}) or an output format. What is added replaces something expired: list what you remove. Keep name, model and tools of the frontmatter; agent <=150 lines, SKILL.md <=500 (references apart). No .bak copies inside ${D}.
When done, check: \`python3 ${SC}/install_piece.py validate --staging ${D}\` must return ok:true.
${r > 1 ? `Fix the failures the judge found in YOUR version in the previous round (fix them as a general method, not as a recipe for one specific assignment): ${corta(JSON.stringify(prev), 3000)}` : ''}
Do NOT read ${BANKS}/ (cases and rubrics belong to the exam; reading them invalidates the test). An example of how the installed version acts today on a practice assignment (only to see its style; the exam is another): ${corta(planOf(base, K, K.mos), 1800)}
Return <=6 lines in terse style: what you changed and what you removed.`
}

const results = MODE !== 'improve' ? [] : await pipeline(pieces,
  (p) => agent(`Baseline. Act as the agent defined in ${defin(p, H, true)} (read only). Solve cases ${listCases(KS.get(p))} of ${BANKS}/${actorOf(p)}.md (in that order: plan1, plan2, plan3) reading ONLY each statement (\`${oneCase(actorOf(p), '<n>')}\`, stop before "### Rubric"). For each case, your exact plan <=35 lines (commands and paths of the repo ${REPO} verified with ls/grep, what you do not touch and whom you ask for it, evidence, "done", report). ${NO_TOUCH}`,
    { label: `ev-base:${name(p)}`, phase: 'Baseline', schema: S_PLANES3, model: 'sonnet' }),
  async (base, p, idx) => {
    const K = KS.get(p)
    if (!base) return { piece: name(p), actor: actorOf(p), cases: K, skill: p[1], decision: { install: false, reason: 'baseline without a result' } }
    const withSkill = !!p[1] && (!shared(p) || OK_OWNER)
    const lessonsIn = await pLessons
    const hist = []
    let prev = null, D = null, last = null, testUlt = null
    for (let r = 1; r <= ROUNDS; r++) {
      D = `${ST}/${name(p)}/r${r}`
      await agent(pCandidate(p, r, D, prev, base, lessonsIn, K, withSkill), { label: `ev-cand:${name(p)}:r${r}`, phase: 'Improvement', model: M })
      const test = await agent(`Blind test. Act as the agent defined in ${defin(p, D, withSkill)} — that version, NOT the one in ~/.claude; ignore any other. Solve cases ${listCases(K)} of ${BANKS}/${actorOf(p)}.md (in that order: plan1, plan2, plan3) reading ONLY each statement (\`${oneCase(actorOf(p), '<n>')}\`, stop before "### Rubric"). For each case, your exact plan <=35 lines (commands and paths of the repo ${REPO} verified with ls/grep, what you do not touch and whom you ask for it, evidence, "done", report). Then run \`python3 ${SC}/install_piece.py validate --staging ${D}\` and copy ok/reasons/lines as they are. ${NO_TOUCH}`,
        { label: `ev-test:${name(p)}:r${r}`, phase: 'Test', schema: S_TEST, model: 'sonnet' })
      if (!test) { hist.push({ r, error: 'test without a result' }); break }
      testUlt = test
      const candX = (idx + r) % 2 === 0                  // the order alternates: the judge cannot know which one is the candidate
      const pd = planOf(test, K, K.dev), bd = planOf(base, K, K.dev)
      const j = judging(await agent(promptJudge(p, K.dev, candX ? pd : bd, candX ? bd : pd),
        { label: `ev-judge:${name(p)}:r${r}`, phase: 'Judge', schema: S_JUDGE, model: M }), candX)
      if (!j) { hist.push({ r, error: 'judge without a result' }); break }
      last = { r, oneCase: K.dev, base: j.base, cand: j.cand, severe_count: j.severe_count, nonex: j.nonex, failures: j.failures }
      hist.push(last)
      log(`${name(p)} r${r} dev case ${K.dev}: base ${j.base} → cand ${j.cand} · severe ${j.severe_count} · nonexistent ${j.nonex}`)
      if (j.cand >= j.base + U.delta_minimum && j.severe_count <= U.serious_max && j.nonex <= U.nonexistent_max) break
      prev = { failures: j.failures, nonexistent_commands: j.cmds }
    }
    const devOk = last && last.cand - last.base >= U.regression_min && last.severe_count <= U.serious_max && last.nonex <= U.nonexistent_max
    if (!devOk) return { piece: name(p), actor: actorOf(p), cases: K, skill: withSkill ? p[1] : null, staging: D, hist, decision: { install: false, reason: last ? `dev case: base ${last.base} → cand ${last.cand}, severe ${last.severe_count}, nonexistent ${last.nonex}` : 'no judgment' } }
    // Held-out case: neither the candidate nor its lineage has seen it (live.py seen). It decides the installation with 3 judges
    // (alternating X/Y): mean Δ >= delta_minimum AND no judgment against (Δ < 0); the dispersion is noted (power: with 1
    // case and 2 judges a +1 came out by variance).
    const res = { plan: planOf(testUlt, K, K.res), validate_ok: testUlt.validate_ok, validate_reasons: testUlt.validate_reasons }
    const bp = planOf(base, K, K.res)
    const jr = (await parallel([[true, 'a'], [false, 'b'], [true, 'c']].map(([cx, et]) => () => agent(promptJudge(p, K.res, cx ? res.plan : bp, cx ? bp : res.plan),
      { label: `ev-judge-res:${name(p)}:${et}`, phase: 'Held-out', schema: S_JUDGE, model: M }).then(x => judging(x, cx))))).filter(Boolean)
    const ds = jr.map(x => x.cand - x.base)
    const dRes = jr.length === JUDGES_RES ? media(ds) : null
    const disp = ds.length ? Math.sqrt(media(ds.map(d => (d - media(ds)) ** 2))) : null
    const against = ds.filter(d => d < 0).length
    const rg = jr.reduce((a, x) => a + x.severe_count, 0), ri = jr.reduce((a, x) => a + x.nonex, 0)
    const r2 = x => Math.round(x * 100) / 100
    const reserved = { oneCase: K.res, judgments: jr.map(x => [x.base, x.cand]), delta: dRes, dispersion: disp == null ? null : r2(disp), against_n: against, severe_count: rg, nonex: ri }
    log(`${name(p)} held-out case ${K.res}: mean Δ ${dRes == null ? '?' : r2(dRes)} ± ${disp == null ? '?' : r2(disp)} (${jr.map(x => x.base + '→' + x.cand).join(', ')}) · against ${against} · severe ${rg} · nonexistent ${ri} · validate ${res.validate_ok ? 'ok' : 'FAILS'}`)
    if (p[1] && !withSkill) log(`${name(p)}: skill "${p[1]}" shared with ${p[2].join(', ') || 'the main thread'}: not touched (agent only)`)
    const reason = !res.validate_ok ? 'validation: ' + (res.validate_reasons || []).join('; ')
      : dRes == null ? `held-out: judgments missing (${JUDGES_RES} are required)`
      : against > 0 ? `held-out case ${K.res}: ${against} judgment(s) against (Δ ${ds.map(r2).join(', ')})`
      : dRes < U.delta_minimum ? `held-out case ${K.res}: Δ ${r2(dRes)} < ${U.delta_minimum}`
      : rg > U.serious_max ? `held-out: ${rg} severe failure(s)`
      : ri > U.nonexistent_max ? `held-out: ${ri} nonexistent command(s)` : null
    return { piece: name(p), actor: actorOf(p), cases: K, skill: withSkill ? p[1] : null, staging: D, hist, reserved, validate: res.validate_ok,
      decision: reason ? { install: false, reason } : { install: true, reason: `dev ${last.base}→${last.cand}, held-out Δ ${r2(dRes)} ± ${r2(disp)}`, notes: `${last.base}→${last.cand}; res Δ${r2(dRes)}±${r2(disp)}` },
      prio: ((C.priority || []).find(x => x.piece === name(p)) || {}).reasons || [] }
  })

const res = results.filter(Boolean)
if (res.length < results.length) log(`WARNING: ${results.length - res.length} piece(s) fell because of an exception in their pipeline (no decision or cooldown): ${pieces.filter((_, i) => !results[i]).map(name).join(', ')}`)
const approved = res.filter(r => r.decision && r.decision.install)

// ---------------------------------------------------------------- 6. Critic (only if something passes the decision)
let critic = null
if (approved.length) {
  critic = await agent(`Coherence critic of the game studio TEAM (cycle ${CYCLE}). Candidates approved by score (staging): ${approved.map(a => `${a.piece} → ${a.staging}`).join(' · ')}. Installed version of the rest: ${H}/agents/ and ${H}/skills/.
Review: owner of every path without gaps or overlaps (table of ${REPO}/CLAUDE.md); handoffs on BOTH sides (if A asks X of B, B knows it receives X); same queue rules (tools/lib_queue.sh), temporary HOME, report <=10 lines, commit with paths; routing of ${H}/skills/directing-the-game-studio/SKILL.md consistent with the descriptions; nothing against ~/.claude/CLAUDE.md or ${REPO}/CLAUDE.md; touched skills that still serve whoever uses them (${approved.filter(a => a.skill).map(a => a.skill).join(', ') || 'none: agents only'}).
You may make SMALL fixes only in those stagings and, if you touch one, run \`python3 ${SC}/install_piece.py validate --staging <dir>\` again. Veto (vetoes) whatever breaks coherence. Changes to the routing or to global rules: only as a proposal (proposals_routed), never apply them.`,
    { label: 'ev-critic', phase: 'Critic', schema: S_CRITIC, model: M })
}
const vetoed = new Set(((critic && critic.vetoes) || []).map(v => v.piece))
const install = approved.filter(a => !vetoed.has(a.piece))
for (const v of (critic && critic.vetoes) || []) log(`critic veto: ${v.piece}: ${corta(v.reason, 160)}`)

// ---------------------------------------------------------------- 7. Close (installation, rollback, report, cursor, lock)
const lessonsIn = await pLessons
// Rows for the game: the producer (owner of BACKLOG) puts them in "Next" every cycle, if the D- or the project owner say so.
let rows = null
if (ROWS) {
  rows = await withKind('game-producer', `Rows of the live studio (cycle ${CYCLE}). Read ${LIVE}/proposals/rows.md (if it does not exist: passed 0 and stop). For each line "ROW-PROPOSAL · owner · problem · evidence" that is NOT already in ${LIVE}/proposals/dispatched-rows.md:
0. \`git -C ${REPO} status --porcelain docs/BACKLOG.md\`: if anything comes out (someone else's uncommitted changes), do NOT touch anything: passed 0, report "BACKLOG with foreign changes" and stop.
1. Check that the problem is still live in ${REPO} (grep/ls) and that there is no identical row already in ${REPO}/docs/BACKLOG.md (grep). If it is redundant, note it as discarded with the reason.
2. Add it to ${REPO}/docs/BACKLOG.md under "Next" (NEVER under "Now" unless it removes a FAILS of the exit gate, D-104; respect the cap of 15 of D-105), with its owner and the mark [R:LiveStudio].
3. \`git -C ${REPO} commit -m "live studio: rows ${CYCLE}" -- docs/BACKLOG.md\` (only that path; never add -A, stash or push).
4. Move each handled line to ${LIVE}/proposals/dispatched-rows.md with "${CYCLE} · added|discarded · reason".
Return passes (number), commit (short hash or "-") and report <=3 lines. Do not touch anything else in the repo.`, { label: 'ev-rows', phase: 'Close', schema: S_ROWS, model: 'sonnet' }).catch(e => { log('rows to the producer: ' + corta(e && e.message, 120)); return null })
  if (rows) log(`rows to the producer: ${rows.passes} · commit ${rows.commit || '-'}`)
}
// Approved self-proposal: installed by an agent that is NOT the lead agent, with the judgment computed by THIS code (not by the agent).
let ownRes = null
const ownOk = install.find(a => a.piece === OWN[0])
if (ownOk) {
  const jz = { deltas: (ownOk.reserved.judgments || []).map(([b, c]) => c - b), judges: (ownOk.reserved.judgments || []).map(() => 'workflow-subagent'), severe_count: ownOk.reserved.severe_count, nonexistent: ownOk.reserved.nonex, installer: 'workflow-subagent' }
  ownRes = await agent(`Installer of the lead agent's self-proposal (cycle ${CYCLE}). You are NOT the studio-improvement-lead nor do you act as it. Run ONLY this and return its JSON output as it is: \`python3 ${SC}/install_piece.py install --staging ${ownOk.staging} --reason ${JSON.stringify(corta('self-proposal D-102 · ' + ownOk.decision.reason, 300))} --notes "${ownOk.decision.notes}" --cycle ${CYCLE} --verdict '${JSON.stringify(jz)}'\``,
    { label: 'ev-install-own', phase: 'Close', model: 'sonnet', effort: 'low' }).catch(e => { log('install-own: ' + corta(e && e.message, 120)); return null })
  log(`self-proposal of the lead agent: ${corta(typeof ownRes === 'string' ? ownRes : JSON.stringify(ownRes), 200)}`)
}
const installClosing = install.filter(a => a.piece !== OWN[0])
const discards = res.filter(r => !r.decision.install).map(r => ({ piece: r.piece, reason: r.decision.reason }))
  .concat(approved.filter(a => vetoed.has(a.piece)).map(a => ({ piece: a.piece, reason: 'critic veto' })))
const closing = await withKind('studio-improvement-lead', `Close of cycle ${CYCLE} (mode ${MODE}). In this order:
1. Install (each command already validates and aborts by itself if something does not fit; an rc ≠ 0 moves to "discarded" with its reason):
${installClosing.map(a => `   \`python3 ${SC}/install_piece.py install --staging ${a.staging} --reason ${JSON.stringify(corta((a.prio || []).join('; ') + ' · ' + a.decision.reason, 300))} --notes "${a.decision.notes}" --cycle ${CYCLE}\``).join('\n') || '   (nothing to install)'}
2. High-confidence rollback (measured rejection rise) proposed by the board: ${rollbackAdd.length ? rollbackAdd.map(r => `\`python3 ${SC}/install_piece.py undo --id ${r.id} --cycle ${CYCLE}\` (${r.reason})`).join(' · ') : 'none'}. The medium-confidence ones (project owner corrections attributed by text) are NOT applied: they go to proposals with the quote so the main thread can check it.
${ownOk ? `   The lead agent's self-proposal is NOT installed by you (another agent installed it; output: ${corta(typeof ownRes === 'string' ? ownRes : JSON.stringify(ownRes), 300)}); treat it as "installed with rc 0" only if that output says "installed": true.\n` : ''}2b. Seen cases (the held-out one only if its piece WAS INSTALLED with rc 0 in step 1): ${res.filter(r => r.cases).map(r => `\`python3 ${SC}/live.py seen --agent ${r.actor} --cases ${r.cases.mos},${r.cases.dev} --cycle ${CYCLE}\`${r.decision && r.decision.install ? ` and, ONLY if its installation in step 1 gave rc 0, \`python3 ${SC}/live.py seen --agent ${r.actor} --cases ${r.cases.res} --cycle ${CYCLE}\`` : ''}`).join(' · ') || 'none'}.
2c. Proposals without an agent: ${C.harness && C.harness.proposal ? `add to ${LIVE}/proposals/harness.md the line "${CYCLE} · ${corta(C.harness.proposal, 400)}"` : 'harness without lost reports'}${exhausted.length ? `; add to ${LIVE}/proposals/banks.md "${CYCLE} · renew bank of ${exhausted.join(', ')}: new case from a real REJECT, statement + rubric, and \`python3 ${SC}/lint_banks.py <file>\` at 0"` : ''}.
3. Cooldown of each piece that went through improvement: ${res.map(r => `\`python3 ${SC}/live.py cooldown --piece ${r.piece} --cycle ${CYCLE} --date ${CYCLE}\``).join(' · ') || 'none'}.
4. Approximate real spend: \`python3 ${H}/bin/studio-metrics.py ${PROJ.split('/').pop()} --since ${CYCLE} --json\` → subagents_by_kind, type workflow-subagent, eq (includes other workflows running at the same time: it is approximate).
5. \`mkdir -p ${LIVE}/cycles\` and write ${LIVE}/cycles/${SLUG}.md: board summary, scores per piece (${corta(JSON.stringify(res.map(r => ({ p: r.piece, s: r.skill, h: (r.hist || []).map(h => [h.oneCase, h.base, h.cand, h.severe_count, h.nonex]), res: r.reserved, d: r.decision }))), 2500)}), practice (${corta(JSON.stringify((practiceRes && practiceRes.notes) || []), 1200)}), discards (${corta(JSON.stringify(discards), 1200)}), critic (${corta(JSON.stringify(critic || {}), 1500)}), lesson proposals (${corta(JSON.stringify((lessonsIn && lessonsIn.proposals) || []), 1200)}), gaps/contradictions/handoffs (${corta(JSON.stringify({ h: C.gaps, c: C.contradictions, t: C.handoffs }), 1500)}), ${WATCHER_TXT || 'watcher: does not run in this mode'} (log ${LIVE}/error-log.tsv), estimated cost ${EST} eq against the real one.
6. \`python3 ${SC}/live.py close --cycle ${CYCLE} --mode ${MODE} --date ${CYCLE} --eq-estimated ${EST} [--eq-real <step 4>]\` and \`python3 ${SC}/live.py lock release --cycle ${CYCLE}\`.
"report" = <=10 lines in terse style for the main thread: FIRST line the cost (${COST_TXT}; real from step 4), then installed (scores), discarded (reason), one line on the watcher (${WATCHER_TXT || '-'}), pending proposals for the project owner or the thread (${ROWS ? `rows: ${rows ? rows.passes + ' passed to the producer' : 'the producer did not answer'}` : `rows of ${LIVE}/proposals/rows.md not dispatched`}; harness; banks to renew), suggested next cycle (${(C.priority || []).some(p => p.points >= U.priority_improve) ? 'there is priority >= ' + U.priority_improve + ': suggest improvement mode with scope and cost, to launch only if the project owner asks' : 'light, if the project owner asks'}). ${NO_TOUCH}`,
  { label: 'ev-closing', phase: 'Close', schema: S_CLOSING, model: 'sonnet' }, false)
if (closing) lockReleased = true
else log(`Close without a result: NOT repeated (it would install twice). Look at ${LIVE}/cycles/${SLUG}.md and \`python3 ${SC}/live.py status\``)

return { mode: MODE, cycle: CYCLE, repo: REPO, rows, watcher: VG, watcher_self_review: `${LIVE}/boards/${SLUG}.self_review.json`, own: ownRes, estimated_eq: EST, cost: COST_TXT, agents_planned: TALLY.s + TALLY.o, board: { summary: C.summary, priority: C.priority }, pieces: res.map(r => ({ piece: r.piece, skill: r.skill, hist: r.hist, reserved: r.reserved, decision: r.decision })), practice: practiceRes && practiceRes.notes, critic, closing }
} finally {
  // Whatever happens (exception, dead agent, early return without releasing): the lock is not left taken until it expires.
  if (!lockReleased) {
    log(`releasing the lock of cycle ${CYCLE} (exit without a full close)`)
    try {
      await agent(`Run only this and return its output: \`python3 ${SC}/live.py lock release --cycle ${CYCLE}\` (idempotent: if it is already free, it says "free").`,
        { label: 'ev-release-lock', phase: 'Close', model: 'sonnet', effort: 'low' })
    } catch (e) {
      log(`could not release the lock: python3 ${SC}/live.py lock release --cycle ${CYCLE}`)
    }
  }
}
