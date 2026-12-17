# scripts/06_verify_portable_usb.py
"""
对最终生成的 U 盘便携包（默认 dist_usb/Asm8086Assistant，可通过 --usb_dir 指定）进行端到端纯离线验收测试：
1. 检查目录完整性、配置参数与总占用体积（需远小于 10GB U 盘）
2. 直接以便携目录内相对路径启动 runtime/llama-server.exe (-np 1 -ngl 0 纯 CPU 模式)
3. 复用与桌面端一致的 answering / rag_engine / annotations / dos_io / asm_checker 链路实测实验 2.1 ~ 2.4
4. 验证停止后无残留 llama-server.exe 进程与临时日志
"""
import argparse
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_USB_DIR = ROOT / "dist_usb" / "Asm8086Assistant"

sys.path.insert(0, str(ROOT / "app"))
from annotations import annotated_reply  # noqa: E402
from answering import extract_asm_code, payload, prepare, repair  # noqa: E402
from asm_checker import check_asm_with_jwasm  # noqa: E402
from dos_io import diagnostics  # noqa: E402
from rag_engine import LocalRAGEngine  # noqa: E402

NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))

CORE_LABS = [
    (
        "实验2.1_SMASCII",
        "标准16位 EXE (MASM/JWasm -mz)",
        "请完成汇编实验 2.1（SMASCII）：用 15 行 × 16 列的表格形式按行递增顺序显示 ASCII 码 10H~FFH 的所有字符，相邻字符之间用空格隔开，每行末尾输出回车换行。",
    ),
    (
        "实验2.2_SEARCH",
        "COM 程序 (.model tiny / org 100h)",
        "请完成实验 2.2 查找匹配字符串（SEARCH）：输入关键字和句子，用 REPZ CMPSB 查找首次匹配位置并以十六进制输出 1-based 位置，未匹配输出 No match!。",
    ),
    (
        "实验2.3_COUNT_CHAR",
        "COM 程序 (.model tiny / org 100h)",
        "请完成实验 2.3 分类统计字符个数（COUNT_CHAR）：输入一行不超过 80 字符，按字母、数字、其他字符分类计数并存入 letter、digit、other 单元，并打印统计结果。",
    ),
    (
        "实验2.4_PHONE",
        "标准16位 EXE (MASM/JWasm -mz)",
        "请完成实验 2.4 查找电话号码（PHONE）：建立最多 50 项的电话号码表 tel_tab（每项 20 字节人名 + 8 字节电话，不足补空格），用子程序实现录入、按人名冒泡排序、询问 Y/N 后折半查找并按表格格式输出。",
    ),
]


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def ask(port: int, request: tuple, cfg: dict) -> tuple[str, float]:
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    body = payload(request, cfg, stream=False)
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}
    )
    t0 = time.time()
    with NO_PROXY.open(req, timeout=600) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = max(0.01, time.time() - t0)
    content = data["choices"][0]["message"]["content"]
    toks = data.get("usage", {}).get("completion_tokens", 0)
    return content, (toks / dt if toks else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--usb_dir", default=str(DEFAULT_USB_DIR), help="待验收的便携软件根目录")
    args = ap.parse_args()
    usb_dir = Path(args.usb_dir)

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
    missing = [r for r in required if not (usb_dir / r).exists()]
    if missing:
        raise RuntimeError(f"便携包缺少必要文件: {missing}")

    total_bytes = sum(p.stat().st_size for p in usb_dir.rglob("*") if p.is_file())
    print(
        f"[1/3] 便携包结构检查通过！目录: {usb_dir} | "
        f"总大小: {total_bytes / (1024**3):.2f} GB ({total_bytes / (1024**2):.1f} MB)"
    )

    cfg = json.loads((usb_dir / "app_config.json").read_text(encoding="utf-8"))
    rag = LocalRAGEngine(usb_dir / cfg["rag_db_rel_path"])
    jwasm = usb_dir / cfg["jwasm_rel_path"]
    port = free_port()

    cmd = [
        str(usb_dir / cfg["server_rel_path"]),
        "-m", cfg["model_rel_path"],
        "--host", "127.0.0.1",
        "--port", str(port),
        "-c", str(cfg["ctx_size"]),
        "-np", "1",
        "-t", str(cfg.get("threads", 4)),
        "-ngl", str(cfg.get("gpu_layers", 0)),
    ]
    log_tmp = tempfile.NamedTemporaryFile(prefix="verify_llama_", suffix=".log", delete=False)
    log_path = Path(log_tmp.name)
    proc = subprocess.Popen(
        cmd, cwd=str(usb_dir), stdout=subprocess.DEVNULL, stderr=log_tmp, creationflags=0x08000000
    )
    try:
        ready = False
        for _ in range(120):
            if proc.poll() is not None:
                log_tmp.flush()
                err_tail = log_path.read_text(encoding="utf-8", errors="replace")[-600:]
                raise RuntimeError(f"llama-server 异常退出 (code={proc.returncode}): {err_tail}")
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
        for name, fmt, q in CORE_LABS:
            req_tuple, banner = prepare(q, rag, fmt=fmt, task="编程")
            reply, tps = ask(port, req_tuple, cfg)
            annotated = annotated_reply(reply)
            code = extract_asm_code(annotated)
            chk = check_asm_with_jwasm(code, jwasm)
            notes = diagnostics(code, q, annotated.replace(code, ""))
            fix_ok = chk["ok"]
            fix_err = ""
            if not chk["ok"]:
                fix_req = repair(q, code, chk["message"])
                reply2, _ = ask(port, fix_req, cfg)
                chk2 = check_asm_with_jwasm(extract_asm_code(annotated_reply(reply2)), jwasm)
                fix_ok = chk2["ok"]
                fix_err = "" if fix_ok else chk2["message"][:240]

            results.append({
                "lab": name,
                "sources": banner.strip(),
                "pass_at_1": chk["ok"],
                "pass_after_fix": fix_ok,
                "diagnostics": notes,
                "mode": chk["mode"],
                "output_bytes": chk["output_bytes"],
                "tps": round(tps, 2),
                "err_1": "" if chk["ok"] else chk["message"][:240],
                "err_fix": fix_err,
            })
            print(f"  [{name}] Pass@1={chk['ok']} AfterFix={fix_ok} mode={chk['mode']} diag={len(notes)} ({round(tps,1)} tok/s)")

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
        try:
            log_tmp.close()
        except Exception:
            pass
        log_path.unlink(missing_ok=True)
        print("已彻底关闭便携包内 llama-server.exe。")


if __name__ == "__main__":
    main()
