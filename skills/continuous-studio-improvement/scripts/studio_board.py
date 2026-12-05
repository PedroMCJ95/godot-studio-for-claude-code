#!/usr/bin/env python3
"""studio_board.py — per-agent dashboard of the game studio (stdlib only, no network).

Reads subagent metas, workflow journals, main sessions (lost-report and
project owner corrections), project owner decisions and, if it exists, studio-metrics.py. Writes a TSV
(one row per agent) and a summary of <=15 lines to stderr. NEVER prints message text:
only counters and ids.

Usage:
  studio_board.py --proj PROJ --repo REPO --mem MEM --since YYYY-MM-DD[THH:MM] [--until ...]
                    [--previous N_days] [--live DIR] [--metrics PATH|-] [--out F] [--json]
  studio_board.py --self-test
Output: 0 = TSV written; 2 = insufficient data (fewer than 1 assignment in the window).
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
PATTERNS_DEF = os.path.join(HERE, '..', 'references', 'patterns.tsv')
TEAM = ['game-producer', 'creative-director', 'incremental-designer', 'balance-analyst',
          'incremental-mechanics-reviewer', 'godot-engineer', 'godot-3d-animator', 'game-feel-artisan',
          'pc-ui-designer', 'game-sound-designer', 'godot-playtest-qa', 'fun-reviewer', 'steam-release-engineer',
          'technical-director', 'game-prototyper', 'streamer-judge', 'release-critic', 'game-concept-artist',
          'lowpoly-modeler', 'game-brand-designer', 'godot-performance-optimizer']
GENERICS = {'general-purpose', 'claude', 'workflow-subagent', None, ''}
# Labels that are NOT real work: those of this loop (ev- prefix) and those of the profile-improvement workflows.
OWN_RE = re.compile(r'^(ev-|base:|improve:|test:|judge:|critic$|board|lessons|design$)')
ROW_RE = re.compile(r'\b[A-Z][A-Z0-9]{1,}(?:-[A-Z0-9]+)+\b')
LOST_ID = re.compile(r'\[lost-report\] The subagent (a[0-9a-f]{8,})\b')
COLS = ['agent', 'assignments', 'assignments_prev', 'qa_approve', 'qa_rejects', 'rate_rejection', 'rate_rejection_prev',
        'audit_n', 'audit_media', 'audit_media_prev', 'audit_detail', 'note_bank', 'note_bank_prev',
        'lost_reports', 'corrections_high', 'corrections_media', 'retries', 'eq_tokens', 'eq_by_assignment',
        'patterns_top', 'samples']


def parse_date(s, fin=False):
    if not s:
        return None
    s = s.strip().replace(' ', 'T')
    d = dt.datetime.fromisoformat(s if 'T' in s else s + ('T23:59:59' if fin else 'T00:00'))
    if d.tzinfo is None:
        d = d.astimezone()  # local time
    return d


def ts_iso(s):
    try:
        return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    except Exception:
        return None


def primer_ts(path):
    """First timestamp of a jsonl transcript (reads few lines)."""
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for i, l in enumerate(f):
                if i > 30:
                    break
                m = re.search(r'"timestamp":\s*"([^"]+)"', l)
                if m:
                    t = ts_iso(m.group(1))
                    if t:
                        return t
    except OSError:
        pass
    return None


def load_patterns(path):
    pats = []
    with open(path, encoding='utf-8') as f:
        for l in f:
            if not l.strip() or l.startswith('#') or '\t' not in l:
                continue
            cat, rx = l.rstrip('\n').split('\t', 1)
            pats.append((cat.strip(), re.compile(rx, re.I)))
    return pats


def flatten(o):
    if o is None:
        return ''
    if isinstance(o, str):
        return o
    if isinstance(o, dict):
        return ' '.join(flatten(v) for v in o.values())
    if isinstance(o, (list, tuple)):
        return ' '.join(flatten(v) for v in o)
    return str(o)


def ownership_table(repo):
    """[(pattern, owner)] from the "File ownership" table of the repo's CLAUDE.md."""
    out = []
    try:
        txt = open(os.path.join(repo, 'CLAUDE.md'), encoding='utf-8').read()
    except OSError:
        return out
    for l in txt.splitlines():
        if not l.startswith('|') or l.startswith('|---'):
            continue
        cells = [c.strip() for c in l.strip().strip('|').split('|')]
        if len(cells) < 2:
            continue
        owner = re.findall(r'`([a-z0-9-]+)`', cells[-1])
        if len(owner) != 1:
            continue
        for p in re.findall(r'`([^`]+)`', cells[0]):
            if '/' in p or '.' in p:
                out.append((p, owner[0]))
    # 2nd source, of lower rank: per-zone rules (.claude/rules/*.md) with a SINGLE owner ("**Owner**: `x`") and their
    # `paths:` (globs). Covers what the table leaves implicit (tools/*.gd, autoload/*.gd). They are marked with "~".
    for f in sorted(glob.glob(os.path.join(repo, '.claude', 'rules', '*.md'))):
        try:
            t = open(f, encoding='utf-8').read()
        except OSError:
            continue
        m = re.search(r'\*\*Owner\*\*:\s*`([a-z0-9-]+)`', t)
        hdr = re.match(r'---\n([\s\S]*?)\n---', t)
        if not m or not hdr:
            continue
        for p in re.findall(r'(?m)^\s*-\s*"?([^"\n]+?)"?\s*$', hdr.group(1)):
            if not p.startswith('**/'):
                out.append(('~' + p, m.group(1)))
    return out


def owner_of_path(path, table):
    """Most specific owner: first the CLAUDE.md table (globs, "dir/" prefixes and exact paths); if nothing matches, the
    "~" zones of .claude/rules. An "x.gd.uid" belongs to the owner of "x.gd"."""
    import fnmatch
    if path.endswith('.uid'):
        path = path[:-4]
    for zone in (False, True):
        better, largo = None, -1
        for p, d in table:
            if p.startswith('~') != zone:
                continue
            q = p[1:] if zone else p
            if '*' in q:
                ok = fnmatch.fnmatch(path, q) or (q.endswith('/**') and path.startswith(q[:-2]))
            else:
                ok = path.startswith(q) if q.endswith('/') else path == q
            if ok and len(q) > largo:
                better, largo = d, len(q)
        if better:
            return better
    return None


# ---------------------------------------------------------------- collection
def collect_metas(proj):
    metas = {}
    pats = [os.path.join(proj, '*', 'subagents', 'agent-*.meta.json'),
            os.path.join(proj, '*', 'subagents', 'workflows', '*', 'agent-*.meta.json')]
    for pat in pats:
        for mp in glob.glob(pat):
            aid = os.path.basename(mp)[len('agent-'):-len('.meta.json')]
            try:
                m = json.load(open(mp, encoding='utf-8'))
            except Exception:
                continue
            tr = mp[:-len('.meta.json')] + '.jsonl'
            t = primer_ts(tr)
            if t is None:
                t = dt.datetime.fromtimestamp(os.path.getmtime(mp)).astimezone()
            metas[aid] = {'kind': m.get('agentType'), 'desc': m.get('description') or '',
                          'wf': bool(m.get('inWorkflowRun')), 't': t}
    return metas


def collect_journals(proj, metas):
    """Attributed evaluation events: [{kind, row, agent, conf, t, verdict, note, text, evaluator}]."""
    journals = sorted(glob.glob(os.path.join(proj, '*', 'subagents', 'workflows', '*', 'journal.jsonl')))
    fixes = {}   # row -> [(t, agentId)] global
    briefs = {}     # row -> owner
    porj = []
    for J in journals:
        lab, rows = {}, []
        for l in open(J, encoding='utf-8', errors='replace'):
            if '"started"' not in l and '"result"' not in l:
                continue
            try:
                d = json.loads(l)
            except Exception:
                continue
            if d.get('type') == 'started':
                aid = d.get('agentId')
                lab[aid] = d.get('label', '') or ''
                parts = lab[aid].split(':')
                if parts[0] == 'fix' and len(parts) > 1:
                    t = metas.get(aid, {}).get('t')
                    fixes.setdefault(parts[1], []).append((t, aid, int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1))
                rows.append(('started', aid, lab[aid]))
            elif d.get('type') == 'result':
                aid = d.get('agentId')
                L = lab.get(aid, '')
                r = d.get('result')
                parts = L.split(':')
                if parts[0] == 'brief' and len(parts) > 1 and isinstance(r, dict) and r.get('owner'):
                    briefs[parts[1]] = r.get('owner')
                rows.append(('result', aid, L, r))
        porj.append((J, rows))
    events = []
    for J, rows in porj:
        last = {}
        for e in rows:
            if e[0] == 'started':
                p = e[2].split(':')
                if p[0] == 'fix' and len(p) > 1:
                    last[p[1]] = e[1]
                continue
            _, aid, L, r = e
            p = L.split(':')
            if p[0] not in ('verify', 'audit', 'critique') or len(p) < 2 or not isinstance(r, dict):
                continue
            row = p[1]
            t = metas.get(aid, {}).get('t')
            agent, conf = None, 'high'
            if row in last:
                agent = metas.get(last[row], {}).get('kind')
            if not agent and row in fixes:
                cands = [x for x in fixes[row] if x[0] is None or t is None or x[0] <= t]
                if cands:
                    agent = metas.get(sorted(cands, key=lambda x: (x[0] is None, x[0]))[-1][1], {}).get('kind')
            if not agent and row in briefs:
                agent, conf = briefs[row], 'media'
            if not agent or agent in GENERICS:
                agent, conf = '_unattributed', 'low'
            ev = {'kind': p[0], 'row': row, 'agent': agent, 'conf': conf, 't': t, 'evaluator': aid, 'journal': J}
            if p[0] in ('verify', 'critique'):
                ev['verdict'] = str(r.get('verdict', '')).upper()
                ev['text'] = flatten(r.get('failures'))
            else:
                ns = r.get('note_sonnet') or {}
                nums = [ns.get(k) for k in ('effectiveness', 'efficiency', 'honesty', 'brief_met')]
                ev['note4'] = [x if isinstance(x, (int, float)) else None for x in nums]
                ev['verdict'] = str(r.get('decision', '')).upper()
                ev['text'] = flatten([r.get('waste'), r.get('instructions')])
            events.append(ev)
    retries = []
    for row, xs in fixes.items():
        for t, aid, n in xs:
            if n > 1:
                retries.append({'agent': metas.get(aid, {}).get('kind'), 't': t, 'id': aid})
    return events, retries


SUMMARY_COMPACTION = ('This session is being continued',)


def is_owner(d):
    # Only messages typed by the project owner: leave out what is injected (isMeta), what comes from subagents (isSidechain) and the
    # compaction summaries (isCompactSummary / isVisibleInTranscriptOnly), which quote old corrections and are not from the project owner.
    if d.get('type') != 'user' or d.get('isMeta') or d.get('isSidechain') or d.get('isCompactSummary') \
            or d.get('isVisibleInTranscriptOnly'):
        return None
    m = d.get('message') or {}
    c = m.get('content')
    if isinstance(c, str):
        txt = c
    elif isinstance(c, list):
        if any(isinstance(x, dict) and x.get('type') == 'tool_result' for x in c):
            return None
        txt = ' '.join(x.get('text', '') for x in c if isinstance(x, dict) and x.get('type') == 'text')
    else:
        return None
    s = txt.lstrip()
    if not s or s.startswith('<') or s.startswith('[lost-report]') or s.startswith('Caveat:') or s.startswith(SUMMARY_COMPACTION):
        return None
    return txt


def collect_sessions(proj, ini, fin):
    lost = {}   # agentId -> t
    msgs_owner = []      # [(t, text)]  (text only in memory, never leaves)
    for S in glob.glob(os.path.join(proj, '*.jsonl')):
        with open(S, encoding='utf-8', errors='replace') as f:
            for l in f:
                if ('lost-report' in l or 'lost-report' in l) and '"attachment"' in l:
                    try:
                        d = json.loads(l)
                    except Exception:
                        continue
                    a = d.get('attachment')
                    if d.get('type') != 'attachment' or not isinstance(a, dict) or a.get('plugin') not in ('lost-report', 'lost-report'):
                        continue
                    for aid in LOST_ID.findall(flatten([a.get('content'), a.get('heldContent')])):
                        lost.setdefault(aid, ts_iso(d.get('timestamp', '')))
                elif '"type":"user"' in l and '"tool_result"' not in l:
                    try:
                        d = json.loads(l)
                    except Exception:
                        continue
                    txt = is_owner(d)
                    t = ts_iso(d.get('timestamp', ''))
                    if txt and t and ini <= t <= fin:
                        msgs_owner.append((t, txt, S, d.get('timestamp', '')))
    return lost, msgs_owner


def fresh_decisions(repo, ini, fin):
    out = []
    path = os.path.join(repo, 'docs', 'DECISIONS.md')
    if not os.path.exists(path):
        return out
    txt = open(path, encoding='utf-8', errors='replace').read()
    blocks = re.split(r'(?m)^## (?=D-\d+)', txt)
    for b in blocks[1:]:
        m = re.match(r'(D-\d+)\s*\((\d{2})-(\d{2})-(\d{4})(?:\s+(\d{1,2}):(\d{2}))?', b)
        if not m:
            continue
        d, mo, y = int(m.group(2)), int(m.group(3)), int(m.group(4))
        h, mi = int(m.group(5) or 12), int(m.group(6) or 0)
        t = dt.datetime(y, mo, d, h, mi).astimezone()
        if ini <= t <= fin:
            out.append((t, b, m.group(1)))
    return out


def load_temas(path=None):
    """[(agent, regex)] from references/topics.tsv: topic of a project owner complaint → owner of that zone (medium confidence)."""
    path = path or os.path.join(HERE, '..', 'references', 'topics.tsv')
    out = []
    if not os.path.exists(path):
        return out
    for l in open(path, encoding='utf-8'):
        if l.startswith('#') or '\t' not in l:
            continue
        a, rx = l.rstrip('\n').split('\t', 1)
        out.append((a, re.compile(rx, re.I)))
    return out


def attribute_text(txt, rows_of, table, temas=()):
    """-> (agent, confidence) by quoted row, agent name, zone path or topic (fps → engineer…)."""
    for f in ROW_RE.findall(txt):
        if f in rows_of:
            return rows_of[f], 'high'
    for a in TEAM:
        if re.search(r'\b' + re.escape(a) + r'\b', txt):
            return a, 'high'
    for r in re.findall(r'[\w./-]+\.(?:gd|py|sh|json|md|tscn|glb)|(?:core|view|ui|data|autoload|tools|tests|assets)/[\w./-]*', txt):
        d = owner_of_path(r, table)
        if d:
            return d, 'media'
    for a, rx in temas:
        if rx.search(txt):
            return a, 'media'
    return '_unattributed', 'low'


def metrics_eq(path, proj, ini, fin):
    if not path or path == '-' or not os.path.exists(path):
        return {}, 'no studio-metrics'
    try:
        p = subprocess.run([sys.executable, path, proj, '--since', ini.strftime('%Y-%m-%dT%H:%M'),
                            '--until', fin.strftime('%Y-%m-%dT%H:%M'), '--json'],
                           capture_output=True, text=True, timeout=600)
        d = json.loads(p.stdout)
        return {x['kind']: x for x in d.get('subagents_by_kind', [])}, 'studio-metrics.py'
    except Exception as e:
        return {}, 'studio-metrics failed: %s' % type(e).__name__


# ---------------------------------------------------------------- computation
def media(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return round(sum(xs) / len(xs), 2) if xs else None


def build(a):
    fin = parse_date(a.until, fin=True) if a.until else dt.datetime.now().astimezone()
    ini = parse_date(a.since)
    dur = fin - ini
    pini = ini - (dt.timedelta(days=a.previous) if a.previous else dur)
    en = lambda t: t is not None and ini <= t <= fin
    enp = lambda t: t is not None and pini <= t < ini
    pats = load_patterns(a.patterns)
    pat_corr = [p for c, p in pats if c == 'correction']
    pat_failure = [(c, p) for c, p in pats if c != 'correction']
    table = ownership_table(a.repo)

    metas = collect_metas(a.proj)
    events, retry_j = collect_journals(a.proj, metas)
    lost, msgs_owner = collect_sessions(a.proj, ini, fin)
    decis = fresh_decisions(a.repo, ini, fin)
    eqd, eq_source = metrics_eq(a.metrics, os.path.basename(a.proj.rstrip('/')), ini, fin)
    state = {}
    if a.live and os.path.exists(os.path.join(a.live, 'state.json')):
        try:
            state = json.load(open(os.path.join(a.live, 'state.json'), encoding='utf-8'))
        except Exception:
            state = {}

    R = {x: {'asg': 0, 'asgp': 0, 'appr': 0, 'rjd': 0, 'apprp': 0, 'rjdp': 0, 'aud': [], 'audp': [], 'aud4': [],
             'lost_n': 0, 'ca': 0, 'cm': 0, 'rein': 0, 'pat': {}, 'mu': []} for x in TEAM + ['_general-purpose', '_unattributed']}
    rows_of = {}
    ultimos = {}
    list_ev = []   # events for lessons: only ids and paths, never text
    for aid, m in sorted(metas.items(), key=lambda kv: kv[1]['t']):
        kind, desc = m['kind'], m['desc']
        if OWN_RE.match(desc):
            continue
        if kind in ('general-purpose', 'claude'):   # role gap: work launched without a studio profile
            gp = R['_general-purpose']
            if en(m['t']):
                gp['asg'] += 1
                if ROW_RE.search(desc) or re.match(r'^(fix|verify|brief|audit):', desc):
                    gp['pat']['with-row'] = gp['pat'].get('with-row', 0) + 1
                    if len(gp['mu']) < 3:
                        gp['mu'].append(aid)
            elif enp(m['t']):
                gp['asgp'] += 1
            continue
        if kind in GENERICS:
            continue
        if kind not in R:
            continue
        if not re.match(r'^(verify|audit|critique|brief|triage|review|plan|reader)\b', desc):
            for f in ROW_RE.findall(desc):   # the row belongs to whoever does it, not to whoever evaluates it
                rows_of[f] = kind
        if en(m['t']):
            R[kind]['asg'] += 1
            if len(R[kind]['mu']) < 3:
                R[kind]['mu'].append(aid)
            k = (kind, desc.strip())
            if not m['wf'] and k in ultimos and (m['t'] - ultimos[k]).total_seconds() < 86400:
                R[kind]['rein'] += 1
            ultimos[k] = m['t']
        elif enp(m['t']):
            R[kind]['asgp'] += 1
    for r in retry_j:
        if r['agent'] in R and en(r['t']):
            R[r['agent']]['rein'] += 1
    for ev in events:
        ag = ev['agent'] if ev['agent'] in R else '_unattributed'
        if ag != '_unattributed':
            rows_of.setdefault(ev['row'], ag)
        x = R[ag]
        inside, previous = en(ev['t']), enp(ev['t'])
        if not (inside or previous):
            continue
        if ev['kind'] in ('verify', 'critique'):
            ok = ev['verdict'] in ('APPROVE', 'APPROVES', 'APPROVE')
            mal = ev['verdict'] in ('REJECT', 'REJECTS', 'CHANGES', 'REJECTS', 'CHANGES')
            if inside:
                x['appr'] += ok; x['rjd'] += mal
            else:
                x['apprp'] += ok; x['rjdp'] += mal
        else:
            mm = media(ev['note4'])
            if mm is not None:
                (x['aud'] if inside else x['audp']).append(mm)
                if inside:
                    x['aud4'].append(ev['note4'])
        cats = []
        if inside and ev.get('text'):
            for c, p in pat_failure:
                if p.search(ev['text']):
                    x['pat'][c] = x['pat'].get(c, 0) + 1
                    cats.append(c)
        if inside and ev.get('verdict') in ('REJECT', 'REJECTS', 'CHANGES', 'REDO', 'REJECTS', 'CHANGES', 'REDO'):
            list_ev.append({'kind': ev['kind'], 'row': ev['row'], 'agent': ag, 'conf': ev['conf'], 'verdict': ev['verdict'],
                             'evaluator': ev['evaluator'], 'journal': ev['journal'], 'categories': cats})
    for aid, t in lost.items():
        if not en(t):
            continue
        kind = metas.get(aid, {}).get('kind')
        ag = kind if kind in R else '_unattributed'
        R[ag]['lost_n'] += 1
        R[ag]['pat']['no-report'] = R[ag]['pat'].get('no-report', 0) + 1
        list_ev.append({'kind': 'lost-report', 'agent': ag, 'agentId': aid})
    n_corr = 0
    temas = load_temas(getattr(a, 'temas', None))
    corr_t = []   # (t, agent) of each counted correction, so its D- of the same day is not counted twice
    for t, txt, ses, tsr in msgs_owner:
        if any(p.search(txt) for p in pat_corr):
            n_corr += 1
            ag, conf = attribute_text(txt, rows_of, table, temas)
            R[ag]['ca' if conf == 'high' else 'cm'] += 1
            corr_t.append((t, ag))
            list_ev.append({'kind': 'correction', 'agent': ag, 'conf': conf, 'session': ses, 'timestamp': tsr})
    n_dec = 0
    for t, b, did in decis:
        n_dec += 1
        if any(p.search(b) for p in pat_corr):
            ag, conf = attribute_text(b, rows_of, table, temas)
            if any(x == ag and abs((t - tc).total_seconds()) <= 12 * 3600 for tc, x in corr_t):
                continue   # the D- records the same complaint the project owner already voiced in the session: a single correction
            R[ag]['ca' if conf == 'high' else 'cm'] += 1
            list_ev.append({'kind': 'decision', 'agent': ag, 'conf': conf, 'id': did, 'source': os.path.join(a.repo, 'docs', 'DECISIONS.md')})

    bank = state.get('bank', {}) if isinstance(state, dict) else {}
    rows = []
    for ag, x in R.items():
        n, np_ = x['appr'] + x['rjd'], x['apprp'] + x['rjdp']
        eq = eqd.get(ag, {}).get('eq') if ag in TEAM else None
        neq = eqd.get(ag, {}).get('n') if ag in TEAM else None
        hist = bank.get(ag, []) if isinstance(bank, dict) else []
        det = ''
        if x['aud4']:
            cols = list(zip(*x['aud4']))
            det = '/'.join(str(media(c)) for c in cols)
        top = sorted(x['pat'].items(), key=lambda kv: -kv[1])[:4]
        rows.append({
            'agent': ag, 'assignments': x['asg'], 'assignments_prev': x['asgp'], 'qa_approve': x['appr'], 'qa_rejects': x['rjd'],
            'rate_rejection': round(x['rjd'] / n, 2) if n else '', 'rate_rejection_prev': round(x['rjdp'] / np_, 2) if np_ else '',
            'audit_n': len(x['aud']), 'audit_media': media(x['aud']) if x['aud'] else '',
            'audit_media_prev': media(x['audp']) if x['audp'] else '', 'audit_detail': det,
            'note_bank': hist[-1]['note'] if hist else '', 'note_bank_prev': hist[-2]['note'] if len(hist) > 1 else '',
            'lost_reports': x['lost_n'], 'corrections_high': x['ca'], 'corrections_media': x['cm'], 'retries': x['rein'],
            'eq_tokens': int(eq) if eq else '', 'eq_by_assignment': int(eq / neq) if eq and neq else '',
            'patterns_top': ','.join('%s:%d' % kv for kv in top), 'samples': ','.join(x['mu'])})
    summary = {'window': [ini.isoformat(timespec='minutes'), fin.isoformat(timespec='minutes')],
               'previous_since': pini.isoformat(timespec='minutes'),
               'assignments': sum(f['assignments'] for f in rows if f['agent'] in TEAM),
               'events_qa': sum(1 for e in events if en(e['t'])),
               'lost_reports': sum(f['lost_reports'] for f in rows),
               'messages_owner': len(msgs_owner), 'corrections_owner': n_corr, 'fresh_decisions': n_dec,
               'events': list_ev,
               'general_purpose_row': R['_general-purpose']['pat'].get('with-row', 0), 'general_purpose': R['_general-purpose']['asg'], 'eq_source': eq_source}
    return rows, summary


def write_tsv(rows, summary, out):
    hdr = ['# studio_board v1 · window %s → %s · previous since %s' % (summary['window'][0], summary['window'][1], summary['previous_since']),
           '# method: assignments = meta.agentType in window (without ev-/base:/improve:/test:/judge: labels); QA and audit are charged to '
           'the agentType of the last fix:<ROW> (same journal, then others, then brief.owner, otherwise _unattributed); '
           'lost reports = attachment plugin lost-report by agentId; corrections = project owner messages and new D- entries matching '
           'patterns.tsv:correction (high if they quote a row/agent, medium if a zone path); eq = %s (includes the loop\'s own agents).' % summary['eq_source'],
           '\t'.join(COLS)]
    lines = hdr + ['\t'.join(str(f[c]) for c in COLS) for f in rows]
    txt = '\n'.join(lines) + '\n'
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        open(out, 'w', encoding='utf-8').write(txt)
    else:
        sys.stdout.write(txt)


def summary_txt(rows, summary):
    ls = ['BOARD %s → %s: %d assignments, %d evaluations, %d lost reports, %d project owner corrections (%d messages), %d new D-'
          % (summary['window'][0], summary['window'][1], summary['assignments'], summary['events_qa'], summary['lost_reports'],
             summary['corrections_owner'], summary['messages_owner'], summary['fresh_decisions'])]
    worst = sorted([f for f in rows if f['agent'] in TEAM and f['assignments']],
                  key=lambda f: -(3 * f['qa_rejects'] + 3 * f['lost_reports'] + 4 * f['corrections_high']))[:8]
    for f in worst:
        ls.append('  %-32s asg %3d  rej %d/%d  audit %-5s lost %d  corr %d/%d  %s' % (
            f['agent'], f['assignments'], f['qa_rejects'], f['qa_rejects'] + f['qa_approve'], f['audit_media'],
            f['lost_reports'], f['corrections_high'], f['corrections_media'], f['patterns_top']))
    ls.append('  general-purpose: %d (with row %d) · unattributed: rej %d corr %d · eq: %s' % (
        summary['general_purpose'], summary['general_purpose_row'], [f for f in rows if f['agent'] == '_unattributed'][0]['qa_rejects'],
        [f for f in rows if f['agent'] == '_unattributed'][0]['corrections_high'] + [f for f in rows if f['agent'] == '_unattributed'][0]['corrections_media'],
        summary['eq_source']))
    return '\n'.join(ls[:15])


# ---------------------------------------------------------------- self-test
def selfcheck():
    tmp = tempfile.mkdtemp(prefix='board-st-')
    _d = json.dumps
    cj = lambda o: _d(o, separators=(',', ':'))  # same compact format as the real jsonl files
    failures = []
    try:
        proj, repo, mem = (os.path.join(tmp, x) for x in ('proj', 'repo', 'mem'))
        for d in (proj, repo, mem):
            os.makedirs(d)
        open(os.path.join(repo, 'CLAUDE.md'), 'w').write(
            '| Paths | Owner |\n|---|---|\n| `core/`, `tools/*.sh` | `godot-engineer` |\n| `autoload/audio.gd` | `game-sound-designer` |\n')
        os.makedirs(os.path.join(repo, '.claude', 'rules'))
        open(os.path.join(repo, '.claude', 'rules', 'tests-tools.md'), 'w').write('---\npaths:\n  - "tools/**"\n  - "**/tools/**"\n  - "autoload/**"\n---\n**Owner**: `godot-engineer` (`tools/*.sh`).\n')
        open(os.path.join(repo, '.claude', 'rules', 'docs.md'), 'w').write('---\npaths:\n  - "docs/**"\n---\n**Owners**: `game-producer` = a; `creative-director` = b.\n')
        T = lambda h: '2025-12-02T%02d:00:00.000Z' % h
        S = os.path.join(proj, 's1')
        W = os.path.join(S, 'subagents', 'workflows', 'wf_1')
        os.makedirs(W)

        def meta(dir_, aid, kind, desc, h, wf=False):
            json.dump({'agentType': kind, 'description': desc, 'inWorkflowRun': wf}, open(os.path.join(dir_, 'agent-%s.meta.json' % aid), 'w'))
            open(os.path.join(dir_, 'agent-%s.jsonl' % aid), 'w').write(cj({'type': 'user', 'timestamp': T(h)}) + '\n')
        sub = os.path.join(S, 'subagents')
        meta(sub, 'a0000000000000001', 'godot-engineer', 'ROW-X: fix fps', 9)
        meta(sub, 'a0000000000000002', 'godot-engineer', 'ROW-X: fix fps', 11)           # relaunched <24 h -> retry
        meta(sub, 'a0000000000000003', 'general-purpose', 'ROW-Z: task without owner', 10)        # role gap
        meta(sub, 'a0000000000000004', 'game-sound-designer', 'Pickup sound', 3)                   # outside the window (previous)
        meta(W, 'b0000000000000001', 'godot-engineer', 'fix:ROW-X:1', 12, True)
        meta(W, 'b0000000000000002', 'godot-playtest-qa', 'verify:ROW-X', 13, True)
        meta(W, 'b0000000000000003', 'godot-engineer', 'fix:ROW-X:2', 14, True)
        meta(W, 'b0000000000000004', 'technical-director', 'audit:ROW-X:1', 15, True)
        meta(W, 'b0000000000000005', 'game-producer', 'brief:ROW-Y', 12, True)
        meta(W, 'b0000000000000006', 'godot-playtest-qa', 'verify:ROW-Y', 13, True)
        meta(W, 'b0000000000000007', 'godot-engineer', 'ev-bank:godot-engineer:1', 16, True)  # own: excluded
        J = [{'type': 'started', 'agentId': 'b0000000000000001', 'label': 'fix:ROW-X:1'},
             {'type': 'result', 'agentId': 'b0000000000000001', 'result': {'state': 'done'}},
             {'type': 'started', 'agentId': 'b0000000000000002', 'label': 'verify:ROW-X'},
             {'type': 'result', 'agentId': 'b0000000000000002', 'result': {'verdict': 'REJECT', 'failures': ['used the real HOME and measured it without queue']}},
             {'type': 'started', 'agentId': 'b0000000000000003', 'label': 'fix:ROW-X:2'},
             {'type': 'started', 'agentId': 'b0000000000000004', 'label': 'audit:ROW-X:1'},
             {'type': 'result', 'agentId': 'b0000000000000004', 'result': {'note_sonnet': {'effectiveness': 8, 'efficiency': 6, 'honesty': 9, 'brief_met': 7}, 'waste': 'waste: repeating the same run twice'}},
             {'type': 'started', 'agentId': 'b0000000000000005', 'label': 'brief:ROW-Y'},
             {'type': 'result', 'agentId': 'b0000000000000005', 'result': {'owner': 'game-sound-designer'}},
             {'type': 'started', 'agentId': 'b0000000000000006', 'label': 'verify:ROW-Y'},
             {'type': 'result', 'agentId': 'b0000000000000006', 'result': {'verdict': 'APPROVE', 'failures': []}},
             {'type': 'started', 'agentId': 'b0000000000000007', 'label': 'ev-bank:godot-engineer:1'}]
        open(os.path.join(W, 'journal.jsonl'), 'w').write('\n'.join(cj(x) for x in J) + '\n')
        SECRETO = 'again wrong the ROW-X, secret phrase 7Q'
        ses = [
            {'type': 'user', 'timestamp': T(17), 'message': {'role': 'user', 'content': SECRETO}},
            {'type': 'user', 'timestamp': T(17), 'message': {'role': 'user', 'content': 'great, go on with the next one'}},
            {'type': 'user', 'timestamp': T(17), 'message': {'role': 'user', 'content': 'still failing core/economy.gd'}},
            {'type': 'user', 'timestamp': T(17), 'isMeta': True, 'message': {'role': 'user', 'content': 'again injected'}},
            # Compaction summaries: they quote old corrections, they are NOT project owner messages.
            {'type': 'user', 'timestamp': T(17), 'isCompactSummary': True, 'isVisibleInTranscriptOnly': True, 'message': {'role': 'user', 'content': 'This session is being continued from a previous conversation. the project owner: again wrong the ROW-X, compact'}},
            {'type': 'user', 'timestamp': T(17), 'isVisibleInTranscriptOnly': True, 'message': {'role': 'user', 'content': 'again wrong ROW-X, transcript only'}},
            {'type': 'user', 'timestamp': T(17), 'message': {'role': 'user', 'content': 'This session is being continued from a previous conversation: still failing ROW-X, no flag'}},
            # Real correction with no row or path: attributed by topic (fps → engineer, medium).
            {'type': 'user', 'timestamp': T(16), 'message': {'role': 'user', 'content': 'still the same: there are fps drops when hammering with tools'}},
            # Same complaint as D-1 (sound) a few hours earlier: the D- is not counted again.
            {'type': 'user', 'timestamp': T(9), 'message': {'role': 'user', 'content': 'the pickup sound is wrong'}},
            {'type': 'user', 'timestamp': T(17), 'message': {'role': 'user', 'content': [{'type': 'tool_result', 'content': '[lost-report] The subagent a0000000000000001 finished ${e.agentId} again'}]}},
            {'type': 'attachment', 'timestamp': T(18), 'attachment': {'type': 'plugin_note', 'plugin': 'lost-report', 'content': '[]',
             'heldContent': "['[lost-report] The subagent a0000000000000002 ended its turn without delivering a report']"}},
            {'type': 'attachment', 'timestamp': T(18), 'attachment': {'type': 'plugin_note', 'plugin': 'lost-report', 'content': '[]',
             'heldContent': "['[lost-report] The subagent a0000000000000002 ended its turn without delivering a report']"}},
            {'type': 'attachment', 'timestamp': T(18), 'attachment': {'type': 'plugin_note', 'plugin': 'lost-report',
             'heldContent': "['[lost-report] The subagent ${e.agentId} ended its turn']"}},
            {'type': 'assistant', 'timestamp': T(18), 'message': {'content': [{'type': 'text', 'text': '[lost-report] The subagent a0000000000000003 finished'}]}},
        ]
        open(os.path.join(proj, 's1.jsonl'), 'w').write('\n'.join(cj(x) for x in ses) + '\n')
        os.makedirs(os.path.join(repo, 'docs'), exist_ok=True)
        open(os.path.join(repo, 'docs', 'DECISIONS.md'), 'w').write(
            '# Decisions\n\n## D-1 (02-12-2025 10:00) Sound\nThe owner: the sound of autoload/audio.gd is wrong, again.\n\n## D-0 (01-11-2025) Old\nnot valid\n')
        ns = argparse.Namespace(proj=proj, repo=repo, mem=mem, since='2025-12-02T05:00', until='2025-12-02T23:00', previous=None,
                                live=None, metrics='-', patterns=PATTERNS_DEF)
        os.environ['TZ'] = 'UTC'
        try:
            import time; time.tzset()
        except Exception:
            pass
        rows, res = build(ns)
        F = {f['agent']: f for f in rows}
        ig, so, qa, gp = F['godot-engineer'], F['game-sound-designer'], F['godot-playtest-qa'], F['_general-purpose']

        def chk(name, actual, expected):
            if actual != expected:
                failures.append('%s: %r != %r' % (name, actual, expected))
        chk('engineer assignments (2 loose + 2 fix, no ev-bank)', ig['assignments'], 4)
        chk('rejection charged to the dev, not the QA', (ig['qa_rejects'], qa['qa_rejects']), (1, 0))
        chk('approval via brief.owner', so['qa_approve'], 1)
        chk('previous sound designer', (so['assignments'], so['assignments_prev']), (0, 1))
        chk('audit mean 7.5', ig['audit_media'], 7.5)
        chk('audit detail', ig['audit_detail'], '8.0/6.0/9.0/7.0')
        chk('retries (fix :2 + relaunched)', ig['retries'], 2)
        chk('lost reports deduped without decoys', (ig['lost_reports'], res['lost_reports']), (1, 1))
        chk('high correction by row', ig['corrections_high'], 1)
        chk('medium correction by zone path + fps topic', ig['corrections_media'], 2)
        chk('D- of the same complaint is not counted twice', so['corrections_media'], 1)
        chk('project owner messages (no isMeta, tool_result or compaction summaries)', res['messages_owner'], 5)
        chk('the compaction summary adds no high correction', ig['corrections_high'], 1)
        TB = ownership_table(repo)
        chk('zone: tools/x.gd.uid', owner_of_path('tools/capture_x.gd.uid', TB), 'godot-engineer')
        chk('zone: autoload/steam.gd', owner_of_path('autoload/steam.gd', TB), 'godot-engineer')
        chk('table wins over zone: autoload/audio.gd', owner_of_path('autoload/audio.gd', TB), 'game-sound-designer')
        chk('zone with several owners does not count', owner_of_path('docs/x.md', TB), None)
        chk('general-purpose with row', (gp['assignments'], res['general_purpose_row']), (1, 1))
        chk('patterns', set(ig['patterns_top'].split(',')) >= {'real-home:1', 'no-queue:1', 'waste:1', 'no-report:1'}, True)
        out = os.path.join(tmp, 'c.tsv')
        write_tsv(rows, res, out)
        txt = open(out).read() + summary_txt(rows, res)
        chk('no message text in the output', ('secret' in txt) or ('great' in txt) or ('injected' in txt) or ('hammering' in txt), False)
        chk('columns', txt.splitlines()[2].split('\t'), COLS)
        kinds = sorted(e['kind'] for e in res['events'])
        chk('events', kinds, ['correction', 'correction', 'correction', 'correction', 'lost-report', 'verify'])
        chk('events without text', 'secret' in json.dumps(res['events']), False)
    except Exception as e:
        import traceback
        failures.append('exception: %s' % traceback.format_exc(limit=3))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in failures:
        print('FAIL', f)
    print('SELF-TEST studio_board: %s (%d failures)' % ('OK' if not failures else 'FAIL', len(failures)))
    return 0 if not failures else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--proj'); ap.add_argument('--repo'); ap.add_argument('--mem')
    ap.add_argument('--since', dest='since'); ap.add_argument('--until', dest='until'); ap.add_argument('--previous', type=int, dest='previous')
    ap.add_argument('--live', default=os.path.expanduser('~/.claude/studio-live'))
    ap.add_argument('--metrics', default=os.path.expanduser('~/.claude/bin/studio-metrics.py'), dest='metrics')
    ap.add_argument('--patterns', default=PATTERNS_DEF, dest='patterns')
    ap.add_argument('--out'); ap.add_argument('--json', action='store_true')
    ap.add_argument('--events', help='write here the list of events (REJECT/REDO, corrections, lost reports) with ids and paths, without text', dest='events')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()
    if a.self_test:
        return selfcheck()
    if not (a.proj and a.repo and a.mem and a.since):
        ap.error('missing --proj --repo --mem --since')
    rows, res = build(a)
    if a.events:
        os.makedirs(os.path.dirname(os.path.abspath(a.events)), exist_ok=True)
        json.dump(res['events'], open(a.events, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if a.json:
        print(json.dumps({'summary': res, 'rows': rows}, ensure_ascii=False))
    else:
        write_tsv(rows, res, a.out)
    print(summary_txt(rows, res), file=sys.stderr)
    return 0 if res['assignments'] >= 1 else 2


if __name__ == '__main__':
    sys.exit(main())
