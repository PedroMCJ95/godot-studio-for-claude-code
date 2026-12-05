#!/usr/bin/env python3
"""seam_test.py — two consecutive cycles through the CLI (lock, board, detect, status, prepare, install, cool down, close,
release; the 2nd from the cursor, with rollback and undo) over REAL data read-only and a fake ~/.claude in a
tmp. Usage: python3 -B seam_test.py  → "SEAMS: OK". ~6 s. Writes nothing outside its tmp."""
import json, os, shutil, subprocess, sys, tempfile
M = os.path.dirname(os.path.abspath(__file__))
S = M
H = os.path.expanduser('~/.claude')
PROJ = H + '/projects/' + os.path.expanduser('~/projects/example-game').replace('/', '-')
if not os.path.isfile(H + '/agents/godot-engineer.md'):   # before installing there is no ~/.claude/agents: not a failure, it runs after the copy (INSTALL.md §2)
    print('SEAMS: SKIPPED (missing %s/agents/godot-engineer.md: runs after installing, INSTALL.md §2)' % H)
    sys.exit(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live  # noqa: E402
REPO = live.repo_active().get('repo') or live.MAIN_REPO   # most recent integration (master lags behind)
tmp = tempfile.mkdtemp(prefix='seams-')
root, live = os.path.join(tmp, 'claude'), os.path.join(tmp, 'claude', 'studio-live')
os.makedirs(root + '/agents'); os.makedirs(root + '/skills')
shutil.copy2(H + '/agents/godot-engineer.md', root + '/agents/')
shutil.copytree(H + '/skills/optimizing-godot-3d', root + '/skills/optimizing-godot-3d', ignore=shutil.ignore_patterns('*.bak*', '__pycache__'))
failures = []


def run(script, *a, rc_ok=(0,)):
    p = subprocess.run([sys.executable, '-B', os.path.join(S, script)] + list(a), capture_output=True, text=True, timeout=900)
    if p.returncode not in rc_ok:
        failures.append('%s %s rc=%d %s' % (script, a[:2], p.returncode, p.stderr[-300:]))
    try:
        return json.loads(p.stdout) if p.stdout.strip().startswith('{') else p.stdout
    except ValueError:
        return p.stdout


def chk(n, c):
    print(('OK   ' if c else 'FAIL ') + n)
    if not c:
        failures.append(n)


def cycle(date, since_arg, installs):
    r = run('live.py', '--live', live, 'lock', 'take', '--cycle', date)
    chk('lock taken ' + date, r.get('lock') == 'taken')
    st = run('live.py', '--live', live, 'status', '--date', date)
    since = since_arg or st['cursor']
    tsv = os.path.join(live, 'boards', date.replace(':', '') + '.tsv')
    run('studio_board.py', '--proj', PROJ, '--repo', REPO, '--mem', PROJ + '/memory', '--since', since, '--until', date,
        '--live', live, '--metrics', '-', '--out', tsv, '--events', tsv + '.events.json',
        rc_ok=(0, 2))   # rc 2 = board with 0 assignments: normal on a fresh install with no deliveries yet
    det = run('detect.py', '--tsv', tsv, '--repo', REPO, '--mem', PROJ + '/memory', '--live', live, '--date', date,
              '--agents', root + '/agents', '--skills', H + '/skills')
    est = run('live.py', '--live', live, 'status', '--tsv', tsv, '--date', date)
    out = {'since': since, 'det': det, 'est': est, 'tsv': tsv}
    if installs:
        stg = os.path.join(live, 'staging', 'x', 'godot-engineer', 'r1')
        run('install_piece.py', '--root', root, '--live', live, 'prepare', '--piece', 'godot-engineer', '--skill', 'optimizing-godot-3d', '--staging', stg)
        with open(os.path.join(stg, 'agents', 'godot-engineer.md'), 'a') as f:
            f.write('- Seam-test step: always measure with tools/lib_queue.sh and a temporary HOME.\n')
        r = run('install_piece.py', '--root', root, '--live', live, 'install', '--staging', stg, '--reason', 'seams', '--notes', '6→7', '--cycle', date)
        chk('installed', isinstance(r, dict) and r.get('installed'))
        out['id'] = r.get('id') if isinstance(r, dict) else None
        run('live.py', '--live', live, 'cooldown', '--piece', 'godot-engineer', '--cycle', date, '--date', date)
    run('live.py', '--live', live, 'close', '--cycle', date, '--mode', 'improve' if installs else 'light', '--date', date, '--eq-estimated', '1000')
    r = run('live.py', '--live', live, 'lock', 'release', '--cycle', date)
    chk('lock released ' + date, r.get('lock') == 'released')
    return out


try:
    c1 = cycle('2025-12-01T12:00', '2025-11-25', True)
    c2 = cycle('2025-12-02T23:00', None, False)
    chk('cycle 2 starts from the cursor of cycle 1', c2['since'] == '2025-12-01T12:00')
    chk('live.py sees the engineer cooling down', 'godot-engineer' in c2['est']['cooldown'])
    row = [l.split('\t') for l in open(c2['tsv']) if l.startswith('godot-engineer\t')][0]
    hdr = [l.rstrip('\n').split('\t') for l in open(c2['tsv']) if l.startswith('agent\t')][0]
    F = dict(zip(hdr, row))
    print('     engineer window 2: assignments %s rejected %s/%s corrections %s/%s' % (F['assignments'], F['qa_rejects'], int(F['qa_rejects']) + int(F['qa_approve']), F['corrections_high'], F['corrections_media']))
    reg = any(x['agent'] == 'godot-engineer' for x in c2['det']['worsen'])
    in_prio = any(p['piece'] == 'godot-engineer' for p in c2['det']['priority'])
    # Exact equality: in queue <=> would be a candidate without cooldown AND (regression or high correction).
    empty = os.path.join(tmp, 'empty-live'); os.makedirs(empty)
    det_without = run('detect.py', '--tsv', c2['tsv'], '--repo', REPO, '--mem', PROJ + '/memory', '--live', empty, '--date', '2025-12-02T23:00')
    cand_without = any(p['piece'] == 'godot-engineer' for p in det_without['priority'])
    chk('detect honors the cooldown (in queue <=> candidate and regression or high correction)', in_prio == (cand_without and (reg or int(F['corrections_high']) > 0)))
    rb = [x for x in c2['det']['rollback'] if x['piece'] == 'godot-engineer']
    n = int(F['qa_rejects']) + int(F['qa_approve'])
    raises = bool(F['rate_rejection'] and F['rate_rejection_prev'] and float(F['rate_rejection']) - float(F['rate_rejection_prev']) >= 0.2)
    corr = int(F['corrections_high']) + int(F['corrections_media']) > 0
    wait = corr or (raises and n >= 2)
    chk('rollback proposed only if there is a signal in the next window (signal=%s)' % bool(wait), bool(rb) == bool(wait))
    # High (automatic) ONLY from a rejection rise measured on >= 3; a project owner correction is a proposal (medium).
    chk('high confidence only from measured rejection', all((x['confidence'] == 'high') == (raises and n >= 3) for x in rb))
    # Automatic rollback with synthetic data: the real window has no signal, so a copy of the TSV is doped
    # (rejection 0.20 → 0.60 with 5 evaluations) to exercise detect → undo → restored.
    if not rb:
        dop = c2['tsv'] + '.doped.tsv'
        with open(c2['tsv']) as fi, open(dop, 'w') as fo:
            hdrd = None
            for l in fi:
                if l.startswith('agent\t'):
                    hdrd = l.rstrip('\n').split('\t')
                elif hdrd and l.startswith('godot-engineer\t'):
                    d = dict(zip(hdrd, l.rstrip('\n').split('\t')))
                    d.update({'qa_approve': '2', 'qa_rejects': '3', 'rate_rejection': '0.6', 'rate_rejection_prev': '0.2', 'corrections_high': '0', 'corrections_media': '0'})
                    l = '\t'.join(d[k] for k in hdrd) + '\n'
                fo.write(l)
        detd = run('detect.py', '--tsv', dop, '--repo', REPO, '--mem', PROJ + '/memory', '--live', live, '--date', '2025-12-02T23:00')
        rb = [x for x in detd['rollback'] if x['piece'] == 'godot-engineer']
        chk('synthetic: rejection +0.40 with n=5 gives high rollback', [x['confidence'] for x in rb] == ['high'])
        # The same signal past the watch period (7 days by date) gives no rollback.
        ep = os.path.join(live, 'state.json'); e0 = json.load(open(ep)); e4 = dict(e0, cycle_n=4)
        json.dump(e4, open(ep, 'w'))
        d4 = run('detect.py', '--tsv', dop, '--repo', REPO, '--mem', PROJ + '/memory', '--live', live, '--date', '2025-12-09T00:00')
        json.dump(e0, open(ep, 'w'))
        chk('synthetic: no rollback past the 7-day watch period', not [x for x in d4['rollback'] if x['piece'] == 'godot-engineer'])
    if rb and rb[0]['confidence'] == 'high':
        r = run('install_piece.py', '--root', root, '--live', live, 'undo', '--id', rb[0]['id'], '--cycle', '2025-12-02T23:00')
        chk('undo applied', isinstance(r, dict) and r.get('undone'))
        chk('restored identical to the original', open(root + '/agents/godot-engineer.md').read() == open(H + '/agents/godot-engineer.md').read())
    else:
        chk('the high rollback is exercised (real or synthetic)', False)
    e = json.load(open(os.path.join(live, 'state.json')))
    chk('cycle_n = 2 and spend counted once per cycle', e['cycle_n'] == 2 and len(e['cycles']) == 2)
    # "virtual" cycle 7.5 days after installing: outside the watch period → no rollback
    e['cycle_n'] = 4
    json.dump(e, open(os.path.join(live, 'state.json'), 'w'))
    det3 = run('detect.py', '--tsv', c2['tsv'], '--repo', REPO, '--mem', PROJ + '/memory', '--live', live, '--date', '2025-12-09T00:00')
    chk('no rollback past the 7-day watch period', not [x for x in det3['rollback'] if x['piece'] == 'godot-engineer'])
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print('SEAMS: %s (%d failures)' % ('OK' if not failures else 'FAIL', len(failures)))
for f in failures:
    print('  ', f)
