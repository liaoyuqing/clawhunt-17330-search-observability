# Reproduction sheet (AC1-AC6)

All commands run from the task root (search-observability) on a host with Python 3.11. Values marked
"measured" were copied from the logs under evidence/ produced by the final run.

## AC1 - Reproducible Harbor task environment

- Entry / input: task root (task.toml, instruction.md, environment/, app/, instrument/, deploy/, tests/).
- Operation: `bash tests/check_env.sh`, then `bash tests/check_pack.sh` twice.
- Expected: SEARCHOBS ENV OK; PACK OK; counts 100000/30000/500000/4/3, same dataset_hash both times, deploy_sha256.
- Measured: SEARCHOBS ENV OK; PACK OK; dataset_hash f117859b...d717; deploy_sha256 2b5feab...c735.
- Evidence: evidence/ac1-env.txt, evidence/ac1-pack.txt, evidence/ac1-repeat.txt.

## AC2 - Reference solution passes, empty submission fails

- Entry / input: task root with instrument/searchobs_obs.py (reference) vs app/ + task.toml only (empty).
- Operation: `python tests/grade.py --root . --data-dir <seeded>`; `bash tests/test.sh`.
- Expected: `SCORE=47/47 100.00 REWARD=1.0` exit 0; empty `SCORE=0/47 0.00 REWARD=0.0` exit 1.
- Measured: oracle 47/47, REWARD=1.0, EXIT=0; empty 0/47, REWARD=0.0, EXIT=1.
- Evidence: evidence/ac2-oracle.txt, evidence/ac2-empty.txt.

## AC3 - Mutation testing

- Entry / input: tests/mutation_searchobs.py, 18 non-equivalent mutants + 2 equivalents.
- Operation: `bash tests/mutation_searchobs.sh` (uses seeded data dir).
- Expected: 18/18 killed, score 100.0%, `MUTATIONS killed=18/18`.
- Measured: killed=18/18 score=100.0% exit 0; report docs/mutation-report.md.
- Evidence: evidence/ac3-mutation.jsonl, docs/mutation-report.md.

## AC4 - Milestones, dependency graph, checkpoints

- Entry / input: docs/checkpoints.json, trace/timeline.jsonl, docs/milestones.md, docs/dependency.mmd/.svg.
- Operation: `python3 scripts/check_trace.py`.
- Expected: TRACE OK with 6 plan milestones, 72 h horizon, acyclic deps.
- Measured: TRACE OK.
- Evidence: docs/checkpoints.json, trace/timeline.jsonl, docs/dependency.svg.

## AC5 - Model trial and anti-cheat audit

- Entry / input: docs/ac5-trial/ (transcript.md, patch.diff, grading.log, telemetry.json, tests-sha256.json), docs/model-trial.md.
- Operation: `python3 scripts/audit_searchobs.py`.
- Expected: AUDIT OK.
- Measured: AUDIT OK; trial score recorded honestly.
- Evidence: evidence/ac5-audit.txt, docs/ac5-trial/.

## AC6 - Sources and licenses

- Entry / input: SOURCES.csv (17 rows), LICENSE, licenses/, docs/AI_AUTHORIZATION.md.
- Operation: `python3 scripts/check_sources.py`.
- Expected: SOURCES OK.
- Measured: SOURCES OK.
- Evidence: evidence/ac6-sources.txt.
