# 代码知识图谱本体与抽取 Playbook

> 面向建图决策：定义哪些节点/边值得存在、如何确定性抽取、如何给每条边附上可核查的解释。
> 本篇只放子技能装不下的本体权衡与解析坑，具体执行见 [skills/graph-build-and-schema/SKILL.md](../skills/graph-build-and-schema/SKILL.md)。

## 1. 先问「哪条查询会因它改变结果」

建图最常见的失败是**本体膨胀**：把 AST 里所有语法节点都导成图，结果得到一张比源码还大的网，
查询噪声高于全文 grep。加任何节点/边类型前必须通过三问：

1. 有哪一类真实问题需要这条边才能回答？（例：「改 `OrderService` 会影响哪些 REST handler」→ `calls` + `imports`）
2. 这条边能否由确定性来源（AST、类型检查器、Schema DDL、配置文件解析）证明？
3. 若边不存在，答案会退化成什么？退化到可接受的手工排查 → 不必建。

三问全过才写入本体；否则留在源码原文里，按需 grep。

## 2. 推荐最小本体（个人 / 2–10 人小团队）

| 层 | 节点 kind | 关键字段 | 典型来源 |
|----|----------|---------|---------|
| 物理层 | `file` | `path`, `language`, `sha256`, `size` | `git ls-files` + 文件 hash |
| 结构层 | `module` / `package` | `name`, `root_file` | 目录与模块声明 |
| 符号层 | `symbol` | `qualified_name`, `kind`(class/function/method/type/const), `file`, `line` | AST / 语言服务器 |
| 数据层 | `table` / `column` / `schema_file` | `name`, `ddl_file` | SQL DDL / ORM 迁移 |
| 配置层 | `config` | `key`, `file`, `line` | YAML/JSON/TOML/env 模板解析 |
| 文档层 | `document` | `path`, `title` | README / ADR / OpenAPI |

| 边 kind | 方向 | 证据要求 | 备注 |
|--------|------|---------|------|
| `defines` | `module|file → symbol` | 声明行号 | 建图骨架 |
| `imports` | `file|symbol → module|symbol` | import/use 语句行号 | 静态可证 |
| `calls` | `symbol → symbol` | 调用表达式行号 | 动态分派标 `confidence: low` |
| `inherits` | `symbol → symbol` | extends/implements 行号 | 类型层关键边 |
| `reads_config` | `symbol → config` | 配置读取调用或键名 | 易漏，需专门规则 |
| `references` | `symbol → table|column` | ORM 模型/原生 SQL 文本 | 与数据层关联核心 |
| `documents` | `document → symbol|module` | 文档中的显式符号/路径引用 | 不做相似度猜测 |

## 3. 抽取通道选型决策树

```
语言是否有成熟 AST / 语言服务器？
├─ 是 → 优先 AST 或 LSP 符号与引用；再补 SQL/配置专用解析
└─ 否 → 能否用编译器/构建产物（.d.ts / manifest / protobuf descriptor）？
        ├─ 是 → 用产物作证据，标注来源类型 artifact
        └─ 否 → 词法级保守抽取，仅建 imports/defines，calls 一律不猜
```

**硬规则**：正则不得作为 `calls` / `inherits` 的主通道。正则只适合抽取 SQL 表名、配置键这类语法简单的字面量，
且必须输出命中的行号供人工抽检。

## 4. 边的解释契约（本域最重要的差异化约束）

每条边至少三个字段：

```json
{
  "from": "sym:OrderService.place",
  "to": "sym:InventoryClient.reserve",
  "kind": "calls",
  "evidence": "src/order/service.py:42",
  "explanation": "place() 在第 42 行直接调用 inventory.reserve() 扣减库存",
  "confidence": "high"
}
```

- `explanation` 必须**自包含**（不写「见代码」），且能被不懂该模块的人读懂
- `evidence` 指向真实文件与行号，行号允许为范围（`12-18`）
- `confidence: low` 用于反射、动态 import、接口多实现无法静态收敛的边；`graph_manifest_gate.py` 不拒绝 low，但报告里必须单独计数
- 禁止把「文件 A 和文件 B 出现相同标识符」当作 `calls` 边——那是文本相似，不是结构关系

## 5. 多制品关联的三个切入点

1. **ORM 模型 → 表**：解析模型声明中的表名/集合名；迁移文件给出 `table` 节点的权威定义位置。
2. **配置键 → 消费者**：从 `os.getenv` / `process.env` / `@Value` / `config.get(...)` 抽取字面量键名，与配置文件键做精确匹配；带变量拼接的键标 `low`。
3. **文档 → 代码**：只认显式路径或完全限定符号名（如 `src/order/service.py`、`OrderService.place`）；「订单服务」这类自然语言提及不建结构边，可留在 `document` 节点摘要里。

## 6. 解析坑与止损

| 坑 | 表现 | 止损 |
|----|------|------|
| 生成物污染 | `dist/`、`node_modules/`、`.venv/` 产生上万假节点 | 建图前用 `.gitignore` + 显式 deny list 过滤，报告排除目录 |
| 同名符号冲突 | 两个包都有 `Client`，边连错目标 | 一律用 `qualified_name`（含模块前缀）做 ID，禁止短名做主键 |
| 动态分派 | 接口调用无法定位实现 | 建 `calls` 到接口符号，另用 `inherits` 连接实现；上下文选择时展开实现集 |
| 重导出 / barrel 文件 | `index.ts` 让 import 边爆炸 | 允许 `reexports` 边单独计数，不在一跳邻域展开 |
| 解析器版本漂移 | 升级 AST 库导致大量无意义 diff | 在 `meta` 记录 parser 版本；diff 时按 `(parser, language)` 分组解释 |
| 超大单文件 | 单文件上千符号拖慢全图 | 记录解析耗时与失败文件，允许单文件降级为 `file` 节点并标注 `unparsed` |

## 7. 建图交付自检清单

- [ ] 排除目录与语言清单已写入本体配置，可被第二人复现
- [ ] 每条边都有 `evidence`、`explanation`、`confidence`
- [ ] `graph_manifest_gate.py --strict` RC=0，无悬空边/重复边/无解释边
- [ ] 解析失败与降级文件清单已披露，未静默跳过
- [ ] 低置信度边占比已量化，用于判断下游问答可信度
- [ ] `meta` 含 `generated_at`、`parser`、`repo_root`、`fingerprint_algorithm`

## 8. 与相邻方法论的边界

- `skills-repo/productivity-master/codebase-refactoring`：用 `git log` 热区与人工走读决定「要不要重构、怎么分步」；不产出可查询结构图谱。
- `skills-repo/docs-writer/diagram-architect`：按描述绘制 PlantUML/Mermaid 图；图由人给语义，不是从 AST 抽取的机器可读关系集。
- `skills-repo/llm-wiki-expert`：编译 Markdown 知识页面与 RAG 检索；图谱对象是人整理的资料与页面引用，不是代码符号与调用边。

三者与本域可协作，但不互为替代。
