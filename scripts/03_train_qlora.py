# scripts/03_train_qlora.py
"""
针对 RTX 4070 Laptop (8GB VRAM) 优化的 4-bit QLoRA 微调脚本。
仅对 assistant 汇编代码+说明计算损失，屏蔽 system/user/RAG 上下文 token。
"""
import json
from pathlib import Path
from typing import List, Dict

import torch
import yaml
from torch.utils.data import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    Trainer,
    TrainingArguments,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

ROOT = Path(__file__).resolve().parent.parent


class ChatSFTDataset(Dataset):
    def __init__(self, jsonl_path: Path, tokenizer, max_seq_len: int):
        self.samples = []
        skipped = 0
        if not jsonl_path.exists():
            return
        with jsonl_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                messages = json.loads(line)["messages"]
                prompt_text = tokenizer.apply_chat_template(
                    messages[:-1], tokenize=False, add_generation_prompt=True
                )
                full_text = tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=False
                )
                prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
                full_ids = tokenizer(full_text, add_special_tokens=False)["input_ids"]

                if len(full_ids) > max_seq_len:
                    full_ids = full_ids[:max_seq_len]
                prompt_len = min(len(prompt_ids), len(full_ids))
                if prompt_len >= len(full_ids) - 8:
                    skipped += 1
                    continue

                self.samples.append({
                    "input_ids": full_ids,
                    "attention_mask": [1] * len(full_ids),
                    "labels": [-100] * prompt_len + full_ids[prompt_len:],
                })
        print(f"加载 {jsonl_path.name}: 有效 {len(self.samples)} 条，超长跳过 {skipped} 条。")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        return self.samples[idx]


class DynamicSFTCollator:
    def __init__(self, pad_token_id: int):
        self.pad_token_id = pad_token_id

    def __call__(self, batch: List[Dict]):
        max_len = max(len(x["input_ids"]) for x in batch)
        input_ids, attention_mask, labels = [], [], []
        for x in batch:
            pad_n = max_len - len(x["input_ids"])
            input_ids.append(x["input_ids"] + [self.pad_token_id] * pad_n)
            attention_mask.append(x["attention_mask"] + [0] * pad_n)
            labels.append(x["labels"] + [-100] * pad_n)
        return {
            "input_ids": torch.tensor(input_ids, dtype=torch.long),
            "attention_mask": torch.tensor(attention_mask, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
        }


def main():
    cfg = yaml.safe_load((ROOT / "configs" / "qlora_4070_8g.yaml").read_text(encoding="utf-8"))
    if not torch.cuda.is_available():
        raise RuntimeError(
            "当前 Python 环境的 PyTorch 为 CPU 版！请先创建训练虚拟环境安装 CUDA 版 PyTorch。"
        )

    use_bf16 = torch.cuda.is_bf16_supported()
    compute_dtype = torch.bfloat16 if use_bf16 else torch.float16
    print(f"GPU: {torch.cuda.get_device_name(0)} | BF16: {use_bf16}")

    tokenizer = AutoTokenizer.from_pretrained(cfg["model_name"], trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=compute_dtype,
    )
    model = AutoModelForCausalLM.from_pretrained(
        cfg["model_name"],
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=True,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)

    lora_cfg = LoraConfig(
        r=cfg["lora_r"],
        lora_alpha=cfg["lora_alpha"],
        lora_dropout=cfg["lora_dropout"],
        target_modules=cfg["target_modules"],
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_cfg)
    model.print_trainable_parameters()

    train_ds = ChatSFTDataset(ROOT / cfg["train_file"], tokenizer, cfg["max_seq_len"])
    val_ds = ChatSFTDataset(ROOT / cfg["val_file"], tokenizer, cfg["max_seq_len"])
    out_dir = ROOT / cfg["output_dir"]

    total_steps = max(
        1,
        (len(train_ds) * cfg["num_train_epochs"])
        // max(1, cfg["per_device_train_batch_size"] * cfg["gradient_accumulation_steps"]),
    )
    warmup_steps = int(cfg["warmup_steps"]) if "warmup_steps" in cfg else max(1, int(total_steps * float(cfg.get("warmup_ratio", 0.06))))

    args = TrainingArguments(
        output_dir=str(out_dir),
        num_train_epochs=cfg["num_train_epochs"],
        per_device_train_batch_size=cfg["per_device_train_batch_size"],
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=cfg["gradient_accumulation_steps"],
        learning_rate=float(cfg["learning_rate"]),
        warmup_steps=warmup_steps,
        lr_scheduler_type="cosine",
        logging_steps=cfg["logging_steps"],
        eval_strategy="steps" if len(val_ds) > 0 else "no",
        eval_steps=cfg["eval_steps"],
        save_strategy="steps",
        save_steps=cfg["save_steps"],
        save_total_limit=2,
        load_best_model_at_end=len(val_ds) > 0,
        bf16=use_bf16,
        fp16=not use_bf16,
        optim="paged_adamw_8bit",
        gradient_checkpointing=True,
        report_to="none",
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=val_ds if len(val_ds) > 0 else None,
        data_collator=DynamicSFTCollator(tokenizer.pad_token_id),
    )
    trainer.train()
    model.save_pretrained(str(out_dir))
    tokenizer.save_pretrained(str(out_dir))
    print(f"微调完成！LoRA 权重已保存至: {out_dir}")


if __name__ == "__main__":
    main()
