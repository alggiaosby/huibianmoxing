# scripts/generate_colab_notebook.py
"""
生成专为 Google Colab Pro (200 计算单元，推荐 L4 24GB；自动兼容 A100/T4) 设计的
Qwen/Qwen3-4B-Instruct-2507 8086 汇编微调 + 合并 + GGUF Q4_K_M 量化一键笔记本，
并在本机自动对每个 Python 代码单元做 ast.parse 语法校验。
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_IPYNB = ROOT / "colab" / "train_qwen3_4b_asm8086_colab.ipynb"


def md_cell(text: str) -> dict:
    lines = [ln + "\n" for ln in text.strip("\n").splitlines()]
    if lines:
        lines[-1] = lines[-1].rstrip("\n")
    return {"cell_type": "markdown", "metadata": {}, "source": lines}


def code_cell(code: str) -> dict:
    clean = code.strip("\n")
    # 校验不含 Colab 魔法命令的行，保留原缩进保证纯 Python 语法零错误
    py_only = "\n".join(
        (ln[: len(ln) - len(ln.lstrip())] + "pass")
        if ln.lstrip().startswith(("!", "%"))
        else ln
        for ln in clean.splitlines()
    )
    ast.parse(py_only)
    lines = [ln + "\n" for ln in clean.splitlines()]
    if lines:
        lines[-1] = lines[-1].rstrip("\n")
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": lines,
    }


CELLS = [
    md_cell(
        """# 8086 汇编离线编程助手 — Qwen3-4B-Instruct-2507 微调与 GGUF 量化（Google Colab Pro）

本笔记本针对 **Google AI Pro（每月 200 计算单元）** 与 **10GB U 盘 + 16GB 纯 CPU 断网 Windows 目标机** 深度优化：

- **基座模型**：`Qwen/Qwen3-4B-Instruct-2507`（纯文本非思考版 `Qwen3ForCausalLM`，直接输出干净代码不拖沓）
- **推荐运行时**：菜单栏 `代码执行程序 (Runtime) -> 更改运行时类型 (Change runtime type)` 选择 **L4 GPU（24GB 显存）**
  - L4 上自动启用 **原生 BF16 LoRA**（无 4-bit 量化损失、`max_seq_len=6144` 完整容纳实验 2.4 全部 537 行 `PHONE.ASM` 不截断）；
  - 全流程（安装 + 4 轮微调 + 合并 + 转 `Q4_K_M.gguf`）仅约 **12~18 分钟**，消耗 **< 0.6 计算单元**；
  - 若选用 **A100** 更快；若选用 **T4（15GB）** 代码会自动降级为 **4-bit NF4 QLoRA** 安全防爆显存。
- **最终产物**：自动保存到你的 Google Drive `/MyDrive/asm8086_qwen3_4b/output/qwen3-4b-asm8086-q4_k_m.gguf`（约 **2.5 GB**），下载回本机放到 `d:\\huibianmoxing\\work_models\\gguf\\` 即可运行离线评测并打包进 U 盘。"""
    ),
    md_cell("## 第 1 步：检测 GPU 显存、选择训练精度并挂载 Google Drive"),
    code_cell(
        """import os
import json
from pathlib import Path
import torch

assert torch.cuda.is_available(), "未检测到 GPU！请在 Colab 菜单栏：代码执行程序 -> 更改运行时类型 -> 选择 L4 / A100 / T4 GPU。"

gpu_name = torch.cuda.get_device_name(0)
vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
bf16_ok = torch.cuda.is_bf16_supported()

# 显存 >= 22GB (L4 / A100 / H100) 使用原生 BF16 LoRA，精度最高且无需 bitsandbytes
# 显存 < 22GB (T4 15GB) 自动切换 4-bit NF4 QLoRA 防 OOM
USE_4BIT = not (vram_gb >= 22.0 and bf16_ok)
MAX_SEQ_LEN = 2560 if USE_4BIT else 6144
LEARNING_RATE = 2.0e-4 if USE_4BIT else 1.5e-4

print(f"GPU        : {gpu_name}")
print(f"Total VRAM : {vram_gb:.1f} GB | BF16 Supported: {bf16_ok}")
print(f"Train Mode : {'4-bit NF4 QLoRA (T4 兼容模式)' if USE_4BIT else '原生 BF16 LoRA (L4/A100 高精度模式)'}")
print(f"MAX_SEQ_LEN: {MAX_SEQ_LEN} | LR: {LEARNING_RATE}")

from google.colab import drive
drive.mount('/content/drive')

DRIVE_DIR = Path('/content/drive/MyDrive/asm8086_qwen3_4b')
WORK_DIR = Path('/content/work_asm8086')
DATA_DIR = WORK_DIR / 'data'
ADAPTER_DIR = DRIVE_DIR / 'lora_adapter'
OUTPUT_DIR = DRIVE_DIR / 'output'
MERGED_DIR = WORK_DIR / 'merged_fp16'

for d in (DRIVE_DIR, WORK_DIR, DATA_DIR, ADAPTER_DIR, OUTPUT_DIR, MERGED_DIR):
    d.mkdir(parents=True, exist_ok=True)

MODEL_NAME = "Qwen/Qwen3-4B-Instruct-2507"
GGUF_BASENAME = "qwen3-4b-asm8086"
print(f"Google Drive 持久化目录: {DRIVE_DIR}")
"""
    ),
    md_cell("## 第 2 步：安装兼容版训练依赖（Qwen3 要求 `transformers >= 4.51.0`）"),
    code_cell(
        """!pip install -q --upgrade "transformers>=4.51.0" "peft>=0.14.0" "accelerate>=1.3.0" datasets sentencepiece protobuf pyyaml

if USE_4BIT:
    !pip install -q --upgrade bitsandbytes

import transformers, peft, accelerate
print("torch       :", torch.__version__, "| cuda:", torch.version.cuda)
print("transformers:", transformers.__version__)
print("peft        :", peft.__version__)
print("accelerate  :", accelerate.__version__)
"""
    ),
    md_cell(
        """## 第 3 步：导入本机生成的 `asm8086_colab_bundle.zip`

支持两种方式（任选其一）：
1. **自动读取 Drive**：提前把本机 `d:\\huibianmoxing\\colab_upload\\asm8086_colab_bundle.zip` 传到 Google Drive 的 `/MyDrive/asm8086_qwen3_4b/` 目录；
2. **网页直接上传**：如果 Drive 里还没有，下面会自动弹出上传按钮，选中 `asm8086_colab_bundle.zip`（仅约 126 KB，1 秒传完）并自动备份到 Drive。"""
    ),
    code_cell(
        """import shutil
import zipfile
from google.colab import files

drive_zip = DRIVE_DIR / 'asm8086_colab_bundle.zip'
local_zip = WORK_DIR / 'asm8086_colab_bundle.zip'

if drive_zip.exists():
    print(f"检测到 Google Drive 已有数据包: {drive_zip}")
    shutil.copy2(drive_zip, local_zip)
else:
    print("请在下方选择本机文件: d:\\\\huibianmoxing\\\\colab_upload\\\\asm8086_colab_bundle.zip")
    uploaded = files.upload()
    assert len(uploaded) > 0, "未上传数据包文件！"
    fname = next(iter(uploaded.keys()))
    shutil.move(fname, local_zip)
    shutil.copy2(local_zip, drive_zip)
    print(f"已备份到 Google Drive: {drive_zip}")

with zipfile.ZipFile(local_zip, 'r') as zf:
    zf.extractall(DATA_DIR)

summary = json.loads((DATA_DIR / 'dataset_summary.json').read_text(encoding='utf-8'))
print(json.dumps(summary, ensure_ascii=False, indent=2))
"""
    ),
    md_cell("## 第 4 步：加载 `Qwen/Qwen3-4B-Instruct-2507` 分词器并核验 Assistant-Only 损失掩码"),
    code_cell(
        """from torch.utils.data import Dataset
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True)
# Qwen3-4B-Instruct-2507 自带 pad_token=<|endoftext|>(151643) 且与 eos_token=<|im_end|>(151645) 分离
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

print(f"pad_token={tokenizer.pad_token!r} ({tokenizer.pad_token_id}) | eos_token={tokenizer.eos_token!r} ({tokenizer.eos_token_id})")


class ChatSFTDataset(Dataset):
    def __init__(self, jsonl_path: Path, tok, max_seq_len: int):
        self.samples = []
        self.lengths = []
        self.truncated = 0
        self.skipped = 0

        for line in jsonl_path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line:
                continue
            messages = json.loads(line)["messages"]
            prompt_text = tok.apply_chat_template(
                messages[:-1], tokenize=False, add_generation_prompt=True
            )
            full_text = tok.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=False
            )
            prompt_ids = tok(prompt_text, add_special_tokens=False)["input_ids"]
            full_ids = tok(full_text, add_special_tokens=False)["input_ids"]

            if len(full_ids) > max_seq_len:
                full_ids = full_ids[:max_seq_len]
                self.truncated += 1

            prompt_len = min(len(prompt_ids), len(full_ids))
            if prompt_len >= len(full_ids) - 8:
                self.skipped += 1
                continue

            self.lengths.append(len(full_ids))
            self.samples.append({
                "input_ids": full_ids,
                "attention_mask": [1] * len(full_ids),
                "labels": [-100] * prompt_len + full_ids[prompt_len:],
            })

        print(
            f"[{jsonl_path.name}] 样本={len(self.samples)} | 截断={self.truncated} | 跳过={self.skipped} | "
            f"token长度 min={min(self.lengths)} median={sorted(self.lengths)[len(self.lengths)//2]} max={max(self.lengths)}"
        )

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        return self.samples[idx]


class DynamicSFTCollator:
    def __init__(self, pad_token_id: int):
        self.pad_token_id = pad_token_id

    def __call__(self, batch):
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


train_ds = ChatSFTDataset(DATA_DIR / 'train.jsonl', tokenizer, MAX_SEQ_LEN)
val_ds = ChatSFTDataset(DATA_DIR / 'val.jsonl', tokenizer, MAX_SEQ_LEN)

# 掩码抽检：验证参与 loss 计算的非 -100 token 严格从 assistant 回答开头一直到 <|im_end|>
s0 = train_ds[0]
target_ids = [tid for tid in s0["labels"] if tid != -100]
print("\\n--- 样本 0 参与 Loss 计算的目标文本片段 (前 180 字符) ---")
print(tokenizer.decode(target_ids[:60]))
print("--- 样本 0 目标文本末尾 (应包含 <|im_end|>) ---")
print(repr(tokenizer.decode(target_ids[-15:])))
"""
    ),
    md_cell("## 第 5 步：加载基座模型并启动 LoRA 微调（自动保存最佳权重到 Google Drive）"),
    code_cell(
        """import gc
import sys
import time
import transformers
from transformers import AutoModelForCausalLM, Trainer, TrainingArguments
from peft import LoraConfig, get_peft_model

# 彻底清理上次可能残留的异常引用与显存，避免 device_map 把权重挤到 CPU/meta
sys.last_traceback = None
for _v in ("trainer", "model"):
    if _v in globals():
        del globals()[_v]
gc.collect()
torch.cuda.empty_cache()
free_gb = torch.cuda.mem_get_info()[0] / (1024 ** 3)
print(f"加载前可用显存: {free_gb:.2f} GB")

DTYPE_KW = "dtype" if int(transformers.__version__.split(".")[0]) >= 5 else "torch_dtype"

if USE_4BIT:
    from transformers import BitsAndBytesConfig
    from peft import prepare_model_for_kbit_training

    compute_dtype = torch.bfloat16 if bf16_ok else torch.float16
    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=compute_dtype,
    )
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        quantization_config=bnb_cfg,
        device_map={"": 0},
        trust_remote_code=True,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    optim_name = "paged_adamw_8bit"
else:
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        **{DTYPE_KW: torch.bfloat16},
        device_map={"": 0},
        trust_remote_code=True,
    )
    model.config.use_cache = False
    # 纯 BF16 LoRA + gradient_checkpointing 必须启用输入梯度，否则反向传播会报错
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    optim_name = "adamw_torch"

lora_cfg = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    bias="none",
    task_type="CAUSAL_LM",
)
model = get_peft_model(model, lora_cfg)
model.print_trainable_parameters()

CKPT_DIR = WORK_DIR / "checkpoints"
train_args = TrainingArguments(
    output_dir=str(CKPT_DIR),
    num_train_epochs=4,
    per_device_train_batch_size=1,
    per_device_eval_batch_size=1,
    gradient_accumulation_steps=8,
    learning_rate=LEARNING_RATE,
    warmup_steps=5,
    weight_decay=0.01,
    lr_scheduler_type="cosine",
    logging_steps=4,
    eval_strategy="epoch",
    save_strategy="epoch",
    save_total_limit=2,
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    greater_is_better=False,
    bf16=bf16_ok,
    fp16=not bf16_ok,
    optim=optim_name,
    gradient_checkpointing=True,
    gradient_checkpointing_kwargs={"use_reentrant": False},
    report_to="none",
    seed=42,
)

trainer = Trainer(
    model=model,
    args=train_args,
    train_dataset=train_ds,
    eval_dataset=val_ds,
    data_collator=DynamicSFTCollator(tokenizer.pad_token_id),
)

t0 = time.time()
train_result = trainer.train()
train_sec = time.time() - t0
eval_metrics = trainer.evaluate()
peak_gb = torch.cuda.max_memory_allocated() / (1024 ** 3)

# 保存最佳 LoRA 适配器与训练日志到 Google Drive
model.save_pretrained(str(ADAPTER_DIR))
tokenizer.save_pretrained(str(ADAPTER_DIR))

metrics_report = {
    "model_name": MODEL_NAME,
    "gpu": gpu_name,
    "mode": "4bit_qlora" if USE_4BIT else "bf16_lora",
    "max_seq_len": MAX_SEQ_LEN,
    "train_seconds": round(train_sec, 1),
    "peak_vram_gb": round(peak_gb, 2),
    "train_loss": round(float(train_result.training_loss), 4),
    "best_eval_loss": round(float(eval_metrics["eval_loss"]), 4),
    "log_history": trainer.state.log_history,
}
(OUTPUT_DIR / "train_metrics.json").write_text(
    json.dumps(metrics_report, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(
    f"\\n微调完成！耗时 {train_sec/60:.1f} 分钟 | 峰值显存 {peak_gb:.2f} GB | "
    f"train_loss={metrics_report['train_loss']} | best_eval_loss={metrics_report['best_eval_loss']}"
)
print(f"LoRA 权重已保存到 Google Drive: {ADAPTER_DIR}")
"""
    ),
    md_cell("## 第 6 步：在 Colab 中即时抽测微调效果（未见测试题 + 实验 2.1）"),
    code_cell(
        """model.eval()
model.config.use_cache = True

SYS_PROMPT = (
    "你是一名 16 位 8086 汇编语言（MASM / JWasm / DOSBox 0.74）课程离线编程助手。"
    "请严格遵守 16 位实模式 8086 指令规范：严禁使用 32 位寄存器（如 EAX/ESI）或非法间址（如 [CX]/[AX]）；"
    "合理初始化 DS/ES 段寄存器；使用 INT 21H（01H/02H/09H/0AH/4CH）进行 DOS 输入输出；"
    "字符串以 '$' 结尾；确保代码可由 JWasm/MASM 直接零错误汇编并在 DOSBox 0.74 运行。"
    "请先给出完整可汇编的 ```asm 代码块，再附上简短实现说明与 DOSBox/DEBUG 验证步骤。"
)

test_rows = [json.loads(ln) for ln in (DATA_DIR / 'test_eval.jsonl').read_text(encoding='utf-8').splitlines() if ln.strip()]
demo_prompts = [
    ("实验 2.1 抽测", "【实验题目】\\n请完成汇编实验 2.1（SMASCII）：按 15 行 × 16 列输出 ASCII 码 10H~FFH，相邻字符以空格隔开（标准 16 位 EXE）。"),
    (f"未见测试题 ({test_rows[0]['id']})", f"【实验题目】\\n{test_rows[0]['instruction']}"),
]

for title, prompt in demo_prompts:
    print("=" * 72)
    print(title)
    print("=" * 72)
    msgs = [{"role": "system", "content": SYS_PROMPT}, {"role": "user", "content": prompt}]
    text = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=900,
            temperature=0.2,
            top_p=0.9,
            do_sample=True,
            eos_token_id=tokenizer.eos_token_id,
            pad_token_id=tokenizer.pad_token_id,
        )
    ans = tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    print(ans[:1600])

# 释放训练期显存，准备下一步无损合并
del trainer, model
gc.collect()
torch.cuda.empty_cache()
print("\\n已释放训练期显存。")
"""
    ),
    md_cell("## 第 7 步：无损合并 LoRA 到完整 FP16 HuggingFace 模型"),
    code_cell(
        """from peft import PeftModel

print("1/3 加载 FP16 原始基座到内存...")
base_model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    **{DTYPE_KW: torch.float16},
    device_map="cpu",
    low_cpu_mem_usage=True,
    trust_remote_code=True,
)
tok = AutoTokenizer.from_pretrained(str(ADAPTER_DIR), trust_remote_code=True)

print("2/3 合并 LoRA 适配器权重...")
merged = PeftModel.from_pretrained(base_model, str(ADAPTER_DIR), device_map="cpu")
merged = merged.merge_and_unload()

print(f"3/3 保存合并后的 FP16 模型到 {MERGED_DIR} ...")
merged.save_pretrained(str(MERGED_DIR), safe_serialization=True, max_shard_size="2GB")
tok.save_pretrained(str(MERGED_DIR))

del merged, base_model
gc.collect()
print("FP16 合并完成！")
"""
    ),
    md_cell(
        """## 第 8 步：使用最新 `llama.cpp` 转换为 GGUF 并量化为 `Q4_K_M`（约 2.5 GB）

- 仅编译 `llama-quantize` 与 `llama-cli` 两个工具（约 40 秒），无需等待完整编译；
- 转换完毕后自动把最终 `qwen3-4b-asm8086-q4_k_m.gguf` 复制到你的 Google Drive `/MyDrive/asm8086_qwen3_4b/output/`，中间 8GB 的 `f16.gguf` 仅留在 Colab 临时盘不占用云盘配额。"""
    ),
    code_cell(
        """import hashlib
import subprocess

LLAMA_DIR = Path('/content/llama.cpp')
if not LLAMA_DIR.exists():
    !git clone --depth 1 https://github.com/ggml-org/llama.cpp.git /content/llama.cpp

# 安装与当前 llama.cpp 版本严格匹配的 gguf 转换包
!pip install -q /content/llama.cpp/gguf-py

# 仅编译 CPU 版 llama-quantize 和 llama-cli（跳过 curl/tests，速度极快）
!cmake -S /content/llama.cpp -B /content/llama.cpp/build -DGGML_CUDA=OFF -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
!cmake --build /content/llama.cpp/build --target llama-quantize llama-cli -j$(nproc)

f16_gguf = WORK_DIR / f"{GGUF_BASENAME}-f16.gguf"
q4_gguf = WORK_DIR / f"{GGUF_BASENAME}-q4_k_m.gguf"

print("\\n1/2 转换 HuggingFace FP16 -> GGUF F16 ...")
!python /content/llama.cpp/convert_hf_to_gguf.py /content/work_asm8086/merged_fp16 --outfile /content/work_asm8086/qwen3-4b-asm8086-f16.gguf --outtype f16

print("\\n2/2 量化 GGUF F16 -> Q4_K_M ...")
!/content/llama.cpp/build/bin/llama-quantize /content/work_asm8086/qwen3-4b-asm8086-f16.gguf /content/work_asm8086/qwen3-4b-asm8086-q4_k_m.gguf Q4_K_M

assert q4_gguf.exists() and q4_gguf.stat().st_size > 1_000_000_000, "Q4_K_M 量化文件异常，请检查上方日志！"

# 计算 SHA256 并持久化到 Google Drive
h = hashlib.sha256()
with q4_gguf.open('rb') as f:
    for blk in iter(lambda: f.read(1024 * 1024), b''):
        h.update(blk)
sha256_hex = h.hexdigest()

drive_gguf = OUTPUT_DIR / q4_gguf.name
shutil.copy2(q4_gguf, drive_gguf)
(OUTPUT_DIR / f"{q4_gguf.name}.sha256.txt").write_text(f"{sha256_hex}  {q4_gguf.name}\\n", encoding='utf-8')

size_gb = drive_gguf.stat().st_size / (1024 ** 3)
print(f"\\n成功！最终离线模型已保存到 Google Drive:")
print(f"  路径  : {drive_gguf}")
print(f"  大小  : {size_gb:.2f} GB (10GB U 盘轻松容纳)")
print(f"  SHA256: {sha256_hex}")
"""
    ),
    md_cell("## 第 9 步：量化后 GGUF 冒烟测试（确认下载前即可正常生成 8086 汇编）"),
    code_cell(
        """smoke_sys = "你是一名 16 位 8086 汇编语言（MASM / JWasm / DOSBox 0.74）课程离线编程助手。请先给出完整可汇编的 ```asm 代码块，再附上简短说明。"
smoke_user = "【实验题目】编写 8086 汇编程序（标准 16 位 EXE）：计算 1+2+...+10 并将结果存入 SUM 变量。"

cmd = [
    "/content/llama.cpp/build/bin/llama-cli",
    "-m", "/content/work_asm8086/qwen3-4b-asm8086-q4_k_m.gguf",
    "-sys", smoke_sys,
    "-p", smoke_user,
    "-n", "400",
    "--temp", "0.2",
    "-st",
    "--no-display-prompt",
]
res = subprocess.run(cmd, capture_output=True, text=True)
print(res.stdout)
if res.returncode != 0:
    print("STDERR:", res.stderr[-800:])
"""
    ),
    md_cell(
        """## 第 10 步：下载回本机并完成 U 盘离线打包

1. 打开 Google Drive，进入 `MyDrive/asm8086_qwen3_4b/output/`，下载 **`qwen3-4b-asm8086-q4_k_m.gguf`**（约 2.5 GB）到本机目录：
   ```text
   d:\\huibianmoxing\\work_models\\gguf\\qwen3-4b-asm8086-q4_k_m.gguf
   ```
2. **重要**：确认下载完成后，在 Colab 菜单栏点击 `代码执行程序 -> 断开连接并删除运行时 (Disconnect and delete runtime)`，停止继续消耗 Pro 计算单元！
3. 回到本机 `d:\\huibianmoxing`，告诉我模型已放好，我将为你：
   - 下载预编译 CPU AVX2 版 `llama-server.exe` 到 `tools\\llama-bin\\`；
   - 在本机模拟纯 CPU 环境跑通 `scripts\\05_eval_asm.py --try_fix` 对 23 道未见测试题自动评测 `Assemble@1` 与 `Assemble@Fix1`；
   - 执行 `scripts\\build_portable.ps1` 生成可直接拖进 10GB U 盘断网运行的 `dist_usb\\Asm8086Assistant`！"""
    ),
]


def main():
    nb = {
        "cells": CELLS,
        "metadata": {
            "accelerator": "GPU",
            "colab": {
                "gpuType": "L4",
                "machine_shape": "hm",
                "provenance": [],
            },
            "kernelspec": {
                "display_name": "Python 3",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.11",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    OUT_IPYNB.parent.mkdir(parents=True, exist_ok=True)
    OUT_IPYNB.write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Colab 笔记本生成并通过全部单元语法检查: {OUT_IPYNB} ({len(CELLS)} cells)")


if __name__ == "__main__":
    main()
