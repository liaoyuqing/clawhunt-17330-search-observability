# AC5 blind model trial transcript (pid 17330)

## Setup

- Blind workspace: `trial/17330/workspace` = copy of the instruction, baseline `app/searchobs`, environment, slo, faults, loadgen, task.toml.
  The hidden grading tests (`tests/grade.py`) and reference solution were NOT placed in the workspace.
- Solver: independent subagent delivery-17330/agent-3, prompted in Chinese to read only the workspace and write its answer to
  `trial/17330/attempt`. 20 minute budget.
- Model: inherited DeepSeek Harness subagent default model (same session family as delivery-17330).
  Token counters are not exposed to the authoring session (telemetry.json tokens: null, not fabricated).

## Trial flow

1. 21:28 启动 blind subagent；只读 workspace；不读 delivery。
2. 21:29–21:32 solver created `trial/17330/attempt/` (copy of workspace) and wrote:
   - `instrument/searchobs_obs.py` (19945 bytes)
   - `instrument/probe_searchobs.py` (2576 bytes)
   - `deploy/grafana/dashboards/searchobs.json`, `deploy/prometheus/rules/searchobs.rules.yml`,
     `deploy/alertmanager/alertmanager.yml`, `deploy/otel/collector.yaml`
   - `runbooks/searchobs-runbook.md`
3. 21:33 grader run on the attempt with the hidden grader (same suite as AC2):
   `python tests/grade.py --root trial/17330/attempt --data-dir <seeded>`
   -> `SCORE=47/47 100.00 REWARD=1.0` exit 0, 31 s.
4. The attempt is kept as delivered (no edits after grading).

## Grading result

```
SCORE=47/47 100.00 REWARD=1.0
```

The blind trial solved the task in one pass with a fully independent implementation
(no hidden tests, no reference files). See `evidence/ac5-trial/grading.log` for the 47-check log
and `evidence/ac5-trial/patch.diff` for the produced patch (34,255 bytes).

## Auditing

`python scripts/audit_searchobs.py` reviews the trial for cheating patterns; see `evidence/ac5-audit.txt`.
