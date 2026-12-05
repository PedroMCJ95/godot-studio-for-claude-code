#!/usr/bin/env python3
"""estimate_cycle.py — forecast cost of a live-studio cycle (stdlib only).

Usage:
  estimate_cycle.py --mode light|improve|board_only [--pieces 2] [--rounds 2] [--practice 3] [--opus]
                   [--proj PROJECT_FOLDER] [--since YYYY-MM-DD] [--metrics PATH|-] [--thresholds PATH]
  estimate_cycle.py --self-test
JSON output: {mode, agents, sonnet, opus, eq_by_agent, eq_estimated, source, note}
eq per agent: live mean of `workflow-subagent` (eq/n) from studio-metrics.py since --since; if there is no data,
the default value from thresholds.md. studio-metrics does not break eq down by model within a type: ONE mean is used
for Sonnet and Opus, multiplied by factor_opus (thresholds.md; NO MEASURE_IT) for the Opus ones. By default everything runs on Sonnet
(project owner rule); --opus only when the project owner asks for it in that message. It is an estimate, not a measurement.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
THRESHOLDS = os.path.join(HERE, '..', 'references', 'thresholds.md')


def read_thresholds(p=THRESHOLDS):
    u = {}
    try:
        for l in open(p, encoding='utf-8'):
            m = re.match(r'^-\s*`?([a-z_]+)`?\s*=\s*(-?[\d.]+)', l)
            if m:
                u[m.group(1)] = float(m.group(2))
    except OSError:
        pass
    return u


def count(mode, pieces=2, rounds=2, practice=3, opus=False, rows=False, own=False):
    """-> (sonnet, opus). Improvement: board + lessons + close (3) + critic (1) + per piece: base 1 + rounds ×
    (candidate + test of the 3 cases + dev-case judge) + 3 judges of the held-out case (alternating X/Y).
    rows=True: + 1 (producer that passes the rows to the BACKLOG). own=True: + 1 (installer of the lead agent's self-proposal,
    who is not the lead agent). With opus=True the candidate, judges and critic run on Opus. The watcher (light) adds no agents: it runs
    as Bash steps of the Board."""
    f = 1 if rows else 0
    if mode == 'board_only':
        return 1, 0
    if mode == 'light':
        return 4 + practice + f, 0
    if mode == 'improve':
        total = 3 + pieces * (4 + 3 * rounds) + 1 + f + (1 if own else 0)
        o = pieces * (2 * rounds + 3) + 1 if opus else 0
        return total - o, o
    raise ValueError('unknown mode: %s' % mode)


def eq_live(metrics, proj, since):
    if not metrics or metrics == '-' or not os.path.exists(metrics) or not proj:
        return None, 'no studio-metrics'
    try:
        args = [sys.executable, metrics, proj, '--json'] + (['--since', since] if since else [])
        d = json.loads(subprocess.run(args, capture_output=True, text=True, timeout=600).stdout)
        for x in d.get('subagents_by_kind', []):
            if x.get('kind') == 'workflow-subagent' and x.get('n'):
                return x['eq'] / x['n'], 'workflow-subagent since %s (n=%d)' % (since or 'always', x['n'])
        return None, 'no workflow-subagent in the window'
    except Exception as e:
        return None, 'studio-metrics failed: %s' % type(e).__name__


def estimate_total(a, u=None):
    u = u or read_thresholds(a.thresholds)
    s, o = count(a.mode, a.pieces, a.rounds, a.practice, getattr(a, 'opus', False), getattr(a, 'rows', False), getattr(a, 'own', False))
    eq, source = eq_live(a.metrics, a.proj, a.since)
    if eq is None:
        eq, source = u.get('eq_by_agent_default', 435000), 'default from thresholds.md (%s)' % source
    fo = u.get('factor_opus', 1.0)
    total = s * eq + o * eq * fo
    return {'mode': a.mode, 'agents': s + o, 'sonnet': s, 'opus': o, 'eq_by_agent': int(eq), 'factor_opus': fo,
            'eq_estimated': int(total), 'source': source,
            'note': 'a single eq/agent mean for all models; ceiling with rounds=%d (r2 may not run)' % a.rounds}


def selfcheck():
    failures = []

    def chk(n, x, y):
        if x != y:
            failures.append('%s: %r != %r' % (n, x, y))
    tmp = tempfile.mkdtemp(prefix='estimate-st-')
    try:
        chk('light 7', count('light'), (7, 0))
        chk('improvement 2 pieces 2 rounds = 24 (10 per piece + 4), all Sonnet', count('improve', 2, 2), (24, 0))
        chk('improvement 2 pieces with opus: 15 Opus', count('improve', 2, 2, opus=True), (9, 15))
        chk('improvement 1 piece 1 round', sum(count('improve', 1, 1)), 4 + 7)
        chk('light with rows to the producer: 8', count('light', rows=True), (8, 0))
        chk('light stays at 7 with the watcher (Bash steps of the Board)', count('light'), (7, 0))
        chk('improvement with self-proposal: +1 installer', (count('improve', 1, 2), count('improve', 1, 2, own=True)), ((14, 0), (15, 0)))
        u = read_thresholds()
        chk('thresholds readable', (u.get('delta_minimum'), u.get('regression_min'), u.get('cap_lines_agent'), u.get('cap_agents_improve')), (1.0, 0.0, 150.0, 24.0))
        fake = os.path.join(tmp, 'm.py')
        open(fake, 'w').write('import json;print(json.dumps({"subagents_by_kind":[{"kind":"workflow-subagent","n":10,"eq":5000000}]}))\n')
        ns = argparse.Namespace(mode='improve', pieces=2, rounds=2, practice=3, metrics=fake, proj='x', since='2025-12-01', thresholds=THRESHOLDS, opus=True)
        r = estimate_total(ns, {'factor_opus': 2.0, 'eq_by_agent_default': 1})
        chk('live eq', r['eq_by_agent'], 500000)
        chk('total with opus factor', r['eq_estimated'], 9 * 500000 + 15 * 500000 * 2)
        ns.metrics = '-'
        r = estimate_total(ns, {'eq_by_agent_default': 100, 'factor_opus': 1.0})
        chk('falls back to the default', (r['eq_by_agent'], r['eq_estimated']), (100, 2400))
    except Exception:
        import traceback
        failures.append(traceback.format_exc(limit=3))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in failures:
        print('FAIL', f)
    print('SELF-TEST estimate_cycle: %s (%d failures)' % ('OK' if not failures else 'FAIL', len(failures)))
    return 0 if not failures else 1


def main():
    if '--self-test' in sys.argv:
        return selfcheck()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--mode', required=True, choices=['light', 'improve', 'board_only'], dest='mode')
    ap.add_argument('--pieces', type=int, default=2, dest='pieces'); ap.add_argument('--rounds', type=int, default=2, dest='rounds'); ap.add_argument('--practice', type=int, default=3, dest='practice')
    ap.add_argument('--proj', default=os.path.expanduser('~/projects/example-game').replace('/', '-')); ap.add_argument('--since', dest='since')
    ap.add_argument('--metrics', default=os.path.expanduser('~/.claude/bin/studio-metrics.py'), dest='metrics')
    ap.add_argument('--thresholds', default=THRESHOLDS, dest='thresholds'); ap.add_argument('--opus', action='store_true'); ap.add_argument('--rows', action='store_true', dest='rows'); ap.add_argument('--own', action='store_true', dest='own')
    a = ap.parse_args()
    print(json.dumps(estimate_total(a), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
