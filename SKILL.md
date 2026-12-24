---
name: codebase-knowledge-graph
description: >-
  代码知识图谱工程技能库：以确定性 AST/结构抽取建立可查询的代码实体与关系图，每条边附证据与解释；
  支撑图谱探索与有据问答、评审与重构的最小充分上下文裁剪、增量 diff 与图谱质量门禁。
  面向个人与小团队，用可复算的子图与预算替代整仓塞上下文。
  触发词："代码知识图谱"、"代码图谱"、"knowledge graph"、"graphify"、"Understand-Anything"、
  "context budget"、"爆炸半径"、"blast radius"、"图谱问答"、"悬空边"、"图谱新鲜度"。
agent_created: true
metadata:
  version: 1.0.0
  category: 代码知识图谱
  difficulty: 进阶
  architecture: superpower
---

# 代码知识图谱工程（Codebase Knowledge Graph）

> 把 AI 变成代码库的「建图 + 取图」搭档：用确定性解析与逐边证据建立可信结构底图，
> 再按任务裁剪出最小充分子图，不靠整仓塞上下文或向量相似度猜调用关系。

本技能采用 **superpower 架构**：`SKILL.md` 只做路由，深层 playbook 放在 `references/` 中**按需加载**，细粒度能力放在 `skills/` 子技能，确定性任务交给 `scripts/`，可复用模板放在 `assets/`。

## 何时使用

- 接手陌生代码库，需要「谁定义、谁调用、谁依赖」的可查询结构底图
- 需要把代码与 SQL Schema、配置文件、文档纳入同一张可追溯关系图
- 评审 PR 或评估重构影响面时，只想读与变更真正相关的子图并量化上下文收缩
- 需要带文件行号证据的图谱问答、组件解释与新成员代码导览
- 需要增量刷新图谱，并用确定性门禁拦截悬空边、无解释边与陈旧条目
- 需要把代码图谱以 JSON / SQLite / MCP 最小工具集接入 Agent 或编辑器

## 能力索引（超级技能路由）

本技能采用渐进式加载（progressive disclosure）。`SKILL.md` 仅作路由，**按需**读取下列 `references/` 与 `skills/`：

| 任务 | 读取 / 调用 | 关键词（grep 线索） |
|------|------------|---------------------|
| 本体三问、节点/边类型、AST 抽取决策树、边解释契约与多制品关联 | [references/graph-model-and-extraction-playbook.md](references/graph-model-and-extraction-playbook.md) | 本体, 节点, 边解释, AST, evidence, 多制品, 解析坑 |
| 评审/重构/排障三种选点分型、确定性打分、爆炸半径 L1-L3、收缩度量 | [references/context-budget-and-impact-playbook.md](references/context-budget-and-impact-playbook.md) | context budget, 上下文预算, blast radius, 爆炸半径, 最小子图, 收缩比 |
| 产物形态选型、manifest 契约、MCP 最小三工具、指纹增量与隐私边界 | [references/graph-delivery-and-mcp-playbook.md](references/graph-delivery-and-mcp-playbook.md) | manifest, SQLite, MCP, 指纹增量, 缓存失效, 隐私 |
| 五类确定性质量错误、可信度分层、误报警报校准、四周落地路线 | [references/quality-and-adoption-playbook.md](references/quality-and-adoption-playbook.md) | 悬空边, 孤儿节点, 质量门禁, 低置信度, 采纳路线, 反模式 |
| 落地：建图与本体建模、边解释义务、增量缓存 | [skills/graph-build-and-schema/SKILL.md](skills/graph-build-and-schema/SKILL.md) | graphify, 构建代码图谱, AST 解析, 节点与边, 图谱 schema |
| 落地：交互式邻域漫游、组件解释、有据问答与代码导览 | [skills/graph-exploration-and-qa/SKILL.md](skills/graph-exploration-and-qa/SKILL.md) | 图谱问答, 代码导览, understand, 邻域漫游, 组件解释 |
| 落地：面向评审/重构/排障的上下文选择与预算裁剪 | [skills/graph-context-selection/SKILL.md](skills/graph-context-selection/SKILL.md) | 上下文裁剪, context budget, 爆炸半径, 评审上下文, 最小子图 |
| 落地：增量 diff、新鲜度治理与图谱质量门禁 | [skills/graph-delta-and-freshness/SKILL.md](skills/graph-delta-and-freshness/SKILL.md) | 增量图谱, review delta, 图谱新鲜度, 悬空边, stale graph |

> 路由规则：先判断任务属于「建图 / 探索问答 / 上下文裁剪 / 增量质检」哪一类 → 读对应 `references/` 拿决策方法论；要执行具体动作 → 调对应 `skills/` 子技能。

## 内置脚本（确定性、可重复执行）

- `scripts/graph_manifest_gate.py --input <json> --strict --json` — 校验节点唯一性、边端点可达、解释与证据格式、边去重、`meta` 计数一致，输出孤儿与低置信警告
- `scripts/context_budget_gate.py --input <json> --strict --json` — 有界 BFS 取候选子图，确定性打分裁剪到字符预算，校验必选节点未遗漏并输出被裁清单

两脚本均支持 `--help` 与 `--selfcheck`（内置好/坏样本验证门禁未静默失效），不联网、不读取源码以外的外部服务。

```bash
python3 scripts/graph_manifest_gate.py --input assets/graph-manifest.example.json --strict --json
python3 scripts/graph_manifest_gate.py --selfcheck --json
python3 scripts/context_budget_gate.py --input assets/context-selection.example.json --strict --json
python3 scripts/context_budget_gate.py --selfcheck --json
```

## 模板资源

- [assets/graph-manifest.example.json](assets/graph-manifest.example.json) — 规范化图谱清单样例（门禁输入契约）
- [assets/context-selection.example.json](assets/context-selection.example.json) — 上下文选点配置样例
- [assets/graph-node-taxonomy.md](assets/graph-node-taxonomy.md) — 节点/边本体登记与新类型三问模板
- [assets/graph-quality-checklist.md](assets/graph-quality-checklist.md) — 建图、增量、选点与采纳检查清单

## 核心原则（始终遵循）

1. **边必须有证据**：每条边记录 `evidence`（路径+行号）与自包含 `explanation`；无证据不建结构边。
2. **本体克制**：新加节点/边类型须回答「哪类查询会因它改变结果」，禁止 AST 全量转储式膨胀。
3. **最小充分上下文**：按任务分型选点并公开被裁清单，`required_missing` 非零即失败，不追求虚假收缩比。
4. **诚实标注盲区**：反射、动态分派、异步消息与运行时开关对静态图谱不可见，须显式披露。
5. **渐进式加载**：先读路由与一篇 playbook，再调子技能；不凭记忆猜其他工具的图谱格式。
6. **明确边界**：只产出图谱清单、上下文包与确定性门禁报告，不替代具体语言解析器安装与运行时观测。

## 与其他技能协作

- 重构时机与小步计划 → `skills-repo/productivity-master`
- 文档图表语法与 README 编写 → `skills-repo/docs-writer`
- Markdown 知识库与 RAG 检索 → `skills-repo/llm-wiki-expert`
- 测试策略与回归覆盖 → `skills-repo/software-tester`
- 代码评审流程与 PR 质量门禁 → `skills-repo/open-source-contributor`
