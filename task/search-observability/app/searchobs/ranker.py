"""Ranker versions for searchobs-v0."""
import hashlib

RANKER_VERSIONS = ["r1", "r2", "r3", "r4"]
DEFAULT_RANKER = "r4"
FALLBACK_ORDER = {"r4": "r3", "r3": "r2", "r2": "r1", "r1": "r1"}


class RankerTimeout(Exception):
    pass


class Ranker:
    """Deterministic ranker stub with versioned scoring and a timeout mode."""

    def __init__(self, version="r4"):
        self.version = version
        self.timeout = False

    def _score_base(self, q, p):
        h = hashlib.md5((q + "|" + p["id"]).encode("utf-8")).hexdigest()
        return int(h[:8], 16) % 1000

    def score(self, query, candidates):
        if self.timeout:
            raise RankerTimeout("ranker timeout: " + self.version)
        if self.version == "r1":
            return sorted(candidates, key=lambda p: self._score_base(query, p))
        if self.version == "r2":
            return sorted(candidates, key=lambda p: (p.get("price_cents", 0), p["id"]))
        if self.version == "r3":
            return sorted(candidates, key=lambda p: (-self._score_base(query, p), p["id"]))
        return sorted(candidates, key=lambda p: (-self._score_base(query, p), p["id"]))
