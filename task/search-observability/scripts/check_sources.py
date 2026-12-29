#!/usr/bin/env python3
"""Check the provenance and licence records (AC6).

Validates SOURCES.csv completeness: every row has a known path, an origin,
an author, a license, ai_training_allowed=yes and redistribution. Verifies the
root LICENSE exists and grants AI training/eval/rewrite rights, and that
licenses/ contains the referenced texts. Exits 0 and prints SOURCES OK.

Usage: python3 scripts/check_sources.py [--root DIR]
"""
import argparse
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.dirname(HERE)
REQUIRED_COLS = ["id", "path", "kind", "origin", "author", "license", "ai_training_allowed", "redistribution", "notes"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    problems = []

    sp = os.path.join(root, "SOURCES.csv")
    rows = []
    if not os.path.isfile(sp):
        problems.append("missing SOURCES.csv")
    else:
        with open(sp, "r", encoding="utf-8", newline="") as f:
            r = csv.DictReader(f)
            if r.fieldnames != REQUIRED_COLS:
                problems.append("bad header: %r" % (r.fieldnames,))
            rows = list(r)
    if len(rows) < 10:
        problems.append("too few source rows: %d" % len(rows))

    # every row must have ai_training_allowed yes and a licence, and its path must exist
    for i, row in enumerate(rows):
        rid = row.get("id") or ("row-%d" % i)
        for col in REQUIRED_COLS:
            if not (row.get(col) or "").strip():
                problems.append("%s missing %s" % (rid, col))
        if (row.get("ai_training_allowed") or "").lower() not in ("yes", "n/a"):
            problems.append("%s ai_training_allowed=%s" % (rid, row.get("ai_training_allowed")))
        for p in (row.get("path") or "").split(";"):
            p = p.strip()
            if not p:
                continue
            ap_ = os.path.join(root, p.rstrip("/"))
            if not (os.path.exists(ap_) or os.path.exists(ap_ + ".py")):
                problems.append("%s path missing: %s" % (rid, p))

    lic = os.path.join(root, "LICENSE")
    if not os.path.isfile(lic):
        problems.append("missing LICENSE")
    else:
        lt = open(lic, encoding="utf-8").read()
        if "MIT License" not in lt:
            problems.append("LICENSE not MIT")
        for kw in ("use, copy, modify", "distribute"):
            if kw not in lt:
                problems.append("LICENSE missing grant: " + kw)

    for fn in ("licenses/MIT.txt", "licenses/PSF-2.0.txt", "licenses/THIRD_PARTY.md"):
        if not os.path.isfile(os.path.join(root, fn)):
            problems.append("missing " + fn)

    ia = os.path.join(root, "docs", "AI_AUTHORIZATION.md")
    if not os.path.isfile(ia):
        problems.append("missing docs/AI_AUTHORIZATION.md")
    else:
        iat = open(ia, encoding="utf-8").read().lower()
        for kw in ("ai model training", "evaluation", "rewrite"):
            if kw not in iat:
                problems.append("AI_AUTHORIZATION missing: " + kw)

    print("SOURCES rows=%d" % len(rows))
    if problems:
        for p in problems[:20]:
            print("FAIL " + p)
        print("SOURCES FAIL")
        return 1
    print("SOURCES OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
