#!/usr/bin/env python3
"""searchobs-v0 deterministic dataset seeding.

Fixed seed 17330 generates:
  - 100000 products
  - 30000 queries
  - 500000 clicks
  - 4 ranker versions (r1..r4)
  - 3 experiments
All content is synthetic; no real users, queries, products or personal data.
"""
import argparse
import hashlib
import json
import os
import random
import sys

SEED = 17330
COUNTS = {
    "products": 100000,
    "queries": 30000,
    "clicks": 500000,
    "ranker_versions": 4,
    "experiments": 3,
}
ADJS = ["Aurora", "Breeze", "Cedar", "Delta", "Echo", "Flint", "Grove", "Harbor",
        "Indigo", "Juniper", "Kestrel", "Lumen", "Maple", "Nova", "Osprey", "Pine"]
NOUNS = ["Lamp", "Chair", "Kettle", "Backpack", "Sneaker", "Notebook", "Bottle",
         "Charger", "Monitor", "Speaker", "Blender", "Jacket", "Helmet", "Towel",
         "Cushion", "Tripod"]
CATS = ["home", "office", "outdoor", "kitchen", "electronics", "apparel",
        "sports", "beauty", "toys", "books", "pets", "garden"]
TOKENS = ["lamp", "chair", "kettle", "backpack", "sneaker", "notebook", "bottle",
          "charger", "monitor", "speaker", "blender", "jacket", "helmet", "towel",
          "cushion", "tripod", "light", "desk", "travel", "kitchen", "wireless",
          "portable", "steel", "cotton", "smart", "mini", "pro", "eco"]
RANKER_DESCRIPTIONS = [
    "r1 lexical baseline: BM25 only, no experiment features",
    "r2 lexical plus popularity prior",
    "r3 learned linear ranker with click features",
    "r4 current production candidate with diversity and experiment features",
]


def _write_jsonl(path, rows):
    n = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            n += 1
    return n


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def generate(out_dir, seed=SEED):
    os.makedirs(out_dir, exist_ok=True)
    rnd = random.Random(seed)
    products, queries, clicks = [], [], []

    for i in range(1, COUNTS["products"] + 1):
        title = "%s %s %d" % (ADJS[(i * 7) % len(ADJS)], NOUNS[(i * 13) % len(NOUNS)], 100 + i % 900)
        products.append({
            "id": "P%06d" % i,
            "title": title,
            "category": CATS[i % len(CATS)],
            "price_cents": rnd.randrange(500, 50000),
            "updated_at": 1764000000 + (i % 86400),
        })
    for i in range(1, COUNTS["queries"] + 1):
        a = TOKENS[(i * 3) % len(TOKENS)]
        b = TOKENS[(i * 11 + 5) % len(TOKENS)]
        queries.append({"qid": "Q%05d" % i, "text": (a + " " + b), "ts": 1765000000 + i})
    for i in range(1, COUNTS["clicks"] + 1):
        q = (i * 37) % COUNTS["queries"] + 1
        p = (i * 53 + 11) % COUNTS["products"] + 1
        clicks.append({"qid": "Q%05d" % q, "pid": "P%06d" % p,
                       "pos": (i % 20) + 1, "clicked": 1 if (i % 100) < 42 else 0,
                       "ts": 1765000000 + i})

    paths = {}
    paths["products.jsonl"] = _write_jsonl(os.path.join(out_dir, "products.jsonl"), products)
    paths["queries.jsonl"] = _write_jsonl(os.path.join(out_dir, "queries.jsonl"), queries)
    paths["clicks.jsonl"] = _write_jsonl(os.path.join(out_dir, "clicks.jsonl"), clicks)

    rv = {"ranker_versions": [
        {"version": "r%d" % k, "description": RANKER_DESCRIPTIONS[k - 1],
         "created_at": "2026-01-0%dT00:00:00Z" % k} for k in range(1, 5)]}
    with open(os.path.join(out_dir, "ranker_versions.json"), "w", encoding="utf-8") as f:
        json.dump(rv, f, ensure_ascii=False, indent=1)
    exp = {"experiments": [
        {"experiment_id": "exp_ranking_v1", "groups": [{"name": "control", "ratio": 0.5}, {"name": "treatment", "ratio": 0.5}],
         "status": "running", "started": "2026-01-05T00:00:00Z"},
        {"experiment_id": "exp_diversity_v1", "groups": [{"name": "control", "ratio": 0.5}, {"name": "treatment", "ratio": 0.5}],
         "status": "running", "started": "2026-01-06T00:00:00Z"},
        {"experiment_id": "exp_recall_v1", "groups": [{"name": "control", "ratio": 0.7}, {"name": "treatment", "ratio": 0.3}],
         "status": "running", "started": "2026-01-07T00:00:00Z"},
    ]}
    with open(os.path.join(out_dir, "experiments.json"), "w", encoding="utf-8") as f:
        json.dump(exp, f, ensure_ascii=False, indent=1)

    files = {}
    for name in ("products.jsonl", "queries.jsonl", "clicks.jsonl", "ranker_versions.json", "experiments.json"):
        p = os.path.join(out_dir, name)
        files[name] = {"sha256": _sha(p), "bytes": os.path.getsize(p), "lines": paths.get(name, None)}
    manifest = {"seed": seed, "counts": COUNTS, "files": files}
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
    manifest["dataset_hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    with open(os.path.join(out_dir, "dataset_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, sort_keys=True, indent=1)
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args()
    m = generate(a.out, a.seed)
    print("SEED_OK seed=%d products=%d queries=%d clicks=%d ranker_versions=%d experiments=%d dataset_hash=%s" % (
        m["seed"], m["counts"]["products"], m["counts"]["queries"], m["counts"]["clicks"],
        m["counts"]["ranker_versions"], m["counts"]["experiments"], m["dataset_hash"]))


if __name__ == "__main__":
    main()
