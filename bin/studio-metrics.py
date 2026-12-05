#!/usr/bin/env python3
"""studio-metrics.py — Claude Code token-usage meter per project.

Usage:
  studio-metrics.py <folder-in-~/.claude/projects> [--since YYYY-MM-DD[THH:MM]]
                      [--until YYYY-MM-DD[THH:MM]] [--repo <git path>] [--json]
                      [--utc] [--self-test]

Reads <project>/<session>.jsonl (main thread) and
<project>/<session>/subagents/agent-<id>.jsonl (+ .meta.json with agentType),
streaming, and never prints any content: only numbers, tool names, agent
types and models.

Rules:
- Deduplicates by message.id (the same message appears once per content
  block; the maximum of each usage field is taken).
- --since/--until dates are read in the machine's LOCAL time (transcript
  timestamps are UTC); --utc reads them as UTC.
- Filtering is per call. A subagent counts in the tables if its first call
  falls in the interval; its numbers use the calls inside the interval.
- eq = input + creation*1.25 + read*0.1 + output*5.
- No HOME or credential is touched: the script only reads transcripts and,
  with --repo, runs a read-only `git log`.

Output: aligned text (<= 30 lines) or JSON with --json. The last line of
--self-test is SELF-TEST studio-metrics: OK or SELF-TEST studio-metrics: FAIL.
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timezone

WAIT_TOOLS = {"SendMessage", "TaskStop", "Monitor", "ListAgents"}
LAUNCHES_TOOLS = {"Agent", "Task"}


# ---------------------------------------------------------------- utilities
def parse_ts(s):
    """Transcript ISO timestamp (UTC, Z) to an aware datetime; None on failure."""
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def parse_arg_date(s, utc=False):
    if not s:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            d = datetime.strptime(s, fmt)
            break
        except ValueError:
            d = None
    if d is None:
        sys.exit("invalid date: %s (use YYYY-MM-DD[THH:MM])" % s)
    if utc:
        return d.replace(tzinfo=timezone.utc)
    return d.astimezone()  # naive -> local, then aware


def is_wait_bash(cmd):
    if not isinstance(cmd, str):
        return False
    if "sleep " in cmd or "until " in cmd or "pgrep" in cmd:
        return True
    return "tail " in cmd and ".log" in cmd


def is_wait(name, inp):
    if name in WAIT_TOOLS:
        return True
    if name == "Bash":
        return is_wait_bash((inp or {}).get("command"))
    return False


def median(xs):
    return statistics.median(xs) if xs else 0


def percentile(xs, p):
    if not xs:
        return 0
    s = sorted(xs)
    k = max(0, min(len(s) - 1, int(round(p * (len(s) - 1)))))
    return s[k]


def ctx(u):
    return u["i"] + u["r"] + u["c"]


def eq(u):
    return u["i"] + u["c"] * 1.25 + u["r"] * 0.1 + u["o"] * 5


# ------------------------------------------------------------------ reading
def walk(project):
    """Returns a list of (path, origin, agent_id, meta) with origin main|sub."""
    out = []
    for name in sorted(os.listdir(project)):
        path = os.path.join(project, name)
        if name.endswith(".jsonl") and os.path.isfile(path):
            out.append((path, "main", None, {}))
        elif os.path.isdir(path):
            sub = os.path.join(path, "subagents")
            if os.path.isdir(sub):
                for r, _d, fs in os.walk(sub):
                    for f in sorted(fs):
                        if f.startswith("agent-") and f.endswith(".jsonl"):
                            aid = f[len("agent-"):-len(".jsonl")]
                            meta = {}
                            mp = os.path.join(r, "agent-%s.meta.json" % aid)
                            try:
                                with open(mp) as fh:
                                    meta = json.load(fh)
                            except Exception:
                                meta = {}
                            out.append((os.path.join(r, f), "sub", aid, meta))
    return out


def read(project):
    """Unique messages by message.id. Each record:
    {origin, aid, meta, model, ts(datetime), u{i,r,c,o}, tools[(name,id,input_min)]}"""
    msgs = {}
    for path, origin, aid, meta in walk(project):
        with open(path, "rb") as fh:
            for line in fh:
                if b'"type":"assistant"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("type") != "assistant":
                    continue
                m = d.get("message") or {}
                mid = m.get("id")
                us = m.get("usage")
                if not mid or not isinstance(us, dict) or m.get("model") == "<synthetic>":
                    continue  # synthetic messages (local errors): no real usage
                rec = msgs.get(mid)
                if rec is None:
                    rec = {"origin": origin, "aid": aid, "meta": meta,
                           "model": m.get("model") or "?",
                           "ts": parse_ts(d.get("timestamp") or ""),
                           "u": {"i": 0, "r": 0, "c": 0, "o": 0},
                           "tools": {}}
                    msgs[mid] = rec
                u = rec["u"]
                u["i"] = max(u["i"], us.get("input_tokens") or 0)
                u["r"] = max(u["r"], us.get("cache_read_input_tokens") or 0)
                u["c"] = max(u["c"], us.get("cache_creation_input_tokens") or 0)
                u["o"] = max(u["o"], us.get("output_tokens") or 0)
                ts = parse_ts(d.get("timestamp") or "")
                if ts and (rec["ts"] is None or ts < rec["ts"]):
                    rec["ts"] = ts
                for x in m.get("content") or []:
                    if isinstance(x, dict) and x.get("type") == "tool_use":
                        tid = x.get("id") or ("?%d" % len(rec["tools"]))
                        if tid in rec["tools"]:
                            continue
                        inp = x.get("input") or {}
                        n = x.get("name") or "?"
                        mini = {}
                        if n == "Bash":
                            mini["command"] = inp.get("command")
                        elif n in LAUNCHES_TOOLS:
                            mini["subagent_type"] = inp.get("subagent_type")
                            mini["model"] = inp.get("model")
                        rec["tools"][tid] = (n, mini)
    return list(msgs.values())


# ------------------------------------------------------------------ computation
def compute(msgs, since, until):
    def inside(r):
        t = r["ts"]
        if t is None:
            return since is None and until is None
        if since and t < since:
            return False
        if until and t > until:
            return False
        return True

    # first global call per subagent (to decide whether it starts in the interval)
    first = {}
    for r in msgs:
        if r["origin"] == "sub" and r["ts"] is not None:
            a = r["aid"]
            if a not in first or r["ts"] < first[a]:
                first[a] = r["ts"]

    sel = [r for r in msgs if inside(r)]
    res = {}
    def cero():
        return {"calls": 0, "reading": 0, "creation": 0, "output": 0, "input": 0, "eq": 0.0}

    tot = cero()
    by_origin = {"main": cero(), "sub": cero()}
    by_model = defaultdict(cero)

    def tally(acc, u):
        acc["calls"] += 1
        acc["input"] += u["i"]
        acc["reading"] += u["r"]
        acc["creation"] += u["c"]
        acc["output"] += u["o"]
        acc["eq"] += eq(u)

    for r in sel:
        tally(tot, r["u"])
        tally(by_origin[r["origin"]], r["u"])
        tally(by_model[r["model"]], r["u"])
    res["totals"] = tot
    res["thread_main"] = by_origin["main"]
    res["subagents_tot"] = by_origin["sub"]
    res["by_model"] = {k: v for k, v in sorted(by_model.items(), key=lambda kv: -kv[1]["eq"])}

    # subagents
    ag = defaultdict(list)
    for r in sel:
        if r["origin"] == "sub":
            ag[r["aid"]].append(r)
    agents = []
    for aid, rs in ag.items():
        rs.sort(key=lambda r: r["ts"] or datetime.min.replace(tzinfo=timezone.utc))
        t0 = first.get(aid)
        if t0 is not None and not inside({"ts": t0}):
            continue  # started outside the interval
        agents.append({
            "aid": aid,
            "kind": rs[0]["meta"].get("agentType") or "?",
            "tool_use_id": rs[0]["meta"].get("toolUseId"),
            "start": ctx(rs[0]["u"]),
            "final": ctx(rs[-1]["u"]),
            "calls": len(rs),
            "eq": sum(eq(r["u"]) for r in rs),
            "models": sorted({r["model"] for r in rs}),
        })
    res["subagents"] = {
        "n": len(agents),
        "start_median": median([a["start"] for a in agents]),
        "final_median": median([a["final"] for a in agents]),
        "calls_median": median([a["calls"] for a in agents]),
    }
    kinds = defaultdict(list)
    for a in agents:
        kinds[a["kind"]].append(a)
    table = []
    for t, lst in kinds.items():
        table.append({
            "kind": t, "n": len(lst),
            "eq": sum(a["eq"] for a in lst),
            "start": median([a["start"] for a in lst]),
            "final": median([a["final"] for a in lst]),
            "calls": median([a["calls"] for a in lst]),
            "models": sorted({m for a in lst for m in a["models"]}),
        })
    table.sort(key=lambda x: -x["eq"])
    res["subagents_by_kind"] = table[:12]

    # main thread
    main = [r for r in sel if r["origin"] == "main"]
    cs = [ctx(r["u"]) for r in main]
    waits = 0
    for r in main:
        if any(is_wait(n, inp) for (n, inp) in r["tools"].values()):
            waits += 1
    res["thread"] = {
        "calls": len(main),
        "ctx_medio": (sum(cs) / len(cs)) if cs else 0,
        "ctx_p90": percentile(cs, 0.9),
        "wait": waits,
        "wait_pct": (100.0 * waits / len(main)) if main else 0.0,
    }

    # launches
    launched = []
    for r in main:
        for tid, (n, inp) in r["tools"].items():
            if n in LAUNCHES_TOOLS:
                launched.append((tid, inp.get("subagent_type") or "general-purpose", inp.get("model") or "(default)"))
    by_kind = Counter(t for _i, t, _m in launched)
    by_model_l = Counter(m for _i, _t, m in launched)
    # general-purpose on Opus: requested, or executed (via the meta toolUseId)
    executed = {}
    for r in msgs:
        if r["origin"] == "sub":
            tid = r["meta"].get("toolUseId")
            if tid:
                executed.setdefault(tid, set()).add(r["model"])
    gp = [(tid, m) for tid, t, m in launched if t == "general-purpose"]
    gp_requested_opus = sum(1 for _t, m in gp if "opus" in m.lower())
    gp_executed_opus = sum(1 for tid, _m in gp if any("opus" in x.lower() for x in executed.get(tid, ())))
    res["launches"] = {
        "total": len(launched),
        "by_kind": dict(by_kind.most_common()),
        "by_model": dict(by_model_l.most_common()),
        "general_purpose": len(gp),
        "general_purpose_opus_requested": gp_requested_opus,
        "general_purpose_opus_executed": gp_executed_opus,
    }
    return res


def git_commits(repo, since, until):
    def git(*a):
        return subprocess.run(["git", "-C", repo] + list(a), capture_output=True, text=True, check=True).stdout
    span = []
    if since:
        span.append("--since=" + since.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000"))
    if until:
        span.append("--until=" + until.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000"))
    merges = len(git("log", "--all", "--merges", "--format=%H", *span).split())
    output = git("log", "--all", "--no-merges", "--name-only", "--format=%x00%H", *span)
    total = docs_only = 0
    for block in output.split("\x00")[1:]:
        lines = block.split("\n")
        files = [x for x in lines[1:] if x.strip()]
        total += 1
        if files and all(f.startswith("docs/") for f in files):
            docs_only += 1
    return {"commits": total, "docs_only": docs_only,
            "docs_only_pct": (100.0 * docs_only / total) if total else 0.0,
            "merges": merges}


# ------------------------------------------------------------------- output
def k(n):
    n = float(n)
    if abs(n) >= 1e9:
        return "%.2fG" % (n / 1e9)
    if abs(n) >= 1e6:
        return "%.1fM" % (n / 1e6)
    if abs(n) >= 1e3:
        return "%.1fk" % (n / 1e3)
    return "%.0f" % n


def text(res, git):
    L = []
    t = res["totals"]
    L.append("TOTAL    calls %-7d read %-8s creation %-8s output %-8s eq %s" % (
        t["calls"], k(t["reading"]), k(t["creation"]), k(t["output"]), k(t["eq"])))
    for name, key in (("main", "thread_main"), ("subag", "subagents_tot")):
        v = res[key]
        pct = 100.0 * v["eq"] / t["eq"] if t["eq"] else 0
        L.append("  %-6s calls %-7d read %-8s creation %-8s output %-8s eq %s (%.0f%%)" % (
            name, v["calls"], k(v["reading"]), k(v["creation"]), k(v["output"]), k(v["eq"]), pct))
    L.append("  models: " + "; ".join("%s %d calls, eq %s" % (m, v["calls"], k(v["eq"]))
                                       for m, v in list(res["by_model"].items())[:4]))
    s = res["subagents"]
    L.append("SUBAGENTS n %d  start median %s  end median %s  calls median %.0f" % (
        s["n"], k(s["start_median"]), k(s["final_median"]), s["calls_median"]))
    L.append("  %-26s %5s %8s %8s %8s %6s  %s" % ("agentType", "n", "eq", "start", "end", "calls", "models"))
    for a in res["subagents_by_kind"]:
        L.append("  %-26s %5d %8s %8s %8s %6.0f  %s" % (
            a["kind"][:26], a["n"], k(a["eq"]), k(a["start"]), k(a["final"]), a["calls"],
            ",".join(m.replace("claude-", "") for m in a["models"])))
    h = res["thread"]
    L.append("THREAD   calls %d  mean context %s  p90 %s  waits %d (%.1f%%)" % (
        h["calls"], k(h["ctx_medio"]), k(h["ctx_p90"]), h["wait"], h["wait_pct"]))
    l = res["launches"]
    L.append("LAUNCHES total %d  general-purpose %d (Opus requested %d, Opus executed %d)" % (
        l["total"], l["general_purpose"], l["general_purpose_opus_requested"], l["general_purpose_opus_executed"]))
    L.append("  by type:    " + ", ".join("%s %d" % (a, b) for a, b in list(l["by_kind"].items())[:8]))
    L.append("  by model:   " + ", ".join("%s %d" % (a, b) for a, b in l["by_model"].items()))
    if git is not None:
        L.append("GIT      non-merge commits %d  docs/-only %d (%.0f%%)  merges %d" % (
            git["commits"], git["docs_only"], git["docs_only_pct"], git["merges"]))
    return "\n".join(L)


# --------------------------------------------------------------- self-test
def _line(mid, ts, model, i, r, c, o, tools=()):
    content = [{"type": "tool_use", "id": tid, "name": n, "input": inp} for (tid, n, inp) in tools]
    if not content:
        content = [{"type": "text", "text": "x"}]
    return json.dumps({"type": "assistant", "timestamp": ts,
                       "message": {"id": mid, "model": model, "content": content,
                                   "usage": {"input_tokens": i, "cache_read_input_tokens": r,
                                             "cache_creation_input_tokens": c, "output_tokens": o}}},
                      separators=(",", ":")) + "\n"


def selfcheck():
    ok = True
    failures = []
    tmp = tempfile.mkdtemp(prefix="studio-metrics-")
    try:
        prj = os.path.join(tmp, "prj")
        os.makedirs(os.path.join(prj, "s1", "subagents"))
        # session: 3 calls (one duplicated across two blocks), 1 wait, 1 gp opus launch
        with open(os.path.join(prj, "s1.jsonl"), "w") as f:
            f.write(_line("m1", "2025-01-01T10:00:00Z", "opus", 10, 1000, 100, 50,
                           [("t1", "Bash", {"command": "sleep 5"})]))
            f.write(_line("m1", "2025-01-01T10:00:00Z", "opus", 10, 1000, 100, 50))  # duplicate
            f.write(_line("m2", "2025-01-01T10:05:00Z", "opus", 20, 2000, 200, 100,
                           [("t2", "Agent", {"subagent_type": "general-purpose", "model": "opus", "prompt": "SECRET"}),
                            ("t3", "Agent", {"subagent_type": "godot-engineer", "model": "sonnet"})]))
            f.write(_line("m3", "2025-01-02T10:00:00Z", "opus", 30, 3000, 300, 200,
                           [("t4", "Bash", {"command": "ls"})]))
            f.write("not json\n")
            f.write('{"type":"user","message":{"content":"SECRET"}}\n')
        sub = os.path.join(prj, "s1", "subagents")
        with open(os.path.join(sub, "agent-aaa.jsonl"), "w") as f:
            f.write(_line("a1", "2025-01-01T10:06:00Z", "sonnet", 5, 100, 50, 10))
            f.write(_line("a2", "2025-01-01T10:07:00Z", "sonnet", 5, 300, 20, 20))
            f.write(_line("a3", "2025-01-01T10:08:00Z", "sonnet", 5, 500, 0, 30))
        with open(os.path.join(sub, "agent-aaa.meta.json"), "w") as f:
            json.dump({"agentType": "godot-engineer", "toolUseId": "t3"}, f)
        with open(os.path.join(sub, "agent-bbb.jsonl"), "w") as f:
            f.write(_line("b1", "2025-01-01T10:06:30Z", "opus", 10, 200, 100, 10))
            f.write(_line("b2", "2025-01-01T10:07:30Z", "opus", 10, 400, 0, 10))
        with open(os.path.join(sub, "agent-bbb.meta.json"), "w") as f:
            json.dump({"agentType": "general-purpose", "toolUseId": "t2"}, f)

        msgs = read(prj)
        r = compute(msgs, None, None)

        def chk(name, actual, expected):
            nonlocal ok
            if actual != expected:
                ok = False
                failures.append("%s: %r != %r" % (name, actual, expected))

        # totals: m1(10,1000,100,50) m2(20,2000,200,100) m3(30,3000,300,200) a1..a3 b1 b2
        chk("calls", r["totals"]["calls"], 8)  # the duplicate does not count
        chk("read", r["totals"]["reading"], 1000 + 2000 + 3000 + 100 + 300 + 500 + 200 + 400)
        chk("creation", r["totals"]["creation"], 100 + 200 + 300 + 50 + 20 + 0 + 100 + 0)
        chk("output", r["totals"]["output"], 50 + 100 + 200 + 10 + 20 + 30 + 10 + 10)
        chk("thread calls", r["thread_main"]["calls"], 3)
        chk("sub calls", r["subagents_tot"]["calls"], 5)
        chk("eq m1", round(eq({"i": 10, "r": 1000, "c": 100, "o": 50}), 6), 10 + 125 + 100 + 250)
        chk("n subagents", r["subagents"]["n"], 2)
        # starts: aaa 155, bbb 310 -> median 232.5; ends aaa 505, bbb 410 -> 457.5; calls 3,2 -> 2.5
        chk("start median", r["subagents"]["start_median"], 232.5)
        chk("end median", r["subagents"]["final_median"], 457.5)
        chk("calls median", r["subagents"]["calls_median"], 2.5)
        kinds = {a["kind"]: a for a in r["subagents_by_kind"]}
        chk("type engineer n", kinds["godot-engineer"]["n"], 1)
        chk("type engineer calls", kinds["godot-engineer"]["calls"], 3)
        chk("wait", r["thread"]["wait"], 1)
        chk("launches", r["launches"]["total"], 2)
        chk("gp", r["launches"]["general_purpose"], 1)
        chk("gp opus requested", r["launches"]["general_purpose_opus_requested"], 1)
        chk("gp opus executed", r["launches"]["general_purpose_opus_executed"], 1)
        chk("by type", r["launches"]["by_kind"].get("godot-engineer"), 1)
        # date filter: only 2025-01-02
        r2 = compute(msgs, parse_arg_date("2025-01-02", True), None)
        chk("since filter calls", r2["totals"]["calls"], 1)
        chk("since filter subagents", r2["subagents"]["n"], 0)
        # until filter: until 10:05:30 -> m1, m2
        r3 = compute(msgs, None, parse_arg_date("2025-01-01T10:05:30", True))
        chk("until filter calls", r3["totals"]["calls"], 2)
        # interval 10:06:45..10:07:45: aaa starts before (outside), bbb starts 10:06:30 (outside) -> 0 agents, 2 calls
        r4 = compute(msgs, parse_arg_date("2025-01-01T10:06:45", True), parse_arg_date("2025-01-01T10:07:45", True))
        chk("crossed filter agents", r4["subagents"]["n"], 0)
        chk("crossed filter calls", r4["totals"]["calls"], 2)
        # the text does not leak content
        txt = text(r, None)
        if "SECRET" in txt:
            ok = False
            failures.append("the output contains message content")
        if len(txt.splitlines()) > 30:
            ok = False
            failures.append("output > 30 lines")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for f in failures:
        print("  FAIL: " + f)
    print("SELF-TEST studio-metrics: " + ("OK" if ok else "FAIL"))
    return 0 if ok else 1


# --------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Claude Code token usage per project.")
    ap.add_argument("project", nargs="?", help="folder in ~/.claude/projects (name or path)")
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--repo")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--utc", action="store_true", help="read --since/--until as UTC (default: local time)")
    ap.add_argument("--self-test", action="store_true", dest="selfcheck")
    a, extra = ap.parse_known_args()
    # folder names in ~/.claude/projects start with "-": argparse
    # takes them for options; the first leftover that looks like that is the project.
    if not a.project and extra and extra[0].startswith("-") and not extra[0].startswith("--"):
        a.project = extra.pop(0)
    if extra:
        ap.error("unrecognized arguments: %s" % " ".join(extra))
    if a.selfcheck:
        sys.exit(selfcheck())
    if not a.project:
        ap.error("missing project folder")
    p = a.project
    if not os.path.isdir(p):
        p = os.path.join(os.path.expanduser("~/.claude/projects"), p)
    if not os.path.isdir(p):
        sys.exit("folder does not exist: %s" % a.project)
    since = parse_arg_date(a.since, a.utc)
    until = parse_arg_date(a.until, a.utc)
    res = compute(read(p), since, until)
    git = git_commits(a.repo, since, until) if a.repo else None
    if a.json:
        if git is not None:
            res["git"] = git
        print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    else:
        print(text(res, git))


if __name__ == "__main__":
    main()
