#!/usr/bin/env python3
"""Arrival of any wave W from the harness per-day table (tests/balance.gd --days=N --verbose).

Usage: tools/arrival.py <harness_output.txt> [W ...]      (without W: the unlock values found in core/defs.gd)
Prints, for each W, the first day whose record (hist) reaches W: an unlock that depends only on the record can be
read for any unlock table from a single simulation (first-order approximation: the unlock feeds back into the
economy; confirm with a real run when fixing numbers).
"""
import re
import sys
from pathlib import Path

if len(sys.argv) < 2:
    print(__doc__)
    sys.exit(2)
path = Path(sys.argv[1])
hist = {}
for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.match(r"\s*(?:day|dia) (\d+): w(\d+) hist w(\d+)", line)
    if m:
        hist[int(m.group(1))] = int(m.group(3))
if not hist:
    print("ARRIVAL: no per-day table in %s (needs --days=N --verbose)" % path)
    sys.exit(1)
if len(sys.argv) > 2:
    ws = [int(x) for x in sys.argv[2:]]
else:
    defs = (Path(__file__).resolve().parent.parent / "core" / "defs.gd").read_text(encoding="utf-8")
    ws = sorted({int(x) for x in re.findall(r'"(?:unlock|desbloqueo)":\s*(\d+)', defs)})
last = max(hist)
print("ARRIVAL %s: last day %d (record %d)" % (path.name, last, hist[last]))
for w in ws:
    days = [d for d in sorted(hist) if hist[d] >= w]
    print("  W=%d -> %s" % (w, ("day %d" % days[0]) if days else "not reached in %d days (record %d)" % (last, max(hist.values()))))
