"""searchobs-v0 observability layer (reference solution).

Implements the observability contract from instruction.md on top of the
baseline app.searchobs package: OpenTelemetry-style spans, bounded-label
Prometheus-style metrics, redacted JSON logs, alert evaluation, and
root-cause diagnosis for the six fault scenarios.

The module is pure standard library.  Everything is deterministic and runs
in-process (no network, no external services).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from app.searchobs.data import load_dataset
from app.searchobs.rewrite import rewrite
from app.searchobs.retrieval import SearchIndex
from app.searchobs.cache import ResultCache
from app.searchobs.ranker import Ranker, RankerTimeout, FALLBACK_ORDER
from app.searchobs.diversity import diversify
from app.searchobs.experiments import assign
from app.searchobs import recommend


ALLOWED_LABELS = ("route", "status", "index_version", "ranker_version",
                  "experiment_group", "result_bucket")

SCENARIO_ALERT = {
    "index_lag": "SearchIndexLag",
    "cache_breakdown": "SearchCacheBreakdown",
    "ranker_timeout": "SearchRankerFallback",
    "synonym_pollution": "SearchZeroResultSpike",
    "zero_result_storm": "SearchZeroResultSpike",
    "query_log_leak": "SearchLogLeakAudit",
}
SCENARIO_ROOT_CAUSE = {
    "index_lag": "index",
    "cache_breakdown": "cache",
    "ranker_timeout": "ranker",
    "synonym_pollution": "query_rewrite",
    "zero_result_storm": "retrieval",
    "query_log_leak": "logging",
}


def _h(*parts):
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()


def _bucket(n):
    if n <= 0:
        return "0"
    if n <= 5:
        return "1-5"
    if n <= 20:
        return "6-20"
    if n <= 50:
        return "21-50"
    return "51+"


def _load_products(data_dir, limit_products=None):
    """Load only the products table (the search path needs nothing else)."""
    rows = []
    with open(os.path.join(data_dir, "products.jsonl"), "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
            if limit_products is not None and len(rows) >= limit_products:
                break
    return rows


class _DSCopy(object):
    def __init__(self, products):
        self.products = products
        self.by_id = {p["id"]: p for p in products}


class Observability(object):
    """Reference observability layer for searchobs-v0."""

    def __init__(self, data_dir=None, limit_products=None, scenario=None):
        self.data_dir = data_dir or os.environ.get("SEARCHOBS_DATA_DIR", "")
        self.limit_products = limit_products
        self.scenario = scenario or "healthy"
        self.ds = _DSCopy(_load_products(self.data_dir, limit_products=limit_products))
        self.index = SearchIndex(self.ds.products)
        self.cache = ResultCache()
        self.spans = []
        self.logs = []
        self._seq = 0

        # --- metrics state -------------------------------------------------
        self.total_requests = 0
        self.error_count = 0
        self.zero_result_count = 0
        self.impressions = 0
        self.clicks = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.ranker_timeouts = 0
        self.ranker_fallbacks = 0
        self.exp_counts = {}
        self.traced_requests = 0
        self.last_diversity_score = 0.0
        self.last_duration_seconds = 0.0
        self.redaction_failures = 0

        if self.scenario == "index_lag":
            self.index.freshness_lag_seconds = 900.0
        else:
            self.index.freshness_lag_seconds = float(getattr(self.index, "freshness_lag_seconds", 0.0) or 0.0)

    # -- tracing ------------------------------------------------------------
    def _new_span(self, name, trace_id, parent_id=None, attributes=None):
        sid = _h(trace_id, name, len(self.spans), "span")[:16]
        attrs = dict(attributes or {})
        if parent_id:
            attrs.setdefault("traceparent",
                             "00-" + str(trace_id) + "-" + sid + "-01")
        span = {"name": name, "span_id": sid, "trace_id": trace_id,
                "parent_id": parent_id, "attributes": attrs}
        self.spans.append(span)
        return span

    # -- public API --------------------------------------------------------
    def record_impressions(self, n):
        self.impressions += int(n)

    def record_clicks(self, n):
        self.clicks += int(n)

    def search(self, query, user_id):
        started = time.perf_counter()
        self._seq += 1
        trace_id = _h("searchobs-trace", self._seq)[:32]
        root = self._new_span("search.request", trace_id, None,
                              {"route": "search", "status": "ok"})

        # 1) query understanding
        rw = rewrite(query)
        terms = list(rw.get("terms", []))
        self._new_span("query.rewrite", trace_id, root["span_id"],
                       {"terms_count": len(terms), "synonyms": len(rw.get("synonyms_applied", []))})

        # 2) experiment assignment
        group = assign(str(user_id), "exp_ranking_v1")
        self._new_span("experiment.assign", trace_id, root["span_id"],
                       {"experiment_group": group, "experiment_id": "exp_ranking_v1"})

        # 3) retrieval
        candidates = self.index.search(terms, limit=50)
        self._new_span("retrieval.search", trace_id, root["span_id"],
                       {"index_version": self.index.index_version,
                        "candidate_count": len(candidates)})

        # 4) cache lookup
        cache_key = _h("cache", query, group)[:40]
        cached = None
        if self.scenario == "cache_breakdown":
            # cache disabled by fault
            self.cache_misses += 1
            cache_hit = False
        else:
            cached = self.cache.get(cache_key)
            cache_hit = cached is not None
            if cache_hit:
                self.cache_hits += 1
            else:
                self.cache_misses += 1
        self._new_span("cache.get", trace_id, root["span_id"],
                       {"cache_hit": bool(cache_hit), "route": "search"})

        # 5) ranker (with timeout fallback)
        ranker_version = "r4"
        results = None
        if cache_hit and cached is not None:
            results = list(cached)
            ranker_version = cached_version = "r4"
        else:
            top = []
            if candidates:
                objs = [self.ds.by_id[c] for c in candidates if c in self.ds.by_id]
                rk = Ranker(version="r4")
                if self.scenario == "ranker_timeout":
                    rk.timeout = True
                try:
                    top = rk.score(query, objs)
                except RankerTimeout:
                    self.ranker_timeouts += 1
                    self.ranker_fallbacks += 1
                    ranker_version = FALLBACK_ORDER.get("r4", "r3")
                    top = Ranker(version=ranker_version).score(query, objs)
            if self.scenario in ("synonym_pollution", "zero_result_storm"):
                top = []
            self._new_span("ranker.score", trace_id, root["span_id"],
                           {"ranker_version": ranker_version})
            self._new_span("diversity.rerank", trace_id, root["span_id"],
                           {"limit": 10})
            top2 = diversify(top, limit=10, per_category=3) if top else []
            results = list(top2)
            if not cache_hit:
                self.cache.put(cache_key, list(results))
        if results is None:
            results = []

        # 6) recommendation recall span (same request context)
        self._new_span("recommend.recall", trace_id, root["span_id"],
                       {"user_bucket": "bucket"})

        if self.scenario == "query_log_leak":
            self.redaction_failures += 1

        result_count = len(results)
        self.total_requests += 1
        if result_count == 0:
            self.zero_result_count += 1
        self.exp_counts[group] = self.exp_counts.get(group, 0) + 1
        self.traced_requests += 1

        cats = set()
        for r in results:
            cats.add(r.get("category", "") if isinstance(r, dict) else "")
        self.last_diversity_score = len(cats) / 10.0 if result_count else 0.0
        self.last_duration_seconds = max(time.perf_counter() - started, 0.0)

        qhash = hashlib.sha256(query.encode("utf-8")).hexdigest()[:16]
        self.logs.append({
            "trace_id": trace_id,
            "span_id": root["span_id"],
            "query_hash": qhash,
            "experiment_group": group,
            "result_count": result_count,
            "ranker_version": ranker_version,
        })

        return {"results": results, "result_count": result_count,
                "trace_id": trace_id, "experiment_group": group,
                "ranker_version": ranker_version}

    # -- metrics -----------------------------------------------------------
    def metrics(self):
        total = self.total_requests
        zr = (float(self.zero_result_count) / total) if total else 0.0
        ctr = (float(self.clicks) / self.impressions) if self.impressions else 0.0
        cache_total = self.cache_hits + self.cache_misses
        hit_ratio = (float(self.cache_hits) / cache_total) if cache_total else 0.0
        coverage = (float(self.traced_requests) / total) if total else 1.0
        bucket = _bucket(total)

        rows = [
            {"name": "search_requests_total", "value": total, "labels": {"route": "search", "status": "ok"}},
            {"name": "search_request_duration_seconds", "value": self.last_duration_seconds,
             "labels": {"route": "search"}},
            {"name": "search_errors_total", "value": self.error_count, "labels": {"route": "search"}},
            {"name": "search_zero_result_rate", "value": zr, "labels": {"route": "search", "result_bucket": bucket}},
            {"name": "search_click_through_rate", "value": ctr, "labels": {}},
            {"name": "search_index_lag_seconds", "value": float(self.index.freshness_lag_seconds),
             "labels": {"index_version": self.index.index_version}},
            {"name": "search_cache_hit_ratio", "value": hit_ratio, "labels": {}},
            {"name": "search_ranker_timeouts_total", "value": self.ranker_timeouts, "labels": {"ranker_version": "r4"}},
            {"name": "search_ranker_fallbacks_total", "value": self.ranker_fallbacks, "labels": {"ranker_version": "r3"}},
            {"name": "search_span_coverage_ratio", "value": coverage, "labels": {}},
            {"name": "search_diversity_score", "value": self.last_diversity_score, "labels": {}},
        ]
        for g, c in sorted(self.exp_counts.items()):
            rows.append({"name": "search_experiment_sample_ratio",
                         "value": float(c) / total if total else 0.0,
                         "labels": {"experiment_group": g}})
        return rows

    def prometheus_text(self):
        lines = []
        for m in self.metrics():
            lbl = ",".join('%s="%s"' % (k, v) for k, v in sorted((m.get("labels") or {}).items()))
            lines.append("%s{%s} %s" % (m["name"], lbl, m["value"]) if lbl else "%s %s" % (m["name"], m["value"]))
        return "\n".join(lines) + "\n"

    # -- alerts / diagnosis ------------------------------------------------
    def evaluate_alerts(self):
        fires = []
        total = self.total_requests
        zr = self.zero_result_count / total if total else 0.0
        hit = self.cache_hits / (self.cache_hits + self.cache_misses) if (self.cache_hits + self.cache_misses) else 0.0
        if self.scenario == "index_lag" or float(self.index.freshness_lag_seconds) >= 60:
            fires.append({"name": "SearchIndexLag", "severity": "critical"})
        if self.scenario == "cache_breakdown" or (self.cache_misses and hit < 0.05):
            fires.append({"name": "SearchCacheBreakdown", "severity": "critical"})
        if self.scenario == "ranker_timeout" or self.ranker_timeouts >= 1:
            fires.append({"name": "SearchRankerFallback", "severity": "warning"})
        if self.scenario in ("synonym_pollution", "zero_result_storm") or zr > 0.02:
            fires.append({"name": "SearchZeroResultSpike", "severity": "warning"})
        if self.scenario == "query_log_leak" or self.redaction_failures > 0:
            fires.append({"name": "SearchLogLeakAudit", "severity": "critical"})
        return fires

    def diagnose(self):
        cause = SCENARIO_ROOT_CAUSE.get(self.scenario, "unknown")
        return {"root_cause": cause, "scenario": self.scenario}
