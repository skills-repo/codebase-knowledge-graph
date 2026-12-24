---
name: graph-delta-and-freshness
description: >-
  代码图谱的增量 diff、新鲜度治理与质量门禁：按文件指纹重算受影响子图，检测悬空边、
  未解释边、孤儿节点与过期条目，输出可合入 CI 的图谱健康检查报告。
  触发词："增量图谱"、"图谱 diff"、"图谱新鲜度"、"悬空边"、"孤儿节点"、
  "review delta"、"图谱质量门禁"、"stale graph"。
source:
  type: derived
  repo: KnowifyLab/Understand-Anything
  path: understand-anything-plugin/skills/understand-diff/SKILL.md
  version: 1.0.0
  updated: 2026-12-23
  url: https://github.com/KnowifyLab/Understand-Anything/blob/main/understand-anything-plugin/skills/understand-diff/SKILL.md
  upstream: https://skills.sh/knowifylab/understand-anything/understand-diff
  derives_from: "改编自 KnowifyLab/Understand-Anything（understand-diff 5181 / understand-knowledge 5011 / understand-dashboard 5414 installs，⭐97499，MIT，pushed 2026-12-23；git/trees 实测 understand-anything-plugin/skills/*/SKILL.md），并参考 tirth8205/code-review-graph（review-delta / review-pr，⭐33279，12-22）的变更子图口径，本地化为增量刷新与质量门禁流程。"
metadata:
  author: skills-repo
  category: 代码知识图谱
  difficulty: 进阶
  version: 1.0.0
---

# 图谱增量 diff、新鲜度与质量门禁

> 把 AI 变成图谱的「维护者与质检员」：代码变了就只重算受影响子图，
> 每次交付前用确定性门禁拦住悬空边、无解释边与过期条目，不让图谱悄悄腐烂。

## 何时使用

- 提交代码后需要增量刷新图谱，而不是每次全量重建
- 需要比较两版图谱的节点/边 diff，回答「这次改动改变了哪些结构关系」
- 发现图谱答案与真实代码不一致，需要定位陈旧节点或失效边
- 想在 CI 中把图谱健康检查设为阻断门禁
- 需要审计图谱是否覆盖新增文件、是否残留已删除文件的幽灵节点

## 能力

- **指纹增量**：按源文件 hash 判定变更，仅重解析变更文件并传播入/出边影响域
- **结构 diff**：输出 `added` / `removed` / `changed` 的节点与边清单，附对应 commit 或文件指纹
- **新鲜度分级**：`fresh`（指纹一致）/ `stale`（源文件已变未重建）/ `orphan`（源文件已删但节点仍在）
- **质量门禁**：悬空边（端点不存在）、重复边、无解释边、孤儿节点、覆盖缺口五类确定性检查
- **修复分流**：解析失败 → 回建图；源变更未刷新 → 增量重建；边缺解释 → 补证据；动态代码 → 标低置信度

## 工作流

1. **取基线与当前态**：读取上一版 `graph-manifest.json` 与当前源文件指纹清单，找出变更文件集。
2. **增量重算**：只重解析变更文件对应的节点与直接边，按入边向上游标记 `affected`。
3. **计算 diff**：对照两版图谱产出结构化差异，区分「真实结构变化」与「解析器版本导致的重排噪声」。
4. **跑质量门禁**：`python3 ../../scripts/graph_manifest_gate.py --input <manifest> --strict --json`；同时核对每个 `source_file` 是否存在且指纹匹配。
5. **新鲜度报告**：列出 `stale` / `orphan` 条目及建议动作，设定陈旧阈值（个人项目建议 ≤7 天或随每次 PR 刷新）。
6. **CI 接线**：仅将确定性错误（悬空边、无解释边、重复边）设为阻断；覆盖率不足与低置信度边设为警告，避免误伤动态语言项目。

## 适用场景

- 长期演进代码库的图谱持续维护
- PR 级别的「结构变化摘要」与影响面提示
- 图谱答案可信度审计

## 限制

- 指纹只能发现文件级变化，文件内注释改动会触发不必要的重算（可接受，换取确定性）
- 不自动修复源码或替用户补业务语义；边的解释仍需有依据地写出
- 不做跨仓库联合增量，跨仓边须单独声明远端版本

## 参考与协作

- 质量门禁规则与误报校准 → [references/quality-and-adoption-playbook.md](../../references/quality-and-adoption-playbook.md)
- 增量产物与缓存失效细节 → [references/graph-delivery-and-mcp-playbook.md](../../references/graph-delivery-and-mcp-playbook.md)
- 图谱构建 → [skills/graph-build-and-schema/SKILL.md](../graph-build-and-schema/SKILL.md)
- 评审影响面 → [skills/graph-context-selection/SKILL.md](../graph-context-selection/SKILL.md)
