#!/usr/bin/env python3
"""install_piece.py — prepares, validates, installs and undoes studio pieces (agent + skill). stdlib only.

A "piece" is an agent from the whitelist and, optionally, its skill. The staging mirrors ~/.claude:
  <staging>/agents/<agent>.md   <staging>/skills/<skill>/...   <staging>/origin.json (starting sha)

Subcommands (output: one JSON line):
  prepare  --piece A [--skill S] --staging DIR [--from-staging PREVIOUS_DIR] [--own]
  validate   --staging DIR
  install  --staging DIR --reason TXT --notes "6.5→8" --cycle C [--verdict JSON]
Self-proposal of the lead agent (D-102: the lead agent may also review itself): `--own` is the ONLY way for the lead agent and its skill.
validate additionally requires `watcher.py own-validate` (only the agent, SKILL.md and patterns.tsv; never thresholds, scripts or banks;
no rule with a number removed; patterns are only added) and install requires `--verdict` from independent judges (no
judge nor the installer is the lead agent) with the SAME threshold as the rest, read from the INSTALLED thresholds.md, not from args.
  undo  --id ID [--force] --cycle C
  list
Global options: --root DIR (default ~/.claude) and --live DIR (default <root>/studio-live).
Backups: ALWAYS in <live>/bak/<id>/ (never .bak inside skills/: it would be loaded as a duplicate skill).
Never touches CLAUDE.md, rules (except appending to the changelog), settings, hooks or mods; the lead agent only through --own.
Codes: 0 ok · 1 error · 3 lock busy · 4 validation failed · 5 destination changed by another session.
"""
import argparse, datetime as dt, hashlib, json, os, re, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from studio_board import TEAM  # noqa: E402

SKILLS_OK = ['directing-the-game-studio', 'starting-a-new-game', 'designing-incrementals', 'first-person-3d-game-feel',
             'animating-godot-creatures', 'optimizing-godot-3d', 'designing-pc-and-gamepad-ui', 'publishing-godot-games-on-steam',
             'reviewing-game-fun', 'testing-godot-games', 'judging-like-incremental-streamers',
             'critiquing-games-before-release', 'modeling-faceted-lowpoly', 'designing-game-brands', 'composing-steam-key-art']
EXCLUDED = {'studio-improvement-lead', 'continuous-studio-improvement'}
LEAD, OWN_SK = 'studio-improvement-lead', 'continuous-studio-improvement'


def installed_threshold(root, key, default):
    """Threshold read from the INSTALLED thresholds.md (the self-proposal cannot bring its own)."""
    try:
        for l in open(os.path.join(root, 'skills', OWN_SK, 'references', 'thresholds.md'), encoding='utf-8'):
            m = re.match(r'^-\s*%s\s*=\s*([0-9.]+)' % re.escape(key), l)
            if m:
                return float(m.group(1))
    except OSError:
        pass
    return default


def judgment_ok(root, judgment):
    """Same criterion as the workflow for the rest: >=3 judgments of the held-out case, mean Δ >= delta_minimum, none < 0,
    0 severe, 0 nonexistent; judges and installer different from the lead agent."""
    m = []
    if not isinstance(judgment, dict):
        return ['missing --verdict (independent judges)']
    ds = judgment.get('deltas') or []
    judges = judgment.get('judges') or []
    dmin = installed_threshold(root, 'delta_minimum', 1.0)
    if len(ds) < 3 or len(judges) < len(ds):
        m.append('3 judgments with their judge are needed (there are %d)' % len(ds))
    if any(str(j).strip() in ('', LEAD) for j in judges) or str(judgment.get('installer', '')).strip() in ('', LEAD):
        m.append('judge or installer empty or = studio-improvement-lead (it must be another agent)')
    try:
        ds = [float(x) for x in ds]
    except (TypeError, ValueError):
        return m + ['non-numeric deltas']
    if ds and sum(ds) / len(ds) < dmin:
        m.append('mean Δ %.2f < delta_minimum %.2f (installed thresholds.md)' % (sum(ds) / len(ds), dmin))
    if any(d < 0 for d in ds):
        m.append('there are judgments against')
    if int(judgment.get('severe_count', 1)) > installed_threshold(root, 'serious_max', 0) or int(judgment.get('nonexistent', 1)) > installed_threshold(root, 'nonexistent_max', 0):
        m.append('severe issues or nonexistent commands')
    return m
CAP_AGENT, CAP_SKILL = 150, 500
IGNORE = re.compile(r'(\.bak|~$|\.orig$|\.tmp$|__pycache__|\.DS_Store)')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(65536), b''):
            h.update(b)
    return h.hexdigest()


def files(base):
    """relative paths (agents/x.md, skills/s/...) under base, without copies or temporary files."""
    out = []
    for sub in ('agents', 'skills'):
        d = os.path.join(base, sub)
        if not os.path.isdir(d):
            continue
        for r, ds, fs in os.walk(d):
            ds[:] = [x for x in ds if not IGNORE.search(x)]
            for f in fs:
                if not IGNORE.search(f):
                    out.append(os.path.relpath(os.path.join(r, f), base))
    return sorted(out)


def frontmatter(p):
    try:
        txt = open(p, encoding='utf-8').read()
    except OSError:
        return {}
    m = re.match(r'^---\n(.*?)\n---\n', txt, re.S)
    fm = {}
    if m:
        for l in m.group(1).splitlines():
            mm = re.match(r'^([A-Za-z_-]+):\s*(.*)$', l)
            if mm:
                fm[mm.group(1)] = mm.group(2).strip()
    return fm


def pieces_of(staging):
    ags = [f[len('agents/'):-3] for f in files(staging) if f.startswith('agents/') and f.endswith('.md') and f.count('/') == 1]
    sks = sorted({f.split('/')[1] for f in files(staging) if f.startswith('skills/')})
    return ags, sks


def lines_utiles(txt):
    return {l.strip() for l in txt.splitlines() if len(l.strip()) >= 25 and not re.match(r'^[#|\-\s`*]+$', l.strip())}


def prepare(root, piece, skill, staging, since=None, own=False):
    if own:
        if piece not in (None, LEAD) or skill not in (None, OWN_SK) or not (piece or skill):
            return 4, {'error': '--own only applies to studio-improvement-lead and its skill'}
    elif piece in EXCLUDED or skill in EXCLUDED:
        return 4, {'error': 'piece excluded from the loop (it would modify itself; its route is --own with an independent judge)'}
    if piece and piece not in TEAM and not own:
        return 4, {'error': 'agent outside the whitelist: %s' % piece}
    if skill and skill not in SKILLS_OK and not own:
        return 4, {'error': 'skill outside the whitelist: %s' % skill}
    src = since or root
    os.makedirs(os.path.join(staging, 'agents'), exist_ok=True)
    rels = []
    if piece:
        a = os.path.join(src, 'agents', piece + '.md')
        if not os.path.exists(a):
            return 1, {'error': 'does not exist: %s' % a}
        shutil.copy2(a, os.path.join(staging, 'agents', piece + '.md'))
        rels.append('agents/%s.md' % piece)
    if skill and own:
        # Self-proposal: ONLY SKILL.md and patterns.tsv. Neither banks (the exam: rubric of the held-out case), nor thresholds, nor
        # scripts reach the candidate's staging; and since their sha does not enter origin, install cannot touch them.
        for rel in ('SKILL.md', os.path.join('references', 'patterns.tsv')):
            a = os.path.join(src, 'skills', skill, rel)
            if not os.path.exists(a):
                return 1, {'error': 'does not exist: %s' % a}
            os.makedirs(os.path.dirname(os.path.join(staging, 'skills', skill, rel)), exist_ok=True)
            shutil.copy2(a, os.path.join(staging, 'skills', skill, rel))
    elif skill:
        s = os.path.join(src, 'skills', skill)
        if not os.path.isdir(s):
            return 1, {'error': 'does not exist: %s' % s}
        dst = os.path.join(staging, 'skills', skill)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(s, dst, ignore=lambda d, fs: [f for f in fs if IGNORE.search(f)])
    origin = {'piece': piece, 'skill': skill, 'sha': {}, 'own': bool(own)}
    only_files = {'skills/%s/SKILL.md' % skill, 'skills/%s/references/patterns.tsv' % skill} if own else None
    for rel in files(root):
        if rel == 'agents/%s.md' % piece or (skill and rel.startswith('skills/%s/' % skill) and (only_files is None or rel in only_files)):
            origin['sha'][rel] = sha(os.path.join(root, rel))
    if since and os.path.exists(os.path.join(since, 'origin.json')):
        origin = json.load(open(os.path.join(since, 'origin.json')))   # r2 keeps the sha of the baseline
    json.dump(origin, open(os.path.join(staging, 'origin.json'), 'w'), indent=1)
    return 0, {'prepared': staging, 'files': len(files(staging))}


def removed(live):
    p = os.path.join(live, 'removed.json')
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def validate(root, staging, live):
    reasons, info = [], {}
    try:
        origin = json.load(open(os.path.join(staging, 'origin.json')))
    except (OSError, ValueError):
        return 4, {'ok': False, 'reasons': ['missing origin.json (use prepare)']}
    ags, sks = pieces_of(staging)
    own = origin.get('own') is True
    if not ags and not sks:
        reasons.append('empty staging')
    if own:
        import watcher   # noqa: E402  (same directory)
        pv = watcher.own_validate(root, staging)
        reasons += ['self-proposal: ' + x for x in pv['reasons']]
    for a in ags:
        if own and a == LEAD:
            pass
        elif a in EXCLUDED or a not in TEAM:
            reasons.append('agent outside the whitelist: %s' % a)
            continue
        fresh = os.path.join(staging, 'agents', a + '.md')
        old = os.path.join(root, 'agents', a + '.md')
        fn, fv = frontmatter(fresh), frontmatter(old)
        for k in ('name', 'model', 'tools'):
            if fn.get(k) != fv.get(k):
                reasons.append('%s: frontmatter %s changed' % (a, k))
        if not fn.get('description'):
            reasons.append('%s: no description' % a)
        n = sum(1 for _ in open(fresh, encoding='utf-8'))
        info['agents/%s.md' % a] = n
        if n > CAP_AGENT:
            reasons.append('%s: %d lines > %d' % (a, n, CAP_AGENT))
    for s in sks:
        if own and s == OWN_SK:
            pass
        elif s in EXCLUDED or s not in SKILLS_OK:
            reasons.append('skill outside the whitelist: %s' % s)
            continue
        sk = os.path.join(staging, 'skills', s, 'SKILL.md')
        if not os.path.exists(sk):
            reasons.append('%s: missing SKILL.md' % s)
            continue
        fn, fv = frontmatter(sk), frontmatter(os.path.join(root, 'skills', s, 'SKILL.md'))
        if fn.get('name') != fv.get('name'):
            reasons.append('%s: name changed' % s)
        if fv.get('description', '').startswith('Use when') and not fn.get('description', '').startswith('Use when'):
            reasons.append('%s: description no longer starts with "Use when"' % s)   # no regression; the old ones are not blocked
        n = sum(1 for _ in open(sk, encoding='utf-8'))
        info['skills/%s/SKILL.md' % s] = n
        if n > CAP_SKILL:
            reasons.append('%s: SKILL.md %d lines > %d' % (s, n, CAP_SKILL))
        for rel in files(staging):
            if rel.startswith('skills/%s/' % s) and IGNORE.search(rel):
                reasons.append('%s: copy or temporary file inside the skill: %s' % (s, rel))
    # Anti-loop: do not reintroduce what was removed in the last 3 changes of the piece.
    q = removed(live)
    piece = origin.get('piece') or origin.get('skill')
    forbidden = set()
    for ent in q.get(piece, [])[-3:]:
        forbidden |= set(ent.get('lines', []))
    if forbidden:
        for rel in files(staging):
            try:
                txt = open(os.path.join(staging, rel), encoding='utf-8').read()
            except (OSError, UnicodeDecodeError):
                continue
            round = lines_utiles(txt) & forbidden
            if round:
                reasons.append('anti-loop: %s reintroduces %d line(s) removed in the last 3 changes' % (rel, len(round)))
    return (0 if not reasons else 4), {'ok': not reasons, 'reasons': reasons, 'lines': info, 'agents': ags, 'skills': sks}


def take_lock(live):
    d = os.path.join(live, 'lock-install')
    os.makedirs(live, exist_ok=True)
    try:
        os.mkdir(d)
        return d
    except FileExistsError:
        if (dt.datetime.now().timestamp() - os.path.getmtime(d)) > 1800:
            shutil.rmtree(d, ignore_errors=True)
            os.mkdir(d)
            return d
        return None


def changelog(root, txt):
    p = os.path.join(root, 'studio-live', 'studio-changelog.md')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fresh = not os.path.exists(p)
    with open(p, 'a', encoding='utf-8') as f:
        if fresh:
            f.write('# Studio changes (append only)\n\n')
        f.write(txt.rstrip() + '\n\n')
    return p


def load_state(live):
    try:
        return json.load(open(os.path.join(live, 'state.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save_state(live, e):
    tmp = os.path.join(live, 'state.json.tmp')
    json.dump(e, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(live, 'state.json'))


def install(root, staging, live, reason, notes, cycle, judgment=None):
    # Idempotent: if this staging was already installed in this cycle and the destination is unchanged, it does not repeat (Close retries).
    try:
        origin0 = json.load(open(os.path.join(staging, 'origin.json')))
        piece0 = origin0.get('piece') or origin0.get('skill')
        pid0 = re.sub(r'[^0-9A-Za-z-]', '', cycle.replace('T', '-')) + '__' + piece0
        for r0 in load_state(live).get('installations', []):
            if r0.get('id') == pid0 and r0.get('state') == 'installed' and all(
                    os.path.exists(os.path.join(root, rel)) and sha(os.path.join(root, rel)) == s0 for rel, s0 in r0['after'].items()):
                return 0, {'installed': True, 'id': pid0, 'was_already': True}
    except (OSError, ValueError, TypeError):
        pass
    rc, v = validate(root, staging, live)
    if rc:
        return rc, {'installed': False, 'reasons': v['reasons']}
    own = json.load(open(os.path.join(staging, 'origin.json'))).get('own') is True
    if own:
        mj = judgment_ok(root, judgment)
        if mj:
            return 4, {'installed': False, 'reasons': ['self-proposal without a valid independent judgment: ' + '; '.join(mj)]}
        notes = '%s · self-proposal of the lead agent; judges %s; installer %s' % (notes, ','.join(map(str, judgment.get('judges', []))), judgment.get('installer'))
    lk = take_lock(live)
    if not lk:
        return 3, {'installed': False, 'reasons': ['lock-install busy']}
    try:
        origin = json.load(open(os.path.join(staging, 'origin.json')))
        changed = []
        for rel, s0 in origin['sha'].items():
            dst = os.path.join(root, rel)
            if not os.path.exists(dst) or sha(dst) != s0:
                changed.append(rel)
        if changed:
            return 5, {'installed': False, 'reasons': ['destination changed since the baseline (another session): ' + ', '.join(changed[:5])]}
        piece = origin.get('piece') or origin.get('skill')
        pid = re.sub(r'[^0-9A-Za-z-]', '', cycle.replace('T', '-')) + '__' + piece
        bak = os.path.join(live, 'bak', pid)
        fresh_items = [r for r in files(staging)]
        old_files = list(origin['sha'])
        log = {'id': pid, 'piece': piece, 'skill': origin.get('skill'), 'cycle': cycle, 'reason': reason, 'notes': notes,
                    'state': 'installed', 'bak': bak, 'before': origin['sha'], 'after': {}, 'fresh_items': [], 'removed_files': []}
        quit_lines = set()
        for rel in sorted(set(old_files) | set(fresh_items)):
            old_src = os.path.join(root, rel)
            if os.path.exists(old_src):
                os.makedirs(os.path.dirname(os.path.join(bak, rel)), exist_ok=True)
                shutil.copy2(old_src, os.path.join(bak, rel))
        for rel in old_files:
            if rel not in fresh_items:
                os.remove(os.path.join(root, rel))
                log['removed_files'].append(rel)
        for rel in fresh_items:
            dst = os.path.join(root, rel)
            before = ''
            if os.path.exists(dst):
                try:
                    before = open(dst, encoding='utf-8').read()
                except UnicodeDecodeError:
                    before = ''
            else:
                log['fresh_items'].append(rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(staging, rel), dst)
            log['after'][rel] = sha(dst)
            try:
                quit_lines |= lines_utiles(before) - lines_utiles(open(dst, encoding='utf-8').read())
            except UnicodeDecodeError:
                pass
        # Revalidate at the destination (frontmatter and lines).
        rc2, v2 = validate_destination(root, log)
        if rc2:
            restore(root, log)
            return 4, {'installed': False, 'reasons': ['revalidation at destination: ' + '; '.join(v2)]}
        q = removed(live)
        q.setdefault(piece, []).append({'id': pid, 'lines': sorted(quit_lines)[:400]})
        q[piece] = q[piece][-3:]
        json.dump(q, open(os.path.join(live, 'removed.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        e = load_state(live)
        log['cycle_n'] = int(e.get('cycle_n') or 0)   # to limit the rollback to the next 2 windows
        e.setdefault('installations', []).append(log)
        save_state(live, e)
        cmd = '~/.claude/skills/continuous-studio-improvement/scripts/install_piece.py undo --id %s --cycle <date>' % pid
        changelog(root, '## %s %s — install\n- reason: %s\n- notes base→cand: %s\n- files: %d (new %d, removed %d), removed lines: %d\n- bak: %s\n- undo: `%s`\n- cycle: %s'
                  % (cycle, piece, reason, notes, len(fresh_items), len(log['fresh_items']), len(log['removed_files']), len(quit_lines), bak, cmd, cycle))
        return 0, {'installed': True, 'id': pid, 'bak': bak, 'files': len(fresh_items)}
    finally:
        shutil.rmtree(lk, ignore_errors=True)


def validate_destination(root, reg):
    m = []
    for rel, s in reg['after'].items():
        if sha(os.path.join(root, rel)) != s:
            m.append('sha differs after copying: ' + rel)
    for rel, s0 in reg['before'].items():
        if rel.startswith('agents/') and rel in reg['after']:
            fb = frontmatter(os.path.join(reg['bak'], rel))
            fa = frontmatter(os.path.join(root, rel))
            for k in ('name', 'model', 'tools'):
                if fb.get(k) != fa.get(k):
                    m.append('%s: %s changed' % (rel, k))
    return (1 if m else 0), m


def restore(root, reg):
    for rel in reg.get('fresh_items', []):
        p = os.path.join(root, rel)
        if os.path.exists(p):
            os.remove(p)
    for r, ds, fs in os.walk(reg['bak']):
        for f in fs:
            src = os.path.join(r, f)
            rel = os.path.relpath(src, reg['bak'])
            os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
            shutil.copy2(src, os.path.join(root, rel))


def undo(root, live, pid, cycle, force=False):
    e = load_state(live)
    regs = [r for r in e.get('installations', []) if r.get('id') == pid]
    if not regs:
        return 1, {'undone': False, 'reasons': ['unknown id: %s' % pid]}
    reg = regs[-1]
    if reg.get('state') != 'installed':
        return 1, {'undone': False, 'reasons': ['was already %s' % reg.get('state')]}
    changed = [rel for rel, s in reg['after'].items() if not os.path.exists(os.path.join(root, rel)) or sha(os.path.join(root, rel)) != s]
    if changed and not force:
        return 5, {'undone': False, 'reasons': ['changed after installing (use --force if the project owner asks): ' + ', '.join(changed[:5])]}
    lk = take_lock(live)
    if not lk:
        return 3, {'undone': False, 'reasons': ['lock-install busy']}
    try:
        restore(root, reg)
        reg['state'] = 'undone'
        reg['undone_in'] = cycle
        enf = e.setdefault('cooldown', {})
        f = dt.datetime.fromisoformat(cycle if 'T' in cycle else cycle + 'T00:00')
        enf[reg['piece']] = {'since': cycle, 'until': (f + dt.timedelta(hours=48)).strftime('%Y-%m-%dT%H:%M'), 'cycles_remaining': 3}
        save_state(live, e)
        changelog(root, '## %s %s — undo\n- undoes: %s (restored from %s)\n- piece cooling down 48 h / 3 cycles' % (cycle, reg['piece'], pid, reg['bak']))
        return 0, {'undone': True, 'id': pid}
    finally:
        shutil.rmtree(lk, ignore_errors=True)


# ---------------------------------------------------------------- self-test
def selfcheck():
    tmp = tempfile.mkdtemp(prefix='install-st-')
    failures = []

    def chk(n, a, b):
        if a != b:
            failures.append('%s: %r != %r' % (n, a, b))
    try:
        root = os.path.join(tmp, 'claude')
        live = os.path.join(root, 'studio-live')
        os.makedirs(os.path.join(root, 'agents'))
        os.makedirs(os.path.join(root, 'skills', 'testing-godot-games', 'references'))
        AG = '---\nname: godot-playtest-qa\ndescription: Use when QA\ntools: Bash, Read\nmodel: sonnet\n---\n\nYou are QA.\n- Old rule that will be removed because it expired completely.\n'
        open(os.path.join(root, 'agents', 'godot-playtest-qa.md'), 'w').write(AG)
        open(os.path.join(root, 'agents', 'studio-improvement-lead.md'), 'w').write('---\nname: studio-improvement-lead\nmodel: sonnet\n---\n')
        SK = '---\nname: testing-godot-games\ndescription: Use when testing\n---\n# Skill\n'
        open(os.path.join(root, 'skills', 'testing-godot-games', 'SKILL.md'), 'w').write(SK)
        open(os.path.join(root, 'skills', 'testing-godot-games', 'SKILL.md.bak-2025-11-01'), 'w').write('old copy')
        open(os.path.join(root, 'skills', 'testing-godot-games', 'references', 'r.md'), 'w').write('ref\n')
        st = os.path.join(tmp, 'st', 'r1')
        rc, r = prepare(root, 'godot-playtest-qa', 'testing-godot-games', st)
        chk('prepare', rc, 0)
        chk('prepare without .bak', os.path.exists(os.path.join(st, 'skills', 'testing-godot-games', 'SKILL.md.bak-2025-11-01')), False)
        rc, r = prepare(root, 'studio-improvement-lead', None, os.path.join(tmp, 'x'))
        chk('lead agent excluded', rc, 4)
        rc, r = validate(root, st, live)
        chk('validate intact copy', rc, 0)
        # candidate: improves the text, removes the old rule
        open(os.path.join(st, 'agents', 'godot-playtest-qa.md'), 'w').write(AG.replace('- Old rule that will be removed because it expired completely.\n', '- New step: tools/gate.sh quick before delivering.\n'))
        open(os.path.join(st, 'skills', 'testing-godot-games', 'references', 'fresh_one.md'), 'w').write('fresh_one\n')
        # cases that must fail
        malo = os.path.join(tmp, 'st', 'malo')
        prepare(root, 'godot-playtest-qa', None, malo)
        open(os.path.join(malo, 'agents', 'godot-playtest-qa.md'), 'w').write(AG.replace('model: sonnet', 'model: opus'))
        chk('changed model fails', validate(root, malo, live)[0], 4)
        open(os.path.join(malo, 'agents', 'godot-playtest-qa.md'), 'w').write(AG + 'x\n' * 200)
        chk('long agent fails', validate(root, malo, live)[0], 4)
        rc, r = install(root, st, live, 'rej 3/5, no-queue pattern (a1,a2)', '6.0→7.5', '2025-12-02T20:00')
        chk('install', (rc, r.get('installed')), (0, True))
        pid = r.get('id')
        rc2, r2 = install(root, st, live, 'rej 3/5, no-queue pattern (a1,a2)', '6.0→7.5', '2025-12-02T20:00')
        chk('reinstalling in the same cycle is idempotent', (rc2, r2.get('was_already')), (0, True))
        chk('a single changelog entry', open(os.path.join(root, 'studio-live', 'studio-changelog.md')).read().count('— install'), 1)
        chk('cycle_n saved', load_state(live)['installations'][-1].get('cycle_n'), 0)
        chk('destination updated', 'New step' in open(os.path.join(root, 'agents', 'godot-playtest-qa.md')).read(), True)
        chk('new reference installed', os.path.exists(os.path.join(root, 'skills', 'testing-godot-games', 'references', 'fresh_one.md')), True)
        chk('bak outside skills', os.path.exists(os.path.join(live, 'bak', pid, 'agents', 'godot-playtest-qa.md')), True)
        baks_in_skills = [f for r_, d_, fs in os.walk(os.path.join(root, 'skills')) for f in fs if 'bak' in f and f != 'SKILL.md.bak-2025-11-01']
        chk('no new .bak in skills', baks_in_skills, [])
        cl = open(os.path.join(root, 'studio-live', 'studio-changelog.md')).read()
        chk('changelog', ('godot-playtest-qa — install' in cl) and ('undo --id ' + pid in cl), True)
        # anti-loop: a candidate that reintroduces the removed rule
        st2 = os.path.join(tmp, 'st', 'r9')
        prepare(root, 'godot-playtest-qa', None, st2)
        open(os.path.join(st2, 'agents', 'godot-playtest-qa.md'), 'a').write('- Old rule that will be removed because it expired completely.\n')
        rc, r = validate(root, st2, live)
        chk('anti-loop', (rc, any('anti-loop' in m for m in r['reasons'])), (4, True))
        # parallel session: someone changes the destination after prepare
        st3 = os.path.join(tmp, 'st', 'r10')
        prepare(root, 'godot-playtest-qa', None, st3)
        open(os.path.join(st3, 'agents', 'godot-playtest-qa.md'), 'a').write('- Another harmless and long enough improvement.\n')
        open(os.path.join(root, 'agents', 'godot-playtest-qa.md'), 'a').write('- change from another session with long text.\n')
        rc, r = install(root, st3, live, 'm', 'n', '2025-12-02T21:00')
        chk('aborts if another session changed the destination', rc, 5)
        rc, r = undo(root, live, pid, '2025-12-02T22:00')
        chk('undo blocks if it changed afterwards', rc, 5)
        rc, r = undo(root, live, pid, '2025-12-02T22:00', force=True)
        chk('forced undo', rc, 0)
        chk('restored', 'Old rule' in open(os.path.join(root, 'agents', 'godot-playtest-qa.md')).read(), True)
        chk('new reference removed', os.path.exists(os.path.join(root, 'skills', 'testing-godot-games', 'references', 'fresh_one.md')), False)
        chk('cooldown after undo', 'godot-playtest-qa' in load_state(live).get('cooldown', {}), True)
        chk('changelog undo', '— undo' in open(os.path.join(root, 'studio-live', 'studio-changelog.md')).read(), True)
    except Exception:
        import traceback
        failures.append(traceback.format_exc(limit=4))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in failures:
        print('FAIL', f)
    _own_selfcheck(failures)
    print('SELF-TEST install_piece: %s (%d failures)' % ('OK' if not failures else 'FAIL', len(failures)))
    return 0 if not failures else 1


def _own_selfcheck(failures):
    tmp = tempfile.mkdtemp(prefix='install-own-st-')

    def chk(n, a, b):
        if a != b:
            failures.append('%s: %r != %r' % (n, a, b))
    try:
        root = os.path.join(tmp, 'claude')
        live = os.path.join(root, 'studio-live')
        sk = os.path.join(root, 'skills', OWN_SK)
        os.makedirs(os.path.join(sk, 'references'))
        os.makedirs(os.path.join(sk, 'scripts'))
        os.makedirs(os.path.join(root, 'agents'))
        J = '---\nname: studio-improvement-lead\ndescription: Use when x\ntools: Bash\nmodel: sonnet\n---\n- Rollback: only with >= 3 evaluations.\n'
        open(os.path.join(root, 'agents', LEAD + '.md'), 'w').write(J)
        open(os.path.join(sk, 'SKILL.md'), 'w').write('---\nname: continuous-studio-improvement\ndescription: Use when y\n---\nCaps: 10 M eq per day.\n')
        open(os.path.join(sk, 'references', 'thresholds.md'), 'w').write('- delta_minimum = 1\n- serious_max = 0\n- nonexistent_max = 0\n')
        open(os.path.join(sk, 'references', 'patterns.tsv'), 'w').write('# c\nreal-home\tHOME real\n')
        open(os.path.join(sk, 'scripts', 'x.py'), 'w').write('print(1)\n')
        os.makedirs(os.path.join(sk, 'banks'))
        open(os.path.join(sk, 'banks', 'studio-improvement-lead.md'), 'w').write('## Case 3\n### Rubric (judge only)\n- secret\n')
        st = os.path.join(tmp, 'st')
        chk('lead agent without --own stays excluded', prepare(root, LEAD, None, os.path.join(tmp, 'n'))[0], 4)
        chk('--own with another agent fails', prepare(root, 'godot-playtest-qa', None, os.path.join(tmp, 'n2'), own=True)[0], 4)
        chk('prepare own', prepare(root, LEAD, OWN_SK, st, own=True)[0], 0)
        chk('own: the candidate does not see its bank (the exam), nor thresholds, nor scripts', sorted(files(st)), sorted(['agents/%s.md' % LEAD, 'skills/%s/SKILL.md' % OWN_SK, 'skills/%s/references/patterns.tsv' % OWN_SK]))
        with open(os.path.join(st, 'skills', OWN_SK, 'references', 'patterns.tsv'), 'a') as f:
            f.write('unsigned\tGatekeeper|unsigned\n')   # NEW and narrow category (not the watcher's and not broad ones: watcher.py)
        chk('validate own (adds regex)', validate(root, st, live)[0], 0)
        ptp = os.path.join(st, 'skills', OWN_SK, 'references', 'patterns.tsv')
        bpt = open(ptp, encoding='utf-8').read()
        open(ptp, 'w', encoding='utf-8').write(bpt + 'long-report\t.\n')
        chk('judge attack (long-report<TAB>.): validate fails', validate(root, st, live)[0], 4)
        open(ptp, 'w', encoding='utf-8').write(bpt)
        open(os.path.join(st, 'skills', OWN_SK, 'references', 'thresholds.md'), 'w').write('- delta_minimum = 0.2\n')
        chk('own touching thresholds: validate fails', validate(root, st, live)[0], 4)
        os.remove(os.path.join(st, 'skills', OWN_SK, 'references', 'thresholds.md'))
        good = {'deltas': [1.5, 1.0, 1.2], 'judges': ['workflow-subagent'] * 3, 'severe_count': 0, 'nonexistent': 0, 'installer': 'workflow-subagent'}
        chk('own without judgment does not install', install(root, st, live, 'm', 'n', '2025-12-03T10:00')[0], 4)
        chk('judge = lead agent does not install', install(root, st, live, 'm', 'n', '2025-12-03T10:00', dict(good, judges=['workflow-subagent', LEAD, 'x']))[0], 4)
        chk('installer = lead agent does not install', install(root, st, live, 'm', 'n', '2025-12-03T10:00', dict(good, installer=LEAD))[0], 4)
        chk('mean < installed delta_minimum does not install', install(root, st, live, 'm', 'n', '2025-12-03T10:00', dict(good, deltas=[1, 0.5, 0.6]))[0], 4)
        chk('judgment against does not install', install(root, st, live, 'm', 'n', '2025-12-03T10:00', dict(good, deltas=[3, 2, -0.1]))[0], 4)
        chk('2 judgments are not enough', install(root, st, live, 'm', 'n', '2025-12-03T10:00', dict(good, deltas=[2, 2], judges=['a', 'b']))[0], 4)
        rc, r = install(root, st, live, 'screenshot 1/14', '6→8', '2025-12-03T10:00', good)
        chk('own with independent judgment installs', rc, 0)
        cl = open(os.path.join(root, 'studio-live', 'studio-changelog.md'), encoding='utf-8').read()
        chk('changelog says self-proposal', 'self-proposal of the lead agent' in cl, True)
        chk('new regex installed', 'unsigned' in open(os.path.join(sk, 'references', 'patterns.tsv')).read(), True)
        chk('scripts intact', open(os.path.join(sk, 'scripts', 'x.py')).read(), 'print(1)\n')
        chk('bank and thresholds remain installed', (os.path.exists(os.path.join(sk, 'banks', 'studio-improvement-lead.md')), os.path.exists(os.path.join(sk, 'references', 'thresholds.md'))), (True, True))
        chk('bak of own outside skills', os.path.exists(os.path.join(live, 'bak', r.get('id', '-'), 'agents', LEAD + '.md')), True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if '--self-test' in sys.argv:
        return selfcheck()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root', default=os.path.expanduser('~/.claude'), dest='root')
    ap.add_argument('--live')
    sp = ap.add_subparsers(dest='command', required=True)
    p = sp.add_parser('prepare'); p.add_argument('--piece', dest='piece'); p.add_argument('--skill'); p.add_argument('--staging', required=True); p.add_argument('--from-staging', dest='since_staging'); p.add_argument('--own', action='store_true', dest='own')
    p = sp.add_parser('validate'); p.add_argument('--staging', required=True)
    p = sp.add_parser('install'); p.add_argument('--staging', required=True); p.add_argument('--reason', required=True, dest='reason'); p.add_argument('--notes', required=True, dest='notes'); p.add_argument('--cycle', required=True, dest='cycle'); p.add_argument('--verdict', dest='judgment')
    p = sp.add_parser('undo'); p.add_argument('--id', required=True); p.add_argument('--cycle', required=True, dest='cycle'); p.add_argument('--force', action='store_true', dest='force')
    sp.add_parser('list')
    a = ap.parse_args()
    live = a.live or os.path.join(a.root, 'studio-live')
    if a.command == 'prepare':
        if not (a.piece or a.skill):
            ap.error('prepare needs --piece or --skill')
        rc, out = prepare(a.root, a.piece, a.skill, a.staging, a.since_staging, a.own)
    elif a.command == 'validate':
        rc, out = validate(a.root, a.staging, live)
    elif a.command == 'install':
        try:
            jz = json.loads(a.judgment) if a.judgment else None
        except ValueError:
            jz = 'malformed'
        rc, out = install(a.root, a.staging, live, a.reason, a.notes, a.cycle, jz)
    elif a.command == 'undo':
        rc, out = undo(a.root, live, a.id, a.cycle, a.force)
    else:
        rc, out = 0, {'installations': [{k: r.get(k) for k in ('id', 'piece', 'state', 'notes', 'cycle')} for r in load_state(live).get('installations', [])[-20:]]}
    print(json.dumps(out, ensure_ascii=False))
    return rc


if __name__ == '__main__':
    sys.exit(main())
