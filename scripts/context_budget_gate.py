#!/usr/bin/env python3
"""context_budget_gate.py — 代码图谱上下文选点与预算确定性门禁。

按任务分型（review/refactor/debug）从目标节点做有界 BFS，确定性打分并裁剪到预算；
校验必选节点未遗漏、目标存在、预算未被突破，输出入选与被裁清单。

用法:
    python3 context_budget_gate.py --input assets/context-selection.example.json --strict --json
    python3 context_budget_gate.py --selfcheck --json
"""
import argparse
import json
import sys
from collections import deque

VALID_TASKS = {"review", "refactor", "debug"}


def node_size(node):
    path = str(node.get("path") or "")
    name = str(node.get("qualified_name") or node.get("title") or "")
    return len(path) + 2 * len(name) + 120


def select(graph, targets, budget_chars, task="review", required=None, max_depth=2):
    errors = []
    nodes = {n["id"]: n for n in graph.get("nodes", []) if isinstance(n, dict) and n.get("id")}
    by_src = {}
    by_dst = {}
    for e in graph.get("edges", []):
        if not isinstance(e, dict):
            continue
        by_src.setdefault(e.get("from"), []).append(e)
        by_dst.setdefault(e.get("to"), []).append(e)

    for t in targets:
        if t not in nodes:
            errors.append({"code": "target_not_found", "message": f"目标节点不存在: {t}"})
    if task not in VALID_TASKS:
        errors.append({"code": "invalid_task", "message": f"task 非法: {task}"})
    if not isinstance(budget_chars, int) or budget_chars <= 0:
        errors.append({"code": "invalid_budget", "message": "budget_chars 必须为正整数"})

    # 有界 BFS：review 优先入边，debug 优先出边，refactor 双向
    seen = {}
    q = deque()
    for t in targets:
        if t in nodes:
            seen[t] = 0
            q.append((t, 0))
    while q:
        cur, depth = q.popleft()
        if depth >= max_depth:
            continue
        if task == "review":
            edges = by_dst.get(cur, []) + by_src.get(cur, [])
        elif task == "debug":
            edges = by_src.get(cur, []) + by_dst.get(cur, [])
        else:
            edges = by_dst.get(cur, []) + by_src.get(cur, [])
        for e in edges:
            for nb in (e.get("from"), e.get("to")):
                if nb in nodes and nb not in seen:
                    seen[nb] = depth + 1
                    q.append((nb, depth + 1))

    req = set(required or []) | set(targets)
    missing_req = [r for r in sorted(req) if r not in nodes]
    if missing_req:
        errors.append({"code": "required_node_not_in_graph", "message": f"必选节点不在图谱中: {missing_req}"})

    # 确定性打分：必选 > 近邻 > 高置信 > 符号/表/配置 > 文档；同分按 id 排序
    def score(nid):
        node = nodes[nid]
        incident = by_src.get(nid, []) + by_dst.get(nid, [])
        high = any(e.get("confidence") == "high" for e in incident)
        return (
            100 * (nid in req)
            + 30 * (3 - min(seen[nid], 3))
            + 20 * int(high)
            + 10 * int(node.get("kind") in {"symbol", "table", "config"})
            - 5 * int(node.get("kind") == "document")
        )

    ranked = sorted(seen.keys(), key=lambda n: (-score(n), n))
    chosen, dropped, used = [], [], 0
    for nid in ranked:
        size = node_size(nodes[nid])
        if used + size <= budget_chars:
            used += size
            chosen.append({
                "id": nid,
                "path": nodes[nid].get("path"),
                "kind": nodes[nid].get("kind"),
                "depth": seen[nid],
                "required": nid in req,
                "score": score(nid),
                "size_chars": size,
                "reason": "任务起点/必选契约" if nid in req else f"沿图谱边 {seen[nid]} 跳可达",
            })
        else:
            dropped.append({"id": nid, "reason": "超出预算被裁剪"})

    chosen_ids = {x["id"] for x in chosen}
    required_missing = sorted(r for r in req if r not in chosen_ids)
    if required_missing:
        errors.append({
            "code": "required_missing",
            "message": f"必选节点被预算挤出: {required_missing}",
        })
    if used > budget_chars:
        errors.append({"code": "budget_exceeded", "message": f"预算超限: {used} > {budget_chars}"})

    all_nodes = len(nodes)
    return {
        "task": task,
        "budget_chars": budget_chars,
        "used_chars": used,
        "candidate_nodes": len(ranked),
        "total_nodes": all_nodes,
        "selected_nodes": len(chosen),
        "node_shrink_ratio": round(len(chosen) / all_nodes, 4) if all_nodes else 0.0,
        "selected": chosen,
        "dropped": dropped,
        "required_missing": required_missing,
        "errors": errors,
    }


def selfcheck():
    graph = {
        "nodes": [
            {"id": "sym:A.run", "kind": "symbol", "qualified_name": "A.run", "path": "src/a.py"},
            {"id": "sym:B.call", "kind": "symbol", "qualified_name": "B.call", "path": "src/b.py"},
            {"id": "file:src/a.py", "kind": "file", "path": "src/a.py"},
            {"id": "cfg:MODE", "kind": "config", "path": "config.yml"},
        ],
        "edges": [
            {"from": "file:src/a.py", "to": "sym:A.run", "kind": "defines", "confidence": "high"},
            {"from": "sym:B.call", "to": "sym:A.run", "kind": "calls", "confidence": "high"},
            {"from": "sym:A.run", "to": "cfg:MODE", "kind": "reads_config", "confidence": "high"},
        ],
    }
    good = {"graph": graph, "targets": ["sym:A.run"], "budget_chars": 2000,
            "task": "review", "required": ["sym:A.run", "sym:B.call"]}
    r = select(graph, good["targets"], good["budget_chars"], good["task"], good["required"])
    if r["errors"]:
        return False, f"good 样本误报: {r['errors']}"
    cases = [
        ("required_missing", select(graph, ["sym:A.run"], 200, "review", ["sym:A.run", "sym:B.call"])),
        ("target_not_found", select(graph, ["sym:Ghost"], 2000, "review", [])),
        ("invalid_budget", select(graph, ["sym:A.run"], 0, "review", [])),
        ("invalid_task", select(graph, ["sym:A.run"], 2000, "guess", [])),
        ("required_node_not_in_graph", select(graph, ["sym:A.run"], 2000, "review", ["sym:Ghost"])),
    ]
    for code, res in cases:
        codes = [e["code"] for e in res["errors"]]
        if code not in codes:
            return False, f"坏样本未触发 {code}: {codes}"
    return True, f"good=0 error；{len(cases)} 类坏样本逐类命中"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="选点配置 JSON 路径")
    ap.add_argument("--strict", action="store_true", help="存在 error 时退出 1")
    ap.add_argument("--json", action="store_true", help="输出 JSON 报告")
    ap.add_argument("--selfcheck", action="store_true", help="运行内置好/坏样本自检")
    args = ap.parse_args()
    if args.selfcheck:
        ok, msg = selfcheck()
        out = {"selfcheck": "PASS" if ok else "FAIL", "detail": msg}
        print(json.dumps(out, ensure_ascii=False, indent=2) if args.json else f"{out['selfcheck']}: {msg}")
        return 0 if ok else 1
    if not args.input:
        ap.error("需要 --input 或 --selfcheck")
    try:
        with open(args.input, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError) as e:
        print(json.dumps({"error": f"无法读取输入: {e}"}, ensure_ascii=False))
        return 1
    graph = cfg.get("graph")
    if isinstance(graph, str):
        import os
        candidates = [graph]
        if not os.path.isabs(graph):
            candidates.append(os.path.join(os.path.dirname(os.path.abspath(args.input)), graph))
        loaded = None
        last_err = None
        for p in candidates:
            try:
                with open(p, encoding="utf-8") as f:
                    loaded = json.load(f)
                break
            except (OSError, ValueError) as e:
                last_err = e
        if loaded is None:
            print(json.dumps({"error": f"无法读取图谱: {last_err}"}, ensure_ascii=False))
            return 1
        graph = loaded
    if not isinstance(graph, dict):
        print(json.dumps({"error": "缺少 graph 对象或图谱路径"}, ensure_ascii=False))
        return 1
    report = select(
        graph,
        cfg.get("targets", []),
        cfg.get("budget_chars", 1200),
        cfg.get("task", "review"),
        cfg.get("required", []),
        cfg.get("max_depth", 2),
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"selected={report['selected_nodes']}/{report['total_nodes']} "
              f"used={report['used_chars']}/{report['budget_chars']} errors={len(report['errors'])}")
        for x in report["selected"]:
            print(f"  + {x['id']} (d={x['depth']}, score={x['score']}) {x['reason']}")
        for x in report["dropped"]:
            print(f"  - {x['id']} {x['reason']}")
        for x in report["errors"]:
            print(f"  [ERROR {x['code']}] {x['message']}")
    return 1 if (args.strict and report["errors"]) else 0


if __name__ == "__main__":
    sys.exit(main())
