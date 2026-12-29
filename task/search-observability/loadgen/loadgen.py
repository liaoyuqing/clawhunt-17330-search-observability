#!/usr/bin/env python3
"""Deterministic load generator for searchobs-v0.

Reproduces the read path calls of a small search frontend: takes the first N
queries from the seeded dataset and issues them against the service in-process.
Usage: python loadgen/loadgen.py --data <dir> --requests 200 --seed 17330
"""
import argparse
import json
import os
import random
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--requests", type=int, default=200)
    ap.add_argument("--seed", type=int, default=17330)
    a = ap.parse_args()
    qpath = os.path.join(a.data, "queries.jsonl")
    rnd = random.Random(a.seed)
    n = 0
    with open(qpath, "r", encoding="utf-8") as f:
        for line in f:
            if n >= a.requests:
                break
            q = json.loads(line)
            # emulate routing to the search endpoint; prints the deterministic query stream
            print(json.dumps({"seq": n, "qid": q["qid"], "q": q["text"], "user": "u%04d" % rnd.randrange(5000)}))
            n += 1
    print("LOADGEN requests=" + str(n), file=sys.stderr)


if __name__ == "__main__":
    main()
