# app/asm_checker.py
"""
使用便携 JWASM.EXE 对 16 位 8086 MASM 汇编代码进行离线零报错汇编校验。
自动识别 .COM (org 100h / .model tiny -> JWASM -bin) 与 .EXE (SEGMENT / .MODEL SMALL -> JWASM -mz)。
"""
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List


def detect_target_mode(asm_code: str) -> str:
    lower = re.sub(r";[^\n]*", "", asm_code.lower())
    if re.search(r"\.model\s+tiny\b", lower) or re.search(r"\borg\s+100h\b", lower):
        return "COM"
    return "EXE"


def check_asm_with_jwasm(asm_code: str, jwasm_path: Path, timeout: int = 10) -> Dict:
    if not asm_code.strip():
        return dict(ok=False, mode="UNKNOWN", message="未找到完整汇编程序", errors=["empty"], output_bytes=0)
    if not jwasm_path.exists():
        return {
            "ok": False,
            "mode": "UNKNOWN",
            "message": f"找不到 JWASM.EXE：{jwasm_path}",
            "errors": [f"missing {jwasm_path}"],
            "output_bytes": 0,
        }

    mode = detect_target_mode(asm_code)
    flag = "-bin" if mode == "COM" else "-mz"
    out_ext = "TEST.COM" if mode == "COM" else "TEST.EXE"

    with tempfile.TemporaryDirectory(prefix="jwasm_chk_") as tmp:
        tmp_dir = Path(tmp)
        src_file = tmp_dir / "TEST.ASM"
        out_file = tmp_dir / out_ext
        # JWasm 兼容 ASCII/UTF-8 注释（去除 BOM 防止旧汇编器把 BOM 当非法字符）
        src_file.write_text(asm_code.lstrip("\ufeff"), encoding="utf-8")

        cmd = [str(jwasm_path), "-q", flag, f"-Fo={out_file}", str(src_file)]
        creationflags = 0x08000000 if os.name == "nt" else 0
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(tmp_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                creationflags=creationflags,
            )
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "mode": mode,
                "message": "JWasm 汇编超时",
                "errors": ["timeout"],
                "output_bytes": 0,
            }

        combined = "\n".join(x.strip() for x in (proc.stdout, proc.stderr) if x and x.strip())
        err_lines: List[str] = [
            ln for ln in combined.splitlines() if "error" in ln.lower() or "fatal" in ln.lower()
        ]
        ok = (proc.returncode == 0) and out_file.exists() and (out_file.stat().st_size > 0)
        size = out_file.stat().st_size if out_file.exists() else 0
        return {
            "ok": ok,
            "mode": mode,
            "message": combined or ("汇编通过，0 错误" if ok else f"退出码 {proc.returncode}"),
            "errors": err_lines,
            "output_bytes": size,
        }


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    jwasm = root / "tools" / "JWASM.EXE"
    labs_dir = root / "raw_materials" / "my_labs"
    for p in sorted(labs_dir.glob("*.ASM")):
        code = p.read_text(encoding="utf-8", errors="replace")
        res = check_asm_with_jwasm(code, jwasm)
        print(f"[{p.name}] ok={res['ok']} mode={res['mode']} size={res['output_bytes']}B | {res['message'][:120]}")
