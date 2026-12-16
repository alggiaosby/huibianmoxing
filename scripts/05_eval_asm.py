# scripts/05_eval_asm.py
"""
8086 汇编生成质量自动评测脚本：
1. 调用本机 127.0.0.1:<port> llama-server 批量对测试集生成汇编代码
2. 提取代码块并用 JWASM.EXE 实测一次可汇编率 (Assemble@1)
3. 可选开启 1 轮 JWasm 报错自动自修复，测量修复后可汇编率 (Assemble@Fix1)
"""
import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from asm_checker import check_asm_with_jwasm  # noqa: E402

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
from answering import prepare, payload, repair, extract_asm_code
from rag_engine import LocalRAGEngine, build_rag_db


def evaluation_index(root, samples, db):
    def read(name):
        return [json.loads(line) for line in (root / "data/sft" / name).read_text("utf8").splitlines() if line.strip()]
    held = samples + read("val.jsonl") + read("test_eval.jsonl")
    ids = {s["id"] for s in held}
    groups = {s.get("group_id", s["id"]) for s in held}
    allowed = {s["id"] for s in read("train.jsonl") if s["id"] not in ids
               and s.get("group_id", s["id"]) not in groups}
    chunks = root / "data/extracted/rag_chunks.jsonl"
    curated = root / "data/curated/all_samples.jsonl"
    if not chunks.exists() or not curated.exists():
        raise FileNotFoundError("请先提取课件并生成 all_samples.jsonl")
    build_rag_db(chunks, db, curated, allowed_ids=allowed)
    rag = LocalRAGEngine(db)
    def norm(code):
        return "".join(code.lower().split())
    answers = {norm(s["reference_code"] if "reference_code" in s else
                    extract_asm_code(s["messages"][-1]["content"])) for s in held
               if "reference_code" in s or "messages" in s}
    for d in rag.docs:
        if norm(d["text"]) in answers:
            raise ValueError("评测库命中保留集答案：" + d["source_file"])
    return rag


def call_llm(port, request, cfg):
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    body = payload(request, cfg)
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}
    )
    t0 = time.time()
    with NO_PROXY_OPENER.open(req, timeout=900) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = max(0.01, time.time() - t0)
    content = data["choices"][0]["message"]["content"]
    toks = data.get("usage", {}).get("completion_tokens", 0)
    return content, (toks / dt if toks else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test_file", default=str(ROOT / "data" / "sft" / "test_eval.jsonl"))
    ap.add_argument("--port", type=int, default=18080)
    ap.add_argument("--try_fix", action="store_true", help="汇编失败时是否自动将 JWasm 报错反馈给模型修复 1 次")
    ap.add_argument("--out", default=str(ROOT / "eval_asm_v11.json"))
    args = ap.parse_args()

    jwasm = ROOT / "tools" / "JWASM.EXE"
    samples = [json.loads(ln) for ln in Path(args.test_file).read_text(encoding="utf-8").splitlines() if ln.strip()]
    rows = []

    cfg = json.loads((ROOT / "app_config.json").read_text("utf8"))
    rag = evaluation_index(ROOT, samples, ROOT / "rag_data/rag_eval.db")
    for s in samples:
        request, sources = prepare(s["instruction"], rag)
        reply, tps = call_llm(args.port, request, cfg)
        code = extract_asm_code(reply)
        chk = check_asm_with_jwasm(code, jwasm)

        fix_ok = chk["ok"]
        fix_err = ""
        if (not chk["ok"]) and args.try_fix:
            fix_prompt = repair(s["instruction"], code, chk["message"])
            reply2, _ = call_llm(args.port, fix_prompt, cfg)
            chk2 = check_asm_with_jwasm(extract_asm_code(reply2), jwasm)
            fix_ok = chk2["ok"]
            fix_err = chk2["message"] if not fix_ok else ""

        rows.append({
            "id": s["id"],
            "sources": sources,
            "topic": s.get("topic"),
            "assemble_at_1": chk["ok"],
            "assemble_after_fix": fix_ok,
            "mode": chk["mode"],
            "tps": round(tps, 2),
            "err_1": "" if chk["ok"] else chk["message"][:300],
            "err_fix": fix_err[:300],
        })
        print(f"[{s['id']}] Pass@1={chk['ok']} AfterFix={fix_ok} ({round(tps,1)} tok/s)")

    n = max(1, len(rows))
    summary = {
        "total": len(rows),
        "assemble_at_1": round(sum(r["assemble_at_1"] for r in rows) / n, 4),
        "assemble_after_fix": round(sum(r["assemble_after_fix"] for r in rows) / n, 4),
        "avg_tps": round(sum(r["tps"] for r in rows) / n, 2),
        "details": rows,
    }
    Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n评测汇总: 总题数={len(rows)} | Assemble@1={summary['assemble_at_1']*100:.1f}% | 修复后={summary['assemble_after_fix']*100:.1f}% | 速度={summary['avg_tps']} tok/s")


if __name__ == "__main__":
    main()
