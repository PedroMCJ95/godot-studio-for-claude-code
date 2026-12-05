#!/usr/bin/env python3
"""fps_budget.py — performance optimizer ledger (Example Game). stdlib only, no network.

Does not touch the repo: writes only to --out (evidence folder) and to --status (default
~/.claude/studio-live/optimizer; env BUDGET_FPS_STATE). Before using it in a session: --self-test (OK or stop).

Subcommands (one final verdict line; codes below):
  measure --repo R --out DIR (--matrix | --diag=<scn>/<tool> | --planb=<scn>/<tool> | --witness | --control --queue INT)
        [--ab='<flags>'] [--rounds=N] [--only=X] [--sec=N] [--idle] [--load-max X] [--vsync] [--calibrates] [--spend-type T]
        [--driver metal|vulkan]   (vulkan only with --control/--planb/--diag: H2 probe of cycle 0; never enters base or compare)
      ONE gate for every Godot run, BEFORE running anything: (1) empty `git status --short` (only untracked files under
      docs/reports/ or docs/adr/ are tolerated) else INVALID-MEASURE; (2) the tool (fps60.sh | fps_tool.sh |
      fps_game.sh) and tools/lib_queue.sh exist (in --queue for the control of an old SHA) else NO-TOOL; (3) no
      Godot or app alive; (4) `lib_queue.sh status` with no foreign SLOT or WAIT; (5) 1- and 5-min load <= load_max (ONE
      single threshold: --load-max, the D-, BUDGET_FPS_LOAD_MAX or cores − 2 like lib_queue.sh); (6) >= COOLDOWN_MIN min
      since the last slot released (except the one from my previous measurement); otherwise PENDING without waiting. The
      child inherits a temporary HOME and GAME_QUEUE_LOAD_MAX = that same threshold; it seals DIR/seal.json and records
      its Godot minutes in the spend.
      --planb = plan B (no fps60.sh): fps_tool.sh A/B/A/B… by hand (B = --ab='--without=K'), one run per log in DIR/logs;
      valid if every log has SCRIPTED-WALL, 0 collapses and coins moved (except --idle). --witness = fps_tool.sh in
      WITNESS_SCN 600 s. --control = fps_game.sh of the old SHA through the lib_queue.sh of --queue (--import first if
      .godot is missing).
      --vsync only if the tool accepts it (otherwise NO-TOOL: vsync=1 is not sealed onto a run without vsync).
  ingest --dir DIR --history H.tsv          one row per run (SCRIPT-FPS60, or SCRIPTED-WALL+SCRIPTED-FPS of plan B)
  measured --history H --sha S                 rc 0 if the sha already has MATRIX rows (what the light run measures)
  base --history H --sha S                   noise per scenario = p99 range over >= 3 A rounds without --ab (matrix only)
  compare --history H --base S0 --new S1 [--since ISO]  SUSPECT if Δp99 > max(1.5; 2×noise) or f33 rises >= 2 or the pace
      falls below 0.99. With --since (confirm: interleaved base/new batch from today, only rows dated >= ISO) = CONFIRMED.
  cycle0 --evid DIR [--repo INT]              rc 0 DUE if measurements of cycle 0 are missing (control 1234abcd, today's control in
      metal and in vulkan, one --diag) among the OK seals of DIR/*/; rc 1 DONE. Also says whether MEASURE-O2 is in INT.
  ab --history H --sha S --key K --target E [--witness T]
      A = the change, B = with --without=K. ABAB order mandatory. WINS if in E Δp99(A−B) <= −max(1.0; 2×noise), no other
      scenario worsens beyond its threshold, Δf33 <= 0, pace of A >= 0.99 and Δwall_dev does not worsen; a missing field = NO-WIN.
  meta --history H --sha S                   D-103 only with a vsync ON pass (otherwise NO-DATA)
  calibrate-load --history H                 proposes load_max with >= 3+3 --calibrates runs (low / medium load)
  goodhart --history H --base B --sha S      weekly witness worse with the matrix better = ALARM
  d_functional --repo INT --decisions F [--steps P]   does the daily row open? (BACKLOG P0, functional analyst items, fps60, closing)
  delivery --line L [--aid A] [--stamp DIR] [--brief F] [--log R]   checkable line of the watcher (D-102)
  budget --diag LOG [--table budget-fps.md] [--map systems.tsv]
      attributed outside 95-105 % (or without a phases line) = INSTRUMENT-DOES-NOT-CLOSE and does not decide.
  map --repo R [--ref REF] [--map M]         every lap of GameDiagCpu.lap("…") has a system in the map
  choose --candidates C.tsv                    value = ms_tail × confidence / risk; vetoes
  veto (--repo R --diff BASE...BRANCH | --diff-file F) [--strip DIR --cadence-d D-nnn --decisions F]
      forbidden levers and animation cadence without a 60 fps strip (near/ and far/) or a D- from the creative director
  permission --d D-nnn --decisions F             permanent OK from the project owner with the optimizer_caps: line (and optional load_max=)
  spend today|launch --d D-nnn --decisions F [--type T]  |  spend register --type T --min-godot M --eq N
      `launch` checks and counts an agent BEFORE opening it (cap_launches_day, for every type).
Codes: 0 OK · 1 negative verdict (SUSPECT, NO-WIN, EXCEEDS, VETO, ALARM, map warning, no candidate, not measured) ·
2 NO-DATA, INVALID or input error · 3 INVALID-MEASURE or INSTRUMENT-DOES-NOT-CLOSE · 4 PENDING or invalid permission ·
5 spend cap · 6 NO-TOOL.
"""
import argparse, csv, datetime as dt, glob, json, os, pwd, re, shutil, statistics, subprocess, sys, tempfile, time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
def _ncpu():
    return os.cpu_count() or 8


# ONE single load threshold for the gate and for what the children inherit (GAME_QUEUE_LOAD_MAX). By default the queue's
# (tools/lib_queue.sh queue_load_max = cores − 2; 8 cores = 6): PROVISIONAL until `calibrate-load` (3 runs with low load
# against 3 with medium load, does the p99 noise change?) and its D- (`load_max=` in the optimizer_caps: line).
# Order: --load-max > BUDGET_FPS_LOAD_MAX > cores − 2.
LOAD_MAX = float(os.environ.get('BUDGET_FPS_LOAD_MAX') or max(1, _ncpu() - 2))
# Cooldown: minutes since the last slot released in the real queue (mtime of the empty <queue>/slots). [assumption] 10 min; calibrated
# with the same D-. Without a queue folder (reboot, queue never used) = cold.
COOLDOWN_MIN = float(os.environ.get('BUDGET_FPS_COOLDOWN_MIN') or 10)
QUEUE_DIR = os.environ.get('GAME_QUEUE_DIR') or '/tmp/game-queue-%d' % os.getuid()
WITNESS_SCN, WITNESS_SEG = 'r2-min70', 600   # save from tools/saves_index.tsv that is NOT in the fps60.sh matrix; 10 min warm
CLOSING_STEP_SAVE = 'check_save_real'      # step of `tools/gate.sh closing --with-real-save` in gate-telemetry/steps.tsv
STATE_DEF = os.environ.get('BUDGET_FPS_STATE') or os.path.expanduser('~/.claude/studio-live/optimizer')
KEYS = ('n', 'fps_wall', 'p50_wall', 'p95_wall', 'p99_wall', 'p999_wall', 'max_wall', 'f33', 'f50', 'pace', 'steps_mean',
          'dev_wall')   # dev_wall: wall-time deviation from one frame to the next; TODAY no line prints it (REQUEST)
COLS = ('sha', 'date', 'dir', 'scenario', 'arm', 'round', 'command', 'ab') + KEYS + ('load1', 'vsync', 'kind', 'source', 'driver')
CONF = {'measured': 1.0, 'derived': 0.5, 'reported': 0.3, 'assumed': 0.1}
CAPS = ('cap_eq_day', 'cap_eq_month', 'cap_rows_day', 'cap_light_day', 'cap_min_godot_day', 'cap_bisect_day',
         'cap_launches_day')   # launches: counted by `spend launch` BEFORE opening an agent (does not depend on the self-report)
TMP_OK = ('/private/var/folders/', '/var/folders/', '/private/tmp/', '/tmp/')


# ------------------------------------------------------------------ the world (the self-test replaces it entirely)
class World:
    def git_status(self, repo):
        r = subprocess.run(['git', '-C', repo, 'status', '--porcelain'], capture_output=True, text=True)
        return r.stdout.splitlines() if r.returncode == 0 else None

    def sha(self, repo):
        return subprocess.run(['git', '-C', repo, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()

    def load(self):
        return os.getloadavg()

    def processes(self):
        out = subprocess.run(['ps', '-axo', 'pid=,comm='], capture_output=True, text=True).stdout
        return [(int(l.split(None, 1)[0]), l.split(None, 1)[1]) for l in out.splitlines() if len(l.split(None, 1)) == 2]

    def queue_state(self, repo):
        lc = os.path.join(repo, 'tools', 'lib_queue.sh')
        if not os.path.exists(lc):
            return ''
        return subprocess.run([lc, "status"], capture_output=True, text=True, cwd=repo).stdout

    def run(self, cmd, env, output, cwd):
        with open(output, 'w') as f:
            return subprocess.run(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, cwd=cwd).returncode

    def now(self):
        return dt.datetime.now()

    def min_since_slot(self):
        """Minutes since the last slot released in the real queue; 0 if there are slots; None if there is no folder (cold queue)."""
        d = os.path.join(QUEUE_DIR, 'slots')
        if not os.path.isdir(d):
            return None
        if os.listdir(d):
            return 0.0
        return max(0.0, (time.time() - os.path.getmtime(d)) / 60.0)

    def mypid(self):
        return os.getpid()

    def home_real(self):
        return pwd.getpwuid(os.getuid()).pw_dir

    def laps(self, repo, ref):
        cmd = ['git', '-C', repo, 'grep', '-h', '-o', r'GameDiagCpu.lap("[a-z_0-9]*"'] + ([ref] if ref else []) + ['--', 'view', 'ui', 'core', 'autoload']
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
        return sorted({re.sub(r'.*\("|"', '', l.split(':')[-1]) for l in out.splitlines() if '("' in l})


# ------------------------------------------------------------------ gate
def dirty(lines):
    return [l for l in lines if l.strip() and not (l.startswith('?? ') and l[3:].startswith(('docs/reports/', 'docs/adr/')))]


def godot_alive(procs, mypid):
    return [(p, c) for p, c in procs if p != mypid and (os.path.basename(c).lower().startswith('godot') or 'example game' in c.lower())]


def slots_foreign(txt):
    return [l.strip() for l in (txt or '').splitlines() if re.match(r'^\s+(SLOT|WAIT)\s', l)]


def env_child(base, tmp_home, threshold=None):
    e = dict(base)
    e['HOME'] = tmp_home
    e['GAME_QUEUE_LOAD_MAX'] = str(LOAD_MAX if threshold is None else threshold)
    # DRIVER/WITHOUT_VSYNC/RES3D/GODOT loose in the shell would change what is measured without a trace: out; `measure` sets DRIVER only
    # with --driver and seals it.
    for k in ('GAME_HOME_REAL', 'GAME_WITHOUT_QUEUE', 'FPS60_PLANB', 'FPS60_GAME', 'DRIVER', 'WITHOUT_VSYNC', 'RES3D', 'GODOT'):
        e.pop(k, None)
    return e


def godot_in(src):
    """Godot binary used by the tool (fps_game.sh pins it in `G=/opt/homebrew/bin/godot`, Homebrew 4.7.0)."""
    m = re.search(r'^\s*G="?\$\{GODOT:-([^}"]+)\}', src, re.M) or re.search(r'^\s*G="?(/[^"\s]+)', src, re.M)
    return m.group(1) if m else '/opt/homebrew/bin/godot'


def check_env(e, home_real, threshold=None):
    h = os.path.realpath(e.get('HOME', ''))
    tmp = os.path.realpath(tempfile.gettempdir()).rstrip('/') + '/'
    if not h or h == os.path.realpath(home_real) or not (h + '/').startswith(TMP_OK + (tmp,)):
        raise ValueError('child HOME is not temporary: %s' % h)
    if e.get('GAME_HOME_REAL') or e.get('GAME_WITHOUT_QUEUE'):
        raise ValueError('GAME_HOME_REAL/GAME_WITHOUT_QUEUE escape in the child environment')
    u = LOAD_MAX if threshold is None else threshold
    if e.get('GAME_QUEUE_LOAD_MAX') != str(u):
        raise ValueError('GAME_QUEUE_LOAD_MAX is not %s (one single threshold: the gate\'s)' % u)


def only_fps60(key):
    """History key → text of --only for fps60.sh (matches by substring the line of its matrix "type|name|scn|tool").
    run-min75/tool1 → run-min75/tool1 · pit-min50 → pit-min50 · idle: load0/tool1 (key) → load0."""
    if key and '/' in key and not key.startswith('run-'):
        return key.split('/', 1)[0]
    return key


def verdict_matrix(txt):
    m0 = re.search(r'^FPS60: FAIL \(0 scenarios with --only=(.*)\)', txt, re.M)
    if m0:
        return 'INVALID', 3, 'INVALID-MEASURE: --only=%s matches no scenario (names: tools/fps60.sh --list-file)' % m0.group(1)
    end = [m for m in re.finditer(r'^FPS60: (OK|FAIL|INFORMS) \((\d+) of (\d+)[^\n]*', txt, re.M)]
    if not end:
        return 'INVALID', 3, 'INVALID-MEASURE: fps60 without final line FPS60: OK|FAIL (k of n)'
    line = end[-1].group(0)
    if 'SUBSTITUTED' in line:
        return 'INVALID', 3, 'INVALID-MEASURE: sub-tools replaced (not a real measurement)'
    if end[-1].group(1) == 'INFORMS':
        return 'INVALID', 3, 'INVALID-MEASURE: CPU proxy only reports'
    bad, scn = [], '?'
    for l in txt.splitlines():
        m = re.match(r'^== (.+) ==$', l)
        if m:
            scn = m.group(1)
        elif re.match(r'^[AB]\s+\d+\s+(INVALID \(INVALID-MEASURE|WITHOUT-LINE \()', l):
            bad.append(scn)
    if bad:
        return 'INVALID', 3, 'INVALID-MEASURE: %d run(s) without a number (%s); repeat cold' % (len(bad), ', '.join(sorted(set(bad))))
    return 'OK', 0, 'within target %s of %s' % (end[-1].group(2), end[-1].group(3))


def verdict_diag(txt, rc):
    if rc == 3 or 'INVALID-MEASURE' in txt:
        return 'INVALID', 3, 'INVALID-MEASURE: the queue or the tool gave no number (rc %s)' % rc
    if not re.search(r'^DIAGCPU ', txt, re.M):
        return 'INVALID', 3, 'INVALID-MEASURE: no DIAGCPU lines (rc %s)' % rc
    return 'OK', 0, '--diag breakdown'


def verdict_wall(txt, rest=False):
    """One run of tools/fps_tool.sh (plan B and witness): SCRIPTED-WALL, valid measurement and no collapse."""
    if 'INVALID-MEASURE' in txt or 'without measure' in txt:
        return 'INVALID', 3, 'INVALID-MEASURE: the queue gave no number (load)'
    if re.search(r'did not finish in|without SCRIPTED-FPS line|SCRIPT ERROR|Parse Error', txt):
        return 'INVALID', 3, 'INVALID-MEASURE: broken run (did not finish, no SCRIPTED-FPS or SCRIPT ERROR)'
    if not re.search(r'^SCRIPTED-WALL ', txt, re.M):
        return 'INVALID', 3, 'INVALID-MEASURE: no SCRIPTED-WALL line (no wall number)'
    col = [int(x) for x in re.findall(r'collapse lines in the log: (\d+)', txt)]
    if any(col):
        return 'INVALID', 3, 'INVALID-MEASURE: %d collapse lines (scenario without a number)' % max(col)
    if not rest:
        moved = re.search(r'coins_moved (-?\d+)', txt)
        imp = re.search(r'impact_pct (\d+)', txt)
        if not moved or int(moved.group(1)) <= 0 or not imp or int(imp.group(1)) < 60:
            return 'INVALID', 3, 'INVALID-MEASURE: coins_moved 0 or impact_pct < 60 (did not measure the usage)'
    return 'OK', 0, 'wall'


def gate(a, world, tool, threshold):
    """The SINGLE gate of every optimizer run with Godot (matrix, diag, plan B, witness, control)."""
    st = world.git_status(a.repo)
    if st is None:
        return ('INVALID', 3, 'INVALID-MEASURE: %s is not a git repo' % a.repo), None
    s = dirty(st)
    if s:
        return ('INVALID', 3, 'INVALID-MEASURE: dirty worktree (%d: %s)' % (len(s), '; '.join(s[:3]))), None
    if not os.path.exists(os.path.join(a.repo, tool)):
        return ('NO-TOOL', 6, 'NO-TOOL: %s missing in %s (fps60 batch not merged? plan B: --planb)' % (tool, a.repo)), None
    if not os.path.exists(os.path.join(a.queue or a.repo, 'tools', 'lib_queue.sh')):
        return ('NO-TOOL', 6, 'NO-TOOL: no tools/lib_queue.sh in %s (control of an old SHA: --queue <integration worktree>)' % (a.queue or a.repo)), None
    gv = godot_alive(world.processes(), world.mypid())
    if gv:
        return ('PENDING', 4, 'PENDING: machine busy (live Godot: %s); not waiting' % ', '.join('%d %s' % x for x in gv[:3])), None
    aj = slots_foreign(world.queue_state(a.queue or a.repo))
    if aj:
        return ('PENDING', 4, 'PENDING: machine busy (queue: %s); not waiting' % aj[0][:80]), None
    c = list(world.load())
    if c[0] > threshold or c[1] > threshold:
        return ('PENDING', 4, 'PENDING: load 1 min %.2f / 5 min %.2f > %.1f (hot machine); not waiting' % (c[0], c[1], threshold)), None
    m = world.min_since_slot()
    own = _min_since_mi_measure(getattr(a, 'state', None) or STATE_DEF)
    if m is not None and m < COOLDOWN_MIN and own is not None and abs(own - m) <= 1.0:
        m = None   # the last slot was released by MY previous measurement (target A/B and then the witness): the 1/5-min load rules
    if m is not None and m < COOLDOWN_MIN:
        return ('PENDING', 4, 'PENDING: %.0f min since the last slot released < %.0f (cooling down); not waiting' % (m, COOLDOWN_MIN)), None
    return None, (c, m)


def _min_since_mi_measure(state):
    try:
        return (time.time() - float(json.load(open(os.path.join(state, 'last_measure.json')))['end'])) / 60.0
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _mode(a):
    ms = [k for k in ('matrix', 'diag', 'planb', 'witness', 'control') if getattr(a, k, None)]
    return ms[0] if len(ms) == 1 else None


def measure(a, world):
    os.makedirs(a.out, exist_ok=True)
    seal = {'repo': a.repo, 'date_ini': world.now().isoformat(timespec='seconds')}
    threshold = float(getattr(a, 'load_max', None) or LOAD_MAX)

    def end(state, rc, line):
        seal.update(state=state, rc=rc, line=line)
        with open(os.path.join(a.out, 'seal.json'), 'w') as f:
            json.dump(seal, f, indent=1, ensure_ascii=False)
        return rc, line
    mode = _mode(a)
    if not mode:
        return end('ERROR', 2, 'INVALID-MEASURE: pass ONE of --matrix, --diag=<scn>/<tool>, --planb=<scn>/<tool>, --witness, --control')
    if mode == 'control' and not a.queue:
        return end('ERROR', 2, 'INVALID-MEASURE: --control needs --queue <integration worktree> (the control SHA has no lib_queue.sh)')
    if mode == 'planb' and a.ab and not re.fullmatch(r"--without=[\w,.-]+", a.ab.strip()):
        return end('ERROR', 2, "INVALID-MEASURE: plan B only accepts --ab='--without=<keys>' (B = the before, with the switch)")
    drv = (getattr(a, 'driver', None) or '').strip()
    seal.update(mode=mode, driver=drv or 'metal')
    if drv and drv != 'metal' and mode not in ('control', 'planb', 'diag'):
        return end('ERROR', 2, 'INVALID-MEASURE: --driver=%s only with --control, --planb or --diag (cycle 0 probe; never matrix or witness)' % drv)
    tool = {'matrix': 'tools/fps60.sh', 'control': 'tools/fps_game.sh'}.get(mode, 'tools/fps_tool.sh')
    malo, info = gate(a, world, tool, threshold)
    if malo:
        return end(*malo)
    c, enf = info
    try:
        src_h = open(os.path.join(a.repo, tool), encoding='utf-8', errors='replace').read()
    except OSError:
        src_h = ''
    seal['sha'] = world.sha(a.repo)
    if drv and 'DRIVER' not in src_h:   # without this, the seal would say vulkan on a Metal run
        return end('NO-TOOL', 6, 'NO-TOOL: %s does not read DRIVER; not sealing driver=%s' % (tool, drv))
    seal.update(driver=drv or 'metal', godot=godot_in(src_h))
    if mode == 'control':   # what the tool does without saying (tools/fps_game.sh): goes in the seal, not in the agent's memory
        seal['notes_tool'] = '; '.join(n for n, ok in (
            ('Godot pinned %s (not the official 4.7.2)' % godot_in(src_h), re.search(r'^\s*G=/', src_h, re.M)),
            ('off-screen window --position 4000,2400', '--position 4000,2400' in src_h),
            ('WITHOUT_VSYNC does not remove the 60 cap on Metal', '60 fps cap' in src_h)) if ok)
    if getattr(a, 'vsync', False):
        try:
            src = open(os.path.join(a.repo, tool), encoding='utf-8', errors='replace').read()
        except OSError:
            src = ''
        if '--vsync' not in src:   # without this, the seal would say vsync=1 on a run without vsync and `meta` would lie
            return end('NO-TOOL', 6, 'NO-TOOL: %s does not accept --vsync (row MEASURE-O2); not sealing vsync=1' % tool)
    kind = 'witness' if mode == 'witness' else ('control' if mode == 'control' else ('calibrate' if getattr(a, 'calibrate', False) else 'measure'))
    seal.update(sha=world.sha(a.repo), load_ini=c, load_max=threshold, min_since_slot=enf, ab=a.ab or '', only=a.only or '',
                 mode=mode, kind=kind, vsync=1 if getattr(a, 'vsync', False) else 0)
    home = tempfile.mkdtemp(prefix='optfps-home-')
    t0 = time.time()
    ran = False
    try:
        env = env_child(os.environ, home, threshold)
        try:
            check_env(env, world.home_real(), threshold)
        except ValueError as ex:
            return end('INVALID', 3, 'INVALID-MEASURE: %s (child not launched)' % ex)
        if drv:
            env['DRIVER'] = drv
        vs = ['--vsync'] if getattr(a, 'vsync', False) else []   # passed to the tool; it exists once MEASURE-O2 is merged
        if mode == 'matrix':
            env['FPS60_LOGS'] = os.path.join(a.out, 'logs')
            cmd = [os.path.join(a.repo, tool)] + ['--%s=%s' % (k, v) for k, v in (('sec', a.seg), ('rounds', a.rounds), ('ab', a.ab), ('only', only_fps60(a.only))) if v] + vs
            output = os.path.join(a.out, 'fps60.out')
            seal.update(command=' '.join(cmd), output=output, home_child='temporal')
            rc = world.run(cmd, env, output, a.repo)
            ran = True
            txt = open(output, encoding='utf-8', errors='replace').read() if os.path.exists(output) else ''
            state, rcv, det = verdict_matrix(txt)
        elif mode == 'diag':
            e, h = (a.diag.split('/', 1) + ['tool1'])[:2]
            cmd = [os.path.join(a.repo, tool), '--scenario=' + e, '--tool=' + h, '--diag'] + (['--sec=%s' % a.seg] if a.seg else []) + (['--idle'] if a.rest else [])
            output = os.path.join(a.out, 'diag-%s-%s.log' % (e, h))
            seal.update(command=' '.join(cmd), output=output, home_child='temporal')
            rc = world.run(cmd, env, output, a.repo)
            ran = True
            txt = open(output, encoding='utf-8', errors='replace').read() if os.path.exists(output) else ''
            state, rcv, det = verdict_diag(txt, rc)
        elif mode == 'control':
            queue = os.path.join(a.queue, 'tools', 'lib_queue.sh')
            cmd = [queue, 'run', 'opt-control', '1', '--exclusive', '--']
            imp = []
            if not os.path.isdir(os.path.join(a.repo, '.godot')):   # freshly mounted old SHA: import FIRST (otherwise the 1st start measures the import)
                imp = cmd + [godot_in(src_h), '--headless', '--path', a.repo, '--import']   # the SAME Godot that measures afterwards
                seal['import_rc'] = world.run(imp, env, os.path.join(a.out, 'import.log'), a.repo)
            cmd = cmd + [os.path.join(a.repo, tool), '--quality=high'] + vs
            output = os.path.join(a.out, 'control.log')
            seal.update(command=' '.join(cmd), command_import=' '.join(imp), output=output, home_child='temporal')
            rc = world.run(cmd, env, output, a.repo)
            ran = True
            txt = open(output, encoding='utf-8', errors='replace').read() if os.path.exists(output) else ''
            lin = [l for l in txt.splitlines() if l.startswith('FPS game')]
            state, rcv, det = ('OK', 0, 'control: %s' % lin[-1][:120]) if lin else ('INVALID', 3, 'INVALID-MEASURE: control without "FPS game" line (rc %s)' % rc)
        else:   # planb (plan B, ABABAB by hand with --without) or witness (10 min warm, outside the matrix)
            if mode == 'witness':
                e, h, seg, rounds, abf = WITNESS_SCN, 'tool1', WITNESS_SEG, 1, ''
            else:
                e, h = (a.planb.split('/', 1) + ['tool1'])[:2]
                seg, rounds, abf = a.seg or 60, a.rounds or (3 if a.ab else 1), (a.ab or '').strip()
            os.makedirs(os.path.join(a.out, 'logs'), exist_ok=True)
            plan = [(b, r) for r in range(1, rounds + 1) for b in (('A', 'B') if abf else ('A',))]
            seal.update(command='%s --scenario=%s --tool=%s --sec=%s%s [B: %s] x%s' % (tool, e, h, seg, ' --idle' if a.rest else '', abf or '-', rounds),
                         home_child='temporal', runs=[])
            state, rcv, det = 'OK', 0, ''
            for b, r in plan:
                cmd = [os.path.join(a.repo, tool), '--scenario=' + e, '--tool=' + h, '--sec=%s' % seg] + (['--idle'] if a.rest else []) + (abf.split() if b == 'B' else []) + vs
                log = os.path.join(a.out, 'logs', '%s-%s-%s%d.log' % (e, h, b, r))
                rc = world.run(cmd, env, log, a.repo)
                ran = True
                seal['runs'].append(os.path.basename(log))
                txt = open(log, encoding='utf-8', errors='replace').read() if os.path.exists(log) else ''
                state, rcv, det = verdict_wall(txt, a.rest)
                if state != 'OK':
                    det = '%s (%s)' % (det, os.path.basename(log))
                    break
            if state == 'OK':
                det = '%s %d run(s) %s' % ('witness' if mode == 'witness' else 'plan B', len(plan), ''.join(b for b, _ in plan))
        seal.update(rc_child=rc, duration_min=round((time.time() - t0) / 60.0, 2), load_end=list(world.load()),
                     date_end=world.now().isoformat(timespec='seconds'))
    finally:
        shutil.rmtree(home, ignore_errors=True)
        if ran:   # the spend is recorded by the measurement itself (real Godot minutes), not by the agent's report
            gt = getattr(a, 'spend_kind', None) or ('witness' if mode == 'witness' else 'measure')
            est_ = getattr(a, 'state', None) or STATE_DEF
            spend_register(est_, gt, round((time.time() - t0) / 60.0, 2), 0, world.now().date().isoformat())
            with open(os.path.join(est_, 'last_measure.json'), 'w') as fu:
                json.dump({'end': time.time(), 'out': a.out}, fu)
    if state != 'OK':
        return end(state, rcv, det)
    return end('OK', 0, 'MEASURE: OK sha=%s %s (seal %s)' % (seal['sha'][:10], det, os.path.join(a.out, 'seal.json')))


# ------------------------------------------------------------------ history
def name_log(fn):
    m = re.match(r'^(.*)-([AB])(\d+)\.log$', os.path.basename(fn))
    if not m:
        return None
    stem, arm, round = m.groups()
    if stem.endswith('--'):
        return stem[:-2], arm, int(round)
    scn, tool = stem.rsplit('-', 1)
    return '%s/%s' % (scn, tool), arm, int(round)


def fields_scripted(line):
    d = {}
    for k in KEYS:
        m = re.search(r'(?:^|\s)%s\s+(-?[0-9.]+)' % re.escape(k), line)
        d[k] = m.group(1) if m else ''
    return d


def fields_wall(txt):
    """Plan B (tools/fps_tool.sh): SCRIPTED-WALL brings p50/p95/p99/max WITHOUT the _wall suffix, n and sum_wall_s/sum_delta_s; it does not
    bring p999 or the count > 33 ms. f33 comes from the `>33ms N` of SCRIPTED-FPS (engine DELTA: source "wall+delta")."""
    lp = [l for l in txt.splitlines() if l.startswith('SCRIPTED-WALL ')]
    if not lp:
        return None
    l = lp[-1]
    g = lambda k: (re.search(r'(?:^|\s)%s\s+(-?[0-9.]+)' % re.escape(k), l) or [None, ''])[1]
    d = {k: '' for k in KEYS}
    d.update(n=g('n'), p50_wall=g('p50'), p95_wall=g('p95'), p99_wall=g('p99'), max_wall=g('max'), dev_wall=g('dev'))
    sp, sd = _f(g('sum_wall_s')), _f(g('sum_delta_s'))
    d['pace'] = '%.3f' % (sd / sp) if sp and sd is not None else ''
    lf = [x for x in txt.splitlines() if 'SCRIPTED-FPS tool=' in x]
    m = re.search(r'>33ms (\d+)', lf[-1]) if lf else None
    d['f33'] = m.group(1) if m else ''
    m = re.search(r'>50ms (\d+)', lf[-1]) if lf else None
    d['f50'] = m.group(1) if m else ''
    d['source'] = 'wall+delta'
    if g('f33') != '':   # MEASURE-O2: SCRIPTED-WALL with its own count > 33 ms of WALL time; it overrides the engine delta
        d.update(f33=g('f33'), f50=g('f50'), source='wall')
    return d


def read_hist(h):
    if not os.path.exists(h):
        return []
    with open(h, encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def ingest(dirm, hist):
    try:
        seal = json.load(open(os.path.join(dirm, 'seal.json')))
    except (OSError, ValueError):
        return 2, 'INGEST: seal.json missing in %s' % dirm
    if seal.get('state') != 'OK':
        return 2, 'INGEST: the measurement is not valid (%s)' % seal.get('state')
    command = {}
    out = os.path.join(dirm, 'fps60.out')
    if os.path.exists(out):
        for i, m in enumerate(re.finditer(r'\(log [^)]*?([^/)]+\.log)\)', open(out, encoding='utf-8', errors='replace').read())):
            command.setdefault(m.group(1), i)
    for i, n in enumerate(seal.get('runs') or []):   # plan B and witness: the real order is sealed by measure
        command.setdefault(n, i)
    seen = {r['dir'] for r in read_hist(hist)}
    if os.path.abspath(dirm) in seen:
        return 0, 'INGEST: already there (%s)' % dirm
    ab = seal.get('ab', '')
    rows = []
    for fn in sorted(glob.glob(os.path.join(dirm, 'logs', '*.log'))):
        p = name_log(fn)
        if not p:
            continue
        txt = open(fn, encoding='utf-8', errors='replace').read()
        lin = [l for l in txt.splitlines() if l.startswith('SCRIPT-FPS60')]
        cp = None if lin else fields_wall(txt)
        if not lin and cp is None:
            return 2, 'INGEST: SCRIPT-FPS60 and SCRIPTED-WALL missing in %s' % os.path.basename(fn)
        f = {'sha': seal.get('sha', ''), 'date': seal.get('date_ini', ''), 'dir': os.path.abspath(dirm), 'scenario': p[0],
             'arm': p[1], 'round': p[2], 'command': command.get(os.path.basename(fn), p[2] * 2 + (p[1] == 'B')), 'ab': ab,
             'load1': (seal.get('load_ini') or [''])[0], 'vsync': seal.get('vsync', 0), 'kind': seal.get('kind', 'measure'),
             # after LOTE-FPS60 fps_tool.sh also prints SCRIPT-FPS60: plan B stays outside the matrix series
             'source': ('planb-fps60' if seal.get('mode') == 'planb' else 'fps60') if lin else 'wall+delta', 'driver': seal.get('driver', 'metal')}
        f.update(fields_scripted(lin[-1]) if lin else cp)
        rows.append(f)
    if not rows:
        return 2, 'INGEST: 0 logs in %s/logs' % dirm
    new = not os.path.exists(hist)
    with open(hist, 'a', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, delimiter='\t')
        if new:
            w.writeheader()
        w.writerows(rows)
    return 0, 'INGEST: %d rows sha=%s' % (len(rows), seal.get('sha', '')[:10])


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def series(rows, sha, arm='A', with_ab=False):
    g = {}
    for r in rows:
        # plan B (source wall+delta), witness, calibrates and control are not mixed with the matrix
        if (r['sha'].startswith(sha) and r['arm'] == arm and bool(r['ab']) == with_ab and r.get('kind', 'measure') in ('', 'measure', None)
                and r.get('source', 'fps60') in ('', 'fps60', None) and r.get('driver', 'metal') in ('', 'metal', None)):
            g.setdefault(r['scenario'], []).append(r)
    return g


def col(rs, k):
    return [v for v in (_f(r[k]) for r in rs) if v is not None]


def noise(rs):
    v = col(rs, 'p99_wall')
    return (max(v) - min(v)) if len(v) >= 2 else 0.0


def base(hist, sha, rmin=3):
    g = series(read_hist(hist), sha)
    ok = {e: {'med_p99': statistics.median(col(rs, 'p99_wall')), 'noise': noise(rs), 'n': len(rs)} for e, rs in g.items() if len(rs) >= rmin}
    missing = sorted(e for e, rs in g.items() if len(rs) < rmin)
    if not ok:
        return 2, 'BASE: NO-DATA (%s: no scenario with >= %d rounds; %s)' % (sha[:10], rmin, ', '.join(missing) or 'no rows')
    with open(hist + '.base.json', 'w') as f:
        json.dump({'sha': sha, 'scenarios': ok}, f, indent=1)
    return 0, 'BASE: %s (%d scenarios with noise%s)' % (sha[:10], len(ok), '; NO-DATA: ' + ', '.join(missing) if missing else '')


def compare(hist, s0, s1, rmin=3, since=None):
    """Without --since: the light run against the base. With --since: the interleaved confirm batch (base and new measured today cold,
    ABABAB per sha with `measure --matrix --only=<scn>`); only the rows of that batch count and a SUSPECT there is CONFIRMED."""
    rows = [r for r in read_hist(hist) if not since or (r.get('date') or '') >= since]
    b, n = series(rows, s0), series(rows, s1)
    susp, without, rows_out = [], [], []
    for e in sorted(n):
        if len(b.get(e, [])) < rmin:
            without.append(e)
            continue
        rb, rn = b[e], n[e]
        threshold = max(1.5, 2 * noise(rb))
        d = statistics.median(col(rn, 'p99_wall')) - statistics.median(col(rb, 'p99_wall'))
        df33 = statistics.median(col(rn, 'f33') or [0]) - statistics.median(col(rb, 'f33') or [0])
        cae = statistics.median(col(rb, 'pace') or [1]) >= 0.99 > statistics.median(col(rn, 'pace') or [1])
        rows_out.append('%s\tΔp99 %+.2f\tthreshold %.2f\tΔf33 %+.0f\tpace_drops %s' % (e, d, threshold, df33, cae))
        if d > threshold or df33 >= 2 or cae:
            susp.append('%s Δp99=%+.2f' % (e, d))
    for l in rows_out:
        print(l)
    if not rows_out:
        return 2, 'REGRESSION: NO-DATA (base %s without >= %d rounds in: %s)' % (s0[:10], rmin, ', '.join(without) or 'nothing')
    if susp:
        return 1, 'REGRESSION: %s (%d: %s%s)' % ('CONFIRMED' if since else 'SUSPECT', len(susp), '; '.join(susp), '; NO-DATA: ' + ', '.join(without) if without else '')
    return 0, 'REGRESSION: NO (%d scenarios%s)' % (len(rows_out), '; NO-DATA: ' + ', '.join(without) if without else '')


def keys_without(abf):
    return {c for m in re.findall(r'--without=([^\s\'"]+)', abf or '') for c in m.split(',') if c}


def _med(rs, k):
    v = col(rs, k)
    return statistics.median(v) if v else None


def ab(hist, sha, key, target, witness=None, rmin=3):
    """WINS = the tail drops (Δp99) AND fluidity does not worsen: Δf33 <= 0, pace of the change >= 0.99 and wall-time deviation from one
    frame to the next no worse than before. A missing field BLOCKS the WINS (it never counts as 0)."""
    rs = [r for r in read_hist(hist) if r['sha'].startswith(sha) and key in keys_without(r['ab']) and r.get('driver', 'metal') in ('', 'metal', None)]
    g = {}
    for r in rs:
        g.setdefault(r['scenario'], []).append(r)
    for e, l in g.items():
        for d_ in sorted({r['dir'] for r in l}):   # each batch (measurement folder) alternates on its own
            seq = ''.join(r['arm'] for r in sorted((r for r in l if r['dir'] == d_), key=lambda r: int(r['command'])))
            if seq != 'AB' * (len(seq) // 2) or not seq:
                return 2, 'AB: INVALID Δp99=? (order %s in %s; ABAB… is required)' % (seq, e)
    for e in [target] + ([witness] if witness else []):
        if sum(1 for r in g.get(e, []) if r['arm'] == 'B') < rmin:
            return 2, 'AB: INVALID Δp99=? (%s without %d rounds per arm with --without=%s)' % (e, rmin, key)
    res = {}
    for e, l in g.items():
        A, B = [r for r in l if r['arm'] == 'A'], [r for r in l if r['arm'] == 'B']
        res[e] = (statistics.median(col(A, 'p99_wall')) - statistics.median(col(B, 'p99_wall')), max(noise(A), noise(B)))
    d, rr = res[target]
    worst = [('%s %+.2f' % (e, x)) for e, (x, ru) in res.items() if e != target and x > max(1.5, 2 * ru)]
    A = [r for r in g[target] if r['arm'] == 'A']
    B = [r for r in g[target] if r['arm'] == 'B']
    fa, fb, rit, da, db = _med(A, 'f33'), _med(B, 'f33'), _med(A, 'pace'), _med(A, 'dev_wall'), _med(B, 'dev_wall')
    flu = []
    if fa is None or fb is None:
        flu.append('NO-DATA f33')
    elif fa - fb > 0:
        flu.append('Δf33 %+.0f' % (fa - fb))
    if rit is None:
        flu.append('NO-DATA pace')
    elif rit < 0.99:
        flu.append('pace %.3f < 0.99' % rit)
    if da is None or db is None:
        flu.append('NO-DATA dev_wall (REQUEST to godot-engineer: frame-to-frame wall-time deviation in SCRIPT-FPS60/SCRIPTED-WALL)')
    else:
        tol = max(0.2, 2 * max((max(col(A, 'dev_wall')) - min(col(A, 'dev_wall'))), (max(col(B, 'dev_wall')) - min(col(B, 'dev_wall')))))
        if da - db > tol:
            flu.append('Δdev %+.2f > %.2f' % (da - db, tol))
    every = A + B
    vs = '' if every and all(str(r.get('vsync', '0')) == '1' for r in every) else '; validated only without vsync (the target requires a vsync ON pass: row MEASURE-O2)'
    fl = 'Δf33 %s pace %s Δdev %s' % ('%+.0f' % (fa - fb) if None not in (fa, fb) else '?', '%.3f' % rit if rit is not None else '?',
                                      '%+.2f' % (da - db) if None not in (da, db) else '?')
    if d <= -max(1.0, 2 * rr) and not worst and not flu:
        return 0, 'AB: WINS Δp99=%+.2f %s (%s; threshold -%.2f)%s' % (d, fl, target, max(1.0, 2 * rr), vs)
    reason = '; '.join(([('worsens: ' + ', '.join(worst))] if worst else []) + ([('fluidity: ' + ', '.join(flu))] if flu else []))
    return 1, 'AB: NO-WIN Δp99=%+.2f %s (%s; threshold -%.2f%s)%s' % (d, fl, target, max(1.0, 2 * rr), '; ' + reason if reason else '', vs)


def measured(hist, sha):
    """Does that sha already have its MATRIX measurement (light run)? Only fps60 rows without --ab of type measure count: witness,
    calibrates, control and plan B carry the same integration sha and are not the light run."""
    n = sum(1 for r in read_hist(hist) if r['sha'].startswith(sha) and not r['ab'] and r.get('kind', 'measure') in ('', 'measure')
            and r.get('source', 'fps60') in ('', 'fps60') and r.get('driver', 'metal') in ('', 'metal'))
    return (0, 'MEASURED: YES (%d matrix rows of %s)' % (n, sha[:10])) if n else (1, 'MEASURED: NO (%s without matrix rows)' % sha[:10])


def meta(hist, sha, p99_max=16.7):
    """The target (D-103) is only met with a vsync ON pass (what the player sees), in addition to the one without vsync."""
    rs = [r for r in read_hist(hist) if r['sha'].startswith(sha) and r['arm'] == 'A' and not r['ab'] and str(r.get('vsync', '0')) == '1'
          and r.get('kind', 'measure') in ('', 'measure') and r.get('driver', 'metal') in ('', 'metal', None)]
    if not rs:
        return 2, 'META: NO-DATA (%s without a vsync ON pass: row MEASURE-O2; without it the target is not considered met)' % sha[:10]
    g = {}
    for r in rs:
        g.setdefault(r['scenario'], []).append(r)
    out = []
    for e, l in sorted(g.items()):
        p, f, ri = _med(l, 'p99_wall'), _med(l, 'f33'), _med(l, 'pace')
        if p is None or f is None or ri is None or p > p99_max or f > 0 or ri < 0.99:
            out.append('%s p99 %s f33 %s pace %s' % (e, p, f, ri))
    if out:
        return 1, 'META: NO (vsync ON; %d of %d outside: %s)' % (len(out), len(g), '; '.join(out[:4]))
    return 0, 'META: MET (vsync ON, %d scenarios)' % len(g)


def calibrate_load(hist, low=2.0):
    """Load threshold DERIVED from a measurement: same runs (type calibrate, A without --ab) with low load (< low) and medium load; if
    the p99 noise with medium load does not rise more than max(0.5 ms; 50 %), the queue's threshold holds (cores − 2); if it rises, `low`."""
    rs = [r for r in read_hist(hist) if r.get('kind') == 'calibrate' and r['arm'] == 'A' and not r['ab']]
    g = {}
    for r in rs:
        c = _f(r.get('load1'))
        if c is not None:
            g.setdefault(r['scenario'], {'low': [], 'media': []})['low' if c < low else 'media'].append(r)
    for e, d in sorted(g.items()):
        if len(d['low']) >= 3 and len(d['media']) >= 3:
            rb, rm = noise(d['low']), noise(d['media'])
            cm = max(_f(r['load1']) for r in d['media'])
            if rm <= max(rb + 0.5, rb * 1.5):
                return 0, 'LOAD: PROPOSES load_max=%.1f (%s: p99 noise low %.2f / medium %.2f ms with load up to %.2f; %d+%d runs)' % (
                    min(cm, float(_ncpu() - 2)), e, rb, rm, cm, len(d['low']), len(d['media']))
            return 0, 'LOAD: PROPOSES load_max=%.1f (%s: medium load raises the noise %.2f -> %.2f ms; %d+%d runs)' % (low, e, rb, rm, len(d['low']), len(d['media']))
    return 2, 'LOAD: NO-DATA (>= 3 runs of type calibrate with load < %.1f and >= 3 with medium load in the same scenario are needed)' % low


# ------------------------------------------------------------------ budget and map
def norm(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower().strip()


def read_map(p):
    m = []
    for l in open(p, encoding='utf-8'):
        if l.strip() and not l.startswith('#'):
            c = l.rstrip('\n').split('\t')
            if len(c) >= 3:
                m.append((c[0], c[1], c[2]))
    return sorted(m, key=lambda x: -len(x[0]))


def system_of(lap, map):
    for pre, sis, due in sorted(map, key=lambda x: -len(x[0])):
        if lap.startswith(pre):
            return sis, due
    return None, None


def read_table(p):
    t = {}
    if not p or not os.path.exists(p):
        return t
    for l in open(p, encoding='utf-8'):
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        if len(c) >= 4 and not set(c[0]) <= set('-: '):
            t[norm(c[0])] = _f(c[3].replace(',', '.'))
    return t


def budget(diag, table, map_p):
    txt = open(diag, encoding='utf-8', errors='replace').read()
    m = re.search(r'^DIAGCPU tail .*?attributed (-?\d+) % mean', txt, re.M)
    fs = re.findall(r'^DIAGCPU phases ms:.*\| attributed (-?\d+) %', txt, re.M)
    attr = int(m.group(1)) if m else (int(fs[-1]) if fs else None)
    if attr is None or not 95 <= attr <= 105:
        return 3, 'BUDGET: INSTRUMENT-DOES-NOT-CLOSE (attributed %s %%; outside 95-105: not deciding)' % ('no line' if attr is None else attr)
    map, tab = read_map(map_p), read_table(table)
    sis, warnings = {}, []
    mm = re.findall(r'^DIAGCPU mean per frame \(ms, n \d+\): (.*)$', txt, re.M)
    for it in (mm[-1].split(', ') if mm else []):
        p = it.rsplit(' ', 1)
        if len(p) == 2 and _f(p[1]) is not None:
            s, d = system_of(p[0], map)
            if not s:
                warnings.append(p[0])
                continue
            sis.setdefault(s, {'due': d, 'mean': 0.0, 'p99': None})['mean'] += _f(p[1])
    for lap, p99 in re.findall(r'^DIAGCPU stats (\S+) \(ms\): n \d+ max [0-9.]+ p95 [0-9.]+ p99 ([0-9.]+)', txt, re.M):
        s, d = system_of(lap, map)
        if not s:
            warnings.append(lap)
            continue
        e = sis.setdefault(s, {'due': d, 'mean': 0.0, 'p99': None})
        e['p99'] = (e['p99'] or 0.0) + float(p99)
    exc = []
    print('system\towner\tavg_ms\tp99_bound_ms\tbudget_ms\tstatus')
    for s, e in sorted(sis.items(), key=lambda x: -(x[1]['p99'] or x[1]['mean'])):
        pr = next((v for k, v in tab.items() if norm(s) in re.split(r'[^a-z0-9-]+', k)), None)
        est = 'NO-BUDGET' if pr is None else ('NO-P99' if e['p99'] is None else ('EXCEEDS' if e['p99'] > pr else 'OK'))
        if est == 'EXCEEDS':
            exc.append(s)
        print('%s\t%s\t%.2f\t%s\t%s\t%s' % (s, e['due'], e['mean'], '-' if e['p99'] is None else '%.2f' % e['p99'], '-' if pr is None else pr, est))
    for a in sorted(set(warnings)):
        print('WARNING: lap without a system in the map: %s' % a)
    if exc:
        return 1, 'BUDGET: EXCEEDS (%d: %s; attributed %d %%; p99 = bound, sum of p99 per lap)' % (len(exc), ', '.join(exc), attr)
    return 0, 'BUDGET: OK (attributed %d %%, %d systems)' % (attr, len(sis))


def map_validate(laps, map_p):
    map = read_map(map_p)
    without = [l for l in laps if not system_of(l, map)[0]]
    if without:
        return 1, 'MAP: WARNING (%d laps without a system: %s)' % (len(without), ', '.join(without))
    return 0, 'MAP: OK (%d laps with a system)' % len(laps)


# ------------------------------------------------------------------ choose and veto
def choose(cand_p):
    alive, vetoed = [], []
    with open(cand_p, encoding='utf-8') as f:
        for r in csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'):
            flag = lambda k: (r.get(k) or '').strip().lower() in ('yes', 'true', '1')
            if flag('new_content'):
                vetoed.append((r['id'], 'new content (D-104)'))
            elif flag('lever'):
                vetoed.append((r['id'], 'forbidden lever (skill §6, D-103)'))
            elif flag('visible') and not re.fullmatch(r'D-\d+', (r.get('d') or '').strip()):
                vetoed.append((r['id'], 'visible without a D- from creative-director'))
            else:
                conf = CONF.get((r.get('label') or '').strip().lower(), 0.1)
                rie = max(1, int(_f(r.get('risk')) or 3))
                alive.append(((_f(r.get('ms_tail')) or 0.0) * conf / rie, -(_f(r.get('min_godot')) or 1e9), r['id'], conf, rie))
    for v in vetoed:
        print('VETOED: %s (%s)' % v)
    if not alive:
        return 1, 'CHOSEN: NONE (%d vetoed)' % len(vetoed)
    alive.sort(reverse=True)
    v = alive[0]
    return 0, 'CHOSEN: %s value=%.2f (confidence %.1f, risk %d, %d Godot min)' % (v[2], v[0], v[3], v[4], -v[1])


CADENCE_BRF = ('view/ally_view.gd', 'view/pose_helpers.gd', 'view/elite_view.gd')
CADENCE_RE = re.compile(r'FREQUENCY_|DIST_REDUCED|DIST_FAR|\bhz\b|\.advance\(|\bnivel\b|\blod|LOD_|accum\b')


def strip_ok(d, minimum=120):
    """Frame strip of the helper trotting at 60 fps: subfolders near/ and far/ with >= 120 PNG each (2 s at 60 fps)."""
    if not d:
        return False
    return all(len(glob.glob(os.path.join(d, s, '*.png'))) >= minimum for s in ('near', 'far'))


def veto(diff, strip=None, cadence_d=None, decisions=None):
    brf, vet = None, []
    cad_ok = bool(cadence_d and re.fullmatch(r'D-\d+', cadence_d) and strip_ok(strip) and decisions and os.path.exists(decisions)
                  and re.search(r'^## ' + re.escape(cadence_d) + r'\b', open(decisions, encoding='utf-8').read(), re.M))
    for l in diff.splitlines():
        if l.startswith('+++ '):
            brf = l[6:] if l.startswith('+++ b/') else l[4:]
            continue
        if l.startswith('--- ') or l.startswith('diff --git'):
            m = re.match(r'^diff --git a/(\S+) b/(\S+)', l)
            if m:
                brf = m.group(2)
            continue
        if not brf or not l[:1] in '+-' or not l[1:].strip():
            continue
        t = l[1:]
        mot = None
        if re.search(r'physics_ticks_per_second|max_physics_steps|MAX_PHYSICS_STEPS', t):
            mot = 'physics cap'
        elif brf == 'view/quality.gd':
            mot = 'quality presets'
        elif brf.startswith('tests/fixtures/'):
            mot = 'measurement fixtures'
        elif re.fullmatch(r'tools/fps[^/]*\.sh', brf) and re.search(r'P99_MAX|_MAX\b|threshold|THRESHOLD', t):
            mot = 'probe thresholds'
        elif l[0] == '+' and brf.startswith(('view/', 'core/', 'autoload/', 'ui/')) and (
                re.search(r'(?<![A-Za-z0-9])_?without_\w+\s*(:\s*bool\s*)?:?=\s*true\b', t) or re.search(r'scripted-without"\s*,\s*"[^"]', t)):
            mot = 'switch --without enabled by default'
        elif l[0] == '+' and brf in ('project.godot', 'export_presets.cfg', 'tools/gate.sh', 'tools/fps60.sh') and '--without=' in t:
            mot = 'switch --without enabled by default'
        elif brf in CADENCE_BRF and CADENCE_RE.search(t) and not cad_ok:
            mot = 'animation cadence without a 60 fps strip (near/ and far/, >= 120 PNG) nor a D- from creative-director'
        if mot:
            vet.append('%s: %s: %s' % (brf, mot, t.strip()[:60]))
    if vet:
        return 1, 'VETO: YES (%d: %s)' % (len(vet), ' | '.join(vet[:4]))
    return 0, 'VETO: NO'


# ------------------------------------------------------------------ permission and spend
def permission(decisions, d):
    no = lambda m: (4, None, 'PERMISSION: NO (%s)' % m)
    if not re.fullmatch(r'D-\d+', str(d or '')):
        return no('format: D-nnn')
    try:
        txt = open(decisions, encoding='utf-8').read()
    except OSError:
        return no('cannot read %s' % decisions)
    secs = re.split(r'^## (?=D-\d+\b)', txt, flags=re.M)
    sec = next((s for s in secs if re.match(re.escape(d) + r'\b', s)), None)
    if sec is None:
        return no('%s does not exist' % d)
    if not re.search(r'optimi[sz]er(?!_caps)|optimizer(?!_caps)', sec, re.I):
        return no('%s does not talk about the optimizer' % d)
    if 'studio_live_caps:' in sec:
        return no('%s carries studio_live_caps: (it belongs to the live studio, not valid for both)' % d)
    if not re.search(r"Project owner's exact words", sec):
        return no('%s without "Project owner\'s exact words"' % d)
    if not re.search(r'\*\*Who\*\*:\s*the project owner\b', sec):
        return no('%s is not signed by the project owner ("**Who**: the project owner")' % d)
    m = re.search(r'optimizer_caps:\s*(.+)', sec)
    if not m:
        return no('%s without the optimizer_caps: line' % d)
    kv = dict(re.findall(r'(\w+)\s*=\s*([\w.]+)', m.group(1)))
    try:
        caps = {k: int(kv[k]) for k in CAPS}
    except (KeyError, ValueError):
        return no('%s: whole-number caps missing (%s)' % (d, ', '.join(CAPS)))
    caps['opus'] = kv.get('opus', 'no')
    if 'load_max' in kv:
        try:
            caps['load_max'] = float(kv['load_max'])
        except ValueError:
            return no('%s: load_max is not a number' % d)
    for s in secs:
        if not s.startswith(d) and re.search(r'revokes?\s+(?:the\s+)?' + re.escape(d) + r'\b', s, re.I):
            return no('%s revoked by %s' % (d, s.split('\n', 1)[0].strip()))
    return 0, caps, 'PERMISSION: OK %s %s' % (d, ' '.join('%s=%s' % kv for kv in sorted(caps.items())))


def spend_read(state):
    try:
        return json.load(open(os.path.join(state, 'state.json')))
    except (OSError, ValueError):
        return {'days': {}}


def spend_launch(state, caps, date, kind):
    """Before opening an agent (row, confirm, bisect): checks caps and counts the launch in the same step."""
    rc, l = spend_today(state, caps, date, kind)
    if rc:
        return rc, l
    n = spend_read(state)['days'].get(date, {}).get('launch', 0)
    if n >= caps['cap_launches_day']:   # hard cap for ANY type (also "other": the row owner, the director)
        return 5, 'SPEND: CAP (launches %d >= %d); the agent is not opened' % (n, caps['cap_launches_day'])
    spend_register(state, 'launch', 0, 0, date)
    if kind in ('row', 'bisect', 'cycle0'):
        spend_register(state, 'row' if kind == 'cycle0' else kind, 0, 0, date)   # cycle 0 spends the day's row
    g = spend_read(state)['days'][date]
    return 0, 'SPEND: LAUNCH %s (%d of %d launches today)' % (kind, g['launch'], caps['cap_launches_day'])


def spend_register(state, kind, min_godot, eq, date):
    e = spend_read(state)
    g = e['days'].setdefault(date, {'light': 0, 'row': 0, 'bisect': 0, 'other': 0, 'launch': 0, 'measure': 0, 'witness': 0, 'min_godot': 0.0, 'eq': 0})
    g[kind] = g.get(kind, 0) + 1
    g['min_godot'] += float(min_godot)
    g['eq'] += int(eq)
    os.makedirs(state, exist_ok=True)
    with open(os.path.join(state, 'state.json'), 'w') as f:
        json.dump(e, f, indent=1)
    return 0, 'SPEND: recorded %s %s (%.0f Godot min, %d eq today)' % (date, kind, g['min_godot'], g['eq'])


def spend_today(state, caps, date, kind=None):
    e = spend_read(state)
    g = e['days'].get(date, {})
    eq_month = sum(v.get('eq', 0) for k, v in e['days'].items() if k[:7] == date[:7])
    bad = []
    if g.get('eq', 0) >= caps['cap_eq_day']:
        bad.append('eq day %d >= %d' % (g.get('eq', 0), caps['cap_eq_day']))
    if eq_month >= caps['cap_eq_month']:
        bad.append('eq month %d >= %d' % (eq_month, caps['cap_eq_month']))
    if g.get('min_godot', 0) >= caps['cap_min_godot_day']:
        bad.append('Godot min %.0f >= %d' % (g.get('min_godot', 0), caps['cap_min_godot_day']))
    tk = {'light': 'cap_light_day', 'row': 'cap_rows_day', 'cycle0': 'cap_rows_day', 'bisect': 'cap_bisect_day'}.get(kind)
    ck = 'row' if kind == 'cycle0' else kind
    if tk and g.get(ck, 0) >= caps[tk]:
        bad.append('%s %d >= %d' % (ck, g.get(ck, 0), caps[tk]))
    if g.get('launch', 0) >= caps['cap_launches_day'] and kind in ('row', 'bisect', 'confirm', 'cycle0', 'launch'):
        bad.append('launches %d >= %d' % (g.get('launch', 0), caps['cap_launches_day']))
    if kind == 'witness':
        f0 = dt.date.fromisoformat(date)
        sem = sum(v.get('witness', 0) for k, v in e['days'].items() if 0 <= (f0 - dt.date.fromisoformat(k)).days < 7)
        if sem >= 1:
            bad.append('witness already run this week (%d in 7 days)' % sem)
    if bad:
        return 5, 'SPEND: CAP (%s); the cycle does not start' % '; '.join(bad)
    return 0, 'SPEND: OK (%s: %d eq, %.0f min Godot, month %d eq)' % (date, g.get('eq', 0), g.get('min_godot', 0), eq_month)


# ------------------------------------------------------------------ D-101 and watcher
CLOSED_RE = re.compile(r'DONE|CLOSED|DISCARDED|MERGED|WITHDRAWN|VOID', re.I)


CRITIC_CLOSED = re.compile(r'fixed|closed|discarded|cannot-reproduce', re.I)


def d_functional(repo_sha8, decisions, backlog, steps, fps60_exists, critic=None):
    """Can the daily row be opened? (D-101, example standing rule: correctness before optimisation).
    MET if (a) a D- signed by the project owner carries `d_functional_met: yes`, or (b) ALL of this, checkable: 0 open P0 rows in
    docs/BACKLOG.md (Status without DONE/CLOSED/…), LOTE-FPS60 merged (tools/fps60.sh on integration) and `gate.sh closing
    --with-real-save` green on the HEAD of integration (latest result of every closing-level step with that sha = OK, and the
    step check_save_real is present) in gate-telemetry/steps.tsv. Otherwise PENDING with the reasons."""
    try:
        txt = open(decisions, encoding='utf-8').read()
    except OSError:
        txt = ''
    for sec in re.split(r'^## (?=D-\d+\b)', txt, flags=re.M):
        if re.search(r'^\s*-?\s*d_functional_met:\s*yes\b', sec, re.M | re.I) and re.search(r'\*\*Who\*\*:\s*the project owner\b', sec):
            return 0, 'FUNCTIONAL_DEC: MET (%s of the project owner)' % sec.split('\n', 1)[0].strip()[:20]
    mot = []
    try:
        p0 = [l.split('|')[1].strip() for l in open(backlog, encoding='utf-8') if re.match(r'^\|[^|]+\|\s*P0\s*\|', l)
              and not CLOSED_RE.search(l.rstrip().rstrip('|').rsplit('|', 1)[-1])]
    except OSError:
        p0 = ['(no BACKLOG)']
    if p0:
        mot.append('%d open P0 (%s)' % (len(p0), ', '.join(p0[:4])))
    # The game-breakers named by D-101 (e.g. ROW-A, ROW-B) and the "release-critic partials" live in docs/quality/critic-log.tsv, not in
    # BACKLOG: open = severity "breaks game" not closed, or status "partial" outside G-A (what we optimize).
    if critic is not None:
        try:
            ab_ = []
            for r in csv.DictReader(open(critic, encoding='utf-8'), delimiter='\t'):
                est_ = (r.get('state_latest') or r.get('state') or '').strip()
                if (r.get('severity') == 'breaks game' and not CRITIC_CLOSED.search(est_)) or (est_ == 'partial' and r.get('group') != 'G-A'):
                    ab_.append(r.get('id', '?'))
            if ab_:
                mot.append('%d functional release-critic items open (%s)' % (len(ab_), ', '.join(ab_[:6])))
        except OSError:
            mot.append('no %s' % os.path.basename(critic))
    if not fps60_exists:
        mot.append('LOTE-FPS60 not merged')
    ult = {}
    try:
        for r in csv.DictReader(open(steps, encoding='utf-8'), delimiter='\t'):
            if r.get('level') == 'closing' and (r.get('sha') or '')[:8] == repo_sha8[:8]:
                ult[r['step']] = r.get('result')
    except OSError:
        pass
    if not ult:
        mot.append('no closing run on %s' % repo_sha8[:8])
    else:
        reds = sorted(k for k, v in ult.items() if v != 'OK')
        if reds:
            mot.append('closing with reds (%s)' % ', '.join(reds[:4]))
        if CLOSING_STEP_SAVE not in ult:
            mot.append('closing without --with-real-save (missing %s)' % CLOSING_STEP_SAVE)
    if mot:
        return 4, 'FUNCTIONAL_DEC: PENDING (%s); the daily row does not open' % '; '.join(mot)
    return 0, 'FUNCTIONAL_DEC: MET (0 P0 or functional release-critic items open, fps60 on integration, closing --with-real-save green on %s)' % repo_sha8[:8]


CONTROL_SHA = '1234abcd'   # sha of your control baseline (used to give 100+ fps); control of the environment discriminator (SKILL §2)
CYCLE0_ATTEMPTS = 2         # failed attempts (INVALID, NO-TOOL, ERROR; never PENDING) to consider a measurement discarded


def cycle0(evid, repo=None):
    """Cycle 0 = discriminate the environment BEFORE optimizing anything (H1 own work / H2 Metal wait without vsync, #114258,
    #110600). It only measures and asks for instruments; it never opens a code row. DUE (rc 0) while any of these measurements
    sealed OK in DIR/*/seal.json is missing: control with SHA 1234abcd, control of today's sha on metal, the same on vulkan
    (--driver=vulkan) and a --diag. DONE (rc 1) with all four. It also says whether MEASURE-O2 (wall dev and f33 in SCRIPTED-WALL,
    --vsync in fps_tool.sh) is already in the repo, for information only."""
    v = {'control-1234abcd': False, 'control-today-metal': False, 'control-today-vulkan': False, 'diag': False}
    bad = {}
    for sf in glob.glob(os.path.join(evid, '*', 'seal.json')):
        try:
            se = json.load(open(sf))
        except (OSError, ValueError):
            continue
        m, sha, drv = se.get('mode'), se.get('sha', ''), se.get('driver', 'metal')
        if m == 'control' and sha.startswith(CONTROL_SHA):
            k = 'control-1234abcd'
        elif m == 'control':
            k = 'control-today-vulkan' if drv == 'vulkan' else 'control-today-metal'
        elif m == 'diag':
            k = 'diag'
        else:
            continue
        if se.get('state') == 'OK':
            v[k] = True
        elif se.get('state') not in ('PENDING', None):   # PENDING is not an attempt: the machine was busy
            bad.setdefault(k, []).append(se.get('line', se.get('state', ''))[:60])
    desc = [k for k, ok in v.items() if not ok and len(bad.get(k, [])) >= CYCLE0_ATTEMPTS]
    for k in desc:   # exit: 2 attempts without an OK seal = "discarded with a reason", not an eternal DUE
        v[k] = True
    o2 = ''
    if repo:
        try:
            dem = open(os.path.join(repo, 'view', 'demo.gd'), encoding='utf-8', errors='replace').read()
            planb = open(os.path.join(repo, 'tools', 'fps_tool.sh'), encoding='utf-8', errors='replace').read()
            pl = [l for l in dem.splitlines() if 'SCRIPTED-WALL' in l and 'print' in l]
            missing = [n for n, ok in (('dev', any(' dev ' in l for l in pl)), ('wall f33', any(' f33 ' in l for l in pl)),
                                     ('--vsync', '--vsync' in planb)) if not ok]
            o2 = '; MEASURE-O2 in the repo: %s' % ('YES' if not missing else 'NO (missing %s: REQUEST to godot-engineer)' % ', '.join(missing))
        except OSError:
            o2 = '; MEASURE-O2: no view/demo.gd or tools/fps_tool.sh in %s' % repo
    missing = [k for k, ok in v.items() if not ok]
    dt_ = ('; discarded after %d attempts: %s' % (CYCLE0_ATTEMPTS, '; '.join('%s (%s)' % (k, bad[k][-1]) for k in desc))) if desc else ''
    if missing:
        return 0, 'CYCLE0: DUE (missing: %s)%s%s' % (', '.join(missing), dt_, o2)
    return 1, 'CYCLE0: DONE (sealed or discarded with a reason)%s%s' % (dt_, o2)


VERDICTS = re.compile(r'^(MEASURE \d+/\d+|REGRESSION (NO|SUSPECT|NO-DATA|CONFIRMED)|BRIEF \S+ → \S+|AB (WINS|NO-WIN)|PENDING|NO-TOOL|'
                        r'META (MET|NO|NO-DATA)|FUNCTIONAL_DEC (MET|PENDING)|GOODHART (OK|ALARM)|CONTROL |CYCLE0 (DUE|DONE))')
HDR_REG = ['date', 'agent', 'category', 'evidence', 'cause', 'proposal', 'origin']


def delivery(line, aid, seal_dir, sheet, log, state, now):
    """Each optimizer delivery leaves ONE checkable line: errors go to the watcher's log (D-102,
    error-log.tsv, origin=optimizer, with its category) and clean ones to <status>/deliveries.tsv. A clean delivery does NOT
    go to the error log: the improvement workflow reads it whole as "delivery errors"."""
    line = (line or '').strip()
    errs = []
    if not VERDICTS.match(line):
        errs.append(('opt-unknown-verdict', '1st line outside the contract: %s' % line[:60]))
    if re.match(r'^(MEASURE|REGRESSION (NO|SUSPECT|CONFIRMED)|AB |META |CONTROL )', line):
        try:
            se = json.load(open(os.path.join(seal_dir or '', 'seal.json')))
            if se.get('state') != 'OK':
                errs.append(('opt-no-seal', 'seal %s in state %s' % (seal_dir, se.get('state'))))
        except (OSError, ValueError):
            errs.append(('opt-no-seal', 'number without seal.json (%s)' % seal_dir))
    if re.match(r'AB (?:WINS)', line) and not re.search(r'Δf33 [+-]?\d+ (?:pace) [0-9.]+ Δ(?:dev) [+-][0-9.]+', line):
        errs.append(('opt-ab-no-fluidity', 'AB WINS without Δf33/pace/Δdev'))
    if re.match(r'AB (?:WINS)', line) and not re.search(r'without vsync|vsync ON', line):
        errs.append(('opt-ab-no-fluidity', 'AB WINS without saying whether it was validated with vsync'))
    if line.startswith('BRIEF'):
        try:
            ft = open(sheet, encoding='utf-8').read()
        except (OSError, TypeError):
            ft = ''
        missing = [n for n, rx in (('file:line', r'\b[\w/]+\.(gd|sh|py):\d+'), ('--without switch', r'--without='), ('run cap', r'\bcaps?\b|cap'),
                                 ('"the A/B is done by the optimizer"', r'the A/B is done by the optimizer')) if not re.search(rx, ft)]
        if missing:
            errs.append(('opt-incomplete-brief', 'brief %s without: %s' % (sheet, ', '.join(missing))))
    f = now.isoformat(timespec='seconds')
    ag = 'godot-performance-optimizer'
    if errs:
        new = not os.path.exists(log)
        os.makedirs(os.path.dirname(log) or '.', exist_ok=True)
        with open(log, 'a', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh, delimiter='\t', lineterminator='\n')
            if new:
                fh.write('# ' + '\t'.join(HDR_REG) + '\n')
            for cat, ev in errs:
                w.writerow([f, ag, cat, '%s %s: %s' % (aid or '?', ag, ev), 'the delivery does not meet the optimizer contract',
                            'agent step %s: 1st contract line + seal/fluidity/complete brief' % ag, 'optimizer'])
        return 1, 'DELIVERY: ERROR (%s) -> %s' % (', '.join(sorted({c for c, _ in errs})), log)
    os.makedirs(state, exist_ok=True)
    with open(os.path.join(state, 'deliveries.tsv'), 'a', encoding='utf-8') as fh:
        fh.write('%s\t%s\t%s\t%s\n' % (f, aid or '?', line[:120].replace('\t', ' '), seal_dir or sheet or '-'))
    return 0, 'DELIVERY: OK -> %s' % os.path.join(state, 'deliveries.tsv')


def goodhart(hist, base_sha, sha, threshold=2.0):
    """Weekly witness (outside the matrix, 10 min warm): if the matrix improves and the witness worsens more than the threshold,
    ALARM and free choice stops. Compares the latest witness with the previous one."""
    rs = read_hist(hist)
    t = sorted((r for r in rs if r.get('kind') == 'witness'), key=lambda r: r['date'])
    if len(t) < 2:
        return 2, 'GOODHART NO-DATA (%d witness(es); 2 are needed)' % len(t)
    dt_ = _f(t[-1]['p99_wall']) - _f(t[-2]['p99_wall'])
    b, n = series(rs, base_sha), series(rs, sha)
    dm = [statistics.median(col(n[e], 'p99_wall')) - statistics.median(col(b[e], 'p99_wall')) for e in n if e in b and col(b[e], 'p99_wall') and col(n[e], 'p99_wall')]
    improves = bool(dm) and statistics.median(dm) < 0
    if improves and dt_ > threshold:
        return 1, 'GOODHART ALARM (matrix %+.2f ms, witness %+.2f ms > %.1f): free choice stops' % (statistics.median(dm), dt_, threshold)
    return 0, 'GOODHART OK (matrix %s, witness %+.2f ms)' % ('%+.2f' % statistics.median(dm) if dm else '?', dt_)


# ------------------------------------------------------------------ self-test (no Godot, no real repo, without touching ~/.claude)
SCRIPTED_PLANB = ('SCRIPT-FPS60 etq={h} n 1000 fps_wall 90.0 p50_wall 7.00 p95_wall 9.00 p99_wall {p99} p999_wall 12.00 max_wall {mx} ms '
             'f16_7 3 f25 1 f33 {f33} f50 0 pace {rit} steps_mean 1.00 dev_wall 1.10 sum_wall_s 11.00 sum_delta_s 11.00 coins_moved 900 impact_pct 95 rest false')
# Example output of tools/fps_tool.sh per run (stdout; example format)
PLANB_OUT = ('FPS_PLANB: run run-min75 tool1 pass 1 (load 1,2 1,3 1,4)\nFPS_PLANB: collapse lines in the log: {col}\n'
             'run-min75 pass 1 SCRIPTED-FPS tool=tool1 seg=60 n 3600 fps 60.0 p50 16.6 p95 17.0 p99 18.0 p999 20.0 max 22.0 ms >20ms 5 >33ms {f33} >50ms 0 '
             'max1s 20.0 coins_moved {moved} impact_pct 95 steps 3600\nSCRIPTED-FPS worst 22.0@3.10s\n'
             'SCRIPTED-WALL n 3600 p50 7.00 p95 9.00 p99 {p99} max 14.00 ms sum_wall_s 60.00 sum_delta_s {sd} rest false\n'
             'SCRIPTED-PHYSICS steps_per_frame 0:10 1:3590 2:0 3:0 4:0 5:0 6:0 7:0 8:0\n')
SCRIPTED_PIT = ('SCRIPT-FPS60 etq=measure-fps n 600 fps_wall 90.0 p50_wall 7.00 p95_wall 9.00 p99_wall {p99} p999_wall 12.00 max_wall 14.00 ms '
              'f16_7 3 f25 1 f33 0 f50 0 pace 1.000 steps_mean 1.00 sum_wall_s 6.00 sum_delta_s 6.00')
LAPS_EXAMPLE = ('comp_view core_act core_advance labels events_and_rewards final_end hr_settle hr_tick hr_redraw hr_highlight '
             'hr_sort hr_shadows hr_free hr_chunk_calc hr_chunk_mesh hr_chunk_free hud player_aim build_mode_and_player tv_spawn '
             'tv_load tv_layout tv_storage tv_ui tv_list tv_batches tv_fx_data tv_fx_pre tv_fx_draw tv_fx_mesh tv_items '
             'tv_parts tv_anim tv_free zone_view').split()


class FakeWorld(World):
    def __init__(self, tmp, **kw):
        self.tmp, self.st, self.c = tmp, kw.get('st', []), kw.get('load', (0.5, 0.5, 0.5))
        self.procs = kw.get('procs', [(os.getpid(), '/opt/homebrew/bin/godot'), (1, '/sbin/launchd')])
        self.queue = kw.get('queue', 'QUEUE /tmp/x: cap 4, used 0/4 (0 slots)\n  (no slots)\n')
        self.output, self.rc, self.logs, self.env = kw.get('output', ''), kw.get('rc', 0), kw.get('logs', {}), None
        self.enf, self.outputs, self.cmds = kw.get('enf', None), list(kw.get('outputs', [])), []

    def git_status(self, repo):
        return self.st

    def sha(self, repo):
        return 'abc1234def5678'

    def load(self):
        return self.c

    def processes(self):
        return self.procs

    def queue_state(self, repo):
        return self.queue

    def home_real(self):
        return '/home/nobody-real'

    def min_since_slot(self):
        return self.enf

    def now(self):
        return dt.datetime(2025, 12, 3, 10, 0, 0)

    def run(self, cmd, env, output, cwd):
        self.env, self.cmd = dict(env), list(cmd)
        self.cmds.append(list(cmd))
        if self.outputs:
            open(output, 'w').write(self.outputs.pop(0))
            return self.rc
        if env.get('FPS60_LOGS'):
            os.makedirs(env['FPS60_LOGS'], exist_ok=True)
            for n, t in self.logs.items():
                open(os.path.join(env['FPS60_LOGS'], n), 'w').write(t + '\n')
        open(output, 'w').write(self.output)
        return self.rc


def self_test():
    import contextlib, io
    noise_out = io.StringIO()
    with contextlib.redirect_stdout(noise_out):
        failures = _self_test()
    for n in failures:
        print('  FAIL: %s' % n)
    print('SELF-TEST fps_budget: %s' % ('OK' if not failures else 'FAIL (%d)' % len(failures)))
    return 0 if not failures else 1


def _self_test():
    import contextlib, io
    failures = []
    chk = lambda n, ok: failures.append(n) if not ok else None
    tmp = tempfile.mkdtemp(prefix='presfps-auto-')
    try:
        repo = os.path.join(tmp, 'repo')
        os.makedirs(os.path.join(repo, 'tools'))
        open(os.path.join(repo, 'tools', 'fps60.sh'), 'w').write('#!/bin/bash\n')
        open(os.path.join(repo, 'tools', 'fps_tool.sh'), 'w').write('#!/bin/bash\n')
        open(os.path.join(repo, 'tools', 'lib_queue.sh'), 'w').write('#!/bin/bash\n')
        est0 = os.path.join(tmp, 'state-measure')
        row = lambda v, r, extra='': '%s   %d   %s' % (v, r, extra or '   90.0      9.00     14.00      0   1.000    1.00  OK')
        out_ok = ('FPS60: 2 scenarios\n== run-min75/tool1 ==\n%s\n      command: tools/fps_tool.sh (log L/run-min75-tool1-A1.log)\n'
                  '== pit-min50 (quality high) ==\n%s\n      command: tools/fps_game.sh (log L/pit-min50---A1.log)\nFPS60: FAIL (1 of 2)\n') % (row('A', 1), row('A', 1))
        logs_ok = {'run-min75-tool1-A1.log': SCRIPTED_PLANB.format(h='tool1', p99='12.00', mx='14.00', f33=0, rit='1.000'),
                   'pit-min50---A1.log': SCRIPTED_PIT.format(p99='40.00')}

        def M(name, **kw):
            a = argparse.Namespace(repo=kw.pop('repo', repo), out=os.path.join(tmp, name), matrix=kw.pop('matrix', True), diag=kw.pop('diag', None),
                                   ab=kw.pop('ab', ''), rounds=kw.pop('rounds', None), only=kw.pop('only', ''), seg=None, rest=kw.pop('rest', False),
                                   planb=kw.pop('planb', None), witness=kw.pop('witness', False), control=kw.pop('control', False),
                                   queue=kw.pop('queue_repo', None), load_max=kw.pop('load_max', None), vsync=kw.pop('vsync', False),
                                   calibrate=kw.pop('calibrate', False), spend_kind=kw.pop('spend_kind', None), state=est0,
                                   driver=kw.pop('driver', None))
            w = FakeWorld(tmp, **kw)
            rc, l = measure(a, w)
            return rc, l, w, a.out
        # gate
        rc, l, w, out = M('green', output=out_ok, rc=1, logs=logs_ok)
        chk('FAIL (k of n) with rc 1 and valid rows is MEASURE OK', rc == 0 and l.startswith('MEASURE: OK sha=abc1234def'))
        chk('own godot (my pid) does not count as live Godot', rc == 0)
        chk('child with temporary HOME', w.env is not None and w.env['HOME'] != '/home/nobody-real' and 'optfps-home-' in w.env['HOME'])
        chk('child with GAME_QUEUE_LOAD_MAX = the gate threshold and FPS60_LOGS', w.env and w.env.get('GAME_QUEUE_LOAD_MAX') == str(LOAD_MAX) and w.env.get('FPS60_LOGS', '').startswith(out))
        chk('default threshold = the one from lib_queue (cores − 2), not 2.5', LOAD_MAX == float(max(1, _ncpu() - 2)) or os.environ.get('BUDGET_FPS_LOAD_MAX'))
        chk('temporary HOME deleted at the end', w.env and not os.path.exists(w.env['HOME']))
        se = json.load(open(os.path.join(out, 'seal.json')))
        chk('seal with sha, load and command', se.get('sha') == 'abc1234def5678' and se.get('load_ini') and 'fps60.sh' in se.get('command', '') and 'duration_min' in se)
        r_ = M('dirty', st=[' M view/game.gd'], output=out_ok, logs=logs_ok)
        chk('dirty worktree gives INVALID', r_[0] == 3 and 'dirty worktree' in r_[1] and r_[2].env is None)
        chk('untracked report is tolerated', M('inf', st=['?? docs/reports/x.md'], output=out_ok, logs=logs_ok)[0] == 0)
        os.makedirs(os.path.join(tmp, 'empty', 'tools'), exist_ok=True)
        open(os.path.join(tmp, 'empty', 'tools', 'lib_queue.sh'), 'w').write('#!/bin/bash\n')   # with queue and without fps60.sh
        r_ = M('sinh', repo=os.path.join(tmp, 'empty'))
        chk('without fps60.sh gives NO-TOOL', r_[0] == 6 and r_[1].startswith('NO-TOOL'))
        chk('foreign live Godot gives PENDING', M('gv', procs=[(99999, '/Applications/Godot.app/Contents/MacOS/Godot')])[0] == 4)
        chk('live project-owner app gives PENDING', M('app', procs=[(99998, '/Applications/Example Game.app/Contents/MacOS/Example Game')])[0] == 4)
        chk('foreign slot in the queue gives PENDING', M('queue', queue='QUEUE x\n  SLOT 1-2  gate-closing  weight 4  pid 7  since 10:00\n')[0] == 4)
        chk('high 5-min load gives PENDING', M('c5', load=(1.0, LOAD_MAX + 0.5, 2.0))[0] == 4)
        chk('high 1-min load gives PENDING', M('c1', load=(LOAD_MAX + 0.5, 1.0, 1.0))[0] == 4)
        chk('real idle load (2.98/3.30) passes with the queue threshold', M('rest', load=(2.98, 3.30, 3.6), output=out_ok, rc=1, logs=logs_ok)[0] == 0)
        chk('--load-max 2.5 (old threshold) leaves that load in PENDING', M('old', load=(2.98, 3.30, 3.6), load_max=2.5)[0] == 4)
        r_ = M('ccli', load=(2.0, 2.0, 2.0), load_max=4.5, output=out_ok, rc=1, logs=logs_ok)
        chk('--load-max reaches the gate and the child alike', r_[0] == 0 and r_[2].env.get('GAME_QUEUE_LOAD_MAX') == '4.5')
        chk('slot released 3 min ago gives PENDING (cooling down)', M('enf', enf=3.0)[0] == 4 and 'cooling down' in M('enf2', enf=3.0)[1])
        open(os.path.join(est0, 'last_measure.json'), 'w').write(json.dumps({'end': time.time() - 3.2 * 60}))
        chk('3-min slot released by MY previous measurement passes (A/B and then witness)', M('enfp', enf=3.0, output=out_ok, rc=1, logs=logs_ok)[0] == 0)
        open(os.path.join(est0, 'last_measure.json'), 'w').write(json.dumps({'end': time.time() - 30 * 60}))
        chk('3-min foreign slot (my measurement was 30 ago) gives PENDING', M('enfa', enf=3.0)[0] == 4)
        chk('slot released 30 min ago passes', M('enf3', enf=30.0, output=out_ok, rc=1, logs=logs_ok)[0] == 0)
        chk('without queue folder (None) = cold, passes', M('enf4', enf=None, output=out_ok, rc=1, logs=logs_ok)[0] == 0)
        tmpc = tempfile.mkdtemp(dir=tmp)
        g_ = globals()
        cd0 = g_['QUEUE_DIR']
        try:
            g_['QUEUE_DIR'] = os.path.join(tmpc, 'no-exists')
            v0 = World().min_since_slot()
            g_['QUEUE_DIR'] = tmpc
            os.makedirs(os.path.join(tmpc, 'slots'))
            os.utime(os.path.join(tmpc, 'slots'), (time.time() - 1200, time.time() - 1200))
            v1 = World().min_since_slot()
            open(os.path.join(tmpc, 'slots', 'x'), 'w').write('1')
            v2 = World().min_since_slot()
        finally:
            g_['QUEUE_DIR'] = cd0
        chk('real min_since_slot: no folder None, empty 20 min, with slot 0', v0 is None and 19 <= v1 <= 21 and v2 == 0.0)
        inval = out_ok.replace(row('A', 1), row('A', 1, 'INVALID (INVALID-MEASURE: no number; repeat cold)'), 1)
        chk('load 3.0 seen by the queue (INVALID run) gives INVALID-MEASURE', M('c30', output=inval, rc=1, logs=logs_ok)[0] == 3)
        no_line = out_ok.replace(row('A', 1), row('A', 1, 'WITHOUT-LINE (rc 1: without SCRIPT-FPS60; SCRIPT ERROR)'), 1)
        chk('WITHOUT-LINE run gives INVALID-MEASURE', M('sl', output=no_line, rc=1, logs=logs_ok)[0] == 3)
        chk('without final line gives INVALID-MEASURE', M('nf', output='== x ==\n', rc=2)[0] == 3)
        chk('substituted sub-tools give INVALID-MEASURE', M('sus', output=out_ok.replace('(1 of 2)', '(1 of 2) [SUBSTITUTED sub-tools]'))[0] == 3)
        try:
            check_env(env_child({'HOME': '/home/nobody-real'}, '/home/nobody-real'), '/home/nobody-real')
            chk('child env with the real HOME fails', False)
        except ValueError:
            pass
        chk('env_child removes the GAME_HOME_REAL escape', 'GAME_HOME_REAL' not in env_child({'GAME_HOME_REAL': '1'}, '/tmp/x'))
        try:
            check_env(dict(env_child({}, tempfile.mkdtemp(dir=tmp)), GAME_HOME_REAL='1'), '/home/nobody-real')
            chk('GAME_HOME_REAL escape in the child fails', False)
        except ValueError:
            pass
        try:
            check_env(env_child({}, tempfile.mkdtemp(dir=tmp)), '/home/nobody-real')
        except ValueError:
            chk('valid temporary HOME passes check_env', False)
        try:
            e_ = env_child({}, tempfile.mkdtemp(dir=tmp))
            e_.pop('GAME_QUEUE_LOAD_MAX')
            check_env(e_, '/home/nobody-real')
            chk('child without GAME_QUEUE_LOAD_MAX fails', False)
        except ValueError:
            pass
        hr_tmp = tempfile.mkdtemp(dir=tmp)
        try:
            check_env(env_child({}, hr_tmp), hr_tmp)
            chk('child HOME equal to the real HOME fails even if temporary', False)
        except ValueError:
            pass
        g = globals()
        orig = g['env_child']
        g['env_child'] = lambda base, home, u=None: dict(base, HOME='/home/nobody-real', GAME_QUEUE_LOAD_MAX=str(LOAD_MAX if u is None else u))
        try:
            r_ = M('homereal', output=out_ok, logs=logs_ok)
        finally:
            g['env_child'] = orig
        chk('measure does not launch the child with the real HOME', r_[0] == 3 and r_[2].env is None)
        rcd, ld, wd, _ = M('diag', matrix=False, diag='run-min75/tl2', output='DIAGCPU mean per frame (ms, n 9): hud 1.0\n')
        chk('diag with DIAGCPU gives OK and carries --diag', rcd == 0 and '--diag' in wd.cmd)
        chk('diag without DIAGCPU gives INVALID', M('diag2', matrix=False, diag='run-min75/tool1', output='nothing\n')[0] == 3)
        # ingest
        h = os.path.join(tmp, 'h.tsv')
        rc, l = ingest(out, h)
        rows = read_hist(h)
        chk('ingest reads the name pit-min50---A1.log', rc == 0 and {r['scenario'] for r in rows} == {'run-min75/tool1', 'pit-min50'})
        chk('ingest extracts p99 from the canned SCRIPT-FPS60', any(r['scenario'] == 'pit-min50' and r['p99_wall'] == '40.00' for r in rows))
        chk('ingest without a seal gives rc 2', ingest(os.path.join(tmp, 'nothing'), h)[0] == 2)
        r_ = ingest(os.path.join(tmp, 'c30'), h)
        chk('ingest of an invalid measurement gives rc 2', r_[0] == 2 and 'not valid' in r_[1])
        os.makedirs(os.path.join(tmp, 'rota', 'logs'))
        json.dump({'state': 'OK', 'sha': 's'}, open(os.path.join(tmp, 'rota', 'seal.json'), 'w'))
        open(os.path.join(tmp, 'rota', 'logs', 'load0-tool1-A1.log'), 'w').write('no line\n')
        open(os.path.join(tmp, 'rota', 'logs', 'load12-tool1-A1.log'), 'w').write(logs_ok['run-min75-tool1-A1.log'] + '\n')
        r_ = ingest(os.path.join(tmp, 'rota'), h)
        chk('ingest without SCRIPT-FPS60 in a log gives rc 2', r_[0] == 2 and 'SCRIPT-FPS60 and SCRIPTED-WALL missing' in r_[1])
        # base and compare (synthetic history)
        h2 = os.path.join(tmp, 'h2.tsv')

        def hist(path, rows, dev=lambda br: 1.0, vsync=0, kind='measure'):
            with open(path, 'w', newline='') as f:
                w2 = csv.DictWriter(f, fieldnames=COLS, delimiter='\t')
                w2.writeheader()
                for i, (sha, scn, br, p99, f33, rit, abf) in enumerate(rows):
                    w2.writerow(dict({k: '' for k in COLS}, sha=sha, scenario=scn, arm=br, round=i, command=i, ab=abf, p99_wall=p99, f33=f33, pace=rit,
                                     dev_wall=dev(br), vsync=vsync, kind=kind))
        base3 = lambda e, vals: [('S0', e, 'A', v, 0, 1.0, '') for v in vals]
        hist(h2, base3('e1', [20, 23, 21]) + base3('e2', [20, 20.5, 20.25]) + [('S0', 'e3', 'A', 20, 0, 1.0, '')] * 2 +
             [('S1', 'e1', 'A', 23, 0, 1.0, '')] * 3 + [('S1', 'e2', 'A', 22.25, 0, 1.0, '')] * 3 + [('S1', 'e3', 'A', 20, 0, 1.0, '')] * 3)
        chk('base with 3 rounds measures the noise', base(h2, 'S0')[0] == 0 and json.load(open(h2 + '.base.json'))['scenarios']['e1']['noise'] == 3)
        hb = os.path.join(tmp, 'hb.tsv')
        hist(hb, [('S0', 'e3', 'A', 20, 0, 1.0, '')] * 2)
        chk('base with 2 rounds gives NO-DATA', base(hb, 'S0')[0] == 2)
        r_ = compare(h2, 'S0', 'S1')
        chk('Δ2 with noise 3 gives NO and Δ2 with noise 0.5 gives SUSPECT', r_[0] == 1 and 'e2' in r_[1] and 'e1 ' not in r_[1])
        chk('base scenario with 2 rounds comes out NO-DATA', 'NO-DATA: e3' in r_[1])
        hn = os.path.join(tmp, 'hn.tsv')
        hist(hn, base3('e1', [20, 23, 21]) + [('S1', 'e1', 'A', 23, 0, 1.0, '')] * 3)
        chk('Δ2 within the noise gives NO', compare(hn, 'S0', 'S1')[0] == 0)
        hf = os.path.join(tmp, 'hf.tsv')
        hist(hf, base3('e1', [20, 23, 21]) + [('S1', 'e1', 'A', 21, 2, 1.0, '')] * 3)
        chk('f33 +2 gives SUSPECT', compare(hf, 'S0', 'S1')[0] == 1)
        hr = os.path.join(tmp, 'hr.tsv')
        hist(hr, base3('e1', [20, 23, 21]) + [('S1', 'e1', 'A', 21, 0, 0.98, '')] * 3)
        chk('pace 0.98 gives SUSPECT', compare(hr, 'S0', 'S1')[0] == 1)
        chk('compare without a base gives NO-DATA', compare(hb, 'S0', 'S1')[0] == 2)
        # ab
        ha = os.path.join(tmp, 'ha.tsv')
        f = "--ab='--without=comp,hud'"
        abab = lambda e, a, b: [x for i in range(3) for x in (('S', e, 'A', a[i], 0, 1, f), ('S', e, 'B', b[i], 0, 1, f))]
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2]) + abab('tes', [15, 15.2, 15.1], [15, 15.1, 15.2]))
        chk('AB ABAB with a gain gives WINS', ab(ha, 'S', 'comp', 'obj', 'tes')[0] == 0)
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2]) + abab('tes', [19, 19.2, 19.1], [15, 15.1, 15.2]))
        chk('AB with the witness worse gives NO-WIN', ab(ha, 'S', 'comp', 'obj', 'tes')[0] == 1)
        hist(ha, abab('obj', [20.5, 20.6, 20.4], [21, 21.1, 21.2]))
        chk('AB with a gain under the threshold gives NO-WIN', ab(ha, 'S', 'comp', 'obj')[0] == 1)
        hist(ha, [('S', 'obj', b, 20, 0, 1, f) for b in 'AABBAABB'])
        chk('AB with AABB order gives INVALID', ab(ha, 'S', 'comp', 'obj')[0] == 2)
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2]))
        chk('AB without the requested witness gives INVALID', ab(ha, 'S', 'comp', 'obj', 'tes')[0] == 2)
        chk('AB with another key does not count the rows', ab(ha, 'S', 'vol', 'obj')[0] == 2)
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2])[:4])
        chk('AB with 2 rounds per arm gives INVALID', ab(ha, 'S', 'comp', 'obj')[0] == 2)
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2]))
        with open(ha, 'a', newline='') as fa:   # 2nd batch of the same sha and key in another folder: its order starts again at 0
            w3 = csv.DictWriter(fa, fieldnames=COLS, delimiter='\t')
            for i, (b_, v_) in enumerate([('A', 18.1), ('B', 21.1), ('A', 18.3), ('B', 21.3)]):
                w3.writerow(dict({k: '' for k in COLS}, sha='S', dir='/other', scenario='obj', arm=b_, round=i, command=i, ab=f, p99_wall=v_, f33=0, pace=1, dev_wall=1.0))
        chk('AB with two ABAB batches of the same sha is not INVALID', ab(ha, 'S', 'comp', 'obj')[0] == 0)
        # real chain measure --ab → ingest → ab
        seq = [(v, r) for r in (1, 2, 3) for v in 'AB']
        out_ab = '== run-min75/tool1 ==\n' + ''.join('%s\n      command: x (log L/run-min75-tool1-%s%d.log)\n' % (row(v, r), v, r) for v, r in seq) + 'FPS60: OK (1 of 1)\n'
        logs_ab = {'run-min75-tool1-%s%d.log' % (v, r): SCRIPTED_PLANB.format(h='tool1', p99='12.00' if v == 'A' else '15.00', mx='14.00', f33=0, rit='1.000') for v, r in seq}
        r_ = M('abreal', ab='--without=comp,hud', rounds=3, only='run-min75/tool1', output=out_ab, logs=logs_ab)
        hab = os.path.join(tmp, 'hab.tsv')
        chk('real chain: measure --ab passes --ab and --only to fps60', r_[0] == 0 and '--ab=--without=comp,hud' in r_[2].cmd and '--only=run-min75/tool1' in r_[2].cmd)
        chk('real chain: ingest + ab gives WINS', ingest(r_[3], hab)[0] == 0 and ab(hab, 'abc1234', 'hud', 'run-min75/tool1')[0] == 0)
        chk('idle --only is translated to the fps60 name', only_fps60('load0/tool1') == 'load0' and only_fps60('run-min75/tool1') == 'run-min75/tool1'
            and only_fps60('pit-min50') == 'pit-min50' and '--only=load0' in M('only', only='load0/tool1', output=out_ok, logs=logs_ok)[2].cmd)
        r_ = M('solo0', only='nothing', output='FPS60: FAIL (0 scenarios with --only=none)\n', rc=2)
        chk('--only without scenarios gives its own message', r_[0] == 3 and 'matches no' in r_[1])
        # budget and map
        map = os.path.join(HERE, 'systems.tsv')
        chk('systems.tsv covers the 35 example laps', len(LAPS_EXAMPLE) == 35 and map_validate(LAPS_EXAMPLE, map)[0] == 0)
        chk('lap without a system gives WARNING', map_validate(LAPS_EXAMPLE + ['elite_pose'], map)[0] == 1)
        chk('longest prefix wins', system_of('comp_view', [('c', 'x', 'y'), ('comp_view', 'helpers-view', 'z')])[0] == 'helpers-view')
        dg = os.path.join(tmp, 'diag.log')
        tab = os.path.join(tmp, 'table.md')
        open(tab, 'w').write('| system | laps | owner | p99 budget in the tail (ms) | measured | status |\n|---|---|---|---|---|---|\n'
                             '| pile | hr_* | godot-engineer | 6,0 | - | - |\n| hud | hud | pc-ui-designer | 1,0 | - | - |\n')
        body = ('DIAGCPU mean per frame (ms, n 900): hr_chunk_calc 2.10, hud 0.90, tv_list 0.30\n'
                  'DIAGCPU stats hr_chunk_calc (ms): n 900 max 6.00 p95 4.00 p99 5.00 | dt p99 24.0\nDIAGCPU stats hud (ms): n 900 max 3.00 p95 1.50 p99 %s | dt p99 24.0\n')
        open(dg, 'w').write(body % '2.00' + 'DIAGCPU tail (frames > 20 ms with phases, n 40): attributed 54 % mean | wait 1.0\n')
        chk('attributed 54 % gives INSTRUMENT-DOES-NOT-CLOSE', budget(dg, tab, map)[0] == 3)
        open(dg, 'w').write(body % '2.00' + 'DIAGCPU phases ms: wait 1.0 | physics 2.0 (marked 1.0, without mark 1.0) | process 9.0 | draw 3.0 (render_cpu 1, gpu 0, preparation 0) | attributed 99 %\n')
        r_ = budget(dg, tab, map)
        chk('hud over its budget gives EXCEEDS', r_[0] == 1 and 'hud' in r_[1] and 'pile' not in r_[1])
        open(dg, 'w').write(body % '0.80' + 'DIAGCPU tail (frames > 20 ms with phases, n 40): attributed 101 % mean | wait 1.0\n')
        chk('everything under budget gives OK', budget(dg, tab, map)[0] == 0)
        open(dg, 'w').write(body % '0.80')
        chk('without a phases line gives INSTRUMENT-DOES-NOT-CLOSE', budget(dg, tab, map)[0] == 3)
        open(tab, 'a').write('| physics/simulation | core_* | godot-engineer | 1,0 | - | - |\n')
        open(dg, 'w').write('DIAGCPU mean per frame (ms, n 9): io_user 0.5, core_advance 0.4\nDIAGCPU stats io_user (ms): n 9 max 3.00 p95 2.00 p99 2.50 | dt p99 20.0\n'
                            'DIAGCPU stats core_advance (ms): n 9 max 1.00 p95 0.50 p99 0.60 | dt p99 20.0\nDIAGCPU tail (frames > 20 ms with phases, n 4): attributed 100 % mean | x\n')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            r_ = budget(dg, tab, map)
        chk('io does not inherit the simulation budget (whole word)', r_[0] == 0 and re.search(r'^io\t.*NO-BUDGET$', buf.getvalue(), re.M)
            and re.search(r'^simulation\t.*\t1.0\tOK$', buf.getvalue(), re.M))
        # choose
        cp = os.path.join(tmp, 'c.tsv')
        hdr = 'id\tms_tail\tlabel\trisk\tvisible\td\tlever\tnew_content\tmin_godot\n'
        open(cp, 'w').write(hdr + 'VIS\t9\tmeasured\t1\tyes\t-\tno\tno\t30\nC\t4\tmeasured\t2\tno\t-\tno\tno\t60\nB\t4\tderived\t1\tno\t-\tno\tno\t30\n'
                            'A\t4\tmeasured\t2\tno\t-\tno\tno\t20\nPAL\t20\tmeasured\t1\tno\t-\tyes\tno\t5\nNEW\t20\tmeasured\t1\tno\t-\tno\tyes\t5\n')
        r_ = choose(cp)
        chk('choose: visible without D- and lever and new content vetoed; tie broken by fewer Godot min', r_[1].startswith('CHOSEN: A '))
        open(cp, 'w').write(hdr + 'VIS\t9\tmeasured\t1\tyes\tD-901\tno\tno\t30\nA\t4\tmeasured\t1\tno\t-\tno\tno\t60\n')
        chk('choose: visible WITH D- competes', choose(cp)[1].startswith('CHOSEN: VIS '))
        open(cp, 'w').write(hdr + 'S\t9\tassumed\t1\tno\t-\tno\tno\t30\nM\t2\tmeasured\t1\tno\t-\tno\tno\t60\n')
        chk('choose: confidence weighs (assumption 9 < measured 2)', choose(cp)[1].startswith('CHOSEN: M '))
        # veto
        d0 = 'diff --git a/view/player.gd b/view/player.gd\n--- a/view/player.gd\n+++ b/view/player.gd\n@@ -1 +1 @@\n-var x := 1\n+var x := 2\n'
        chk('veto: clean diff gives NO', veto(d0)[0] == 0)
        chk('veto: physics_ticks_per_second gives VETO', veto(d0 + 'diff --git a/project.godot b/project.godot\n+++ b/project.godot\n+common/physics_ticks_per_second=30\n')[0] == 1)
        chk('veto: quality preset gives VETO', veto(d0 + 'diff --git a/view/quality.gd b/view/quality.gd\n+++ b/view/quality.gd\n-\t"fog": true,\n+\t"fog": false,\n')[0] == 1)
        chk('veto: fixture gives VETO', veto('diff --git a/tests/fixtures/a.json b/tests/fixtures/a.json\n+++ b/tests/fixtures/a.json\n+{}\n')[0] == 1)
        chk('veto: P99_MAX in tools/fps gives VETO', veto('diff --git a/tools/fps_tool.sh b/tools/fps_tool.sh\n+++ b/tools/fps_tool.sh\n+P99_MAX=25\n')[0] == 1)
        chk('veto: --without switch enabled by default gives VETO', veto('diff --git a/view/game.gd b/view/game.gd\n+++ b/view/game.gd\n+var without_comp: bool = true\n')[0] == 1)
        vj = 'diff --git a/view/effects.gd b/view/effects.gd\n+++ b/view/effects.gd\n'
        chk('veto: real form "var _without_x := true" gives VETO', veto(vj + '+var _without_llama := true\n')[0] == 1)
        chk('veto: real form "var without_x := false" does not give VETO', veto(vj + '+var without_process := false\n')[0] == 0)
        chk('veto: --script-without with a default value gives VETO', veto(vj + '+\t\tfor sn in j._arg("scripted-without", "comp").split(","):\n')[0] == 1)
        # permission
        dec = os.path.join(tmp, 'dec.md')
        ok_sec = ('## D-20\n- **Date**: x. **Who**: the project owner.\n- **Project owner\'s exact words**: "yes"\n- **Decision**: permanent optimizer.\n'
                  '- optimizer_caps: cap_eq_day=5000000 · cap_eq_month=90000000 · cap_rows_day=1 · cap_light_day=2 · cap_min_godot_day=180 · cap_bisect_day=3 · cap_launches_day=3 · load_max=6 · opus=no\n')
        open(dec, 'w').write('# Decisions\n' + ok_sec)
        rp = permission(dec, 'D-20')
        chk('valid permission gives OK with caps', rp[0] == 0 and rp[1]['cap_min_godot_day'] == 180)
        open(dec, 'w').write(ok_sec + '- studio_live_caps: cap_eq_day=1 cap_eq_month=2\n')
        chk('D- with studio_live_caps is rejected', permission(dec, 'D-20')[0] == 4)
        open(dec, 'w').write(ok_sec + '## D-21\n- **Who**: the project owner. Revokes D-20.\n')
        chk('revoked D- is rejected', permission(dec, 'D-20')[0] == 4)
        open(dec, 'w').write(ok_sec.replace("Project owner's exact words", 'Quote'))
        chk('D- without the project owner\'s exact words is rejected', permission(dec, 'D-20')[0] == 4)
        open(dec, 'w').write(ok_sec.replace('permanent optimizer', 'something else'))
        chk('D- that does not talk about the optimizer is rejected', permission(dec, 'D-20')[0] == 4)
        open(dec, 'w').write(ok_sec.replace('cap_bisect_day=3 · ', ''))
        chk('D- with one cap missing is rejected', permission(dec, 'D-20')[0] == 4)
        # spend
        est = os.path.join(tmp, 'state')
        caps = rp[1]
        chk('empty spend gives OK', spend_today(est, caps, '2025-12-03', 'row')[0] == 0)
        spend_register(est, 'row', 30, 1000, '2025-12-03')
        chk('second row of the day gives CAP', spend_today(est, caps, '2025-12-03', 'row')[0] == 5)
        chk('a light run with a row done does fit', spend_today(est, caps, '2025-12-03', 'light')[0] == 0)
        spend_register(est, 'other', 160, 0, '2025-12-03')
        chk('180 Godot min gives CAP', spend_today(est, caps, '2025-12-03')[0] == 5)
        spend_register(est, 'other', 0, 89999999, '2025-12-01')
        chk('month eq gives CAP another day of the month', spend_today(est, caps, '2025-12-20')[0] == 5)
        chk('month eq does not count the next month', spend_today(est, caps, '2026-01-02')[0] == 0)
        chk('permission reads load_max from the D-', caps.get('load_max') == 6.0)
        est2 = os.path.join(tmp, 'state2')
        chk('launching a row counts launch and row', spend_launch(est2, caps, '2025-12-04', 'row')[0] == 0 and spend_read(est2)['days']['2025-12-04']['launch'] == 1)
        chk('2nd row of the day is not launched', spend_launch(est2, caps, '2025-12-04', 'row')[0] == 5)
        spend_launch(est2, caps, '2025-12-04', 'confirm')
        spend_launch(est2, caps, '2025-12-04', 'confirm')
        chk('4th launch with cap 3 is not launched', spend_launch(est2, caps, '2025-12-04', 'confirm')[0] == 5)
        chk('4th launch of type "other" neither (hard cap for every type)', spend_launch(est2, caps, '2025-12-04', 'other')[0] == 5)
        est5 = os.path.join(tmp, 'state5')
        chk('3 "other" launches fit and the 4th does not', [spend_launch(est5, caps, '2025-12-06', 'other')[0] for _ in range(4)] == [0, 0, 0, 5])
        chk('spend today --type confirm with the launch cap full gives CAP', spend_today(est5, caps, '2025-12-06', 'confirm')[0] == 5)
        spend_register(est2, 'witness', 12, 0, '2025-12-01')
        chk('witness twice in 7 days gives CAP', spend_today(est2, caps, '2025-12-05', 'witness')[0] == 5 and spend_today(est2, caps, '2025-12-09', 'witness')[0] == 0)
        g0 = dict(spend_read(est0)['days'].get('2025-12-03', {}))
        chk('measure records its own spend (measurements and Godot min)', g0.get('measure', 0) >= 1 and 'min_godot' in g0)
        chk('measure that runs nothing records no spend', M('gvcero', procs=[(99997, '/x/Godot')])[0] == 4 and spend_read(est0)['days']['2025-12-03'].get('measure') == g0.get('measure'))
        planb = lambda p99, f33=0, col=0, moved=900, sd='60.00': PLANB_OUT.format(p99=p99, f33=f33, col=col, moved=moved, sd=sd)
        salB = [planb('12.00' if i % 2 == 0 else '15.00') for i in range(6)]
        r_ = M('planb', matrix=False, planb='run-min75/tool1', ab='--without=comp', rounds=3, outputs=salB)
        chk('plan B: 6 ABABAB runs, B carries --without', r_[0] == 0 and len(r_[2].cmds) == 6 and all(('--without=comp' in c) == (i % 2 == 1) for i, c in enumerate(r_[2].cmds)))
        chk('plan B: seal with the real order', json.load(open(os.path.join(r_[3], 'seal.json')))['runs'][:2] == ['run-min75-tool1-A1.log', 'run-min75-tool1-B1.log'])
        hpb = os.path.join(tmp, 'hpb.tsv')
        ri = ingest(r_[3], hpb)
        fpb = read_hist(hpb)
        chk('ingest reads SCRIPTED-WALL (wall p99, pace from sums, f33 from SCRIPTED-FPS)', ri[0] == 0 and len(fpb) == 6 and fpb[0]['p99_wall'] == '12.00'
            and fpb[0]['pace'] == '1.000' and fpb[0]['f33'] == '0' and fpb[0]['source'] == 'wall+delta' and fpb[0]['p999_wall'] == '')
        chk('ingest: pace from sums 0.98', abs(float((fields_wall(planb('12.00', sd='58.80')) or {}).get('pace') or 0) - 0.98) < 1e-6)
        ra = ab(hpb, 'abc1234', 'comp', 'run-min75/tool1')
        chk('plan B without dev_wall: good Δp99 but NO-WIN (REQUEST, never 0 by default)', ra[0] == 1 and 'NO-DATA dev_wall' in ra[1])
        r_ = M('planb-col', matrix=False, planb='run-min75/tool1', ab='--without=comp', rounds=3, outputs=[planb('12.00', col=2)] + salB[1:])
        chk('plan B with a collapse gives INVALID-MEASURE and stops', r_[0] == 3 and 'collapse' in r_[1] and len(r_[2].cmds) == 1)
        chk('plan B without moved coins gives INVALID-MEASURE', M('planb-moved', matrix=False, planb='run-min75/tool1', outputs=[planb('12.00', moved=0)])[0] == 3)
        chk('plan B at idle does not require coins', M('planb-rep', matrix=False, planb='load0/tool1', rest=True, outputs=[planb('12.00', moved=0)])[0] == 0)
        chk('plan B without SCRIPTED-WALL gives INVALID-MEASURE', M('planb-sp', matrix=False, planb='run-min75/tool1', outputs=[planb('12.00').split('SCRIPTED-WALL')[0]])[0] == 3)
        chk('plan B with an --ab that is not --without= is rejected', M('planb-ab', matrix=False, planb='run-min75/tool1', ab='--sec=5')[0] == 2)
        chk('--vsync with a tool that does not accept it gives NO-TOOL (does not seal vsync=1)', M('vs0', vsync=True, output=out_ok, rc=1, logs=logs_ok)[0] == 6)
        repo_v = os.path.join(tmp, 'repo_v')
        shutil.copytree(repo, repo_v)
        open(os.path.join(repo_v, 'tools', 'fps60.sh'), 'w').write('#!/bin/bash\n# --vsync) VSYNC=1 ;;\n')
        r_ = M('vs1', repo=repo_v, vsync=True, output=out_ok, rc=1, logs=logs_ok)
        chk('--vsync with a tool that accepts it: passes and seals vsync=1', r_[0] == 0 and '--vsync' in r_[2].cmd and json.load(open(os.path.join(r_[3], 'seal.json')))['vsync'] == 1)
        chk('two modes at once is rejected', M('dos', matrix=True, planb='run-min75/tool1')[0] == 2)
        r_ = M('witness', matrix=False, witness=True, outputs=[planb('20.00')])
        chk('witness: r2-min70 tool1 600 s, type witness in the seal', r_[0] == 0 and '--scenario=%s' % WITNESS_SCN in r_[2].cmds[0] and '--sec=600' in r_[2].cmds[0]
            and json.load(open(os.path.join(r_[3], 'seal.json')))['kind'] == 'witness')
        ingest(r_[3], hpb)
        chk('measured: plan B and witness of the sha do not count as light', measured(hpb, 'abc1234')[0] == 1)
        chk('measured: matrix rows do', measured(h, 'abc1234')[0] == 0)
        r3 = M('planb3', matrix=False, planb='run-min75/tool1', rounds=3, outputs=[planb('12.00'), planb('12.50'), planb('12.20')])
        hb3 = os.path.join(tmp, 'hb3.tsv')
        chk('plan B without --ab: 3 A runs ingested', r3[0] == 0 and ingest(r3[3], hb3)[0] == 0 and len(read_hist(hb3)) == 3)
        chk('base does not mix plan B (wall+delta) with the matrix', base(hb3, 'abc1234')[0] == 2)
        chk('measured: 3 plan B rows without --ab are not the light run', measured(hb3, 'abc1234')[0] == 1)
        hcal = os.path.join(tmp, 'hcal.tsv')
        hist(hcal, base3('e1', [20, 23, 21]), kind='calibrate')
        chk('base does not use calibration runs of the matrix', base(hcal, 'S0')[0] == 2)
        chk('witness row does not enter the matrix base', any(r['kind'] == 'witness' for r in read_hist(hpb))
            and all(r['kind'] != 'witness' for rs in series(read_hist(hpb), 'abc1234').values() for r in rs))
        ctrl = os.path.join(tmp, 'ctrl')
        os.makedirs(os.path.join(ctrl, 'tools'))
        open(os.path.join(ctrl, 'tools', 'fps_game.sh'), 'w').write('#!/bin/bash\n')
        chk('control without --queue is rejected', M('ctl0', matrix=False, control=True, repo=ctrl)[0] == 2)
        chk('old SHA without lib_queue and without --queue: never runs without a queue', M('ctl1', matrix=False, planb='run-min75/tool1', repo=ctrl)[0] in (2, 6))
        r_ = M('ctl', matrix=False, control=True, repo=ctrl, queue_repo=repo, outputs=['import\n', 'FPS game: 112.0 fps (p99 9.1 ms)\n'])
        chk('control: imports first and goes through the integration lib_queue with a temporary HOME', r_[0] == 0 and len(r_[2].cmds) == 2 and '--import' in r_[2].cmds[0]
            and r_[2].cmds[1][:6] == [os.path.join(repo, 'tools', 'lib_queue.sh'), 'run', 'opt-control', '1', '--exclusive', '--']
            and r_[2].cmds[1][6] == os.path.join(ctrl, 'tools', 'fps_game.sh') and 'optfps-home-' in r_[2].env['HOME'])
        chk('control without a FPS game line gives INVALID-MEASURE', M('ctl2', matrix=False, control=True, repo=ctrl, queue_repo=repo, outputs=['i\n', 'nothing\n'])[0] == 3)
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2]))
        rg = ab(ha, 'S', 'comp', 'obj')
        chk('AB WINS says Δf33/pace/Δdev and "only without vsync"', rg[0] == 0 and re.search(r'Δf33 \+0 pace 1.000 Δdev \+0.00', rg[1]) and 'only without vsync' in rg[1])
        hist(ha, [x for i in range(3) for x in (('S', 'obj', 'A', 18 + i * 0.1, 2, 1, f), ('S', 'obj', 'B', 21 + i * 0.1, 0, 1, f))])
        chk('AB with worse f33 gives NO-WIN', ab(ha, 'S', 'comp', 'obj')[0] == 1)
        hist(ha, [x for i in range(3) for x in (('S', 'obj', 'A', 18 + i * 0.1, 0, 0.98, f), ('S', 'obj', 'B', 21 + i * 0.1, 0, 1, f))])
        chk('AB with pace 0.98 gives NO-WIN', ab(ha, 'S', 'comp', 'obj')[0] == 1)
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2]), dev=lambda br: 2.0 if br == 'A' else 1.0)
        chk('AB with worse wall deviation gives NO-WIN', ab(ha, 'S', 'comp', 'obj')[0] == 1)
        hist(ha, [x for i in range(3) for x in (('S', 'obj', 'A', 18 + i * 0.1, '', 1, f), ('S', 'obj', 'B', 21 + i * 0.1, '', 1, f))])
        chk('AB without f33 does not count as 0: NO-WIN', ab(ha, 'S', 'comp', 'obj')[0] == 1 and 'NO-DATA f33' in ab(ha, 'S', 'comp', 'obj')[1])
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2]), vsync=1)
        chk('AB with vsync ON carries no notice', ab(ha, 'S', 'comp', 'obj')[0] == 0 and 'only without vsync' not in ab(ha, 'S', 'comp', 'obj')[1])
        hm = os.path.join(tmp, 'hm.tsv')
        hist(hm, base3('e1', [14, 15, 15.5]))
        chk('meta without a vsync ON pass gives NO-DATA', meta(hm, 'S0')[0] == 2)
        hist(hm, base3('e1', [14, 15, 15.5]), vsync=1)
        chk('meta with vsync ON and p99 <= 16.7 gives MET', meta(hm, 'S0')[0] == 0)
        hist(hm, base3('e1', [14, 18, 19]), vsync=1)
        chk('meta with vsync ON and p99 18 gives NO', meta(hm, 'S0')[0] == 1)
        hc = os.path.join(tmp, 'hc.tsv')

        def calib(vals):
            with open(hc, 'w', newline='') as fc:
                w4 = csv.DictWriter(fc, fieldnames=COLS, delimiter='\t')
                w4.writeheader()
                for i, (c_, p_) in enumerate(vals):
                    w4.writerow(dict({k: '' for k in COLS}, sha='S', scenario='e', arm='A', command=i, p99_wall=p_, load1=c_, kind='calibrate'))
        calib([(1.2, 20), (1.4, 20.6), (1.5, 20.3), (3.6, 20.1), (4.1, 20.8), (3.9, 20.4)])
        rc_ = calibrate_load(hc)
        chk('calibrate: same noise with medium load proposes its measured ceiling (4.1)', rc_[0] == 0 and 'load_max=4.1' in rc_[1])
        calib([(1.2, 20), (1.4, 20.6), (1.5, 20.3), (3.6, 20.1), (4.1, 23.8), (3.9, 21.4)])
        chk('calibrate: medium load raises the noise = proposes 2.0', 'load_max=2.0' in calibrate_load(hc)[1])
        calib([(1.2, 20), (3.6, 20.1)])
        chk('calibrate with 1+1 runs gives NO-DATA', calibrate_load(hc)[0] == 2)
        dc = 'diff --git a/view/ally_view.gd b/view/ally_view.gd\n+++ b/view/ally_view.gd\n+\t\tvar hz := FREQUENCY_FAR * 0.5\n'
        chk('veto: lowering Hz of comp_view without a strip or D- gives VETO', veto(dc)[0] == 1 and 'cadence' in veto(dc)[1])
        strip = os.path.join(tmp, 'strip')
        for sd_ in ('near', 'far'):
            os.makedirs(os.path.join(strip, sd_))
            for k in range(120):
                open(os.path.join(strip, sd_, '%03d.png' % k), 'w').write('x')
        open(dec, 'w').write(ok_sec + '## D-30\n- **Who**: creative-director. Far helper cadence at 5 Hz approved after looking at the strip.\n')
        chk('veto: cadence with a 120+120 strip and an existing D- passes', veto(dc, strip, 'D-30', dec)[0] == 0)
        chk('veto: cadence with a nonexistent D- gives VETO', veto(dc, strip, 'D-39', dec)[0] == 1)
        os.remove(os.path.join(strip, 'far', '000.png'))
        chk('veto: 119-frame far strip gives VETO', veto(dc, strip, 'D-30', dec)[0] == 1)
        bl = os.path.join(tmp, 'BACKLOG.md')
        pa = os.path.join(tmp, 'steps.tsv')
        open(bl, 'w').write('| Id | P | x | State |\n| B-1 | P0 | breaks | **DONE en integration** |\n| B-2 | P1 | something | open |\n')
        hdr_p = 'date\tlevel\tstep\tseconds\tresult\trc\tload_before\tload_after\tsha\n'
        open(pa, 'w').write(hdr_p + 'x\tclosing\tcheck\t1\tFAILURE\t1\t1\t1\tabcd1234\nx\tclosing\tcheck\t1\tOK\t0\t1\t1\tabcd1234\nx\tclosing\tcheck_save_real\t1\tOK\t0\t1\t1\tabcd1234\n')
        chk('D-101 with 0 open P0, fps60 and green closing with real save = MET', d_functional('abcd1234ff', dec, bl, pa, True)[0] == 0)
        chk('D-101 without fps60 = PENDING', d_functional('abcd1234ff', dec, bl, pa, False)[0] == 4)
        chk('D-101 with a closing of another sha = PENDING', d_functional('eeee1234ff', dec, bl, pa, True)[0] == 4)
        open(bl, 'a').write('| B-9 | P0 | it hangs | in progress |\n')
        chk('D-101 with an open P0 = PENDING', d_functional('abcd1234ff', dec, bl, pa, True)[0] == 4 and 'B-9' in d_functional('abcd1234ff', dec, bl, pa, True)[1])
        open(pa, 'w').write(hdr_p + 'x\tclosing\tcheck\t1\tOK\t0\t1\t1\tabcd1234\n')
        open(bl, 'w').write('| Id | P | x | State |\n')
        chk('D-101 with closing without real save = PENDING', d_functional('abcd1234ff', dec, bl, pa, True)[0] == 4 and 'check_save_real' in d_functional('abcd1234ff', dec, bl, pa, True)[1])
        open(dec, 'a').write('## D-31\n- **Who**: creative-director.\n- d_functional_met: yes\n')
        critic = os.path.join(tmp, 'critic.tsv')
        hdr_s = 'id\tgroup\tpoint\tseverity\tstate\tstate_latest\n'
        open(critic, 'w').write(hdr_s + 'T1\tG-A\tfps\tserious\tpartial\tpartial\nT8\tG-X\tx\tbreaks game\tto-reproduce\tcannot-reproduce\n'
                             'V12\tG-X\tx\tbreaks game\tto-reproduce\tfixed-in-integration\n')
        open(pa, 'w').write(hdr_p + 'x\tclosing\tcheck\t1\tOK\t0\t1\t1\tabcd1234\nx\tclosing\tcheck_save_real\t1\tOK\t0\t1\t1\tabcd1234\n')
        chk('D-101: closed release-critic items and a G-A partial do not block', d_functional('abcd1234ff', dec, bl, pa, True, critic)[0] == 0)
        open(critic, 'a').write('ROW-A\tG-PINNED\tx\tbreaks game\tpartial\tpartial\n')
        chk('D-101: game-breaker ROW-A partial blocks', d_functional('abcd1234ff', dec, bl, pa, True, critic)[0] == 4 and 'ROW-A' in d_functional('abcd1234ff', dec, bl, pa, True, critic)[1])
        open(critic, 'w').write(hdr_s + 'ROW-B\tG-A\tx\tbreaks game\tto-reproduce\tto-reproduce\n')
        chk('D-101: game-breaker to reproduce blocks', d_functional('abcd1234ff', dec, bl, pa, True, critic)[0] == 4)
        open(critic, 'w').write(hdr_s + 'C2\tG-X\tx\tmoderate\tpartial\tpartial\n')
        chk('D-101: functional release-critic partial blocks', d_functional('abcd1234ff', dec, bl, pa, True, critic)[0] == 4)
        chk('D-101 marked by someone who is not the project owner is not valid', d_functional('ffff0000', dec, bl, pa, True)[0] == 4)
        open(dec, 'a').write('## D-32\n- **Who**: the project owner.\n- d_functional_met: yes\n')
        chk('D-101 with a D- from the project owner that marks it = MET', d_functional('ffff0000', dec, bl, pa, False)[0] == 0)
        reg = os.path.join(tmp, 'live', 'error-log.tsv')
        e3 = os.path.join(tmp, 'state3')
        now_ = dt.datetime(2025, 12, 3, 10, 0)
        chk('delivery with an OK seal goes to deliveries.tsv, not to the log', delivery('MEASURE 9/14 sha x', 'a1', os.path.join(tmp, 'green'), None, reg, e3, now_)[0] == 0
            and not os.path.exists(reg) and len(open(os.path.join(e3, 'deliveries.tsv')).readlines()) == 1)
        r_ = delivery('AB WINS Δp99=-3.00 (obj)', 'a2', os.path.join(tmp, 'green'), None, reg, e3, now_)
        chk('AB WINS without fluidity or vsync goes to the log with its category', r_[0] == 1 and 'opt-ab-no-fluidity' in open(reg).read() and '\toptimizer\n' in open(reg).read())
        chk('AB WINS with vsync stated but without Δf33/pace/Δdev goes to the log', delivery('AB WINS Δp99=-3.00 (obj); validated only without vsync', 'a2c', os.path.join(tmp, 'green'), None, reg, e3, now_)[0] == 1)
        chk('complete AB WINS passes', delivery('AB ' + rg[1][4:], 'a2b', os.path.join(tmp, 'green'), None, reg, e3, now_)[0] == 0)
        chk('number without a seal goes to the log (opt-no-seal)', delivery('MEASURE 9/14', 'a3', os.path.join(tmp, 'nothing'), None, reg, e3, now_)[0] == 1 and 'opt-no-seal' in open(reg).read())
        fi = os.path.join(tmp, 'sheet.md')
        open(fi, 'w').write('hypothesis in view/game.gd:919\n')
        chk('brief without --without or cap goes to the log', delivery('BRIEF HUD-ROW2 → pc-ui-designer', 'a4', None, fi, reg, e3, now_)[0] == 1 and 'opt-incomplete-brief' in open(reg).read())
        open(fi, 'a').write('--without=hud-row2 · cap 10 runs · the A/B is done by the optimizer; you do not measure your own A/B\n')
        chk('complete brief passes', delivery('BRIEF HUD-ROW2 → pc-ui-designer', 'a5', None, fi, reg, e3, now_)[0] == 0)
        chk('verdict outside the contract goes to the log', delivery('All done', 'a6', None, None, reg, e3, now_)[0] == 1 and 'opt-unknown-verdict' in open(reg).read())
        hg = os.path.join(tmp, 'hg.tsv')
        hist(hg, base3('e1', [20, 20.5, 20.2]) + [('S1', 'e1', 'A', 17, 0, 1, '')] * 3)
        with open(hg, 'a', newline='') as fg:
            w5 = csv.DictWriter(fg, fieldnames=COLS, delimiter='\t')
            w5.writerow(dict({k: '' for k in COLS}, sha='S0', date='2025-12-01T09', scenario='t', arm='A', p99_wall=20, kind='witness'))
            w5.writerow(dict({k: '' for k in COLS}, sha='S1', date='2025-12-08T09', scenario='t', arm='A', p99_wall=23, kind='witness'))
        chk('Goodhart: matrix improves and witness worsens 3 ms = ALARM', goodhart(hg, 'S0', 'S1')[0] == 1)
        chk('Goodhart with a single witness = NO-DATA', goodhart(h2, 'S0', 'S1')[0] == 2)
        # ---- 3rd version (final critic 03-12): driver, MEASURE-O2, interleaved confirm, cycle 0
        os.environ['DRIVER'], os.environ['GODOT'] = 'vulkan', '/x/Godot-4.7.2'
        try:
            r_ = M('looseenv', output=out_ok, rc=1, logs=logs_ok)
        finally:
            os.environ.pop('DRIVER', None)
            os.environ.pop('GODOT', None)
        chk('DRIVER and GODOT loose in the shell do not reach the child; seal driver=metal', r_[0] == 0 and 'DRIVER' not in r_[2].env and 'GODOT' not in r_[2].env
            and json.load(open(os.path.join(r_[3], 'seal.json')))['driver'] == 'metal')
        chk('--driver=vulkan with the matrix is rejected', M('drvm', driver='vulkan')[0] == 2)
        chk('--driver=vulkan with the witness is rejected', M('drvt', matrix=False, witness=True, driver='vulkan')[0] == 2)
        chk('--driver=vulkan with a tool that does not read DRIVER gives NO-TOOL', M('drv0', matrix=False, control=True, repo=ctrl, queue_repo=repo, driver='vulkan')[0] == 6)
        ctrl2 = os.path.join(tmp, 'ctrl2')
        os.makedirs(os.path.join(ctrl2, 'tools'))
        open(os.path.join(ctrl2, 'tools', 'fps_game.sh'), 'w').write('#!/bin/bash\n# WITHOUT_VSYNC=1 (on Metal it does not remove the 60 fps cap)\nG=/opt/homebrew/bin/godot\n'
                                                                       '"$G" --rendering-driver "${DRIVER:-metal}" --position 4000,2400\n')
        r_ = M('drvv', matrix=False, control=True, repo=ctrl2, queue_repo=repo, driver='vulkan', outputs=['import\n', 'FPS game: 80.0 fps (p99 12.0 ms)\n'])
        se_ = json.load(open(os.path.join(r_[3], 'seal.json'))) if r_[0] == 0 else {}
        chk('control --driver=vulkan: DRIVER to the child, seal driver/godot/notes, imports with the tool\'s Godot', r_[0] == 0 and r_[2].env.get('DRIVER') == 'vulkan'
            and se_.get('driver') == 'vulkan' and se_.get('godot') == '/opt/homebrew/bin/godot' and '4000,2400' in se_.get('notes_tool', '')
            and '60 cap' in se_.get('notes_tool', '') and r_[2].cmds[0][6] == '/opt/homebrew/bin/godot')
        hv = os.path.join(tmp, 'hv.tsv')
        hist(hv, base3('e1', [20, 20.5, 20.2]))
        with open(hv, 'a', newline='') as fv:
            w6 = csv.DictWriter(fv, fieldnames=COLS, delimiter='\t')
            for _ in range(3):
                w6.writerow(dict({k: '' for k in COLS}, sha='S0', scenario='e1', arm='A', p99_wall=9, kind='measure', driver='vulkan'))
        chk('vulkan rows do not enter the matrix series (neither base nor compare)', len(series(read_hist(hv), 'S0')['e1']) == 3)
        cav2 = lambda p99, f33p, dev, f33d=5: planb(p99, f33=f33d).replace(' rest false\n', ' f33 %d f50 0 dev %.2f rest false\n' % (f33p, dev), 1)
        cp_ = fields_wall(cav2('12.00', 0, 0.80))
        chk('MEASURE-O2: f33 and dev of SCRIPTED-WALL override the delta >33ms (source wall)', cp_ and cp_['f33'] == '0' and cp_['dev_wall'] == '0.80' and cp_['source'] == 'wall')
        chk('without MEASURE-O2 f33 still comes from the delta (source wall+delta)', fields_wall(planb('12.00', f33=4))['f33'] == '4' and fields_wall(planb('12.00'))['source'] == 'wall+delta')
        salO2 = [cav2('12.00' if i % 2 == 0 else '15.00', 0, 0.80 if i % 2 == 0 else 0.90) for i in range(6)]
        r_ = M('planb-o2', matrix=False, planb='run-min75/tool1', ab='--without=comp', rounds=3, outputs=salO2)
        ho2 = os.path.join(tmp, 'ho2.tsv')
        ingest(r_[3], ho2)
        rg2 = ab(ho2, 'abc1234', 'comp', 'run-min75/tool1')
        chk('with MEASURE-O2 plan B CAN give AB WINS (the block is lifted)', r_[0] == 0 and rg2[0] == 0 and rg2[1].startswith('AB: WINS') and 'only without vsync' in rg2[1])
        salO2m = [cav2('12.00' if i % 2 == 0 else '15.00', 3 if i % 2 == 0 else 0, 0.80) for i in range(6)]
        r_ = M('planb-o2m', matrix=False, planb='run-min75/tool1', ab='--without=comp', rounds=3, outputs=salO2m)
        ho2m = os.path.join(tmp, 'ho2m.tsv')
        ingest(r_[3], ho2m)
        chk('with MEASURE-O2, more wall stutters (f33 3 vs 0) gives NO-WIN even if the delta does not see them', ab(ho2m, 'abc1234', 'comp', 'run-min75/tool1')[0] == 1)
        hc = os.path.join(tmp, 'hc.tsv')
        with open(hc, 'w', newline='') as fc:
            w7 = csv.DictWriter(fc, fieldnames=COLS, delimiter='\t')
            w7.writeheader()
            for sha_, fe, vals in (('S0', '2025-11-30T09', [26, 26.1, 26.2]), ('S0', '2025-12-03T10', [20, 20.2, 20.1]), ('S1', '2025-12-03T10', [22.4, 22.5, 22.6])):
                for v_ in vals:
                    w7.writerow(dict({k: '' for k in COLS}, sha=sha_, date=fe, scenario='e1', arm='A', p99_wall=v_, f33=0, pace=1, kind='measure'))
        chk('confirm without --since mixes the old base (26) and does not see the regression', compare(hc, 'S0', 'S1')[0] == 0)
        rcf = compare(hc, 'S0', 'S1', since='2025-12-03')
        chk('confirm with --since: only today\'s batch, +2.4 over noise 0.2 = CONFIRMED', rcf[0] == 1 and rcf[1].startswith('REGRESSION: CONFIRMED'))
        chk('--since without a 3-round base in the batch = NO-DATA', compare(hc, 'S0', 'S1', since='2025-12-04')[0] == 2)
        ev0 = os.path.join(tmp, 'evid-c0')
        os.makedirs(ev0)
        chk('cycle 0 without seals: DUE', cycle0(ev0)[0] == 0 and 'control-1234abcd' in cycle0(ev0)[1])
        for n_, se in (('c', {'mode': 'control', 'sha': '1234abcdaa', 'driver': 'metal'}), ('m', {'mode': 'control', 'sha': 'abc', 'driver': 'metal'}),
                       ('v', {'mode': 'control', 'sha': 'abc', 'driver': 'vulkan'}), ('d', {'mode': 'diag', 'sha': 'abc', 'state': 'INVALID'}),
                       ('p', {'mode': 'planb', 'sha': 'abc'})):
            os.makedirs(os.path.join(ev0, n_))
            json.dump(dict({'state': 'OK'}, **se), open(os.path.join(ev0, n_, 'seal.json'), 'w'))
        chk('cycle 0 with an INVALID diag: still DUE (diag missing)', cycle0(ev0) == (0, cycle0(ev0)[1]) and 'missing: diag' in cycle0(ev0)[1])
        json.dump({'state': 'OK', 'mode': 'diag', 'sha': 'abc'}, open(os.path.join(ev0, 'd', 'seal.json'), 'w'))
        chk('cycle 0 with the four measurements OK: DONE (rc 1)', cycle0(ev0)[0] == 1)
        ev1 = os.path.join(tmp, 'evid-c1')
        for n_, se in (('c', {'state': 'OK', 'mode': 'control', 'sha': '1234abcdaa'}), ('m', {'state': 'OK', 'mode': 'control', 'sha': 'abc'}),
                       ('d', {'state': 'OK', 'mode': 'diag', 'sha': 'abc'}), ('v1', {'state': 'NO-TOOL', 'mode': 'control', 'sha': 'abc', 'driver': 'vulkan', 'line': 'no lee DRIVER'}),
                       ('v2', {'state': 'PENDING', 'mode': 'control', 'sha': 'abc', 'driver': 'vulkan'})):
            os.makedirs(os.path.join(ev1, n_))
            json.dump(se, open(os.path.join(ev1, n_, 'seal.json'), 'w'))
        chk('cycle 0: 1 failed attempt + 1 vulkan PENDING is still DUE', cycle0(ev1)[0] == 0)
        os.makedirs(os.path.join(ev1, 'v3'))
        json.dump({'state': 'INVALID', 'mode': 'control', 'sha': 'abc', 'driver': 'vulkan', 'line': 'without FPS game line'}, open(os.path.join(ev1, 'v3', 'seal.json'), 'w'))
        r0 = cycle0(ev1)
        chk('cycle 0: 2 failed vulkan attempts = discarded with a reason and DONE', r0[0] == 1 and 'discarded' in r0[1] and 'control-today-vulkan' in r0[1])
        r_ = M('drv-seal', matrix=False, control=True, repo=ctrl, queue_repo=repo, driver='vulkan')
        se_ = json.load(open(os.path.join(r_[3], 'seal.json')))
        chk('driver NO-TOOL leaves mode, driver and sha in the seal (counts as a cycle 0 attempt)', r_[0] == 6 and se_.get('mode') == 'control'
            and se_.get('driver') == 'vulkan' and se_.get('sha') == 'abc1234def5678')
        r_ = M('planb-l60', matrix=False, planb='run-min75/tool1', rounds=3, outputs=[planb('12.00') + SCRIPTED_PLANB.format(h='tool1', p99='12.00', mx='14.00', f33=0, rit='1.000') + '\n'] * 3)
        hl6 = os.path.join(tmp, 'hl6.tsv')
        ingest(r_[3], hl6)
        chk('plan B with SCRIPT-FPS60 (fps_tool.sh after the batch) does not enter the matrix: neither base nor measured', r_[0] == 0 and read_hist(hl6)[0]['source'] == 'planb-fps60'
            and base(hl6, 'abc1234')[0] == 2 and measured(hl6, 'abc1234')[0] == 1)
        hvm = os.path.join(tmp, 'hvm.tsv')
        hist(hvm, [('S', 'e1', 'A', 15, 0, 1, '')] * 3, vsync=1)
        with open(hvm) as fh_:
            txt_ = fh_.read()
        open(hvm, 'w').write(txt_.replace('\tmeasure\t\t', '\tmeasure\t\tvulkan'))
        chk('meta does not count vulkan rows', all(r['driver'] == 'vulkan' for r in read_hist(hvm)) and meta(hvm, 'S')[0] == 2)
        hist(ha, abab('obj', [18, 18.5, 18.2], [21, 21.5, 21.2]))
        chk('ab with metal rows gives WINS (control of the next case)', ab(ha, 'S', 'comp', 'obj')[0] == 0)
        with open(ha) as fh_:
            txt_ = fh_.read()
        open(ha, 'w').write(txt_.replace('\tmeasure\t\t', '\tmeasure\t\tvulkan'))
        chk('ab does not count vulkan rows', len(read_hist(ha)) == 6 and all(r['driver'] == 'vulkan' for r in read_hist(ha)) and ab(ha, 'S', 'comp', 'obj')[0] == 2)
        os.makedirs(os.path.join(tmp, 'r-o2', 'view'))
        os.makedirs(os.path.join(tmp, 'r-o2', 'tools'))
        open(os.path.join(tmp, 'r-o2', 'view', 'demo.gd'), 'w').write('print("SCRIPTED-WALL n %d p99 %.2f ms rest %s")\n')
        open(os.path.join(tmp, 'r-o2', 'tools', 'fps_tool.sh'), 'w').write('#!/bin/bash\n')
        chk('cycle 0 says MEASURE-O2 is missing in the repo', 'MEASURE-O2 in the repo: NO' in cycle0(ev0, os.path.join(tmp, 'r-o2'))[1])
        est6 = os.path.join(tmp, 'state6')
        chk('cycle 0 spends the day\'s row: after launching it, the row gives CAP', spend_launch(est6, caps, '2025-12-07', 'cycle0')[0] == 0
            and spend_today(est6, caps, '2025-12-07', 'row')[0] == 5 and spend_today(est6, caps, '2025-12-07', 'cycle0')[0] == 5)
        chk('delivery: REGRESSION CONFIRMED requires a seal; CYCLE0 enters the contract', delivery('REGRESSION CONFIRMED e1', 'a7', os.path.join(tmp, 'nothing'), None, reg, e3, now_)[0] == 1
            and VERDICTS.match('CYCLE0 DONE') is not None)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return failures


# ------------------------------------------------------------------ CLI
def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ['--self-test']:
        return self_test()
    p = argparse.ArgumentParser(description='Performance optimizer ledger (see docstring).')
    p.add_argument('--status', default=STATE_DEF, dest='state')
    sp = p.add_subparsers(dest='cmd', required=True)
    m = sp.add_parser('measure')
    m.add_argument('--repo', required=True)
    m.add_argument('--out', required=True)
    m.add_argument('--matrix', action='store_true', dest='matrix')
    m.add_argument('--diag')
    m.add_argument('--planb', help='plan B: <scn>/<tool> with tools/fps_tool.sh (manual A/B with --ab=--without=K)', dest='planb')
    m.add_argument('--witness', action='store_true', dest='witness')
    m.add_argument('--control', action='store_true')
    m.add_argument('--queue', help='worktree whose tools/lib_queue.sh rules (control of an old SHA)', dest='queue')
    m.add_argument('--load-max', type=float, dest='load_max')
    m.add_argument('--vsync', action='store_true')
    m.add_argument('--calibrates', action='store_true', dest='calibrate')
    m.add_argument('--spend-type', choices=['light', 'measure', 'witness', 'bisect', 'other'], dest='spend_kind')
    m.add_argument('--idle', action='store_true', dest='rest')
    m.add_argument('--driver', choices=['metal', 'vulkan'])
    m.add_argument('--ab', default='')
    m.add_argument('--only', default='', dest='only')
    m.add_argument('--rounds', type=int, dest='rounds')
    m.add_argument('--sec', type=int, dest='seg')
    i = sp.add_parser('ingest')
    i.add_argument('--dir', required=True)
    i.add_argument('--history', required=True, dest='historial')
    b = sp.add_parser('base')
    b.add_argument('--history', required=True, dest='historial')
    b.add_argument('--sha', required=True)
    c = sp.add_parser('compare')
    c.add_argument('--history', required=True, dest='historial')
    c.add_argument('--base', required=True)
    c.add_argument('--new', required=True, dest='new')
    c.add_argument('--since', help='ISO: only the interleaved confirm batch (rows dated >= since)', dest='since')
    c0 = sp.add_parser('cycle0')
    c0.add_argument('--evid', required=True)
    c0.add_argument('--repo')
    a = sp.add_parser('ab')
    a.add_argument('--history', required=True, dest='historial')
    a.add_argument('--sha', required=True)
    a.add_argument('--key', required=True, dest='key')
    a.add_argument('--target', required=True, dest='target')
    a.add_argument('--witness', dest='witness')
    me = sp.add_parser('meta')
    me.add_argument('--history', required=True, dest='historial')
    me.add_argument('--sha', required=True)
    cc = sp.add_parser('calibrate-load')
    cc.add_argument('--history', required=True, dest='historial')
    dd = sp.add_parser('d_functional')
    dd.add_argument('--repo', required=True)
    dd.add_argument('--decisions', required=True, dest='decisions')
    dd.add_argument('--steps', default=os.path.expanduser('~/projects/example-game') + '-evidence/gate-telemetry/steps.tsv', dest='steps')
    md = sp.add_parser('measured')
    md.add_argument('--history', required=True, dest='historial')
    md.add_argument('--sha', required=True)
    en = sp.add_parser('delivery')
    en.add_argument('--line', required=True, dest='line')
    en.add_argument('--aid')
    en.add_argument('--stamp', dest='seal')
    en.add_argument('--brief', dest='sheet')
    en.add_argument('--log', default=os.path.expanduser('~/.claude/studio-live/error-log.tsv'), dest='log')
    gh = sp.add_parser('goodhart')
    gh.add_argument('--history', required=True, dest='historial')
    gh.add_argument('--base', required=True)
    gh.add_argument('--sha', required=True)
    pr = sp.add_parser('budget')
    pr.add_argument('--diag', required=True)
    pr.add_argument('--table', dest='table')
    pr.add_argument('--map', default=os.path.join(HERE, 'systems.tsv'), dest='map')
    mp = sp.add_parser('map')
    mp.add_argument('--repo', required=True)
    mp.add_argument('--ref')
    mp.add_argument('--map', default=os.path.join(HERE, 'systems.tsv'), dest='map')
    e = sp.add_parser('choose')
    e.add_argument('--candidates', required=True, dest='candidates')
    v = sp.add_parser('veto')
    v.add_argument('--repo')
    v.add_argument('--diff')
    v.add_argument('--diff-file')
    v.add_argument('--strip', dest='strip')
    v.add_argument('--cadence-d', dest='cadence_d')
    v.add_argument('--decisions', dest='decisions')
    pe = sp.add_parser('permission')
    pe.add_argument('--d', required=True)
    pe.add_argument('--decisions', required=True, dest='decisions')
    g = sp.add_parser('spend')
    g.add_argument('action', choices=['register', 'today', 'launch'])
    g.add_argument('--type', choices=['light', 'row', 'bisect', 'confirm', 'cycle0', 'witness', 'other'], dest='kind')
    g.add_argument('--min-godot', type=float, default=0.0)
    g.add_argument('--eq', type=int, default=0)
    g.add_argument('--date', default=dt.date.today().isoformat(), dest='date')
    g.add_argument('--d')
    g.add_argument('--decisions', dest='decisions')
    for sub in [p] + list(sp.choices.values()):   # English metavars in --help (dest names stay internal)
        for act in sub._actions:
            if act.option_strings and act.nargs != 0 and act.metavar is None and not act.choices:
                act.metavar = act.option_strings[0].lstrip('-').upper().replace('-', '_')
    x = p.parse_args(argv)
    if x.cmd == 'measure':
        rc, l = measure(x, World())
    elif x.cmd == 'ingest':
        rc, l = ingest(x.dir, x.historial)
    elif x.cmd == 'base':
        rc, l = base(x.historial, x.sha)
    elif x.cmd == 'compare':
        rc, l = compare(x.historial, x.base, x.new, since=x.since)
    elif x.cmd == 'cycle0':
        rc, l = cycle0(x.evid, x.repo)
    elif x.cmd == 'ab':
        rc, l = ab(x.historial, x.sha, x.key, x.target, x.witness)
    elif x.cmd == 'meta':
        rc, l = meta(x.historial, x.sha)
    elif x.cmd == 'calibrate-load':
        rc, l = calibrate_load(x.historial)
    elif x.cmd == 'd_functional':
        sha = subprocess.run(['git', '-C', x.repo, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        rc, l = d_functional(sha, x.decisions, os.path.join(x.repo, 'docs', 'BACKLOG.md'), x.steps, os.path.exists(os.path.join(x.repo, 'tools', 'fps60.sh')),
                     os.path.join(x.repo, 'docs', 'quality', 'critic-log.tsv'))
    elif x.cmd == 'measured':
        rc, l = measured(x.historial, x.sha)
    elif x.cmd == 'delivery':
        rc, l = delivery(x.line, x.aid, x.seal, x.sheet, x.log, x.state, dt.datetime.now())
    elif x.cmd == 'goodhart':
        rc, l = goodhart(x.historial, x.base, x.sha)
    elif x.cmd == 'budget':
        rc, l = budget(x.diag, x.table, x.map)
    elif x.cmd == 'map':
        rc, l = map_validate(World().laps(x.repo, x.ref), x.map)
    elif x.cmd == 'choose':
        rc, l = choose(x.candidates)
    elif x.cmd == 'veto':
        if x.diff_file:
            txt = open(x.diff_file, encoding='utf-8').read()
        elif x.repo and x.diff:
            r = subprocess.run(['git', '-C', x.repo, 'diff', '-U0', x.diff], capture_output=True, text=True)
            if r.returncode:
                print('VETO: ERROR (git diff: %s)' % r.stderr.strip()[:100])
                return 2
            txt = r.stdout
        else:
            print('VETO: ERROR (needs --repo y --diff, o --diff-file)')
            return 2
        rc, l = veto(txt, x.strip, x.cadence_d, x.decisions)
    elif x.cmd == 'permission':
        rc, _, l = permission(x.decisions, x.d)
    elif x.cmd == 'spend':
        if x.action == 'register':
            if not x.kind:
                print('SPEND: ERROR (missing --type)')
                return 2
            rc, l = spend_register(x.state, x.kind, x.min_godot, x.eq, x.date)
        else:
            rcp, caps, lp = permission(x.decisions or '', x.d)
            if rcp:
                print(lp)
                return rcp
            rc, l = (spend_launch(x.state, caps, x.date, x.kind or 'other') if x.action == 'launch' else spend_today(x.state, caps, x.date, x.kind))
    print(l)
    return rc


if __name__ == '__main__':
    sys.exit(main())
