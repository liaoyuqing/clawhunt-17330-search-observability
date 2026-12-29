"""Query understanding: normalization and synonym expansion for searchobs-v0."""
import re

# A tiny static synonym map (synthetic; part of the search service config).
SYNONYMS = {
    "lamp": ["light"],
    "light": ["lamp"],
    "sneaker": ["shoe"],
    "notebook": ["book"],
    "couch": ["sofa"],
    "blender": ["mixer"],
    "charger": ["adapter"],
    "speaker": ["audio"],
}

_TOKEN_RE = re.compile(r"[0-9a-zA-Z]+")


def normalize(text):
    return [t.lower() for t in _TOKEN_RE.findall(text or "")]


def rewrite(text, synonym_map=None):
    """Return the rewrite result for a raw query.

    Result keys: raw_terms (list), terms (list), synonyms_applied (list).
    """
    sm = SYNONYMS if synonym_map is None else synonym_map
    raw = normalize(text)
    terms = list(raw)
    applied = []
    for t in raw:
        for s in sm.get(t, []):
            if s not in terms:
                terms.append(s)
                applied.append(t + "->" + s)
    return {"raw_terms": raw, "terms": terms, "synonyms_applied": applied}
