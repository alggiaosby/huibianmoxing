# app/rag_engine.py
"""
纯离线、零第三方依赖的 8086 汇编混合 BM25 本地检索引擎：
1. 索引去重后的课程课件/扫描教材规范（rag_chunks.jsonl）
2. 索引全部经 JWASM.EXE 0 错误实测通过的 8086 汇编参考实现（data/curated/all_samples.jsonl）
3. 推理时通过 retrieve_hybrid() 同时召回「1 条最相关课程规范 + 1 条最相近的已验证 8086 范例代码」，
   既避免 4B 小模型脱离代码范式陷入循环展开死循环，又引导模型严格按用户题目细节改写。
"""
import json
import math
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

# 优先保留 8086 汇编常见词元：实验编号(2.1~2.4)、INT 21H、段:偏移(DS:SI)、十六进制(0AH/21H)、寄存器与标识符
ASM_TOKEN_RE = re.compile(
    r"int\s+21h|int\s+10h|int\s+16h|[cdes]s:[a-z0-9_]+|\b\d+\.\d+\b|\b[0-9][0-9a-f]*h\b|[A-Za-z_][A-Za-z0-9_]*|\d+",
    flags=re.IGNORECASE,
)
CJK_RE = re.compile(r"[\u4e00-\u9fff]+")

# 通用编程题干样板词（用于过滤无关串题，避免仅因都含 INT 21H / 0AH / 字符串而误召回 SEARCH 等实验）
GENERIC_QUERY_TERMS = {
    "什么", "怎么", "如何", "解释", "区别", "一个", "程序", "编写", "汇编", "8086", "16",
    "exe", "com", "dos", "masm", "jwasm", "dosbox", "完整", "代码", "数据段", "代码段",
    "堆栈段", "栈段", "包含", "要求", "使用", "实现", "输出", "显示", "输入", "键盘",
    "屏幕", "屏幕上", "回车", "结束", "返回", "结果", "十进制", "字符", "字符串", "一串",
    "一行", "注释", "关键", "指令", "添加", "缓冲区", "与母题", "母题", "一样", "最后",
    "形式", "其中", "所有", "语言", "实模式", "格式", "int 21h", "21h", "0ah", "ah",
    "09h", "02h", "01h", "4ch", "16位",
}

# 未显式指明“实验 2.x”时，各实验规范被召回所需的领域主题词（防止仅靠通用 DOS I/O 样板词误召回）
LAB_SPEC_GATES = {
    "实验 2.1": {"ascii", "smascii", "10h", "ffh", "100h", "表格", "15行", "16列"},
    "实验 2.2": {"search", "查找", "匹配", "子串", "关键字", "cmpsb", "repz", "repe", "no match"},
    "实验 2.3": {"count_char", "letter", "digit", "other", "分类", "统计", "计数", "个数", "元音", "单词", "频率", "字母", "数字"},
    "实验 2.4": {"phone", "tel_tab", "电话", "号码", "人名", "冒泡", "排序", "折半", "二分", "通讯录", "电话簿"},
}
CATEGORY_BOOST = {
    "lab_spec": 1.35,
    "verified_asm_ref": 1.25,
    "my_lab_guide": 1.05,
    "slide_pptx": 1.05,
    "slide_ppt": 1.05,
    "course_text": 1.00,
    "course_asm": 1.00,
    "my_lab_asm": 0.90,
}


def _public_doc(doc: Dict, score: float) -> Dict:
    return {
        "score": round(score, 2),
        "category": doc["category"],
        "source_file": doc["source_file"],
        "location": doc["location"],
        "text": doc["text"],
    }


def tokenize(text: str) -> List[str]:
    tokens = [re.sub(r"\s+", " ", m.group(0).lower()) for m in ASM_TOKEN_RE.finditer(text)]
    for seg in CJK_RE.findall(text):
        tokens.extend(list(seg))
        for i in range(len(seg) - 1):
            tokens.append(seg[i : i + 2])
    return tokens


def build_rag_db(chunks_jsonl: Path, db_path: Path, curated_jsonl: Path | None = None, *, allowed_ids=None) -> int:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE chunks (
            chunk_id TEXT PRIMARY KEY,
            category TEXT,
            source_file TEXT,
            location TEXT,
            text TEXT,
            doc_len INTEGER,
            tf_json TEXT
        )
        """
    )
    count = 0

    def insert_doc(cid: str, cat: str, sfile: str, loc: str, index_text: str, stored_text: str):
        nonlocal count
        toks = tokenize(index_text)
        if not toks:
            return
        tf = dict(Counter(toks))
        cur.execute(
            "INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?, ?)",
            (cid, cat, sfile, loc, stored_text, len(toks), json.dumps(tf, ensure_ascii=False)),
        )
        count += 1

    # 1. 索引课件/教材/实验说明文本块
    if chunks_jsonl.exists():
        with chunks_jsonl.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                idx_txt = f"{row.get('source_file', '')} {row.get('location', '')}\n{row['text']}"
                insert_doc(
                    row["chunk_id"],
                    row.get("category", "course_text"),
                    row["source_file"],
                    row["location"],
                    idx_txt,
                    row["text"],
                )

    # 2. 索引经 JWASM.EXE 0 错误校验通过的 8086 参考实现（排除报错修复类）
    if curated_jsonl and curated_jsonl.exists():
        with curated_jsonl.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                s = json.loads(line)
                if allowed_ids is not None and s["id"] not in allowed_ids:
                    continue
                if s.get("topic") == "jwasm_bugfix":
                    continue
                ref_code = (s.get("reference_code") or "").strip()
                if not ref_code:
                    continue
                # 仅以题目描述、主题、来源与前若干指令作索引词，避免长代码稀释题目关键词 TF-IDF
                idx_txt = f"{s.get('topic', '')} {s['instruction']}\n{ref_code[:400]}"
                insert_doc(
                    f"ref::{s['id']}",
                    "verified_asm_ref",
                    f"已校验范例/{s['id']}",
                    s.get("topic", "asm8086"),
                    idx_txt,
                    ref_code,
                )

    conn.commit()
    conn.close()
    return count


class LocalRAGEngine:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.docs: List[Dict] = []
        self.df: Counter = Counter()
        self.avgdl: float = 1.0
        if db_path.exists():
            self._load()

    def _load(self):
        conn = sqlite3.connect(str(self.db_path))
        rows = conn.execute(
            "SELECT chunk_id, category, source_file, location, text, doc_len, tf_json FROM chunks"
        ).fetchall()
        conn.close()
        total_len = 0
        for cid, cat, sfile, loc, text, dlen, tf_json in rows:
            tf = json.loads(tf_json)
            self.docs.append({
                "chunk_id": cid,
                "category": cat,
                "source_file": sfile,
                "location": loc,
                "text": text,
                "doc_len": dlen,
                "tf": tf,
            })
            total_len += dlen
            for term in tf.keys():
                self.df[term] += 1
        self.avgdl = (total_len / len(self.docs)) if self.docs else 1.0

    def _score_docs(
        self,
        query: str,
        min_score: float = 2.0,
        include_categories: tuple | None = None,
        exclude_categories: tuple = (),
        doc_filter=None,
    ) -> List[Dict]:
        if not self.docs:
            return []
        q_terms = set(tokenize(query))
        if not q_terms:
            return []
        n_docs = len(self.docs)
        k1, b = 1.5, 0.75
        scored = []
        for doc in self.docs:
            cat = doc["category"]
            if include_categories is not None and cat not in include_categories:
                continue
            if cat in exclude_categories:
                continue
            if doc_filter is not None and not doc_filter(doc):
                continue
            score = 0.0
            dl = doc["doc_len"]
            tf_map = doc["tf"]
            for t in q_terms:
                f = tf_map.get(t, 0)
                if f == 0:
                    continue
                df = self.df[t]
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                score += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / self.avgdl))
            score *= CATEGORY_BOOST.get(cat, 1.0)
            if score >= min_score:
                scored.append((score, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [_public_doc(d, s) for s, d in scored]

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        min_score: float = 2.0,
        exclude_categories: tuple = ("my_lab_asm", "verified_asm_ref"),
        doc_filter=None,
    ) -> List[Dict]:
        return self._score_docs(
            query,
            min_score=min_score,
            exclude_categories=exclude_categories,
            doc_filter=doc_filter,
        )[:top_k]

    def retrieve_hybrid(
        self,
        query: str,
        spec_k: int = 1,
        code_k: int = 1,
        min_spec_score: float = 3.5,
        min_code_score: float = 4.5,
        max_code_chars: int = 5500,
        prefer_fmt: str = "",
    ) -> Tuple[List[Dict], List[Dict]]:
        """返回 (课程规范命中列表, 最相近的已验证8086代码范例列表)。"""
        from dos_io import single_case
        if single_case(query) and not re.search(r"实验\s*2[.．][1-4]", query):
            # Full-string search and toggle examples have different I/O contracts.
            return [], []
        lab = re.search(r"实验\s*2[.．]([1-4])(?!\d)", query)
        if lab:
            n = lab[1]
            specs = [d for d in self.docs if d["category"] == "lab_spec"
                     and d["location"].startswith("实验 2."+n)]
            codes = [d for d in self.docs if d["chunk_id"].startswith("ref::lab2"+n+"_orig")
                     and len(d["text"]) <= max_code_chars]
            if not codes:
                codes = [d for d in self.docs if d["chunk_id"].startswith("ref::lab2"+n+"_var")
                         and len(d["text"]) <= max_code_chars]
            fmt_hint = (prefer_fmt + " " + query).upper()
            want_com = bool(re.search(r"(?<![A-Z])COM(?![A-Z])", fmt_hint))
            want_exe = bool(re.search(r"(?<![A-Z])EXE(?![A-Z])", fmt_hint)) and not want_com
            if want_com:
                codes.sort(key=lambda d: "_com" not in d["chunk_id"])
            elif want_exe:
                codes.sort(key=lambda d: "_com" in d["chunk_id"])
            return ([_public_doc(d, 100.0) for d in specs[:spec_k]],
                    [_public_doc(d, 100.0) for d in codes[:code_k]])

        raw_tokens = set(tokenize(query))
        terms = {t for t in raw_tokens if len(t) > 1 and t not in GENERIC_QUERY_TERMS}
        # 仅在非编程问答（code_k == 0）时使用指令/标志强锚点；编程题优先按题目内容词匹配
        anchors = (
            raw_tokens & {"mov", "lea", "cf", "of", "int 21h", "0ah", "09h", "div", "idiv", "push", "pop"}
            if code_k == 0
            else set()
        )
        q_lower = query.lower()

        def lab_gate_ok(doc: Dict) -> bool:
            if doc["category"] != "lab_spec":
                return True
            loc = doc.get("location", "")
            for prefix, gate_words in LAB_SPEC_GATES.items():
                if loc.startswith(prefix):
                    return any(
                        (w in raw_tokens if w.isascii() and " " not in w else w in q_lower)
                        for w in gate_words
                    )
            return True

        def relevant(doc: Dict) -> bool:
            if not lab_gate_ok(doc):
                return False
            doc_tokens = doc["tf"].keys()
            if anchors:
                return anchors <= doc_tokens
            if terms:
                return bool(terms & doc_tokens)
            return bool(raw_tokens & doc_tokens)

        specs = self.retrieve(
            query,
            top_k=spec_k,
            min_score=min_spec_score,
            doc_filter=relevant,
        ) if spec_k > 0 else []
        codes = []
        if code_k > 0:
            codes = self._score_docs(
                query,
                min_score=min_code_score,
                include_categories=("verified_asm_ref",),
                doc_filter=lambda d: len(d["text"]) <= max_code_chars and relevant(d),
            )[:code_k]
        return specs, codes


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    curated = root / "data" / "curated" / "all_samples.jsonl"
    n = build_rag_db(
        root / "data" / "extracted" / "rag_chunks.jsonl",
        root / "rag_data" / "rag_index.db",
        curated_jsonl=curated if curated.exists() else None,
    )
    print(f"离线 8086 混合 RAG 索引构建完成：{n} 条切块 -> {root / 'rag_data' / 'rag_index.db'}")
    eng = LocalRAGEngine(root / "rag_data" / "rag_index.db")
    for q in [
        "用表格形式显示 ASCII 字符 SMASCII，按 15 行 ×16 列显示 10H—100H，相邻字符用 00H 隔开",
        "实验2.2 查找匹配字符串 REPZ CMPSB 输出十六进制位置",
        "实验2.3 分类统计字母数字其他字符存入letter digit other",
        "判断输入的年份是否为闰年",
    ]:
        specs, codes = eng.retrieve_hybrid(q)
        print(f"\n[Query] {q}")
        for h in specs:
            print(f"  SPEC ({h['score']}) {h['source_file']} · {h['location']}")
        for c in codes:
            print(f"  CODE ({c['score']}) {c['source_file']} ({len(c['text'])} chars)")
