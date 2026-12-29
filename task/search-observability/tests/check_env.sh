#!/usr/bin/env bash
# searchobs-v0 environment smoke check (AC1).
# Verifies Python, the baseline service, index, ranker, the monitoring stack files and the seed.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 - "$ROOT" <<'PY'
import json
import os
import sys
import tempfile

root = sys.argv[1]
sys.path.insert(0, root)

from app.searchobs.data import load_dataset  # noqa: F401
from app.searchobs.rewrite import rewrite
from app.searchobs.retrieval import SearchIndex
from app.searchobs.cache import ResultCache
from app.searchobs.ranker import Ranker
from app.searchobs.diversity import diversify
from app.searchobs.experiments import assign

assert rewrite("lamp chair")["terms"]
idx = SearchIndex([{"id": "P000001", "title": "Aurora Lamp 101", "category": "home"}])
assert idx.search(["lamp"]) == ["P000001"]
assert idx.index_version == "idx-0001"
assert isinstance(ResultCache(), ResultCache)
r = Ranker(version="r4").score("lamp chair", [{"id": "P000001", "title": "Aurora Lamp 101", "category": "home"}])
assert isinstance(r, list)
assert diversify(r) is not None
assert assign("u0001", "exp_ranking_v1") in ("control", "treatment")

for rel in ("deploy/grafana/dashboards/searchobs.json",
            "deploy/prometheus/rules/searchobs.rules.yml",
            "deploy/alertmanager/alertmanager.yml",
            "deploy/otel/collector.yaml",
            "runbooks/searchobs-runbook.md"):
    assert os.path.isfile(os.path.join(root, rel)), rel
json.load(open(os.path.join(root, "deploy/grafana/dashboards/searchobs.json"), encoding="utf-8"))

import subprocess
with tempfile.TemporaryDirectory() as td:
    out = os.path.join(td, "data")
    sp = subprocess.run([sys.executable, os.path.join(root, "environment", "seed_searchobs.py"), "--out", out],
                        capture_output=True, text=True)
    assert sp.returncode == 0, sp.stderr
    m = json.load(open(os.path.join(out, "dataset_manifest.json"), encoding="utf-8"))
    c = m["counts"]
    assert c == {"products": 100000, "queries": 30000, "clicks": 500000, "ranker_versions": 4, "experiments": 3}, c
    assert m["seed"] == 17330
    print("seed manifest: products=%d queries=%d clicks=%d ranker_versions=%d experiments=%d dataset_hash=%s" % (
        c["products"], c["queries"], c["clicks"], c["ranker_versions"], c["experiments"], m["dataset_hash"]))
print("SEARCHOBS ENV OK")
PY
