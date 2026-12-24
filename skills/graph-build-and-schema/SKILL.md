---
name: graph-build-and-schema
description: >-
  代码知识图谱构建与本体建模：确定 AST 解析范围、节点与边类型契约、每条边可解释性约束、
  代码与文档/SQL/配置的多制品关联、增量缓存与幂等重建，输出可查询的图谱清单。
  触发词："构建代码图谱"、"graphify"、"AST 解析"、"节点与边"、"边解释"、"图谱 schema"、
  "多制品关联"、"增量建图"。
source:
  type: derived
  repo: Graphify-Labs/graphify
  path: skills/graphify/SKILL.md
  version: 1.0.0
  updated: 2026-12-23
  url: https://github.com/Graphify-Labs/graphify/blob/main/skills/graphify/SKILL.md
  upstream: https://skills.sh/graphify-labs/graphify/graphify
  derives_from: "改编自 Graphify-Labs/graphify（graphify 19859 installs，⭐164450，Apache-2.0，pushed 2026-12-23；git/trees 实测 skills/graphify/SKILL.md 与 graphify/skill.md），吸收其本地确定性 AST 解析、每条边附解释、不依赖向量库的本体设计，本地化为个人/小团队可执行的建图契约与门禁口径。"
metadata:
  author: skills-repo
  category: 代码知识图谱
  difficulty: 进阶
  version: 1.0.0
---

# 代码知识图谱构建与本体建模

> 把 AI 变成代码库的「建图工程师」：先定清节点/边契约与解释义务，再跑确定性解析，
> 不靠把源码塞进向量库冒充结构图谱。

## 何时使用

- 首次为已有代码库建立可查询的结构化图谱（符号、依赖、调用、类型、配置引用）
- 需要把代码与文档、SQL Schema、配置文件纳入同一张图，而非各查各的
- 需要评审「边有没有依据」：每条关系必须能指回具体文件与行号，拒绝黑盒相似度边
- 需要在 CI 中增量重建图谱并缓存，避免每次全量解析
- 需要给下游查询/评审/上下文裁剪提供稳定的 `graph-manifest.json` 契约

## 能力

- **本体建模**：定义节点类型（`file` / `symbol` / `module` / `table` / `config` / `document`）与边类型（`imports` / `calls` / `defines` / `references` / `inherits` / `reads_config` / `documents`）
- **确定性抽取**：优先 AST / 语言服务器 / 编译器产物，禁用「正则扫全文猜依赖」作为主通道
- **边解释义务**：每条边记录 `evidence`（文件路径 + 行号/范围）与 `explanation`（一句话说明为何存在该边）
- **多制品关联**：代码符号 ↔ SQL 表/列、配置项、README/接口文档之间建立可追溯边
- **增量与幂等**：按文件指纹缓存解析结果，只重算变更文件及其上游影响域
- **质量前置**：建图完成即跑悬空边、重复边、无解释边、孤儿节点四项检查

## 工作流

1. **划范围与语言清单**：先 `ls` / `git ls-files` 盘点真实文件类型，明确纳入与排除目录（生成物、vendor、`.git`、锁文件），写进 [assets/graph-node-taxonomy.md](../../assets/graph-node-taxonomy.md)。
2. **定本体**：只保留能被查询任务用到的节点与边类型；新加一种边前先回答「哪一类查询会因它改变结果」，否则不加。
3. **选解析器**：按语言选 AST/结构解析；动态语言（Python/JS）对无法静态确认的调用标 `confidence: low` 并附理由，不伪造确定边。
4. **产出图谱清单**：统一使用 [assets/graph-manifest.example.json](../../assets/graph-manifest.example.json) 的字段结构（`nodes` / `edges` / `meta`），每条边必带 `explanation` 与 `evidence`。
5. **跑确定性门禁**：`python3 ../../scripts/graph_manifest_gate.py --input <manifest> --strict --json`（见 [scripts/graph_manifest_gate.py](../../scripts/graph_manifest_gate.py)）。
6. **增量策略**：以文件 hash 作为缓存键；源文件变更时重算该文件节点、入边与出边，并向上游传播受影响标记；保留上一版图谱供 diff。
7. **交付说明**：报告节点/边计数、解析失败文件清单、低置信度边占比，不给「覆盖率 100%」的虚假承诺。

## 适用场景

- 接手大型陌生代码库，需要一张可查询的结构底图
- 为 AI 编码助手提供「按需取子图」的数据源，而不是整仓塞上下文
- 需要回答「改这个符号会影响哪些表/配置/文档」
- 建立持续更新的代码资产台账

## 限制

- 反射、动态 import、运行时生成代码无法完全静态解析，必须标注不确定性
- 本技能产出图谱清单与门禁报告，不负责安装特定语言的解析器或运行第三方建图 CLI
- 不做跨组织私有仓库的数据汇聚；多仓关联须显式授权与边界声明

## 参考与协作

- 本体决策树、解析坑与多制品关联细节 → [references/graph-model-and-extraction-playbook.md](../../references/graph-model-and-extraction-playbook.md)
- 图谱质量门禁清单 → [assets/graph-quality-checklist.md](../../assets/graph-quality-checklist.md)
- 查询与上下文裁剪 → [skills/graph-context-selection/SKILL.md](../graph-context-selection/SKILL.md)
- 增量与交付形态 → [references/graph-delivery-and-mcp-playbook.md](../../references/graph-delivery-and-mcp-playbook.md)
