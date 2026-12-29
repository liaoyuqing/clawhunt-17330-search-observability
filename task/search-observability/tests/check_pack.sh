#!/usr/bin/env bash
# searchobs-v0 pack reproducibility check (AC1).
# Rebuilds the seeded dataset twice in clean temp dirs, checks the counts and
# the dataset hash are identical both times, and checks the deploy hash.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

EXPECTED_DEPLOY_SHA="2b5feabbf1dda4b2df337ae6c3234c38881a2e625c982d24dbbaaa87c6e3c735"

python3 - "$ROOT" "$EXPECTED_DEPLOY_SHA" <<'PY'
import hashlib
import json
import os
import subprocess
import sys
import tempfile

root, expected_deploy = sys.argv[1], sys.argv[2]

def deploy_hash():
    h = hashlib.sha256()
    base = os.path.join(root, "deploy")
    rels = []
    for dp, _, fns in os.walk(base):
        for fn in fns:
            rels.append(os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, "/"))
    for rel in sorted(rels):
        h.update((rel + "\n").encode())
        h.update(open(os.path.join(root, rel), "rb").read())
    return h.hexdigest()

def run_seed(out):
    p = subprocess.run([sys.executable, os.path.join(root, "environment", "seed_searchobs.py"), "--out", out],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return json.load(open(os.path.join(out, "dataset_manifest.json"), encoding="utf-8"))

with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
    ma = run_seed(a)
    mb = run_seed(b)

c = ma["counts"]
assert c == {"products": 100000, "queries": 30000, "clicks": 500000, "ranker_versions": 4, "experiments": 3}, c
assert mb["counts"] == c
assert ma["dataset_hash"] == mb["dataset_hash"], (ma["dataset_hash"], mb["dataset_hash"])
assert ma["seed"] == 17330

dh = deploy_hash()
print("counts: products=%d queries=%d clicks=%d ranker_versions=%d experiments=%d" % (
    c["products"], c["queries"], c["clicks"], c["ranker_versions"], c["experiments"]))
print("dataset_hash_run1=" + ma["dataset_hash"])
print("dataset_hash_run2=" + mb["dataset_hash"])
print("deploy_sha256=" + dh)
assert dh == expected_deploy, (dh, expected_deploy)

required = ["task.toml", "instruction.md", "environment/seed_searchobs.py",
            "environment/Dockerfile", "instrument/searchobs_obs.py",
            "instrument/probe_searchobs.py", "tests/grade.py", "tests/test.sh",
            "tests/mutation_searchobs.sh", "tests/check_env.sh", "tests/check_pack.sh"]
missing = [r for r in required if not os.path.isfile(os.path.join(root, r))]
assert not missing, missing
print("PACK OK")
PY
