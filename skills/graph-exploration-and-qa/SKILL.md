---
name: graph-exploration-and-qa
description: >-
  交互式代码图谱探索与有据问答：沿节点邻域浏览架构、解释组件职责、按图谱证据回答
  「代码在哪里/谁依赖谁」、生成新成员代码导览路径，输出带来源定位的解释而非猜测。
  触发词："探索代码图谱"、"图谱问答"、"组件解释"、"代码导览"、"onboarding"、
  "understand"、"交互式图谱"、"架构漫游"。
source:
  type: derived
  repo: KnowifyLab/Understand-Anything
  path: understand-anything-plugin/skills/understand/SKILL.md
  version: 1.0.0
  updated: 2026-12-23
  url: https://github.com/KnowifyLab/Understand-Anything/blob/main/understand-anything-plugin/skills/understand/SKILL.md
  upstream: https://skills.sh/knowifylab/understand-anything/understand
  derives_from: "改编自 KnowifyLab/Understand-Anything（understand 7373 / understand-explain 5466 / understand-dashboard 5414 / understand-chat 5323 / understand-onboard 5322 / understand-domain 5135 installs，⭐97499，MIT，pushed 2026-12-23；git/trees 实测 understand-anything-plugin/skills/*/SKILL.md），本地化为「先图后文、答案附边证据」的探索与导览流程。"
metadata:
  author: skills-repo
  category: 代码知识图谱
  difficulty: 入门
  version: 1.0.0
---

# 交互式代码图谱探索与有据问答

> 把 AI 变成能带路的 codebase 向导：从图的一个节点出发，按证据边逐步展开，
> 每个结论都能回指文件与行号，不靠全文语义猜架构。

## 何时使用

- 新成员入职或接手项目，需要一条按依赖顺序组织的阅读路线
- 想解释「这个模块做的是什么、谁调用它、它依赖哪些外部系统」
- 需要回答跨文件的结构性追问（入口在哪、数据如何流转、哪些组件属于同一域）
- 希望把图谱可视化为可浏览的交互视图，而不是只读一份静态清单
- 需要在问答中标出「图谱没有证据」的盲区，避免编造调用关系

## 能力

- **邻域漫游**：从目标节点出发按 `imports` / `calls` / `defines` 分层展开，区分直接邻居与二阶影响
- **组件解释**：综合节点声明、入边、出边与相邻文档，给出职责摘要 + 证据边列表
- **有据问答**：答案必须引用至少一个真实节点或边 ID；无匹配时明确回答「图谱未覆盖」
- **导览编排**：按「入口 → 核心领域 → 边界适配层 → 数据/配置」生成分层阅读顺序
- **域归类**：把零散符号按高内聚子图聚成业务域，辅助划分文档章节与负责边界

## 工作流

1. **定位起点**：先按文件名或符号名在 `graph-manifest.json` 精确检索；命中多个时列出候选并让用户选，不擅自挑一个。
2. **取一跳邻域**：读取该节点的入边与出边及 `explanation`，形成最小可解释上下文。
3. **按需扩展**：仅当一跳不足以回答时才扩到二跳；每扩展一跳都说明扩展理由与新引入的节点数。
4. **组织回答**：结论 → 证据（节点 ID / 文件路径 / 边解释）→ 未覆盖项。禁止输出没有边支撑的因果断言。
5. **生成导览**：按依赖方向排序阅读路径，每站给出「看什么、为什么看、看完应理解什么」三句。
6. **反馈闭环**：用户指出图谱缺失的边时，记录为建图待办而不是在回答里临时补一条无证据的边。

## 适用场景

- 代码阅读、架构讲解、新人入职、跨模块定位
- 为代码评审与重构准备「先读哪些文件」的清单

## 限制

- 图谱质量决定回答质量：若上游图谱存在未解释边或解析遗漏，先回到 `graph-build-and-schema` 修补
- 不替代运行时观测：真实请求链路、并发行为与性能特征需结合日志/trace
- 不把图谱浏览工具的安装配置当作本技能职责（见交付 playbook）

## 参考与协作

- 邻域展开策略与问答证据规范 → [references/context-budget-and-impact-playbook.md](../../references/context-budget-and-impact-playbook.md)
- 图谱质量与盲区标注 → [references/quality-and-adoption-playbook.md](../../references/quality-and-adoption-playbook.md)
- 构建与本体 → [skills/graph-build-and-schema/SKILL.md](../graph-build-and-schema/SKILL.md)
- 面向评审的上下文裁剪 → [skills/graph-context-selection/SKILL.md](../graph-context-selection/SKILL.md)
