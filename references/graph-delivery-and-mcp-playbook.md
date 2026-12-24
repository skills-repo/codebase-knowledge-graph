# 图谱产物、集成与增量交付 Playbook

> 面向「图谱怎么存、怎么接进 Agent/IDE、怎么保持新鲜」：给出产物格式契约、
> 集成形态选型与缓存失效策略，避免每次会话都重新全量扫仓。

## 1. 产物形态选型

| 形态 | 适用 | 优点 | 限制 |
|------|------|------|------|
| `graph-manifest.json` | 本技能库的统一契约、CI 门禁、跨工具交换 | 可读、可 diff、可脚本校验 | 大仓文件体积增长快 |
| SQLite 图库 | 本地持久化、增量更新、MCP server 后端 | 事务与索引、按文件 hash 快速查子图 | 二进制文件难做文本 diff |
| GraphML / DOT | 导出给外部可视化工具 | 通用 | 容易丢失 `evidence` / `confidence` 字段 |
| Markdown 索引 + Mermaid | 仓库内人类可读概览 | 随代码一起评审 | 不是机器可查询结构源 |

**约定**：无论后端选哪种，都导出一份规范化的 `graph-manifest.json` 作为门禁输入；
这样 `graph_manifest_gate.py` 与 `context_budget_gate.py` 不必绑定某个第三方工具。

## 2. `graph-manifest.json` 最小契约

```json
{
  "meta": {
    "repo_root": ".",
    "generated_at": "2026-12-24",
    "parser": "ast-v1",
    "fingerprint_algorithm": "sha256",
    "node_count": 3,
    "edge_count": 2
  },
  "nodes": [
    {"id": "file:src/a.py", "kind": "file", "path": "src/a.py", "sha256": "...", "language": "python"},
    {"id": "sym:A.run", "kind": "symbol", "qualified_name": "A.run", "path": "src/a.py", "line": 10}
  ],
  "edges": [
    {"from": "file:src/a.py", "to": "sym:A.run", "kind": "defines",
     "evidence": "src/a.py:10", "explanation": "A.run 在第 10 行定义", "confidence": "high"}
  ]
}
```

- `id` 全局唯一，建议使用 `kind 前缀 + 规范路径/限定名`，避免跨语言同名冲突
- `evidence` 为相对 `repo_root` 的路径加行号，门禁只检查非空与格式，不读源码证明真伪
- `meta` 中计数必须与数组实际长度一致（防止陈旧元数据误导）

## 3. 集成形态决策树

```
使用者主要在哪里工作？
├─ 终端 / 通用 Agent
│   └─ CLI 导出 manifest + 本技能 scripts/ 选点（零服务依赖，首选）
├─ 编辑器内实时跳转与图视图
│   └─ MCP server 暴露 query_subgraph / affected / get_node 三个最小工具
└─ 团队共享只读查询
    └─ CI 生成 manifest 产物 + 固定版本发布；禁止把个人机器上的本地图库直接共享
```

**最小 MCP 工具集**（够用即可，避免造大而全接口）：

1. `find_nodes(query, kind?, limit?)` — 精确/前缀匹配名称与路径
2. `subgraph(node_id, depth, edge_kinds?)` — 有界邻域，强制返回边解释
3. `affected(node_id, max_depth)` — 仅沿入边计算影响面并标注置信度

每个工具返回值都必须携带 `evidence` 与 `explanation`；只返回节点 ID 的「黑盒图」禁止接入。

## 4. 增量刷新与缓存失效

```
源文件变更集合 C = { f | sha256(f)_now != sha256(f)_manifest }
若 C 为空 → 图谱 fresh，直接复用；不重算。
若 C 非空：
  1. 仅重解析 C 中文件，产出新 nodes_C / edges_C
  2. 删除所有 evidence 指向 C 且不再被新解析证实的旧边
  3. 保留其它节点的 sha256 与边，标记上游入边终点为 affected
  4. 更新 meta.generated_at / counts / parser
```

**失效触发条件**（满足任一即全量重建）：
- parser 版本或语言配置变更
- 本体（节点/边类型）变更
- 跨仓/多根配置变更
- 连续两次增量出现悬空边且无法定位删除源

## 5. 隐私与仓库边界

- 图谱清单会包含文件路径、符号名、配置键名与 SQL 表名，**可能含业务敏感信息**：不得提交到公开仓库或随日志外发
- 多仓联合图必须显式记录各仓版本/提交哈希，禁止「静默拉取某台机器上的其它仓库」
- 凭证、密钥、真实客户数据一律不建节点；配置层只建键名，不建值
- 与个人知识库（LLM Wiki）协同时，只引用稳定符号 ID，不把源码整段拷进 Wiki 页面

## 6. CI 接线建议

| 阶段 | 动作 | 阻断级别 |
|------|------|---------|
| PR | 增量重建 manifest + `graph_manifest_gate.py --strict` | 悬空边/无解释边/重复边 → 阻断 |
| PR | 输出结构 diff（新增/删除节点与边计数、受影响符号 Top 10） | 仅评论，不阻断 |
| 定时 | 新鲜度检查（manifest 年龄、stale/orphan 计数） | 超阈值 → 警告 |
| 发布 | 生成带版本标签的 manifest 快照 | 归档 |

**注意**：不要把「覆盖率不足」设为阻断——动态语言项目静态覆盖率天然偏低，
硬阻断会逼出伪造边，反而破坏图谱可信度。

## 7. 自检清单

- [ ] `meta` 计数与 `nodes`/`edges` 实际长度一致
- [ ] 每条边可回溯到真实文件路径与行号
- [ ] 配置层只含键名不含值，敏感数据未入图
- [ ] 增量刷新策略已写明缓存键与全量重建触发条件
- [ ] 集成工具返回值带 `evidence` 与 `explanation`
- [ ] CI 阻断项仅含确定性结构错误
