# 图谱质量与交付检查清单

> 每次建图、增量刷新或 PR 门禁前逐项核对；确定性错误由
> `scripts/graph_manifest_gate.py --strict` 拦截，其余项需人工判断。

## 确定性门禁（阻断）

- [ ] `meta.node_count` 与 `meta.edge_count` 等于实际数组长度
- [ ] 所有节点 `id` 唯一，含 `kind` 与 `path`
- [ ] 所有边 `from` / `to` 指向真实节点（无 `dangling_edge`）
- [ ] 所有边 `explanation` ≥8 字符且自包含（无 `unexplained_edge`）
- [ ] 所有边 `evidence` 符合 `path:line` 或 `path:start-end` 格式
- [ ] 无重复 `(from, to, kind)` 边
- [ ] 边 `kind` 与 `confidence` 在允许集合内

## 可信度与盲区（人工）

- [ ] 低置信度边单独计数，占比 >20% 时已说明原因
- [ ] 反射、动态 import、消息队列消费者、运行时特性开关已声明为盲区
- [ ] 无把文本相似度当作 `calls` / `inherits` 边
- [ ] 配置层只含键名不含值；清单不含凭证或客户数据
- [ ] 孤儿节点已分类：合法入口 / 独立配置 / 解析漏边

## 增量与新鲜度

- [ ] 变更文件集由源文件 `sha256` 比对得出
- [ ] 删除文件对应的幽灵节点与悬空边已清理
- [ ] `meta.generated_at` 与 `parser` 已更新
- [ ] 命中全量重建触发条件（parser/本体/多根变更）时已执行全量重建而非增量拼补

## 上下文选点

- [ ] `context_budget_gate.py --strict` RC=0，`required_missing=0`
- [ ] 输出同时包含入选清单与被裁清单（无静默丢弃）
- [ ] 记录了收缩比与事后漏看文件数，用于后续校准

## 落地复盘

- [ ] 每轮只调整一条抽取规则，重跑门禁前后可比
- [ ] 与 `productivity-master` / `docs-writer` / `llm-wiki-expert` 的边界未混淆
