"""Dataset loading for searchobs-v0."""
import json
import os


def _load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


class Dataset:
    def __init__(self, products, queries, clicks, ranker_versions, experiments, manifest):
        self.products = products
        self.queries = queries
        self.clicks = clicks
        self.ranker_versions = ranker_versions
        self.experiments = experiments
        self.manifest = manifest
        self.by_id = {p["id"]: p for p in products}

    def __len__(self):
        return len(self.products)


def load_dataset(data_dir, limit_products=None):
    """Load a seeded searchobs dataset from *data_dir*.

    If limit_products is set, only the first N products are kept (used by
    fast smoke checks; the shipped dataset is the authoritative full set).
    """
    p = os.path.join(data_dir, "products.jsonl")
    if not os.path.exists(p):
        raise FileNotFoundError("dataset not found in " + data_dir)
    products = _load_jsonl(p)
    if limit_products is not None:
        products = products[:limit_products]
    queries = _load_jsonl(os.path.join(data_dir, "queries.jsonl"))
    clicks = _load_jsonl(os.path.join(data_dir, "clicks.jsonl"))
    with open(os.path.join(data_dir, "ranker_versions.json"), "r", encoding="utf-8") as f:
        rv = json.load(f)
    with open(os.path.join(data_dir, "experiments.json"), "r", encoding="utf-8") as f:
        ex = json.load(f)
    with open(os.path.join(data_dir, "dataset_manifest.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)
    return Dataset(products, queries, clicks, rv, ex, manifest)
