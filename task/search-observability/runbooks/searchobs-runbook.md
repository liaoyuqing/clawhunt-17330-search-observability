# searchobs-v0 值班 runbook

本 runbook 覆盖 searchobs 搜索与推荐服务的告警处置与验证步骤。

## 关键词速查
- 查询（query）：先看搜索查询链路、查询改写与实验分组。
- 回滚索引（rollback index）：索引滞后时回滚到上一个索引版本。
- 回滚排序器（rollback ranker）：排序器超时或回退时回滚排序器版本。
- 关闭实验（disable experiment）：实验样本比失衡时关闭实验。
- 清缓存（clear cache）：缓存击穿时清缓存并观察命中率。
- 验证（verify）：每一步之后都要 verify。

## 分节
### latency
1. 看 search_request_duration_seconds 的 p95/p99。
2. 若来自排序器，回滚排序器；若来自索引，回滚索引。

### errors
1. 看 search_errors_total 与错误率；2. 看 route/status 标签定位；3. 按需回滚。

### zero-result
1. 看 search_zero_result_rate；2. 检查 query 改写与检索；3. 回滚索引或关闭实验后 verify。

### ctr
1. 看 search_click_through_rate；2. 对比实验分组；3. 关闭实验（disable experiment）。

### index
1. 看 search_index_lag_seconds；2. 立即回滚索引（rollback index）；3. verify 索引版本。

### ranker
1. 看 search_ranker_timeouts_total / search_ranker_fallbacks_total；2. 回滚排序器（rollback ranker）；3. verify。

### cache
1. 看 search_cache_hit_ratio；2. 清缓存（clear cache）；3. 确认缓存容量与失效策略后 verify。

### experiment
1. 看 search_experiment_sample_ratio；2. 关闭实验（disable experiment）；3. verify 样本比回落。

### logging
1. 看 search_log_leak_events_total；2. 检查日志脱敏；3. verify 无原始查询与用户标识。
