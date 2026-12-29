# searchobs-v0 搜索与推荐可观测性建设（Harbor task）

Task id: 17330 · category: observability · difficulty: expert · language: python

## Layout

- `instruction.md` — the only task statement.
- `task.toml` — Harbor config (schema 1.4): 4 vCPU, 8192 MB, no-network.
- `environment/seed_searchobs.py` — fixed-seed deterministic dataset generator
  (100000 products, 30000 queries, 500000 clicks, 4 ranker versions, 3 experiments).
- `app/searchobs/` — the baseline service with no observability.
- `instrument/searchobs_obs.py` — reference observability layer (solution core).
- `instrument/probe_searchobs.py` — synthetic probe.
- `deploy/` — Grafana dashboard, Prometheus alert rules, Alertmanager config, OTel Collector config.
- `runbooks/searchobs-runbook.md` — on-call runbook.
- `faults/`, `slo/`, `loadgen/` — fault scenarios, frozen SLO, load generator.
- `tests/` — grader and check scripts.
- `docs/`, `evidence/`, `trace/`, `scripts/`, `solution/`.

## Quick start

```bash
python3 environment/seed_searchobs.py --out /tmp/searchobs-data
bash tests/check_env.sh
bash tests/check_pack.sh
bash tests/test.sh
bash tests/mutation_searchobs.sh
python3 scripts/check_trace.py
python3 scripts/audit_searchobs.py
python3 scripts/check_sources.py
```

Expected outputs: `SEARCHOBS ENV OK`, `PACK OK`, `SCORE=47/47 100.00 REWARD=1.0`
(oracle), `SCORE=0/47 0.00 REWARD=0.0` (empty), `MUTATIONS OK`, `TRACE OK`,
`AUDIT OK`, `SOURCES OK`.
