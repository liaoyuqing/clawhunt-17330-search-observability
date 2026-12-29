# clawhunt-17330 — searchobs-v0 搜索与推荐可观测性建设

Harbor task package for order 17330. The task tree lives at
`task/search-observability/` — start from its `README.md` and `instruction.md`.

- `task/search-observability/task.toml` — Harbor config (schema 1.4)
- `task/search-observability/instruction.md` — task statement
- `task/search-observability/environment/` — seed generator + Dockerfile
- `task/search-observability/app/searchobs/` — baseline service (no observability)
- `task/search-observability/instrument/searchobs_obs.py` — reference observability layer
- `task/search-observability/tests/` — grader (`grade.py`, 47 checks) and check scripts
- `task/search-observability/docs/`, `evidence/`, `trace/`, `scripts/` — evidence and records

Quick start: `cd task/search-observability && bash tests/check_env.sh && bash tests/check_pack.sh && bash tests/test.sh`
