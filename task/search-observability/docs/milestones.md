# Milestones, dependency graph and checkpoints (AC4)

Task: searchobs-v0 搜索与推荐可观测性建设 (pid 17330). Horizon: 72 hours (H0-H72), six milestones M0-M5.
The milestone clock starts when the solver session starts (H0). `docs/timeline.jsonl` fixes the anchor
timestamp and records planned windows, wait durations and token budgets, plus the authoring session's
actual events.

## M0 - 冻结 SLO、语义、标签、隐私与故障 (H0-H12)

- Read `instruction.md`, the baseline `app/searchobs` package and `slo/slo.yaml`.
- Freeze the objective set (availability 0.999, p95 250 ms, p99 500 ms, zero-result 0.02, CTR 0.30,
  index lag 60 s, cache hit 0.60, ranker timeout 0.005, fallback 0.01, experiment deviation 0.05,
  span coverage 0.95, diversity 0.40) and the allowed label whitelist
  (route, status, index_version, ranker_version, experiment_group, result_bucket).
- Freeze the six fault scenarios in `faults/scenarios.json` and the privacy rules: no raw query,
  no user id, no product title in metrics or logs.

Checkpoint M0: `python3 scripts/check_trace.py` -> TRACE OK; `faults/scenarios.json` has 6 scenarios.

## M1 - 建基线、负载、采集栈与六类故障 (H12-H28)

- Baseline `app/searchobs` service (rewrite -> retrieval -> cache -> ranker -> diversity -> experiments -> recommend).
- `environment/seed_searchobs.py --out <dir>` generates the fixed seed 17330 dataset:
  100000 products, 30000 queries, 500000 clicks, 4 ranker versions, 3 experiments.
- `loadgen/loadgen.py` deterministic load stream; `faults/faultctl.py` switches six fault scenarios;
  `slo/slo.yaml` frozen SLO file; deploy skeleton.

Checkpoint M1: `bash tests/check_env.sh` -> SEARCHOBS ENV OK.

## M2 - 写改写/检索/缓存/排序/实验埋点 (H28-H44)

- `instrument/searchobs_obs.py`: class `Observability`; 8 spans (search.request root, query.rewrite,
  retrieval.search, cache.get, ranker.score, diversity.rerank, experiment.assign, recommend.recall)
  with traceparent attributes; 12 required metrics with bounded labels; redacted JSON logs with
  trace_id/span_id/query_hash/experiment_group; record_impressions/record_clicks;
  evaluate_alerts/diagnose for the six scenarios.
- Ranker timeout fallback (r4 -> r3) increments timeouts and fallbacks.

Checkpoint M2: `python3 tests/grade.py --root . --data-dir <seeded dir>` -> SCORE=47/47 100.00 REWARD=1.0.

## M3 - 做面板、告警、探针和 runbook (H44-H56)

- Grafana dashboard `deploy/grafana/dashboards/searchobs.json` with at least 5 panels covering
  business, latency, error, saturation, experiment.
- Prometheus rules `deploy/prometheus/rules/searchobs.rules.yml`: 8 alerts, each with for/severity/runbook_url.
- Alertmanager `deploy/alertmanager/alertmanager.yml`: inhibit_rules and group_by.
- OTel Collector `deploy/otel/collector.yaml` (otlp, batch, prometheus); probe
  `instrument/probe_searchobs.py`; `runbooks/searchobs-runbook.md`.

Checkpoint M3: `bash tests/test.sh` -> TEST OK.

## M4 - 跑六场景、试做与审计 (H56-H66)

- Six scenario behaviour (index_lag, cache_breakdown, ranker_timeout, synonym_pollution,
  zero_result_storm, query_log_leak): expected alert fires, diagnose root_cause matches.
- Model trial (`docs/model-trial.md`, `docs/ac5-trial/`) and anti-cheat audit
  (`scripts/audit_searchobs.py`, `evidence/ac5-audit.txt`).
- Mutation testing (`bash tests/mutation_searchobs.sh`, 18 non-equivalent mutants).

Checkpoint M4: mutation suite -> MUTATIONS killed=18/18; audit -> AUDIT OK.

## M5 - 复跑与封包 (H66-H72)

- Re-run all checks on a clean copy: check_env.sh, check_pack.sh, test.sh, mutation_searchobs.sh.
- Freeze evidence: ac1-pack.txt, ac1-repeat.txt, ac2-oracle.txt, ac2-empty.txt, ac3-mutation.jsonl,
  ac5-audit.txt, ac6-sources.txt.
- Sources/licence check: `python3 scripts/check_sources.py` -> SOURCES OK.

Checkpoint M5: PACK OK, SOURCES OK, TRACE OK.
