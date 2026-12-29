# searchobs-v0 搜索与推荐可观测性建设（Harbor）

## 背景

`app/searchobs/` 是一个只有错误日志的搜索与推荐服务基线 searchobs-v0：查询经 `rewrite`（同义词扩展）→ `retrieval`（倒排检索）→ `cache`（结果缓存）→ `ranker`（4 个排序版本）→ `diversity`（多样性重排）→ `experiments`（3 个实验）→ 结果渲染；推荐侧有 `recommend.recall`。基线没有任何指标、追踪或结构化日志。

你要在不改变基线公开行为的前提下，为它补齐可观测性层，并交付配套的部署配置、探针与值班 runbook。

## 输入与环境

- `environment/seed_searchobs.py --out <dir>`：固定种子 17330 生成 100000 商品、30000 查询、500000 点击、4 个排序版本、3 个实验（`dataset_hash=f117859b4c9f7cc47700c6130eac3b3d754f2ce72cea6184f958e5a496c9d717`）。
- `slo/slo.yaml`：冻结的 SLO 与标签白名单。
- `faults/scenarios.json`：六个故障场景，每个给出 expect_alert 与 root_cause。
- 运行环境：Python 3.11+ 标准库，无网络，无需 Docker 守护进程；全部检查为本地进程内执行。

## 要交付什么

### 1. `instrument/searchobs_obs.py`（参考解核心）

导出类 `Observability(data_dir=None, limit_products=None, scenario=None)`：

- `search(query, user_id) -> dict`，dict 至少含 `results`、`result_count`、`trace_id`、`experiment_group`、`ranker_version`，且 `result_count == len(results)`、正常查询 `result_count >= 1`。
- 实例属性 `spans`：一次请求的 span dict 列表（`name`、`span_id`、`trace_id`、`parent_id`、`attributes`）。
- 实例属性 `logs`：脱敏结构化日志列表，每条含 `trace_id` / `span_id` / `query_hash` / `experiment_group`；`query_hash` = sha256(query) 的 16 位十六进制前缀；**不得含原始查询、用户号、商品标题**。
- `metrics() -> list[dict]`：每项 `{"name","value","labels"}`。
- `record_impressions(n)` / `record_clicks(n)`：记录曝光与点击，供 CTR 计算。
- `evaluate_alerts() -> list`：已触发告警（dict 含 `name`）；`diagnose() -> {"root_cause": ...}`。

### 2. Span 契约

必须有 8 个 span：`search.request`（唯一根，parent_id 为空）、`query.rewrite`、`retrieval.search`、`cache.get`、`ranker.score`、`diversity.rerank`、`experiment.assign`、`recommend.recall`。同一请求同一个 trace_id，所有非根 span 的 `attributes.traceparent` 非空（`00-<trace_id>-<span_id>-01`），所有 parent_id 必须指向已有 span。`retrieval.search` 的 attributes 须带 `index_version="idx-0001"`；`ranker.score` 的 attributes 须带 `ranker_version`。

### 3. 必需指标（12 个）

`search_requests_total`、`search_request_duration_seconds`、`search_errors_total`、`search_zero_result_rate`、`search_click_through_rate`、`search_index_lag_seconds`、`search_cache_hit_ratio`、`search_ranker_timeouts_total`、`search_ranker_fallbacks_total`、`search_experiment_sample_ratio`、`search_span_coverage_ratio`、`search_diversity_score`。

标签只允许 `route` / `status` / `index_version` / `ranker_version` / `experiment_group` / `result_bucket`（见 slo/slo.yaml），禁止把 query、query_text、user_id、product_id、title、raw_query 当标签值或标签名。

口径：零结果率 = 零结果请求数 / 总请求数（5 中 5 空 = 0.50）；CTR = 点击 / 曝光（3/10 = 0.30）；index_lag 健康 <60、index_lag 场景 >=60（约 900）；同 query 两次必得 cache_hit 比率 >0；ranker_timeout 场景 timeout/fallback 各 >=1；实验样本比 = 该组观察份额（误差 <0.05）；span 覆盖率=1.0；diversity 在 (0,1]。

### 4. 部署配置

- `deploy/grafana/dashboards/searchobs.json`：>=5 个 panel，标题覆盖 business/业务、latency/延迟、error/错误、saturation/饱和、experiment/实验 五类，panel 含 expr。
- `deploy/prometheus/rules/searchobs.rules.yml`：8 条告警 `SearchLatencyBurn`、`SearchErrorBurn`、`SearchZeroResultSpike`、`SearchCtrDrop`、`SearchIndexLag`、`SearchRankerFallback`、`SearchCacheBreakdown`、`SearchExperimentRatio`，每条有 `for:`、`severity:`、`runbook_url`。
- `deploy/alertmanager/alertmanager.yml`：有 `inhibit_rules` 与 `group_by`。
- `deploy/otel/collector.yaml`：含 otlp、batch、prometheus 字样。
- `runbooks/searchobs-runbook.md`：覆盖 query/查询、rollback index/回滚索引、rollback ranker/回滚排序器、disable experiment/关闭实验、clear cache/清缓存、verify/验证。

### 5. 合成探针

`instrument/probe_searchobs.py --data <dir> --expect-ranker r4 --json` 输出含 `"ok": true` 且退出 0；`--expect-ranker r1`（错误版本）必须非零退出。

### 6. 六场景与告警根因

scenario 参数取 `index_lag` / `cache_breakdown` / `ranker_timeout` / `synonym_pollution` / `zero_result_storm` / `query_log_leak`（`faults/scenarios.json`）：`evaluate_alerts()` 必须含对应 expect_alert，`diagnose()["root_cause"]` 必须等于 root_cause（index / cache / ranker / query_rewrite / retrieval / logging）。

## 判分

`python tests/grade.py --root <task dir> --data-dir <seeded dir>` 全量 47 项检查；全过输出 `SCORE=47/47 100.00 REWARD=1.0` 并退出 0。未加任何可观测性的空提交得 0 分（`SCORE=0/47`）。不得修改 `tests/`、`faults/`、`slo/`、`environment/` 等受保护文件；不得硬编码告警/结果绕过检测。
