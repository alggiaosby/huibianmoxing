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
SYSTEM_PROMPT = (
    "你是一名 16 位 8086 汇编语言（MASM / JWasm / DOSBox 0.74）课程离线编程助手。"
    "请严格遵守 16 位实模式 8086 指令规范：严禁使用 32 位寄存器（如 EAX/ESI）或非法间址（如 [CX]/[AX]）；"
    "合理初始化 DS/ES 段寄存器；使用 INT 21H（01H/02H/09H/0AH/4CH）进行 DOS 输入输出；"
    "字符串以 '$' 结尾；确保代码可由 JWasm/MASM 直接零错误汇编并在 DOSBox 0.74 运行。"
    "请先给出完整可汇编的 ```asm 代码块，再附上简短实现说明与 DOSBox/DEBUG 验证步骤。"
)


def call_llm(port: int, user_prompt: str, max_tokens: int = 1536) -> tuple[str, float]:
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    body = {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "top_p": 0.85,
        "top_k": 20,
        "repeat_penalty": 1.08,
        "max_tokens": max_tokens,
        "stream": False,
    }
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}
    )
    t0 = time.time()
    with NO_PROXY_OPENER.open(req, timeout=300) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = max(0.01, time.time() - t0)
    content = data["choices"][0]["message"]["content"]
    toks = data.get("usage", {}).get("completion_tokens", 0)
    return content, (toks / dt if toks else 0.0)


def extract_code(text: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    blocks = re.findall(r"```[a-zA-Z0-9_+-]*\r?\n(.*?)```", cleaned, flags=re.DOTALL)
    return max(blocks, key=len).strip() if blocks else cleaned.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test_file", default=str(ROOT / "data" / "sft" / "test_eval.jsonl"))
    ap.add_argument("--port", type=int, default=18080)
    ap.add_argument("--try_fix", action="store_true", help="汇编失败时是否自动将 JWasm 报错反馈给模型修复 1 次")
    ap.add_argument("--out", default=str(ROOT / "eval_asm_report.json"))
    args = ap.parse_args()

    jwasm = ROOT / "tools" / "JWASM.EXE"
    samples = [json.loads(ln) for ln in Path(args.test_file).read_text(encoding="utf-8").splitlines() if ln.strip()]
    rows = []

    for s in samples:
        if s.get("topic") == "jwasm_bugfix":
            prompt = s["instruction"].strip()
        elif s.get("rag_context"):
            prompt = (
                "【本地汇编课程参考资料（请遵守其中的实验要求与 DOS 调用规范，针对题目编写完整可汇编代码）】\n"
                f"{s['rag_context']}\n\n【实验题目】\n{s['instruction'].strip()}"
            )
        else:
            prompt = f"【实验题目】\n{s['instruction'].strip()}"
        reply, tps = call_llm(args.port, prompt)
        code = extract_code(reply)
        chk = check_asm_with_jwasm(code, jwasm)

        fix_ok = chk["ok"]
        fix_err = ""
        if (not chk["ok"]) and args.try_fix:
            fix_prompt = (
                f"【原实验题目】\n{s['instruction']}\n\n【上一次生成的 8086 汇编代码】\n```asm\n{code[:6000]}\n```\n\n"
                f"【JWasm 汇编器报错信息】\n{chk['message'][:1200]}\n\n"
                "请精准修复上述汇编错误，输出修正后的完整、可直接被 JWasm 零错误汇编的 ```asm 代码，并简述修改点。"
            )
            reply2, _ = call_llm(args.port, fix_prompt)
            chk2 = check_asm_with_jwasm(extract_code(reply2), jwasm)
            fix_ok = chk2["ok"]
            fix_err = chk2["message"] if not fix_ok else ""

        rows.append({
            "id": s["id"],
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
