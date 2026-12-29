# Reference solution

The reference solution is the observability layer already present in this task tree:

- `instrument/searchobs_obs.py` — core: class `Observability` with 8 spans, 12 metrics,
  redacted JSON logs, `record_impressions`/`record_clicks`, `evaluate_alerts`/`diagnose`.
- `instrument/probe_searchobs.py` — synthetic probe (--expect-ranker r4 -> ok, r1 -> non-zero).
- `deploy/` — Grafana dashboard, Prometheus rules, Alertmanager config, OTel Collector config.
- `runbooks/searchobs-runbook.md` — on-call runbook.

`solution/solve.sh` copies these files over a candidate root (for an empty submission that only has
app/ + task.toml). Run the grader afterwards:
`python tests/grade.py --root <candidate> --data-dir <seeded>` -> SCORE=47/47 100.00 REWARD=1.0.
