#!/usr/bin/env python3
"""bot_purchases.py: Godot-free pre-flight check on the real bot's purchase list.

Reads the lines "PURCHASE min=... type=... id=... gold=... points=..." that tests/balance.gd prints with
--purchase-log (tools/curve.sh --without-old --purchase-log with CURVE_KEEP_LOGS=<folder> leaves
1.log 2.log 3.log = dt 0.24 / 0.25 / 0.26)
and gives, per log:
  - points income per window (pts/min = points spent in the window: the human spends everything they
    have, balance ~0; with another profile it is a lower bound),
  - the largest gaps between POINT purchases (those costing 0 points, automation pieces, do not count),
  - with --id X: minute, price and estimated wait (price / pts/min of its window) of each rank of X,
  - with --after <logs>: minute before/after of each id that moves more than --threshold-min,
  - with --usage TOOL [--since A --until B]: share of TOOL in the 15 min before each minute, read from the
    lines "TOOL_TRACE_MIN min=... tool1=... tool2=... tool3=... tool4=..." (curve.sh ... --tool-trace-min). It is the
    signal of the human's `_sin_usage` rule (tests/bot.gd: USAGE_MIN 0.10, USAGE_WINDOW 900 s): "<10 %" = at that
    minute the human does NOT buy ranks of that tool. Upper bound: the denominator is only the 4 tools in the
    trace while the bot (usage_recent) also counts other tools; "<10 %" is conclusive, ">=10 %" is not.
    The deciding test is the A/B with --without-use-purchase.
Useful for back-of-the-envelope math and for ruling out levers before spending a curve run. It does not replace
tools/curve.sh: the verdict is still the CURVE line.

Usage:
  python3 -I bot_purchases.py <log> [<log>...] [--window 5] [--gaps 8] [--id tool_c3]
  python3 -I bot_purchases.py <logs before...> --after <logs after...> [--threshold-min 2]
  python3 -I bot_purchases.py <log> --usage tool4 --since 40 --until 55
  python3 -I bot_purchases.py --self-test
"""
import argparse
import re
import sys

PAT = re.compile(r"PURCHASE min=([0-9.]+) type=(\S+) id=(\S+) gold=(-?\d+) points=(-?\d+)")


def read_log(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            m = PAT.search(ln)
            if m:
                out.append({"min": float(m.group(1)), "type": m.group(2), "id": m.group(3),
                            "gold": int(m.group(4)), "pts": int(m.group(5))})
    return out


PAT_TOOL = re.compile(r"TOOL_TRACE_MIN min=(\d+) tool1=([0-9.]+) tool2=([0-9.]+) tool3=([0-9.]+) tool4=([0-9.]+)")
HERRS = ("tool1", "tool2", "tool3", "tool4")
USAGE_MIN = 0.10      # tests/bot.gd USAGE_MIN
USAGE_WINDOW_MIN = 15  # tests/bot.gd USAGE_WINDOW 900 s


def read_tool(path):
    out = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            m = PAT_TOOL.search(ln)
            if m:
                out[int(m.group(1))] = dict(zip(HERRS, (float(m.group(i)) for i in range(2, 6))))
    return out


def usage(path, tr, tool, since, until):
    if not tr:
        return ["%s: NO TOOL_TRACE_MIN LINES (curve run without --tool-trace-min?)" % path]
    res = ["%s: usage of %s in the previous %d min (below %d %% = the human does not buy its ranks)" % (path, tool, USAGE_WINDOW_MIN, int(USAGE_MIN * 100))]
    low = 0
    for m in range(int(since), int(until) + 1):
        win = [tr[k] for k in range(m - USAGE_WINDOW_MIN, m) if k in tr]
        tot = sum(sum(v.values()) for v in win)
        if tot <= 1.0:
            continue
        share = sum(v[tool] for v in win) / tot
        low += share < USAGE_MIN
        res.append("  min %d: %.0f %%%s" % (m, share * 100, "  <10 %" if share < USAGE_MIN else ""))
    res.append("  minutes below %d %%: %d" % (int(USAGE_MIN * 100), low))
    return res


def income_por_window(cs, window):
    v = {}
    for c in cs:
        k = int(c["min"] // window)
        v[k] = v.get(k, 0) + c["pts"]
    return {k: pts / float(window) for k, pts in v.items()}


def gaps(cs, n):
    with_pts = [c for c in cs if c["pts"] > 0]
    hs = []
    for a, b in zip(with_pts, with_pts[1:]):
        hs.append((60.0 * (b["min"] - a["min"]), a, b))
    hs.sort(key=lambda h: -h[0])
    return hs[:n]


def report(path, cs, window, n_gaps, ids):
    L = ["== %s: %d purchases (%d with points), %d points" % (path, len(cs), sum(1 for c in cs if c["pts"] > 0),
                                                         sum(c["pts"] for c in cs))]
    if not cs:
        L.append("  NO PURCHASE LINES: was it launched with --purchase-log?")
        return L
    ing = income_por_window(cs, window)
    L.append("  pts/min per %g-min window: %s" % (window, " ".join(
        "%g:%.1f" % (k * window, ing[k]) for k in sorted(ing))))
    L.append("  largest gaps between purchases with points:")
    for s, a, b in gaps(cs, n_gaps):
        L.append("    %4.0f s  min %.2f %s (%d) -> min %.2f %s (%d)" % (s, a["min"], a["id"], a["pts"], b["min"], b["id"], b["pts"]))
    for x in ids:
        hit = [c for c in cs if c["id"] == x or c["id"].startswith(x + "#")]
        if not hit:
            L.append("  %s: NOT PURCHASED in this log" % x)
        for c in hit:
            r = ing.get(int(c["min"] // window), 0.0)
            wait = (c["pts"] / r * 60.0) if r > 0 else float("inf")
            L.append("  %s: min %.2f, %d pts, window %.1f pts/min, estimated wait %.0f s" % (c["id"], c["min"], c["pts"], r, wait))
    return L


def compare(before, after, threshold):
    def primer_min(cs):
        d = {}
        for c in cs:
            d.setdefault(c["id"], c["min"])
        return d
    a, b = primer_min(before), primer_min(after)
    L = ["== before/after (first minute of each id; |Δ| >= %g min)" % threshold]
    rows = []
    for k in sorted(set(a) | set(b)):
        ma, mb = a.get(k), b.get(k)
        if ma is None or mb is None:
            rows.append((99.0, "  %-34s %s -> %s" % (k, "—" if ma is None else "%.1f" % ma, "—" if mb is None else "%.1f" % mb)))
        elif abs(mb - ma) >= threshold:
            rows.append((abs(mb - ma), "  %-34s %.1f -> %.1f (%+.1f)" % (k, ma, mb, mb - ma)))
    rows.sort(key=lambda f: -f[0])
    L.extend(f[1] for f in rows) if rows else L.append("  no id moves that much")
    return L


def self_test():
    import os
    import tempfile
    failures = []

    def ok(c, msg):
        print("  %s %s" % ("ok " if c else "FAIL", msg))
        if not c:
            failures.append(msg)

    d = tempfile.mkdtemp()
    a = os.path.join(d, "a.log")
    b = os.path.join(d, "b.log")
    with open(a, "w") as f:
        f.write("  PURCHASE min=1.00 type=node id=tool_a1#1 gold=10 points=5\n"
                "  PURCHASE min=2.00 type=build id=recto gold=20 points=0\n"
                "  PURCHASE min=4.00 type=node id=tool_c3#1 gold=99 points=10\n"
                "junk without a purchase\n")
    with open(b, "w") as f:
        f.write("  PURCHASE min=1.00 type=node id=tool_a1#1 gold=10 points=5\n"
                "  PURCHASE min=2.50 type=node id=tool_c3#1 gold=99 points=8\n")
    ca, cb = read_log(a), read_log(b)
    ok(len(ca) == 3 and ca[2]["pts"] == 10, "reads 3 purchases (fields type/gold/points) and the price in points")
    hs = gaps(ca, 5)
    ok(len(hs) == 1 and abs(hs[0][0] - 180.0) < 1e-6, "gap with points ignores the 0-point build (180 s)")
    ing = income_por_window(ca, 5)
    ok(abs(ing[0] - 3.0) < 1e-9, "income of window 0-5 = 15 pts / 5 min = 3.0")
    txt = "\n".join(report(a, ca, 5, 3, ["tool_c3", "no_exists"]))
    ok("estimated wait 200 s" in txt, "wait = 10 pts / 3 pts/min = 200 s")
    ok("no_exists: NOT PURCHASED" in txt, "missing id reported plainly")
    cmpx = "\n".join(compare(ca, cb, 1.0))
    ok("tool_c3#1" in cmpx and "-1.5" in cmpx and "recto" in cmpx, "before/after: moves -1.5 and the missing build shows up")
    ok("NO PURCHASE LINES" in "\n".join(report("x", [], 5, 3, [])), "log without --purchase-log warns")
    t = os.path.join(d, "t.log")
    with open(t, "w") as f:   # literal format of linea_tool_min (tests/bot.gd)
        for m in range(0, 30):
            fu = 30.0 if m < 15 else 2.0
            f.write("TOOL_TRACE_MIN min=%d tool1=%.1f tool2=0.0 tool3=0.0 tool4=%.1f specials=0 special_s=0.0 carries=tool1\n" % (m, 60.0 - fu, fu))
    tr = read_tool(t)
    ok(len(tr) == 30 and tr[3]["tool4"] == 30.0, "reads 30 TOOL_TRACE_MIN lines")
    ux = "\n".join(usage(t, tr, "tool4", 15, 30))
    ok("min 15: 50 %" in ux and "min 30: 3 %  <10 %" in ux, "tool4 usage: 50 % at min 15, 3 % (<10 %) at min 30")
    ok("min 20: 34 %" in ux, "15-min window: at min 20 it mixes 10 min of 30 s and 5 of 2 s = 34 %")
    ok("NO TOOL_TRACE_MIN LINES" in "\n".join(usage("x", {}, "tool4", 0, 5)), "log without --tool-trace-min warns")
    print("SELF-TEST bot_purchases: %s" % ("OK" if not failures else "FAIL (%d)" % len(failures)))
    return 0 if not failures else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="*")
    ap.add_argument("--after", nargs="+", default=None, help="logs of the variant (compared against the positional ones)", dest='after')
    ap.add_argument("--window", type=float, default=5.0, help="minutes per income window (5)", dest='window')
    ap.add_argument("--gaps", type=int, default=8, help="how many gaps to list (8)", dest='gaps')
    ap.add_argument("--id", action="append", default=[], help="node or purchase id (without #rank) to detail; repeatable")
    ap.add_argument("--threshold-min", type=float, default=2.0, help="with --after, minimum |delta| in minutes to list (2)", dest='threshold_min')
    ap.add_argument("--usage", choices=HERRS, default=None, help="share of that tool per minute (TOOL_TRACE_MIN lines)", dest='usage')
    ap.add_argument("--since", type=float, default=0.0, dest='since')
    ap.add_argument("--until", type=float, default=200.0, dest='until')
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.logs:
        ap.error("logs missing")
    if a.usage:
        for r in a.logs:
            print("\n".join(usage(r, read_tool(r), a.usage, a.since, a.until)))
        return 0
    before = []
    for r in a.logs:
        cs = read_log(r)
        before.append(cs)
        print("\n".join(report(r, cs, a.window, a.gaps, a.id)))
    if a.after:
        for i, r in enumerate(a.after):
            cs = read_log(r)
            print("\n".join(report(r, cs, a.window, a.gaps, a.id)))
            if i < len(before):
                print("\n".join(compare(before[i], cs, a.threshold_min)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
