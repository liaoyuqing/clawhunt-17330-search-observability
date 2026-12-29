"""Inverted index retrieval for searchobs-v0 (baseline, no metrics)."""
from collections import defaultdict

INDEX_VERSION = "idx-0001"


class SearchIndex:
    def __init__(self, products):
        self.products = products
        self.index = defaultdict(list)
        self.index_version = INDEX_VERSION
        self.freshness_lag_seconds = 0.0
        self._build()

    def _build(self):
        for i, p in enumerate(self.products):
            for tok in (p["title"].lower().split() + [p["category"].lower()]):
                self.index[tok].append(i)

    def search(self, terms, limit=50):
        """Return candidate product ids for the rewritten terms."""
        if not terms:
            return []
        seen = set()
        for t in terms:
            for i in self.index.get(t, []):
                seen.add(i)
        scored = sorted(seen, key=lambda i: (self.products[i]["category"], i))[:limit]
        return [self.products[i]["id"] for i in scored]
