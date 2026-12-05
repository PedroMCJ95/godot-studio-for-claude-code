#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quick_curve.py: fast simulator of an incremental game's economy (standard library only).

Use it to RULE OUT ideas in seconds before running the project's real bot. It does not replace the
project's bot: the truth is always the real bot (in the example game, tools/curve.sh).
"""
import argparse
import json
import math
import os
import sys

DESCRIPTION = """\
quick_curve.py: simulates in seconds the economy of an incremental game (an upgrade tree) with two
players and measures the minute of each purchase, gaps and walls. Use it to rule out ideas before running
the real bot; it does NOT replace it (in the example game, the truth is tools/curve.sh).

INPUT (JSON, positional option):
  {"base_income": 1.0,                 gold/s without upgrades
   "total_target": 100000,            TOTAL gold to collect (end of game; spent gold counts)
   "bands": {"big_gap_max_s": 360, "gap_max_s": 120, "end_min_max": 130,
              "end_min_min": 110, "wall_factor": 2.0, "sin_walls": false},      (all optional)
   "nodes": [
     {"id": "a", "cost": 10, "ranks": 1, "effect": {"pace_mult": 1.25}},
     {"id": "b", "cost": [30, 45], "ranks": 2, "effect": {"pace_add": 0.5}, "requires": ["a"]},
     {"id": "c", "cost": 100, "cost_mult": 1.15, "ranks": 5, "effect": {"pace_mult": 1.1},
      "big": true, "neighbors": ["a", "b"]}]}
  cost       number (same cost at every rank) or list with one cost per rank.
  cost_mult  optional: with a scalar cost, rank k (from 0) costs cost*cost_mult^k.
  effect      applied at EACH rank bought. pace_mult multiplies the pace; pace_add adds gold/s
              to the base income before multiplying. Can be a dict or a list of dicts.
              Pace = (base_income + sum of pace_add) * product of pace_mult.
  requires    ids that must be bought (or ["id", rank]: at least that rank).
  neighbors     optional: the node is only visible if some neighbor has at least one rank (maps-style trees).
  big      true = new verb (counts as a large upgrade even if it does not raise the pace).
  cost []    node already owned at the start (the root of a tree).

PROFILES
  bot     buys the node with the lowest payback time = wait + cost/(gold/s gain), that is, the
          best gain/cost with the wait included; it waits for the one it prefers even if something cheaper
          is affordable. It does not buy what does not bring the end forward. Nodes without a pace effect are valued
          with a floor (--value-floor, 1 % of the pace) so that they are bought last and in cost order.
  human  (human) always buys the CHEAPEST visible node (waits until it can pay for it) and loses
          --human-loss (30 %) of the income by walking around and not optimizing. Takes about 1.5x the bot.

"LARGE" is decided by effect: a purchase is large if it raises the pace >= --threshold-large (0.20) at that
moment, or if the node carries "big": true. (--large-by: effect | mark | both; "effect", "mark" and
"both" are accepted too; default both.)

OUTPUT per profile: end minute, 10/25/50/75/100 % milestones, gaps between purchases and between large ones (maximum,
mean, 3 worst with span, counting from --from-min to the end, like the example game's bot), walls
(gaps between large ones > wall_factor x the mean, 2x by default) and a final line:
  CURVE <profile>: end=Xmin big_gap_max=Ys OK|OUT
OUT if something breaks the "bands" (big_gap_max_s defaults to 360 s). Exit code 1 if OUT.

USAGE
  quick_curve.py example.json [--profile bot|human|both] [--detail]
  quick_curve.py example.json --calibrate-end 120      adjusts base_income so that the bot ends at 120 min
  quick_curve.py --self-test                         cases with a known result; ends in SELF-TEST quick_curve: OK
  quick_curve.py --from-example PATH/tree.json       adapter for a generic example tree schema (see below)

EXAMPLE SCHEMA ADAPTER (--from-example): AN APPROXIMATION, NOT RELIABLE FOR ABSOLUTE NUMBERS.
  Reads a tree file shaped like {"nodes": [{"id": "a", "cost": [10, 15], "ranks": 2, "type": "major",
  "effects": [["speed", "mul", 1.2], ["capacity", "add", 5]], "req": [["root", 1]], "neighbors": ["root"]}]}
  and converts it to the generic model. What it approximates and what it does not:
  - A real game usually has several income sources. Here everything is ONE scalar income. Only the keys in
    WEIGHTS_EXAMPLE count for the pace: speed and yield (each scaled as m**0.5) and end (x1). Any other key
    (capacity, radius, ...) scores 0 on the pace; the bot values them with the floor (--value-floor).
    --with-heuristics also counts aux_rate and aux_load at 50 % of their effect (a rough guess).
    Change a key with --weight KEY=pow:E | share:S | 0.
  - Side income sources (helpers, automation, storage) are NOT modeled, so the gap between large upgrades comes out
    LONGER than the one a real bot measures and the absolute number is not comparable.
  - Large = a node whose "type" is in TYPES_BIG_EXAMPLE (major, milestone), from the tree only.
  - PRICES: the generic costs of the file are used. If your game charges another currency or a price table,
    the human's purchase ORDER (buys the cheapest) is NOT the game's: for price or order questions use your
    real bot's purchase list. This only compares the tree's STRUCTURE (req, neighbors, pace effects).
  - base_income is CALIBRATED (--calibrate-end; by default the end of REF_EXAMPLE) so that the bot ends at a
    chosen minute; the target is 1,000,000 coins unless --target says otherwise.
  - A comparison is printed against a reference baseline (REF_EXAMPLE: illustrative milestones 20/40/60/80/100 min
    and an illustrative largest gap of 900-1200 s) and a verdict. Replace REF_EXAMPLE with your own baseline,
    its date and its source.
  Use it to compare tree variants among themselves (does the purchase distribution improve or worsen?), not to
  say "the gap is X seconds".
  --export-json FILE saves the converted model (to tweak it by hand).
"""

PROFILES = ("bot", "human")
PROFILE_ES_EN = {"bot": "bot", "human": "human"}   # printed labels (internal profile name stays "human")
ALIAS_PROFILE = {"human": "human", "both": "both"}
ALIAS_BIG = {"effect": "effect", "mark": "mark", "both": "both"}
MILESTONES = (0.10, 0.25, 0.50, 0.75, 1.00)
INF = float("inf")


class InputError(Exception):
    pass


# ---------------------------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------------------------

def _effects(raw, nid):
    if raw is None:
        return []
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        raise InputError("node %s: 'effect' must be a dict or a list of dicts" % nid)
    out = []
    for e in raw:
        if not isinstance(e, dict):
            raise InputError("node %s: 'effect' must be a dict" % nid)
        for k in e:
            if k not in ("pace_mult", "pace_add") and not k.startswith("_"):
                raise InputError("node %s: unknown effect '%s' (use pace_mult or pace_add)" % (nid, k))
        out.append((float(e.get("pace_mult", 1.0)), float(e.get("pace_add", 0.0))))
    return out


def load_model(d):
    if not isinstance(d, dict):
        raise InputError("the input must be a JSON object")
    base = float(d.get("base_income", 0))
    obj = float(d.get("total_target", 0))
    if base <= 0:
        raise InputError("base_income must be > 0")
    if obj <= 0:
        raise InputError("total_target must be > 0")
    nodes, ids = [], set()
    for i, n in enumerate(d.get("nodes", [])):
        nid = str(n.get("id", ""))
        if not nid or nid in ids:
            raise InputError("node %d: empty or repeated id (%r)" % (i, nid))
        ids.add(nid)
        ranks = int(n.get("ranks", 1))
        c = n.get("cost", [])
        if isinstance(c, list):
            costs = [float(x) for x in c]
        else:
            m = float(n.get("cost_mult", 1.0))
            costs = [float(c) * m ** k for k in range(ranks)]
        initial = len(costs) == 0
        if not initial and len(costs) < ranks:
            raise InputError("node %s: %d costs for %d ranks" % (nid, len(costs), ranks))
        req = []
        for r in n.get("requires", []):
            req.append((str(r[0]), int(r[1])) if isinstance(r, (list, tuple)) else (str(r), 1))
        nodes.append({"id": nid, "ranks": ranks, "costs": costs, "initial": initial,
                      "effects": _effects(n.get("effect"), nid), "mark": bool(n.get("big", False)),
                      "requires": req, "neighbors": [str(v) for v in n.get("neighbors", [])]})
    for n in nodes:
        for rid, _ in n["requires"]:
            if rid not in ids:
                raise InputError("node %s: requires a nonexistent id (%s)" % (n["id"], rid))
        for v in n["neighbors"]:
            if v not in ids:
                raise InputError("node %s: nonexistent neighbor (%s)" % (n["id"], v))
    return {"base": base, "target": obj, "nodes": nodes, "bands": dict(d.get("bands", {}) or {})}


# ---------------------------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------------------------

def simulate(m, profile, loss=0.30, threshold=0.20, floor=0.01, big_by="both", base=None):
    """Simulates a complete game. Returns a dict with end (s), purchases (purchases), secs (segments)."""
    ing = m["base"] if base is None else base
    factor = 1.0 if profile == "bot" else 1.0 - loss
    ranks = {n["id"]: (n["ranks"] if n["initial"] else 0) for n in m["nodes"]}
    mult, add = 1.0, 0.0
    t = gold = total = 0.0
    target = m["target"]
    purchases, secs = [], []   # secs: (t0, t1, total0, pace)

    def pace():
        return (ing + add) * mult * factor

    def visible(n):
        if n["initial"] or ranks[n["id"]] >= n["ranks"]:
            return False
        for rid, rk in n["requires"]:
            if ranks[rid] < rk:
                return False
        if n["neighbors"] and not any(ranks[v] >= 1 for v in n["neighbors"]):
            return False
        return True

    def effect_de(n):
        mm, ss = 1.0, 0.0
        for a, b in n["effects"]:
            mm *= a
            ss += b
        return mm, ss

    while True:
        r = pace()
        if r <= 0:
            return {"end": INF, "purchases": purchases, "secs": secs, "pace_end": 0.0}
        t_meta = t + (target - total) / r
        cand = [n for n in m["nodes"] if visible(n)]
        chosen = None
        if cand:
            if profile == "human":
                chosen = [min(cand, key=lambda n: n["costs"][ranks[n["id"]]])]
            else:
                pun = []
                for n in cand:
                    c = n["costs"][ranks[n["id"]]]
                    mm, ss = effect_de(n)
                    r_new = (ing + add + ss) * mult * mm * factor
                    gan = max(r_new / r - 1.0, floor)
                    wait = max(0.0, c - gold) / r
                    pun.append((wait + c / (r * gan), n["id"], n, c, wait, gan))
                pun.sort(key=lambda x: (x[0], x[1]))
                chosen = pun
        bought = False
        if chosen:
            for option in chosen:
                if profile == "human":
                    n = option
                    c = n["costs"][ranks[n["id"]]]
                    wait = max(0.0, c - gold) / r
                    gan = None
                else:
                    _, _, n, c, wait, gan = option
                t_purchase = t + wait
                if t_purchase >= t_meta:
                    # cannot buy it before the end; the human would try too, but there is no time left
                    if profile == "human":
                        break
                    continue
                if profile == "bot":
                    # does it bring the end forward? (with the minimum valuation for nodes without pace)
                    total_c = total + r * wait
                    r_val = r * (1.0 + gan)
                    if t_purchase + (target - total_c) / r_val >= t_meta:
                        continue
                secs.append((t, t_purchase, total, r))
                gold += r * wait - c
                total += r * wait
                if gold < 1e-9:
                    gold = 0.0
                t = t_purchase
                mm, ss = effect_de(n)
                ranks[n["id"]] += 1
                mult *= mm
                add += ss
                r_new = pace()
                real_gain = r_new / r - 1.0
                if big_by == "mark":
                    big = n["mark"]
                elif big_by == "effect":
                    big = real_gain >= threshold - 1e-12
                else:
                    big = n["mark"] or real_gain >= threshold - 1e-12
                purchases.append({"t": t, "id": n["id"], "rank": ranks[n["id"]], "cost": c,
                                "pace": r_new, "gain": real_gain, "big": big})
                bought = True
                break
        if not bought:
            secs.append((t, t_meta, total, r))
            return {"end": t_meta, "purchases": purchases, "secs": secs, "pace_end": r}


def milestones(res, target):
    """Seconds at which the collected total reaches each fraction of MILESTONES (interpolating by segments)."""
    out = []
    for f in MILESTONES:
        meta = f * target
        val = INF
        for t0, t1, tot0, r in res["secs"]:
            if tot0 + r * (t1 - t0) >= meta - 1e-9:
                val = t0 + max(0.0, (meta - tot0)) / r
                break
        out.append(val)
    return out


def gaps(times, since, end):
    """Gaps (dur, start, end) between the times >= since, from `since` to `end`."""
    if end <= since:
        return []
    pts = [since] + [x for x in times if since <= x <= end] + [end]
    return [(b - a, a, b) for a, b in zip(pts, pts[1:])]


def parse(m, res, since_s, bands):
    end = res["end"]
    every = [c["t"] for c in res["purchases"]]
    big = [c["t"] for c in res["purchases"] if c["big"]]
    hg = gaps(every, since_s, end)
    hgr = gaps(big, since_s, end)
    fac = float(bands.get("wall_factor", 2.0))
    media_gr = sum(h[0] for h in hgr) / len(hgr) if hgr else 0.0
    walls = [h for h in hgr if media_gr > 0 and h[0] > fac * media_gr and len(hgr) > 1]
    return {"gaps": hg, "gaps_big": hgr, "walls": walls, "media_big": media_gr, "factor": fac,
            "n_purchases": len(every), "n_big": len(big), "milestones": milestones(res, m["target"])}


def verdict(res, an, bands, big_gap_max_s=None):
    """List of band violations (empty = OK)."""
    failures = []
    end_min = res["end"] / 60.0
    hmax = big_gap_max_s if big_gap_max_s is not None else float(bands.get("big_gap_max_s", 360))
    hg = max((h[0] for h in an["gaps_big"]), default=0.0)
    if hg > hmax:
        failures.append("large_gap %.0fs > %.0fs" % (hg, hmax))
    if "gap_max_s" in bands:
        h = max((x[0] for x in an["gaps"]), default=0.0)
        if h > float(bands["gap_max_s"]):
            failures.append("gap %.0fs > %.0fs" % (h, float(bands["gap_max_s"])))
    if "end_min_max" in bands and end_min > float(bands["end_min_max"]):
        failures.append("end %.1f min > %.1f" % (end_min, float(bands["end_min_max"])))
    if "end_min_min" in bands and end_min < float(bands["end_min_min"]):
        failures.append("end %.1f min < %.1f" % (end_min, float(bands["end_min_min"])))
    if bands.get("sin_walls") and an["walls"]:
        failures.append("%d wall(s)" % len(an["walls"]))
    if res["end"] == INF:
        failures.append("the goal is not reached")
    return failures


# ---------------------------------------------------------------------------------------------
# Presentation
# ---------------------------------------------------------------------------------------------

def _min(s):
    return "inf" if s == INF else "%.1f" % (s / 60.0)


def _stretch(h):
    return "%s-%s min" % (_min(h[1]), _min(h[2]))


def _list_out_gaps(title, hs):
    if not hs:
        return ["  %s: no data" % title]
    mx = max(hs, key=lambda h: h[0])
    media = sum(h[0] for h in hs) / len(hs)
    worst = sorted(hs, key=lambda h: -h[0])[:3]
    out = ["  %s: max %.0fs (%s) · mean %.0fs · n=%d" % (title, mx[0], _stretch(mx), media, len(hs))]
    out.append("    3 worst: " + " | ".join("%.0fs (%s)" % (h[0], _stretch(h)) for h in worst))
    return out


def report(name, m, res, an, failures, detail, extra_header=""):
    L = []
    L.append("== profile %s%s ==" % (PROFILE_ES_EN.get(name, name), extra_header))
    L.append("  end: %s min · purchases %d (large %d) · milestones 10/25/50/75/100 %%: %s min" % (
        _min(res["end"]), an["n_purchases"], an["n_big"], " / ".join(_min(h) for h in an["milestones"])))
    if detail:
        L.append("  purchases (minute · id · cost · pace after the purchase):")
        for c in res["purchases"]:
            L.append("    %7.2f · %s%s · %s · %.4g gold/s%s" % (
                c["t"] / 60.0, c["id"], "" if c["rank"] <= 1 else " r%d" % c["rank"], "%.6g" % c["cost"],
                c["pace"], "  [LARGE +%.0f%%]" % (100 * c["gain"]) if c["big"] else ""))
    L += _list_out_gaps("gaps between purchases", an["gaps"])
    L += _list_out_gaps("gaps between large ones", an["gaps_big"])
    if an["walls"]:
        L.append("  WALLS (gap between large ones > %.1fx the mean of %.0fs): %d" % (an["factor"], an["media_big"], len(an["walls"])))
        for h in sorted(an["walls"], key=lambda h: -h[0]):
            L.append("    - %.0fs (%.1fx the mean) at %s" % (h[0], h[0] / an["media_big"], _stretch(h)))
    else:
        L.append("  walls: none")
    hg = max((h[0] for h in an["gaps_big"]), default=0.0)
    L.append("CURVE %s: end=%smin big_gap_max=%.0fs %s" % (PROFILE_ES_EN.get(name, name), _min(res["end"]), hg, "OUT" if failures else "OK"))
    if failures:
        L.append("  outside band: " + "; ".join(failures))
    return L


def run(m, profiles, a, detail, print_out=print, big_gap_max_s=None):
    out = False
    results = {}
    for pf in profiles:
        res = simulate(m, pf, a.loss_human, a.big_thresh, a.floor_value, a.big_by)
        an = parse(m, res, a.since_min * 60.0, m["bands"])
        failures = verdict(res, an, m["bands"], big_gap_max_s)
        out |= bool(failures)
        extra = " (loses %.0f%% of the income)" % (100 * a.loss_human) if pf == "human" else ""
        for line in report(pf, m, res, an, failures, detail, extra):
            print_out(line)
        results[pf] = (res, an, failures)
    if "bot" in results and "human" in results:
        fb, fh = results["bot"][0]["end"], results["human"][0]["end"]
        if fb not in (0.0, INF) and fh != INF:
            print_out("human/bot: x%.2f at the end" % (fh / fb))
    return out, results


def calibrate(m, end_min, a):
    """Finds the base_income with which the bot ends in end_min minutes (bisection on a log scale)."""
    target_s = end_min * 60.0
    lo, hi = 1e-6, 1e9
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        f = simulate(m, "bot", a.loss_human, a.big_thresh, a.floor_value, a.big_by, base=mid)["end"]
        if f > target_s:
            lo = mid
        else:
            hi = mid
        if hi / lo < 1 + 1e-12:
            break
    return math.sqrt(lo * hi)


# ---------------------------------------------------------------------------------------------
# Example schema adapter
# ---------------------------------------------------------------------------------------------

WEIGHTS_EXAMPLE = {   # key -> (mode, value). pow: pace *= m**E ; share: pace *= 1 + S*(m-1)
    "speed": ("pow", 0.5), "yield": ("pow", 0.5), "end": ("share", 1.0),        # illustrative exponents
}
WEIGHTS_HEURISTICS = {                                                            # only with --with-heuristics
    "aux_rate": ("share", 0.5), "aux_load": ("share", 0.5),
}
TYPES_BIG_EXAMPLE = ("major", "milestone")
# Reference baseline (human profile) from your own bot's last report. gap_big_s = "largest gap between
# notable upgrades" of that baseline. ILLUSTRATIVE FIGURES: replace them with your game's baseline.
REF_EXAMPLE = {"milestones_min": (20.0, 40.0, 60.0, 80.0, 100.0), "gap_big_s": (900, 1200),
              "source": "example figures (replace with your game's baseline)"}


def parse_weights(items):
    out = {}
    for it in items or []:
        if "=" not in it:
            raise InputError("--weight expects KEY=pow:E | share:S | 0 (got %r)" % it)
        k, v = it.split("=", 1)
        if v.strip() in ("0", "none", "none"):
            out[k] = None
        else:
            mode, _, num = v.partition(":")
            if mode not in ("pow", "share") or not num:
                raise InputError("--weight %s: unknown mode (use pow:E or share:S)" % it)
            out[k] = (mode, float(num))
    return out


def since_example(path_in, target, with_heuristics, weights_extra):
    try:
        with open(path_in, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        raise InputError("cannot read %s: %s" % (path_in, e))
    if not isinstance(d, dict) or not isinstance(d.get("nodes"), list):
        raise InputError("%s does not have the example tree format ('nodes' missing)" % path_in)
    weights = dict(WEIGHTS_EXAMPLE)
    if with_heuristics:
        weights.update(WEIGHTS_HEURISTICS)
    weights.update(weights_extra)
    nodes, ignored = [], {}
    for n in d["nodes"]:
        try:
            nid, cost, effects = n["id"], n["cost"], n["effects"]
        except KeyError as e:
            raise InputError("node without field %s: tree format differs from the expected one" % e)
        mult = 1.0
        for clave, op, val in effects:
            p = weights.get(clave)
            if p is None or op != "mul":
                ignored[clave] = ignored.get(clave, 0) + 1
                continue
            mode, num = p
            mult *= float(val) ** num if mode == "pow" else 1.0 + num * (float(val) - 1.0)
        out = {"id": nid, "cost": list(cost), "ranks": int(n.get("ranks", 1)),
               "effect": {"pace_mult": mult}, "big": n.get("type") in TYPES_BIG_EXAMPLE,
               "requires": [[r[0], int(r[1])] for r in n.get("req", [])], "neighbors": list(n.get("neighbors", []))}
        nodes.append(out)
    model = {"base_income": 1.0, "total_target": float(target), "nodes": nodes,
              "bands": {"big_gap_max_s": 360, "wall_factor": 2.0}}
    return model, ignored


def compare_example(res, an, big_gap_max_ref=None):
    """Compares against the reference baseline and prints a reliability verdict."""
    L = ["", "-- comparison with the reference baseline (fixed figures, no bot is run) --"]
    hs = [h / 60.0 for h in an["milestones"]]
    L.append("  milestones min  simulated: " + " / ".join("%.1f" % h for h in hs))
    L.append("  milestones min  reference: " + " / ".join("%.1f" % h for h in REF_EXAMPLE["milestones_min"]))
    dev = [abs(a - b) / b for a, b in zip(hs, REF_EXAMPLE["milestones_min"])]
    mx_dev = max(dev)
    hg = max((h[0] for h in an["gaps_big"]), default=0.0)
    lo, hi = REF_EXAMPLE["gap_big_s"]
    L.append("  gap between large ones: simulated %.0fs · reference %d-%ds (a real bot also counts side income sources, which do not exist here)" % (hg, lo, hi))
    L.append("  reference: " + REF_EXAMPLE.get("source", "?"))
    L.append("  WARNING: generic costs of the file. If the game charges another currency or a price table, the human's")
    L.append("         purchase order here is NOT the game's: for prices or order, use the real bot's purchase list.")
    if mx_dev <= 0.12:
        niv = "REASONABLE SHAPE (only compare variants): milestones within 12 %% of the reference (max dev. %.0f %%)" % (100 * mx_dev)
    else:
        niv = "SHAPE NOT RELIABLE: some milestone deviates %.0f %% from the reference" % (100 * mx_dev)
    L.append("  verdict: " + niv)
    L.append("  Use it only to compare tree variants among themselves. The absolute gap number is NOT your real bot's.")
    return L


# ---------------------------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------------------------

def _approx(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def self_test():
    failures = []

    def ok(cond, msg):
        print("  %s %s" % ("ok " if cond else "FAIL", msg))
        if not cond:
            failures.append(msg)

    args = argparse.Namespace(loss_human=0.30, big_thresh=0.20, floor_value=0.01, big_by="both",
                              since_min=0.0)

    # 1) 3-node chain tree, wait computable by hand.
    #    pace 1 -> A (10, x2) at t=10 -> B (40, x2) wait 40/2=20 -> t=30 -> C (160, x2) wait 160/4=40 -> t=70, pace 8.
    #    collected at t=70: 10 + 2*20 + 4*40 = 210; 790 left -> 98.75 s; end = 168.75 s.
    print("case 1: chain A-B-C")
    m = load_model({"base_income": 1, "total_target": 1000, "nodes": [
        {"id": "A", "cost": 10, "effect": {"pace_mult": 2}},
        {"id": "B", "cost": 40, "effect": {"pace_mult": 2}, "requires": ["A"]},
        {"id": "C", "cost": 160, "effect": {"pace_mult": 2}, "requires": ["B"]}]})
    rb = simulate(m, "bot")
    ok([c["id"] for c in rb["purchases"]] == ["A", "B", "C"], "bot buys A, B, C in order")
    ok([_approx(c["t"], x) for c, x in zip(rb["purchases"], (10, 30, 70))] == [True] * 3, "purchase times 10 s / 30 s / 70 s")
    ok(_approx(rb["end"], 168.75), "bot end = 168.75 s (got %.4f)" % rb["end"])
    rh = simulate(m, "human", loss=0.30)
    ok(_approx(rh["end"], 168.75 / 0.7), "human (-30 %%) = 168.75/0.7 = 241.07 s (got %.4f)" % rh["end"])
    ok(rh["end"] > rb["end"], "the human takes longer than the bot")
    ok(all(c["big"] for c in rb["purchases"]), "x2 counts as large (effect >= 20 %)")
    h = milestones(rb, 1000)
    ok(_approx(h[-1], 168.75), "100 %% milestone = end (got %.4f)" % h[-1])
    # 10 % milestone = 100 gold: at t=30 we have 50, pace 4 -> 50 more gold = 12.5 s -> t=42.5
    ok(_approx(h[0], 42.5), "10 %% milestone by hand: 42.5 s (got %.4f)" % h[0])
    an = parse(m, rb, 0.0, {})
    ok([round(x[0], 4) for x in an["gaps_big"]] == [10.0, 20.0, 40.0, 98.75], "gaps between large ones 10/20/40/98.75 s")

    # 2) bot and human decide differently: cheap X with a small gain, pricier Y with a big one.
    #    bot: X payback = 10 + 10/0.05 = 210 ; Y = 30 + 30/1 = 60 -> buys Y first. human: X (cheaper).
    print("case 2: different order bot / human")
    m2 = load_model({"base_income": 1, "total_target": 100000, "nodes": [
        {"id": "X", "cost": 10, "effect": {"pace_mult": 1.05}},
        {"id": "Y", "cost": 30, "effect": {"pace_mult": 2.0}}]})
    ok(simulate(m2, "bot")["purchases"][0]["id"] == "Y", "the bot buys Y first (best gain/cost)")
    ok(simulate(m2, "human")["purchases"][0]["id"] == "X", "the human buys X first (the cheapest)")
    ok(simulate(m2, "human")["end"] > simulate(m2, "bot")["end"], "human ends after the bot")

    # 3) forced wall: two cheap x2 and a very expensive third -> large gaps 10/10/1000..., must be detected.
    #    A at t=10 (pace 2), B (20, x2) at t=20 (pace 4), W (4000, x1.5) waits 4000/4 = 1000 s -> t=1020.
    print("case 3: forced wall")
    m3 = load_model({"base_income": 1, "total_target": 5000, "bands": {"big_gap_max_s": 360}, "nodes": [
        {"id": "A", "cost": 10, "effect": {"pace_mult": 2}},
        {"id": "B", "cost": 20, "effect": {"pace_mult": 2}, "requires": ["A"]},
        {"id": "W", "cost": 4000, "effect": {"pace_mult": 1.5}, "requires": ["B"]}]})
    r3 = simulate(m3, "bot")
    ok(_approx(r3["purchases"][2]["t"], 1020), "W is bought at t=1020 s (got %.2f)" % r3["purchases"][2]["t"])
    a3 = parse(m3, r3, 0.0, m3["bands"])
    ok(len(a3["walls"]) >= 1 and _approx(a3["walls"][0][0], 1000), "the 1000 s wall is detected (%d wall(s))" % len(a3["walls"]))
    ok(verdict(r3, a3, m3["bands"]) != [], "verdict OUT (large gap > 360 s)")

    # 4) no wall: costs that grow at the income's pace (x2 the cost, x2 the pace) must not give a wall.
    print("case 4: smooth progression without a wall")
    m4 = load_model({"base_income": 1, "total_target": 100, "nodes": [
        {"id": "N", "cost": 10, "cost_mult": 1.5, "ranks": 6, "effect": {"pace_mult": 1.3}}]})
    r4 = simulate(m4, "bot")
    a4 = parse(m4, r4, 0.0, m4["bands"])
    ok(a4["walls"] == [], "no wall in a smooth geometric progression")

    # 5) pace_add, per-rank costs, rank requirement and neighbors.
    print("case 5: pace_add, ranks, requires with a rank, neighbors")
    m5 = load_model({"base_income": 1, "total_target": 100000, "nodes": [
        {"id": "R", "cost": [], "ranks": 1},
        {"id": "S", "cost": [10, 30], "ranks": 2, "effect": {"pace_add": 1.0}, "neighbors": ["R"]},
        {"id": "T", "cost": 5, "effect": {"pace_mult": 1.5}, "requires": [["S", 2]]},
        {"id": "U", "cost": 1, "effect": {"pace_mult": 1.5}, "neighbors": ["T"]}]})
    r5 = simulate(m5, "bot")
    ids5 = [(c["id"], c["rank"]) for c in r5["purchases"]]
    ok(ids5[:2] == [("S", 1), ("S", 2)], "S rank 1 and 2 before anything else (T asks for S rank 2)")
    ok(_approx(r5["purchases"][0]["pace"], 2.0), "pace_add +1 over base 1 -> pace 2")
    ok(ids5.index(("T", 1)) < ids5.index(("U", 1)), "U (neighbor T) only after T")
    ok(_approx(r5["purchases"][1]["t"], 10 + 30 / 2.0), "second rank of S paid with its rank cost (30)")

    # 6) the goal closes before buying what no longer pays off.
    print("case 6: do not buy what does not bring the end forward")
    m6 = load_model({"base_income": 1, "total_target": 50, "nodes": [
        {"id": "Z", "cost": 1000, "effect": {"pace_mult": 10}}]})
    r6 = simulate(m6, "bot")
    ok(r6["purchases"] == [] and _approx(r6["end"], 50), "the 1000 purchase is not made with goal 50 (end = 50 s)")

    # 7) calibration: the bot of m must end at the requested minute.
    print("case 7: base_income calibration")
    b = calibrate(m, 5.0, args)
    f = simulate(m, "bot", base=b)["end"]
    ok(_approx(f, 300.0, 1e-6), "calibrated to 5 min: end %.4f s with base %.4f" % (f, b))

    if failures:
        print("SELF-TEST quick_curve: FAIL (%d)" % len(failures))
        return 1
    print("SELF-TEST quick_curve: OK")
    return 0


# ---------------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Exit code: 0 all OK; 1 some profile OUT of band or SELF-TEST failed; 2 invalid input.")
    ap.add_argument("input_error", nargs="?", help="tree JSON (see INPUT)")
    ap.add_argument("--profile", choices=("bot", "human", "both", "human", "both"), default="both", help="profile to simulate (default both)", dest='profile')
    ap.add_argument("--detail", action="store_true", help="lists every purchase: minute, id, cost, pace after buying", dest='detail')
    ap.add_argument("--human-loss", type=float, default=0.30, metavar="F", help="fraction of the income the human loses (0.30)", dest='loss_human')
    ap.add_argument("--threshold-large", type=float, default=0.20, metavar="F", help="pace increase that makes a purchase large (0.20)", dest='big_thresh')
    ap.add_argument("--large-by", choices=("effect", "mark", "both", "effect", "mark", "both"), default=None,
                    help="how 'large' is decided: by effect, only by the JSON mark, or both (default both)", dest='big_by')
    ap.add_argument("--value-floor", type=float, default=0.01, metavar="F",
                    help="minimum bot valuation for nodes without pace (0.01 = 1 %% of the pace)", dest='floor_value')
    ap.add_argument("--from-min", type=float, default=0.0, metavar="MIN", help="start counting gaps at this minute (the example adapter uses 5)", dest='since_min')
    ap.add_argument("--large-gap-max", type=float, default=None, metavar="S", help="overrides the big_gap_max_s band of the JSON", dest='big_gap_max')
    ap.add_argument("--target", type=float, default=None, metavar="GOLD", help="overrides total_target", dest='target')
    ap.add_argument("--base-income", type=float, default=None, metavar="GOLD/S", help="overrides base_income", dest='base_income')
    ap.add_argument("--calibrate-end", type=float, default=None, metavar="MIN",
                    help="adjusts base_income so that the bot ends in MIN minutes (with --from-example: the end of REF_EXAMPLE by default)", dest='calibrate_end')
    ap.add_argument("--self-test", action="store_true", help="synthetic cases with a known result; ends in SELF-TEST quick_curve: OK")
    ap.add_argument("--from-example", metavar="PATH", help="adapter: example tree file (APPROXIMATE, see above)", dest='since_example')
    ap.add_argument("--with-heuristics", action="store_true",
                    help="example adapter: adds aux_rate/aux_load at 50 %% to the pace (default only speed, yield and end)", dest='with_heuristics')
    ap.add_argument("--weight", action="append", metavar="KEY=****",
                    help="example adapter: how an effect key enters the pace (repeatable)", dest='peso')
    ap.add_argument("--export-json", metavar="FILE", help="example adapter: saves the converted model", dest='export_json')
    a = ap.parse_args(argv)
    a.profile = ALIAS_PROFILE.get(a.profile, a.profile)
    a.big_by = ALIAS_BIG.get(a.big_by, a.big_by)

    if a.self_test:
        return self_test()
    if not a.input_error and not a.since_example:
        ap.error("the input JSON is missing (or --self-test / --from-example PATH)")

    try:
        example = bool(a.since_example)
        if example:
            if a.big_by is None:
                a.big_by = "mark"   # large = node type, as the project's balance test would do
            model_json, ignored = since_example(a.since_example, a.target or 1000000, a.with_heuristics, parse_weights(a.peso))
            if a.export_json:
                with open(a.export_json, "w", encoding="utf-8") as f:
                    json.dump(model_json, f, ensure_ascii=False, indent=1)
            if a.since_min == 0.0:
                a.since_min = 5.0
            if a.calibrate_end is None and a.base_income is None:
                a.calibrate_end = REF_EXAMPLE["milestones_min"][-1]
        else:
            if a.big_by is None:
                a.big_by = "both"
            with open(a.input_error, encoding="utf-8") as f:
                model_json = json.load(f)
        m = load_model(model_json)
    except (OSError, ValueError) as e:
        print("Input ERROR: %s" % e, file=sys.stderr)
        return 2
    except InputError as e:
        print("Input ERROR: %s" % e, file=sys.stderr)
        return 2

    if a.target:
        m["target"] = a.target
    if a.base_income:
        m["base"] = a.base_income
    if a.calibrate_end:
        m["base"] = calibrate(m, a.calibrate_end, a)
        print("calibrated base_income: %.6g gold/s (the bot ends at %.1f min)" % (m["base"], a.calibrate_end))
    print("nodes: %d · total_target: %.6g · base_income: %.6g gold/s · large threshold: +%.0f%% (%s) · gaps from min %g" % (
        len(m["nodes"]), m["target"], m["base"], 100 * a.big_thresh, a.big_by, a.since_min))
    if example:
        print("WARNING example adapter: approximation (see --help). Side income sources are not modeled; effects without pace = 0.")
        if ignored:
            print("  keys without a pace effect: " + ", ".join("%s(%d)" % kv for kv in sorted(ignored.items())))

    profiles = PROFILES if a.profile == "both" else (a.profile,)
    out, results = run(m, profiles, a, a.detail, big_gap_max_s=a.big_gap_max)
    if example and "bot" in results:
        for line in compare_example(results["bot"][0], results["bot"][1]):
            print(line)
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
