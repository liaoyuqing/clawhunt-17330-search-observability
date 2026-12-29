"""Diversity re-ranking for searchobs-v0."""
from collections import defaultdict


def diversify(products, limit=10, per_category=3):
    out = []
    seen = defaultdict(int)
    for p in products:
        c = p.get("category", "")
        if seen[c] >= per_category:
            continue
        seen[c] += 1
        out.append(p)
        if len(out) >= limit:
            break
    return out
