# 代码知识图谱本体登记模板

> 新加节点/边类型前先填写本表，并回答「哪一类查询会因它改变结果」。
> 未通过三问的类型不进本体，保留在源码原文按需 grep。

## 范围

- 仓库根目录：`.`
- 纳入语言 / 制品：Python、TypeScript、SQL DDL、YAML 配置、README/ADR
- 排除目录：`.git/`、`node_modules/`、`dist/`、`build/`、`.venv/`、锁文件、生成物
- 解析器与版本：`ast-v1`
- 指纹算法：`sha256`（按源文件字节）

## 节点类型

| kind | 定义 | 必填字段 | 是否启用 |
|------|------|---------|---------|
| `file` | 受版本控制的源文件 | `id`, `kind`, `path`, `sha256` | 是 |
| `module` / `package` | 模块或包声明 | `id`, `kind`, `path`, `name` | 是 |
| `symbol` | 类/函数/方法/类型/常量 | `id`, `kind`, `path`, `qualified_name`, `line` | 是 |
| `table` / `column` | 数据库表与列 | `id`, `kind`, `path`, `name` | 是 |
| `config` | 配置键（不存值） | `id`, `kind`, `path`, `key` | 是 |
| `document` | README / ADR / OpenAPI | `id`, `kind`, `path`, `title` | 是 |

## 边类型

| kind | 方向 | 服务的查询 | 证据要求 | 置信度默认值 |
|------|------|-----------|---------|------------|
| `defines` | file/module → symbol | 符号在哪定义 | 声明行号 | high |
| `imports` | file/symbol → module/symbol | 依赖了谁 | import 行号 | high |
| `calls` | symbol → symbol | 改它影响谁 / 调用链 | 调用表达式行号 | high（动态分派 low） |
| `inherits` | symbol → symbol | 接口实现集 | extends/implements 行号 | high |
| `references` | symbol → table/column | 代码改了哪张表 | ORM/DDL/SQL 证据 | high |
| `reads_config` | symbol → config | 依赖哪个配置键 | 配置读取字面量 | high（拼接 low） |
| `documents` | document → symbol/module | 文档是否过期 | 显式路径或限定符号 | high |
| `reexports` | file → symbol | barrel 文件追踪 | 重导出语句 | high（默认不进一跳） |

## 新增类型三问记录

| 候选类型 | 服务的真实查询 | 确定性证据来源 | 不存在时的退化 | 结论 |
|---------|---------------|---------------|---------------|------|
| （示例）`emits_event` | 谁消费这个领域事件 | 事件总线发布/订阅字面量 | 需人工搜事件名 | 待评估 |
