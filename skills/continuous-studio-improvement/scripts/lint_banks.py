#!/usr/bin/env python3
"""lint_banks.py — checks that every path quoted in backticks in the banks (or in the given files) exists.

Usage:
  lint_banks.py [--repo REPO] [FILE_OR_FOLDER ...]   (default: ../banks/*.md)
  lint_banks.py --self-test
Rules: every word inside a `…` that looks like a path is checked (contains "/" or ends in .sh/.py/.gd/.md/.json/.tsv/.cfg);
those with placeholders (<, …, ..., *, $) are skipped. Relative = relative to the repo; "~" = HOME.
Exits 0 if nothing is missing; 1 and the list if something is. Must give 0 before installing or renewing a bank.
"""
import argparse, glob, os, re, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = ('.sh', '.py', '.gd', '.md', '.json', '.tsv', '.cfg', '.yaml', '.vdf', '.template')


def candidates(txt):
    for tok in re.findall(r'`([^`\n]+)`', txt):
        if tok.lstrip().startswith(('sed ', 'awk ', 'grep ')):
            continue   # text expressions, not paths
        for w in tok.split():
            if any(m in w for m in ('<', '…', '...', '*', '$', '=', '{', '^')):
                continue
            w = w.strip('.,;:()“”"\'')
            if w.startswith(os.path.expanduser('~/.claude/skills/continuous-studio-improvement')) or w.startswith('~/.claude/skills/continuous-studio-improvement'):
                continue   # the skill itself, which is not installed yet while it is being built
            if w.startswith('-') or w.startswith('http'):
                continue
            if '/' in w or w.endswith(EXT):
                if re.match(r'^[A-Z]+-\d', w):
                    continue
                yield w


def check(files, repo):
    missing = []
    for f in files:
        txt = open(f, encoding='utf-8').read()
        for w in sorted(set(candidates(txt))):
            p = os.path.expanduser(w) if w.startswith('~') else (w if w.startswith('/') else os.path.join(repo, w))
            if not os.path.exists(p):
                missing.append((os.path.basename(f), w))
    return missing


def selfcheck():
    tmp = tempfile.mkdtemp(prefix='lintb-')
    try:
        os.makedirs(os.path.join(tmp, 'repo', 'tools'))
        open(os.path.join(tmp, 'repo', 'tools', 'exists.sh'), 'w').write('')
        b = os.path.join(tmp, 'b.md')
        open(b, 'w').write('Use `tools/exists.sh --x` and `tools/does_not_exist.sh`; ignore `tools/<row>.sh` and `D-104`, and `GODOT=… tools/exists.sh`.\n')
        r = check([b], os.path.join(tmp, 'repo'))
        ok = r == [('b.md', 'tools/does_not_exist.sh')]
        print('SELF-TEST lint_banks: %s' % ('OK' if ok else 'FAIL %r' % r))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if '--self-test' in sys.argv:
        return selfcheck()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', help='default: the most recent integration-* worktree (live.py repo); master lags behind')
    ap.add_argument('paths', nargs='*')
    a = ap.parse_args()
    if not a.repo:
        sys.path.insert(0, HERE)
        import live
        r = live.repo_active()
        a.repo = r.get('repo') or live.MAIN_REPO
        print('repo: %s (%s)%s' % (a.repo, r.get('rama'), (' · WARNING: ' + r['aviso']) if r.get('aviso') else ''))
    paths = a.paths or [os.path.join(HERE, '..', 'banks')]
    fs = []
    for r in paths:
        fs += sorted(glob.glob(os.path.join(r, '*.md'))) if os.path.isdir(r) else [r]
    missing = check(fs, a.repo)
    # Untracked paths (builds/, evidence) exist only in the main checkout: they are not nonexistent.
    main_repo = os.path.expanduser('~/projects/example-game')
    if os.path.abspath(a.repo) != main_repo:
        missing = [(f, w) for f, w in missing if not os.path.exists(os.path.join(main_repo, w))]
    for f, w in missing:
        print('MISSING %s: %s' % (f, w))
    print('LINT-BANKS: %d file(s), %d nonexistent path(s)' % (len(fs), len(missing)))
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
