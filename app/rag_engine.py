# app/rag_engine.py
"""
纯离线、零第三方依赖的 8086 汇编 BM25 本地检索引擎。
仅依赖 Python 标准库 (sqlite3/re/math/json)，打包体积极小且避免 SQLite FTS5 对特殊汇编符号报错。
"""
import json
import math
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import List, Dict

# 优先保留 8086 汇编常见词元：实验编号(2.1~2.4)、INT 21H、段:偏移(DS:SI)、十六进制(0AH/21H)、寄存器与标识符
ASM_TOKEN_RE = re.compile(
    r"int\s+21h|int\s+10h|int\s+16h|[cdes]s:[a-z0-9_]+|\b\d+\.\d+\b|\b[0-9][0-9a-f]*h\b|[A-Za-z_][A-Za-z0-9_]*|\d+",
    flags=re.IGNORECASE,
)
CJK_RE = re.compile(r"[\u4e00-\u9fff]+")

# 适度提高教材实验规范权重，避免被长段基础概念淹没
CATEGORY_BOOST = {
    "lab_spec": 1.35,
    "my_lab_guide": 1.10,
    "slide_pptx": 1.05,
    "slide_ppt": 1.05,
    "course_text": 1.00,
    "course_asm": 1.00,
    "my_lab_asm": 0.90,  # 防止 RAG 直接整段复制源码，引导模型按规范编写
}


def tokenize(text: str) -> List[str]:
    tokens = [re.sub(r"\s+", " ", m.group(0).lower()) for m in ASM_TOKEN_RE.finditer(text)]
    for seg in CJK_RE.findall(text):
        tokens.extend(list(seg))
        for i in range(len(seg) - 1):
            tokens.append(seg[i : i + 2])
    return tokens


def build_rag_db(chunks_jsonl: Path, db_path: Path) -> int:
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
    with chunks_jsonl.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            toks = tokenize(f"{row.get('source_file', '')} {row.get('location', '')}\n{row['text']}")
            if not toks:
                continue
            tf = dict(Counter(toks))
            cur.execute(
                "INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    row["chunk_id"],
                    row.get("category", "course_text"),
                    row["source_file"],
                    row["location"],
                    row["text"],
                    len(toks),
                    json.dumps(tf, ensure_ascii=False),
                ),
            )
            count += 1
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

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        min_score: float = 2.0,
        exclude_categories: tuple = ("my_lab_asm",),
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
            if doc["category"] in exclude_categories:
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
            score *= CATEGORY_BOOST.get(doc["category"], 1.0)
            if score >= min_score:
                scored.append((score, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "score": round(s, 2),
                "category": d["category"],
                "source_file": d["source_file"],
                "location": d["location"],
                "text": d["text"],
            }
            for s, d in scored[:top_k]
        ]


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    n = build_rag_db(root / "data" / "extracted" / "rag_chunks.jsonl", root / "rag_data" / "rag_index.db")
    print(f"离线 8086 RAG 索引构建完成：{n} 条切块 -> {root / 'rag_data' / 'rag_index.db'}")
    eng = LocalRAGEngine(root / "rag_data" / "rag_index.db")
    for q in [
        "实验2.1 用表格形式显示ASCII字符 10H到100H",
        "实验2.2 查找匹配字符串 REPZ CMPSB 输出十六进制位置",
        "实验2.3 分类统计字母数字其他字符存入letter digit other",
        "实验2.4 查找电话号码 tel_tab 排序与子程序",
    ]:
        hits = eng.retrieve(q, top_k=2)
        print(f"\n[Query] {q}")
        for h in hits:
            print(f"  ({h['score']}) [{h['category']}] {h['source_file']} · {h['location']} -> {h['text'][:80].replace(chr(10), ' ')}...")
