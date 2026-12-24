#!/usr/bin/env python3
"""graph_manifest_gate.py — 代码知识图谱清单确定性质量门禁。

校验：节点 ID 唯一、必填字段、边端点可达、边解释与证据非空、边去重、meta 计数一致；
警告：孤儿节点、低置信度边占比过高（不阻断）。

用法:
    python3 graph_manifest_gate.py --input assets/graph-manifest.example.json --strict --json
    python3 graph_manifest_gate.py --selfcheck --json
"""
import argparse
import json
import re
import sys
from collections import Counter

ALLOWED_NODE_KINDS = {
    "file", "module", "package", "symbol", "table", "column",
    "schema_file", "config", "document",
}
ALLOWED_EDGE_KINDS = {
    "defines", "imports", "calls", "inherits", "reads_config",
    "references", "documents", "reexports",
}
ALLOWED_CONFIDENCE = {"high", "low", "unverified"}
EVIDENCE_RE = re.compile(r"^[^\s:]+:\d+(?:-\d+)?$")
ERROR_CODES = {
    "missing_meta", "meta_count_mismatch", "missing_nodes", "missing_edges",
    "duplicate_node_id", "invalid_node_kind", "node_missing_field",
    "duplicate_edge", "dangling_edge", "invalid_edge_kind",
    "unexplained_edge", "missing_evidence", "invalid_evidence_format",
    "invalid_confidence",
}
WARNING_CODES = {"orphan_node", "high_low_confidence_ratio"}


def estimate(path, explanation):
    if not isinstance(explanation, str):
        return 5
    return max(8, len(explanation.strip()))


def check(manifest):
    errors = []
    warnings = []
    if not isinstance(manifest, dict):
        return [{"code": "missing_meta", "message": "manifest 必须是 JSON 对象"}], []

    meta = manifest.get("meta")
    nodes = manifest.get("nodes")
    edges = manifest.get("edges")
    if not isinstance(meta, dict):
        errors.append({"code": "missing_meta", "message": "缺少 meta 对象"})
    if not isinstance(nodes, list):
        errors.append({"code": "missing_nodes", "message": "缺少 nodes 数组"})
        nodes = []
    if not isinstance(edges, list):
        errors.append({"code": "missing_edges", "message": "缺少 edges 数组"})
        edges = []
    if isinstance(meta, dict):
        for key, actual in (("node_count", len(nodes)), ("edge_count", len(edges))):
            if key in meta and meta[key] != actual:
                errors.append({
                    "code": "meta_count_mismatch",
                    "message": f"meta.{key}={meta[key]} 与实际 {actual} 不符",
                })

    seen_nodes = {}
    for i, n in enumerate(nodes):
        if not isinstance(n, dict):
            errors.append({"code": "node_missing_field", "message": f"nodes[{i}] 不是对象"})
            continue
        nid = n.get("id")
        if not isinstance(nid, str) or not nid.strip():
            errors.append({"code": "node_missing_field", "message": f"nodes[{i}] 缺少 id"})
            continue
        if nid in seen_nodes:
            errors.append({"code": "duplicate_node_id", "message": f"重复节点 id: {nid}"})
        seen_nodes[nid] = n
        if n.get("kind") not in ALLOWED_NODE_KINDS:
            errors.append({"code": "invalid_node_kind", "message": f"{nid} 的 kind 非法: {n.get('kind')}"})
        if not isinstance(n.get("path"), str) or not n["path"].strip():
            errors.append({"code": "node_missing_field", "message": f"{nid} 缺少 path"})

    seen_edges = set()
    degrees = Counter()
    low_count = 0
    for i, e in enumerate(edges):
        if not isinstance(e, dict):
            errors.append({"code": "missing_evidence", "message": f"edges[{i}] 不是对象"})
            continue
        src, dst, kind = e.get("from"), e.get("to"), e.get("kind")
        if src not in seen_nodes or dst not in seen_nodes:
            errors.append({"code": "dangling_edge", "message": f"edges[{i}] 端点不存在: {src} -> {dst}"})
        if kind not in ALLOWED_EDGE_KINDS:
            errors.append({"code": "invalid_edge_kind", "message": f"edges[{i}] kind 非法: {kind}"})
        sig = (src, dst, kind)
        if sig in seen_edges:
            errors.append({"code": "duplicate_edge", "message": f"重复边: {src} -> {dst} ({kind})"})
        seen_edges.add(sig)
        degrees[src] += 1
        degrees[dst] += 1
        exp = e.get("explanation")
        if not isinstance(exp, str) or len(exp.strip()) < 8:
            errors.append({"code": "unexplained_edge", "message": f"edges[{i}] 缺少有效 explanation"})
        ev = e.get("evidence")
        if not isinstance(ev, str) or not ev.strip():
            errors.append({"code": "missing_evidence", "message": f"edges[{i}] 缺少 evidence"})
        elif not EVIDENCE_RE.match(ev.strip()):
            errors.append({"code": "invalid_evidence_format", "message": f"edges[{i}] evidence 格式应为 path:line: {ev}"})
        conf = e.get("confidence", "high")
        if conf not in ALLOWED_CONFIDENCE:
            errors.append({"code": "invalid_confidence", "message": f"edges[{i}] confidence 非法: {conf}"})
        elif conf != "high":
            low_count += 1

    for nid in seen_nodes:
        if degrees[nid] == 0:
            warnings.append({"code": "orphan_node", "message": f"孤儿节点: {nid}"})
    if edges and low_count / len(edges) > 0.2:
        warnings.append({
            "code": "high_low_confidence_ratio",
            "message": f"低置信边占比 {low_count}/{len(edges)} 超过 20%",
        })
    return errors, warnings


def selfcheck():
    good = {
        "meta": {"repo_root": ".", "generated_at": "2026-12-24", "parser": "ast-v1",
                 "fingerprint_algorithm": "sha256", "node_count": 3, "edge_count": 2},
        "nodes": [
            {"id": "file:src/a.py", "kind": "file", "path": "src/a.py", "language": "python"},
            {"id": "sym:A.run", "kind": "symbol", "qualified_name": "A.run", "path": "src/a.py", "line": 10},
            {"id": "sym:B.call", "kind": "symbol", "qualified_name": "B.call", "path": "src/b.py", "line": 20},
        ],
        "edges": [
            {"from": "file:src/a.py", "to": "sym:A.run", "kind": "defines",
             "evidence": "src/a.py:10", "explanation": "A.run 在第 10 行定义", "confidence": "high"},
            {"from": "sym:B.call", "to": "sym:A.run", "kind": "calls",
             "evidence": "src/b.py:20", "explanation": "B.call 调用 A.run 完成请求分发", "confidence": "high"},
        ],
    }
    ge, _ = check(good)
    if ge:
        return False, f"good 样本误报: {ge}"

    def mutate(fn):
        import copy
        m = copy.deepcopy(good)
        fn(m)
        return m

    cases = [
        ("dangling_edge", lambda m: m["edges"][1].update({"to": "sym:Ghost"})),
        ("unexplained_edge", lambda m: m["edges"][0].update({"explanation": ""})),
        ("missing_evidence", lambda m: m["edges"][1].pop("evidence")),
        ("duplicate_edge", lambda m: m["edges"].append(dict(m["edges"][0]))),
        ("duplicate_node_id", lambda m: m["nodes"].append(dict(m["nodes"][0]))),
        ("meta_count_mismatch", lambda m: m["meta"].update({"edge_count": 99})),
        ("invalid_edge_kind", lambda m: m["edges"][0].update({"kind": "magic"})),
        ("invalid_node_kind", lambda m: m["nodes"][0].update({"kind": "magic"})),
        ("node_missing_field", lambda m: m["nodes"][0].pop("path")),
        ("invalid_evidence_format", lambda m: m["edges"][0].update({"evidence": "no-line"})),
        ("invalid_confidence", lambda m: m["edges"][0].update({"confidence": "certain"})),
        ("missing_meta", lambda m: m.pop("meta")),
    ]
    for code, fn in cases:
        errs, _ = check(mutate(fn))
        codes = [x["code"] for x in errs]
        if code not in codes:
            return False, f"坏样本未触发 {code}: {codes}"
    return True, f"good=0 error；{len(cases)} 类坏样本逐类命中"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", help="图谱清单 JSON 路径")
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
            manifest = json.load(f)
    except (OSError, ValueError) as e:
        print(json.dumps({"error": f"无法读取输入: {e}"}, ensure_ascii=False))
        return 1
    errors, warnings = check(manifest)
    report = {
        "input": args.input,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"errors={len(errors)} warnings={len(warnings)}")
        for x in errors + warnings:
            print(f"  [{x['code']}] {x['message']}")
    return 1 if (args.strict and errors) else 0


if __name__ == "__main__":
    sys.exit(main())
