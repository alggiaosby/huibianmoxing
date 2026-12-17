# scripts/01_extract_asm_materials.py
"""
无损提取与去重 8086 汇编课程资料：
1. 扫描 f:\汇编课件（只读）与 raw_materials/（转录 PDF 实验规范与个人实验代码/报告）
2. 自动跳过重复 PPT 版本与二进制垃圾文件，清洗网页下载残留的 <center>页面执行时间...</center>
3. 生成可追溯 data/manifest.json（含 SHA256）、data/extracted/rag_chunks.jsonl 与 ppt_asm_snippets.jsonl
"""
import argparse
import hashlib
import json
import os
import re
import struct
from pathlib import Path
from typing import List, Dict

import olefile
from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_COURSE_DIR = Path(os.environ.get("ASM_COURSE_DIR", r"f:\汇编课件"))
LOCAL_RAW_DIR = ROOT / "raw_materials"
OUT_DIR = ROOT / "data" / "extracted"
MANIFEST_PATH = ROOT / "data" / "manifest.json"

# 经核实存在完全重复或旧版覆盖的课件，避免 RAG 召回重复片段
SKIP_COURSE_FILES = {
    "汇编0919.ppt",      # 已有同名 .pptx
    "汇编0929.ppt",      # 已有同名 .pptx
    "汇编一b.ppt",       # 已有最新 汇编一b3.pptx
    "汇编一b2.ppt",      # 已有最新 汇编一b3.pptx
    "汇编一b3.ppt",      # 已有同名 .pptx
    "汇编1124(1).ppt",   # 与 汇编1124.ppt 重复
    "a1.txt",            # 二进制浮点数据文件，非文本
}

WEB_POLLUTION_RE = re.compile(r"<center>.*?</center>", flags=re.IGNORECASE | re.DOTALL)
ASM_HINT_RE = re.compile(
    r"\b(?:MOV|ADD|SUB|CMP|JMP|JZ|JNZ|LOOP|CALL|RET|PUSH|POP|INT\s+21H|SEGMENT|ASSUME|PROC|ENDP|DB|DW|EQU|LEA|REPZ|CMPSB|LODSB|STOSB)\b",
    flags=re.IGNORECASE,
)

CHUNK_SIZE = 520
CHUNK_OVERLAP = 80


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def read_text_clean(path: Path) -> str:
    raw = path.read_bytes()
    # 先切除课程网站附带的 UTF-8 尾巴（常拼接在 GBK 文件尾部）
    raw = re.sub(rb"<center>.*?</center>", b"", raw, flags=re.IGNORECASE | re.DOTALL)
    text = None
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw.decode("gb18030", errors="replace")
    text = WEB_POLLUTION_RE.sub("", text)
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def split_chunks(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    cleaned = "\n".join(lines)
    if not cleaned:
        return []
    chunks = []
    start = 0
    n = len(cleaned)
    while start < n:
        end = min(n, start + size)
        chunks.append(cleaned[start:end])
        if end == n:
            break
        start = max(0, end - overlap)
    return chunks


def extract_pptx(path: Path) -> List[Dict]:
    prs = Presentation(str(path))
    sections = []
    for idx, slide in enumerate(prs.slides, start=1):
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = shape.text_frame.text.strip()
                if t:
                    parts.append(t)
            if shape.has_table:
                for row in shape.table.rows:
                    row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                    if row_txt:
                        parts.append(row_txt)
        merged = "\n".join(parts).strip()
        if merged:
            sections.append({"location": f"幻灯片{idx}", "text": merged})
    return sections


def extract_legacy_ppt(path: Path) -> List[Dict]:
    """使用 olefile 递归解析旧版二进制 .ppt 中的 TextCharsAtom/TextBytesAtom。"""
    blocks = []
    with olefile.OleFileIO(str(path)) as ole:
        if not ole.exists("PowerPoint Document"):
            return []
        data = ole.openstream("PowerPoint Document").read()

    def walk(buf: bytes, start: int, end: int):
        pos = start
        while pos + 8 <= end:
            ver_inst, rtype, rlen = struct.unpack_from("<HHI", buf, pos)
            ver = ver_inst & 0x0F
            bstart = pos + 8
            bend = bstart + rlen
            if bend > end:
                break
            if ver == 0x0F:
                walk(buf, bstart, bend)
            elif rtype == 0x0FA0:
                t = buf[bstart:bend].decode("utf-16le", errors="ignore").strip()
                if t:
                    blocks.append(t)
            elif rtype == 0x0FA8:
                t = buf[bstart:bend].decode("latin1", errors="ignore").strip()
                if t:
                    blocks.append(t)
            pos = bend

    walk(data, 0, len(data))

    # 过滤母版占位符，每 5 个文本块聚合成一个逻辑页段
    filtered = []
    for b in blocks:
        b = b.replace("\r", "\n").strip()
        if not b or b == "*" or "单击此处编辑母版" in b or "演示文稿设计" in b:
            continue
        filtered.append(b)

    sections = []
    group_size = 5
    for i in range(0, len(filtered), group_size):
        seg = "\n".join(filtered[i : i + group_size]).strip()
        if seg:
            sections.append({"location": f"节选{(i // group_size) + 1}", "text": seg})
    return sections


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--course-dir", default=str(DEFAULT_COURSE_DIR), help="原始课件目录（也可通过 ASM_COURSE_DIR 环境变量指定）")
    args = ap.parse_args()
    course_dir = Path(args.course_dir)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    manifest = []
    rag_chunks = []
    asm_snippets = []
    chunk_seq = 0

    def add_chunks(source_label: str, sha: str, sections: List[Dict], category: str):
        nonlocal chunk_seq
        for sec in sections:
            txt = sec["text"]
            if len(ASM_HINT_RE.findall(txt)) >= 3 and category in ("slide_ppt", "slide_pptx"):
                asm_snippets.append({
                    "source_file": source_label,
                    "location": sec["location"],
                    "text": txt,
                })
            for piece in split_chunks(txt):
                chunk_seq += 1
                rag_chunks.append({
                    "chunk_id": f"c_{chunk_seq:05d}",
                    "category": category,
                    "source_file": source_label,
                    "source_sha256": sha[:12],
                    "location": sec["location"],
                    "text": piece,
                })

    # 1. 扫描原始课件目录（只读）
    if course_dir.exists():
        for p in sorted(course_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(course_dir).as_posix()
            ext = p.suffix.lower()
            sha = sha256_file(p)

            if p.name in SKIP_COURSE_FILES:
                manifest.append({"source": f"course/{rel}", "sha256": sha, "status": "skipped_duplicate_or_binary"})
                continue
            if ext == ".exe":
                manifest.append({"source": f"course/{rel}", "sha256": sha, "status": "tool_binary"})
                continue
            if ext == ".pdf":
                manifest.append({
                    "source": f"course/{rel}",
                    "sha256": sha,
                    "status": "scanned_pdf_manual_transcribed_ch2",
                    "note": "纯扫描版PDF，实验2.1~2.4已转录至 raw_materials/pdf_labs_2_1_to_2_4.md",
                })
                continue

            sections = []
            cat = "course_text"
            if ext == ".pptx":
                sections = extract_pptx(p)
                cat = "slide_pptx"
            elif ext == ".ppt":
                sections = extract_legacy_ppt(p)
                cat = "slide_ppt"
            elif ext in (".txt", ".asm", ".md"):
                txt = read_text_clean(p)
                if txt:
                    sections = [{"location": "全文", "text": txt}]
                cat = "course_asm" if ext == ".asm" else "course_text"

            manifest.append({
                "source": f"course/{rel}",
                "sha256": sha,
                "status": "extracted",
                "sections": len(sections),
            })
            add_chunks(f"汇编课件/{rel}", sha, sections, cat)

    # 2. 扫描本地 raw_materials/（PDF 转录实验题 + 个人实验报告与代码说明）
    for p in sorted(LOCAL_RAW_DIR.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(LOCAL_RAW_DIR).as_posix()
        ext = p.suffix.lower()
        sha = sha256_file(p)
        if ext in (".md", ".txt", ".asm"):
            txt = read_text_clean(p)
            cat = "lab_spec" if "pdf_labs" in p.name else ("my_lab_asm" if ext == ".asm" else "my_lab_guide")
            # 按二级标题切分 markdown 保留清晰小节名
            if ext == ".md":
                parts = re.split(r"(?m)^(?=##\s+)", txt)
                sections = []
                for idx, part in enumerate(parts, start=1):
                    part = part.strip()
                    if not part:
                        continue
                    first_line = part.splitlines()[0].lstrip("#").strip()[:40]
                    sections.append({"location": first_line or f"段落{idx}", "text": part})
            else:
                sections = [{"location": "完整源码", "text": txt}]
            manifest.append({
                "source": f"raw_materials/{rel}",
                "sha256": sha,
                "status": "extracted",
                "sections": len(sections),
            })
            add_chunks(rel, sha, sections, cat)

    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT_DIR / "rag_chunks.jsonl").open("w", encoding="utf-8") as f:
        for r in rag_chunks:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with (OUT_DIR / "ppt_asm_snippets.jsonl").open("w", encoding="utf-8") as f:
        for r in asm_snippets:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"提取完成：追踪文件 {len(manifest)} 份 | RAG 知识块 {len(rag_chunks)} 条 | 课件汇编片段 {len(asm_snippets)} 条")


if __name__ == "__main__":
    main()
