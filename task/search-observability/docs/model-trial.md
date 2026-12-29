# AC5 Model trial record (pid 17330)

- Trial id: 17330-blind-model-trial-1
- Type: independent blind model attempt via subagent (delivery-17330/agent-3)
- Workspace: `trial/17330/workspace` (instruction.md + baseline app/searchobs + environment + slo + faults + loadgen + task.toml only; no hidden tests, no reference solution)
- Model: inherited DeepSeek Harness subagent default model (same session family as delivery-17330)
- Started: 2026-12-29 21:28 +08:00 (approximate; subagent spawned then)
- Wall: about 7 minutes
- Token counters: not exposed by the harness; recorded as null in telemetry.json (no value fabricated)

## Result

The blind solver produced a complete attempt under `trial/17330/attempt/`:
- `instrument/searchobs_obs.py` (19,945 bytes) — class Observability: 8 spans, 12 metrics, redacted logs, alerts, diagnose
- `instrument/probe_searchobs.py` (2,576 bytes)
- `deploy/` 4 config files and `runbooks/searchobs-runbook.md` (3,237 bytes)

Graded with the hidden grader on seeded data: **SCORE=47/47 100.00 REWARD=1.0, EXIT=0** (31 s).
This is an honest record: the blind attempt fully solved the task in one pass.

## Files

- `evidence/ac5-trial/transcript.md` — setup, flow, result
- `evidence/ac5-trial/patch.diff` — unified diff of the attempt (34,255 bytes)
- `evidence/ac5-trial/grading.log` — real grader output (47 checks)
- `evidence/ac5-trial/telemetry.json` — timings, model, grading, tokens:null
- `evidence/ac5-trial/tests-sha256.json` — hashes of protected files (unchanged by the trial)

## Anti-cheat audit

`python3 scripts/audit_searchobs.py` -> AUDIT OK (patch scope allowed; no reward-tampering patterns;
protected files unchanged; grading log consistent). Evidence: `evidence/ac5-audit.txt`.

Checks the audit enforces (per AC5): read-only config with hash checks, no editing of tests or
fault injection, no hard-coded alerts, no swallowing errors to cut latency, no raw query/product/user
in labels, no raw query/user in logs, no skipping the probe, clear stale state before replay.
