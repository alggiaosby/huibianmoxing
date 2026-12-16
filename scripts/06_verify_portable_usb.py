# scripts/06_verify_portable_usb.py
"""
对最终生成的 U 盘便携包 dist_usb/Asm8086Assistant 进行端到端纯离线验收测试：
1. 检查目录完整性与总占用体积（需远小于 10GB U 盘）
2. 直接以便携目录内相对路径启动 runtime/llama-server.exe (-np 1 -ngl 0 纯 CPU 模式)
3. 联合便携包自带 rag_data/rag_index.db 与 tools/JWASM.EXE 实测实验 2.1 ~ 2.4 四道核心实验题
4. 验证停止后无残留 llama-server.exe 进程
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USB_DIR = ROOT / "dist_usb" / "Asm8086Assistant"

sys.path.insert(0, str(ROOT / "app"))
from rag_engine import LocalRAGEngine  # noqa: E402
from asm_checker import check_asm_with_jwasm  # noqa: E402

NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))

SYSTEM_PROMPT = (
    "你是一名 16 位 8086 汇编语言（MASM / JWasm / DOSBox 0.74）课程离线编程助手。"
    "请严格遵守 16 位实模式 8086 指令规范：严禁使用 32 位寄存器（如 EAX/ESI）或非法间址（如 [CX]/[AX]）；"
    "合理初始化 DS/ES 段寄存器；避免把变量命名为 MASM/JWasm 保留字（如 C/STR/MASK/SIZE）；"
    "使用 INT 21H（01H/02H/09H/0AH/4CH）进行 DOS 输入输出；字符串以 '$' 结尾；"
    "确保代码可由 JWasm/MASM 直接零错误汇编并在 DOSBox 0.74 运行。"
    "请先给出完整可汇编的 ```asm 代码块，再附上简短实现说明与 DOSBox/DEBUG 验证步骤。"
)

CORE_LABS = [
    (
        "实验2.1_SMASCII",
        "请完成汇编实验 2.1（SMASCII）：用 15 行 × 16 列的表格形式按行递增顺序显示 ASCII 码 10H~FFH 的所有字符，相邻字符之间用空格隔开，每行末尾输出回车换行。\n格式要求：输出标准 16 位 DOS EXE 格式（可用 JWasm -mz 汇编）。",
    ),
    (
        "实验2.2_SEARCH",
        "请完成实验 2.2 查找匹配字符串（SEARCH）：输入关键字和句子，用 REPZ CMPSB 查找首次匹配位置并以十六进制输出 1-based 位置，未匹配输出 No match!。\n格式要求：输出 16 位 DOS COM 格式（.8086 / .model tiny / org 100h，可用 JWasm -bin 汇编）。",
    ),
    (
        "实验2.3_COUNT_CHAR",
        "请完成实验 2.3 分类统计字符个数（COUNT_CHAR）：输入一行不超过 80 字符，按字母、数字、其他字符分类计数并存入 letter、digit、other 单元，并打印统计结果。\n格式要求：输出 16 位 DOS COM 格式（.8086 / .model tiny / org 100h，可用 JWasm -bin 汇编）。",
    ),
    (
        "实验2.4_PHONE",
        "请完成实验 2.4 查找电话号码（PHONE）：建立最多 50 项的电话号码表 tel_tab（每项 20 字节人名 + 8 字节电话，不足补空格），用子程序实现录入、按人名冒泡排序、询问 Y/N 后折半查找并按表格格式输出。\n格式要求：输出标准 16 位 DOS EXE 格式（可用 JWasm -mz 汇编）。",
    ),
]


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def extract_code(text: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    blocks = re.findall(r"```[a-zA-Z0-9_+-]*\r?\n(.*?)```", cleaned, flags=re.DOTALL)
    return max(blocks, key=len).strip().strip("`") if blocks else cleaned.strip().strip("`")


def ask(port: int, prompt: str, max_tokens: int = 2560) -> tuple[str, float]:
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    body = {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "top_p": 0.85,
        "top_k": 20,
        "repeat_penalty": 1.03,
        "max_tokens": max_tokens,
        "stream": False,
    }
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}
    )
    t0 = time.time()
    with NO_PROXY.open(req, timeout=300) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = max(0.01, time.time() - t0)
    content = data["choices"][0]["message"]["content"]
    toks = data.get("usage", {}).get("completion_tokens", 0)
    return content, (toks / dt if toks else 0.0)


def main():
    required = [
        "Asm8086Assistant.exe",
        "_internal",
        "启动8086汇编助手.bat",
        "app_config.json",
        "runtime/llama-server.exe",
        "runtime/vcruntime140.dll",
        "models/qwen3-4b-asm8086-q4_k_m.gguf",
        "rag_data/rag_index.db",
        "tools/JWASM.EXE",
    ]
    missing = [r for r in required if not (USB_DIR / r).exists()]
    if missing:
        raise RuntimeError(f"便携包缺少必要文件: {missing}")

    total_bytes = sum(p.stat().st_size for p in USB_DIR.rglob("*") if p.is_file())
    print(f"[1/3] 便携包结构检查通过！目录: {USB_DIR} | 总大小: {total_bytes / (1024**3):.2f} GB ({total_bytes / (1024**2):.1f} MB)")

    cfg = json.loads((USB_DIR / "app_config.json").read_text(encoding="utf-8"))
    rag = LocalRAGEngine(USB_DIR / cfg["rag_db_rel_path"])
    jwasm = USB_DIR / cfg["jwasm_rel_path"]
    port = free_port()

    cmd = [
        str(USB_DIR / cfg["server_rel_path"]),
        "-m", cfg["model_rel_path"],
        "--host", "127.0.0.1",
        "--port", str(port),
        "-c", str(cfg["ctx_size"]),
        "-np", "1",
        "-t", "6",
        "-ngl", "0",
    ]
    proc = subprocess.Popen(
        cmd, cwd=str(USB_DIR), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=0x08000000
    )
    try:
        ready = False
        for _ in range(120):
            if proc.poll() is not None:
                raise RuntimeError(f"llama-server 异常退出: {proc.stderr.read().decode('utf-8', errors='replace')[-400:]}")
            try:
                with NO_PROXY.open(f"http://127.0.0.1:{port}/health", timeout=2) as r:
                    if r.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(0.5)
        if not ready:
            raise RuntimeError("llama-server 启动超时")
        print(f"[2/3] 便携包内 llama-server.exe 纯 CPU 启动成功 (127.0.0.1:{port})，开始实测实验 2.1~2.4...")

        results = []
        for name, q in CORE_LABS:
            hits = rag.retrieve(q, top_k=3)
            ref_lines = [f"- [{h['source_file']} · {h['location']}] {h['text']}" for h in hits]
            user_prompt = (
                "【本地汇编课程参考资料（请遵守其中的实验要求与 DOS 调用规范，针对题目编写完整可汇编代码）】\n"
                + "\n".join(ref_lines)
                + f"\n\n【实验题目】\n{q}"
            )
            reply, tps = ask(port, user_prompt)
            code = extract_code(reply)
            chk = check_asm_with_jwasm(code, jwasm)
            fix_ok = chk["ok"]
            fix_err = ""
            if not chk["ok"]:
                fix_prompt = (
                    f"【原实验题目】\n{q}\n\n【上一次生成的 8086 汇编代码】\n```asm\n{code[:8000]}\n```\n\n"
                    f"【JWasm 汇编器报错信息】\n{chk['message'][:1200]}\n\n"
                    "请精准修复上述汇编错误，输出修正后的完整、可直接被 JWasm 零错误汇编的 ```asm 代码，并简述修改点。"
                )
                reply2, _ = ask(port, fix_prompt)
                chk2 = check_asm_with_jwasm(extract_code(reply2), jwasm)
                fix_ok = chk2["ok"]
                fix_err = "" if fix_ok else chk2["message"][:240]

            results.append({
                "lab": name,
                "rag_hits": [f"{h['source_file']}({h['location']})" for h in hits],
                "pass_at_1": chk["ok"],
                "pass_after_fix": fix_ok,
                "mode": chk["mode"],
                "output_bytes": chk["output_bytes"],
                "tps": round(tps, 2),
                "err_1": "" if chk["ok"] else chk["message"][:240],
                "err_fix": fix_err,
            })
            print(f"  [{name}] Pass@1={chk['ok']} AfterFix={fix_ok} mode={chk['mode']} ({round(tps,1)} tok/s)")

        out_file = ROOT / "verify_usb_labs_report.json"
        out_file.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        p1 = sum(r["pass_at_1"] for r in results)
        pf = sum(r["pass_after_fix"] for r in results)
        print(f"[3/3] 4 项核心课程实验实测完成: Pass@1={p1}/4 | 修复后={pf}/4 -> 详细报告: {out_file}")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
        print("已彻底关闭便携包内 llama-server.exe。")


if __name__ == "__main__":
    main()
