# scripts/prepare_github_release.py
"""
准备 GitHub Release v1.0.0 上传资产（解决 2.33 GiB GGUF 超过 GitHub 单文件 2 GiB 限制的问题）：
1. 将 work_models/gguf/qwen3-4b-asm8086-q4_k_m.gguf 无损切分为 2 个 < 2 GiB 的分卷：
   - qwen3-4b-asm8086-q4_k_m.gguf.part1 (1.50 GB / 1.40 GiB)
   - qwen3-4b-asm8086-q4_k_m.gguf.part2 (~0.99 GB / 0.93 GiB)
2. 验证分卷合并后的 SHA256 与原始模型 100% 一致
3. 生成一键合并并校验脚本 merge_model.bat 与 SHA256SUMS.txt
4. 将 dist_usb/Asm8086Assistant 除大模型外的全部离线运行框架打包为 Asm8086Assistant-portable-shell-win64.zip
"""
import argparse
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "work_models" / "gguf" / "qwen3-4b-asm8086-q4_k_m.gguf"
USB_DIR = ROOT / "dist_usb" / "Asm8086Assistant"
REL_DIR = ROOT / "release_v1.0.0"

PART1_SIZE = 1_500_000_000  # 1.50 GB (~1.40 GiB, safely under GitHub Release 2 GiB limit)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(blk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--shell-only",
        action="store_true",
        help="仅重建便携运行壳 zip 并更新 SHA256SUMS.txt（保留现有 2.33 GiB GGUF 分卷不动）",
    )
    args = parser.parse_args()

    assert MODEL_PATH.exists(), f"未找到模型文件: {MODEL_PATH}"
    assert USB_DIR.exists(), f"未找到便携目录: {USB_DIR}"

    REL_DIR.mkdir(parents=True, exist_ok=True)
    p1 = REL_DIR / f"{MODEL_PATH.name}.part1"
    p2 = REL_DIR / f"{MODEL_PATH.name}.part2"
    sums_path = REL_DIR / "SHA256SUMS.txt"

    if args.shell_only and p1.exists() and p2.exists() and sums_path.exists():
        assert p1.stat().st_size + p2.stat().st_size == MODEL_PATH.stat().st_size, "现有分卷大小与 GGUF 不匹配！"
        existing = {}
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) == 2:
                existing[parts[1]] = parts[0]
        orig_sha = existing[MODEL_PATH.name]
        p1_sha = existing[p1.name]
        p2_sha = existing[p2.name]
        print("1/4 [--shell-only] 保留现有 GGUF 分卷与 merge_model.bat（SHA256 保持不变）...")
    else:
        print("1/4 计算原始 GGUF SHA256 并无损切分为 2 个分卷...")
        orig_h = hashlib.sha256()
        p1_h = hashlib.sha256()
        p2_h = hashlib.sha256()

        written = 0
        with MODEL_PATH.open("rb") as src, p1.open("wb") as f1, p2.open("wb") as f2:
            while True:
                chunk = src.read(4 * 1024 * 1024)
                if not chunk:
                    break
                orig_h.update(chunk)
                if written + len(chunk) <= PART1_SIZE:
                    f1.write(chunk)
                    p1_h.update(chunk)
                    written += len(chunk)
                elif written < PART1_SIZE:
                    cut = PART1_SIZE - written
                    f1.write(chunk[:cut])
                    p1_h.update(chunk[:cut])
                    f2.write(chunk[cut:])
                    p2_h.update(chunk[cut:])
                    written += len(chunk)
                else:
                    f2.write(chunk)
                    p2_h.update(chunk)
                    written += len(chunk)

        orig_sha = orig_h.hexdigest()
        p1_sha = p1_h.hexdigest()
        p2_sha = p2_h.hexdigest()

        # 校验分卷总字节数与拼接哈希
        assert p1.stat().st_size + p2.stat().st_size == MODEL_PATH.stat().st_size
        re_h = hashlib.sha256()
        for part in (p1, p2):
            with part.open("rb") as pf:
                for blk in iter(lambda: pf.read(4 * 1024 * 1024), b""):
                    re_h.update(blk)
        assert re_h.hexdigest() == orig_sha, "分卷回拼 SHA256 校验不一致！"
        print(
            f"  分卷校验 100% 一致!\n"
            f"  part1: {p1.stat().st_size / (1024**3):.3f} GiB\n"
            f"  part2: {p2.stat().st_size / (1024**3):.3f} GiB\n"
            f"  GGUF SHA256: {orig_sha}"
        )

    print("2/4 打包便携运行壳 (不含 GGUF 模型) -> Asm8086Assistant-portable-shell-win64.zip ...")
    shell_zip = REL_DIR / "Asm8086Assistant-portable-shell-win64.zip"
    with zipfile.ZipFile(shell_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for item in sorted(USB_DIR.rglob("*")):
            if item.is_dir():
                continue
            if item.suffix.lower() == ".gguf":
                continue
            rel = item.relative_to(USB_DIR.parent)
            zf.write(item, arcname=rel.as_posix())
    shell_sha = sha256_file(shell_zip)
    print(f"  shell zip 大小: {shell_zip.stat().st_size / (1024**2):.1f} MB | SHA256: {shell_sha}")

    if not (args.shell_only and (REL_DIR / "merge_model.bat").exists()):
        print("3/4 生成一键合并与校验脚本 merge_model.bat ...")
        bat_text = (
            "@echo off\r\n"
            "chcp 65001 >nul\r\n"
            "cd /d \"%~dp0\"\r\n"
            "setlocal\r\n"
            "set OUT=qwen3-4b-asm8086-q4_k_m.gguf\r\n"
            f"set EXPECT={orig_sha}\r\n"
            "if not exist \"%OUT%.part1\" (echo [错误] 缺少 %OUT%.part1 & pause & exit /b 1)\r\n"
            "if not exist \"%OUT%.part2\" (echo [错误] 缺少 %OUT%.part2 & pause & exit /b 1)\r\n"
            "echo 正在无损合并 %OUT% ...\r\n"
            "copy /b \"%OUT%.part1\"+\"%OUT%.part2\" \"%OUT%\" >nul\r\n"
            "if errorlevel 1 (echo [错误] 合并失败 & pause & exit /b 1)\r\n"
            "echo 正在校验 SHA256 ...\r\n"
            "for /f \"skip=1 tokens=1\" %%A in ('certutil -hashfile \"%OUT%\" SHA256') do (\r\n"
            "    if not defined ACTUAL set ACTUAL=%%A\r\n"
            ")\r\n"
            "if /i \"%ACTUAL%\"==\"%EXPECT%\" (\r\n"
            "    echo [通过] SHA256 校验一致！\r\n"
            "    if exist \"Asm8086Assistant\\models\" (\r\n"
            "        move /y \"%OUT%\" \"Asm8086Assistant\\models\\%OUT%\" >nul\r\n"
            "        echo 已自动移动到 Asm8086Assistant\\models\\%OUT%，可直接双击 启动8086汇编助手.bat！\r\n"
            "    ) else (\r\n"
            "        echo 请将 %OUT% 放入 Asm8086Assistant\\models\\ 目录后运行。\r\n"
            "    )\r\n"
            ") else (\r\n"
            "    echo [校验失败] 期望: %EXPECT%\r\n"
            "    echo [校验失败] 实际: %ACTUAL%\r\n"
            ")\r\n"
            "pause\r\n"
        )
        (REL_DIR / "merge_model.bat").write_text(bat_text, encoding="utf-8")
    else:
        print("3/4 [--shell-only] 跳过 merge_model.bat（无变化）")

    print("4/4 更新 SHA256SUMS.txt ...")
    sums = (
        f"{orig_sha}  {MODEL_PATH.name}\n"
        f"{p1_sha}  {p1.name}\n"
        f"{p2_sha}  {p2.name}\n"
        f"{shell_sha}  {shell_zip.name}\n"
    )
    sums_path.write_text(sums, encoding="utf-8")
    print(f"Release v1.0.0 资产更新完成 -> {REL_DIR}")


if __name__ == "__main__":
    main()
