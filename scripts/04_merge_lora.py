# scripts/04_merge_lora.py
"""在 32GB 系统内存 CPU 端以 FP16 无损合并 LoRA 权重（避免 4-bit 直接合并掉精度与 8GB 显存溢出）。"""
import argparse
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base_model", default="Qwen/Qwen2.5-Coder-3B-Instruct")
    ap.add_argument("--adapter_dir", default=str(ROOT / "work_models" / "lora_adapter_3b"))
    ap.add_argument("--output_dir", default=str(ROOT / "work_models" / "merged_fp16"))
    args = ap.parse_args()

    print("1/3 CPU 端加载 FP16 原始基座...")
    base = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        torch_dtype=torch.float16,
        device_map="cpu",
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )
    tokenizer = AutoTokenizer.from_pretrained(args.adapter_dir, trust_remote_code=True)

    print("2/3 合并 LoRA adapter...")
    merged = PeftModel.from_pretrained(base, args.adapter_dir, device_map="cpu")
    merged = merged.merge_and_unload()

    print(f"3/3 保存完整 FP16 模型至 {args.output_dir} ...")
    merged.save_pretrained(args.output_dir, safe_serialization=True, max_shard_size="2GB")
    tokenizer.save_pretrained(args.output_dir)
    print("合并完成！下一步使用 llama.cpp/convert_hf_to_gguf.py 转 GGUF 并 Q4_K_M 量化。")


if __name__ == "__main__":
    main()
