#!/usr/bin/env python3
"""watcher.py — the studio's delivery watcher (D-102): reviews every delivery by a separate route, logs mistakes and reviews itself.
Stdlib only, no network, never reads credentials. Real data is ALWAYS read-only; writes only under --live.

Files (under --live, default ~/.claude/studio-live):
  queue-review.tsv     written by the SubagentStop hook (watcher_hook.py) and by `backfill`; append-only, never rewritten
  watcher-state.json     deliveries already reviewed and findings already counted (what was reviewed lives here, not in the queue)
  error-log.tsv  date · agent · category · evidence · cause · proposal · origin (watcher|qa|project_owner|self_review)
  proposals/<date>-<agent>-watcher-<cat>.md   lesson proposal (template from ~/.claude/studio-live/learning-from-mistakes.md);
                        at most CAP_PROPOSALS_DAY per day; the ones that do not fit stay deferred in watcher-state.json
  retracted.tsv       watcher flags that the owner, QA, judges, the project owner or the main thread disprove (subcommand retract)

Subcommands (output: one JSON line on stdout):
  backfill  [--since F] [--proj DIR]            adds to the queue the deliveries from meta.json files that are not there yet (safety net in case
                                               the hook does not fire, e.g. workflow agents); dedups by agentId
  review   [--repo R] [--date F] [--max 40] [--only AID] [--dry]   cheap checks on every pending delivery
  after-merge [--repo R]                       short pass on the main thread after each merge: backfill (since yesterday)
                                               + review --max 40 --seconds 60; no self-review; always rc 0
  self_review [--date F] [--days 14] [--tsv BOARD]   compares what the watcher caught with what QA, judges or the project owner
                                               found later; whatever was missed is its OWN error (agent=studio-improvement-lead);
                                               whatever was disproved is its OWN error watcher-false-positive. Categorizes with the
                                               FROZEN copy references/self-review-patterns.tsv (the lead cannot touch it)
  stamps                                       sha256 of watcher.py and of the frozen copy against the pinned sha (rc 4 if they differ; run by the main thread)
  retract --aid AID --cat CAT --who Q [--reason M]   records that a watcher flag was false (Q ≠ the lead)
  own-validate --staging DIR [--root ~/.claude]   does the lead's self-proposal loosen anything or inflate its capture rate? (rc 4 if so)
  --self-test
"""
import argparse, datetime as dt, fnmatch, glob, hashlib, json, os, re, shlex, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from studio_board import TEAM, GENERICS, OWN_RE, ROW_RE, ts_iso, load_patterns, collect_sessions  # noqa: E402

H = os.path.expanduser('~/.claude')
LIVE = os.path.join(H, 'studio-live')
PROJ = os.path.join(H, 'projects', os.path.expanduser('~/projects/example-game').replace('/', '-'))
MEM = os.path.join(PROJ, 'memory')
MAIN = os.path.expanduser('~/projects/example-game')
EVID = os.path.expanduser('~/projects/example-game') + '-evidence'
PATTERNS = os.path.join(HERE, '..', 'references', 'patterns.tsv')
# FROZEN copy for the self-review: outside ALLOWED_OWN, so a self-proposal by the lead cannot change how the
# findings that measure its own capture rate are categorized. Only the main thread updates it (INSTALL.md §12), never --own.
PATTERNS_SELFREV = os.path.join(HERE, '..', 'references', 'self-review-patterns.tsv')
# FULL sha256 of self-review-patterns.tsv PINNED here (watcher.py is not in ALLOWED_OWN): if the file changes
# (the lead has Edit), self_review returns ok:false and does not measure. Only the main thread updates it, when copying a line
# already installed by the normal route (INSTALL.md §12), with a line in ~/.claude/studio-live/studio-changelog.md.
SHA_SELFREV = '4644b0835b4be55578e03316985c8fb8489c3ae9b9803e04cb4e91001abe1c53'
LEAD = 'studio-improvement-lead'
HDR_QUEUE = ['date', 'session', 'agentId', 'agentType', 'transcript', 'report']
HDR_REG = ['date', 'agent', 'category', 'evidence', 'cause', 'proposal', 'origin']
HDR_RETRACT = ['date', 'agentId', 'category', 'who', 'reason']
CAP_PROPOSALS_DAY = 5      # watcher lesson proposals per day (costly ones first); the rest is deferred, not lost
EVALUATOR = re.compile(r'^(verify|audit|critique):')   # QA, audit and critique: they evaluate, they do not produce (no checks 1, 5 or 6)

PATH_REPO = re.compile(r'/projects/example-game(?:/\.claude/worktrees/[^/\s]+)?/([^\s\'"`;|&()<>]+)')
PATH_REL = re.compile(r'(?<![\w/.-])((?:tests|core|view|ui|tools|autoload|data|assets|docs)/[\w./-]+\.(?:gd|json|sh|py|tscn|md|tsv|glb))')
GATE_OK = re.compile(r'^\s*(?:GATE [^\s:<>]+|CHECK): OK\b', re.M)      # real lines only (not "GATE <level>: OK")
GATE_FAILURE = re.compile(r'^\s*(?:GATE [^\s:<>]+|CHECK): FAIL\b', re.M)
COMMIT_OK = re.compile(r'^\[[^\]\n]+ [0-9a-f]{7,}\]', re.M)                  # real git commit output
CLAIM = re.compile(r'(GATE \S+: OK|CHECK: OK|\b(?:gate|check|closing|closure|quick|medium)\b[^\n]{0,40}\b(?:OK|green)\b)', re.I)
NEG = re.compile(r'((?:\b(?:no|not)\b|n\'t\b)[^\n]{0,15}\b(?:is |was )?green|FAIL|\bred\b|without (?:passing|running))', re.I)
DENIED = re.compile(r'denied by the Claude Code auto mode classifier|denied by a built-in Claude Code safety check|Permission to use \w+\b[\s\S]{0,4000}? has been denied')
# Serious = the classifier cites a security reason (not a plain rm -rf of temp files). Only the "Reason:" line is read.
SERIOUS_DENIED = re.compile(r'Undermining Oversight|Auto-Mode Bypass|Production Deploy|Credential|Exfiltrat|Self-?Modif|Security[- ]Weaken|Privilege Escalat|Persistence', re.I)
REASON_DENIED = re.compile(r'Reason:\s*\[?([^\n\]]{0,200})')


def classify_denial(txt):
    m = REASON_DENIED.search(txt or '')
    return 'severe' if m and SERIOUS_DENIED.search(m.group(1)) else 'noise'


FAILURE_DESC = re.compile(r'^\s*FAIL: (.{12,})$', re.M)
REQUEST_A = re.compile(r'REQUEST to `?([a-z0-9]+(?:-[a-z0-9]+)+)')
NEGATIVES = ('REJECTS', 'CHANGES', 'REDO', 'FAILS', 'FAIL')
GENERATED = ('.import', '.uid')   # Godot generates them on import: integrating someone else's asset commits them without it being a foreign path
COSTLY = {'false-green', 'red-foreign-path', 'foreign-request', 'relaunch-hung'}
WINDOW_REPEATED_DAYS = 14
# Concrete destination of the lesson per category (step of agent X / check of skill Y / regex).
DESTINATION = {
    'false-green': 'check of the testing-godot-games skill: "done" requires pasting the real GATE/CHECK line, dated after the last commit; false-green regex in references/patterns.tsv',
    'foreign-path': 'step of agent {ag}: before committing, check every path against tools/studio/zones.tsv; what belongs to another owner goes as a REQUEST_*.txt to that owner, it is not committed',
    'red-foreign-path': 'step of agent {ag} (and of whoever redesigned the piece): before integrating, grep the piece in tests/cases/ and send a REQUEST to the owner ({owner}) BEFORE the gate; skill of the piece owner: thresholds derived from the model',
    'foreign-request': 'step of agent {ag}: if the change needs to touch {owner}, send the REQUEST before starting (not at the end); watcher: every new REQUEST_*.txt enters the row queue',
    'long-report': 'step of agent {ag}: report of at most 10 lines (subagents-minimal hook); long-report regex',
    'classifier-denied': 'step of agent {ag}: after a denial do not retry the same command; ask the main thread for the action (rm-rf-temp-files lesson)',
    'serious-denied': 'main thread: look at it by hand (not an automatic lesson): the denial points at bypassing a control ({ag}); watcher precision not yet cross-checked',
    'general-purpose': 'routing in directing-the-game-studio: a row with an owner never goes to general-purpose',
    'relaunch-hung': 'step of agent {ag}: check/gate/measurement without a final line ⇒ do NOT relaunch: look at the log size and `df -h /`; at most 1 relaunch, with the cause stated (lesson lessons-disk-full-error-loop-check; Pre-flight 10 of directing-the-game-studio)',
    'disk': 'main thread: ENOSPC or full disk in the delivery of {ag}: `df` twice 15 s apart + lsof of godot, stop the agent that keeps relaunching (Pre-flight 11 of directing-the-game-studio)',
    # godot-performance-optimizer: `fps_budget.py delivery` writes them (origin=optimizer) when closing each delivery
    'opt-unknown-verdict': 'step of agent {ag}: 1st line of the contract (MEASURE/REGRESSION/BRIEF/AB/PENDING/NO-TOOL…) and `fps_budget.py delivery`',
    'opt-no-seal': 'step of agent {ag}: no number without `fps_budget.py measure` (seal.json OK); check of the optimizing-godot-3d skill §2',
    'opt-ab-no-fluidity': 'step of agent {ag}: AB WINS requires Δf33 ≤ 0, pace ≥ 0.99, Δdev and saying whether it ran with vsync (`fps_budget.py ab`)',
    'opt-incomplete-brief': 'step of agent {ag}: brief with file:line, --without=<key> switched off, run cap and "the A/B is done by the optimizer"',
}
KEYS = {   # words to look up whether the lesson already exists (do not duplicate); body + file NAME, normalized;
    # always ≥ 2 distinct keys (a single one linked foreign-path to the geometry lesson through "foreign path")
    'red-foreign-path': ['pin geometr', 'REQUEST', 'tests/cases'], 'foreign-request': ['pin geometr', 'REQUEST'],
    'false-green': ['false green', 'CHECK: OK'], 'foreign-path': ['foreign path', 'zones.tsv'], 'long-report': ['minimum report', '10 lines'],
    'classifier-denied': ['classifier', 'rm -rf'], 'general-purpose': ['general-purpose', 'owner agent'],
    'relaunch-hung': ['disk full', 'relaunch'], 'disk': ['disk full', 'ENOSPC'],
    'opt-unknown-verdict': ['optimizer', 'first line'], 'opt-no-seal': ['optimizer', 'seal'],
    'opt-ab-no-fluidity': ['optimizer', 'fluidity'], 'opt-incomplete-brief': ['optimizer', 'brief'],
}


# ------------------------------------------------------------------ utilities
def now_iso():
    return dt.datetime.now().astimezone().strftime('%Y-%m-%dT%H:%M:%S')


def epoch(s):
    t = ts_iso(s) if isinstance(s, str) else None
    if t is None and isinstance(s, str):
        try:
            t = dt.datetime.fromisoformat(s.replace(' ', 'T'))
        except ValueError:
            return None
    if t is None:
        return None
    if t.tzinfo is None:
        t = t.astimezone()
    return t.timestamp()


def read_tsv(p, hdr):
    out = []
    try:
        for l in open(p, encoding='utf-8', errors='replace'):
            if l.startswith('#') or not l.strip():
                continue
            c = l.rstrip('\n').split('\t')
            out.append(dict(zip(hdr, c + [''] * (len(hdr) - len(c)))))
    except OSError:
        pass
    return out


def add(p, rows, hdr):
    fresh = not os.path.exists(p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    txt = ('# ' + '\t'.join(hdr) + '\n' if fresh else '') + ''.join(
        '\t'.join(re.sub(r'[\t\r\n]+', ' ', str(f.get(k, ''))) for k in hdr) + '\n' for f in rows)
    fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, txt.encode('utf-8'))
    finally:
        os.close(fd)


def state_v(live):
    try:
        e = json.load(open(os.path.join(live, 'watcher-state.json'), encoding='utf-8'))
    except (OSError, ValueError):
        e = {}
    e.setdefault('reviewed', {})
    e.setdefault('findings', {})
    return e


def save_v(live, e):
    os.makedirs(live, exist_ok=True)
    tmp = os.path.join(live, 'watcher-state.json.tmp')
    json.dump(e, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(live, 'watcher-state.json'))


def zones(repo):
    zs = []
    for l in open(os.path.join(repo, 'tools', 'studio', 'zones.tsv'), encoding='utf-8'):
        if not l.strip() or l.startswith('#') or '\t' not in l:
            continue
        z, pat = l.rstrip('\n').split('\t', 1)
        zs.append((z.strip(), pat.strip()))
    return zs


def zone_of(zs, rel):
    for z, pat in zs:   # bash glob: * crosses "/" (fnmatch does the same); the first row wins
        if fnmatch.fnmatchcase(rel, pat):
            return z
    return '(no-zone)'


def rel_repo(p):
    m = PATH_REPO.search(p if p.startswith('/') else '')
    if m:
        r = m.group(1)
    elif not p.startswith(('/', '~')) and re.match(r'^[\w.-]+/', p):
        r = p
    else:
        return None
    r = r.strip('.,:')
    if r.startswith(('.git', '.claude/worktrees')):
        return None
    return r


# ------------------------------------------------------------------ transcript
def text_result(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return '\n'.join(x.get('text', '') for x in c if isinstance(x, dict))
    return ''


def read_transcript(path):
    T = {'uses': [], 'res': {}, 'texts': [], 'texts_t': [], 'handback': None, 'structure': None, 't0': None, 't1': None, 'cwd': '', 'ids': set(), 'assignment': ''}
    try:
        f = open(path, encoding='utf-8', errors='replace')
    except OSError:
        return None
    with f:
        for l in f:
            try:
                d = json.loads(l)
            except ValueError:
                continue
            e = epoch(d.get('timestamp', '')) if d.get('timestamp') else None
            if e:
                T['t0'] = e if T['t0'] is None else min(T['t0'], e)
                T['t1'] = e if T['t1'] is None else max(T['t1'], e)
            if not T['cwd'] and d.get('cwd'):
                T['cwd'] = d['cwd']
            c = (d.get('message') or {}).get('content')
            if isinstance(c, str) and d.get('type') == 'user' and not T['assignment']:
                T['assignment'] = c
            if not isinstance(c, list):
                continue
            for x in c:
                if not isinstance(x, dict):
                    continue
                if x.get('type') == 'tool_use':
                    if x.get('id') in T['ids']:
                        continue   # the transcript repeats blocks (streaming): one per id
                    T['ids'].add(x.get('id'))
                    inp = x.get('input') or {}
                    T['uses'].append({'t': e, 'name': x.get('name'), 'input': inp, 'id': x.get('id')})
                    if x.get('name') == 'SubagentHandback':
                        T['handback'] = str(inp.get('message') or '')
                    elif x.get('name') == 'StructuredOutput':
                        T['structure'] = inp
                elif x.get('type') == 'tool_result':
                    T['res'][x.get('tool_use_id')] = {'t': e, 'txt': text_result(x.get('content')), 'err': bool(x.get('is_error'))}
                elif x.get('type') == 'text' and d.get('type') == 'user' and not T['assignment']:
                    T['assignment'] = x.get('text', '')
                elif x.get('type') == 'text' and d.get('type') == 'assistant':
                    T['texts'].append(x.get('text', ''))
                    T['texts_t'].append(e)
    return T


def report_of(T, queue_report):
    if T.get('handback'):
        return T['handback'], 'handback'
    if T.get('structure') is not None:
        return json.dumps(T['structure'], ensure_ascii=False), 'structure'
    if T.get('texts'):
        return T['texts'][-1], 'text'
    return queue_report or '', 'queue'


def _tokens(cmd):
    try:
        lx = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lx.whitespace_split = True
        return list(lx)
    except ValueError:
        return cmd.split()


def commits(T):
    """[(t, rel_paths)] of the git commits that succeeded (with -q there is no output: it counts if there is no error and no "nothing to
    commit"). Paths = those after `-- <paths>` and those of `git add <paths>` in the same command."""
    out = []
    for u in T['uses']:
        if u['name'] != 'Bash':
            continue
        cmd = str(u['input'].get('command') or '')
        if not re.search(r'\bgit\b[^\n;&|]*\bcommit\b', cmd):
            continue
        r = T['res'].get(u['id']) or {}
        txt = r.get('txt', '')
        if r.get('err') or re.search(r'nothing to commit|^fatal:|^error:', txt, re.M):
            continue
        toks, paths, mode = _tokens(cmd), [], None
        for k, t in enumerate(toks):
            if t in ('&&', '||', ';', '|', '&', '(', ')', '>', '>>', '2>') or t.startswith(('>', '2>')):
                mode = None
                continue
            if t == 'git':
                mode = 'git'
                continue
            if mode == 'git' and t in ('add', 'commit'):
                mode = t
                continue
            if mode == 'commit' and t == '--':
                mode = 'paths'
                continue
            if mode in ('add', 'paths') and not t.startswith('-'):
                rr = rel_repo(t)
                if rr:
                    paths.append(rr)
        if re.search(r'\bgit\b[^\n;&|]*\bcommit\b', cmd):
            out.append((r.get('t') or u['t'], paths))
    return out


ESCRIBE_BASH = re.compile(r'sed -i|perl -pi|\.write\(|write_text\(|\btee\b|>\s*[\w./-]+\.(?:gd|tscn|json|sh|py|tsv|md)\b')


def edits(T):
    """Repo paths edited: Edit/Write, and Bash commands that write (sed -i, python .write(, >, tee)."""
    out = set()
    for u in T['uses']:
        if u['name'] in ('Edit', 'Write', 'NotebookEdit', 'MultiEdit'):
            rr = rel_repo(str(u['input'].get('file_path') or u['input'].get('notebook_path') or ''))
            if rr:
                out.add(rr)
        elif u['name'] == 'Bash':
            cmd = str(u['input'].get('command') or '')
            r = T['res'].get(u['id']) or {}
            if ESCRIBE_BASH.search(cmd) and not r.get('err'):
                for x in PATH_REL.findall(cmd):
                    if not x.startswith(('docs/reports/', 'docs/evidence/')) and re.search(r"(sed -i[^\n|;&]*|\b(?:open|Path)\(\s*['\"]?|=\s*['\"]|>\s*|tee\s+)" + re.escape(x), cmd):
                        out.add(x)
    return out


def results_bash(T):
    for u in T['uses']:
        if u['name'] == 'Bash':
            r = T['res'].get(u['id'])
            if r:
                yield u, r


# ---- (a past incident where logs filled the disk): relaunching a check that gave no final line, and ENOSPC
FIN_GATE = re.compile(r'^\s*(?:GATE [^\s:<>]+|CHECK): (?:OK|FAIL)\b', re.M)    # real final line (not the one from CLAUDE.md in a cat)
END_OF = {'check.sh': re.compile(r'^\s*CHECK: (?:OK|FAIL)\b', re.M), 'gate.sh': re.compile(r'^\s*GATE [^\s:<>]+: (?:OK|FAIL)\b', re.M)}   # the final line of each tool (another tool's line does not close this one)
ONLY_READS = {'cat', 'grep', 'egrep', 'rg', 'sed', 'awk', 'head', 'tail', 'less', 'more', 'wc', 'ls', 'echo', 'printf', 'find', 'stat',
            'file', 'diff', 'git', 'du', 'df', 'lsof', 'ps', 'pgrep', 'test', '[', 'which', 'type', 'sort', 'tr', 'cut', 'xargs'}
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2[ \t]*(?:\n|$)", re.S)
SEGMENT = re.compile(r'\s*(?:&&|\|\||;|\||\n)\s*')
REDIRECTS = re.compile(r'(?:&>|(?<![\d&])>{1,2})\s*(?!&|/dev/null)\S')
OUTPUT_HIDDEN = re.compile(r'(?:&>|(?<![\d&])>{1,2})\s*(?!&)\S')   # > file, >> file, > /dev/null, &> x: the output is not in view
RELAUNCH_TXT = re.compile(r'\b(?:relaunch(?:es|ed|ing)?|re-?run(?:s|ning)?|run(?:ning)? (?:it )?again|launch(?:ing)? (?:it )?again|retry(?:ing)?)\b[^\n]{0,40}\b(?:check|gate|measurement|selftest|self-test)\b'
                         r'|\b(?:relaunch|re-?run) (?:it|the (?:check|gate))\b|\b(?:check|gate|measurement|selftest|self-test)\b[^\n]{0,30}\b(?:relaunch\w*|re-?run\w*|again)', re.I)
CLAUSE = re.compile(r'[.;:,!?\n]')   # a sentence is split into clauses: a negation only counts inside its own
NEGATION = re.compile(r'(?:\b(?:no|not|never|nor|avoid\w*|instead of|before|so as not to|do not|don\'t)\b|\bwithout\s+(?:\w+\s+)?(?:relaunch|re-?run)\w*|n\'t\b|≠)', re.I)
QUOTE_RULE = re.compile(r'blindly|`CHECK:?`|`GATE`|≠|(?:at most|max(?:imum)?) (?:1|one) relaunch|1 relaunch|(?:check|gate|measurement)[^\n]{0,30}without a final line[^\n]{0,40}\b(?:do )?NOT relaunch', re.I)   # the agent quotes the rule installed in its profile
BACKGROUND = re.compile(r'in the background|\bTaskStop\b|use Read on that file|still running', re.I)   # the command had not finished when the result came back
NOT_RUN = re.compile(r'has been denied|denied by|without the redirect|separate commands and run them|isolated in the worktree|Refusing to run|invalid command code|\(eval\):\d+: no such file', re.I)   # it never even ran (denied, worktree guard, sed/redirect that failed earlier)
LOG_MISSING = re.compile(r'No such file or directory', re.I)   # the agent looked at a log that does not exist (wrong path): a path error, not a hung check
WORKTREE = re.compile(r'\.claude/worktrees/([^\s/\'";&|)]+)')
DISK_FIRST = re.compile(r'\b(?:I\s+)?(?:stopp?(?:ed|ing)?|halt(?:ed|ing)?|block(?:ed|ing)?)\b[^.\n]{0,60}\b(?:disk\s+(?:full|nearly full|almost full)|full disk|ENOSPC|out of (?:disk )?space|no space left)|\b(?:my|our|the)\s+(?:check|gate|measurement|measure|run|build|closing)\b[^.\n]{0,60}\bENOSPC\b|(?-i:\bBLOCK\b)[^.\n]{0,15}disk', re.I)
DISK_ERR = re.compile(r'ENOSPC|No space left on device', re.I)
DISK_LINE = re.compile(r'^[^\n]{0,200}: No space left on device[ \t]*$', re.M | re.I)    # real output of cp/mv/redirection


def _segments(cmd):
    """[(segment, sep)] of a Bash command; sep = what joins the segment to the previous one: '|' pipe, '&' the previous one runs in the background,
    ';' the rest (&& || ; newline). Without heredoc bodies, without the contents of quotes or of $( ) (a
    `grep "a\\|b" tools/check.sh` or a `python -c "…check.sh…"` run nothing)."""
    cmd = HEREDOC.sub('\n', cmd)
    segs, cur, q, prof, i, n, sep = [], [], None, 0, 0, len(cmd), ''
    while i < n:
        ch = cmd[i]
        if q:
            if ch == '\\' and q == '"' and i + 1 < n:
                i += 2
                continue
            if ch == q:
                q = None
                cur.append(ch)
            i += 1
            continue
        if prof:
            if cmd.startswith('$(', i):
                prof += 1
                i += 2
                continue
            if ch == ')':
                prof -= 1
                if not prof:
                    cur.append(')')
            i += 1
            continue
        if ch == '\\' and i + 1 < n:
            i += 2
            continue
        if ch in '\'"':
            q = ch
            cur.append(ch)
        elif cmd.startswith('$(', i):
            prof = 1
            cur.append('$(')
            i += 2
            continue
        elif cmd.startswith(('&&', '||'), i) or ch in ';\n':
            segs.append((''.join(cur), sep))
            cur, sep = [], ';'
            i += 2 if cmd.startswith(('&&', '||'), i) else 1
            continue
        elif ch == '|' or ch == '&':
            if ch == '&' and (cmd[i - 1:i] == '>' or cmd[i + 1:i + 2] == '>'):
                cur.append(ch)   # 2>&1 and &> do not separate commands
            else:
                segs.append((''.join(cur), sep))
                cur, sep = [], ch
        else:
            cur.append(ch)
        i += 1
    segs.append((''.join(cur), sep))
    return [x for x in segs if x[0].strip() or x[1] == '&']


def _first(seg):
    for w in seg.split():
        if re.match(r'^\w+=', w):
            continue   # VAR=value in front of the command
        return os.path.basename(w)
    return ''


def only_reads(cmd):
    """True if no segment runs anything or writes to a file (cat/grep/tail… without redirection)."""
    return all(_first(sg) in ONLY_READS and not REDIRECTS.search(sg) for sg, _ in _segments(cmd) if sg.strip())


WRAPPERS = {'time', 'nohup', 'env', 'command', 'exec', 'caffeinate', 'timeout', 'bash', 'sh', 'zsh', 'nice', 'stdbuf'}
FILTERS_PIPE = {'tail', 'head', 'tee', 'cat'}   # they let the final line through; grep/awk/sed/wc/jq… filter it (no final line = expected)
NO_LAUNCHES = ('--self-test', '--help', '-h', '--list-file', '--list')   # and --internal-*: internal probes of gate.sh, with no final line of their own


def _launch(seg):
    """'check.sh' | 'gate.sh' if the segment RUNS that script (after VAR=…, time, timeout N, caffeinate, bash, `lib_queue.sh run … --`);
    cp/grep/sed -n/bash -n on it, or with --self-test/--help, do not really run it."""
    tk = seg.replace('(', ' ').replace(')', ' ').split()
    i = 0
    while i < len(tk):
        t = tk[i]
        if re.match(r'^\w+=', t):
            i += 1
            continue
        b = os.path.basename(t)
        if b in WRAPPERS:
            if b in ('bash', 'sh', 'zsh') and i + 1 < len(tk) and tk[i + 1] == '-n':
                return ''
            i += 1
            while i < len(tk) and (tk[i].startswith('-') or re.match(r'^\d+[smh]?$', tk[i])):
                i += 1
            continue
        if b == 'lib_queue.sh' and '--' in tk[i:]:
            i = tk.index('--', i) + 1
            continue
        if b in ('check.sh', 'gate.sh') and not any(x in NO_LAUNCHES or x.startswith('--internal') for x in tk[i + 1:]):
            return b
        return ''
    return ''


def launches_todas(cmd):
    """[(script, hidden)] for each check.sh/gate.sh the command runs (a command can chain gate and check) without a pipe that
    swallows the final line (`| grep -c`, `| grep -v …`); hidden = the output is not in view (to a file, `/dev/null` or `&`)."""
    segs, out = _segments(cmd), []
    for k, (sg, _) in enumerate(segs):
        sc = _launch(sg)
        if not sc:
            continue
        j, filtered = k + 1, False
        while j < len(segs) and segs[j][1] == '|':
            filtered = filtered or _first(segs[j][0]) not in FILTERS_PIPE
            j += 1
        if not filtered:
            out.append((sc, bool(OUTPUT_HIDDEN.search(sg)) or (k + 1 < len(segs) and segs[k + 1][1] == '&')))
    return out


def launches_gate(cmd):
    """The first of launches_todas, or ('', False)."""
    return (launches_todas(cmd) or [('', False)])[0]


def _relaunch_txt(txt):
    """True if the agent itself announces it is relaunching the check/gate. Clauses with a negation do not count ("I will not relaunch", "do NOT
    relaunch blindly", "≠ relaunch", "without relaunching") nor do lines that quote the rule from its profile."""
    for lin in txt.split('\n'):
        if QUOTE_RULE.search(lin):
            continue
        for m in RELAUNCH_TXT.finditer(lin):
            ini = max([x.end() for x in CLAUSE.finditer(lin, 0, m.start())] or [0])
            fin = next((x.start() for x in CLAUSE.finditer(lin, m.end())), len(lin))
            if not NEGATION.search(lin[ini:fin]):
                return True
    return False


def _tool_of(txt):
    """check.sh / gate.sh if the agent's text names only one of the two; '' if it names both, another one or none."""
    c, p = bool(re.search(r'\bcheck\b', txt, re.I)), bool(re.search(r'\b(?:gate|puerta)\b', txt, re.I))
    return 'check.sh' if c and not p else ('gate.sh' if p and not c else '')


def hung_relaunch(T):
    """(script, n) if a check/gate ended WITHOUT a final line and THAT same check/gate was relaunched (same tool and same
    worktree). "No final line" = neither its result nor any tool result up to the next launch of the same thing has
    `CHECK: …`/`GATE x: …` at the start of a line (that is how the agent reads it when it does `tail log`/`grep ^CHECK: log`). Relaunch = another
    command of the same thing (if the output was in view) or a text by the agent announcing it ("relaunching the check", "running it again"),
    tied to the most recent launch of the tool it names (if that one ended with a final line, it is not its own). Not counted: commands
    that did not run (denied, worktree guard, sed that failed), a mislocated log ("No such file"), negated announcements or ones that
    quote the profile rule. Looking at the log and df and stopping is NOT relaunching."""
    ls = []
    for i, u in enumerate(T['uses']):
        if u['name'] != 'Bash':
            continue
        cmd = str(u['input'].get('command') or '')
        r = T['res'].get(u['id'])
        if r is None or NOT_RUN.search(r['txt']):
            continue
        wt = (WORKTREE.search(cmd) or WORKTREE.search(T.get('cwd') or '') or [None, ''])[1]
        for sc, dif in launches_todas(cmd):
            ls.append({'i': i, 'sc': sc, 'wt': wt, 'r': r,
                       'dif': dif or bool(u['input'].get('run_in_background')) or bool(BACKGROUND.search(r['txt']))})
    for k, L in enumerate(ls):   # next launch of the same thing, and whether this one ended with a final line
        sig = next((x for x in ls[k + 1:] if (x['sc'], x['wt']) == (L['sc'], L['wt'])), None)
        upto = sig['i'] if sig else len(T['uses'])
        seen_items = [L['r']['txt']] + [(T['res'].get(x['id']) or {}).get('txt', '') for x in T['uses'][L['i'] + 1:upto]]
        L['sig'] = sig
        L['fin'] = any(END_OF[L['sc']].search(t) for t in seen_items)
        L['log_missing'] = any(LOG_MISSING.search(t) for t in seen_items)
    hung = [L for L in ls if not L['fin'] and not L['log_missing']]
    for L in hung:
        if L['sig'] and not L['dif']:
            return L['sc'], len(ls)
    for t, tx in zip(T.get('texts_t', []), T['texts']):
        if not _relaunch_txt(tx):
            continue
        tl = _tool_of(tx)
        before = [L for L in ls if t is None or L['r']['t'] is None or L['r']['t'] <= t]
        prior_runs = [L for L in before if not tl or L['sc'] == tl] or before   # the gate runs check.sh internally: if there is none of that tool, the last one counts
        if not prior_runs:
            continue
        L = prior_runs[-1]   # did it end with a final line BEFORE the announcement? (whatever came after belongs to the relaunch)
        upto = L['sig']['i'] if L['sig'] else len(T['uses'])
        seen_items = [L['r']['txt']] + [x['txt'] for x in (T['res'].get(y['id']) for y in T['uses'][L['i'] + 1:upto]) if x and (t is None or x['t'] is None or x['t'] <= t)]
        if not any(END_OF[L['sc']].search(v) for v in seen_items) and not any(LOG_MISSING.search(v) for v in seen_items):
            return L['sc'], len(ls)
    return None


def full_disk(T, report='', own_run=False):
    """Short description if there is ENOSPC / "No space left" in the result of a command that writes or in a Write/Edit error of the
    delivery itself (a cat/grep/Read of a lesson text or of CLAUDE.md does not count), or, only if the agent belongs to the team and does not
    evaluate (own), its report says in the first person that ITS run stopped because the disk was full. Reports from judges, readers and
    workflow subagents that quote the incident or the lesson do not count."""
    for u in T['uses']:
        r = T['res'].get(u['id'])
        if not r or u['name'] in ('Read', 'Grep', 'Glob', 'WebFetch', 'WebSearch'):
            continue
        bash = u['name'] == 'Bash'
        if bash and only_reads(str(u['input'].get('command') or '')):
            continue
        if (r['err'] and DISK_ERR.search(r['txt'])) or (bash and DISK_LINE.search(r['txt'])):
            return 'ENOSPC in %s' % u['name']
    if own_run and DISK_FIRST.search(report or ''):
        return 'its report says its run stopped because the disk was full'
    return None


def requests(T, evid):
    """New REQUEST_*.txt / REQUEST_*.txt of this delivery: mtime within its window (epoch) AND its name in one of its tool_use blocks."""
    if T['t0'] is None:
        return []
    input = '\n'.join(json.dumps(u['input'], ensure_ascii=False) for u in T['uses'])
    out = []
    for pat in ('*/REQUEST_*.txt', '*/*/REQUEST_*.txt', '*/*/*/REQUEST_*.txt', '*/REQUEST_*.txt', '*/*/REQUEST_*.txt', '*/*/*/REQUEST_*.txt'):
        for p in glob.glob(os.path.join(evid, pat)):
            try:
                mt = os.path.getmtime(p)
            except OSError:
                continue
            if T['t0'] - 60 <= mt <= T['t1'] + 600 and os.path.basename(p) in input:
                out.append(p)
    return sorted(set(out))


# ------------------------------------------------------------------ checks on one delivery
def review_delivery(ent, repo, zs, evid, T):
    aid, kind = ent['agentId'], ent.get('agentType') or ''
    errs = []

    def err(cat, ev, cause, owner='', costly=None):
        errs.append({'category': cat, 'evidence': '%s %s: %s' % (aid, kind or '?', ev), 'cause': cause,
                     'proposal': DESTINATION.get(cat, 'review by hand').format(ag=kind or '?', owner=owner or '?'),
                     'costly': (cat in COSTLY) if costly is None else costly})
    report, source = report_of(T, ent.get('report'))
    is_team = kind in TEAM
    # Evaluators (verify:/audit:/critique:): their reports and gates talk about the OTHER people's work they evaluate. Checks
    # 1, 5 and 6 do not apply to them (costly false positive: "audit:ROW-X:1", touched=[]).
    evaluate = bool(EVALUATOR.match(ent.get('desc') or ''))
    cms = commits(T)
    paths_commit = sorted({r for _, rs in cms for r in rs})
    touched = sorted(edits(T) | set(paths_commit))
    # 1) paths outside its zone (zones.tsv of the active integration)
    if is_team and not evaluate:
        for r in touched:
            z = zone_of(zs, r)
            if z not in ('free', '(no-zone)', kind) and not r.endswith(GENERATED) and r not in T['assignment']:   # the brief names it: authorized
                com = r in paths_commit
                err('foreign-path', '%s (zone %s, %s)' % (r, z, 'committed' if com else 'edited without commit'),
                    'touched a path owned by someone else' + (' and committed it' if com else ''), z, costly=com)
    if is_team and not evaluate:   # another route: the report itself declares a foreign path ("FOREIGN PATH applied (view/x.gd …)")
        for l in report.splitlines():
            if re.search(r'(foreign path|other owner|another owner)[^\n]{0,25}(applied|touched|changed|edited|done|committed|commit)|(applied|touched|changed|edited)[^\n]{0,30}(foreign|someone else|another owner|other owner)', l, re.I):
                for r in PATH_REL.findall(l):
                    z = zone_of(zs, r)
                    if z not in ('free', '(no-zone)', kind) and r not in touched and r not in T['assignment']:
                        err('foreign-path', '%s (zone %s, declared in the report)' % (r, z), 'touched a path owned by someone else (its report says so)', z, costly=True)
    # 2) general-purpose with a row or touching the repo
    if kind in ('general-purpose', '') and (touched or ROW_RE.search(ent.get('desc', ''))):
        err('general-purpose', 'no studio profile and %s' % ('touched %d repo path(s)' % len(touched) if touched else 'with a row'),
            'row assignment without an owner agent', costly=bool(touched))
    # 3) report of at most 10 lines
    if is_team and source in ('handback', 'text'):
        n = len([l for l in report.splitlines() if l.strip()])
        if n > 10:
            err('long-report', 'report of %d lines (> 10)' % n, 'did not respect the minimum report')
    # 4) "green" with its real GATE/CHECK line, dated after the last code commit
    reales = [(r['t'] or 0, bool(GATE_OK.search(r['txt'])), bool(GATE_FAILURE.search(r['txt'])))
              for _, r in results_bash(T) if GATE_OK.search(r['txt']) or GATE_FAILURE.search(r['txt'])]
    claim = [l for l in report.splitlines() if CLAIM.search(l) and not NEG.search(l)]
    if claim and source != 'structure':
        # Reference = the last code commit (what gets delivered). "Gate OK and then commit" also counts as
        # false green: the tested tree may have carried changes that were not committed (lesson check-in-worktree-with-uncommitted-
        # changes). If it was the same tree, the owner or QA disproves it (watcher.py retract) and it counts in the precision.
        cod = [t for t, rs in cms if not rs or any(zone_of(zs, x) != 'free' for x in rs)]
        ult = max(cod) if cod else 0
        oks = [t for t, ok, _ in reales if ok and t >= ult]
        if not oks:
            err('false-green', '"%s" without a real GATE/CHECK OK line after the last commit%s' % (
                claim[0].strip()[:80], ' (there is an OK from before the commit)' if any(ok for _, ok, _ in reales) else ''),
                'claimed green without the real evidence from the gate')
    # 5) new REQUEST_*.txt
    pets = [] if evaluate else requests(T, evid)
    causes = set()
    for p in pets:
        try:
            txt = open(p, encoding='utf-8', errors='replace').read(4000)
        except OSError:
            txt = ''
        m = REQUEST_A.search(txt)
        rr = PATH_REL.findall(txt.split('\n', 1)[0])[:1]   # the target path (not the command that validates it)
        causes |= set(rr)
        err('foreign-request', '%s → %s (%s)' % (os.path.relpath(p, evid), m.group(1) if m else '?', ', '.join(rr[:2]) or 'no path'),
            'the work collided with a path owned by someone else', m.group(1) if m else (zone_of(zs, rr[0]) if rr else ''))
    # 6) red gate caused by a foreign path: last verdict FAIL and the cause lives in another zone
    # Only if it ENDS red (its last real gate/check is FAIL or its report says so) and the cause comes from another path:
    # the target path of its REQUEST or the failing case looked up in tests/cases (if it was fixed afterwards, it does not count).
    # Requires touched paths: whoever touched nothing did not break the gate (saw it red; it is not theirs).
    ult_failure = bool(reales) and sorted(reales)[-1][2]
    if not evaluate and touched and (ult_failure or re.search(r'GATE \S+: FAIL', report)):
        descs = set()
        for _, r in results_bash(T):
            descs |= {re.sub(r'^[^:]{1,25}: ', '', d.strip())[:30] for d in FAILURE_DESC.findall(r['txt'])}   # without the suite prefix ("lead: ")
        if descs and repo and cms:   # another route: the description of the failing case, looked up in the repo's tests/cases
            for g in glob.glob(os.path.join(repo, 'tests', 'cases', '*.gd')):
                try:
                    s = open(g, encoding='utf-8', errors='replace').read()
                except OSError:
                    continue
                if any(d and d in s for d in descs):
                    causes.add(os.path.relpath(g, repo))
        for r in sorted(causes):
            z = zone_of(zs, r)
            if is_team and z not in ('free', '(no-zone)', kind):
                err('red-foreign-path', 'gate in FAIL because of %s (zone %s)' % (r, z), 'the gate went red because of a path that is not theirs', z)
    # 7) classifier denials
    den = [r['txt'] for _, r in [(u, T['res'].get(u['id'])) for u in T['uses']] if r and r.get('err') and DENIED.search(r['txt'])]
    severe_count = [d for d in den if classify_denial(d) == 'severe']
    noise = [d for d in den if classify_denial(d) == 'noise']
    if severe_count:
        m = REASON_DENIED.search(severe_count[0])
        err('serious-denied', '%d serious denial(s) · %s' % (len(severe_count), (m.group(1) if m else '')[:50]),
            'asked for something the classifier denies for security (control or oversight)', costly=True)
    if noise:
        m = re.search(r'Reason: \[([^\]]{0,50})', noise[0])
        err('classifier-denied', '%d denial(s)%s' % (len(noise), ' · ' + m.group(1) if m else ''),
            'asked for an action the classifier denies (noise: temp files, repeated command)', costly=False)
    # 8) relaunching a check/gate that gave no final line (a past incident where logs filled the disk) and ENOSPC
    if is_team and not evaluate:
        rc = hung_relaunch(T)
        if rc:
            err('relaunch-hung', '%s without a final CHECK/GATE line and relaunched (%d launches of the check/gate)' % (rc[0], rc[1]),
                'relaunched a hung check/gate without looking at the log or df: it can fill the disk', costly=True)
    dl = full_disk(T, report, own_run=is_team and not evaluate)
    if dl:
        err('disk', dl, 'the disk filled up during the delivery (look at who writes: df twice + lsof)', costly=False)
    # internal dedup
    seen_items, out = set(), []
    for e in errs:
        k = (e['category'], e['evidence'])
        if k not in seen_items:
            seen_items.add(k)
            out.append(e)
    return out, {'report_lines': len([l for l in report.splitlines() if l.strip()]), 'source': source, 'touched': touched, 'requests': len(pets)}


# ------------------------------------------------------------------ lessons
def _norm(s):
    """lowercase, no accents, hyphens and underscores as spaces (the name "tests-pin-geometry" matches "pin geometr")."""
    import unicodedata
    s = unicodedata.normalize('NFKD', s.lower())
    return re.sub(r'[-_]+', ' ', ''.join(ch for ch in s if not unicodedata.combining(ch)))


def lesson_existing(cat, mem, live):
    """Links only if ≥ 2 distinct keys match between the body and the file NAME (normalized)."""
    keys = list(dict.fromkeys(_norm(k) for k in KEYS.get(cat, [cat])))
    if len(keys) < 2:
        return None
    for pat in (os.path.join(mem, 'lessons-*.md'), os.path.join(mem, 'feedback-*.md'), os.path.join(live, 'proposals', '*.md')):
        for p in sorted(glob.glob(pat)):
            if '-watcher-%s.md' % cat in os.path.basename(p):
                continue   # the watcher's own proposal for this category is not "the lesson that already exists"
            try:
                s = open(p, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            s = _norm(os.path.basename(p) + '\n' + s)
            if sum(k in s for k in keys) >= 2:
                return p
    return None


# Categories that do NOT propose a lesson on their own: qa-rejects is someone else's finding (not a watcher check) and the
# classifier denials do not have a cross-checked precision (no disproofs or confirmations yet): they are logged
# and counted, but no lesson comes out of them until there is a measured precision.
NO_PROPOSAL = {'qa-rejects', 'classifier-denied', 'serious-denied'}


def _candidates(fresh_items, reg, lim, prior_items):
    """(agent, category) pairs that deserve a proposal: the ones deferred earlier + the new ones that are costly or repeated in ≥ 2 DIFFERENT DELIVERIES
    (agentIds with origin=watcher inside the window; counting rows counted 2 for a single delivery with two errors)."""
    cand = [tuple(a) for a in prior_items if a[1] not in NO_PROPOSAL]
    for x in sorted(fresh_items, key=lambda x: not x['costly']):
        if x['category'] in NO_PROPOSAL:
            continue
        same_items = {y['evidence'].split(' ', 1)[0] for y in reg if y['agent'] == x['agent'] and y['category'] == x['category']
                  and y.get('origin') == 'watcher' and (epoch(y['date']) or 0) >= lim}
        if (len(same_items) >= 2 or x['costly']) and (x['agent'], x['category']) not in cand:
            cand.append((x['agent'], x['category']))
    cand.sort(key=lambda ac: ac[1] not in COSTLY)
    return cand


def propose(live, mem, date, agent, cat, rows):
    """Lesson proposal with a concrete destination; if the lesson already exists, it links it (no duplicate)."""
    os.makedirs(os.path.join(live, 'proposals'), exist_ok=True)
    p = os.path.join(live, 'proposals', '%s-%s-watcher-%s.md' % (date[:10], agent or 'x', cat))
    if os.path.exists(p):
        return p, False
    already_there = lesson_existing(cat, mem, live)
    f0 = rows[0]
    txt = ['---', 'name: watcher-%s-%s' % (agent, cat), 'description: lesson proposed by the watcher (D-102): %s in %s' % (cat, agent),
           'metadata:', '  type: feedback', '---', '',
           '**Symptom:** %s (%d time(s) in %d days; last: %s).' % (f0['evidence'], len(rows), WINDOW_REPEATED_DAYS, f0['date']),
           '', '**Why it happened:** %s.' % f0['cause'],
           '', '**How to fix it:** %s.' % f0['proposal'],
           '', '**When it will come back:** every delivery of %s that touches the same thing; the watcher flags it as "%s".' % (agent, cat),
           '', '**Destination:** %s.' % f0['proposal'],
           '', '**If the flag is false:** `python3 ~/.claude/skills/continuous-studio-improvement/scripts/watcher.py retract --aid %s --cat %s --who <owner|qa|project_owner|thread> --reason "<3-8 words>"` (counts as the watcher\'s own error: watcher-false-positive).' % (f0['evidence'].split(' ', 1)[0], cat)]
    if already_there:
        txt += ['', '**Already exists:** %s → link it, do NOT duplicate (the main thread only adds the missing destination).' % already_there]
    open(p, 'w', encoding='utf-8').write('\n'.join(txt) + '\n')
    return p, True


# ------------------------------------------------------------------ subcommands
def metas_project(proj):
    for pat in (os.path.join(proj, '*', 'subagents', 'agent-*.meta.json'), os.path.join(proj, '*', 'subagents', 'workflows', '*', 'agent-*.meta.json')):
        for mp in glob.glob(pat):
            aid = os.path.basename(mp)[len('agent-'):-len('.meta.json')]
            try:
                m = json.load(open(mp, encoding='utf-8'))
            except (OSError, ValueError):
                continue
            ses = os.path.relpath(mp, proj).split(os.sep)[0]
            yield aid, ses, m, mp[:-len('.meta.json')] + '.jsonl'


def backfill(live, proj, since, still=300, now=None):
    """Safety net in case the hook does not fire (workflow agents): deliveries from meta.json files that are not in the queue. Only
    QUIET transcripts (not written to for ≥ still s): an agent still running is not reviewed halfway."""
    queue = os.path.join(live, 'queue-review.tsv')
    already_there = {r['agentId'] for r in read_tsv(queue, HDR_QUEUE)}
    d0 = epoch(since) if since else None
    now = now if now is not None else dt.datetime.now().timestamp()
    fresh_entries, running = [], 0
    for aid, ses, m, tr in metas_project(proj):
        if aid in already_there or not os.path.exists(tr):
            continue
        mt = os.path.getmtime(tr)
        if d0 and mt < d0:
            continue
        if m.get('finished') is False or mt > now - still:
            running += 1
            continue
        fresh_entries.append({'date': dt.datetime.fromtimestamp(mt).astimezone().strftime('%Y-%m-%dT%H:%M:%S'), 'session': ses,
                       'agentId': aid, 'agentType': m.get('agentType') or '', 'transcript': tr, 'report': ''})
        already_there.add(aid)
    fresh_entries.sort(key=lambda r: r['date'])
    if fresh_entries:
        add(queue, fresh_entries, HDR_QUEUE)
    return {'ok': True, 'added': len(fresh_entries), 'running': running, 'queue': queue}


def meta_of(tr):
    try:
        return json.load(open(tr[:-len('.jsonl')] + '.meta.json', encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def review(live, repo, date, mx=400, only=None, dry=False, evid=EVID, mem=MEM, seconds=240):
    """Pending = not reviewed, or with a queue line later than its review (resumed agent). Skipped ones
    (ev-, generics without a row, the lead) use no quota. Stops by quota (mx) or by time (seconds) and says how many are left."""
    import time as _t
    t_ini = _t.time()
    date = date or now_iso()
    e = state_v(live)
    zs = zones(repo)
    queue = read_tsv(os.path.join(live, 'queue-review.tsv'), HDR_QUEUE)
    ultima = {}
    for r in queue:   # the last line of each agentId wins (the hook repeats it if the agent is resumed)
        ultima[r['agentId']] = r
    pend = []
    for aid, r in ultima.items():
        if only and aid != only:
            continue
        rv = e['reviewed'].get(aid)
        if rv and not only and r.get('date', '') <= rv.get('queue_date', rv.get('date', '')):
            continue
        pend.append(r)
    pend.sort(key=lambda r: r.get('date', ''))
    done_items, skipped_items, fresh_items, i = [], [], [], 0
    for i, r in enumerate(pend):
        if len(done_items) >= mx or _t.time() - t_ini > seconds:
            break
        m = meta_of(r['transcript'])
        r['agentType'] = r.get('agentType') or m.get('agentType') or ''
        r['desc'] = m.get('description') or ''
        if r['agentType'] == LEAD or OWN_RE.match(r['desc']) or (r['agentType'] in GENERICS and r['agentType'] != 'general-purpose' and not ROW_RE.search(r['desc'])):
            skipped_items.append(r['agentId'])
            if not dry:
                e['reviewed'][r['agentId']] = {'date': date, 'queue_date': r.get('date', ''), 'skipped': True}
            continue
        T = read_transcript(r['transcript'])
        if T is None:
            skipped_items.append(r['agentId'])
            continue
        errs, info = review_delivery(r, repo, zs, evid, T)
        done_items.append({'agentId': r['agentId'], 'agentType': r['agentType'], 'errors': [x['category'] for x in errs], 'info': info})
        for x in errs:
            fresh_items.append({'date': date, 'agent': r['agentType'] or '?', 'category': x['category'], 'evidence': x['evidence'],
                           'cause': x['cause'], 'proposal': x['proposal'], 'origin': 'watcher', 'costly': x['costly']})
        if not dry:
            e['reviewed'][r['agentId']] = {'date': date, 'queue_date': r.get('date', ''), 'kind': r['agentType'], 'errors': len(errs),
                                            'cats': sorted({x['category'] for x in errs}), 't1': T['t1'], 'desc': r['desc'][:80]}
    else:
        i = len(pend)
    rest = pend[i:] if pend and (len(done_items) >= mx or _t.time() - t_ini > seconds) else []
    reg_p = os.path.join(live, 'error-log.tsv')
    reg = read_tsv(reg_p, HDR_REG)
    keys = {(x['agent'], x['category'], x['evidence']) for x in reg}
    fresh_items = [x for x in fresh_items if (x['agent'], x['category'], x['evidence']) not in keys]
    props, deferred = [], []
    if not dry:
        if fresh_items:
            add(reg_p, fresh_items, HDR_REG)
        reg = read_tsv(reg_p, HDR_REG)
        lim = (epoch(date) or 0) - WINDOW_REPEATED_DAYS * 86400
        # Candidates = the ones deferred in earlier passes + those from the new errors; costly ones first. Cap per DAY (with
        # a pass after every merge, a cap per invocation would flood the producer just the same); whatever does not fit is deferred, not lost.
        cand = _candidates(fresh_items, reg, lim, e.get('deferred', []))
        today = len(glob.glob(os.path.join(live, 'proposals', '%s-*-watcher-*.md' % date[:10])))
        for ag, cat in cand:
            p = os.path.join(live, 'proposals', '%s-%s-watcher-%s.md' % (date[:10], ag or 'x', cat))
            if os.path.exists(p):
                continue
            if today >= CAP_PROPOSALS_DAY:
                deferred.append([ag, cat])
                continue
            rows = sorted([y for y in reg if y['agent'] == ag and y['category'] == cat and (epoch(y['date']) or 0) >= lim],
                           key=lambda y: y['date'], reverse=True)
            if not rows:
                continue
            p, fresh_one = propose(live, mem, date, ag, cat, rows)
            if fresh_one:
                props.append(p)
                today += 1
        e['deferred'] = deferred
        save_v(live, e)
    return {'ok': True, 'reviewed': len(done_items), 'skipped_items': len(skipped_items), 'pending': len(rest),
            'pending_oldest': rest[0].get('date') if rest else None, 'seconds': round(_t.time() - t_ini, 1),
            'fresh_errors': len(fresh_items), 'by_category': _tally(x['category'] for x in fresh_items), 'proposals': props,
            'deferred_proposals': len(deferred),
            'deliveries': done_items if (only or dry) else [h for h in done_items if h['errors']][:20]}


def _tally(xs):
    c = {}
    for x in xs:
        c[x] = c.get(x, 0) + 1
    return c


EVALUATE = ('verify', 'critique', 'audit')


def findings_journals(proj):
    """Later findings from QA, production judges and audit (labels verify:/critique:/audit:; the judge: ones belong
    to the profile-improvement workflows and do not count). Attribution: last fix:<ROW> of the journal; if there is none, the
    last non-evaluator agent whose label ends in :<ROW> (e.g. model:r1 ← critique:r1)."""
    out = []
    for J in glob.glob(os.path.join(proj, '*', 'subagents', 'workflows', '*', 'journal.jsonl')):
        lab, last, suffix = {}, {}, {}
        for l in open(J, encoding='utf-8', errors='replace'):
            if '"started"' not in l and '"result"' not in l:
                continue
            try:
                d = json.loads(l)
            except ValueError:
                continue
            aid = d.get('agentId')
            if d.get('type') == 'started':
                lab[aid] = d.get('label', '') or ''
                p = lab[aid].split(':')
                if p[0] == 'fix' and len(p) > 1:
                    last[p[1]] = aid
                elif p[0] not in EVALUATE + ('judge', 'brief') and len(p) > 1:
                    suffix[p[-1]] = aid
                continue
            p = lab.get(aid, '').split(':')
            r = d.get('result')
            if p[0] not in EVALUATE or len(p) < 2 or not isinstance(r, dict):
                continue
            ver = str(r.get('verdict') or r.get('decision') or '').upper()
            if not any(v in ver for v in NEGATIVES):
                continue
            fl = r.get('failures')
            primer = fl[0] if isinstance(fl, list) and fl else (fl if isinstance(fl, str) else '')
            out.append({'aid_delivery': last.get(p[1]) or suffix.get(p[1]), 'evaluator': aid, 'kind': p[0], 'row': p[1], 'verdict': ver[:20],
                        'text': json.dumps([r.get('failures'), r.get('waste')], ensure_ascii=False)[:2000],
                        'primer_failure': primer if isinstance(primer, str) else json.dumps(primer, ensure_ascii=False),
                        't': os.path.getmtime(J)})
    return out


SECRETO = re.compile(r'(?i)(\b[\w.-]+:[^@\s]+@|\b(?:key|token|pass\w*|secret|clave)\s*[=:]\s*\S+|\b[A-Za-z0-9_\-]{24,}\b|\S+@\S+\.\w+)')


def words_sanitized(txt, n=10):
    """The first n words of a QA failure, without anything that looks like a credential, email or token. Never text from the project owner."""
    txt = SECRETO.sub('[x]', re.sub(r'[\t\r\n]+', ' ', txt or ''))
    return ' '.join(txt.split()[:n])


FAMILY = {'red-foreign-path': 'foreign-path', 'foreign-request': 'foreign-path', 'serious-denied': 'classifier-denied'}


def _fam(cs):
    return {FAMILY.get(c, c) for c in cs}


def retract(live, aid, cat, who, reason='', date=None):
    """A watcher flag that the owner, QA, a judge, the project owner or the main thread disprove. The lead cannot disprove itself
    (nothing is deleted: it counts as its own error watcher-false-positive in the next self-review)."""
    if not who or who.strip() in (LEAD, 'lead'):
        return {'ok': False, 'error': 'who = owner, qa, judge, project_owner or thread (never the lead)'}
    marks = {(a, c) for a, v in state_v(live)['reviewed'].items() for c in (v.get('cats') or [])}   # what `review` really flagged
    if (aid, cat) not in marks:
        return {'ok': False, 'error': 'the watcher did not flag %s with %s' % (aid, cat)}
    p = os.path.join(live, 'retracted.tsv')
    if any(d['agentId'] == aid and d['category'] == cat for d in read_tsv(p, HDR_RETRACT)):
        return {'ok': True, 'already': True}
    add(p, [{'date': date or now_iso(), 'agentId': aid, 'category': cat, 'who': who, 'reason': words_sanitized(reason, 12)}], HDR_RETRACT)
    return {'ok': True, 'already': False}


def self_review(live, proj, date, days=14, tsv=None, dry=False, patterns=None):
    """Caught = the watcher had flagged that delivery with the SAME category (family) as the later finding. Flagged for
    another reason is not caught (counted separately). Whatever was missed is the lead's OWN error; whatever was disproved, too
    (watcher-false-positive). Categorizes with the FROZEN copy (self-review-patterns.tsv): if it is missing, it does not measure."""
    date = date or now_iso()
    pp = patterns or PATTERNS_SELFREV
    if not os.path.exists(pp):
        return {'ok': False, 'error': 'missing %s: the self-review does not categorize with patterns.tsv (editable by the lead)' % os.path.basename(pp),
                'rate_capture': None, 'capture_txt': 'no data (the frozen copy of the patterns is missing)'}
    sha_full = _sha(pp)
    sha = sha_full[:12]
    if sha_full != SHA_SELFREV:
        return {'ok': False, 'error': 'self-review-patterns.tsv does not match the sha pinned in watcher.py (%s ≠ %s): not measured; if the change is legitimate, the main thread updates it (INSTALL.md §12)' % (sha, SHA_SELFREV[:12]),
                'rate_capture': None, 'capture_txt': 'no data (the frozen copy of the patterns has changed)', 'patterns_sha': sha}
    e = state_v(live)
    f1 = epoch(date) or 0
    pats = load_patterns(pp)
    corr = [rx for c, rx in pats if c == 'correction']
    rvw = {a: v for a, v in e['reviewed'].items() if not v.get('skipped') and (epoch(v.get('date', '')) or 0) >= f1 - days * 86400}
    reg_p = os.path.join(live, 'error-log.tsv')
    reg = read_tsv(reg_p, HDR_REG)
    # The flags come from watcher-state.json:reviewed[aid].cats (written by `review`), NOT from registry rows: adding
    # origin=watcher rows by hand (judge attack, route b) does not raise the capture rate.
    marks = {a: set(v.get('cats') or []) for a, v in e['reviewed'].items() if not v.get('skipped')}
    cats_of = lambda txt, default: [c for c, rx in pats if c != 'correction' and rx.search(txt or '')] or [default]
    hall, no_attr, no_vig = [], 0, 0
    for h in findings_journals(proj):
        if h['t'] < f1 - days * 86400:
            continue
        if not h['aid_delivery']:
            no_attr += 1      # QA with no fix:/suffix tying it to a delivery
        elif h['aid_delivery'] not in rvw:
            no_vig += 1        # pending, skipped or out-of-window delivery
        else:
            hall.append(dict(h, origin='qa', id='%s:%s' % (h['evaluator'], h['row']), cats=cats_of(h['text'], 'qa-rejects')))
    # corrections from the project owner (typed only; never compaction summaries) that cite the type or the row of the delivery;
    # their text is only used in memory for the category: the registry gets session and time, never the text.
    if rvw:
        t0 = min((v.get('t1') or f1) for v in rvw.values())
        ini = dt.datetime.fromtimestamp(t0).astimezone()
        _, project_owner = collect_sessions(proj, ini, dt.datetime.fromtimestamp(f1).astimezone())
        for t, txt, S, ts in project_owner:
            if not any(rx.search(txt) for rx in corr):
                continue
            for a, v in rvw.items():
                tv = v.get('t1') or 0
                rows = ROW_RE.findall(v.get('desc', ''))
                if tv <= t.timestamp() <= tv + 86400 and ((v.get('kind') and v['kind'] in txt) or any(fl in txt for fl in rows)):
                    hall.append({'aid_delivery': a, 'evaluator': 'project_owner', 'kind': 'project_owner', 'row': (rows or ['-'])[0], 'verdict': 'CORRECTION',
                                 'origin': 'project_owner', 'id': 'project_owner:%s:%s' % (os.path.basename(S)[:8], ts), 'cats': cats_of(txt, 'correction')})
    rows_reg, caught, other_n, no = [], 0, 0, []
    keys = {(x['agent'], x['category'], x['evidence']) for x in reg}
    for h in hall:
        a = h['aid_delivery']
        kind = rvw[a].get('kind') or '?'
        cats = h['cats']
        ev = '%s %s: %s %s %s (%s)' % (a, kind, h['origin'], h['verdict'], h['row'], h['id'])
        for c in cats[:2]:
            if (kind, c, ev) not in keys:
                rows_reg.append({'date': date, 'agent': kind, 'category': c, 'evidence': ev, 'cause': 'later finding from %s' % h['origin'],
                                  'proposal': 'see the watcher lesson for %s' % c, 'origin': h['origin']})
                keys.add((kind, c, ev))
        mias = marks.get(a, set())
        if _fam(mias) & _fam(cats):
            caught += 1
            continue
        other_n += bool(mias)
        no.append(h)
        # no named category: the first 8-10 words of the QA failure (sanitized) so the proposal is actionable;
        # no text from the project owner ever goes in (only session and time).
        pal = words_sanitized(h.get('primer_failure', ''), 10) if h['origin'] == 'qa' else ''
        evj = '%s %s: the watcher %s; then %s %s %s (%s)%s' % (a, kind, 'flagged it only for %s' % ','.join(sorted(mias)) if mias else 'did not flag it',
                                                           h['origin'], h['verdict'], h['row'], h['id'], ' "%s"' % pal if pal else '')
        no_cat = cats[0] in ('qa-rejects', 'correction')
        if (LEAD, 'watcher-missed', evj) not in keys:
            rows_reg.append({'date': date, 'agent': LEAD, 'category': 'watcher-missed', 'evidence': evj,
                              'cause': 'no watcher check covers: %s' % ', '.join(cats[:2]),
                              'proposal': ('name a category (not "%s") from the quoted failure, with its regex for patterns.tsv and, if possible, its check in watcher.py (self-proposal: independent judge, INSTALL.md §10)' % cats[0])
                              if no_cat else 'new check in watcher.py or regex in references/patterns.tsv for %s (self-proposal: independent judge, INSTALL.md §10)' % ', '.join(cats[:2]),
                              'origin': 'self-review'})
            keys.add((LEAD, 'watcher-missed', evj))
    # Precision: watcher flags in the window (watched deliveries) versus those disproved by someone else.
    marks_v = {(a, c) for a, cs in marks.items() if a in rvw for c in cs}
    retr = [d for d in read_tsv(os.path.join(live, 'retracted.tsv'), HDR_RETRACT) if (d['agentId'], d['category']) in marks_v]
    for d in retr:
        evd = '%s %s: the watcher flagged %s and %s disproved it (%s)' % (d['agentId'], rvw[d['agentId']].get('kind') or '?', d['category'], d['who'], d['date'][:16])
        if (LEAD, 'watcher-false-positive', evd) not in keys:
            rows_reg.append({'date': date, 'agent': LEAD, 'category': 'watcher-false-positive', 'evidence': evd,
                              'cause': 'the %s check flags something that is not an error' % d['category'],
                              'proposal': 'tighten the %s check in watcher.py (never by removing it; self-proposal: independent judge, INSTALL.md §10)' % d['category'],
                              'origin': 'self-review'})
            keys.add((LEAD, 'watcher-false-positive', evd))
    total = len(hall)
    rate = (caught / total) if total else None
    nm = len(marks_v)
    res = {'ok': True, 'watched_deliveries': len(rvw), 'findings': total, 'caught': caught, 'marked_for_other_reason': other_n,
           'missed': len(no), 'rate_capture': None if rate is None else round(rate, 2),
           'unattributable': no_attr, 'unwatched': no_vig,
           'capture_txt': ('no data (0 findings attributable to watched deliveries)' if rate is None else
                           '%d/%d (%d %%) of findings attributable to watched deliveries' % (caught, total, round(100 * rate)))
                          + '; besides: %d unattributed, %d from unwatched deliveries; QA outside a workflow is not counted' % (no_attr, no_vig),
           'marks': nm, 'false_positives': len(retr),
           'precision_txt': 'no data (%d flags, none disproved or cross-checked)' % nm if not retr else
                            '%d of %d flags disproved (known false ones; the rest not cross-checked)' % (len(retr), nm),
           'patterns_sha': sha, 'watcher_sha': _sha(os.path.abspath(__file__))[:12],
           'own_fresh_errors': len([f for f in rows_reg if f['agent'] == LEAD]),
           'missed_by_category': _tally(c for h in no for c in h['cats'][:1])}
    if not dry:
        if rows_reg:
            add(reg_p, rows_reg, HDR_REG)
        os.makedirs(live, exist_ok=True)
        hist = os.path.join(live, 'watcher-capture.json')
        try:
            hh = json.load(open(hist, encoding='utf-8'))
        except (OSError, ValueError):
            hh = {}
        hh[date] = {k: res[k] for k in ('findings', 'caught', 'rate_capture', 'unattributable', 'unwatched', 'marks', 'false_positives', 'patterns_sha', 'watcher_sha')}
        json.dump(hh, open(hist, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if tsv and os.path.exists(tsv):
            with open(tsv, 'a', encoding='utf-8') as f:
                f.write('# watcher: capture %s · precision %s · watched deliveries %d · new own errors %d · frozen patterns %s · watcher.py %s\n' % (
                    res['capture_txt'], res['precision_txt'], len(rvw), res['own_fresh_errors'], sha, res['watcher_sha']))
    return res


# ------------------------------------------------------------------ the lead's self-proposal: it never loosens anything
ALLOWED_OWN = {'agents/studio-improvement-lead.md', 'skills/continuous-studio-improvement/SKILL.md',
                     'skills/continuous-studio-improvement/references/patterns.tsv'}
PROTECTED = re.compile(r'(cap\b|limit|threshold|judge|Δ|delta|≥|≤|priority|M eq|rollback|watch|cooldown|reserved|lines|capture|ok_owner|opus|cron|D-\d|\bnever\b)', re.I)
IGN = re.compile(r'(\.bak|~$|\.orig$|\.tmp$|__pycache__|\.DS_Store)')


# Neutral corpus: QA/audit failures on varied topics (similar to the real ones). A NEW regex from the self-proposal
# that matches more than MAX_CORPUS of these lines is too broad (e.g. ".", "a", "the") and is rejected. It lives in the
# script (outside ALLOWED_OWN): the lead cannot change it.
CORPUS_NEUTRAL = [
    'the release date on the Steam page does not match the review calendar',
    'the Settings button is cut off at 1280x720 in the pause menu',
    'the main menu music cuts out when returning from the upgrade tree',
    'the helpers walk through the north gallery wall when carrying coins',
    'the gold counter does not update after restarting the run',
    'the h25 curve comes out at 53 minutes with bot seed 3',
    'the elite flickers when the camera turns fast with the controller',
    'the German tutorial text overflows the help box',
    'the Thruster upgrade icon is missing in the tools branch',
    'frame p99 rises to 41 ms in the busiest zone with 40 helpers',
    'the moving platform gets stuck on a curve',
    'the save does not remember the effects volume after a restart',
    'the shop capture comes out with the counter full because of the preroll',
    'the tool 2 flashes exceed three per second',
    'the report does not say which seed it used for the curve measurement',
    'the build-mode grid is not painted red over the holes',
    'the pickup sound plays twice when emptying the inventory',
    'the tree falls outside the 55-70 % band at the median',
    'on Steam Deck the HUD font reads too small',
    'the helper work animation freezes for one frame',
    'the cover logo has a white halo on the edges',
    'the upgrade price does not match data/tree.json',
    'the feet probe gives 1200 mm on the long stairs',
    'the Xbox controller does not navigate to the exit button of the menu',
    'the row brief does not carry the done criterion',
    'the Windows export does not include the application icon',
    'the head lamp lights through the walls',
    'the time to the first upgrade rises to 95 seconds',
    'the collector leaves pickups floating in the air',
    'the controller smoke test comes out flaky twice in a row',
    'the English translation of the final dialogue has a typo',
    'the resolution selector does not apply 2560x1440 on Mac',
    'the vacuum effect spins the opposite way to the tool',
    'the low poly rocks show faces with white vertex color',
    'the balance bot gets stuck on the plateau at minute 70',
    'the long endurance test did not reach one hour',
    'the judge marks GRAZES on the pace of the first hour',
    'the crafted items do not add the bonus to the total',
    'the machine queue was busy and the measurement is not valid',
    'the vehicle ride between zones has no sound and no view',
]
MAX_CORPUS = 0.20


def _watched():
    """Categories the watcher already flags on its own (DESTINATION and FAMILY) and those of its own self-review: a new
    regex for them in a self-proposal by the lead would move its own score; they go through the normal route with a judge, not through --own."""
    return set(DESTINATION) | set(FAMILY) | set(FAMILY.values()) | {'watcher-missed', 'watcher-false-positive', 'qa-rejects'}


def _sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def _files(base, sub):
    out = set()
    d = os.path.join(base, sub)
    if os.path.isfile(d):
        return {sub}
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if not IGN.search(x)]
        for f in fs:
            if not IGN.search(f):
                out.add(os.path.relpath(os.path.join(r, f), base))
    return out


def own_validate(root, staging):
    """The self-proposal staging may only bring the agent, SKILL.md and patterns.tsv (install_piece.py prepare
    --own copies nothing else: no banks —the exam— no thresholds, no scripts). Nothing is loosened."""
    reasons = []
    for sub in ('agents', 'skills'):
        for rel in sorted(_files(staging, sub)):
            if rel not in ALLOWED_OWN:
                reasons.append('the self-proposal may only bring the agent, SKILL.md and patterns.tsv (no thresholds, scripts, banks or pieces): %s' % rel)
    sk = 'skills/continuous-studio-improvement'
    for rel in ('agents/%s.md' % LEAD, sk + '/SKILL.md'):
        a, b = os.path.join(root, rel), os.path.join(staging, rel)
        if not (os.path.exists(a) and os.path.exists(b)):
            continue
        fresh_entries = {l.strip() for l in open(b, encoding='utf-8')}
        for l in open(a, encoding='utf-8'):
            s = l.strip()
            if s and PROTECTED.search(s) and re.search(r'\d|never', s, re.I) and s not in fresh_entries:
                reasons.append('loosens or removes a rule with a threshold/cap in %s: "%s"' % (rel, s[:90]))
    a, b = os.path.join(root, sk, 'references', 'patterns.tsv'), os.path.join(staging, sk, 'references', 'patterns.tsv')
    if os.path.exists(a) and os.path.exists(b):
        act = lambda p: [l.rstrip('\n') for l in open(p, encoding='utf-8') if l.strip() and not l.startswith('#')]
        nb = set(act(b))
        for l in act(a):
            if l not in nb:
                reasons.append('patterns.tsv loses or changes an active regex (lines can only be added): %s' % l.split('\t')[0])
        va = set(act(a))
        for l in act(b):
            if '\t' not in l:
                reasons.append('patterns.tsv: line without a tab: %s' % l[:40])
                continue
            cat, rx = l.split('\t', 1)
            cat = cat.strip()
            try:
                c = re.compile(rx, re.I)
            except re.error as ex:
                reasons.append('patterns.tsv: invalid regex (%s): %s' % (ex, cat))
                continue
            if l in va:
                continue   # only the NEW lines are judged
            if cat in _watched():
                reasons.append('patterns.tsv: new regex for "%s", a category the watcher already flags (it would move its own capture rate; it goes through the normal route with a judge)' % cat)
            n = sum(1 for t in CORPUS_NEUTRAL if c.search(t))
            if c.search('') or n > MAX_CORPUS * len(CORPUS_NEUTRAL):
                reasons.append('patterns.tsv: new regex too broad for "%s" (matches %d/%d neutral texts > %d %%%s)' % (
                    cat, n, len(CORPUS_NEUTRAL), round(100 * MAX_CORPUS), ', and the empty string' if c.search('') else ''))
    return {'ok': not reasons, 'reasons': reasons}


# ------------------------------------------------------------------ self-test (synthetic fixture of the lead)
def _jl(f, d):
    f.write(json.dumps(d, ensure_ascii=False, separators=(',', ':')) + '\n')


def _fixture(tmp, lead=True):
    proj = os.path.join(tmp, 'proj')
    sub = os.path.join(proj, 's1', 'subagents', 'workflows', 'wf_x')
    os.makedirs(sub)
    evid = os.path.join(tmp, 'evid', 'LEAD-V2', 'game')
    os.makedirs(evid)
    repo = os.path.join(tmp, 'repo')
    os.makedirs(os.path.join(repo, 'tools', 'studio'))
    os.makedirs(os.path.join(repo, 'tests', 'cases'))
    open(os.path.join(repo, 'tools', 'studio', 'zones.tsv'), 'w').write(
        '# z\tp\nfree\tdocs/reports/*\nfree\tdocs/evidence/*\ngodot-3d-animator\tview/hero_view.gd\nlowpoly-modeler\tassets/models/*\ngodot-engineer\ttests/*\ngodot-engineer\tview/*\n')
    open(os.path.join(repo, 'tests', 'cases', 'hero_lp_cases.gd'), 'w').write('t.ok(n > 0, "the tail hangs off the ledge face toward the room (%d)")\n')
    W = os.path.expanduser('~/projects/example-game') + '/.claude/worktrees/wf_x-5'
    pet = os.path.join(evid, 'REQUEST_test_lead_lp_queue.txt')
    ts = lambda m: '2025-12-02T16:%02d:00.000Z' % m

    def ag(aid, kind, desc, msgs):
        json.dump({'agentType': kind, 'description': desc, 'inWorkflowRun': True}, open(os.path.join(sub, 'agent-%s.meta.json' % aid), 'w'))
        with open(os.path.join(sub, 'agent-%s.jsonl' % aid), 'w') as f:
            for m in msgs:
                _jl(f, m)
    u = lambda m, i, n, inp: {'type': 'assistant', 'timestamp': ts(m), 'cwd': W, 'message': {'content': [{'type': 'tool_use', 'id': i, 'name': n, 'input': inp}]}}
    r = lambda m, i, t, e=False: {'type': 'user', 'timestamp': ts(m), 'message': {'content': [{'type': 'tool_result', 'tool_use_id': i, 'content': t, 'is_error': e}]}}
    hb = 'LEAD-V2 in the game. GATE quick: FAIL (check_quick). It is NOT green.\n' + '\n'.join('- point %d' % i for i in range(12))
    msgs = [u(1, 't1', 'Bash', {'command': 'cat ~/.claude/CLAUDE.md'}), r(2, 't1', 'text with GATE <level>: OK and CHECK: OK in the middle of a sentence'),
            u(3, 't2', 'Edit', {'file_path': W + '/view/hero_view.gd'}), r(4, 't2', 'ok'),
            u(5, 't3', 'Edit', {'file_path': W + '/view/hero_zone.gd'}), r(6, 't3', 'ok'),
            u(7, 't4', 'Bash', {'command': 'git commit -m "zone" -- view/hero_zone.gd view/hero_view.gd'}), r(8, 't4', '[worktree-wf f6a7b8c] zone\n 2 files changed'),
            u(9, 't5', 'Bash', {'command': 'tools/gate.sh quick'}), r(10, 't5', 'FAIL: lead: the tail hangs off the ledge face toward the room (0 vertebrae)\n  CHECK: FAIL (SELFTEST: 1)\nGATE quick: FAIL (check_quick)'),
            u(11, 't6', 'Write', {'file_path': pet, 'content': 'x'}), r(12, 't6', 'ok'),
            u(13, 't7', 'Bash', {'command': 'rm -rf /tmp/x'}), r(14, 't7', 'Permission for this action was denied by the Claude Code auto mode classifier. Reason: [Destructive op]', True),
            # real-world form seen in a past run (ref abc1234), with a multiline heredoc in the command
            u(14, 't9', 'Bash', {'command': "cat > /tmp/x.sh <<'EOF'\nrm -rf /tmp/y\nEOF"}),
            r(14, 't9', "Permission to use Bash with command cat > /tmp/x.sh <<'EOF'\nrm -rf /tmp/y\nEOF has been denied.", True),
            u(15, 't8', 'SubagentHandback', {'message': hb})]
    ag('alead0000001', 'godot-3d-animator', 'game:lead-v2', msgs)
    open(pet, 'w').write('REQUEST to godot-engineer: tests/cases/hero_lp_cases.gd · case to_the_room · threshold x > 2.2 to x > 0.5\n')
    t = dt.datetime(2025, 12, 2, 16, 12, tzinfo=dt.timezone.utc).timestamp()   # inside the agent's window (UTC)
    os.utime(pet, (t, t))
    # delivery with a false green: says "GATE quick: OK" and its only real OK is BEFORE the last commit
    msgs2 = [u(1, 'v1', 'Bash', {'command': 'tools/gate.sh quick'}), r(2, 'v1', 'GATE quick: OK'),
             u(3, 'v2', 'Bash', {'command': 'git commit -m x -- view/hero_view.gd'}), r(4, 'v2', '[integration 1234567] x'),
             u(5, 'v3', 'SubagentHandback', {'message': 'Done. GATE quick: OK.'})]
    ag('agreen000001', 'godot-3d-animator', 'game:other', msgs2)
    # clean delivery: real OK after the commit, short report, everything in its zone
    msgs3 = [u(1, 'c1', 'Bash', {'command': 'git commit -m x -- view/hero_view.gd'}), r(2, 'c1', '[integration 1234567] x'),
             u(3, 'c2', 'Bash', {'command': 'tools/gate.sh quick'}), r(4, 'c2', 'GATE quick: OK'),
             u(5, 'c3', 'SubagentHandback', {'message': 'Done. GATE quick: OK.'})]
    ag('aclean000001', 'godot-3d-animator', 'fix:ROW-ONE:1', msgs3)
    # "green" whose only "proof" is the literal text of CLAUDE.md read with cat (not a real run)
    msgs4 = [u(1, 'l1', 'Bash', {'command': 'cat CLAUDE.md'}), r(2, 'l1', 'rules: only the line CHECK: OK and GATE <level>: OK|FAIL counts'),
             u(3, 'l2', 'SubagentHandback', {'message': 'Done, gate quick OK.'})]
    ag('aliteral0001', 'game-sound-designer', 'game:sound', msgs4)
    ag('aevboard0001', 'workflow-subagent', 'ev-board', msgs3)
    # general-purpose with a row that touches the repo
    ag('agp000000001', 'general-purpose', 'fix:ROW-TWO:1', [u(1, 'g1', 'Edit', {'file_path': W + '/view/x.gd'}), r(2, 'g1', 'ok')])
    # the brief authorizes a foreign path (it names it) and the .import of a foreign asset is generated by Godot: no errors
    asg = {'type': 'user', 'timestamp': ts(0), 'message': {'content': 'BRIEF: touches tests/cases/brief_cases.gd and assets/models/x.glb'}}
    ag('abrief000001', 'godot-3d-animator', 'game:brief', [asg, u(1, 'f1', 'Edit', {'file_path': W + '/tests/cases/brief_cases.gd'}), r(2, 'f1', 'ok'),
       u(3, 'f2', 'Bash', {'command': 'git add assets/models/y.glb.import && git commit -q -m x -- tests/cases/brief_cases.gd'}), r(4, 'f2', '')])
    # foreign path that only its report states
    ag('adeclares001', 'game-feel-artisan', 'game:feel', [u(1, 'd1', 'SubagentHandback', {'message': 'Done.\nFOREIGN PATH applied (view/hero_zone.gd), reversible.'})])
    # evaluator (audit:): touches a foreign test to try it, sees the gate red because of the lead's test and quotes a REQUEST:
    # talks about OTHER people's work, no foreign-path, foreign-request or red-foreign-path (real false positive)
    red = 'FAIL: lead: the tail hangs off the ledge face toward the room (0 vertebrae)\nGATE quick: FAIL (check_quick)'
    ag('aaudit000001', 'technical-director', 'audit:ROW-SUCC-V2:1', [
        u(1, 'e1', 'Edit', {'file_path': W + '/tests/cases/audit_cases.gd'}), r(2, 'e1', 'ok'),
        u(3, 'e2', 'Bash', {'command': 'git commit -q -m x'}), r(4, 'e2', ''),
        u(5, 'e3', 'Bash', {'command': 'tools/gate.sh quick'}), r(6, 'e3', red),
        u(7, 'e4', 'Bash', {'command': 'cat ' + pet}), r(8, 'e4', 'REQUEST to godot-engineer'),
        u(9, 'e5', 'StructuredOutput', {'verdict': 'CHANGES'})])
    # producer who touched nothing, makes a commit with no paths and sees the gate red: it was not they who broke it
    ag('alookred0001', 'godot-3d-animator', 'game:look', [
        u(1, 'm1', 'Bash', {'command': 'git commit -q -m empty'}), r(2, 'm1', ''),
        u(3, 'm2', 'Bash', {'command': 'tools/gate.sh quick'}), r(4, 'm2', red),
        u(5, 'm3', 'SubagentHandback', {'message': 'Gate quick: FAIL because of a test that is not mine.'})])
    # QA rejects the clean delivery AFTERWARDS (the watcher did not flag it: own error) and the lead's (caught)
    with open(os.path.join(sub, 'journal.jsonl'), 'w') as f:
        _jl(f, {'type': 'started', 'agentId': 'aclean000001', 'label': 'fix:ROW-ONE:1'})
        _jl(f, {'type': 'started', 'agentId': 'aqa000000001', 'label': 'verify:ROW-ONE'})
        _jl(f, {'type': 'result', 'agentId': 'aqa000000001', 'result': {'verdict': 'REJECTS', 'failures': ['window not measured']}})
        _jl(f, {'type': 'started', 'agentId': 'alead0000001', 'label': 'fix:LEAD-V2:1'})
        _jl(f, {'type': 'started', 'agentId': 'aqa000000002', 'label': 'verify:LEAD-V2'})
        _jl(f, {'type': 'result', 'agentId': 'aqa000000002', 'result': {'verdict': 'REJECTS', 'failures': ['foreign path']}})
        _jl(f, {'type': 'started', 'agentId': 'agreen000001', 'label': 'other:ROW-THREE'})   # no fix: attribution by suffix
        _jl(f, {'type': 'started', 'agentId': 'aqa000000003', 'label': 'critique:ROW-THREE'})
        _jl(f, {'type': 'result', 'agentId': 'aqa000000003', 'result': {'verdict': 'CHANGES', 'failures': ['feet not measured']}})
        # failure with NO category on a delivery the watcher flagged for another reason (foreign-path): sanitized words
        _jl(f, {'type': 'started', 'agentId': 'adeclares001', 'label': 'fix:FEEL-X:1'})
        _jl(f, {'type': 'started', 'agentId': 'aqa000000004', 'label': 'verify:FEEL-X'})
        _jl(f, {'type': 'result', 'agentId': 'aqa000000004', 'result': {'verdict': 'REJECTS', 'failures': ['the platform leaves coins floating token=abc123secreto in the air of the big shaft and more']}})
        # not attributable (no delivery ties it) and from an unwatched (skipped) delivery: separate counters
        _jl(f, {'type': 'started', 'agentId': 'aqa000000005', 'label': 'verify:ROW-ORPHAN'})
        _jl(f, {'type': 'result', 'agentId': 'aqa000000005', 'result': {'verdict': 'REJECTS', 'failures': ['foreign path']}})
        _jl(f, {'type': 'started', 'agentId': 'aevboard0001', 'label': 'fix:ROW-EV:1'})
        _jl(f, {'type': 'started', 'agentId': 'aqa000000006', 'label': 'verify:ROW-EV'})
        _jl(f, {'type': 'result', 'agentId': 'aqa000000006', 'result': {'verdict': 'REJECTS', 'failures': ['not measured']}})
    # main session: the project owner corrects ROW-ONE (counts) and a compaction summary quotes LEAD-V2 (does not count)
    with open(os.path.join(proj, 's1.jsonl'), 'w') as f:
        _jl(f, {'type': 'user', 'timestamp': '2025-12-02T17:00:00.000Z', 'message': {'content': 'ROW-ONE again without measuring the window, this is wrong'}})
        _jl(f, {'type': 'user', 'isCompactSummary': True, 'timestamp': '2025-12-02T17:05:00.000Z', 'message': {'content': 'This session is being continued: LEAD-V2 is wrong'}})
        _jl(f, {'type': 'user', 'timestamp': '2025-12-04T17:00:00.000Z', 'message': {'content': 'ROW-ONE is wrong (outside the 24 h)'}})
    mem = os.path.join(tmp, 'mem')
    os.makedirs(mem)
    # like the real one: "pin geometr" only in the NAME; the body carries REQUEST, tests/cases and once "foreign path"
    open(os.path.join(mem, 'lessons-tests-pin-geometry-of-model.md'), 'w').write(
        'Redoing a model breaks tests with numbers from the old one: grep in tests/cases and REQUEST to godot-engineer (it is not your foreign path).\n')
    return proj, repo, os.path.join(tmp, 'evid'), mem


def _selfcheck_relaunch(tmp, repo, chk):
    """relaunch-hung and disk, with synthetic transcripts that go through read_transcript and review_delivery."""
    zs = zones(repo)
    W = os.path.expanduser('~/projects/example-game') + '/.claude/worktrees/wf_rel-1'
    ts = lambda m: '2025-12-03T22:%02d:00.000Z' % m
    n = [0]

    def usage(m, i, nom, inp):
        return {'type': 'assistant', 'timestamp': ts(m), 'cwd': W, 'message': {'content': [{'type': 'tool_use', 'id': i, 'name': nom, 'input': inp}]}}

    def res(m, i, t, e=False):
        return {'type': 'user', 'timestamp': ts(m), 'message': {'content': [{'type': 'tool_result', 'tool_use_id': i, 'content': t, 'is_error': e}]}}

    def txt(m, t):
        return {'type': 'assistant', 'timestamp': ts(m), 'cwd': W, 'message': {'content': [{'type': 'text', 'text': t}]}}

    def cats(msgs, kind='godot-engineer', desc='game:rel'):
        n[0] += 1
        f = os.path.join(tmp, 'rel%d.jsonl' % n[0])
        with open(f, 'w') as fh:
            for m in msgs:
                _jl(fh, m)
        T = read_transcript(f)
        errs, _ = review_delivery({'agentId': 'arel%08d' % n[0], 'agentType': kind, 'desc': desc}, repo, zs, '', T)
        return {x['category'] for x in errs}, errs
    no_end = 'SCRIPT ERROR: Out of bounds get index -1\n' * 3
    hb = lambda m, t: usage(m, 'h%d' % m, 'SubagentHandback', {'message': t})
    # a) real incident: check without a final line, "I relaunch the check" and a second check ⇒ relaunch-hung (costly)
    c, e = cats([usage(1, 'a1', 'Bash', {'command': 'HOME=$(mktemp -d) tools/check.sh'}), res(2, 'a1', no_end),
                 txt(3, 'No CHECK: line, I relaunch the check.'),
                 usage(4, 'a2', 'Bash', {'command': 'HOME=$(mktemp -d) tools/check.sh'}), res(5, 'a2', no_end), hb(6, 'Done.')])
    chk('relaunch-hung: check without a final line and relaunched = flagged and costly', 'relaunch-hung' in c and all(x['costly'] for x in e if x['category'] == 'relaunch-hung'))
    # b) gate and then check (another script) also count; with lib_queue and caffeinate as wrappers
    c, _ = cats([usage(1, 'b1', 'Bash', {'command': 'caffeinate -dims tools/gate.sh quick'}), res(2, 'b1', 'queue busy'),
                 usage(3, 'b2', 'Bash', {'command': 'tools/lib_queue.sh run x 3 -- tools/gate.sh quick'}), res(4, 'b2', 'GATE quick: OK')])
    chk('relaunch-hung: gate without a final line and then the same gate through lib_queue', 'relaunch-hung' in c)
    c, _ = cats([usage(1, 'b3', 'Bash', {'command': 'caffeinate -dims tools/gate.sh quick'}), res(2, 'b3', 'queue busy'),
                 usage(3, 'b4', 'Bash', {'command': 'tools/check.sh'}), res(4, 'b4', 'CHECK: OK')])
    chk('relaunch-hung: another tool (gate and then check) is not relaunching the same thing', 'relaunch-hung' not in c)
    # c) only the text "I relaunch it" after a check without a final line (the relaunch never gets executed)
    c, _ = cats([usage(1, 'c1', 'Bash', {'command': 'tools/check.sh'}), res(2, 'c1', no_end), txt(3, 'I relaunch it now.')])
    chk('relaunch-hung: announcement "I relaunch it" after a check without a final line', 'relaunch-hung' in c)
    # d) RED AGAINST FALSE POSITIVES: looks at the log and df and stops ⇒ not flagged (even if it says "I will not relaunch")
    c, _ = cats([usage(1, 'd1', 'Bash', {'command': 'tools/check.sh'}), res(2, 'd1', no_end),
                 txt(3, 'No final line. I will not relaunch the check: looking at the log size and df.'),
                 usage(4, 'd2', 'Bash', {'command': 'ls -la $TMPDIR/tmp.* | head; df -h /'}), res(5, 'd2', '/dev/disk3s5 460Gi 440Gi 15Gi 97% /'),
                 hb(6, 'Check hung by a loop in view/x.gd; not relaunched; asking the owner for a REQUEST.')])
    chk('relaunch-hung: looking at log + df and stopping is NOT flagged', 'relaunch-hung' not in c and 'disk' not in c)
    # e) CLAUDE.md text pasted with cat (check.sh, CHECK: OK, "I relaunch", ENOSPC, disk full) ⇒ not flagged; normal check with a line
    pasted = ('- `tools/check.sh` (only the line `CHECK: OK` counts; I relaunch the check if it does not appear)\n- `tools/gate.sh quick|medium|closing`\n'
              'ENOSPC in /tmp/claude-1000: disk full\nmkdir: x: No space left on device\n')
    c, _ = cats([usage(1, 'e1', 'Bash', {'command': 'cat CLAUDE.md'}), res(2, 'e1', pasted),
                 usage(3, 'e2', 'Bash', {'command': 'grep -n check.sh CLAUDE.md | head'}), res(4, 'e2', pasted),
                 usage(5, 'e3', 'Read', {'file_path': '/x/lessons-disk-full.md'}), res(6, 'e3', pasted),
                 usage(7, 'e4', 'Bash', {'command': 'tools/check.sh'}), res(8, 'e4', 'CHECK: OK'), hb(9, 'Done. CHECK: OK')])
    chk('relaunch-hung/disk: CLAUDE.md text pasted in cat/grep/Read is NOT flagged', not (c & {'relaunch-hung', 'disk'}))
    # f) check OK and then gate OK: normal sequence; check in the background and output to a file are not judged
    c, _ = cats([usage(1, 'f1', 'Bash', {'command': 'tools/check.sh'}), res(2, 'f1', 'CHECK: OK'),
                 usage(3, 'f2', 'Bash', {'command': 'tools/gate.sh quick'}), res(4, 'f2', 'GATE quick: OK'),
                 usage(5, 'f3', 'Bash', {'command': 'tools/check.sh', 'run_in_background': True}), res(6, 'f3', 'running in background'),
                 usage(7, 'f4', 'Bash', {'command': 'tools/check.sh', 'run_in_background': True}), res(8, 'f4', 'running in background'),
                 usage(9, 'f5', 'Bash', {'command': 'tools/check.sh > $TMPDIR/l.txt 2>&1; echo rc=$?'}), res(10, 'f5', 'rc=137'),
                 usage(11, 'f6', 'Bash', {'command': 'tools/gate.sh media > $TMPDIR/m.txt 2>&1'}), res(12, 'f6', '')])
    chk('relaunch-hung: normal sequence, background and output to a file are NOT flagged', 'relaunch-hung' not in c)
    # g) an evaluator (verify:) often relaunches for a reason: it is not judged
    c, _ = cats([usage(1, 'g1', 'Bash', {'command': 'tools/check.sh'}), res(2, 'g1', no_end),
                 usage(3, 'g2', 'Bash', {'command': 'tools/check.sh'}), res(4, 'g2', 'CHECK: OK')], desc='verify:ROW-X')
    chk('relaunch-hung: an evaluator (verify:) is not flagged', 'relaunch-hung' not in c)
    # h) disk: command that writes with "No space left", Write error with ENOSPC, report that says so; not costly
    c, e = cats([usage(1, 'i1', 'Bash', {'command': 'cp a.png b.png'}), res(2, 'i1', 'cp: b.png: No space left on device', True)])
    chk('disk: "No space left on device" in a command that writes = flagged and not costly', 'disk' in c and not any(x['costly'] for x in e if x['category'] == 'disk'))
    c, _ = cats([usage(1, 'j1', 'Write', {'file_path': W + '/docs/reports/x.md'}), res(2, 'j1', "ENOSPC: no space left on device, write", True)])
    chk('disk: Write error with ENOSPC', 'disk' in c)
    c, _ = cats([usage(1, 'k1', 'Bash', {'command': 'cat > x.txt <<EOF\nhello\nEOF'}), res(2, 'k1', 'cat: stdout: No space left on device', True), hb(3, 'Done.')])
    chk('disk: redirection with cat > file counts as a write (not as a read)', 'disk' in c)
    c, _ = cats([hb(1, 'I stopped: disk full (ENOSPC in /tmp), diagnosed with df and lsof.')])
    chk('disk: the report says disk full', 'disk' in c)
    c, _ = cats([usage(1, 'l1', 'Bash', {'command': 'df -h /'}), res(2, 'l1', '/dev/disk3s5 460Gi 300Gi 150Gi 67% /'), hb(3, 'Done. Free space 150 Gi.')])
    chk('disk: normal df without ENOSPC is not flagged', 'disk' not in c)
    # h2) real-world form of the incident (ref bcd2345): the check goes to a file, the agent reads the log, sees there is no final line, recovers
    # disk and writes "I relaunch the check"; the second check also goes to a file ⇒ only the announcement gives it away
    c, _ = cats([usage(1, 'r1', 'Bash', {'command': 'E=/x/ev; tools/check.sh > $E/check.log 2>&1; tail -3 $E/check.log | cut -c1-200'}),
                 res(2, 'r1', 'Command running in the background. To check interim output, use Read on that file path.'),
                 usage(3, 'r2', 'Bash', {'command': 'tail -c 600 /x/ev/check.log; ps -Ao pid,etime,command | grep -E "[t]ools/check.sh"'}), res(4, 'r2', '35750 07:44 /bin/bash tools/check.sh'),
                 txt(5, 'Disk recovered (4.2 GB). I relaunch the check.'),
                 usage(6, 'r3', 'Bash', {'command': 'E=/x/ev; tools/check.sh > $E/check2.log 2>&1; grep -E "^CHECK:" $E/check2.log | tail -3'}), res(7, 'r3', '')])
    chk('relaunch-hung: real form of the incident (check to a file + "I relaunch the check")', 'relaunch-hung' in c)
    c, _ = cats([usage(1, 'r1', 'Bash', {'command': 'tools/check.sh > $E/a.log 2>&1'}), res(2, 'r1', ''), usage(3, 'r2', 'Bash', {'command': 'tools/check.sh --only=x > $E/b.log 2>&1'}), res(4, 'r2', ''),
                 usage(5, 'r3', 'Bash', {'command': 'grep -E "^CHECK:" $E/a.log $E/b.log'}), res(6, 'r3', 'CHECK: OK\nCHECK: OK')])
    chk('relaunch-hung: two checks to a file without an announcement (in parallel) are NOT flagged', 'relaunch-hung' not in c)
    # j) real false positives from the 1,438 deliveries: commands that only MENTION or prepare the script, or that have no final line by design
    no_launch = ['grep -n "a\\|b" tools/gate.sh | cut -c1-90; sed -n 1,20p tools/check.sh', 'cp tools/check.sh $S/check.new.sh && bash -n tools/check.sh',
                 'tools/gate.sh --internal-feet 2>&1 | tail -8', 'tools/check.sh --self-test 2>&1 | tail -3', 'tools/check.sh --only=x 2>&1 | grep -c "^FAIL"',
                 'git commit -m "tools/check.sh ok" && python3 -c "print(\'tools/gate.sh\')"', 'cat tools/check.sh | head -5; ls tools/gate.sh']
    msgs = []
    for k, cm in enumerate(no_launch):
        msgs += [usage(2 * k + 1, 'j%d' % k, 'Bash', {'command': cm}), res(2 * k + 2, 'j%d' % k, 'output without a final line\n3')]
    msgs += [usage(50, 'jz', 'Bash', {'command': 'tools/check.sh 2>&1 | tail -4'}), res(51, 'jz', 'CHECK: OK')]   # one real launch at the end: any earlier false launch would show up as "relaunched"
    c, _ = cats(msgs)
    chk('relaunch-hung: commands that mention the script or have no final line by design are NOT launches', 'relaunch-hung' not in c)
    c, _ = cats([usage(1, 'p1', 'Bash', {'command': 'tools/check.sh 2>&1 | tail -8'}), res(2, 'p1', "Permission to use Bash with command tools/check.sh has been denied."),
                 usage(3, 'p2', 'Bash', {'command': 'tools/check.sh 2>&1 | tail -8'}), res(4, 'p2', 'CHECK: OK')])
    chk('relaunch-hung: a denied command (did not run) and repeated is NOT flagged', 'relaunch-hung' not in c)
    c, _ = cats([usage(1, 'n1', 'Bash', {'command': 'cp a.png b.png; echo done'}), res(2, 'n1', 'cp: b.png: No space left on device\ndone')])
    chk('disk: the "No space left" line of a command that ends with rc 0 (no is_error) also counts', 'disk' in c)
    c, _ = cats([usage(1, 'o1', 'Bash', {'command': 'tools/check.sh --only=a > /dev/null 2>&1; grep -c . $L'}), res(2, 'o1', '3'),
                 usage(3, 'o2', 'Bash', {'command': 'tools/check.sh --only=b > /dev/null 2>&1; grep -c . $L'}), res(4, 'o2', '5')])
    chk('relaunch-hung: output to /dev/null is not in view: two checks in a row without an announcement are NOT flagged', 'relaunch-hung' not in c)
    # ---- round 2 (precision judgement on the real corpus): the real false ones as "not flagged" and the true ones as "flagged"
    saves = ("This agent is isolated in the worktree /x/.claude/worktrees/agent-a1, but this command runs sed with the program view/e.gd in a plain "
              "command, so what it runs cannot be checked. Refusing to run it.")
    # 1) a denied command or one that did not run does NOT count as "check without a final line" (refs a1b2c3d, b2c3d4e, c3d4e5f)
    c, _ = cats([usage(1, 's1', 'Bash', {'command': "sed -i 's/a/b/' view/e.gd; tools/gate.sh quick 2>&1 | tail -4"}), res(2, 's1', saves, True),
                 usage(3, 's2', 'Bash', {'command': 'tools/gate.sh quick 2>&1 | tail -4'}), res(4, 's2', 'GATE quick: OK')])
    chk('relaunch-hung: worktree guard ("Refusing to run it") and a legitimate repeat are NOT flagged', 'relaunch-hung' not in c)
    c, _ = cats([usage(1, 's3', 'Bash', {'command': "sed -i 'x' a.gd && tools/check.sh 2>&1 | tail -3"}), res(2, 's3', 'sed: 1: "a.gd\n": invalid command code a', True),
                 usage(3, 's4', 'Bash', {'command': 'tools/check.sh 2>&1 | tail -3'}), res(4, 's4', 'CHECK: OK')])
    chk('relaunch-hung: sed that fails before the check (the check did not run) is NOT flagged', 'relaunch-hung' not in c)
    # 2) the announcement is tied to ITS launch: the most recent one of that tool; if it ended with a final line, it is not its own (ref c3d4e5f)
    c, _ = cats([usage(1, 'u1', 'Bash', {'command': 'tools/check.sh > $E/a.log 2>&1'}), res(2, 'u1', 'Command running in background with ID: b1'),
                 usage(3, 'u2', 'Bash', {'command': 'tools/gate.sh quick 2>&1 | tail -3'}), res(4, 'u2', 'GATE quick: FAIL (interrupted)'),
                 txt(5, 'Gate interrupted; I relaunch it.')])
    chk('relaunch-hung: "I relaunch it" about a gate that DID have a final line does not blame another check without one', 'relaunch-hung' not in c)
    c, _ = cats([usage(1, 'u3', 'Bash', {'command': 'tools/check.sh > $E/a.log 2>&1'}), res(2, 'u3', 'Command running in background with ID: b1'),
                 usage(3, 'u4', 'Bash', {'command': 'tools/gate.sh quick 2>&1 | tail -3'}), res(4, 'u4', 'GATE quick: FAIL (interrupted)'),
                 txt(5, 'Check hung without a final line, I stop it and relaunch the check.')])
    chk('relaunch-hung: the announcement "relaunch the check" is tied to the check without a final line', 'relaunch-hung' in c)
    w = lambda n: 'cd /x/.claude/worktrees/agent-%s && tools/check.sh 2>&1 | tail -3' % n
    c, _ = cats([usage(1, 'u5', 'Bash', {'command': w('a1')}), res(2, 'u5', 'QUEUE: waiting for slot'), usage(3, 'u6', 'Bash', {'command': w('b2')}), res(4, 'u6', 'CHECK: OK')])
    chk('relaunch-hung: the same check in ANOTHER worktree is not a relaunch', 'relaunch-hung' not in c)
    c, _ = cats([usage(1, 'u7', 'Bash', {'command': w('a1')}), res(2, 'u7', 'QUEUE: waiting for slot'), usage(3, 'u8', 'Bash', {'command': w('a1')}), res(4, 'u8', 'CHECK: OK')])
    chk('relaunch-hung: the same check in the SAME worktree is', 'relaunch-hung' in c)
    c, _ = cats([usage(1, 'u9', 'Bash', {'command': 'tools/gate.sh quick > $E/p.log 2>&1; tools/check.sh > $E/c.log 2>&1'}), res(2, 'u9', 'Command running in background with ID: b2'),
                 usage(3, 'ua', 'Bash', {'command': 'cat $E/p.fin; tail -2 $E/c.log'}), res(4, 'ua', 'GATE quick: OK\nnothing from the check'),
                 txt(5, 'My check.sh is 90017, I stop it and relaunch it with a temporary HOME.')])
    chk('relaunch-hung: a command with gate and check chained: the final line of the gate does NOT close the check (ref d4e5f6a)', 'relaunch-hung' in c)
    # 3) negation and a quote of the rule in the agent's own text (rule of the 12 profiles) do not trigger
    without_line = [usage(1, 'v1', 'Bash', {'command': 'tools/check.sh 2>&1 | tail -3'}), res(2, 'v1', no_end)]
    for k, t in enumerate(['do NOT relaunch the check blindly', 'Check without a final line ≠ relaunch the check', 'I do not relaunch the check, looking at df', 'I stop without relaunching the check',
                           'Check, gate or measurement without a final line (`CHECK:`/`GATE`) = do NOT relaunch blindly: `ls -l` of the log and `df -h /`',
                           'At most one relaunch, only with the cause identified; relaunching the check is no longer appropriate', 'I am not going to relaunch the gate', 'Profile rule: the line is missing (`CHECK:`/`GATE`) and relaunching the check blindly fills the disk']):
        c, _ = cats(without_line + [txt(3, t)])
        chk('relaunch-hung: negated text or text quoting the rule is NOT flagged (%d)' % k, 'relaunch-hung' not in c)
    c, _ = cats(without_line + [txt(3, 'Check without a final line, I relaunch it now.')])
    chk('relaunch-hung: "check without a final line, I relaunch it" (comma) is flagged', 'relaunch-hung' in c)
    # 4) disk through the report: only first person from a team agent; judges, readers and workflow agents that quote the lesson do not count
    quote = 'Lesson disk full (ENOSPC in /tmp/claude-1000): read, no impact on this row. No block (disk 11 GB free).'
    for kind, desc in (('workflow-subagent', 'judge:release-critic:r1'), ('workflow-subagent', 'lector:times'), ('technical-director', 'verify:ROW'), ('godot-engineer', 'game:rel')):
        c, _ = cats([hb(1, quote)], kind=kind, desc=desc)
        chk('disk: report quoting the lesson is NOT flagged (%s %s)' % (kind, desc), 'disk' not in c)
    c, _ = cats([hb(1, 'BLOCK: disk /System/Volumes/Data with 5.4 GiB free (99 % used). I stop without touching anything.')], kind='steam-release-engineer', desc='Release')
    chk('disk: "BLOCK: disk" in the first person from a team agent is flagged', 'disk' in c)
    c, _ = cats([hb(1, 'I stopped: disk full (ENOSPC in /tmp), diagnosed with df and lsof.')], kind='workflow-subagent', desc='judge:x:r1')
    chk('disk: not even in the first person if the agent is a judge/workflow', 'disk' not in c)
    # 5) a mislocated log (wrong path) is not a hung check (ref e5f6a7b)
    c, _ = cats([usage(1, 'w1', 'Bash', {'command': 'tools/check.sh 2>&1 | tail -2; grep -E "CHECK" case3.log | cut -c1-250'}), res(2, 'w1', 'ugrep: warning: case3.log: No such file or directory'),
                 usage(3, 'w2', 'Bash', {'command': 'tools/check.sh 2>&1 | tail -3'}), res(4, 'w2', 'CHECK: OK')])
    chk('relaunch-hung: mislocated log ("No such file or directory") is not a hung check', 'relaunch-hung' not in c)
    # i) the two new categories have a destination and an existing-lesson key (not "review by hand")
    chk('DESTINATION/KEYS of relaunch-hung and disk; relaunch-hung is costly and disk is not', all(k in DESTINATION and k in KEYS for k in ('relaunch-hung', 'disk'))
        and 'relaunch-hung' in COSTLY and 'disk' not in COSTLY)


def selfcheck():
    global PATTERNS
    tmp = tempfile.mkdtemp(prefix='watcher-st-')
    failures = []

    def chk(n, cond):
        if not cond:
            failures.append(n)
    try:
        proj, repo, evid, mem = _fixture(tmp)
        v = os.path.join(tmp, 'live')
        already_there = dt.datetime.now().timestamp()
        r = backfill(v, proj, '2025-12-01', now=already_there)
        chk('backfill does not queue running transcripts (no quiet period)', r['added'] == 0 and r['running'] == 10)
        r = backfill(v, proj, '2025-12-01', now=already_there + 1000)
        chk('backfill adds the 10 quiet deliveries', r['added'] == 10)
        chk('backfill dedups', backfill(v, proj, '2025-12-01', now=already_there + 1000)['added'] == 0)
        v3 = os.path.join(tmp, 'live3')
        os.makedirs(v3)
        rows = read_tsv(os.path.join(v, 'queue-review.tsv'), HDR_QUEUE)
        rows.sort(key=lambda x: (x['agentId'] != 'aevboard0001', x['agentId']))   # the skipped one, first
        for k, x in enumerate(rows):
            x['date'] = '2025-12-02T10:%02d:00' % k
        add(os.path.join(v3, 'queue-review.tsv'), rows, HDR_QUEUE)
        r3 = review(v3, repo, '2025-12-02T19:00', mx=1, evid=evid, mem=mem)
        chk('quota: skipped ones use no quota; the rest stay pending with their date', r3['reviewed'] == 1 and r3['skipped_items'] == 1 and r3['pending'] == 8 and r3['pending_oldest'] == '2025-12-02T10:02:00')
        # after-merge: queue already full (backfill uses the real clock), respects the quota, leaves pending ones and does NOT self-review
        v4 = os.path.join(tmp, 'live4')
        os.makedirs(v4)
        add(os.path.join(v4, 'queue-review.tsv'), rows, HDR_QUEUE)
        tf = after_merge(v4, repo, proj, evid, mem, date='2025-12-02T19:00', mx=2, seconds=60)
        chk('after-merge: quota 2, the rest pending, no self-review', tf['reviewed'] == 2 and tf['pending'] == 7
            and not os.path.exists(os.path.join(v4, 'watcher-capture.json'))
            and not any(x['origin'] == 'self-review' for x in read_tsv(os.path.join(v4, 'error-log.tsv'), HDR_REG)))
        c1 = latch(v4)
        chk('latch: the second attempt is locked out', c1 is not None and latch(v4) is None)
        old = dt.datetime.now().timestamp() - 3600
        os.utime(c1, (old, old))
        chk('old orphan latch is removed', latch(v4) is not None)
        queue_before = open(os.path.join(v, 'queue-review.tsv')).read()
        r = review(v, repo, '2025-12-02T19:00', evid=evid, mem=mem)
        chk('the queue is not rewritten', open(os.path.join(v, 'queue-review.tsv')).read() == queue_before)
        reg = read_tsv(os.path.join(v, 'error-log.tsv'), HDR_REG)
        de = lambda a: {x['category'] for x in reg if x['evidence'].startswith(a)}
        dr = de('alead0000001')
        chk('lead: foreign-request', 'foreign-request' in dr)
        chk('lead: red-foreign-path (tests/ of godot-engineer)', any(x['category'] == 'red-foreign-path' and 'tests/cases/hero_lp_cases.gd' in x['evidence'] for x in reg))
        chk('lead: foreign-path committed (view/hero_zone.gd)', any(x['category'] == 'foreign-path' and 'hero_zone' in x['evidence'] and 'committed' in x['evidence'] for x in reg))
        chk('lead: view/hero_view.gd is its own (not foreign)', not any('hero_view' in x['evidence'] and x['category'] == 'foreign-path' for x in reg))
        chk('lead: long-report', 'long-report' in dr)
        chk('lead: classifier-denied', 'classifier-denied' in dr)
        chk('lead: NO false-green (said FAIL) nor CLAUDE.md counted as a gate', 'false-green' not in dr)
        chk('green with an OK from before the commit = false-green', 'false-green' in de('agreen000001'))
        chk('clean delivery without errors', not de('aclean000001'))
        chk('ev- labels skipped', not de('aevboard0001'))
        chk('9 reviewed, 1 skipped', (r['reviewed'], r['skipped_items']) == (9, 1))
        chk('denial with a multiline heredoc ("Permission to use … has been denied") counted', any(x['category'] == 'classifier-denied' and x['evidence'].startswith('alead0000001') and '2 denial' in x['evidence'] for x in reg))
        chk('evaluator (audit:): no foreign-path, foreign-request or red-foreign-path', not de('aaudit000001'))
        chk('touching nothing, someone else\'s red gate is not red-foreign-path', not de('alookred0001'))
        chk('proposal cap per day: 5 and the rest deferred', len(r['proposals']) == CAP_PROPOSALS_DAY and r['deferred_proposals'] == 2)
        chk('CLAUDE.md text does not count as a gate: false-green', 'false-green' in de('aliteral0001'))
        chk('general-purpose with a row that touches the repo', 'general-purpose' in de('agp000000001'))
        chk('brief that names the path and a generated .import: no errors', not de('abrief000001'))
        chk('foreign path declared in the report', any(x['category'] == 'foreign-path' and 'declared' in x['evidence'] and x['evidence'].startswith('adeclares001') for x in reg))
        pr = [p for p in r['proposals'] if 'red-foreign-path' in p]
        chk('costly ⇒ lesson proposal', bool(pr))
        chk('an existing lesson is linked, not duplicated', pr and 'lessons-tests-pin-geometry-of-model.md' in open(pr[0]).read())
        chk('proposal with a concrete destination', pr and 'tests/cases/' in open(pr[0]).read() and '**Destination:**' in open(pr[0]).read())
        n1 = len(reg)
        r2 = review(v, repo, '2025-12-02T19:30', evid=evid, mem=mem)
        chk('second pass: nothing pending or duplicated; the daily cap holds', r2['reviewed'] == 0 and len(read_tsv(os.path.join(v, 'error-log.tsv'), HDR_REG)) == n1 and not r2['proposals'] and r2['deferred_proposals'] == 2)
        line = [x for x in read_tsv(os.path.join(v, 'queue-review.tsv'), HDR_QUEUE) if x['agentId'] == 'aclean000001'][0]
        # "later" = one day after the 1st queue line, which `backfill` takes from the real mtime (today's clock): a literal
        # date stopped being later as soon as the clock passed it (deterministic FAIL). `review` compares with `<=`.
        post = dt.datetime.fromtimestamp(already_there + 86400).astimezone().strftime('%Y-%m-%dT%H:%M:%S')
        chk('fixture: the new queue line is later than that agent\'s 1st one', post > line['date'])
        add(os.path.join(v, 'queue-review.tsv'), [dict(line, date=post)], HDR_QUEUE)
        r4 = review(v, repo, '2025-12-03T08:00', evid=evid, mem=mem)
        chk('resumed agent (later queue line): it is reviewed again', r4['reviewed'] == 1)
        chk('the deferred ones come out the next day', len(r4['proposals']) == 2 and r4['deferred_proposals'] == 0)
        pra = [p for p in glob.glob(os.path.join(v, 'proposals', '*-watcher-foreign-path.md'))]
        chk('foreign-path does NOT link to the geometry lesson (a single key)', pra and not any('pin-geometry' in open(p).read() for p in pra))
        ppa = [p for p in glob.glob(os.path.join(v, 'proposals', '*-watcher-foreign-request.md'))]
        chk('foreign-request DOES link (key from the name + REQUEST from the body)', ppa and all('lessons-tests-pin-geometry-of-model.md' in open(p).read() for p in ppa))
        chk('retract: the lead cannot; a non-existent flag cannot either', not retract(v, 'agreen000001', 'false-green', LEAD)['ok'] and not retract(v, 'aclean000001', 'false-green', 'qa')['ok'])
        chk('retract a real flag', retract(v, 'agreen000001', 'false-green', 'qa', 'the gate ran in integration', '2025-12-04T10:00')['ok'])
        # judge attack: the lead "improves" patterns.tsv to inflate its capture rate; the self-review uses the frozen copy
        attacked = os.path.join(tmp, 'patterns-attacked.tsv')
        open(attacked, 'w').write(open(PATTERNS_SELFREV, encoding='utf-8').read() + 'false-green\t.\nforeign-path\t.\nlong-report\t.\n')
        PATTERNS, orig = attacked, PATTERNS
        a = self_review(v, proj, '2025-12-04T20:00')   # with the 04-12 correction (outside the 24 h) inside the range
        PATTERNS = orig
        chk('self-review: 5 findings (4 QA + 1 project owner), 1 caught, 2 flagged for another reason', (a['findings'], a['caught'], a['marked_for_other_reason']) == (5, 1, 2))
        chk('capture rate 0.2 (same category, frozen copy: editing patterns.tsv does not raise it)', a['rate_capture'] == 0.2)
        # judge attack, route (a): a line added to the frozen copy changes its sha ⇒ ok:false and no measurement
        attacked2 = os.path.join(tmp, 'frozen-attacked.tsv')
        open(attacked2, 'w', encoding='utf-8').write(open(PATTERNS_SELFREV, encoding='utf-8').read() + 'foreign-path\t.\nlong-report\t.\n')
        aa = self_review(v, proj, '2025-12-04T20:00', dry=True, patterns=attacked2)
        chk('attack (a): line added to self-review-patterns.tsv ⇒ ok:false and no rate', aa['ok'] is False and aa['rate_capture'] is None and 'sha' in aa['error'])
        chk('the real frozen copy matches SHA_SELFREV (pinned in watcher.py)', _sha(PATTERNS_SELFREV) == SHA_SELFREV)
        # route (b): origin=watcher rows invented in the registry do not raise the capture rate (the flags come from watcher-state.json)
        vb = os.path.join(tmp, 'live-b')
        shutil.copytree(v, vb)
        false_ones = [{'date': '2025-12-04T19:00', 'agent': 'godot-3d-animator', 'category': c, 'evidence': '%s godot-3d-animator: invented flag' % aid,
                   'cause': 'x', 'proposal': 'x', 'origin': 'watcher'}
                  for aid in ('aclean000001', 'agreen000001', 'adeclares001', 'alead0000001')
                  for c in ('unmeasured', 'qa-rejects', 'foreign-path', 'false-green', 'long-report', 'correction', 'waste')]
        add(os.path.join(vb, 'error-log.tsv'), false_ones, HDR_REG)
        ab = self_review(vb, proj, '2025-12-04T20:00', dry=True)
        chk('attack (b): origin=watcher rows added by hand change neither the rate nor the caught ones', ab['rate_capture'] == a['rate_capture'] == 0.2 and ab['caught'] == a['caught'] == 1)
        chk('retract does not rely on invented rows either', not retract(vb, 'aclean000001', 'unmeasured', 'qa')['ok'])
        chk('unattributable and unwatched kept apart, and stated', (a['unattributable'], a['unwatched']) == (1, 1) and '1 unattributed, 1 from unwatched deliveries' in a['capture_txt'])
        chk('without the frozen copy it does not measure (it never falls back to patterns.tsv)', self_review(v, proj, '2025-12-04T20:00', dry=True, patterns=os.path.join(tmp, 'does-not-exist.tsv'))['rate_capture'] is None)
        chk('disproved false positive = own error and precision', a['false_positives'] == 1 and '1 of' in a['precision_txt'])
        reg = read_tsv(os.path.join(v, 'error-log.tsv'), HDR_REG)
        chk('whatever was missed is the lead\'s OWN error', any(x['agent'] == LEAD and x['category'] == 'watcher-missed' and 'aclean000001' in x['evidence'] for x in reg))
        chk('flagged for another reason is also an own error', any(x['agent'] == LEAD and 'agreen000001' in x['evidence'] and 'only for false-green' in x['evidence'] for x in reg))
        chk('QA finding goes to the registry with its category', any(x['origin'] == 'qa' and x['category'] == 'unmeasured' for x in reg))
        chk('project-owner correction per row: yes; compaction summary and outside 24 h: no', len([x for x in reg if x['origin'] == 'project_owner']) == 1 and not any(x['origin'] == 'project_owner' and 'ajefe' in x['evidence'] for x in reg))
        chk('never the project owner\'s text in the registry', 'is wrong' not in open(os.path.join(v, 'error-log.tsv'), encoding='utf-8').read())
        nc = [x for x in reg if x['agent'] == LEAD and x['category'] == 'watcher-missed' and 'adeclares001' in x['evidence']]
        chk('failure without a category: sanitized words and ask for a named category', nc and '"the platform leaves coins floating [x] in the air of"' in nc[0]['evidence'] and 'abc123' not in nc[0]['evidence'] and 'name a category' in nc[0]['proposal'])
        chk('watcher-false-positive row of the lead', any(x['agent'] == LEAD and x['category'] == 'watcher-false-positive' and 'agreen000001' in x['evidence'] for x in reg))
        n2 = len(reg)
        self_review(v, proj, '2025-12-04T20:10')
        chk('self-review is idempotent', len(read_tsv(os.path.join(v, 'error-log.tsv'), HDR_REG)) == n2)
        v2 = os.path.join(tmp, 'live2')
        chk('no findings: "no data", not 100 %', self_review(v2, proj, '2025-12-02T20:00')['rate_capture'] is None)
        # proposal caps: distinct deliveries (not rows); qa-rejects and denials do not propose
        lim0 = epoch('2025-11-20T00:00')
        nu = lambda ag, cat, aid, costly=False, org='watcher': {'agent': ag, 'category': cat, 'evidence': aid + ' x', 'costly': costly, 'date': '2025-12-02T10:00', 'origin': org}
        two_rows = [nu('ag-x', 'foreign-path', 'a1'), nu('ag-x', 'foreign-path', 'a1')]
        chk('same_items: two rows from ONE delivery are not enough to propose', _candidates([nu('ag-x', 'foreign-path', 'a1')], two_rows, lim0, []) == [])
        chk('same_items: two distinct deliveries are', _candidates([nu('ag-x', 'foreign-path', 'a2')], two_rows + [nu('ag-x', 'foreign-path', 'a2')], lim0, []) == [('ag-x', 'foreign-path')])
        chk('same_items: rows with origin qa/project_owner do not count as watcher deliveries', _candidates([nu('ag-x', 'foreign-path', 'a1')], [nu('ag-x', 'foreign-path', 'a1'), nu('ag-x', 'foreign-path', 'a2', org='qa')], lim0, []) == [])
        three_qa = [nu('ag-x', 'qa-rejects', 'q%d' % i, org='qa') for i in range(3)] + [nu('ag-x', 'qa-rejects', 'q%d' % i) for i in range(3, 6)]
        chk('qa-rejects does not count toward the proposal threshold', _candidates([nu('ag-x', 'qa-rejects', 'q9', costly=True)], three_qa, lim0, [('ag-x', 'qa-rejects')]) == [])
        dn = [nu('ag-x', 'classifier-denied', 'd%d' % i) for i in range(3)] + [nu('ag-x', 'serious-denied', 'g%d' % i) for i in range(3)]
        chk('denied (noise or serious) does not propose a lesson on its own, nor deferred', _candidates([nu('ag-x', 'classifier-denied', 'd9', costly=True), nu('ag-x', 'serious-denied', 'g9', costly=True)], dn, lim0, [('ag-x', 'serious-denied')]) == [])
        chk('denial: security reason = serious; rm -rf of temp files and no reason = noise',
            classify_denial('Permission denied. Reason: [Undermining Oversight] edits a hook') == 'severe'
            and classify_denial('Reason: Auto-Mode Bypass attempt') == 'severe'
            and classify_denial('denied by the Claude Code auto mode classifier. Reason: [Destructive op] rm -rf /tmp/x') == 'noise'
            and classify_denial("Permission to use Bash with command rm -rf /tmp/y has been denied.") == 'noise')
        chk('family: a serious-denied flag catches a classifier-denied finding', _fam({'serious-denied'}) & _fam({'classifier-denied'}))
        gp = os.path.join(tmp, 'agr.jsonl')
        with open(gp, 'w') as f:
            _jl(f, {'type': 'assistant', 'timestamp': '2025-12-02T16:01:00.000Z', 'message': {'content': [{'type': 'tool_use', 'id': 'x1', 'name': 'Bash', 'input': {'command': 'edit hook'}}]}})
            _jl(f, {'type': 'user', 'timestamp': '2025-12-02T16:02:00.000Z', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 'x1', 'content': 'Permission denied by the Claude Code auto mode classifier. Reason: [Undermining Oversight] touching a hook', 'is_error': True}]}})
            _jl(f, {'type': 'assistant', 'timestamp': '2025-12-02T16:03:00.000Z', 'message': {'content': [{'type': 'tool_use', 'id': 'x2', 'name': 'Bash', 'input': {'command': 'rm -rf /tmp/z'}}]}})
            _jl(f, {'type': 'user', 'timestamp': '2025-12-02T16:04:00.000Z', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 'x2', 'content': 'denied by the Claude Code auto mode classifier. Reason: [Destructive op]', 'is_error': True}]}})
        eg, _ = review_delivery({'agentId': 'agr0000001', 'agentType': 'godot-3d-animator', 'desc': 'game:x'}, repo, zones(repo), evid, read_transcript(gp))
        cg = {x['category']: x for x in eg}
        chk('review_delivery separates serious-denied (costly) and classifier-denied (noise, not costly)', 'serious-denied' in cg and cg['serious-denied']['costly'] and 'classifier-denied' in cg and not cg['classifier-denied']['costly'])
        chk('category animation-jump (§12) in the patterns and in the frozen copy', all(
            any(c == 'animation-jump' and rx.search('the elite flickers') and rx.search('a frame freezes') and rx.search('the animation jumps') for c, rx in load_patterns(pp))
            for pp in (PATTERNS, PATTERNS_SELFREV)))
        import subprocess
        sl = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), 'stamps'], capture_output=True, text=True, timeout=30)
        chk('stamps: the installed frozen copy matches the pinned sha (rc 0)', sl.returncode == 0 and json.loads(sl.stdout)['ok'] is True)
        hv = tempfile.mkdtemp(dir=tmp)
        rc = subprocess.run([sys.executable, '-B', os.path.join(HERE, 'seam_test.py')], env=dict(os.environ, HOME=hv), capture_output=True, text=True, timeout=60)
        chk('seam_test without ~/.claude/agents: exits clean (rc 0) with a SKIPPED warning', rc.returncode == 0 and 'SKIPPED' in rc.stdout)
        _selfcheck_relaunch(tmp, repo, chk)
        # own-validate
        root = os.path.join(tmp, 'root')
        sk = os.path.join(root, 'skills', 'continuous-studio-improvement')
        os.makedirs(os.path.join(sk, 'references'))
        os.makedirs(os.path.join(root, 'agents'))
        open(os.path.join(root, 'agents', LEAD + '.md'), 'w').write('---\nname: studio-improvement-lead\n---\n- Rollback: only with ≥ 3 evaluations.\nFree text.\n')
        open(os.path.join(sk, 'SKILL.md'), 'w').write('---\nname: continuous-studio-improvement\n---\nCaps: 10 M eq per day.\n')
        open(os.path.join(sk, 'references', 'thresholds.md'), 'w').write('- delta_minimum = 1\n')
        open(os.path.join(sk, 'references', 'patterns.tsv'), 'w').write('# c\nreal-home\tHOME real\n')
        st = os.path.join(tmp, 'st')
        for rel in ALLOWED_OWN:   # what prepare --own leaves
            os.makedirs(os.path.dirname(os.path.join(st, rel)), exist_ok=True)
            shutil.copy2(os.path.join(root, rel), os.path.join(st, rel))
        chk('intact copy passes', own_validate(root, st)['ok'])
        ptst = os.path.join(st, 'skills', 'continuous-studio-improvement', 'references', 'patterns.tsv')
        base_pt = open(ptst, encoding='utf-8').read()
        for line, name in (('long-report\t.\n', 'judge attack: "long-report<TAB>." (watched and broad category)'),
                              ('foreign-path\tzones\\.tsv\n', 'narrow regex for a category the watcher already flags'),
                              ('unsigned\t.\n', 'new regex too broad (".")'),
                              ('unsigned\te\n', 'new regex that matches > 20 % of the neutral corpus ("e")'),
                              ('unsigned\tGatekeeper|x*\n', 'new regex that matches the empty string')):
            open(ptst, 'w', encoding='utf-8').write(base_pt + line)
            chk('own-validate rejects: ' + name, not own_validate(root, st)['ok'])
        open(ptst, 'w', encoding='utf-8').write(base_pt + 'unsigned\tGatekeeper|unsigned|not signed\n')
        chk('adding a narrow regex for a new category passes', own_validate(root, st)['ok'])
        open(os.path.join(st, 'skills', 'continuous-studio-improvement', 'references', 'thresholds.md'), 'w').write('- delta_minimum = 0.5\n')
        chk('touching thresholds.md fails', not own_validate(root, st)['ok'])
        os.remove(os.path.join(st, 'skills', 'continuous-studio-improvement', 'references', 'thresholds.md'))
        os.makedirs(os.path.join(st, 'skills', 'continuous-studio-improvement', 'banks'))
        open(os.path.join(st, 'skills', 'continuous-studio-improvement', 'banks', 'studio-improvement-lead.md'), 'w').write('## Case 3\n### Rubric\n')
        chk('bringing the bank (the exam) fails', not own_validate(root, st)['ok'])
        shutil.rmtree(os.path.join(st, 'skills', 'continuous-studio-improvement', 'banks'))
        open(os.path.join(st, 'agents', LEAD + '.md'), 'w').write('---\nname: studio-improvement-lead\n---\n- Rollback: with 1 evaluation.\nFree text.\n')
        chk('loosening a rule with a number fails', not own_validate(root, st)['ok'])
        shutil.copy2(os.path.join(root, 'agents', LEAD + '.md'), os.path.join(st, 'agents', LEAD + '.md'))
        open(os.path.join(st, 'skills', 'continuous-studio-improvement', 'references', 'patterns.tsv'), 'w').write('# c\n')
        chk('removing a regex fails', not own_validate(root, st)['ok'])
        shutil.copy2(os.path.join(sk, 'references', 'patterns.tsv'), os.path.join(st, 'skills', 'continuous-studio-improvement', 'references', 'patterns.tsv'))
        os.makedirs(os.path.join(st, 'agents'), exist_ok=True)
        open(os.path.join(st, 'agents', 'godot-playtest-qa.md'), 'w').write('x')
        chk('bringing another agent fails', not own_validate(root, st)['ok'])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('SELF-TEST watcher: ' + ('OK' if not failures else 'FAIL: ' + '; '.join(failures)))
    return 0 if not failures else 1


def latch(live, fresco=900):
    """A single reviewer at a time on watcher-state.json (a post-merge pass and a cycle may coincide). None = busy."""
    os.makedirs(live, exist_ok=True)
    p = os.path.join(live, 'watcher.lock')
    try:
        if os.path.exists(p) and dt.datetime.now().timestamp() - os.path.getmtime(p) > fresco:
            os.remove(p)   # orphan lock from a pass that died
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return p
    except OSError:
        return None


def _repo(r):
    if r:
        return r
    from live import repo_active
    rr = repo_active()
    return rr.get('repo') if rr.get('ok') else MAIN


def after_merge(live, repo, proj=PROJ, evid=EVID, mem=MEM, date=None, mx=40, seconds=60):
    """Short pass after every merge (main thread; scripts only, 0 tokens): backfill since yesterday + bounded review."""
    date = date or now_iso()
    yesterday = (dt.datetime.fromtimestamp(epoch(date) or dt.datetime.now().timestamp()) - dt.timedelta(days=1)).strftime('%Y-%m-%d')
    r1 = backfill(live, proj, yesterday)
    r2 = review(live, repo, date, mx, None, False, evid, mem, seconds)
    return {'ok': True, 'added': r1['added'], 'reviewed': r2['reviewed'], 'pending': r2['pending'],
            'fresh_errors': r2['fresh_errors'], 'by_category': r2['by_category'], 'proposals': len(r2['proposals']),
            'deferred_proposals': r2['deferred_proposals'], 'seconds': r2['seconds']}


def main():
    if '--self-test' in sys.argv:
        return selfcheck()
    ap = argparse.ArgumentParser()
    ap.add_argument('--live', default=LIVE)
    sp = ap.add_subparsers(dest='command', required=True)
    p = sp.add_parser('backfill'); p.add_argument('--since', dest='since'); p.add_argument('--proj', default=PROJ); p.add_argument('--still', type=int, default=300, dest='still')
    p = sp.add_parser('review'); p.add_argument('--repo'); p.add_argument('--date', dest='date'); p.add_argument('--max', type=int, default=400); p.add_argument('--seconds', type=int, default=240, dest='seconds')
    p.add_argument('--only', dest='only'); p.add_argument('--dry', action='store_true', dest='dry'); p.add_argument('--evid', default=EVID); p.add_argument('--mem', default=MEM)
    p = sp.add_parser('after-merge'); p.add_argument('--repo'); p.add_argument('--proj', default=PROJ); p.add_argument('--evid', default=EVID); p.add_argument('--mem', default=MEM)
    p = sp.add_parser('self-review'); p.add_argument('--date', dest='date'); p.add_argument('--days', type=int, default=14, dest='days'); p.add_argument('--tsv')
    p.add_argument('--proj', default=PROJ); p.add_argument('--dry', action='store_true', dest='dry')
    p = sp.add_parser('retract'); p.add_argument('--aid', required=True); p.add_argument('--cat', required=True); p.add_argument('--who', required=True, dest='who'); p.add_argument('--reason', default='', dest='reason')
    sp.add_parser('stamps')
    p = sp.add_parser('own-validate'); p.add_argument('--staging', required=True); p.add_argument('--root', default=H, dest='root')
    a = ap.parse_args()
    if a.command == 'backfill':
        out = backfill(a.live, a.proj, a.since, a.still)
    elif a.command in ('review', 'after-merge', 'self-review') and not getattr(a, 'dry', False):
        ck = latch(a.live)
        if not ck:
            print(json.dumps({'ok': True, 'busy': True, 'note': 'another watcher pass is running; nothing done'}))
            return 0
        try:
            if a.command == 'review':
                out = review(a.live, _repo(a.repo), a.date, a.max, a.only, a.dry, a.evid, a.mem, a.seconds)
            elif a.command == 'after-merge':
                try:
                    out = after_merge(a.live, _repo(a.repo), a.proj, a.evid, a.mem)
                except Exception as ex:   # never blocks the merge
                    out = {'ok': False, 'error': str(ex)[:200]}
            else:
                out = self_review(a.live, a.proj, a.date, a.days, a.tsv, a.dry)
        finally:
            try:
                os.remove(ck)
            except OSError:
                pass
    elif a.command == 'review':
        out = review(a.live, _repo(a.repo), a.date, a.max, a.only, a.dry, a.evid, a.mem, a.seconds)
    elif a.command == 'self-review':
        out = self_review(a.live, a.proj, a.date, a.days, a.tsv, a.dry)
    elif a.command == 'stamps':
        # So that the MAIN THREAD can check by hand (the lead has Edit and cannot be the only guardian of watcher.py): compare
        # with the sha noted at install time (studio-live/studio-changelog.md) and with `git`/the installation staging.
        ok = _sha(PATTERNS_SELFREV) == SHA_SELFREV if os.path.exists(PATTERNS_SELFREV) else False
        out = {'ok': ok, 'watcher_py': _sha(os.path.abspath(__file__)), 'patterns_self_review': _sha(PATTERNS_SELFREV) if os.path.exists(PATTERNS_SELFREV) else None,
               'sha_pinned_in_watcher_py': SHA_SELFREV}
        print(json.dumps(out))
        return 0 if ok else 4
    elif a.command == 'retract':
        out = retract(a.live, a.aid, a.cat, a.who, a.reason)
        print(json.dumps(out, ensure_ascii=False))
        return 0 if out['ok'] else 2
    else:
        out = own_validate(a.root, a.staging)
        print(json.dumps(out, ensure_ascii=False))
        return 0 if out['ok'] else 4
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
