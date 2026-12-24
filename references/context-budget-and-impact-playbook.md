# 上下文预算与影响面分析 Playbook

> 面向「取多少、取哪些」的查询决策：把代码图谱变成可复算的上下文选择器，
> 而不是另一个「把所有相关内容都贴进来」的检索器。

## 1. 为什么需要图谱驱动的选择

全文 grep 与向量召回给出的是**相似度邻近**，而评审、重构与排障需要的是**结构邻近**：

| 任务 | 真正需要的上下文 | 全文/向量检索的典型失误 |
|------|-----------------|----------------------|
| PR 评审 | 变更符号 + 直接调用方 + 被修改的契约（接口/表/配置） | 拉进同名变量、测试快照、无关历史文档 |
| 重构评估 | 变更热区 + 入边（谁依赖它）+ 接缝候选 | 只看被改文件，漏掉调用方同步修改 |
| 排障 | 入口符号 → 调用链 → 配置/数据依赖 | 关键词命中日志文本，无法沿传播链收束 |

图谱选点的价值不是「召回更多」，而是**用可解释的边把上下文砍到最小充分集**，并公开被裁掉的部分。

## 2. 三种任务分型与默认扩展规则

### A. 评审（review）
- 起点：本次 diff 涉及的 `symbol` / `file` 节点
- 必选：起点本身 + `defines` 的父 `module` + 被改签名的直接 `calls` 入边（最多 1 跳）
- 可选：1 跳出边（用于确认契约消费方）
- 排除：纯测试快照、自动生成文件、`documents` 边指向的泛化文档

### B. 重构（refactor）
- 起点：变更热区符号（来自 `git log --oneline -- <path>` 频次或用户指定）
- 必选：起点 + 全部直接入边 + 涉及的接口/`inherits` 实现集
- 扩展：入边上游 2 跳，按 `confidence: high` 优先
- 输出重点：接缝候选（入边汇聚点）、必须同步更新的调用方清单

### C. 排障（debug）
- 起点：报错位置或请求入口符号
- 必选：沿 `calls` 的有向链；每层限制分支数，优先 `evidence` 行号靠近异常栈的边
- 扩展：链路上的 `reads_config` 与 `references`（表/列）节点
- 排除：同层平行模块（除非有边直接连入当前链路）

## 3. 预算计算与确定性排序

[scripts/context_budget_gate.py](../scripts/context_budget_gate.py) 采用确定性打分，保证同一输入每次得到同一上下文包：

```
score(node) =
    100 * is_required                     # 起点与强制契约
  +  30 * (3 - min(depth, 3))             # 越近越高
  +  20 * (confidence == "high")          # 高置信边优先
  +  10 * (kind in {"symbol","table","config"})
  -   5 * (kind == "document")
```

按 `score` 降序、同分按 `id` 字典序取入，直到累计估算字符数触及预算；
被挤出的候选列入 `dropped`，不得静默消失。

**估算字符数**统一按 `len(path) + 2 * len(qualified_name or title) + 120`（保守代理），
不假装能精确预测任意分词器的 token 数；预算参数以字符计并在输出中注明。

## 4. 爆炸半径（blast radius）分级

沿入边做有界 BFS，输出三层：

| 层 | 定义 | 处置 |
|----|------|------|
| L1 直接影响 | 1 跳入边（`confidence: high`） | 必须随变更一起核验/修改 |
| L2 间接影响 | 2 跳入边，或 1 跳 `low` 置信度边 | 人工抽查 + 回归测试覆盖 |
| L3 潜在影响 | 3 跳以上、跨配置/表/文档 | 仅在破坏性契约变更时展开 |

输出必须带「静态图谱盲区」声明：反射、动态 import、异步消息消费者、运行时特性开关不在静态边内。
高风险变更（公共 API、数据库 Schema、鉴权配置）即使 L1 为空，也要求人工确认盲区。

## 5. 收缩收益度量

每次使用上下文包记录四个数，用于季度校准：

1. `selected_nodes / total_nodes` — 结构收缩比
2. `selected_chars / total_chars` — 字符收缩比
3. `required_missing` — 必选节点被裁掉的次数（目标恒为 0）
4. `posthoc_missed_files` — 评审/排障事后发现漏掉的文件数（>0 触发本体或权重修订）

**反模式**：为了追求漂亮收缩比而把预算压到漏掉必选节点；`context_budget_gate.py --strict` 对
`required_missing > 0` 直接退出 1，正是为了拦住这种优化。

## 6. 常见坑

| 坑 | 表现 | 修正 |
|----|------|------|
| 起点选错 | 用文件名而非符号名导致命中多个模块 | 先列候选、让用户确认，禁止静默选第一个 |
| 邻域爆炸 | 高扇出入口（如 `main`）一跳上千节点 | 限制单层分支，按边类型过滤，仅展开与任务相关类型 |
| 预算虚高 | 把 token 预算当字符预算填 | 统一字符口径，输出中标注单位 |
| 静默裁剪 | 只输出入选列表 | 必输出 `dropped` 及裁剪原因 |
| 把低置信边当事实 | 反射调用被写成确定依赖 | 展示时标 `low`，影响面分级中降级到 L2 |
| 混淆「引用」与「影响」 | 只读配置被算成会被本变更破坏 | 出边/入边语义分开：入边=谁受我影响，出边=我依赖谁 |

## 7. 与子技能的衔接

- 需要 exploratory 问答与导览 → [skills/graph-exploration-and-qa/SKILL.md](../skills/graph-exploration-and-qa/SKILL.md)
- 需要 PR 级结构 diff 与图谱刷新 → [skills/graph-delta-and-freshness/SKILL.md](../skills/graph-delta-and-freshness/SKILL.md)
- 输入契约样例 → [assets/context-selection.example.json](../assets/context-selection.example.json)
- 图谱清单契约 → [assets/graph-manifest.example.json](../assets/graph-manifest.example.json)
