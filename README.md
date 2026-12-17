# 8086 汇编离线编程助手（huibianmoxing）

> **V1.6 更新** · [版本变更、已知问题与实测口径](docs/VERSION_HISTORY.md) · [V1.5 8 题测试明细](docs/v15_results.json) · [机房 DOSBox 速查手册](docs/DOSBOX_LAB_GUIDE.md)。下文训练和 23 题评测数据来自初始版本。

> 一个可完整装入 **10 GB U 盘**、在**无独显 16 GB 内存的断网 Windows 电脑**上纯本地运行的小参数 8086 汇编语言（MASM / JWasm / DOSBox 0.74）编程助手。
> 基于本人真实课程课件、扫描版实验教程与实验 2.1 ~ 2.4 源码构建可追溯数据集，在 **Google Colab Pro（L4 24GB）** 上以原生 **BF16 LoRA** 微调 **`Qwen/Qwen3-4B-Instruct-2507`**，合并量化为 `Q4_K_M` GGUF，并配套零依赖桌面界面、本地 BM25 RAG 与 `JWASM.EXE` 实时汇编校验/报错自动修复闭环。

---

## 一、项目初衷与核心想法

1. **真实痛点**：在学习《IBM PC 汇编语言程序设计》（16 位实模式 8086 MASM + DOSBox 0.74）课程和实验（实验 2.1 ~ 2.4）时，机房或考试复习环境常处于**完全断网、无独立显卡、无法安装 Python/CUDA** 的状态；而通用小模型直接写 16 位 8086 汇编极易混入 32/64 位指令（如 `EAX`/`ESI`、`SHL AL, 4`、`PUSH 立即数`）、忘记初始化 `DS`/`ES` 或使用非法间址（如 `[CX]`）。
2. **核心思路**：
   - **不依赖在线 API，运行时 100% 离线**：推理引擎（`llama.cpp`）、量化模型（GGUF）、本地课件知识库（SQLite BM25 RAG）、桌面 GUI、原生汇编校验器（314 KB `JWASM.EXE`）全部打包进一个免安装目录，放进 U 盘即插即用。
   - **课程资料可追溯 + 编译器校验闭环**：数据集全部源自本课程课件、实验指导书及实验 2.1 ~ 2.4 源码，**每一条训练/验证/测试样本都强制经过 `JWASM.EXE` 0 错误实测编译**才入库；桌面端同样集成一键 JWasm 汇编检查，报错时可将真实汇编器错误信息回传给本地模型自动修复。
   - **云端微调 + 本地纯离线推理分离**：训练期借助 Google Colab Pro（L4 24GB 显存）跑高精度原生 BF16 LoRA 并直接导出 `Q4_K_M.gguf`（2.33 GB），下载回本地后完全脱离网络与云端独立运行。

---

## 二、总体系统架构

```mermaid
flowchart LR
    A["课程资料 (PPT/PPTX + 扫描PDF + 实验2.1~2.4源码)"] --> B["01_extract_asm_materials.py 去重清洗与可追溯清单"]
    B --> C["rag_engine.py 669段混合 SQLite BM25 RAG (课件规范+已校验范例)"]
    B --> D["01b + 02_build_dataset.py 175条全量 JWasm 0错误校验数据集"]
    D --> E["Colab Pro L4 24GB: Qwen3-4B-Instruct-2507 原生 BF16 LoRA"]
    E --> F["FP16 无损合并 + llama.cpp Q4_K_M 量化 (2.33 GB)"]
    F --> G["便携 U 盘软件 Asm8086Assistant (总计 2.40 GB)"]
    C --> G
    subgraph G ["纯离线 Windows 桌面应用 (127.0.0.1 无外网)"]
        H["Tkinter GUI (main_gui.py)"] --> I["混合 RAG (1规范+1范例) + DRY抗复读采样"]
        I --> J["llama-server.exe (-np 1 -ngl 0 纯CPU)"]
        J --> K["JWASM.EXE 实时零错误汇编检查"]
        K -- "有报错: 回传报错信息" --> J
        K -- "0 错误通过" --> L["复制 / 保存 .ASM -> DOSBox 0.74 运行"]
    end
```

---

## 三、核心实测数据与训练结果

### 1. 数据集统计（100% 经 `JWASM.EXE` 编译通过）
- **总样本数**：**175 条**（**171 个**独立题组，严格按 `group_id` 切分，杜绝同题变体泄漏；`JWASM.EXE` 汇编通过率 **175/175 = 100%**）
- **切分情况**：
  - `train.jsonl`：**133 条**（强制包含实验 2.1 ~ 2.4 原题与课件例 2.1，含 EXE 162 / COM 13 双风格、55% 附带真实 RAG 上下文）
  - `val.jsonl`：**19 条**（训练期逐轮监控验证损失、自动保存最佳 checkpoint）
  - `test_eval.jsonl`：**23 条**（完全未见的跨章节编程题、实验变形题及 3 条真实 JWasm 报错修复题）
- **特色增强**：内置 **18 条由 `JWASM.EXE` 现场抓取真实错误码构造的报错自修复样本**（覆盖 32 位寄存器、`[CX]` 非法间址、`SHR AL, 4`、`MOV DS, DATA`、`DIV 10`、`PUSH 立即数`、宏缺 `LOCAL`、`LOOP` 超界、`CMP` 双内存操作数等 8086 经典坑）。

### 2. Google Colab Pro（L4 24GB）原生 BF16 LoRA 训练曲线
- 基座模型：`Qwen/Qwen3-4B-Instruct-2507`（可训练 LoRA 参数 `33,030,144` / 总参数 `4.06B`，占比 `0.8145%`）
- 配置：`r=16, alpha=32, lr=1.5e-4, cosine, warmup_steps=5, max_seq_len=5120`（完整容纳 537 行实验 2.4 `PHONE.ASM` 不截断）
- 耗时与显存：**10.9 分钟**（仅耗约 0.35 个 Pro 计算单元），峰值显存 **16.98 GB**

| Epoch | Training Loss | Validation Loss |
| :---: | :---: | :---: |
| 1 | `0.6007` | `0.4762` |
| 2 | `0.4392` | `0.4005` |
| 3 | `0.4275` | `0.3806` |
| 4 | **`0.3168`** | **`0.3787`** |

> 4 轮验证集 Loss 持续下降。19 条验证样本尚不足以排除过拟合。

### 3. 本地纯 CPU（`-ngl 0 -np 1`）离线评测与便携包验收
- **23 道未见测试题自动化评测**（详见 [eval_asm_report.json](eval_asm_report.json)）：
  - 纯 CPU 生成速度：平均 **`12.39 tok/s`**（9.7 ~ 14.4 tok/s）
  - 纯 CPU 内存占用：**`4.89 GB`**（16 GB 无独显目标电脑余量充足）
  - 一次零错误汇编率（`Assemble@1`）：**`30.4%`**（7 / 23）
  - 经 1 轮 JWasm 报错自动修复后（`Assemble@Fix1`）：**`43.5%`**（10 / 23，自动修复闭环带来 **+13.1%** 实测提升）
- **U 盘便携包整机实测**：
  - 完整便携目录总大小：**`2461.9 MB`（约 2.40 GB）**，10 GB U 盘剩余 7.5 GB+；
  - 针对 4B 量化小模型偶发循环展开死循环的问题，桌面端已升级为 **669 段混合 RAG（512 段课程规范 + 157 份经 JWasm 0 错误校验的 8086 范例）** + `llama.cpp` **DRY 抗块级复读采样器**（`dry_multiplier=0.8, dry_allowed_length=3, presence_penalty=0.25, repeat_penalty=1.0`），彻底消除实验 2.1 等重复代码块死循环，同时保持对未见变体题（如 `6×16` 短横线分隔）的参数精准改写能力；
  - 实测打包后的 `Asm8086Assistant.exe` 冷启动 6 秒内就绪、仅监听本地 `127.0.0.1`、关闭窗口后 `Asm8086Assistant.exe` 与 `llama-server.exe` 残留进程数为 **`0`**。

---

## 四、如实评估：4B 小模型的局限与使用建议

- **优势**：稳定生成规范的 16 位 `.8086` MASM/JWasm 段结构与 DOS `INT 21H` 框架，配合界面内置的 **JWasm 一键检查 + 报错自动修复** 能快速拦截并修正大量语法错误。
- **局限**：小参数量化模型无法保证 100% 逻辑正确——**“JWasm 0 错误”不等于“运行逻辑完全无误”**（例如复杂多子程序题可能出现中断号笔误、循环行列颠倒或寄存器保护遗漏）。
- **最佳实践**：生成后务必执行「JWasm 实时汇编检查」→ 保存 `.ASM` → 在 **DOSBox 0.74** / **DEBUG** 中实跑验证输入输出与边界条件。

---

## 五、项目目录结构

```text
huibianmoxing/
├── README.md                                  # 项目总览与使用文档
├── docs/
│   ├── VERSION_HISTORY.md                     # V1.0 至 V1.5+ 版本迭代记录、遗留问题与复测方法
│   ├── v15_results.json                       # V1.5 完整题面 8 题实测明细
│   ├── IMPLEMENTATION_GUIDE.md                # 项目想法、6阶段Prompt演进与完整实施步骤手册
│   └── DOSBOX_LAB_GUIDE.md                    # 机房 DOSBox 0.74 便携环境与调试指令速查手册
├── app/
│   ├── main_gui.py                            # 零第三方依赖 Tkinter 桌面界面（离线推理+RAG+JWasm修复闭环）
│   ├── answering.py                           # 五类题型分流、提示词构建、DRY 采样参数与代码块提取
│   ├── annotations.py                         # 基于指令静态分析的保守逐行中文注释器
│   ├── dos_io.py                              # DOS INT 21H 约定与静态程序/说明一致性检查器
│   ├── range_count.py                         # 四方向可组合单行 0AH 参数化模板引擎
│   ├── rag_engine.py                          # 零依赖 SQLite BM25 本地汇编检索引擎
│   └── asm_checker.py                         # 调用 JWASM.EXE 自动判别 EXE/COM 并返回实时编译结果
├── examples/
│   ├── COUNT_AX.ASM                           # 单行范围计数 (a~x) 模板示例源码
│   └── UPPER.ASM                              # 单字符小写转大写参考源码
├── tests/                                     # 题型分流、注释/DOS检查、模板引擎与 RAG 回归单元测试
├── app_config.json                            # 本地离线推理与界面默认配置 (ctx=12288, max_tokens=5120)
├── configs/
│   ├── colab_qwen3_4b.yaml                    # Colab Pro Qwen3-4B BF16 LoRA 训练配置
│   └── qlora_4070_8g.yaml                     # 本机 8GB 显存备用 QLoRA 配置
├── colab/
│   └── train_qwen3_4b_asm8086_colab.ipynb     # Google Colab Pro 一键微调 + 合并 + 转 GGUF 笔记本
├── colab_upload/
│   └── asm8086_colab_bundle.zip               # 一键上传 Colab 的校验数据包 (126 KB)
├── raw_materials/
│   ├── pdf_labs_2_1_to_2_4.md                 # 教材实验 2.1~2.4 题目与提示转录
│   └── my_labs/                               # 实验 2.1~2.4 实测通过的 .ASM 源码与说明
├── data/
│   ├── manifest.json                          # 33 份源资料 SHA256 可追溯清单
│   ├── curated/all_samples.jsonl              # 175 条精选 8086 汇编样本
│   └── sft/                                   # Train(133) / Val(19) / Test(23) + dataset_summary.json
├── scripts/
│   ├── 01_extract_asm_materials.py            # 课程 PPT/PPTX/文本去重清洗提取
│   ├── 01b_generate_curated_samples.py        # 汇总 5 大题库模块并自动匹配本地 RAG
│   ├── 02_build_dataset.py                    # 全量 JWasm 校验 + 防泄漏分组切分 + 打包 Colab zip
│   ├── 03_train_qlora.py                      # 本地 GPU 备用微调脚本
│   ├── 04_merge_lora.py                       # CPU FP16 无损合并 LoRA 脚本
│   ├── 05_eval_asm.py                         # 自动化 Assemble@1 / Assemble@Fix1 评测脚本
│   ├── 06_verify_portable_usb.py              # U 盘便携包端到端验收脚本
│   ├── generate_colab_notebook.py             # 生成并语法校验 Colab .ipynb
│   ├── prepare_github_release.py              # 将 2.33GB GGUF 无损分卷并打包 GitHub Release 资产
│   ├── build_portable.ps1                     # PyInstaller 一键打包 U 盘便携目录脚本
│   └── dataset_parts/                         # 5 个模块化 8086 题库与 JWasm 报错修复对源码
├── tools/
│   └── JWASM.EXE                              # 314 KB 便携 8086 原生汇编校验器
├── eval_asm_report.json                       # 23 道未见测试题纯 CPU 评测完整结果
└── .gitignore
```

---

## 六、获取模型与一键运行指南

> 由于量化后的模型 `qwen3-4b-asm8086-q4_k_m.gguf` 体积为 **2.33 GiB**（超出 GitHub 单文件 100 MB 与 Release 单附件 2 GiB 限制），完整模型已无损切分为两个分卷发布在本仓库的 **[GitHub Releases (`v1.0.0`)](https://github.com/alggiaosby/huibianmoxing/releases/tag/v1.0.0)**。

### 方式 A：直接运行免安装便携版（无需 Python 环境）
1. 前往本仓库 **Releases (`v1.0.0`)** 下载 4 个文件到同一文件夹：
   - `Asm8086Assistant-portable-shell-win64.zip`（离线界面 + CPU 版 `llama-server.exe` + RAG 索引 + `JWASM.EXE` + VC++ 运行库）
   - `qwen3-4b-asm8086-q4_k_m.gguf.part1`
   - `qwen3-4b-asm8086-q4_k_m.gguf.part2`
   - `merge_model.bat`（及校验文件 `SHA256SUMS.txt`）
2. 解压 `Asm8086Assistant-portable-shell-win64.zip` 得到 `Asm8086Assistant\` 目录；
3. 双击运行 `merge_model.bat`（约 5 秒无损合并并校验 SHA256），将生成的 `qwen3-4b-asm8086-q4_k_m.gguf` 放入 `Asm8086Assistant\models\`；
4. 整个 `Asm8086Assistant` 文件夹即可拷入 U 盘，在任意断网 Windows 电脑双击 `启动8086汇编助手.bat` 使用！

### 方式 B：从源码复现训练与打包
详细步骤、每条命令与避坑指南请查阅 **[docs/IMPLEMENTATION_GUIDE.md](docs/IMPLEMENTATION_GUIDE.md)**。
