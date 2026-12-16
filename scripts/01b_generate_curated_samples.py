# scripts/01b_generate_curated_samples.py
"""
汇总 5 个模块的全部 8086 汇编样本，为非报错修复题自动从本地 rag_data/rag_index.db
检索匹配课程参考片段，并输出至 data/curated/all_samples.jsonl（供 02_build_dataset.py 全量 JWasm 校验）。
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "scripts"))

from rag_engine import LocalRAGEngine  # noqa: E402
from dataset_parts import (  # noqa: E402
    part1_labs_and_variants,
    part2_course_examples,
    part3_subroutines_macros_io_debug,
    part4_jwasm_bugfix_pairs,
    part5_extended_problems,
)


def main():
    rag = LocalRAGEngine(ROOT / "rag_data" / "rag_index.db")
    all_samples = []
    seen_ids = set()

    for mod in (
        part1_labs_and_variants,
        part2_course_examples,
        part3_subroutines_macros_io_debug,
        part4_jwasm_bugfix_pairs,
        part5_extended_problems,
    ):
        for s in mod.get_samples():
            sid = s["id"]
            if sid in seen_ids:
                raise ValueError(f"Duplicate sample id: {sid}")
            seen_ids.add(sid)

            # 为普通题检索本地 8086 RAG 上下文（排除 my_lab_asm，与运行时 GUI 完全一致）
            if not s.get("skip_rag") and not s.get("rag_context"):
                hits = rag.retrieve(s["instruction"], top_k=2, min_score=3.5)
                if hits:
                    s["rag_context"] = "\n".join(
                        f"- [{h['source_file']} · {h['location']}] {h['text'][:380]}"
                        for h in hits
                    )
            all_samples.append(s)

    out_path = ROOT / "data" / "curated" / "all_samples.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for s in all_samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    topic_cnt = Counter(s.get("topic", "unknown") for s in all_samples)
    grp_cnt = len({s.get("group_id", s["id"]) for s in all_samples})
    rag_cnt = sum(1 for s in all_samples if s.get("rag_context"))
    print(f"已生成 {len(all_samples)} 条精选 8086 样本 | 独立题组 {grp_cnt} 个 | 附带 RAG 片段 {rag_cnt} 条")
    print("主题分布:", dict(topic_cnt))


if __name__ == "__main__":
    main()
