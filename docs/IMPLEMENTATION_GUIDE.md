# 项目想法、Prompt 演进与完整实施步骤手册

本文档完整记录本项目从最初构想到最终在 Google Colab Pro 完成 **`Qwen/Qwen3-4B-Instruct-2507`** 微调、GGUF 量化、本地纯 CPU 评测以及 **2.40 GB 免安装 U 盘离线软件打包** 的全过程，可直接用于复现、课程报告或二次扩展。

---

## 一、原始想法与核心设计演进（6 阶段复盘）

| 阶段 | 核心想法 / 关键决策 | 落地结果 |
| :--- | :--- | :--- |
| **1. 立项定约束** | 打造可放进 U 盘、在断网 Windows 电脑上运行的课程代码大模型软件；强调运行时 100% 离线、不假设硬件足够、课程数据处理可追溯、如实评估小模型易错点并给出验收方法。 | 确立「开源小模型 + 课程数据微调 + 本地 RAG + `llama.cpp` + 便携 GUI + 离线打包」全链路技术路线。 |
| **2. 审视真实资料与纠偏** | 检视 `f:\汇编课件`（195 页扫描版《IBM PC 汇编语言程序设计实验教程》PDF、18 份 `.ppt/.pptx` 课件、DEBUG 命令文档），确认课程实际为 **16 位 8086 汇编语言**，实验聚焦 **2.1 ~ 2.4**，运行环境为 **DOSBox 0.74**。 | 精准锁定 16 位实模式 8086 MASM/JWasm 领域；用 `olefile` 底层无损抽出旧版 `.ppt` 文本，视觉核对扫描 PDF 转录实验 2.1~2.4 规范。 |
| **3. 锁定硬件与引入编译器闭环** | 明确目标断网机为 **16 GB 内存无独显**、U 盘剩余 **10 GB**；找齐个人实验 2.1~2.4 全部源码及 314 KB 便携汇编器 `JWASM.EXE`。 | 引入核心创新点——**JWasm 离线实时编译校验 + 报错自动回传本地模型修复**闭环，既用于训练数据 100% 准入过滤，也内置进桌面端界面。 |
| **4. 基座选型与云端训练决策** | 评估 HuggingFace 最新模型：`Qwen4-35B-A3B` 量化后达 ~36 GB，远超 10 GB U 盘和 16 GB 内存；最终选定 **`Qwen/Qwen3-4B-Instruct-2507`**（纯文本非思考版 `Qwen3ForCausalLM`，Q4_K_M 仅 2.33 GB），利用 **Google Colab Pro（200 计算单元，L4 24GB GPU）** 云端微调，本机零训练环境污染。 | 敲定「Colab Pro L4 原生 BF16 LoRA 云端训练 → 导出 GGUF 回本机纯离线部署」的黄金分工。 |
| **5. 数据集工程与云端微调** | 在本地构造 **175 条全部经 `JWASM.EXE` 0 错误实测通过**的 8086 样本（含 4 份实验原题、PPT 经典例题、跨章节变形题与 18 条真实 JWasm 报错自修复对），打包 126 KB zip 上传 Colab；解决 Transformers v5 参数变化与显存残留后，10.9 分钟跑完 4 轮 BF16 LoRA（`eval_loss: 0.4762 -> 0.3787`）并导出 `qwen3-4b-asm8086-q4_k_m.gguf`。 | 产出无截断（`max_seq_len=5120` 完整覆盖 537 行 `PHONE.ASM`）、零过拟合的专属 8086 量化模型。 |
| **6. 本地纯 CPU 评测、调优与 U 盘打包** | 接入 `llama.cpp b13335` 多架构 CPU 运行时，在纯 CPU（`-ngl 0`）下实测 23 道未见测试题；根据实测日志针对性优化 `-np 1` 降内存、`repeat_penalty` 精调与训练/推理 RAG 长度对齐，最终用 PyInstaller 打出 2.40 GB 便携目录并通过冷启动与 0 残留退出验证。 | 交付完整可插 U 盘断网运行的 `Asm8086Assistant`。 |

---

## 二、端到端可复现实施步骤

### Step 1：课程资料去重清洗与离线 RAG 索引构建
```powershell
# 1. 提取 f:\汇编课件 与 raw_materials/，自动跳过重复 PPT 版本、清洗网页标签残余，生成 data/manifest.json
python scripts\01_extract_asm_materials.py

# 2. 构建零第三方依赖的 SQLite BM25 混合索引（669 条知识块：512 段课程规范 + 157 份经 JWasm 校验的 8086 范例，支持 INT 21H / DS:SI / 2.1~2.4 专用词元）
python app\rag_engine.py

# 3. 验证个人实验 2.1~2.4 源码均可由 JWASM.EXE 0 错误汇编
python app\asm_checker.py
```

### Step 2：构造 175 条全量 JWasm 校验 SFT / Val / Test 数据集
题库按 5 个模块组织在 `scripts/dataset_parts/` 中：
- `part1_labs_and_variants.py`（23 条）：实验 2.1 ~ 2.4 原题（EXE/COM 双风格）、PPT 例 2.1 `stoktab` 及高频实验变形题；
- `part2_course_examples.py`（51 条）：寻址方式、32/64 位多精度、带符号 `IDIV`、BCD `DAA/DAS/AAA`、逻辑尺、跳跃表、排序查找、进制转换、`XLAT`；
- `part3_subroutines_macros_io_debug.py`（47 条）：子程序地址表/堆栈传参、递归、`PROC FAR`、宏与 `LOCAL`/`REPT`/`IRP`/`IFB`、端口 `61H` 发声、`INT 1CH` 时钟中断向量、DOS 文件/日期时间、BIOS `INT 10H`/`16H`、DEBUG 调试示例；
- `part4_jwasm_bugfix_pairs.py`（18 条）：用本机 `JWASM.EXE` 现场编译错误代码捕获真实报错码，生成「错码 + 真实报错 → 修正代码」自修复训练对；
- `part5_extended_problems.py`（36 条）：括号匹配、格雷码、内存十六进制转储、PSP 命令行参数、BCD `AAM/AAD/AAS`、矩阵对角线等考题级实战。

执行命令：
```powershell
# 汇总 5 个模块并自动从 rag_index.db 检索匹配 top_k=2（<=380字）课程上下文
python scripts\01b_generate_curated_samples.py

# 逐条调用 JWASM.EXE 实测编译（0 错误放行），按 group_id 防泄漏切分并生成 Colab 上传包
python scripts\02_build_dataset.py
```
产出：
- `data/sft/train.jsonl`（133 条）、`val.jsonl`（19 条）、`test_eval.jsonl`（23 条）
- `colab_upload/asm8086_colab_bundle.zip`（126 KB）

### Step 3：Google Colab Pro（L4 24GB）微调与 GGUF 量化
1. 将 [colab/train_qwen3_4b_asm8086_colab.ipynb](../colab/train_qwen3_4b_asm8086_colab.ipynb) 上传至 Google Colab，运行时选择 **L4 GPU（24GB）**；
2. 顺序执行第 1 ~ 9 步（第 3 步上传 `asm8086_colab_bundle.zip`）；
3. 笔记本自动完成：
   - 检测显存 ≥ 22GB 且支持 BF16 → 自动采用**原生 BF16 LoRA**（`max_seq_len=5120`，不截断 537 行 `PHONE.ASM`）；若在 T4 15GB 上运行则自动切换 4-bit NF4 QLoRA；
   - 仅对 `assistant` 回答区间计算交叉熵损失（屏蔽 `system`/`user`/RAG token），保留 `Qwen3` 独立的 `pad_token=<|endoftext|>` 与 `eos_token=<|im_end|>`；
   - 训练 4 轮（10.9 分钟，峰值显存 16.98 GB，验证 Loss `0.4762 -> 0.4005 -> 0.3806 -> 0.3787`），最佳 LoRA 权重持久化至 Google Drive；
   - CPU 端 FP16 无损合并 `merge_and_unload()`；
   - 克隆最新 `ggml-org/llama.cpp`，安装同源 `gguf-py`，转换 `F16 GGUF` 并编译 `llama-quantize` 量化为 **`qwen3-4b-asm8086-q4_k_m.gguf`**（2.33 GB），同步保存至 Google Drive 并运行 `llama-cli` 冒烟测试。

#### 云端微调实操避坑记录
1. **Transformers v5 接口变更**：`TrainingArguments` 已移除 `warmup_ratio`，须改为 `warmup_steps=5`（或浮点比例）；模型加载优先使用 `dtype=torch.bfloat16`。
2. **显存残留与 `device_map="auto"` 误卸载**：单元格报错重跑时，IPython 异常回溯会锁住旧模型显存，导致 `device_map="auto"` 将新加载层挤到 CPU/meta 设备而 OOM。解决方法：单卡训练固定 `device_map={"": 0}`，并在遇到异常重跑前点击 Colab `代码执行程序 -> 重启会话`（保留已装依赖与模型缓存，3 秒清零显存）。
3. **BF16 LoRA + 梯度检查点**：非 k-bit 加载时须显式调用 `model.enable_input_require_grads()` 并设置 `gradient_checkpointing_kwargs={"use_reentrant": False}`。

### Step 4：本地纯 CPU 推理引擎接入与 23 题自动化评测
1. 下载 `ggml-org/llama.cpp` Windows x64 纯 CPU 多架构预编译包（`b13335`，含 `ggml-cpu-sse42/haswell/alderlake/zen4.dll` 自动指令集调度），解压至 `tools\llama-bin\`；
2. 将 Colab 产出的 `qwen3-4b-asm8086-q4_k_m.gguf` 放入 `work_models\gguf\`；
3. 启动纯 CPU 推理服务并运行自动化评测：
```powershell
tools\llama-bin\llama-server.exe -m work_models/gguf/qwen3-4b-asm8086-q4_k_m.gguf --host 127.0.0.1 --port 18080 -c 6144 -np 1 -t 6 -ngl 0
python scripts\05_eval_asm.py --port 18080 --try_fix --out eval_asm_report.json
```

#### 本地纯 CPU 实测调优记录
1. **关闭多槽并发省下 1.64 GB 内存**：`llama-server.exe` 默认 `-np 4`（4 槽 KV 缓存占 6.53 GB），桌面单用户加上 **`-np 1`** 后内存直降至 **4.89 GB**。
2. **根治 4B 小模型块级复读死循环（混合 RAG + DRY 采样器）**：早期纯文本 RAG + 传统 `repeat_penalty=1.02` 在实验 2.1 等循环题上偶发“手动展开 16 次代码块无限循环”，而调高 `repeat_penalty=1.08` 又会误伤合法高频助记词（如 `DAS` 被压成 `SAS`）。最终升级为：
   - **混合 RAG（`retrieve_hybrid`）**：检索 `1 条最相关课程规范 + 1 条最相近的经 JWasm 校验的 8086 范例代码`，锚定循环与段骨架并要求模型按题目细节精准改写；
   - **`llama.cpp` DRY 采样器**：`repeat_penalty=1.0`（不伤单词级助记词）+ `presence_penalty=0.25` + `dry_multiplier=0.8, dry_base=1.75, dry_allowed_length=3, dry_penalty_last_n=256` + `temperature=0.25, top_p=0.85, top_k=20`，专门惩罚多行代码块级复读；实测实验 2.1、2.2、2.3 及未见 `6×16` 变体题均零死循环正常收敛。
3. **训练/推理规范长度对齐**：`main_gui.py` 对课程规范片段保持与训练期一致的 `380` 字符截断，并控制参考范例在 `5500` 字符以内，兼顾纯 CPU 预填充速度与上下文清晰度。

### Step 5：PyInstaller 便携打包与 U 盘断网验收
```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_portable.ps1
```
打包脚本会自动完成：
1. 重建 `rag_data\rag_index.db`；
2. 用 PyInstaller `--onedir --windowed` 编译 `app\main_gui.py` 为 `Asm8086Assistant.exe`；
3. 精简拷贝 `llama-server.exe` 及其 CPU 后端 DLL + 系统 VC++ 运行库（`vcruntime140.dll`、`vcruntime140_1.dll`、`msvcp140.dll`）至 `runtime\`；
4. 拷贝 `tools\JWASM.EXE`、`rag_data\rag_index.db`、`models\qwen3-4b-asm8086-q4_k_m.gguf` 并生成 `app_config.json` 与 `启动8086汇编助手.bat`；
5. 最终目录 `dist_usb\Asm8086Assistant` 总计 **2461.9 MB（2.40 GB）**。

#### 断网 U 盘验收清单
- [x] **零外部网络请求**：`llama-server.exe` 仅绑定 `127.0.0.1` 随机空闲端口，GUI 使用 `urllib.request.ProxyHandler({})` 绕过系统代理。
- [x] **无 Python / 无 CUDA / 无 VC++ 运行库洁净机兼容**：打包自带全部 Python 运行时、x64 多档位 CPU 后端及 VC++ DLL。
- [x] **冷启动与无残留退出**：实测启动 `Asm8086Assistant.exe` 6 秒内加载完成（4.89 GB RAM），关闭窗口后 GUI 与 `llama-server.exe` 均退出，残留进程数为 `0`，可直接安全弹出 U 盘。
- [ ] **目标断网机实机抽检**：将 `Asm8086Assistant` 整体拷入 exFAT/NTFS 格式 U 盘，在另一台断开网络的 Windows 电脑双击 `启动8086汇编助手.bat`，用生成的 `.ASM` 在 DOSBox 0.74 中编译运行。
