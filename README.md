# 代码知识图谱工程（codebase-knowledge-graph）

> 代码图谱本体建模与确定性抽取、图谱探索与有据问答、评审/重构的上下文预算裁剪、增量 diff 与图谱质量门禁技能库（superpower Level A）。

把 AI 助手变成代码库的「建图 + 取图」搭档：用带证据与解释的结构关系建立可信底图，
再按任务裁剪出最小充分子图，不靠整仓塞上下文或向量相似度猜调用关系。
四个子技能均改编自公开社区 agent skills，全部 `derived`。仅做方法论与确定性门禁，不绑定特定第三方建图工具。

## 安装

```bash
# 整库安装（推荐）：拿到路由层 + 全部 references/scripts/assets
npx skills add skills-repo/codebase-knowledge-graph

# 单技能安装：只要某一个细粒度能力
npx skills add skills-repo/codebase-knowledge-graph@graph-build-and-schema
npx skills add skills-repo/codebase-knowledge-graph@graph-exploration-and-qa
npx skills add skills-repo/codebase-knowledge-graph@graph-context-selection
npx skills add skills-repo/codebase-knowledge-graph@graph-delta-and-freshness
```

## 技能清单

| 子技能 | 覆盖 | 来源 |
|--------|------|------|
| `graph-build-and-schema` | 本体三问、节点/边契约、AST 确定性抽取、逐边 `evidence`/`explanation`、代码与 SQL/配置/文档多制品关联、增量缓存 | derived ← `Graphify-Labs/graphify`（graphify 19859 installs，⭐164450，Apache-2.0，2026-12-23 活跃；`skills/graphify/SKILL.md`） |
| `graph-exploration-and-qa` | 邻域漫游、组件职责解释、有据问答、新成员分层导览、域归类与盲区标注 | derived ← `KnowifyLab/Understand-Anything`（understand 7373 / understand-explain 5466 / understand-chat 5323 / understand-onboard 5322 installs，⭐97499，MIT，2026-12-23 活跃） |
| `graph-context-selection` | 评审/重构/排障三种选点分型、爆炸半径 L1-L3、确定性打分与字符预算裁剪、收缩比度量 | derived ← `tirth8205/code-review-graph`（explore-codebase 1362 / build-graph 1484 / review-pr 1347 installs，⭐33279，MIT，2026-12-22 活跃） |
| `graph-delta-and-freshness` | 指纹增量、结构 diff、新鲜度分级、悬空边/无解释边/孤儿节点门禁、CI 接线 | derived ← `KnowifyLab/Understand-Anything`（understand-diff 5181 / understand-knowledge 5011 / understand-dashboard 5414）+ `tirth8205/code-review-graph`（review-delta / review-pr） |

## 架构（superpower Level A）

```
SKILL.md          L1 路由层（唯一入口）
references/       L2 深层 playbook（4 篇，按需加载）
skills/           L3 细粒度子技能（4 个，可单独安装）
scripts/          L4 确定性门禁脚本（2 个，带 --selfcheck）
assets/           L5 可复用模板（4 个）
```

四篇 references 主题：本体与抽取、上下文预算与影响面、图谱产物与 MCP 交付、质量门禁与小团队采纳。

## 确定性脚本

```bash
python3 scripts/graph_manifest_gate.py --help
python3 scripts/graph_manifest_gate.py --input assets/graph-manifest.example.json --strict --json
python3 scripts/graph_manifest_gate.py --selfcheck --json
python3 scripts/context_budget_gate.py --help
python3 scripts/context_budget_gate.py --input assets/context-selection.example.json --strict --json
python3 scripts/context_budget_gate.py --selfcheck --json
```

脚本只做图谱清单结构校验、边解释/证据格式、预算内确定性选点与必选节点覆盖门禁，不联网、不读取源码以外的外部服务、不承诺覆盖率或收缩收益。

## 边界

- 重构时机判断与小步计划 → `skills-repo/productivity-master`
- PlantUML/Mermaid 图表与文档编写 → `skills-repo/docs-writer`
- Markdown 知识库编译与 RAG 检索 → `skills-repo/llm-wiki-expert`
- 测试策略与回归覆盖 → `skills-repo/software-tester`

## 来源与授权

子技能全部改编自公开 agent skills，来源 URL 与上游路径见各子技能 `source` 字段；
上游路径已用 `gh api repos/<o>/<r>/git/trees/HEAD?recursive=1` 实测。采用 MIT 许可证。
改编遵循上游许可：本地化重写方法论、保留来源标注，未复制上游数据文件。

## 合规与隐私声明

- 图谱清单可能包含文件路径、符号名、配置键名与 SQL 表名，**不得提交到公开仓库或随日志外发**；配置层只建键名不存值，凭证与客户数据不建节点。
- 不做反检测、风控对抗或绕过权限的仓库扫描；多仓联合图须显式授权并标注各仓版本。
