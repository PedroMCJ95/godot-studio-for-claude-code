#!/usr/bin/env python3
"""watcher_hook.py — SubagentStop hook of the delivery watcher (D-102). Stdlib only.

Reads the hook JSON from stdin and APPENDS one line to ~/.claude/studio-live/queue-review.tsv:
  date<TAB>session<TAB>agentId<TAB>agentType<TAB>transcript<TAB>report
Rules: never blocks (always exits 0), never prints anything (neither stdout nor stderr), does not open the transcript (it can be
6 MB), reads no environment or credentials, a single write with O_APPEND (the queue is append-only: the reviewer never
rewrites it). Only records subagents of the project given with --project (by default the game's).
Payload fields (seen in the Claude Code 2.1.334 binary): session_id, transcript_path, cwd, agent_id,
agent_type, agent_transcript_path, last_assistant_message, stop_hook_active. If one is missing it is derived or left empty.
  watcher_hook.py [--project SLUG] [--live DIR]      (stdin: hook JSON)
  watcher_hook.py --self-test
"""
import json, os, re, sys, time

PROJECT = os.path.expanduser('~/projects/example-game').replace('/', '-')
ROOT = os.path.expanduser('~/projects/example-game')   # cwd of the game (and its worktrees), not example-game-evidence
HEADER = '# date\tsession\tagentId\tagentType\ttranscript\treport\n'
SECRETO = re.compile(r'([A-Za-z0-9._-]+:[^@\s]+@)|((?:sk|ghp|gho|xox[bpa]|AKIA|nvapi|r8)[-_A-Za-z0-9]{12,})'
                     r'|((?i:[\w.-]*(?:key|token|secret|pass(?:word)?|pwd))\s*[=:]\s*\S+)'   # FAKE_API_KEY=…, pass=…, pwd: …
                     r'|((?i:Bearer)\s+\S+)'                                                     # Authorization: Bearer …
                     r'|(eyJ[\w-]+\.[\w-]+)')                                                    # JWT
MAX_REPORT = 600


def clean(s, n=MAX_REPORT):
    s = re.sub(r'[\t\r\n]+', ' ', str(s or '')).strip()
    s = SECRETO.sub('<redacted>', s)
    return s[:n]


def line(d, project):
    """Returns the TSV line, or None if the subagent is not from this project."""
    if not isinstance(d, dict):
        return None
    session = clean(d.get('session_id'), 80)
    aid = clean(d.get('agent_id'), 80)
    tr = str(d.get('agent_transcript_path') or '')
    base = str(d.get('transcript_path') or '')
    if not tr and aid and base.endswith('.jsonl'):
        tr = os.path.join(base[:-len('.jsonl')], 'subagents', 'agent-%s.jsonl' % aid)   # typical path (without opening it)
    cwd = str(d.get('cwd') or '')
    in_cwd = project == PROJECT and (cwd == ROOT or cwd.startswith(ROOT + '/'))
    if project and project not in tr and project not in base and not in_cwd:
        return None
    if not aid:
        return None
    kind = clean(d.get('agent_type'), 80)
    if not kind and tr.endswith('.jsonl'):
        try:   # meta.json: small (< 1 KB), it is not the transcript
            with open(tr[:-len('.jsonl')] + '.meta.json', encoding='utf-8') as f:
                kind = clean(json.load(f).get('agentType'), 80)
        except Exception:
            kind = ''
    date = time.strftime('%Y-%m-%dT%H:%M:%S')
    return '\t'.join([date, session, aid, kind, clean(tr, 400), clean(d.get('last_assistant_message'))]) + '\n'


def record(live, txt):
    os.makedirs(live, mode=0o700, exist_ok=True)
    queue = os.path.join(live, 'queue-review.tsv')
    fresh = not os.path.exists(queue)
    fd = os.open(queue, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, ((HEADER if fresh else '') + txt).encode('utf-8'))
    finally:
        os.close(fd)


def main(argv, stdin):
    project, live = PROJECT, os.path.expanduser('~/.claude/studio-live')
    if '--project' in argv:
        project = argv[argv.index('--project') + 1]
    if '--live' in argv:
        live = argv[argv.index('--live') + 1]
    try:
        d = json.loads(stdin.read() or '{}')
    except Exception:
        return
    l = line(d, project)
    if l:
        record(live, l)


def selfcheck():
    import tempfile, shutil, subprocess
    tmp = tempfile.mkdtemp(prefix='watcher-hook-ap-')
    failures = []
    try:
        v = os.path.join(tmp, 'live')
        base = '/home/x/.claude/projects/%s/s1.jsonl' % PROJECT
        d = {'session_id': 's1', 'agent_id': 'a123456789', 'agent_type': 'godot-3d-animator', 'transcript_path': base,
             'last_assistant_message': 'GATE quick: FAIL\nline 2\tcol https://u:key@host'}
        inv = ('abc123zzz9', 'opaquevalue88', 'hunter2xx7', 's3cretvalue', 'faketoken11', 'eyJabcdefghij')   # made-up values
        dsec = dict(d, agent_id='asecret00001', last_assistant_message='FAKE_API_KEY=%s Authorization: Bearer %s pass=%s pwd: %s\nmy_token = %s y un jwt loose %s.k1234567890.signature' % inv)
        main(['--live', v], _S(json.dumps(d)))
        main(['--live', v], _S(json.dumps(dict(d, agent_id='a987654321', agent_type='', agent_transcript_path=''))))
        main(['--live', v], _S(json.dumps(dict(d, transcript_path='/home/x/.claude/projects/-other_n/s.jsonl', agent_id='axx'))))
        main(['--live', v], _S('this is not json'))
        nopaths = {'session_id': 's9', 'agent_id': 'acwd00000001', 'agent_type': 'godot-playtest-qa', 'cwd': ROOT + '/.claude/worktrees/w1'}
        main(['--live', v], _S(json.dumps(nopaths)))                                   # no paths: the game's cwd counts
        main(['--live', v], _S(json.dumps(dict(nopaths, agent_id='aevid0000001', cwd=ROOT + '-evidence/x'))))   # not the game
        main(['--live', v], _S(json.dumps(dsec)))
        ls = open(os.path.join(v, 'queue-review.tsv'), encoding='utf-8').read().splitlines()
        if ls[0] != HEADER.strip():
            failures.append('header')
        if len(ls) != 5 or 'acwd00000001' not in ls[3] or 'asecret00001' not in ls[4]:
            failures.append('5 lines (header + 3 from the project + 1 by cwd; other project, evidence and broken JSON left out): %d' % len(ls))
        c = ls[1].split('\t')
        if len(c) != 6 or c[2] != 'a123456789' or c[3] != 'godot-3d-animator':
            failures.append('columns: %r' % c[:4])
        if any(x in ls[4] for x in inv) or '<redacted>' not in ls[4]:
            failures.append('made-up secrets (KEY=, Bearer, JWT, pass=, pwd:, token =) get sanitized')
        if '\n' in c[5] or 'key@' in ls[1]:
            failures.append('sanitized report (one line, no credentials)')
        if not ls[2].split('\t')[4].endswith('/s1/subagents/agent-a987654321.jsonl'):
            failures.append('transcript derived from session + agent_id')
        # Through the CLI: rc 0 and NOTHING on stdout/stderr, even with garbage.
        r = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), '--live', v], input='{', capture_output=True, text=True, timeout=5)
        if r.returncode != 0 or r.stdout or r.stderr:
            failures.append('CLI with garbage: rc %s, output %r' % (r.returncode, (r.stdout + r.stderr)[:80]))
        t0 = time.time()
        r = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), '--live', v], input=json.dumps(d), capture_output=True, text=True, timeout=5)
        if r.returncode != 0 or r.stdout or r.stderr or time.time() - t0 > 1.0:
            failures.append('normal CLI: rc %s, %.2f s, output %r' % (r.returncode, time.time() - t0, (r.stdout + r.stderr)[:80]))
        if oct(os.stat(os.path.join(v, 'queue-review.tsv')).st_mode & 0o777) != '0o600':
            failures.append('permissions 600')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('SELF-TEST watcher_hook: ' + ('OK' if not failures else 'FAIL: ' + '; '.join(failures)))
    return 0 if not failures else 1


class _S:
    def __init__(self, s):
        self.s = s

    def read(self):
        return self.s


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        sys.exit(selfcheck())
    try:
        main(sys.argv[1:], sys.stdin)
    except Exception:
        pass
    sys.exit(0)
