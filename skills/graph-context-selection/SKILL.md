---
name: graph-context-selection
description: >-
  基于代码图谱的上下文选择与预算裁剪：按任务类型选取最小充分子图，计算变更爆炸半径，
  为代码评审、重构评估与排障组装低噪声上下文包，逐项说明入选理由与预算占用。
  触发词："上下文裁剪"、"context budget"、"爆炸半径"、"blast radius"、"影响面分析"、
  "评审上下文"、"最小子图"、"code review graph"。
source:
  type: derived
  repo: tirth8205/code-review-graph
  path: skills/explore-codebase/SKILL.md
  version: 1.0.0
  updated: 2026-12-22
  url: https://github.com/tirth8205/code-review-graph/blob/main/skills/explore-codebase/SKILL.md
  upstream: https://skills.sh/tirth8205/code-review-graph/explore-codebase
  derives_from: "改编自 tirth8205/code-review-graph（explore-codebase 1362 / build-graph 1484 / review-pr 1347 installs，⭐33279，MIT，pushed 2026-12-22；git/trees 实测 skills/*.SKILL.md），吸收其「持久化代码图谱只让 AI 读必要部分」与基准化上下文收缩思路，本地化为预算可控的确定性选点流程。"
metadata:
  author: skills-repo
  category: 代码知识图谱
  difficulty: 进阶
  version: 1.0.0
---

# 图谱驱动的上下文选择与预算裁剪

> 把 AI 变成会省上下文的评审搭档：只把「这次任务真正需要」的子图送进上下文，
> 每个入选节点都能说明为什么它在图上是必要的，不为「可能有用」付 token。

## 何时使用

- 评审一个 PR / diff 前，需要定位受影响的最小代码集合而非通读整仓
- 评估一次重构或接口变更的爆炸半径（谁依赖它、哪些配置/表/文档跟着动）
- 排障时沿着调用链收束可疑范围，避免把无关模块塞进上下文
- 需要量化「图谱选点相较全量读取」的上下文收缩比例与遗漏风险
- 需要把选点结果交给可复算的脚本做预算门禁

## 能力

- **任务分型选点**：评审（变更节点 + 一跳调用方 + 契约定义）、重构（热区节点 + 入边 + 接缝）、排障（入口节点 + 有向调用链）三种策略
- **爆炸半径**：沿入边做有界传播，按边类型与置信度分层输出直接/间接影响
- **预算裁剪**：给定字符/token 预算，按「相关度 → 边证据强度 → 深度」确定性排序挑选
- **遗漏披露**：报告因预算被裁掉的候选节点数与被截断的分支，禁止静默丢弃
- **收缩度量**：记录入选节点数 / 全图节点数、入选字符数 / 全量字符数，作为后续校准依据

## 工作流

1. **明确任务与预算**：写清任务类型（review / refactor / debug）、起点节点 ID、预算上限。
2. **计算候选子图**：按任务分型取有界邻域，只纳入带 `explanation` 与 `evidence` 的真实边；低置信度边单独标注。
3. **运行确定性选点**：`python3 ../../scripts/context_budget_gate.py --input assets/context-selection.example.json --strict --json`（见 [scripts/context_budget_gate.py](../../scripts/context_budget_gate.py)）。
4. **审查裁剪结果**：核对必选节点（起点 + 直接契约）是否被挤出预算；若是，提高预算或缩小起点集合，不接受「悄悄少看一个依赖」。
5. **输出上下文包**：节点清单（ID / 路径 / 入选理由 / 深度）+ 边清单 + 被裁项摘要 + 收缩比。
6. **复盘校准**：若评审中发现漏掉关键文件，把对应边补进图谱或调整任务分型权重，记录原因。

## 适用场景

- PR 评审、变更影响评估、重构接缝识别、线上问题定位
- 为上下文窗口受限的 Agent 提供稳定的取数策略

## 限制

- 静态图谱看不到运行时反射、消息队列异步消费者与配置开关分支，影响面结论须标注该盲区
- 选点是「最小充分」而非「穷尽」；高风险变更仍须人工复核完整依赖
- 不替代测试与安全评审

## 参考与协作

- 三种任务分型与爆炸半径算法 → [references/context-budget-and-impact-playbook.md](../../references/context-budget-and-impact-playbook.md)
- 图谱产物与 MCP/CLI 交付 → [references/graph-delivery-and-mcp-playbook.md](../../references/graph-delivery-and-mcp-playbook.md)
- 增量 diff 与受影响面 → [skills/graph-delta-and-freshness/SKILL.md](../graph-delta-and-freshness/SKILL.md)
- 有据问答 → [skills/graph-exploration-and-qa/SKILL.md](../graph-exploration-and-qa/SKILL.md)
