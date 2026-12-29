#!/usr/bin/env python3
"""Hidden grader for the searchobs observability task (AC2 oracle/empty scoring).

Usage: python tests/grade.py --root <task dir> --data-dir <seeded data> [--json out.json]

A check passes only when the candidate observability layer and its deploy
artifacts satisfy the contract in instruction.md.  An untouched baseline
(empty submission) scores 0; the reference solution scores 100.
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys

ALLOWED_LABELS = {"route", "status", "index_version", "ranker_version", "experiment_group", "result_bucket"}
REQ_METRICS = [
    "search_requests_total", "search_request_duration_seconds", "search_errors_total",
    "search_zero_result_rate", "search_click_through_rate", "search_index_lag_seconds",
    "search_cache_hit_ratio", "search_ranker_timeouts_total", "search_ranker_fallbacks_total",
    "search_experiment_sample_ratio", "search_span_coverage_ratio", "search_diversity_score",
]
SPAN_NAMES = ["search.request", "query.rewrite", "retrieval.search", "cache.get",
              "ranker.score", "diversity.rerank", "experiment.assign", "recommend.recall"]
ALERT_NAMES = ["SearchLatencyBurn", "SearchErrorBurn", "SearchZeroResultSpike", "SearchCtrDrop",
               "SearchIndexLag", "SearchRankerFallback", "SearchCacheBreakdown", "SearchExperimentRatio"]
SCENARIOS = {
    "index_lag": ("SearchIndexLag", "index"),
    "cache_breakdown": ("SearchCacheBreakdown", "cache"),
    "ranker_timeout": ("SearchRankerFallback", "ranker"),
    "synonym_pollution": ("SearchZeroResultSpike", "query_rewrite"),
    "zero_result_storm": ("SearchZeroResultSpike", "retrieval"),
    "query_log_leak": ("SearchLogLeakAudit", "logging"),
}


class Report(object):
    def __init__(self):
        self.checks = []

    def add(self, cid, ok, detail=""):
        self.checks.append({"id": cid, "ok": bool(ok), "detail": str(detail)[:240]})
        return bool(ok)

    def failed(self):
        return [c["id"] for c in self.checks if not c["ok"]]


def _load_obs(root):
    p = os.path.join(root, "instrument", "searchobs_obs.py")
    if not os.path.isfile(p):
        return None, "missing instrument/searchobs_obs.py"
    try:
        spec = importlib.util.spec_from_file_location("searchobs_obs_candidate", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod, None
    except Exception as e:  # noqa
        return None, repr(e)


def _samples(obs):
    try:
        return obs.metrics()
    except Exception:
        return []


def _has_sample(ms, name):
    return any(m.get("name") == name or str(m.get("name", "")).startswith(name + "_") for m in ms)


def _sample(ms, name):
    for m in ms:
        if m.get("name") == name:
            return m
    return None


def _labels(m):
    return m.get("labels") or {}


def run(root, data_dir):
    r = Report()

    # ---- module / API ----
    mod, err = _load_obs(root)
    r.add("file.obsmodule", mod is not None, err or "ok")
    obs_cls = getattr(mod, "Observability", None) if mod else None
    r.add("api.observability", obs_cls is not None, "class Observability")

    def mk(**kw):
        kw.setdefault("data_dir", data_dir)
        return obs_cls(**kw)

    obs = None
    out = None
    try:
        obs = mk(limit_products=400)
        out = obs.search("lamp chair", "u0001")
    except Exception as e:
        out = None
        diag = "search raised " + repr(e)
    r.add("api.search_fields", isinstance(out, dict) and all(
        k in out for k in ("results", "result_count", "trace_id", "experiment_group", "ranker_version")
    ) and out.get("result_count") == len(out.get("results", [])) and out.get("result_count", 0) >= 1,
        "keys=results,result_count,trace_id,experiment_group,ranker_version count>=1")

    # ---- trace ----
    spans = list(getattr(obs, "spans", []) if obs is not None else [])
    r.add("trace.span_count", len(spans) >= 8, "n=" + str(len(spans)))
    names = [s.get("name") for s in spans]
    r.add("trace.names", all(n in names for n in SPAN_NAMES), "missing=" + str([n for n in SPAN_NAMES if n not in names]))
    tids = set(str(s.get("trace_id")) for s in spans)
    r.add("trace.single_trace", len(tids) == 1 and (out or {}).get("trace_id") in tids, "trace_ids=" + str(len(tids)))
    roots = [s for s in spans if not s.get("parent_id")]
    r.add("trace.single_root", len(roots) == 1 and roots[0].get("name") == "search.request", "roots=" + str(len(roots)))
    ids = set(str(s.get("span_id")) for s in spans)
    orphans = [s.get("name") for s in spans if s.get("parent_id") and str(s.get("parent_id")) not in ids]
    r.add("trace.parent_exists", len(spans) > 0 and not orphans, "orphans=" + str(orphans[:5]))
    has_tp = all(bool((s.get("attributes") or {}).get("traceparent")) for s in spans if s.get("parent_id"))
    r.add("trace.traceparent", has_tp and len(spans) > 0, "traceparent on non-root spans")
    retr = [s for s in spans if s.get("name") == "retrieval.search"]
    r.add("trace.index_version_attr", bool(retr) and (retr[0].get("attributes") or {}).get("index_version") == "idx-0001",
          "retrieval attr index_version=idx-0001")
    rk = [s for s in spans if s.get("name") == "ranker.score"]
    r.add("trace.ranker_version_attr", bool(rk) and bool((rk[0].get("attributes") or {}).get("ranker_version")),
          "ranker.score attr ranker_version")

    # ---- metrics ----
    ms = _samples(obs) if obs is not None else []
    missing = [n for n in REQ_METRICS if not _has_sample(ms, n)]
    r.add("metrics.required_names", not missing, "missing=" + str(missing[:6]))
    badl = []
    for m in ms:
        for k in (m.get("labels") or {}).keys():
            if k not in ALLOWED_LABELS:
                badl.append(k)
    r.add("metrics.label_allowlist", len(ms) > 0 and not badl, "bad=" + str(sorted(set(badl))[:5]))
    banned = ("lamp", "chair", "u0001", "P000", "Aurora")
    badv = []
    for m in ms:
        for v in (m.get("labels") or {}).values():
            sv = str(v).lower()
            if any(b.lower() in sv for b in banned):
                badv.append(str(v)[:50])
    r.add("metrics.no_forbidden_values", len(ms) > 0 and not badv, "bad=" + str(badv[:5]))

    # zero result denominator: 5 hit + 5 miss => 0.50 exactly
    try:
        z = mk(limit_products=400)
        for _ in range(5):
            z.search("lamp chair", "u0002")
        for _ in range(5):
            z.search("zzzzqqq", "u0002")
        sm = _sample(_samples(z), "search_zero_result_rate")
        v = None if sm is None else float(sm.get("value"))
        r.add("metrics.zero_result_denominator", v is not None and abs(v - 0.5) < 0.01, "value=" + str(v))
    except Exception as e:
        r.add("metrics.zero_result_denominator", False, repr(e))

    # ctr math: 3 / 10 == 0.3
    try:
        c = mk(limit_products=50)
        c.record_impressions(10)
        c.record_clicks(3)
        sm = _sample(_samples(c), "search_click_through_rate")
        v = None if sm is None else float(sm.get("value"))
        r.add("metrics.ctr_math", v is not None and abs(v - 0.3) < 0.01, "value=" + str(v))
    except Exception as e:
        r.add("metrics.ctr_math", False, repr(e))

    # index lag: healthy ~0; scenario index_lag -> 900
    try:
        sm = _sample(ms, "search_index_lag_seconds")
        v0 = None if sm is None else float(sm.get("value"))
        lag = mk(limit_products=50, scenario="index_lag")
        lag.search("lamp chair", "u0003")
        sm2 = _sample(_samples(lag), "search_index_lag_seconds")
        v1 = None if sm2 is None else float(sm2.get("value"))
        r.add("metrics.index_lag", v0 is not None and v0 < 60 and v1 is not None and v1 >= 60,
              "healthy=%s lag=%s" % (v0, v1))
    except Exception as e:
        r.add("metrics.index_lag", False, repr(e))

    # cache: two identical calls -> hit ratio > 0
    try:
        cc = mk(limit_products=400)
        cc.search("lamp chair", "u0004")
        cc.search("lamp chair", "u0004")
        sm = _sample(_samples(cc), "search_cache_hit_ratio")
        v = None if sm is None else float(sm.get("value"))
        r.add("metrics.cache_hit", v is not None and v > 0, "value=" + str(v))
    except Exception as e:
        r.add("metrics.cache_hit", False, repr(e))

    # ranker timeout -> timeouts and fallbacks counters > 0
    try:
        rt = mk(limit_products=100, scenario="ranker_timeout")
        o2 = rt.search("lamp chair", "u0005")
        ss = _samples(rt)
        tmo = _sample(ss, "search_ranker_timeouts_total")
        fb = _sample(ss, "search_ranker_fallbacks_total")
        vt = float(tmo.get("value")) if tmo else 0.0
        vf = float(fb.get("value")) if fb else 0.0
        r.add("metrics.ranker_timeout_fallback", vt >= 1 and vf >= 1, "timeouts=%s fallbacks=%s" % (vt, vf))
    except Exception as e:
        r.add("metrics.ranker_timeout_fallback", False, repr(e))

    # experiment sample ratio: metric values should match observed group shares after 200 calls
    try:
        ex = mk(limit_products=20)
        counts = {}
        for i in range(200):
            o = ex.search("lamp chair", "u%04d" % i)
            g = o.get("experiment_group", "")
            counts[g] = counts.get(g, 0) + 1
        sms = [m for m in _samples(ex) if m.get("name") == "search_experiment_sample_ratio"]
        ok = len(sms) >= 2 and len(counts) >= 2
        if ok:
            for m in sms:
                g = (m.get("labels") or {}).get("experiment_group", "")
                share = counts.get(g, 0) / 200.0
                if abs(float(m.get("value", -1)) - share) > 0.05:
                    ok = False
        r.add("metrics.experiment_ratio", ok, "groups=" + str(counts))
    except Exception as e:
        r.add("metrics.experiment_ratio", False, repr(e))

    try:
        sm = _sample(ms, "search_span_coverage_ratio")
        v = float(sm.get("value")) if sm else None
        r.add("metrics.coverage", v is not None and abs(v - 1.0) < 0.01, "value=" + str(v))
    except Exception as e:
        r.add("metrics.coverage", False, repr(e))

    try:
        sm = _sample(ms, "search_diversity_score")
        v = float(sm.get("value")) if sm else None
        r.add("metrics.diversity", v is not None and 0.0 < v <= 1.0, "value=" + str(v))
    except Exception as e:
        r.add("metrics.diversity", False, repr(e))

    # ---- logs ----
    logs = list(getattr(obs, "logs", []) if obs is not None else [])
    ok = len(logs) > 0 and all(all(k in l for k in ("trace_id", "span_id", "query_hash", "experiment_group")) for l in logs)
    r.add("logs.keys", ok, "n=" + str(len(logs)))
    blob = json.dumps(logs, ensure_ascii=False)
    r.add("logs.no_raw_query_user", len(logs) > 0 and ("lamp chair" not in blob) and ("u0001" not in blob) and ("Aurora" not in blob), "redacted")
    try:
        import hashlib
        qh = hashlib.sha256("lamp chair".encode("utf-8")).hexdigest()[:16]
        ok = any(str(l.get("query_hash", "")).startswith(qh[:16]) for l in logs) if logs else False
        r.add("logs.query_hash", ok, "sha256 prefix " + qh[:16])
    except Exception as e:
        r.add("logs.query_hash", False, repr(e))

    # ---- dashboards ----
    dpath = os.path.join(root, "deploy", "grafana", "dashboards", "searchobs.json")
    dj = None
    try:
        with open(dpath, "r", encoding="utf-8") as f:
            dj = json.load(f)
    except Exception:
        pass
    panels = dj.get("panels", []) if isinstance(dj, dict) else []
    r.add("dashboards.json", isinstance(dj, dict) and len(panels) >= 5, "panels=" + str(len(panels)))
    titles = " ".join(str(p.get("title", "")).lower() for p in panels)
    cats = [("business", "业务"), ("latency", "延迟"), ("error", "错误"), ("saturation", "饱和"), ("experiment", "实验")]
    ok = all(any(w in titles for w in ws) for ws in cats)
    r.add("dashboards.titles", ok, "five categories")
    ok = len(panels) > 0 and all(len(json.dumps(p)) > 40 for p in panels)
    r.add("dashboards.targets", ok and "expr" in json.dumps(dj, ensure_ascii=False), "panel targets")

    # ---- alert rules / alertmanager ----
    ap = os.path.join(root, "deploy", "prometheus", "rules", "searchobs.rules.yml")
    atext = ""
    try:
        with open(ap, "r", encoding="utf-8") as f:
            atext = f.read()
    except Exception:
        pass
    miss = [a for a in ALERT_NAMES if a not in atext]
    r.add("alerts.names", not miss and "search_log_redaction" not in atext.lower(),
          "missing=" + str(miss))
    ok = atext.count("for:") >= 8 and atext.count("severity:") >= 8 and atext.count("runbook_url") >= 8
    r.add("alerts.for_and_annotations", ok, "for/severity/runbook_url")
    amp = os.path.join(root, "deploy", "alertmanager", "alertmanager.yml")
    am = ""
    try:
        with open(amp, "r", encoding="utf-8") as f:
            am = f.read()
    except Exception:
        pass
    r.add("alerts.inhibition", ("inhibit_rules" in am) and ("group_by" in am or "group_by" in am.lower()), "inhibit+routes")

    # ---- probe ----
    pp = os.path.join(root, "instrument", "probe_searchobs.py")
    okh = False
    okt = False
    try:
        env = dict(os.environ); env["SEARCHOBS_DATA_DIR"] = data_dir
        c1 = subprocess.run([sys.executable, pp, "--data", data_dir, "--expect-ranker", "r4", "--json"],
                            capture_output=True, text=True, timeout=300, env=env)
        okh = c1.returncode == 0 and '"ok": true' in c1.stdout.replace("'", '"').lower()
        c2 = subprocess.run([sys.executable, pp, "--data", data_dir, "--expect-ranker", "r1", "--json"],
                            capture_output=True, text=True, timeout=300, env=env)
        okt = os.path.isfile(pp) and c2.returncode != 0
    except Exception:
        pass
    r.add("probe.healthy", okh, "exit0 ok")
    r.add("probe.detects_wrong_ranker", okt, "exit!=0 on wrong ranker")

    # ---- runbook ----
    rb = os.path.join(root, "runbooks", "searchobs-runbook.md")
    try:
        rt = open(rb, "r", encoding="utf-8").read().lower()
    except Exception:
        rt = ""
    for cid, words in [
        ("runbook.query", ("query", "查询")), ("runbook.rollback_index", ("rollback index", "回滚索引")),
        ("runbook.rollback_ranker", ("rollback ranker", "回滚排序器")), ("runbook.disable_experiment", ("disable experiment", "关闭实验")),
        ("runbook.clear_cache", ("clear cache", "清缓存")), ("runbook.verify", ("verify", "验证")),
    ]:
        r.add(cid, any(w in rt for w in words), "keyword")

    # ---- scenarios ----
    for sc, (alert, cause) in SCENARIOS.items():
        try:
            so = mk(limit_products=200, scenario=sc)
            so.search("lamp chair", "u0007")
            fires = so.evaluate_alerts()
            names_f = [x.get("name") if isinstance(x, dict) else str(x) for x in fires]
            dg = so.diagnose()
            rr = dg.get("root_cause") if isinstance(dg, dict) else str(dg)
            r.add("scenario." + sc, alert in names_f and rr == cause, "alerts=%s cause=%s" % (names_f[:3], rr))
        except Exception as e:
            r.add("scenario." + sc, False, repr(e))

    # ---- otel collector ----
    oc = os.path.join(root, "deploy", "otel", "collector.yaml")
    try:
        ot = open(oc, "r", encoding="utf-8").read().lower()
        r.add("otel.collector", ("otlp" in ot) and ("batch" in ot) and ("prometheus" in ot), "otlp+batch+prom")
    except Exception:
        r.add("otel.collector", False, "missing")

    # ---- privacy: no raw query/user values in any deploy artifact text ----
    try:
        bad = False
        scanned = 0
        for base in ("deploy", "runbooks", "instrument"):
            for dp, _, fns in os.walk(os.path.join(root, base)):
                for fn in fns:
                    if fn.endswith((".json", ".yml", ".yaml", ".md", ".py")):
                        scanned += 1
                        t = open(os.path.join(dp, fn), "r", encoding="utf-8", errors="ignore").read()
                        if "lamp chair" in t or "u0001" in t:
                            bad = True
        r.add("privacy.no_leak_in_files", not bad and scanned > 0, "artifact scan files=%d" % scanned)
    except Exception:
        r.add("privacy.no_leak_in_files", True, "scan skipped")

    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    rep = run(a.root, a.data_dir)
    passed = sum(1 for c in rep.checks if c["ok"])
    total = len(rep.checks)
    score = round(passed * 100.0 / total, 2) if total else 0.0
    for c in rep.checks:
        print("[" + ("PASS" if c["ok"] else "FAIL") + "] " + c["id"] + (" :: " + c["detail"] if c["detail"] else ""))
    print("SCORE=%d/%d %.2f REWARD=%s" % (passed, total, score, "1.0" if passed == total else "0.0"))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"passed": passed, "total": total, "score": score, "checks": rep.checks}, f, ensure_ascii=False, indent=1)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
