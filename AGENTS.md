# AGENTS.md — codebase-knowledge-graph 使用指引

## 加载顺序（渐进式）

1. 先读 `SKILL.md`（L1 路由层，唯一入口，含能力索引与 grep 关键词）
2. 按任务类型按需读 `references/` 中**一篇** playbook：
   - 建图/本体 → [references/graph-model-and-extraction-playbook.md](references/graph-model-and-extraction-playbook.md)
   - 上下文/影响面 → [references/context-budget-and-impact-playbook.md](references/context-budget-and-impact-playbook.md)
   - 产物/集成/增量交付 → [references/graph-delivery-and-mcp-playbook.md](references/graph-delivery-and-mcp-playbook.md)
   - 质量/采纳 → [references/quality-and-adoption-playbook.md](references/quality-and-adoption-playbook.md)
3. 要执行具体动作时再加载对应 `skills/<name>/SKILL.md`
4. 需要确定性校验时运行 `scripts/` 脚本；需要模板时读 `assets/`

## 硬约束

- 每条边必须有 `evidence`（`path:line`）与自包含 `explanation`，无证据不建结构边。
- 禁止把文本相似度或正则模糊命中写成 `calls` / `inherits` 边；动态分派标 `confidence: low`。
- 上下文选点必须输出被裁清单；`required_missing > 0` 视为失败，不得静默缩小上下文。
- 图谱清单可能含敏感路径/配置键/表名：不提交公开仓库、不写入日志、不建配置值与凭证节点。
- 明确标注静态图谱盲区（反射、动态 import、异步消息、运行时开关）。

## 与其他技能库的分工

- 重构决策与小步计划 → `productivity-master`；本库只提供影响面与依赖子图
- 文档图表语法 → `docs-writer`；本库只从真实代码抽取结构化关系
- Markdown 知识库与 RAG → `llm-wiki-expert`；本库专注 AST 级代码符号与调用边
- 测试与评审流程 → `software-tester` / `open-source-contributor`

## 脚本门禁

```bash
python3 scripts/graph_manifest_gate.py --input assets/graph-manifest.example.json --strict --json
python3 scripts/graph_manifest_gate.py --selfcheck --json
python3 scripts/context_budget_gate.py --input assets/context-selection.example.json --strict --json
python3 scripts/context_budget_gate.py --selfcheck --json
```
