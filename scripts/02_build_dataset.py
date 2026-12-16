# scripts/02_build_dataset.py
"""
构建可追溯的 8086 汇编 SFT 数据集（并打包一键上传 Google Colab 的压缩包）：
1. 读取 data/curated/all_samples.jsonl
2. 每条样本强制经过 tools/JWASM.EXE 真实汇编检查（0 错误才放行）
3. 保留核心课程实验原题在训练集，其余按 group_id 严格分组切分 train / val / test_eval，杜绝同题变体泄漏
4. 输出 data/sft/{train,val,test_eval,dataset_summary}.jsonl/json 与 colab_upload/asm8086_colab_bundle.zip
"""
import argparse
import json
import random
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from asm_checker import check_asm_with_jwasm  # noqa: E402

SYSTEM_PROMPT = (
    "你是一名 16 位 8086 汇编语言（MASM / JWasm / DOSBox 0.74）课程离线编程助手。"
    "请严格遵守 16 位实模式 8086 指令规范：严禁使用 32 位寄存器（如 EAX/ESI）或非法间址（如 [CX]/[AX]）；"
    "合理初始化 DS/ES 段寄存器；使用 INT 21H（01H/02H/09H/0AH/4CH）进行 DOS 输入输出；"
    "字符串以 '$' 结尾；确保代码可由 JWasm/MASM 直接零错误汇编并在 DOSBox 0.74 运行。"
    "请先给出完整可汇编的 ```asm 代码块，再附上简短实现说明与 DOSBox/DEBUG 验证步骤。"
)

# 强制归入训练集的核心课程实验组（确保模型扎实掌握你的 4 个必做实验 + 课件例 2.1）
CORE_TRAIN_GROUPS = {
    "lab21_smascii",
    "lab22_search",
    "lab23_count_char",
    "lab24_phonebook",
    "course_ex21_stock_lookup",
}


def format_sft_record(sample: dict, include_rag: bool) -> dict:
    user_parts = []
    rag_ctx = (sample.get("rag_context") or "").strip()
    if include_rag and rag_ctx:
        user_parts.append(
            "【本地汇编课程参考资料（请遵守其中的实验要求与 DOS 调用规范，针对题目编写完整可汇编代码）】\n"
            f"{rag_ctx}\n"
        )
    if sample.get("topic") == "jwasm_bugfix":
        user_parts.append(sample["instruction"].strip())
    else:
        user_parts.append(f"【实验题目】\n{sample['instruction'].strip()}")

    assistant_text = (
        f"```asm\n{sample['reference_code'].strip()}\n```\n\n"
        f"### 简要说明\n{sample.get('explanation', '').strip()}"
    )
    return {
        "id": sample["id"],
        "group_id": sample.get("group_id", sample["id"]),
        "topic": sample.get("topic", "asm8086"),
        "verified_mode": sample.get("verified_mode", "EXE"),
        "source_refs": sample.get("source_refs", []),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "\n".join(user_parts)},
            {"role": "assistant", "content": assistant_text},
        ],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT / "data" / "curated" / "all_samples.jsonl"))
    ap.add_argument("--out_dir", default=str(ROOT / "data" / "sft"))
    ap.add_argument("--bundle_zip", default=str(ROOT / "colab_upload" / "asm8086_colab_bundle.zip"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--rag_ratio", type=float, default=0.55)
    args = ap.parse_args()

    jwasm = ROOT / "tools" / "JWASM.EXE"
    src_path = Path(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)

    valid = []
    failed = []
    with src_path.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            chk = check_asm_with_jwasm(item["reference_code"], jwasm)
            if not chk["ok"]:
                failed.append((lineno, item.get("id"), chk["message"]))
                continue
            item["verified_mode"] = chk["mode"]
            item["output_bytes"] = chk["output_bytes"]
            valid.append(item)

    if failed:
        print(f"[拦截] {len(failed)} 条样本未通过 JWasm 汇编校验：")
        for lineno, sid, err in failed[:20]:
            print(f"  - 第 {lineno} 行 ({sid}): {err[:220]}")
        sys.exit(1)

    groups = defaultdict(list)
    for s in valid:
        groups[s.get("group_id", s["id"])].append(s)

    pinned_train = [g for g in groups if g in CORE_TRAIN_GROUPS]
    splittable = [g for g in groups if g not in CORE_TRAIN_GROUPS]
    rng.shuffle(splittable)

    ng = len(splittable)
    n_test = max(1, int(ng * 0.14)) if ng >= 8 else 0
    n_val = max(1, int(ng * 0.12)) if ng >= 6 else 0

    test_keys = set(splittable[:n_test])
    val_keys = set(splittable[n_test : n_test + n_val])
    train_keys = set(pinned_train) | set(splittable[n_test + n_val :])

    assert train_keys.isdisjoint(val_keys)
    assert train_keys.isdisjoint(test_keys)
    assert val_keys.isdisjoint(test_keys)

    train_rows, val_rows, test_eval_rows = [], [], []
    for k in sorted(train_keys):
        for s in groups[k]:
            use_rag = bool(s.get("rag_context")) and (rng.random() < args.rag_ratio)
            train_rows.append(format_sft_record(s, include_rag=use_rag))
    for k in sorted(val_keys):
        for s in groups[k]:
            val_rows.append(format_sft_record(s, include_rag=bool(s.get("rag_context"))))
    for k in sorted(test_keys):
        for s in groups[k]:
            test_eval_rows.append(s)

    rng.shuffle(train_rows)

    def dump(path: Path, rows: list):
        with path.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    dump(out_dir / "train.jsonl", train_rows)
    dump(out_dir / "val.jsonl", val_rows)
    dump(out_dir / "test_eval.jsonl", test_eval_rows)

    summary = {
        "total_verified_jwasm_ok": len(valid),
        "total_groups": len(groups),
        "train_samples": len(train_rows),
        "val_samples": len(val_rows),
        "test_eval_samples": len(test_eval_rows),
        "train_groups": len(train_keys),
        "val_groups": len(val_keys),
        "test_groups": len(test_keys),
        "core_labs_in_train": sorted(pinned_train),
        "mode_counts": dict(Counter(s["verified_mode"] for s in valid)),
        "topic_counts": dict(Counter(s.get("topic", "asm8086") for s in valid)),
    }
    (out_dir / "dataset_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    if args.bundle_zip:
        zp = Path(args.bundle_zip)
        zp.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fn in ("train.jsonl", "val.jsonl", "test_eval.jsonl", "dataset_summary.json"):
                zf.write(out_dir / fn, arcname=fn)
        print(f"Colab 一键上传数据包已生成: {zp} ({zp.stat().st_size / 1024:.1f} KB)")

    print(
        f"JWasm 全量校验 100% 通过: {len(valid)}/{len(valid)} 条 | "
        f"Train={len(train_rows)}, Val={len(val_rows)}, Test={len(test_eval_rows)}"
    )
    print("格式分布:", summary["mode_counts"])
    print("主题分布:", summary["topic_counts"])


if __name__ == "__main__":
    main()
