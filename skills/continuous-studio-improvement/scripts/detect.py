#!/usr/bin/env python3
"""detect.py — detection over the board and static lint of the team (stdlib only, no network).

Usage:
  detect.py --tsv BOARD.tsv [--tsv-prev PREVIOUS.tsv] [--agents ~/.claude/agents] [--skills ~/.claude/skills]
              [--repo REPO] [--mem MEM] [--global ~/.claude/CLAUDE.md] [--live DIR] [--git-since YYYY-MM-DD]
              [--workflow PATH.js]
  detect.py --self-test
Output: JSON {worsen[], patterns_repeated[], gaps_role[], broken_handoffs[], contradictions[], rollback[],
              priority[{piece, skill, points, reasons[]}], lint[]}
It never fixes anything: what it finds goes to proposals (contradictions) or to the improvement queue (priority).
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from studio_board import TEAM, ownership_table, owner_of_path  # noqa: E402

PIECES_TSV = os.path.join(HERE, '..', 'references', 'pieces.tsv')
EXTRA_OWNERS = ['docs/reports/', 'docs/evidence/', 'docs/SESSION.md', 'docs/LOG.md', 'docs/archive/', 'project.yaml',
                '.claude/rules/', 'docs/audit/', 'docs/captures/', '.gitignore', 'CLAUDE.md', 'README.md']
PREFIXES_SKILL = ('designing-', 'first-person-', 'animating-', 'optimizing-', 'publishing-', 'reviewing-', 'testing-', 'judging-',
                  'critiquing-', 'modeling-', 'composing-', 'starting-', 'directing-')
SUFFIXES_AGENT = ('-designer', '-engineer', '-analyst', '-reviewer', '-artisan', '-producer', '-director', '-prototyper', '-modeler',
                  '-judge', '-critic', '-optimizer', '-animator', '-artist', '-lead',
                  '-games', '-godot', '-3d', '-pc', '-steam', '-incrementals', '-lowpoly', '-streamers', '-fun', '-balance')
HANDOFF = re.compile(r'(?:REQUEST to|asks? (?:it )?(?:of|to)|(?:hands?|passes?|delivers?)(?: it)?(?: over)? to)\s+`?([a-z0-9]+(?:-[a-z0-9]+)+)`?')
KEYS = {
    'max_godot_agents': [r'max_godot_agents\s*:\s*(\d)\b', r'max_godot_agents`?[^\n]{0,40}?\((\d)\)', r'\((\d) in [A-Z][a-z]+\)',
                          r'(?:≤|<=|max\.?|maximum|cap(?: of)?|up to)\s*(\d)\s+(?:Godot\s+agents?|agents?\s+(?:with\s+)?Godot)'],
    'cap_report_lines': [r'[Rr]eport[^\n]{0,30}?(?:≤|<=|max(?:imum)?\.?(?: of)?)\s*(\d{1,2})\s*lines'],
    'cap_rows_now': [r'(?:≤|<=)\s*(\d{1,2})\s*(?:rows\s+)?open', r'cap of (\d{1,2}) from D-105'],
}
NO_PATTERN = {'no-report'}
# Priority NORMALIZED by volume (judge: with absolute counts godot-engineer, 123 assignments against 10-24 for the
# rest, always came first). Rejection = smoothed rate rej/(n + FLOOR_N) (without a floor, 1 of 2 would weigh more than 6 of
# 16); pattern = weight × min(1, k/assignments ÷ FULL_RATE_PATTERN). Lost reports: weight 0 (they belong to the harness, not to the
# agent) and go to their own proposal ("harness"). Project owner corrections and bank drops stay absolute.
FLOOR_N = 4
WEIGHT_REJECTION = 20
WEIGHT_PATTERN = 3
FULL_RATE_PATTERN = 0.10
LOST_WEIGHT = 0
WATCH_DAYS = 7   # rollback: days of watch after installing a piece
PRECEDENCE = {'memory': 0, 'repo': 1, 'global': 2, 'skill': 3, 'agent': 3}


def read_tsv(p):
    rows, hdr = [], None
    if not p or not os.path.exists(p):
        return rows
    for l in open(p, encoding='utf-8'):
        if l.startswith('#') or not l.strip():
            continue
        c = l.rstrip('\n').split('\t')
        if hdr is None:
            hdr = c
            continue
        rows.append(dict(zip(hdr, c)))
    return rows


def num(x, d=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def read_pieces(p=PIECES_TSV):
    out = []
    for l in open(p, encoding='utf-8'):
        if l.startswith('#') or not l.strip():
            continue
        c = l.rstrip('\n').split('\t')
        out.append((None if c[0] == '-' else c[0], None if c[1] == '-' else c[1],
                    [] if len(c) < 3 or c[2] == '-' else c[2].split(',')))
    return out


def patterns(f):
    out = {}
    for kv in (f.get('patterns_top') or '').split(','):
        if ':' in kv:
            k, v = kv.rsplit(':', 1)
            out[k] = int(num(v, 0))
    return out


def date_memory(txt, path):
    m = re.search(r'(\d{2})-(\d{2})(?:-(\d{4}))?', txt[:600])
    if m:
        return '%s-%s-%s' % (m.group(3) or '2025', m.group(2), m.group(1))
    return ''


def sources(a):
    out = []
    if a.globalmd and os.path.exists(a.globalmd):
        out.append(('global', a.globalmd))
    if a.repo:
        for p in [os.path.join(a.repo, 'CLAUDE.md'), os.path.join(a.repo, 'project.yaml')] + sorted(glob.glob(os.path.join(a.repo, '.claude', 'rules', '*.md'))):
            if os.path.exists(p):
                out.append(('repo', p))
    if a.mem:
        out += [('memory', p) for p in sorted(glob.glob(os.path.join(a.mem, 'feedback-*.md')))]
    if a.agents:
        out += [('agent', os.path.join(a.agents, x + '.md')) for x in TEAM if os.path.exists(os.path.join(a.agents, x + '.md'))]
    if a.skills:
        for ag, sk, _ in read_pieces():
            if sk and os.path.exists(os.path.join(a.skills, sk, 'SKILL.md')):
                out.append(('skill', os.path.join(a.skills, sk, 'SKILL.md')))
    return out


def contradictions(a):
    res = []
    vals = {k: [] for k in KEYS}
    for kind, p in sources(a):
        try:
            txt = open(p, encoding='utf-8').read()
        except (OSError, UnicodeDecodeError):
            continue
        fm = date_memory(txt, p) if kind == 'memory' else ''
        for i, l in enumerate(txt.splitlines(), 1):
            if re.search(r'(?i)lifted|expired|historical|^\s*>', l):
                continue
            for k, rxs in KEYS.items():
                for rx in rxs:
                    for m in re.finditer(rx, l):
                        vals[k].append({'value': int(m.group(1)), 'source': p, 'line': i, 'kind': kind, 'date': fm})
    for k, vs in vals.items():
        distinct = sorted({v['value'] for v in vs})
        if len(distinct) > 1:
            order = sorted(vs, key=lambda v: (PRECEDENCE[v['kind']], '' if not v['date'] else ''.join(reversed([v['date']]))), reverse=False)
            mems = sorted([v for v in vs if v['kind'] == 'memory'], key=lambda v: v['date'], reverse=True)
            wins = mems[0] if mems else order[0]
            res.append({'key': k, 'values': distinct,
                        'sources': [{'value': v['value'], 'source': v['source'], 'line': v['line']} for v in vs][:12],
                        'proposal': 'unify on %d (precedence project owner→repo→skill: %s:%d); NOT auto-corrected' % (wins['value'], wins['source'], wins['line'])})
    return res


def handoffs(a):
    res = []
    if not a.agents:
        return res
    txts = {}
    for x in TEAM:
        p = os.path.join(a.agents, x + '.md')
        if os.path.exists(p):
            txts[x] = open(p, encoding='utf-8').read()
    for x, t in txts.items():
        for dst in sorted(set(HANDOFF.findall(t))):
            if dst == x or dst not in TEAM:
                continue
            if dst not in txts:
                res.append({'de': x, 'a': dst, 'reason': 'destination has no agent file'})
            elif x not in txts[dst]:
                res.append({'de': x, 'a': dst, 'reason': '%s hands work to %s and %s does not mention receiving it from %s' % (x, dst, dst, x)})
    if a.skills:
        p = os.path.join(a.skills, 'directing-the-game-studio', 'SKILL.md')
        if os.path.exists(p):
            txt = open(p, encoding='utf-8').read()
            existing = {os.path.basename(f)[:-3] for f in glob.glob(os.path.join(a.agents, '*.md'))} | \
                         {os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(a.skills, '*', 'SKILL.md'))}
            for tok in sorted(set(re.findall(r'`([a-z][a-z0-9]*(?:-[a-z0-9]+)+)`', txt))):
                seems = tok.startswith(PREFIXES_SKILL) or tok.endswith(SUFFIXES_AGENT)
                if seems and tok not in existing:
                    res.append({'de': 'directing-the-game-studio', 'a': tok, 'reason': 'the routing names an agent or skill that does not exist'})
    return res


def gaps(a, rows):
    res = []
    gp = [f for f in rows if f['agent'] == '_general-purpose']
    if gp and int(num(gp[0].get('assignments'), 0)):
        res.append({'kind': 'general-purpose', 'n': int(num(gp[0]['assignments'], 0)), 'with_row': patterns(gp[0]).get('with-row', 0),
                    'samples': gp[0].get('samples', ''), 'reason': 'work launched without a studio profile (rule: never general-purpose for a row)'})
    if a.repo:
        table = ownership_table(a.repo)
        if a.agents:
            for d in sorted({d for _, d in table}):
                if not os.path.exists(os.path.join(a.agents, d + '.md')):
                    res.append({'kind': 'owner-nonexistent', 'owner': d, 'reason': 'the ownership table names an agent with no file'})
        if a.git_since:
            try:
                out = subprocess.run(['git', '-C', a.repo, 'log', '--since=' + a.git_since, '--name-only', '--pretty=format:'],
                                     capture_output=True, text=True, timeout=60).stdout
                unowned = sorted({r for r in out.split('\n') if r.strip() and not owner_of_path(r, table)
                              and not any(r.startswith(e) for e in EXTRA_OWNERS)})
                if unowned:
                    folders = {}
                    for r in unowned:
                        k = os.path.dirname(r) or r
                        folders[k] = folders.get(k, 0) + 1
                    top = sorted(folders.items(), key=lambda kv: -kv[1])[:10]
                    res.append({'kind': 'path-without-owner', 'n': len(unowned), 'by_folder': ['%s:%d' % kv for kv in top],
                                'reason': 'paths touched in the window that are not in the ownership table'})
            except Exception as e:
                res.append({'kind': 'git-unavailable', 'reason': type(e).__name__})
    return res


def state_live(a):
    if not a.live:
        return {}
    try:
        return json.load(open(os.path.join(a.live, 'state.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def lint(a):
    res = []
    pz = read_pieces()
    for ag, sk, vec in pz:
        if ag and a.agents and not os.path.exists(os.path.join(a.agents, ag + '.md')):
            res.append('pieces.tsv: agent without file %s' % ag)
        if sk and a.skills and not os.path.exists(os.path.join(a.skills, sk, 'SKILL.md')):
            res.append('pieces.tsv: skill without SKILL.md %s' % sk)
    if a.workflow and os.path.exists(a.workflow):
        js = open(a.workflow, encoding='utf-8').read()
        m = re.search(r'const PIECES = (\[[\s\S]*?\n\])', js)
        if not m:
            res.append('workflow: cannot find the PIECES constant')
        else:
            wf = re.findall(r"(?m)^\s*\[\s*'([a-z0-9-]+|-)'\s*,\s*(?:'([a-z0-9-]+)'|null)", m.group(1))
            wfset = {(x if x != '-' else None, y or None) for x, y in wf}
            tsvset = {(x, y) for x, y, _ in pz}
            if wfset != tsvset:
                res.append('workflow PIECES ≠ pieces.tsv: %s' % sorted(map(str, wfset ^ tsvset))[:6])
    return res


def cooled(v, ref):
    """Same as live.py status: still cooling down until 48 h pass AND the improvement cycles are used up."""
    return bool((v.get('until') and v['until'] > ref) or int(v.get('cycles_remaining') or 0) > 0)


def detect(a):
    rows = read_tsv(a.tsv)
    prev = {f['agent']: f for f in read_tsv(a.tsv_prev)}
    est = state_live(a)
    pz = {ag: sk for ag, sk, _ in read_pieces() if ag}
    ref = a.date or __import__('datetime').datetime.now().strftime('%Y-%m-%dT%H:%M')
    cool_set = {k for k, v in (est.get('cooldown') or {}).items() if cooled(v, ref)}
    bajadas = set()
    for ag, h in (est.get('bank') or {}).items():
        if len(h) >= 2 and h[-1]['note'] < h[-2]['note']:
            if len(h) >= 3 and h[-2]['note'] < h[-3]['note']:
                bajadas.add(ag)
    eqs = sorted(num(f.get('eq_by_assignment'), 0) for f in rows if f['agent'] in TEAM and num(f.get('eq_by_assignment')))
    p75 = eqs[int(0.75 * (len(eqs) - 1))] if eqs else None
    emp, rep, prio, rb = [], [], [], []
    lost = {f['agent']: int(num(f.get('lost_reports'), 0)) for f in rows if int(num(f.get('lost_reports'), 0))}
    for f in rows:
        ag = f['agent']
        if ag not in TEAM:
            continue
        appr, rec = int(num(f.get('qa_approve'), 0)), int(num(f.get('qa_rejects'), 0))
        n = appr + rec
        t, tp = num(f.get('rate_rejection')), num(f.get('rate_rejection_prev'))
        am, amp = num(f.get('audit_media')), num(f.get('audit_media_prev'))
        nb, nbp = num(f.get('note_bank')), num(f.get('note_bank_prev'))
        reasons = []
        if n >= 3 and t is not None and tp is not None and t - tp >= 0.2:
            reasons.append('rejection %.2f→%.2f' % (tp, t))
        if am is not None and amp is not None and amp - am >= 1.5:
            reasons.append('audit %.1f→%.1f' % (amp, am))
        if nb is not None and nbp is not None and nbp - nb >= 1:
            reasons.append('bank %.1f→%.1f' % (nbp, nb))
        if ag in bajadas:
            reasons.append('bank: two consecutive drops')
        if reasons:
            emp.append({'agent': ag, 'reasons': reasons})
        pats = patterns(f)
        pp = patterns(prev.get(ag, {}))
        reps = []
        for c, k in pats.items():
            if c in NO_PATTERN:
                continue   # no-report already counts in lost_reports: not added twice
            if k >= 2 or pp.get(c, 0) >= 1:
                reps.append(c)
                rep.append({'agent': ag, 'category': c, 'n': k, 'two_windows': pp.get(c, 0) >= 1})
        ca, cm = int(num(f.get('corrections_high'), 0)), int(num(f.get('corrections_media'), 0))
        lost_n = int(num(f.get('lost_reports'), 0))
        asg = int(num(f.get('assignments'), 0))
        p_rjd = WEIGHT_REJECTION * rec / (n + FLOOR_N)
        p_pat = sum(WEIGHT_PATTERN * min(1.0, pats.get(c, 0) / max(asg, 1) / FULL_RATE_PATTERN) for c in reps)
        points = p_rjd + 2 * max(0, 7 - am if am is not None else 0) + LOST_WEIGHT * lost_n + 4 * ca + 2 * cm + p_pat
        epe = num(f.get('eq_by_assignment'))
        if p75 and epe and epe > p75:
            points += 1
        if ag in bajadas:
            points += 3
        mot = []
        if rec: mot.append('%d/%d QA rejection(s) → %.1f' % (rec, n, p_rjd))
        if am is not None and am < 7: mot.append('audit %.1f' % am)
        if lost_n: mot.append('%d lost report(s): charged to the harness, 0 points' % lost_n)
        if ca or cm: mot.append('project owner corrections %d high/%d medium' % (ca, cm))
        if reps: mot.append('patterns per assignment (%d): %s → %.1f' % (asg, ','.join('%s:%d' % (c, pats.get(c, 0)) for c in reps), p_pat))
        if ag in bajadas: mot.append('bank drops twice')
        regression = bool(reasons)
        # Mandatory QUALITY signal (judge failure: pc-ui-designer came 2nd only because of lost reports, which
        # belong to the harness): QA rejection, audit < 7, project owner correction or two bank drops.
        quality = rec > 0 or (am is not None and am < 7) or ca + cm > 0 or ag in bajadas
        candidate = quality and (asg >= 2 or ca + cm > 0 or ag in bajadas) and points > 0
        if not quality and points > 0:
            mot.append('no quality signal: not a candidate')
        if ag in cool_set and not (regression or ca):
            candidate = False
            mot.append('cooling down')
        if candidate:
            prio.append({'piece': ag, 'skill': pz.get(ag), 'points': round(points, 1), 'reasons': mot,
                         'samples': f.get('samples', '')})
    prio.sort(key=lambda x: -x['points'])
    # Proposed rollback: pieces installed in the last 2 cycles that get worse or receive a project owner correction.
    # Rollback evidence: the watch board (from installation until now, against an equal period before)
    # if provided; otherwise the cycle window, which with a 6 h cron almost never gathers 3 evaluations.
    tv = getattr(a, 'tsv_watch', None)
    fd = {f['agent']: f for f in (read_tsv(tv) if tv else rows)}
    cn = int(est.get('cycle_n') or 0)
    for ins in (est.get('installations') or []):
        if ins.get('state') != 'installed':
            continue
        # Watch by TIME, not by cycles: every light cycle (cron every 6 h) raises cycle_n and with "2 cycles" the watch
        # was used up in 12 h, before gathering >= 3 evaluations. Window: WATCH_DAYS after installing (cycle date).
        fi = str(ins.get('cycle') or '')
        if re.match(r'\d{4}-\d{2}-\d{2}', fi):
            import datetime as _dt
            try:
                dd = (_dt.datetime.fromisoformat(ref[:16]) - _dt.datetime.fromisoformat(fi[:16] if 'T' in fi else fi[:10] + 'T00:00')).total_seconds() / 86400
            except ValueError:
                dd = -1
            if not (0 < dd <= WATCH_DAYS):
                continue
        elif ins.get('cycle_n') is None or not (1 <= cn - int(ins['cycle_n']) <= 2):
            continue   # old record without a date: the 2 windows (cycles) after installing
        f = fd.get(ins.get('piece'))
        if not f:
            continue
        t, tp = num(f.get('rate_rejection')), num(f.get('rate_rejection_prev'))
        n = int(num(f.get('qa_approve'), 0)) + int(num(f.get('qa_rejects'), 0))
        ca = int(num(f.get('corrections_high'), 0))
        raises = t is not None and tp is not None and t - tp >= 0.2
        cm_ = int(num(f.get('corrections_media'), 0))
        if ca or cm_ or (raises and n >= 2):
            # High (applied automatically) ONLY with a rejection rise measured on >= 3 evaluations. A project owner correction
            # attributed by text is a proposal (medium): the attribution can fail (compaction summaries).
            rb.append({'id': ins['id'], 'piece': ins['piece'], 'confidence': 'high' if (raises and n >= 3) else 'media',
                       'reason': ('project owner correction attributed (check the quote)' if ca or cm_ else '') + (' rejection %.2f→%.2f' % (tp, t) if raises else '')})
    tp_ = sum(lost.values())
    harness = {'lost_reports': tp_, 'by_agent': lost,
             'proposal': ('%d lost report(s) in the window (%s): failure of the harness or of the lost-report mod, not of the '
                           'agent; check the mod and the SubagentHandback forwarding (does not score in the priority)'
                           % (tp_, ', '.join('%s %d' % kv for kv in sorted(lost.items(), key=lambda x: -x[1])))) if tp_ else ''}
    return {'worsen': emp, 'patterns_repeated': rep, 'gaps_role': gaps(a, rows), 'broken_handoffs': handoffs(a),
            'contradictions': contradictions(a), 'rollback': rb, 'priority': prio, 'lint': lint(a), 'harness': harness}


# ---------------------------------------------------------------- self-test
def selfcheck():
    tmp = tempfile.mkdtemp(prefix='detect-st-')
    failures = []

    def chk(n, x, y):
        if x != y:
            failures.append('%s: %r != %r' % (n, x, y))
    try:
        ag, sk, repo, mem, live = (os.path.join(tmp, x) for x in ('agents', 'skills', 'repo', 'mem', 'live'))
        for d in (ag, sk, repo, mem, live, os.path.join(repo, '.claude', 'rules')):
            os.makedirs(d, exist_ok=True)
        for x in TEAM:
            open(os.path.join(ag, x + '.md'), 'w').write('---\nname: %s\n---\nAgent.\n' % x)
        open(os.path.join(ag, 'pc-ui-designer.md'), 'w').write('---\nname: pc-ui-designer\n---\nIf a sound is missing: REQUEST to game-sound-designer.\n')
        open(os.path.join(ag, 'godot-engineer.md'), 'w').write('Asks for the numbers: REQUEST to incremental-designer.\n')
        open(os.path.join(ag, 'incremental-designer.md'), 'w').write('Receives requests from godot-engineer.\n')
        for _, s, _ in read_pieces():
            if s:
                os.makedirs(os.path.join(sk, s), exist_ok=True)
                open(os.path.join(sk, s, 'SKILL.md'), 'w').write('---\nname: %s\ndescription: Use when x\n---\n' % s)
        open(os.path.join(sk, 'directing-the-game-studio', 'SKILL.md'), 'w').write('Routes to `godot-engineer`, `ghost-engineer` and `testing-godot-games`; uses `max_godot_agents`.\n')
        open(os.path.join(repo, 'CLAUDE.md'), 'w').write('| Paths | Owner |\n|---|---|\n| `core/` | `godot-engineer` |\n| `ui/` | `pc-ui-designer` |\n| `zzz/` | `ghost-agent` |\n'
                                                       '- Godot agents at once <= `max_godot_agents` from `project.yaml` (4); Report <= 10 lines.\n')
        open(os.path.join(repo, 'project.yaml'), 'w').write('max_godot_agents: 4\n')
        open(os.path.join(mem, 'feedback-max-agents.md'), 'w').write('---\ndescription: "the project owner: max 2 agents with Godot"\n---\n')
        open(os.path.join(mem, 'feedback-other.md'), 'w').write('LIFTED: max 1 agents with Godot\n')
        hdr = '\t'.join(['agent', 'assignments', 'qa_approve', 'qa_rejects', 'rate_rejection', 'rate_rejection_prev', 'audit_media', 'audit_media_prev',
                         'note_bank', 'note_bank_prev', 'lost_reports', 'corrections_high', 'corrections_media', 'eq_by_assignment', 'patterns_top', 'samples'])
        rows = ['godot-engineer\t10\t2\t4\t0.67\t0.2\t6.0\t8.0\t\t\t3\t1\t0\t900000\tno-queue:3,real-home:1\ta1',
                 'game-sound-designer\t3\t1\t1\t0.5\t0.5\t7.5\t7.5\t\t\t0\t0\t0\t100000\t\ta2',
                 'godot-playtest-qa\t1\t0\t0\t\t\t\t\t\t\t0\t0\t0\t\t\t',
                 'game-feel-artisan\t5\t0\t2\t1.0\t\t\t\t\t\t0\t0\t0\t200000\tfalse-green:2\ta3',
                 'fun-reviewer\t3\t0\t1\t\t\t\t\t\t\t0\t0\t0\t\t\t',
                 'streamer-judge\t3\t0\t1\t\t\t\t\t\t\t0\t0\t0\t\t\t',
                 'pc-ui-designer\t9\t5\t0\t0.0\t\t8.75\t\t\t\t6\t0\t0\t\tno-report:6\ta4',
                 'godot-3d-animator\t3\t2\t0\t0.0\t0.0\t\t\t\t\t0\t1\t0\t\t\ta5',
                 'technical-director\t100\t40\t10\t0.2\t0.2\t7.5\t7.5\t\t\t0\t0\t0\t100000\tno-queue:5\ta6',
                 '_general-purpose\t2\t0\t0\t\t\t\t\t\t\t0\t0\t0\t\twith-row:1\ta9',
                 '_unattributed\t0\t0\t0\t\t\t\t\t\t\t7\t0\t0\t\tno-report:7\t']
        open(os.path.join(tmp, 'c.tsv'), 'w').write('# x\n' + hdr + '\n' + '\n'.join(rows) + '\n')
        open(os.path.join(tmp, 'p.tsv'), 'w').write('# x\n' + hdr + '\ngame-sound-designer\t3\t1\t1\t0.5\t0.5\t7.5\t7.5\t\t\t0\t0\t0\t\twaste:1\t\n')
        json.dump({'cooldown': {'game-feel-artisan': {'until': '2099-01-01T00:00'},
                                    'fun-reviewer': {'until': '2025-11-01T00:00', 'cycles_remaining': 0},
                                    'streamer-judge': {'until': '2025-11-01T00:00', 'cycles_remaining': 1}},
                   'cycle_n': 4,
                   'installations': [{'id': 'c1__godot-engineer', 'piece': 'godot-engineer', 'state': 'installed', 'cycle_n': 3},
                                     {'id': 'c0__godot-engineer', 'piece': 'godot-engineer', 'state': 'installed', 'cycle_n': 0},
                                     {'id': 'c1__godot-3d-animator', 'piece': 'godot-3d-animator', 'state': 'installed', 'cycle_n': 3},
                                     # with a date: time rules (7 days), not cycle_n (light cycles raise it every 6 h)
                                     {'id': 'c9__godot-engineer', 'piece': 'godot-engineer', 'state': 'installed', 'cycle_n': 0, 'cycle': '2025-11-30T10:00'},
                                     {'id': 'c8__godot-engineer', 'piece': 'godot-engineer', 'state': 'installed', 'cycle_n': 3, 'cycle': '2025-11-20T10:00'}],
                   'bank': {'game-sound-designer': [{'note': 8}, {'note': 7}, {'note': 6}]}}, open(os.path.join(live, 'state.json'), 'w'))
        wf = os.path.join(tmp, 'w.js')
        open(wf, 'w').write("const PIECES = [\n  ['game-producer', 'directing-the-game-studio'],\n]\n")
        ns = argparse.Namespace(tsv=os.path.join(tmp, 'c.tsv'), tsv_prev=os.path.join(tmp, 'p.tsv'), agents=ag, skills=sk, repo=repo, mem=mem,
                                globalmd=None, live=live, git_since=None, workflow=wf, date='2025-12-02T20:00')
        r = detect(ns)
        P = {p['piece']: p for p in r['priority']}
        chk('engineer first', r['priority'][0]['piece'], 'godot-engineer')
        # 4/6 rejections → 20·4/(6+4) = 8; audit 6 → 2; lost 0; high correction 4; no-queue 3/10 asg → 3; eq > p75 → 1
        chk('engineer points (normalized, lost weighs 0)', P['godot-engineer']['points'], round(8 + 2 + 0 + 4 + 3 + 1, 1))
        chk('volume gives no priority: technical-director (100 assignments, 10/50 rejections) below', P.get('technical-director', {}).get('points', 0) < P['godot-engineer']['points'], True)
        chk('technical-director: pattern diluted by volume (5/100 → 1.5)', any('→ 1.5' in m for m in P.get('technical-director', {}).get('reasons', [])), True)
        chk('lost reports to the harness (includes _unattributed)', (r['harness']['lost_reports'], r['harness']['by_agent'].get('_unattributed')), (16, 7))
        chk('only lost reports (no quality) is not a candidate', 'pc-ui-designer' in P, False)
        chk('no-report is not a repeated pattern', any(x['category'] == 'no-report' for x in r['patterns_repeated']), False)
        chk('engineer skill', P['godot-engineer']['skill'], 'optimizing-godot-3d')
        chk('qa with 1 assignment and no signals is not a candidate', 'godot-playtest-qa' in P, False)
        chk('artisan cooling down without a serious regression is out', 'game-feel-artisan' in P, False)
        chk('sound designer from two bank drops', 'game-sound-designer' in P, True)
        chk('engineer gets worse', sorted(e['agent'] for e in r['worsen']), ['game-sound-designer', 'godot-engineer'])
        chk('pattern two windows', any(x['agent'] == 'game-sound-designer' for x in r['patterns_repeated']), False)
        chk('repeated pattern', any(x['agent'] == 'godot-engineer' and x['category'] == 'no-queue' for x in r['patterns_repeated']), True)
        tr = {(t['de'], t['a']) for t in r['broken_handoffs']}
        chk('broken handoff ui→sound', ('pc-ui-designer', 'game-sound-designer') in tr, True)
        chk('correct handoff does not show', ('godot-engineer', 'incremental-designer') in tr, False)
        chk('nonexistent routing', ('directing-the-game-studio', 'ghost-engineer') in tr, True)
        chk('existing routing does not show', ('directing-the-game-studio', 'testing-godot-games') in tr, False)
        C = {c['key']: c for c in r['contradictions']}
        chk('contradiction 4 vs 2 (the LIFTED one does not count)', C.get('max_godot_agents', {}).get('values'), [2, 4])
        chk('proposal follows the project owner memory', 'unify on 2' in C['max_godot_agents']['proposal'], True)
        chk('no false report contradiction', 'cap_report_lines' in C, False)
        H = {h['kind'] for h in r['gaps_role']}
        chk('gaps', H >= {'general-purpose', 'owner-nonexistent'}, True)
        chk('rollback: high from measured rejection; correction alone = medium; 7-day watch by date', sorted((x['id'], x['confidence']) for x in r['rollback']),
            [('c1__godot-3d-animator', 'media'), ('c1__godot-engineer', 'high'), ('c9__godot-engineer', 'high')])
        chk('expired cooldown (48 h and cycles) returns to the queue', 'fun-reviewer' in P, True)
        open(os.path.join(tmp, 'v.tsv'), 'w').write('# v\n' + hdr + '\ngodot-3d-animator\t9\t2\t3\t0.6\t0.2\t\t\t\t\t0\t0\t0\t\t\t\n')
        ns.tsv_watch = os.path.join(tmp, 'v.tsv')
        rv = sorted((x['id'], x['confidence']) for x in detect(ns)['rollback'])
        chk('rollback with the watch board (since installation): its evidence rules', rv, [('c1__godot-3d-animator', 'high')])
        ns.tsv_watch = None
        chk('cooldown with pending cycles stays out', 'streamer-judge' in P, False)
        chk('lint detects an out-of-sync workflow', any('PIECES' in x for x in r['lint']), True)
    except Exception:
        import traceback
        failures.append(traceback.format_exc(limit=4))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in failures:
        print('FAIL', f)
    print('SELF-TEST detect: %s (%d failures)' % ('OK' if not failures else 'FAIL', len(failures)))
    return 0 if not failures else 1


def main():
    if '--self-test' in sys.argv:
        return selfcheck()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    H = os.path.expanduser
    ap.add_argument('--tsv', required=True); ap.add_argument('--tsv-prev')
    ap.add_argument('--tsv-watch', help='board since the oldest installation under watch (rollback evidence)', dest='tsv_watch')
    ap.add_argument('--agents', default=H('~/.claude/agents'), dest='agents'); ap.add_argument('--skills', default=H('~/.claude/skills'))
    ap.add_argument('--repo'); ap.add_argument('--mem'); ap.add_argument('--global', dest='globalmd', default=H('~/.claude/CLAUDE.md'))
    ap.add_argument('--live', default=H('~/.claude/studio-live')); ap.add_argument('--git-since', dest='git_since')
    ap.add_argument('--workflow'); ap.add_argument('--date', help='YYYY-MM-DDTHH:MM of the cycle (cooldowns); default now', dest='date')
    a = ap.parse_args()
    print(json.dumps(detect(a), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
