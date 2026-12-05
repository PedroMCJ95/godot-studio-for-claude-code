// Dry run of the studio-improvement-cycle workflow: stubs for agent/pipeline/parallel/phase/log/args, no real agents.
// Usage: node workflow_dry_run.mjs [path.js]  (default ../../../workflows/studio-improvement-cycle.js from this
// script: valid in staging (build/) and installed (~/.claude/))   → "DRY-RUN: OK (n checks)" or the list of failures (rc 1).
import fs from 'node:fs'
import path from 'node:path'
import url from 'node:url'

const HERE = path.dirname(url.fileURLToPath(import.meta.url))
const filePath = process.argv[2] || path.join(HERE, '..', '..', '..', 'workflows', 'studio-improvement-cycle.js')
const src = fs.readFileSync(filePath, 'utf8')
const failures = []
let n = 0
const PROJECT = '/srv/games/example-game'   // fictitious path: the workflow receives it in args.project
const chk = (name, cond) => { n++; if (!cond) failures.push(name) }

chk('no Date.now/Math.random/new Date()', !/Date\.now|Math\.random|new Date\(/.test(src))
chk('starts with export const meta', src.startsWith('export const meta = {'))
const metaTxt = src.slice(0, src.indexOf('\n}\n') + 2)
chk('pure literal meta (no ${ or variables)', !/\$\{/.test(metaTxt))
const phasesMeta = [...metaTxt.matchAll(/title: '([^']+)'/g)].map(m => m[1])
const phasesUsed = new Set([...src.matchAll(/phase(?:\(|: )'([^']+)'/g)].map(m => m[1]))
for (const f of phasesUsed) chk(`phase "${f}" declared in meta.phases`, phasesMeta.includes(f))
const body = src.replace('export const meta', 'const meta')

async function run(args, scenario, swallow = false) {
  const calls = []
  args = { project: PROJECT, ...args }
  const logs = []
  const agent = async (prompt, opts = {}) => {
    calls.push({ label: opts.label, model: opts.model, agentType: opts.agentType, prompt })
    return scenario(opts.label || '', prompt, opts)
  }
  const pipeline = async (items, ...stages) => Promise.all(items.map(async (it, i) => {
    let v = it
    for (const e of stages) { try { v = await e(v, it, i) } catch (err) { logs.push('STAGE-ERROR ' + err.message); return null } }
    return v
  }))
  const parallel = async thunks => Promise.all(thunks.map(t => t().catch(() => null)))
  const fn = new Function('agent', 'pipeline', 'parallel', 'phase', 'log', 'args', 'budget', `return (async () => {\n${body}\n})()`)
  let out = null, err = null
  try {
    out = await fn(agent, pipeline, parallel, () => {}, m => logs.push(m), args, { total: null, spent: () => 0, remaining: () => Infinity })
  } catch (e) {
    if (!swallow) throw e
    err = e
  }
  return { out, err, calls, logs }
}

const C_BASE = {
  lock: 'taken', no_data: false, summary: 'BOARD test', cycle_n: 4, rotation: ['game-sound-designer', 'studio-improvement-lead', 'godot-playtest-qa', 'fun-reviewer', 'godot-engineer'],
  priority: [{ piece: 'godot-engineer', skill: 'optimizing-godot-3d', points: 30, reasons: ['6 rejections'] }, { piece: 'game-feel-artisan', skill: 'first-person-3d-game-feel', points: 12, reasons: ['patterns'] }, { piece: 'studio-improvement-lead', points: 99 }, { piece: 'pc-ui-designer', points: 5 }],
  repo: '/srv/games/example-game/.claude/worktrees/integration-example', rama: 'integration-example', repo_aviso: '',
  cases: (['godot-engineer', 'game-feel-artisan', 'game-sound-designer', 'godot-playtest-qa', 'fun-reviewer', 'pc-ui-designer', 'lowpoly-modeler'].map(a => ({ agent: a, total: 3, seen: [], reserved: 3 }))),
  harness: { lost_reports: 37, proposal: '37 lost report(s): check the mod' },
  spend_today: { eq: 0, improve: 0, light: 0 }, spend_month: 0, estimate: { eq_by_agent: 400000, eq_estimated: 0, source: 'x' }, rollback: [{ id: 'c0__game-sound-designer', confidence: 'high', reason: 'm' }, { id: 'c0__x', confidence: 'media', reason: 'm' }],
}
// Dev-case judge scores per piece and round: [base, candidate, severe]
const NOTES = { 'godot-engineer': { 1: [6, 6.9, false], 2: [6, 7.5, true] }, 'game-feel-artisan': { 1: [6, 7, false] }, 'studio-improvement-lead': { 1: [6, 7.5, false] } }
const sideCand = prompt => {
  const x = prompt.split('=== X')[1] || ''
  return /PLAN-CAND/.test(x.split('=== Y')[0]) ? 'X' : 'Y'
}
function scenarioImprove(opts = {}) {
  return (label, prompt, o) => {
    if (label === 'ev-board') {
      if (opts.kindFails && o.agentType) throw new Error('unknown agentType')
      if (opts.boardNull) return null
      return Object.assign({}, C_BASE, opts.board || {})
    }
    if (label === 'ev-lessons' && opts.lessonsCrashes) throw new Error('lessons blows up')
    if (label === 'ev-lessons') return { proposals: [{ piece: 'godot-engineer', filePath: '/v/p.md' }] }
    if (label.startsWith('ev-base:')) return { plan1: 'PLAN-BASE case1', plan2: 'PLAN-BASE case2', plan3: 'PLAN-BASE case3' }
    if (label.startsWith('ev-cand:')) return 'candidate ready'
    if (label.startsWith('ev-test:')) return { plan1: 'PLAN-CAND case1', plan2: 'PLAN-CAND case2', plan3: 'PLAN-CAND case3', validate_ok: !opts.validateFails, validate_reasons: opts.validateFails ? ['lines'] : [] }
    if (label.startsWith('ev-judge:')) {
      const [, p, r] = label.split(':')
      const [b, c, severe] = NOTES[p][r.slice(1)]
      const lc = sideCand(prompt)
      return { note_X: lc === 'X' ? c : b, note_Y: lc === 'X' ? b : c, failures: severe ? [{ text: 'breaks the queue', severe: true, de: lc }] : [{ text: 'minor base', severe: true, de: lc === 'X' ? 'Y' : 'X' }], nonexistent_commands: [] }
    }
    if (label.startsWith('ev-judge-res:')) {
      const ab = { a: 0, b: 1, c: 2 }[label.slice(-1)]
      const [b, c] = (opts.resNotes || [[6, 7.2], [6, 6.9], [6, 7.05]])[ab]
      const lc = sideCand(prompt)
      return { note_X: lc === 'X' ? c : b, note_Y: lc === 'X' ? b : c, failures: opts.resSerious && ab === 0 ? [{ text: 'real HOME', severe: true, de: lc }] : [], nonexistent_commands: opts.resNonex && ab === 1 ? [{ cmd: 'tools/no_exists.sh', de: lc }] : [] }
    }
    if (label === 'ev-critic') { if (opts.criticCrashes) throw new Error('critic blows up'); return { vetoes: [] } }
    if (label === 'ev-rows') return { passes: 2, commit: 'abc1234', report: 'ok' }
    if (label === 'ev-closing') return { installed: [], discarded: [], report: 'ok', lock: 'released' }
    if (label === 'ev-release-lock') return 'released'
    if (label === 'ev-install-own') return '{"installed": true, "id": "x__studio-improvement-lead"}'
    if (label.startsWith('ev-bank:')) return 'practice plan'
    if (label === 'ev-judge-bank') return { notes: [{ agent: 'game-sound-designer', oneCase: 1, note: 7 }] }
    throw new Error('unexpected label ' + label)
  }
}
const F = '2025-12-02T20:00'
const caseOf = p => Number((p.match(/solved case (\d) of/) || [])[1])

// 1) Without a date: clear error.
try { await run({ mode: 'light' }, scenarioImprove()); chk('without a date it throws an error', false) } catch (e) { chk('without a date it throws an error', /date/.test(e.message)) }

// 2) Improvement mode: the engineer does not make it (dev +0.9; r2 +1.5 with a severe failure) and the artisan does (dev +1, held-out +1.05 on average).
{
  const { out, calls, logs } = await run({ mode: 'improve', date: F }, scenarioImprove())
  const D = Object.fromEntries(out.pieces.map(p => [p.piece, p]))
  chk('lead agent excluded from the pieces', !D['studio-improvement-lead'])
  chk('priority < 8 outside the improvement cycle', !D['pc-ui-designer'] && logs.some(l => /priority < 8.*pc-ui-designer/.test(l)))
  chk('engineer does NOT install (+0.9 and then severe)', D['godot-engineer'] && D['godot-engineer'].decision.install === false)
  chk('engineer did 2 rounds', D['godot-engineer'] && D['godot-engineer'].hist.length === 2)
  chk('engineer r1 unmapped base 6 → cand 6.9', D['godot-engineer']?.hist?.[0]?.base === 6 && D['godot-engineer']?.hist?.[0]?.cand === 6.9)
  chk('engineer r2 severe counted', D['godot-engineer']?.hist?.[1]?.severe_count === 1)
  chk('engineer with a red dev does not spend the held-out case', !calls.some(l => l.label.startsWith('ev-judge-res:godot-engineer')))
  const pr = calls.filter(l => /^ev-(base|test):/.test(l.label))
  chk('same harness: base and test solve the 3 cases', pr.length > 0 && pr.every(l => /Solve cases 1, 2 and 3/.test(l.prompt)))
  chk('same harness: test validates the staging', calls.filter(l => /^ev-test:/.test(l.label)).every(l => /install_piece.py validate/.test(l.prompt)))
  chk('artisan installs (dev +1, held-out mean Δ >= 1)', D['game-feel-artisan'] && D['game-feel-artisan'].decision.install === true)
  chk('held-out: mean of 3 judgments', Math.abs((D['game-feel-artisan']?.reserved?.delta || 0) - 1.05) < 1e-9)
  chk('held-out: dispersion noted', typeof D['game-feel-artisan']?.reserved?.dispersion === 'number' && D['game-feel-artisan'].reserved.dispersion > 0)
  chk('severe on the base side does not count against the candidate', D['game-feel-artisan']?.hist?.[0]?.severe_count === 0)
  const judges = calls.filter(l => /^ev-judge(-res)?:/.test(l.label))
  chk('the judge does not see staging paths', judges.every(j => !/studio-live\/staging/.test(j.prompt)))
  chk('X/Y alternates between dev calls', new Set(calls.filter(l => /^ev-judge:/.test(l.label)).map(j => sideCand(j.prompt))).size === 2)
  const jr = calls.filter(l => /^ev-judge-res:game-feel-artisan/.test(l.label))
  chk('held-out: 3 judges with alternating X/Y', jr.length === 3 && sideCand(jr[0].prompt) !== sideCand(jr[1].prompt))
  chk('everything on Sonnet by default', calls.every(l => l.model === 'sonnet'))
  // No Goodhart: the candidate only sees the base plan of the shown case; never the dev one nor the held-out one.
  for (const pz of ['godot-engineer', 'game-feel-artisan']) {
    const dev = caseOf(calls.find(l => l.label === `ev-judge:${pz}:r1`).prompt)
    const rs = calls.find(l => l.label === `ev-judge-res:${pz}:a`)
    const cands = calls.filter(l => l.label.startsWith(`ev-cand:${pz}:`))
    chk(`${pz}: candidate sees a single base plan`, cands.every(c => (c.prompt.match(/PLAN-BASE case\d/g) || []).length === 1))
    chk(`${pz}: candidate never sees the base plan of the dev case`, cands.every(c => !c.prompt.includes('PLAN-BASE case' + dev)))
    if (rs) {
      const r = caseOf(rs.prompt)
      chk(`${pz}: held-out ≠ dev ≠ shown`, r !== dev && cands.every(c => !c.prompt.includes('PLAN-BASE case' + r)))
      chk(`${pz}: held-out judges read their case and the candidate plan of that case`, jr.every(j => j.prompt.includes(`## Case ${r}/`) && j.prompt.includes('PLAN-CAND case' + r)))
      chk(`${pz}: dev judge reads the plan of the dev case`, calls.filter(l => l.label.startsWith(`ev-judge:${pz}:`)).every(j => j.prompt.includes('PLAN-CAND case' + dev) && j.prompt.includes('PLAN-BASE case' + dev)))
    }
  }
  const ci = calls.filter(l => l.label.startsWith('ev-cand:godot-engineer'))
  const ca = calls.filter(l => l.label.startsWith('ev-cand:game-feel-artisan'))
  chk('shared skill (neighbors) is not touched: engineer agent only', ci.every(c => !/--skill optimizing-godot-3d/.test(c.prompt)) && /shared with other profiles/.test(ci[0].prompt))
  chk('non-shared skill is: artisan', ca.every(c => /--skill first-person-3d-game-feel/.test(c.prompt)))
  chk('writing-skills path without a fixed version', ca.every(c => /superpowers\/\*\/skills\/writing-skills/.test(c.prompt) && !/7\.0\.2/.test(c.prompt)))
  const closing = calls.find(l => l.label === 'ev-closing')
  chk('close installs artisan', /install --staging \S*game-feel-artisan\/r1/.test(closing.prompt))
  chk('close does NOT install engineer', !/install --staging \S*godot-engineer/.test(closing.prompt))
  chk('rollback only the high-confidence one', /undo --id c0__game-sound-designer/.test(closing.prompt) && !/undo --id c0__x/.test(closing.prompt))
  chk('report starts with the cost', /FIRST line the cost/.test(closing.prompt))
  chk('critic runs (there are approved ones)', calls.some(l => l.label === 'ev-critic'))
  chk('number of agents <= 24', calls.length <= 24)
  chk('fixed held-out = the one of the bank (3), never shown nor dev', jr.every(j => caseOf(j.prompt) === 3) && calls.filter(l => /^ev-judge:/.test(l.label)).every(j => caseOf(j.prompt) !== 3))
  chk('close marks shown and dev as seen; held-out only if installed', /seen --agent game-feel-artisan --cases \d,\d --cycle/.test(closing.prompt) && /ONLY if its installation in step 1 gave rc 0, `python3 \S+ seen --agent game-feel-artisan --cases 3 /.test(closing.prompt) && !/seen --agent godot-engineer --cases 3 /.test(closing.prompt))
  chk('close: harness proposal apart', /proposals\/harness.md/.test(closing.prompt))
  chk('repo: commands against the integration worktree', judges.every(j => j.prompt.includes('worktrees/integration-example')))
  chk('repo: checkout log', logs.some(l => /^repo: .*integration-example/.test(l)))
  chk('estimate log', logs.some(l => /estimate improve/.test(l)))
  chk('full close: no need to release the lock separately', !calls.some(l => l.label === 'ev-release-lock'))
}

// 3) Held-out below the threshold or with a nonexistent command: does not install.
{
  const a = await run({ mode: 'improve', date: F, pieces: ['game-feel-artisan'] }, scenarioImprove({ resNotes: [[6, 6.6], [6, 7.2], [6, 6.9]] }))
  chk('held-out Δ 0.9 < 1 does not install', a.out.pieces[0].decision.install === false && /held-out case \d: Δ 0.9/.test(a.out.pieces[0].decision.reason))
  const b = await run({ mode: 'improve', date: F, pieces: ['game-feel-artisan'] }, scenarioImprove({ resNonex: true }))
  const ec = await run({ mode: 'improve', date: F, pieces: ['game-feel-artisan'] }, scenarioImprove({ resNotes: [[6, 8], [6, 8], [6, 5.8]] }))
  chk('held-out with one judgment against does not install even if the mean passes', ec.out.pieces[0].decision.install === false && /against/.test(ec.out.pieces[0].decision.reason))
  chk('held-out with a nonexistent command does not install', b.out.pieces[0].decision.install === false && /nonexistent/.test(b.out.pieces[0].decision.reason))
}

{
  const c = await run({ mode: 'improve', date: F, pieces: ['game-feel-artisan'] }, scenarioImprove({ resSerious: true }))
  chk('held-out with a severe failure does not install', c.out.pieces[0].decision.install === false && /severe/.test(c.out.pieces[0].decision.reason))
  const d = await run({ mode: 'improve', date: F }, scenarioImprove({ board: { priority: [{ piece: 'godot-engineer', points: 30 }, { piece: 'pc-ui-designer', points: 5 }] } }))
  chk('priority filter >= 8: ui (5) does not enter even if there is room', d.calls.filter(l => l.label.startsWith('ev-base:')).map(l => l.label).join() === 'ev-base:godot-engineer')
  const e = await run({ mode: 'improve', date: F }, scenarioImprove({ lessonsCrashes: true }), true)
  chk('lessons that blow up do not bring down the cycle', !e.err && e.out && e.out.closing && e.logs.some(l => /lessons: lessons blows up/.test(l)))
}

// 3b) Dev case below the base after 2 rounds (no severe): neither held-out nor installation.
{
  const old = NOTES['game-feel-artisan']
  NOTES['game-feel-artisan'] = { 1: [6, 5.5, false], 2: [6, 5.8, false] }
  const { out, calls } = await run({ mode: 'improve', date: F, pieces: ['game-feel-artisan'] }, scenarioImprove())
  NOTES['game-feel-artisan'] = old
  chk('dev worse than the base does not move to held-out', out.pieces[0].decision.install === false && !calls.some(l => l.label.startsWith('ev-res:')))
}

// 4) Budget: 12 agents → 1 piece and 1 round, with a log.
{
  const { out, logs } = await run({ mode: 'improve', date: F, budget_agents: 12 }, scenarioImprove())
  chk('budget cuts to 1 piece', out.pieces.length === 1)
  chk('cut with a log', logs.some(l => /budget_agents 12: out/.test(l)) && logs.some(l => /a single round/.test(l)))
  const v = await run({ mode: 'improve', date: F, pieces: ['game-feel-artisan'] }, scenarioImprove({ validateFails: true }))
  chk('red validate does not install', v.out.pieces[0].decision.install === false && /validation/.test(v.out.pieces[0].decision.reason))
}

// 5) Light mode: 3 practices with a real agentType, lead agent out of the rotation, 7 agents.
{
  const { out, calls } = await run({ mode: 'light', date: F }, scenarioImprove())
  const bank = calls.filter(l => /^ev-bank:/.test(l.label))
  chk('light: 3 practices', bank.length === 3)
  chk('light: lead agent does not practice', bank.every(b => !/studio-improvement-lead/.test(b.label)))
  chk('light: agentType = real profile', bank.every(b => b.agentType && b.label.includes(b.agentType)))
  chk('light: practice never uses the held-out case', bank.every(b => /:(1|2)$/.test(b.label)) && new Set(bank.map(b => b.label.slice(-1))).size === 2)
  chk('light: 7 agents', calls.length === 7)
  chk('light: all Sonnet', calls.every(l => l.model === 'sonnet'))
  chk('light: no improvement phase', !calls.some(l => /^ev-(base|cand|judge:)/.test(l.label)))
  chk('light returns close', out.closing && out.closing.lock === 'released')
}

// 6) board_only: one agent, no lock.
{
  const { out, calls } = await run({ board_only: true, date: F }, scenarioImprove({ board: { lock: 'no-lock' } }))
  chk('board_only: 1 agent', calls.length === 1 && out.mode === 'board_only')
  chk('board_only does not ask for the lock', /do NOT take the lock/.test(calls[0].prompt))
}

// 7) Caps: there was already an improvement today → stops and releases the lock without advancing the cursor; a full month also stops.
{
  const { out, calls } = await run({ mode: 'improve', date: F }, scenarioImprove({ board: { spend_today: { eq: 0, improve: 1, light: 0 } } }))
  chk('daily cap stops', /daily cap/.test(out.stopped || ''))
  chk('daily cap: board + short close', calls.length === 2 && /lock release/.test(calls[1].prompt) && !/live.py close/.test(calls[1].prompt))
  const r2 = await run({ mode: 'improve', date: F, ok_owner: true }, scenarioImprove({ board: { spend_today: { eq: 0, improve: 1, light: 0 } } }))
  chk('ok_owner skips the cap', !r2.out.stopped)
  const r3 = await run({ mode: 'light', date: F }, scenarioImprove({ board: { spend_month: 39000000 } }))
  chk('monthly cap stops', /spend cap of the month/.test(r3.out.stopped || '') && r3.calls.length === 2)
}

// 8) Lock busy and no data: it stops without more agents (nor does it release a lock that is not its own).
{
  const a = await run({ mode: 'light', date: F }, scenarioImprove({ board: { lock: 'busy' } }))
  chk('busy lock stops', a.calls.length === 1 && /lock/.test(a.out.stopped))
  const b = await run({ mode: 'light', date: F }, scenarioImprove({ board: { no_data: true } }))
  chk('no data stops', b.calls.length === 1 && /no data/.test(b.out.stopped))
}

// 9) agentType that does not resolve: falls back to the default subagent with a log.
{
  const { calls, logs } = await run({ board_only: true, date: F }, scenarioImprove({ kindFails: true, board: { lock: 'no-lock' } }))
  chk('agentType fallback', calls.length === 2 && !calls[1].agentType && logs.some(l => /does not resolve/.test(l)))
}

// 10) More than 2 pieces without ok_owner: cut.
{
  const { logs } = await run({ mode: 'improve', date: F, max_pieces: 4 }, scenarioImprove())
  chk('more than 2 pieces without OK is cut', logs.some(l => /max_pieces 4 > 2 without ok_owner/.test(l)))
}
// 11) Close that returns null: it is not repeated, but the lock is released in the finally.
{
  const esc = scenarioImprove()
  const { calls, logs } = await run({ mode: 'light', date: F }, (l, p, o) => (l === 'ev-closing' ? null : esc(l, p, o)))
  chk('null close is not retried', calls.filter(l => l.label === 'ev-closing').length === 1 && logs.some(m => /Close without a result/.test(m)))
  chk('null close: the finally releases the lock', calls.filter(l => l.label === 'ev-release-lock').length === 1)
}

// 12) pieces without a mode ⇒ improvement (no priority filter); the candidate does not receive the bank path.
{
  const { out, calls } = await run({ date: F, pieces: ['game-feel-artisan'] }, scenarioImprove({ board: { priority: [] } }))
  chk('pieces without a mode runs improvement', out.mode === 'improve' && out.pieces.length === 1 && out.pieces[0].piece === 'game-feel-artisan')
  const cand = calls.filter(l => /^ev-cand:/.test(l.label))
  chk('candidate does not read the bank', cand.length > 0 && cand.every(c => /Do NOT read/.test(c.prompt) && !/sed -n '\/\^## Case/.test(c.prompt)))
  const k = await run({ date: F, pieces: ['composing-steam-key-art'] }, scenarioImprove())
  chk('a lone shared skill without ok_owner does not enter', /stopped|none/.test(JSON.stringify(k.out)) && k.logs.some(l => /only a shared skill/.test(l)))
}

// 13) Opus: only with opus + ok_owner, and only in candidate, judges and critic.
{
  const a = await run({ mode: 'improve', date: F, opus: true }, scenarioImprove())
  chk('opus without ok_owner: all Sonnet', a.calls.every(l => l.model === 'sonnet') && a.logs.some(l => /opus without ok_owner/.test(l)))
  const b = await run({ mode: 'improve', date: F, opus: true, ok_owner: true }, scenarioImprove())
  const op = b.calls.filter(l => l.model === 'opus')
  chk('opus with ok_owner: only candidate, judges and critic', op.length > 0 && op.every(l => /^ev-(cand|judge:|judge-res:|critic)/.test(l.label)))
}

// 14) Cron/merge origin: without a D- from the project owner with a standing OK not a single agent is launched.
{
  const a = await run({ mode: 'light', date: F, origin: 'cron' }, scenarioImprove())
  chk('cron without ok_standing: 0 agents', a.calls.length === 0 && /standing OK/.test(a.out.stopped))
  const PERM = { ok: true, d: 'D-10', caps: { cap_eq_day: 10000000, cap_eq_month: 40000000, cap_light_day: 1 }, rows_to_producer: false }
  const b = await run({ mode: 'light', date: F, origin: 'merge', ok_standing: 'D-10' }, scenarioImprove({ board: { permission: PERM } }))
  chk('merge with a valid D- runs', b.calls.length === 7 && /live.py permission --d D-10/.test(b.calls[0].prompt))
  const c = await run({ mode: 'light', date: F, origin: 'cron', ok_standing: 'D-103' }, scenarioImprove({ board: { lock: 'no-lock', permission: { ok: false, d: 'D-103', reason: 'D-103 does not talk about the live studio' } } }))
  chk('cron with a D- that is not the live studio one: stops after the board', c.calls.length === 1 && /is not valid as a standing OK/.test(c.out.stopped || ''))
  const c2 = await run({ mode: 'light', date: F, origin: 'cron', ok_standing: 'D-10' }, scenarioImprove({ board: {} }))
  chk('cron without a permission checked in the board: stops and releases the lock', /is not valid as a standing OK/.test(c2.out.stopped || '') && c2.calls.some(l => l.label === 'ev-release-lock'))
  for (const [name, caps] of [['day 99 M', { cap_eq_day: 99000000, cap_eq_month: 40000000, cap_light_day: 1 }], ['month 999 M', { cap_eq_day: 10000000, cap_eq_month: 999000000, cap_light_day: 1 }], ['4 light per day', { cap_eq_day: 10000000, cap_eq_month: 40000000, cap_light_day: 4 }]]) {
    const tp = await run({ mode: 'light', date: F, origin: 'cron', ok_standing: 'D-10' }, scenarioImprove({ board: { permission: Object.assign({}, PERM, { caps }) } }))
    chk(`D-40 caps fixed in the script: permission with ${name} aborts`, /higher than those of D-40/.test(tp.out.stopped || '') && tp.calls.length <= 2 && tp.calls.some(l => l.label === 'ev-release-lock'))
  }
  const tl = await run({ mode: 'light', date: F }, scenarioImprove({ board: { spend_today: { eq: 0, improve: 0, light: 1 } } }))
  chk('default cap: 1 light cycle per day (D-40), the second one stops', /daily cap of light cycles \(1\/1\)/.test(tl.out.stopped || ''))
  const tm = await run({ mode: 'light', date: F, origin: 'cron', ok_standing: 'D-10' }, scenarioImprove({ board: { permission: Object.assign({}, PERM, { caps: { cap_eq_day: 10000000, cap_eq_month: 30000000 } }) } }))
  chk('caps lower than or equal to those of D-40 do run (and the default of light per day is 1)', tm.calls.length === 7 && !/higher/.test(tm.out.stopped || ''))
  const d = await run({ mode: 'light', date: F, origin: 'cron', ok_standing: 'D-10', thresholds: { cap_eq_month: 9e12 }, ok_owner: true }, scenarioImprove({ board: { permission: PERM, spend_month: 39000000 } }))
  chk('cron: args do not raise caps nor does ok_owner skip them (the D- rules)', /spend cap of the month/.test(d.out.stopped || '') && d.logs.some(l => /are ignored \(caps come from the D-\)/.test(l)))
  const d2 = await run({ mode: 'light', date: F, origin: 'cron', ok_standing: 'D-10', thresholds: { eq_by_agent_default: 1 } }, scenarioImprove({ board: { permission: PERM, spend_today: { eq: 9000000, improve: 0, light: 0 }, estimate: { eq_by_agent: 0 } } }))
  chk('cron: args do not cheapen the estimate to sneak under the cap', /spend cap of the day/.test(d2.out.stopped || ''))
  const e = await run({ mode: 'improve', date: F, origin: 'cron', ok_standing: 'D-10' }, scenarioImprove({ board: { permission: PERM } }))
  chk('cron never launches improvement: 0 agents', e.calls.length === 0 && /on demand only/.test(e.out.stopped || ''))
  const f = await run({ mode: 'light', date: F, origin: 'cron', ok_standing: 'D-10' }, scenarioImprove({ board: { permission: Object.assign({}, PERM, { rows_to_producer: true }) } }))
  const fl = f.calls.find(l => l.label === 'ev-rows')
  chk('D- with rows: the producer passes them (real agentType, only BACKLOG, Next)', fl && fl.agentType === 'game-producer' && /-- docs\/BACKLOG.md/.test(fl.prompt) && /Next/.test(fl.prompt) && /never add -A, stash or push/.test(fl.prompt) && f.calls.length === 8)
  const g = await run({ mode: 'light', date: F }, scenarioImprove())
  chk('on request without rows_to_producer: not dispatched', !g.calls.some(l => l.label === 'ev-rows'))
  const h = await run({ mode: 'light', date: F, rows_to_producer: true }, scenarioImprove({ board: { repo: '/srv/games/example-game', rama: 'master' } }))
  chk('rows never to master: without an integration-* branch they are not dispatched', !h.calls.some(l => l.label === 'ev-rows') && h.logs.some(l => /is not an integration branch/.test(l)))
  chk('producer: does not touch a BACKLOG with foreign changes', /status --porcelain docs\/BACKLOG.md/.test(fl.prompt))
  let rr = null
  try { await run({ mode: 'light', date: F, repo: '/srv/games/example-game; rm x' }, scenarioImprove()) } catch (err) { rr = err }
  chk('odd args.repo: error before launching anything', rr && /args.repo/.test(rr.message))
  let rp = null
  try { await run({ mode: 'light', date: F, project: '' }, scenarioImprove()) } catch (err) { rp = err }
  chk('without args.project: error before launching anything', rp && /args.project/.test(rp.message))
}

// 14b) Repo: outside the game checkout or unresolved, error and lock released; behind-branch warning to the log; args.repo goes to the board.
{
  const a = await run({ mode: 'light', date: F }, scenarioImprove({ board: { repo: '/tmp/other_n' } }), true)
  chk('repo outside the game: error and releases the lock', a.err && /repo unresolved/.test(a.err.message) && a.calls.some(l => l.label === 'ev-release-lock'))
  const b = await run({ board_only: true, date: F, repo: '/srv/games/example-game' }, scenarioImprove({ board: { lock: 'no-lock', repo: '/srv/games/example-game', rama: 'master', repo_aviso: 'master is 7 commit(s) behind integration-example' } }))
  chk('args.repo to the board and behind-branch warning', /live.py repo --repo \/srv\/games\/example-game`/.test(b.calls[0].prompt) && b.logs.some(l => /WARNING: master is 7/.test(l)))
  const c = await run({ mode: 'improve', date: F }, scenarioImprove({ board: { cases: C_BASE.cases.map(x => x.agent === 'game-feel-artisan' ? { agent: x.agent, total: 3, seen: [1, 2, 3], reserved: 0 } : x) } }))
  chk('exhausted bank: the piece does not enter and renewing it is proposed', !c.out.pieces.some(p => p.piece === 'game-feel-artisan') && c.logs.some(l => /bank game-feel-artisan without an unseen held-out case/.test(l)) && /proposals\/banks.md/.test(c.calls.find(l => l.label === 'ev-closing').prompt))
}

// 15) Exception midway (critic) or null board: the lock is released in the finally and the error propagates.
{
  const a = await run({ mode: 'improve', date: F }, scenarioImprove({ criticCrashes: true }), true)
  chk('exception midway: error propagates', a.err && /critic blows up/.test(a.err.message))
  chk('exception midway: releases the lock', a.calls.filter(l => l.label === 'ev-release-lock').length === 1)
  const b = await run({ mode: 'light', date: F }, scenarioImprove({ boardNull: true }), true)
  chk('null board: error + releases the lock', b.err && b.calls.some(l => l.label === 'ev-release-lock'))
}

// 16) Watcher (D-102): Bash steps of the Board in light and improvement, never in board_only; 0 more agents; capture "no data".
{
  const VG = { reviewed: 12, fresh_errors: 3, pending: 0, proposals: 1, by_category: '{"foreign-request":1}', rate_capture: null, capture_txt: 'no data (0 later findings)', own_fresh_errors: 0 }
  const a = await run({ mode: 'light', date: F }, scenarioImprove({ board: { watcher: VG } }))
  const cu = a.calls.find(l => l.label === 'ev-board').prompt
  chk('watcher: the Board fills in, reviews the queue and reviews itself', /watcher.py backfill/.test(cu) && /watcher.py review --repo <repo>/.test(cu) && /watcher.py self_review/.test(cu) && /--max 400 --seconds 240/.test(cu))
  chk('watcher: null rate never comes out as 100 %', /NEVER 1/.test(cu) && a.logs.some(l => /own capture no data/.test(l)))
  chk('watcher: separate counters (unattributable, unwatched), precision and proposal cap in the Board', /unattributable, unwatched, precision_txt/.test(cu) && /cap of 5 per day/.test(cu) && /frozen copy/.test(cu))
  chk('watcher: precision shows in the log ("no data" if there are no contrasted marks)', a.logs.some(l => /precision no data/.test(l)))
  chk('watcher: "busy" goes to errors, never as 0 reviewed', /return "busy"[^\n]*to "errors"[^\n]*never put it as 0/.test(cu))
  chk('watcher: light stays at 7 agents', a.calls.length === 7)
  chk('watcher: Lessons does not duplicate the watcher proposals', /error-log.tsv/.test(a.calls.find(l => l.label === 'ev-lessons').prompt))
  chk('watcher: line in the Close (cycle and report)', (a.calls.find(l => l.label === 'ev-closing').prompt.match(/watcher: 12 deliveries reviewed/g) || []).length === 2)
  const b = await run({ board_only: true, date: F }, scenarioImprove({ board: { lock: 'no-lock' } }))
  chk('watcher: board_only does not write a log', !/watcher.py/.test(b.calls[0].prompt))
  const c = await run({ mode: 'light', date: F }, scenarioImprove())
  chk('watcher without a result: it says so, nothing is invented', c.logs.some(l => /watcher: no result/.test(l)))
}

// 17) Self-proposal of the lead agent: only requested by the project owner (pieces + ok_owner), never by priority or cron; --own; installed by another agent.
{
  const a = await run({ mode: 'improve', date: F, pieces: ['studio-improvement-lead'] }, scenarioImprove())
  chk('own without ok_owner: does not enter', !a.calls.some(l => /^ev-base:studio-improvement-lead/.test(l.label)) && a.logs.some(l => /self-proposal of the lead agent\) only enters if the project owner/.test(l)))
  const p = await run({ mode: 'improve', date: F }, scenarioImprove({ board: { priority: [{ piece: 'studio-improvement-lead', points: 99 }] } }))
  chk('own by priority: does not enter', !p.calls.some(l => /studio-improvement-lead/.test(l.label)))
  const cases = C_BASE.cases.concat([{ agent: 'studio-improvement-lead', total: 3, seen: [], reserved: 3 }])
  const b = await run({ mode: 'improve', date: F, pieces: ['studio-improvement-lead'], ok_owner: true }, scenarioImprove({ board: { cases } }))
  const cand = b.calls.find(l => l.label === 'ev-cand:studio-improvement-lead:r1')
  chk('own with ok_owner: enters and prepares with --own', cand && /prepare --piece studio-improvement-lead --skill continuous-studio-improvement .*--own/.test(cand.prompt))
  chk('own: candidate without the lead agentType (another agent)', cand && !cand.agentType)
  chk('own: held-out judges without the lead agentType', b.calls.filter(l => /^ev-judge-res:studio-improvement-lead/.test(l.label)).length === 3 && b.calls.filter(l => /^ev-judge/.test(l.label)).every(l => l.agentType !== 'studio-improvement-lead'))
  const ins = b.calls.find(l => l.label === 'ev-install-own')
  chk('own approved: another agent installs it with a --verdict computed by the code', ins && !ins.agentType && /--verdict '\{"deltas":\[/.test(ins.prompt) && /"installer":"workflow-subagent"/.test(ins.prompt))
  const ci = b.calls.find(l => l.label === 'ev-closing')
  chk('own: the Close (lead agent) does not install it', ci && !/install --staging [^`]*studio-improvement-lead/.test(ci.prompt))
  chk('own: +1 agent in the count', b.out.agents_planned === 15)
  const d = await run({ mode: 'improve', date: F, pieces: ['studio-improvement-lead'], ok_owner: true, origin: 'cron', ok_standing: 'D-40' }, scenarioImprove({ board: { cases } }))
  chk('own by cron: nothing', d.calls.length === 0)
}

for (const f of failures) console.log('FAIL', f)
console.log(`DRY-RUN: ${failures.length ? 'FAIL' : 'OK'} (${n} checks, ${failures.length} failures)`)
process.exit(failures.length ? 1 : 0)
