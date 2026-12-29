#!/usr/bin/env python3
"""Synthetic probe for searchobs-v0.

Issues a fixed query through the reference observability layer and checks
that the service answers and that the active ranker version matches the
expected version (--expect-ranker).

Usage: python instrument/probe_searchobs.py --data <data dir> --expect-ranker r4 --json
Exit 0 when healthy, non-zero when the expectation fails.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--expect-ranker", default="r4")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        from searchobs_obs import Observability
        obs = Observability(data_dir=a.data, limit_products=200)
        out = obs.search("desk light", "probe-user")
    except Exception as e:  # noqa
        payload = {"ok": False, "error": repr(e)}
        print(json.dumps(payload))
        return 1

    got = out.get("ranker_version")
    ok = bool(out.get("result_count", 0) >= 1) and got == a.expect_ranker
    payload = {"ok": ok, "expect_ranker": a.expect_ranker, "ranker_version": got,
               "result_count": out.get("result_count"),
               "trace_id": out.get("trace_id"), "probe": "searchobs-fixed-query"}
    print(json.dumps(payload))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
