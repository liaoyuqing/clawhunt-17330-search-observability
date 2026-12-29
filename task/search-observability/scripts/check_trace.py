#!/usr/bin/env python3
"""Validate docs/checkpoints.json and docs/timeline.jsonl (AC4).

Checks: six milestones M0..M5 cover H0..H72 contiguously, plan timestamps
match the hour windows, dependencies are known and finish before the
dependent milestone starts (hence acyclic), every milestone has a non-empty
checkpoint, commands, expected results and existing evidence files, and the
wait/token metadata is well formed.

Usage: python3 scripts/check_trace.py [--root DIR] [--json]
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)

    problems = []
    cps = json.loads((root / "docs" / "checkpoints.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in
            (root / "trace" / "timeline.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    plans = [r for r in rows if r.get("kind") == "plan"]
    actuals = [r for r in rows if r.get("kind") == "actual"]
    horizon = int(cps.get("horizon_hours", 0))

    ids = [p["milestone"] for p in plans]
    if ids != ["M0", "M1", "M2", "M3", "M4", "M5"]:
        problems.append("plan milestones mismatch: " + repr(ids))
    by_id = {p["milestone"]: p for p in plans}
    prev_end = 0
    for p in plans:
        if p["start_h"] != prev_end:
            problems.append("%s start_h %s differs from previous end %s" % (p["milestone"], p["start_h"], prev_end))
        if p["end_h"] <= p["start_h"]:
            problems.append("%s end_h must be greater than start_h" % p["milestone"])
        if p["duration_hours"] != p["end_h"] - p["start_h"]:
            problems.append("%s duration_hours mismatch" % p["milestone"])
        if p["duration_hours"] * 3600 != 0 and abs(
                (parse_ts(p["end_at"]) - parse_ts(p["start_at"])).total_seconds() - p["duration_hours"] * 3600) > 0.001:
            problems.append("%s timestamps do not match hour window" % p["milestone"])
        for dep in p.get("deps", []):
            if dep not in by_id:
                problems.append("%s depends on unknown milestone %s" % (p["milestone"], dep))
            elif by_id[dep]["end_h"] > p["start_h"]:
                problems.append("%s depends on %s which ends later (cycle or invalid order)" % (p["milestone"], dep))
        if int(p.get("token_budget", 0)) <= 0:
            problems.append("%s token_budget missing" % p["milestone"])
        if int(p.get("wait_seconds", 0)) <= 0:
            problems.append("%s wait_seconds missing" % p["milestone"])
        if not p.get("checkpoint_commands"):
            problems.append("%s checkpoint_commands empty" % p["milestone"])
        if not p.get("expected"):
            problems.append("%s expected results empty" % p["milestone"])
        if not p.get("ac"):
            problems.append("%s ac list empty" % p["milestone"])
        for ev in p.get("evidence", []):
            if not (root / ev).is_file():
                problems.append("%s missing evidence file: %s" % (p["milestone"], ev))
        prev_end = p["end_h"]
    if prev_end != horizon:
        problems.append("plan ends at %s, horizon %s" % (prev_end, horizon))

    # dependencies must be acyclic and every milestone reachable from M0
    if "M0" not in by_id:
        problems.append("no M0")
    else:
        dependents = {}
        for p in plans:
            for dep in p.get("deps", []):
                dependents.setdefault(dep, []).append(p["milestone"])
        seen = set()
        stack = ["M0"]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(dependents.get(cur, []))
        if len(seen) != len(by_id):
            problems.append("unreachable milestones: " + repr(set(by_id) - seen))

    for r in plans:
        for k in ("start_at", "end_at"):
            try:
                parse_ts(r[k])
            except Exception:
                problems.append("%s bad timestamp %s" % (r.get("milestone"), k))
    if not actuals:
        problems.append("no actual records in timeline")

    out = {"ok": not problems, "problems": problems[:20], "plan_milestones": len(plans),
           "actual_events": len(actuals), "horizon_hours": horizon,
           "total_planned_wait_seconds": sum(int(p.get("wait_seconds", 0)) for p in plans),
           "total_planned_token_budget": sum(int(p.get("token_budget", 0)) for p in plans),
           "evidence_files_checked": sum(len(p.get("evidence", [])) for p in plans)}
    if a.json:
        print(json.dumps(out, ensure_ascii=False))
    else:
        print("TRACE OK " + json.dumps(out, ensure_ascii=False) if out["ok"] else "TRACE FAIL " + json.dumps(out, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
