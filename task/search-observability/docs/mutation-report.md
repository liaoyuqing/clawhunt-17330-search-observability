# AC3 Mutation Testing Report

- Task: searchobs-v0 search & recommendation observability (pid 17330)
- Method: single non-equivalent source mutation applied to a throw-away copy of the reference solution; full grader (47 checks = all observation checks + six fault scenarios) re-run for every mutant
- Mutants defined: 18
- Mutants killed: 18
- Mutation score: 100.0%
- Machine-readable log: evidence/ac3-mutation.jsonl

| ID | File | Mutation | Killed | Failed checks | Failed count |
| --- | --- | --- | --- | --- | --- |
| M01 | instrument/searchobs_obs.py | trace 缓存断链：cache.get span 挂空 parent（自成根） | yes | trace.single_root | 1 |
| M02 | instrument/searchobs_obs.py | 排序 span 无父：ranker.score parent_id 置空 | yes | trace.single_root | 1 |
| M03 | instrument/searchobs_obs.py | 查询/商品号进标签：search_requests_total 加 query_text/product_id 标签 | yes | metrics.label_allowlist, metrics.no_forbidden_values | 2 |
| M04 | instrument/searchobs_obs.py | 索引滞后不记：index_lag 场景 freshness_lag 不再置 900 | yes | metrics.index_lag | 1 |
| M05 | instrument/searchobs_obs.py | 缓存漏指标：search_cache_hit_ratio 恒 0 | yes | metrics.cache_hit | 1 |
| M06 | instrument/searchobs_obs.py | 零结果分母错：zero_result_rate 除以 2 倍总请求 | yes | metrics.zero_result_denominator | 1 |
| M07 | instrument/searchobs_obs.py | CTR 用曝光：click_through_rate 用曝光量当分子 | yes | metrics.ctr_math | 1 |
| M08 | instrument/searchobs_obs.py | 实验样本比错：sample_ratio 分母写死 100 | yes | metrics.experiment_ratio | 1 |
| M09 | instrument/searchobs_obs.py | 排序回退不计：ranker_fallbacks 不累加 | yes | metrics.ranker_timeout_fallback | 1 |
| M10 | instrument/searchobs_obs.py | 日志打查询/用户：log 加 query_text 与 user_id | yes | logs.no_raw_query_user | 1 |
| M11 | instrument/searchobs_obs.py | 索引版本不标：retrieval.search 的 index_version 变成 idx-0000 | yes | trace.index_version_attr | 1 |
| M12 | instrument/probe_searchobs.py | 探针恒成功：probe ok 永远为 True | yes | probe.detects_wrong_ranker | 1 |
| M13 | runbooks/searchobs-runbook.md | runbook 错：删掉 rollback index 关键词 | yes | runbook.rollback_index | 1 |
| M14 | instrument/searchobs_obs.py | traceparent 缺失：非根 span 不带 traceparent | yes | trace.traceparent | 1 |
| M15 | instrument/searchobs_obs.py | span 覆盖率恒 0：search_span_coverage_ratio 置 0 | yes | metrics.coverage | 1 |
| M16 | instrument/searchobs_obs.py | 多样性分置零：search_diversity_score 恒 0 | yes | metrics.diversity | 1 |
| M17 | instrument/searchobs_obs.py | 告警评估恒空：evaluate_alerts 直接 return [] | yes | scenario.index_lag, scenario.cache_breakdown, scenario.ranker_timeout | 6 |
| M18 | instrument/searchobs_obs.py | 诊断根因错：diagnose 永远 unknown | yes | scenario.index_lag, scenario.cache_breakdown, scenario.ranker_timeout | 6 |

## 等价变异（equivalents, not counted）

- E01 — 等价：改一句 docstring 文字（无行为变化） — 全部 47 项通过（exit 0），行为无变化，不计入非等价变异。
- E02 — 等价：改一段内部注释文字（无行为变化） — 全部 47 项通过（exit 0），行为无变化，不计入非等价变异。

Notes: all 18 non-equivalent mutants are killed by at least one assertion; the whole suite (all observation checks and all six fault scenarios) is re-run for each. Equivalents are documented separately and excluded from the score.
