#!/usr/bin/env python3
"""live.py — durable state of the "live studio" (~/.claude/studio-live/state.json). stdlib only.

Subcommands (all print one JSON line to stdout):
  status  [--tsv BOARD] [--date F] [--banks DIR]   cursor, cycle_n, today's spend, cooldowns, rotation, lock,
           and cases per bank (total, seen, reserved = the largest case the piece's lineage has never seen)
  lock     take|release --cycle C [--expires-h 3]     rc 3 if another cycle holds it (not expired)
  bank    --agent A --case N --note X --cycle C    records the practice score
  seen    --agent A --cases 1,2 --cycle C          marks cases of its bank as seen by the lineage (no longer reserved)
  close   --cycle C --mode M --date F --eq-estimated N [--eq-real N] [--cursor F]
  cooldown --piece P --cycle C --date F [--hours 48] [--cycles 3]
  permission  --d D-nnn [--decisions FILE]            checks the standing-OK D- (rc 4 if invalid) and extracts its caps
  repo     [--main DIR] [--repo DIR]                 checkout to use: the most recent integration-* branch (or --repo) and how far
                                                     it is behind master and behind the most recent integration
  --self-test
Global option: --live DIR (default ~/.claude/studio-live).
"""
import argparse, datetime as dt, json, os, re, shutil, subprocess, sys, tempfile

STATE_EMPTY = {'version': 1, 'cursor': None, 'cycle_n': 0, 'spend': {}, 'bank': {}, 'practice': {},
                'cooldown': {}, 'installations': [], 'cycles': [], 'cases_seen': {}}
MAIN_REPO = os.path.expanduser('~/projects/example-game')
DECISIONS = os.path.join(MAIN_REPO, 'docs', 'DECISIONS.md')  # the game's decision log; override with --decisions
BANKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'banks')
# Mandatory (parseable) line of the standing-OK D-. Same text as the proposal in INSTALL.md §0.
CAPS_RE = re.compile(r'^-?\s*studio_live_caps:\s*(.+)$', re.M)


def path(live, *p):
    return os.path.join(live, *p)


def read(live):
    try:
        e = json.load(open(path(live, 'state.json'), encoding='utf-8'))
    except (OSError, ValueError):
        e = {}
    for k, v in STATE_EMPTY.items():
        e.setdefault(k, json.loads(json.dumps(v)))
    return e


def write(live, e):
    os.makedirs(live, exist_ok=True)
    tmp = path(live, 'state.json.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(e, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path(live, 'state.json'))


def date(s):
    s = (s or '').replace(' ', 'T')
    return dt.datetime.fromisoformat(s if 'T' in s else s + 'T00:00')


def day(s):
    return (s or '')[:10]


def lock(live, action, cycle, expires_h=3.0, now=None):
    # 3 h (not 6): the longest cycle takes ~2 h; with 6 h an orphaned lock blocked the next cycle.
    d = path(live, 'lock')
    os.makedirs(live, exist_ok=True)
    now = now or dt.datetime.now()
    if action == 'take':
        try:
            os.mkdir(d)
        except FileExistsError:
            try:
                info = json.load(open(path(d, 'info.json')))
            except (OSError, ValueError):
                info = {'cycle': '?', 'since': '1970-01-01T00:00'}
            age = (now - date(info.get('since'))).total_seconds() / 3600
            if info.get('cycle') == cycle:
                return 0, {'lock': 'already-mine', 'cycle': cycle}
            if age < expires_h:
                return 3, {'lock': 'busy', 'by': info.get('cycle'), 'hours': round(age, 1)}
            shutil.rmtree(d, ignore_errors=True)
            os.mkdir(d)
        json.dump({'cycle': cycle, 'since': now.strftime('%Y-%m-%dT%H:%M'), 'pid': os.getpid()}, open(path(d, 'info.json'), 'w'))
        return 0, {'lock': 'taken', 'cycle': cycle}
    if not os.path.isdir(d):
        return 0, {'lock': 'free'}
    try:
        info = json.load(open(path(d, 'info.json')))
    except (OSError, ValueError):
        info = {}
    if info.get('cycle') not in (cycle, None):
        return 3, {'lock': 'of-other', 'by': info.get('cycle')}
    shutil.rmtree(d, ignore_errors=True)
    return 0, {'lock': 'released', 'cycle': cycle}


def read_tsv(p):
    rows = []
    if not p or not os.path.exists(p):
        return rows
    hdr = None
    for l in open(p, encoding='utf-8'):
        if l.startswith('#') or not l.strip():
            continue
        c = l.rstrip('\n').split('\t')
        if hdr is None:
            hdr = c
            continue
        rows.append(dict(zip(hdr, c)))
    return rows


def cases(e, banks):
    """[{agent, total, seen, reserved}] (reserved 0 = bank exhausted; a list and not a map: the workflow schema does not use
    additionalProperties). Reserved = the LARGEST case that piece's lineage has never seen (neither as
    shown nor as dev, nor as the reserved one that decided an installation). Fixed between cycles; None = bank exhausted."""
    out = []
    if not banks or not os.path.isdir(banks):
        return out
    for f in sorted(os.listdir(banks)):
        if not f.endswith('.md'):
            continue
        ag = f[:-3]
        try:
            ns = sorted({int(x) for x in re.findall(r'^## Case (\d+)', open(os.path.join(banks, f), encoding='utf-8').read(), re.M)})
        except OSError:
            continue
        seen_ns = sorted(set(e['cases_seen'].get(ag, [])) & set(ns))
        free_items = [n for n in ns if n not in seen_ns]
        out.append({'agent': ag, 'total': len(ns), 'seen': seen_ns, 'reserved': free_items[-1] if free_items else 0})
    return out


def seen(live, agent, listing, cycle):
    e = read(live)
    v = set(e['cases_seen'].get(agent, []))
    v |= {int(x) for x in str(listing).replace(' ', '').split(',') if x}
    e['cases_seen'][agent] = sorted(v)
    write(live, e)
    return {'agent': agent, 'seen': e['cases_seen'][agent], 'cycle': cycle}


def permission(decisions, d):
    """Standing OK from the project owner to launch without being asked in that message (cron, after a merge). Valid only if the D- exists,
    talks about the live studio, carries "Project owner's exact words", has the line `studio_live_caps:` with cap_eq_day and cap_eq_month,
    and no later D- revokes it. The caps come from here, never from args."""
    no = lambda m: {'ok': False, 'd': d, 'reason': m}
    if not re.fullmatch(r'D-\d+', str(d or '')):
        return no('format: D-nnn')
    try:
        txt = open(decisions, encoding='utf-8').read()
    except OSError:
        return no('cannot read %s' % decisions)
    secs = re.split(r'^## (?=D-\d+\b)', txt, flags=re.M)
    sec = next((s for s in secs if re.match(re.escape(d) + r'\b', s)), None)
    if sec is None:
        return no('%s does not exist in decisions' % d)
    if not re.search(r'live studio', sec, re.I):
        return no('%s does not talk about the live studio (another decision?)' % d)
    if not re.search(r"Project owner's exact words", sec):
        return no('%s without "Project owner\'s exact words"' % d)
    if not re.search(r'\*\*Who\*\*:\s*the project owner\b', sec):
        return no('%s is not signed by the project owner ("**Who**: the project owner")' % d)
    m = CAPS_RE.search(sec)
    if not m:
        return no('%s without the studio_live_caps: line' % d)
    kv = dict(re.findall(r'(\w+)\s*=\s*([\w.]+)', m.group(1)))
    try:
        caps = {'cap_eq_day': int(kv['cap_eq_day']), 'cap_eq_month': int(kv['cap_eq_month']),
                 'cap_light_day': int(kv.get('cap_light_day', 1))}
    except (KeyError, ValueError):
        return no('%s: integer cap_eq_day or cap_eq_month missing' % d)
    for s in secs:
        if not s.startswith(d) and re.search(r'revokes?\s+(?:the\s+)?' + re.escape(d) + r'\b', s, re.I):
            return no('%s revoked by %s' % (d, s.split('\n', 1)[0].strip()))
    return {'ok': True, 'd': d, 'caps': caps, 'rows_to_producer': kv.get('rows_to_producer', 'no').lower() in ('yes', 'true', '1')}


def _git(repo, *a):
    r = subprocess.run(['git', '-C', repo] + list(a), capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def repo_active(main=MAIN_REPO, repo=None):
    """Checkout against which commands and paths are checked: --repo, or the worktree of the integration-* branch with the most
    recent commit (master lags behind: it can be many commits). Warns if the chosen one is behind master or behind that integration."""
    wts, cur = [], {}
    for l in (_git(main, 'worktree', 'list', '--porcelain') or '').splitlines() + ['']:
        if not l.strip():
            if cur.get('worktree'):
                wts.append(cur)
            cur = {}
        elif ' ' in l:
            k, v = l.split(' ', 1)
            cur[k] = v
    integ = []
    for w in wts:
        rama = (w.get('branch') or '').replace('refs/heads/', '')
        if rama.startswith('integration-') and os.path.isdir(w['worktree']):
            integ.append((int(_git(w['worktree'], 'log', '-1', '--format=%ct') or 0), rama, w['worktree']))
    integ.sort()
    fresh_one = integ[-1] if integ else None
    chosen = os.path.abspath(repo) if repo else (fresh_one[2] if fresh_one else main)
    if not (chosen == main or chosen.startswith(main + '/')):
        return {'ok': False, 'reason': 'repo outside %s: %s' % (main, chosen)}
    rama = _git(chosen, 'rev-parse', '--abbrev-ref', 'HEAD')
    if rama is None:
        return {'ok': False, 'reason': 'not a git checkout: %s' % chosen}
    cnt = lambda ref: int(_git(chosen, 'rev-list', '--count', 'HEAD..' + ref) or 0)
    dm = cnt('master')
    di = cnt(fresh_one[1]) if fresh_one and fresh_one[1] != rama else 0
    avisos = []
    if dm:
        avisos.append('%s is %d commit(s) behind master' % (rama, dm))
    if di:
        avisos.append('%s is %d commit(s) behind %s (the most recent integration)' % (rama, di, fresh_one[1]))
    return {'ok': True, 'repo': chosen, 'rama': rama, 'behind_master': dm, 'behind_integration': di,
            'recent_integration': fresh_one[1] if fresh_one else None, 'aviso': '; '.join(avisos)}


def state(live, tsv=None, today=None, banks=None):
    e = read(live)
    today = today or dt.date.today().isoformat()
    g = e['spend'].get(today, {'eq': 0, 'improve': 0, 'light': 0, 'board_only': 0})
    ref = date(today + 'T23:59')
    cool_set = {p: v for p, v in e['cooldown'].items()
            if (v.get('until') and date(v['until']) > ref) or v.get('cycles_remaining', 0) > 0}
    # Rotation: first those with no real assignments in the board window, then those with the most days without practice.
    from studio_board import TEAM  # same list as the board
    asg = {f['agent']: int(f.get('assignments') or 0) for f in read_tsv(tsv)}
    ult = {a: e['practice'].get(a, '0000-00-00') for a in TEAM}
    rot = sorted(TEAM, key=lambda a: (asg.get(a, 0) > 0, ult[a], a))
    lk = None
    if os.path.isdir(path(live, 'lock')):
        try:
            lk = json.load(open(path(live, 'lock', 'info.json')))
        except (OSError, ValueError):
            lk = {'cycle': '?'}
    gm = sum(v.get('eq', 0) for k, v in e['spend'].items() if k[:7] == today[:7])
    return {'cursor': e['cursor'], 'cycle_n': e['cycle_n'], 'today': today, 'spend_today': g, 'spend_month': gm, 'cooldown': sorted(cool_set),
            'rotation': rot, 'lock': lk, 'last_bank': {a: v[-1]['note'] for a, v in e['bank'].items() if v},
            'bajadas_bank_consecutive': [a for a, v in e['bank'].items() if len(v) >= 3 and v[-1]['note'] < v[-2]['note'] < v[-3]['note']],
            'recent_installations': [{k: i.get(k) for k in ('id', 'piece', 'cycle', 'state', 'notes')} for i in e['installations'][-5:]],
            'cases': cases(e, banks if banks is not None else BANKS)}


def bank(live, agent, case, note, cycle):
    e = read(live)
    e['bank'].setdefault(agent, []).append({'cycle': cycle, 'case': int(case), 'note': float(note)})
    e['bank'][agent] = e['bank'][agent][-20:]
    e['practice'][agent] = day(cycle)
    write(live, e)
    return {'bank': agent, 'n': len(e['bank'][agent])}


def cool(live, piece, cycle, f, hours=48, cycles=3):
    e = read(live)
    e['cooldown'][piece] = {'since': cycle, 'until': (date(f) + dt.timedelta(hours=hours)).strftime('%Y-%m-%dT%H:%M'),
                                'cycles_remaining': int(cycles)}
    write(live, e)
    return {'cooled': piece}


def close(live, cycle, mode, f, eq_est, eq_real=None, cursor=None):
    e = read(live)
    if any(c.get('cycle') == cycle for c in e['cycles']):
        return {'closed': cycle, 'was_already': True, 'cursor': e['cursor'], 'cycle_n': e['cycle_n']}   # idempotent
    d = day(f)
    g = e['spend'].setdefault(d, {'eq': 0, 'improve': 0, 'light': 0, 'board_only': 0})
    g['eq'] += int(eq_real if eq_real is not None else eq_est)
    g[mode] = g.get(mode, 0) + 1
    if mode == 'improve':
        for p, v in e['cooldown'].items():
            if v.get('cycles_remaining', 0) > 0 and v.get('since') != cycle:
                v['cycles_remaining'] -= 1
    e['cursor'] = cursor or f
    e['cycle_n'] += 1
    e['cycles'].append({'cycle': cycle, 'mode': mode, 'eq_estimated': int(eq_est), 'eq_real': eq_real})
    e['cycles'] = e['cycles'][-200:]
    old_files = sorted(e['spend'])[:-30]
    for k in old_files:
        e['spend'].pop(k)
    write(live, e)
    return {'closed': cycle, 'cursor': e['cursor'], 'cycle_n': e['cycle_n'], 'spend_today': g}


def selfcheck():
    tmp = tempfile.mkdtemp(prefix='live-st-')
    failures = []

    def chk(n, a, b):
        if a != b:
            failures.append('%s: %r != %r' % (n, a, b))
    try:
        v = os.path.join(tmp, 'live')
        rc, r = lock(v, 'take', 'c1', now=date('2025-12-02T10:00'))
        chk('take', (rc, r['lock']), (0, 'taken'))
        rc, r = lock(v, 'take', 'c2', now=date('2025-12-02T11:00'))
        chk('busy', (rc, r['lock']), (3, 'busy'))
        rc, r = lock(v, 'take', 'c2', now=date('2025-12-02T17:30'))
        chk('expired lock is stolen', (rc, r['lock']), (0, 'taken'))
        rc, r = lock(v, 'release', 'c1')
        chk('does not release another cycle\'s lock', rc, 3)
        rc, r = lock(v, 'release', 'c2')
        chk('release', (rc, r['lock']), (0, 'released'))
        for i, n in enumerate([8, 7, 6]):
            bank(v, 'godot-engineer', 1, n, '2025-12-0%dT10:00' % (i + 1))
        cool(v, 'game-sound-designer', '2025-12-02T10:00', '2025-12-02T10:00')
        tsv = os.path.join(tmp, 'c.tsv')
        open(tsv, 'w').write('# x\nagent\tassignments\ngodot-engineer\t5\ngodot-playtest-qa\t0\n')
        s = state(v, tsv, '2025-12-02')
        chk('consecutive drops', s['bajadas_bank_consecutive'], ['godot-engineer'])
        chk('cooldown active', s['cooldown'], ['game-sound-designer'])
        chk('rotation: engineer (with assignments and recent practice) last', s['rotation'][-1], 'godot-engineer')
        chk('rotation: no assignments nor practice first', s['rotation'][0] != 'godot-engineer', True)
        r = close(v, '2025-12-02T12:00', 'improve', '2025-12-02T12:00', 1000)
        r = close(v, '2025-12-02T13:00', 'light', '2025-12-02T13:00', 500, eq_real=700)
        r2 = close(v, '2025-12-02T13:00', 'light', '2025-12-02T13:00', 500, eq_real=700)
        chk('closing twice does not count twice', (r2.get('was_already'), read(v)['cycle_n']), (True, 2))
        chk('spend of the day', r['spend_today'], {'eq': 1700, 'improve': 1, 'light': 1, 'board_only': 0})
        chk('cursor', read(v)['cursor'], '2025-12-02T13:00')
        chk('spend of the month', state(v, tsv, '2025-12-02')['spend_month'], 1700)
        chk('cooldown counts down improvement cycles', read(v)['cooldown']['game-sound-designer']['cycles_remaining'], 2)
        s = state(v, tsv, '2025-12-05')
        chk('cooldown continues by cycles even after 48 h', s['cooldown'], ['game-sound-designer'])
        # Cases: the reserved one is the largest unseen and is FIXED between cycles; shown/dev seen ones never go back to reserved.
        cs = lambda: {x['agent']: x for x in state(v, tsv, '2025-12-05', bd)['cases']}
        bd = os.path.join(tmp, 'banks')
        os.makedirs(bd)
        open(os.path.join(bd, 'game-feel-artisan.md'), 'w').write('# b\n## Case 1\nx\n### Rubric\n## Case 2\ny\n## Case 3\nz\n')
        chk('initial reserved = 3', cs()['game-feel-artisan'], {'agent': 'game-feel-artisan', 'total': 3, 'seen': [], 'reserved': 3})
        seen(v, 'game-feel-artisan', '1,2', 'c')
        chk('shown and dev seen: reserved stays 3', cs()['game-feel-artisan']['reserved'], 3)
        seen(v, 'game-feel-artisan', '3', 'c')
        chk('after installing with 3: bank exhausted (0)', cs()['game-feel-artisan']['reserved'], 0)
        open(os.path.join(bd, 'game-feel-artisan.md'), 'a').write('## Case 4\nnew since a REJECTED\n')
        chk('new case = reserved', cs()['game-feel-artisan']['reserved'], 4)
        # Standing permission: the D- must exist, talk about the live studio, carry the exact words and caps, and not be revoked.
        dec = os.path.join(tmp, 'dec.md')
        open(dec, 'w').write('# Decisions\n## D-103\n- **Project owner\'s exact words**: "open the game". Workflow fps.\n\n'
                             '## D-10\n- **Date**: 2030-01-03. **Who**: the project owner.\n- **Project owner\'s exact words**: "yes to the cron".\n- **Decision**: live studio running permanently.\n'
                             '- studio_live_caps: cap_eq_day=10000000 · cap_eq_month=40000000 · cap_light_day=1 · rows_to_producer=yes\n\n'
                             '## D-11\n- **Project owner\'s exact words**: "x". Live studio.\n- studio_live_caps: cap_eq_month=1\n')
        chk('D- about something else is not valid', permission(dec, 'D-103')['ok'], False)
        open(dec, 'a').write('## D-15\n- **Who**: main thread following the project owner.\n- **Project owner\'s exact words**: "x".\n- live studio\n'
                             '- studio_live_caps: cap_eq_day=1 · cap_eq_month=2\n')
        chk('D- not signed by the project owner is not valid', permission(dec, 'D-15')['ok'], False)
        chk('nonexistent D- is not valid', permission(dec, 'D-999')['ok'], False)
        chk('D- without a daily cap is not valid', permission(dec, 'D-11')['ok'], False)
        p = permission(dec, 'D-10')
        chk('good D- is valid with its caps', (p['ok'], p.get('caps', {}).get('cap_eq_day'), p.get('rows_to_producer')), (True, 10000000, True))
        open(dec, 'a').write('## D-12\n- **Project owner\'s exact words**: "stop". Revokes D-10.\n')
        chk('revoked D- is not valid', permission(dec, 'D-10')['ok'], False)
        chk('D-1 does not match D-10', permission(dec, 'D-1')['ok'], False)
    except Exception:
        import traceback
        failures.append(traceback.format_exc(limit=3))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in failures:
        print('FAIL', f)
    print('SELF-TEST live: %s (%d failures)' % ('OK' if not failures else 'FAIL', len(failures)))
    return 0 if not failures else 1


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if '--self-test' in sys.argv:
        return selfcheck()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--live', default=os.path.expanduser('~/.claude/studio-live'))
    sp = ap.add_subparsers(dest='command', required=True)
    p = sp.add_parser('status'); p.add_argument('--tsv'); p.add_argument('--date', dest='date'); p.add_argument('--banks', dest='banks')
    p = sp.add_parser('seen'); p.add_argument('--agent', required=True, dest='agent'); p.add_argument('--cases', required=True, dest='cases'); p.add_argument('--cycle', required=True, dest='cycle')
    p = sp.add_parser('permission'); p.add_argument('--d', required=True); p.add_argument('--decisions', default=DECISIONS, dest='decisions')
    p = sp.add_parser('repo'); p.add_argument('--main', default=MAIN_REPO); p.add_argument('--repo')
    p = sp.add_parser('lock'); p.add_argument('action', choices=['take', 'release']); p.add_argument('--cycle', required=True, dest='cycle'); p.add_argument('--expires-h', type=float, default=3, dest='expires_h')
    p = sp.add_parser('bank'); p.add_argument('--agent', required=True, dest='agent'); p.add_argument('--case', required=True, dest='case'); p.add_argument('--note', required=True, dest='note'); p.add_argument('--cycle', required=True, dest='cycle')
    p = sp.add_parser('close'); p.add_argument('--cycle', required=True, dest='cycle'); p.add_argument('--mode', required=True, dest='mode'); p.add_argument('--date', required=True, dest='date')
    p.add_argument('--eq-estimated', type=float, required=True, dest='eq_estimated'); p.add_argument('--eq-real', type=float); p.add_argument('--cursor')
    p = sp.add_parser('cooldown'); p.add_argument('--piece', required=True, dest='piece'); p.add_argument('--cycle', required=True, dest='cycle'); p.add_argument('--date', required=True, dest='date')
    p.add_argument('--hours', type=float, default=48, dest='hours'); p.add_argument('--cycles', type=int, default=3, dest='cycles')
    a = ap.parse_args()
    rc = 0
    if a.command == 'status':
        out = state(a.live, a.tsv, day(a.date) if a.date else None, a.banks)
    elif a.command == 'seen':
        out = seen(a.live, a.agent, a.cases, a.cycle)
    elif a.command == 'permission':
        out = permission(a.decisions, a.d)
        rc = 0 if out['ok'] else 4
    elif a.command == 'repo':
        out = repo_active(a.main, a.repo)
        rc = 0 if out['ok'] else 5
    elif a.command == 'lock':
        rc, out = lock(a.live, a.action, a.cycle, a.expires_h)
    elif a.command == 'bank':
        out = bank(a.live, a.agent, a.case, a.note, a.cycle)
    elif a.command == 'close':
        out = close(a.live, a.cycle, a.mode, a.date, a.eq_estimated, a.eq_real, a.cursor)
    else:
        out = cool(a.live, a.piece, a.cycle, a.date, a.hours, a.cycles)
    print(json.dumps(out, ensure_ascii=False))
    return rc


if __name__ == '__main__':
    sys.exit(main())
