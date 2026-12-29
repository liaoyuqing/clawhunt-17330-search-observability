"""Recommendation pipeline for searchobs-v0: recall -> features -> rank."""


def recall(user_id, clicks, limit=200):
    # very small deterministic recall: items clicked by the same numeric bucket
    bucket = int(user_id) % 97 if str(user_id).isdigit() else 0
    out = []
    for i, c in enumerate(clicks):
        if (hash(str(c.get("qid")) + str(bucket)) % 97) == 0:
            out.append(c.get("pid"))
        if len(out) >= limit:
            break
    return out[:limit]


def features(pids, products_by_id):
    out = []
    for pid in pids:
        p = products_by_id.get(pid)
        if p:
            out.append({"pid": pid, "price": p.get("price_cents", 0), "category": p.get("category", "")})
    return out


def rank(feats, ranker):
    return sorted(feats, key=lambda f: (f.get("price", 0), f["pid"]))
