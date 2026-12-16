# app/main_gui.py
"""
8086 汇编语言（MASM / DOSBox 0.74）纯离线 U 盘桌面编程助手。
特性：
- 仅依赖 Python 标准库 (tkinter / urllib / sqlite3)，打包体积极小
- 后台静默运行本机 llama-server.exe (127.0.0.1 随机端口，绕过系统代理，绝不联网)
- 集成零依赖本地 8086 课件/实验教程 BM25 RAG
- 集成随身 JWASM.EXE 一键实时汇编校验 + 报错自动回传本地模型修复
"""
import atexit
import json
import os
import queue
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog

from rag_engine import LocalRAGEngine
from asm_checker import check_asm_with_jwasm

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

SYSTEM_PROMPT = (
    "你是一名 16 位 8086 汇编语言（MASM / JWasm / DOSBox 0.74）课程离线编程助手。"
    "请严格遵守 16 位实模式 8086 指令规范：使用循环结构（严禁手动展开重复代码块），"
    "严禁使用 32 位寄存器（如 EAX/ESI）或非法间址（如 [CX]/[AX]）；"
    "合理初始化 DS/ES 段寄存器；避免把变量命名为 MASM/JWasm 保留字（如 C/STR/MASK/SIZE）；"
    "使用 INT 21H（01H/02H/09H/0AH/4CH）进行 DOS 输入输出；字符串以 '$' 结尾；"
    "若提供了相近 8086 范例代码，请参考其已验证的段与循环骨架，并严格按当前题目要求精准修改所有细节（如范围、分隔符、变量名、EXE/COM 格式），不得照抄不改。"
    "请先给出完整可汇编的 ```asm 代码块，再附上简短实现说明与 DOSBox/DEBUG 验证步骤。"
)


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def extract_asm_code(markdown_text: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", markdown_text, flags=re.DOTALL)
    blocks = re.findall(r"```[a-zA-Z0-9_+-]*\r?\n(.*?)```", cleaned, flags=re.DOTALL)
    if blocks:
        return max(blocks, key=len).strip().strip("`")
    return cleaned.strip().strip("`")


class LlamaServerManager:
    def __init__(self, base_dir: Path, cfg: dict):
        self.base_dir = base_dir
        self.cfg = cfg
        self.port = find_free_port()
        self.proc = None

    def start(self) -> tuple[bool, str]:
        server_exe = self.base_dir / self.cfg["server_rel_path"]
        model_rel = self.cfg["model_rel_path"]
        model_abs = self.base_dir / model_rel
        if not server_exe.exists():
            return False, f"找不到离线推理引擎：{server_exe}\n请确认 runtime\\llama-server.exe 存在。"
        if not model_abs.exists():
            models_dir = self.base_dir / "models"
            ggufs = sorted(models_dir.glob("*.gguf")) if models_dir.exists() else []
            if not ggufs:
                return False, f"找不到 GGUF 模型文件：{model_abs}\n请将量化后的 .gguf 模型放入 models 目录。"
            model_rel = ggufs[0].relative_to(self.base_dir).as_posix()

        threads = self.cfg.get("threads") or max(2, (os.cpu_count() or 4) // 2)
        cmd = [
            str(server_exe),
            "-m", model_rel,
            "--host", "127.0.0.1",
            "--port", str(self.port),
            "-c", str(self.cfg.get("ctx_size", 6144)),
            "-np", "1",
            "-t", str(threads),
            "-ngl", str(self.cfg.get("gpu_layers", 0)),
        ]
        creationflags = 0x08000000 if os.name == "nt" else 0
        self.proc = subprocess.Popen(
            cmd,
            cwd=str(self.base_dir),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            creationflags=creationflags,
        )
        atexit.register(self.stop)

        url = f"http://127.0.0.1:{self.port}/health"
        deadline = time.time() + 120
        while time.time() < deadline:
            if self.proc.poll() is not None:
                err = self.proc.stderr.read().decode("utf-8", errors="replace") if self.proc.stderr else ""
                return False, f"推理引擎异常退出（代码 {self.proc.returncode}）：\n{err[-500:]}"
            try:
                with NO_PROXY_OPENER.open(url, timeout=2) as resp:
                    if resp.status == 200:
                        return True, f"纯离线就绪 | 127.0.0.1:{self.port} | 模型: {Path(model_rel).name}"
            except Exception:
                time.sleep(0.5)
        return False, "模型加载超时（120秒），请检查内存是否充足或改用更小量化模型。"

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=3)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
        self.proc = None


class AsmAssistantApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("8086 汇编离线编程助手（MASM / DOSBox · 纯本地断网版）")
        self.root.geometry("1080x780")

        self.base_dir = get_base_dir()
        self.cfg = self._load_config()
        self.server = LlamaServerManager(self.base_dir, self.cfg)
        self.rag = LocalRAGEngine(self.base_dir / self.cfg.get("rag_db_rel_path", "rag_data/rag_index.db"))
        self.jwasm_path = self.base_dir / self.cfg.get("jwasm_rel_path", "tools/JWASM.EXE")

        self.ui_queue: queue.Queue = queue.Queue()
        self.stop_flag = threading.Event()
        self.generating = False
        self.last_jwasm_error = ""
        self.last_question = ""

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(70, self._poll_queue)
        threading.Thread(target=self._init_server_thread, daemon=True).start()

    def _load_config(self) -> dict:
        p = self.base_dir / "app_config.json"
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        return {
            "model_rel_path": "models/qwen3-4b-asm8086-q4_k_m.gguf",
            "server_rel_path": "runtime/llama-server.exe",
            "rag_db_rel_path": "rag_data/rag_index.db",
            "jwasm_rel_path": "tools/JWASM.EXE",
            "ctx_size": 6144,
            "threads": 4,
            "gpu_layers": 0,
            "temperature": 0.25,
            "max_tokens": 2560,
        }

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="目标格式:").pack(side=tk.LEFT)
        self.fmt_var = tk.StringVar(value="标准16位 EXE (MASM/JWasm -mz)")
        ttk.Combobox(
            top,
            textvariable=self.fmt_var,
            values=[
                "标准16位 EXE (MASM/JWasm -mz)",
                "COM 程序 (.model tiny / org 100h)",
                "自动选择",
            ],
            width=30,
            state="readonly",
        ).pack(side=tk.LEFT, padx=(4, 14))

        self.use_rag_var = tk.BooleanVar(value=len(self.rag.docs) > 0)
        ttk.Checkbutton(
            top,
            text=f"启用本地汇编课件 RAG（{len(self.rag.docs)} 段）",
            variable=self.use_rag_var,
            state=(tk.NORMAL if len(self.rag.docs) > 0 else tk.DISABLED),
        ).pack(side=tk.LEFT)

        jwasm_ok = "已就绪" if self.jwasm_path.exists() else "未找到"
        ttk.Label(top, text=f"离线汇编校验器 JWasm: {jwasm_ok}", foreground="#1f6b3a").pack(side=tk.RIGHT)

        # 输入区
        in_frame = ttk.LabelFrame(self.root, text="输入 8086 汇编实验题目 / 寄存器与 I/O 要求", padding=8)
        in_frame.pack(fill=tk.X, padx=10, pady=(0, 6))
        self.prompt_box = scrolledtext.ScrolledText(in_frame, height=6, font=("Consolas", 11))
        self.prompt_box.pack(fill=tk.X)

        # 操作按钮栏
        btn_bar = ttk.Frame(self.root, padding=(10, 2))
        btn_bar.pack(fill=tk.X)
        self.btn_gen = ttk.Button(btn_bar, text="生成汇编代码", command=self._on_generate, state=tk.DISABLED)
        self.btn_gen.pack(side=tk.LEFT)
        self.btn_stop = ttk.Button(btn_bar, text="停止生成", command=self._on_stop, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=6)
        self.btn_check = ttk.Button(btn_bar, text="JWasm 实时汇编检查", command=self._on_check_asm)
        self.btn_check.pack(side=tk.LEFT, padx=6)
        self.btn_fix = ttk.Button(btn_bar, text="根据报错自动修复", command=self._on_auto_fix, state=tk.DISABLED)
        self.btn_fix.pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_bar, text="仅复制 .ASM 代码", command=self._copy_code_only).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_bar, text="保存为 .ASM", command=self._save_asm_file).pack(side=tk.LEFT)
        ttk.Button(btn_bar, text="复制全部", command=self._copy_all).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_bar, text="清空", command=self._clear_all).pack(side=tk.RIGHT)

        # 输出区
        out_frame = ttk.LabelFrame(self.root, text="生成的 8086 MASM 汇编代码与说明", padding=8)
        out_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 4))
        self.output_box = scrolledtext.ScrolledText(out_frame, font=("Consolas", 11), wrap=tk.WORD)
        self.output_box.pack(fill=tk.BOTH, expand=True)

        # JWasm 校验日志区
        chk_frame = ttk.LabelFrame(self.root, text="JWasm 离线汇编校验结果", padding=6)
        chk_frame.pack(fill=tk.X, padx=10, pady=(0, 6))
        self.check_box = scrolledtext.ScrolledText(chk_frame, height=4, font=("Consolas", 10))
        self.check_box.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="正在加载本地离线模型，请稍候...")
        ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=(8, 4)).pack(
            fill=tk.X, side=tk.BOTTOM
        )

    def _init_server_thread(self):
        ok, msg = self.server.start()
        self.ui_queue.put(("server_ready", ok, msg))

    def _start_generation(self, user_prompt: str, banner: str = ""):
        if self.generating:
            return
        self.generating = True
        self.stop_flag.clear()
        self.last_jwasm_error = ""
        self.btn_gen.config(state=tk.DISABLED)
        self.btn_fix.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        self.output_box.delete("1.0", tk.END)
        self.check_box.delete("1.0", tk.END)
        if banner:
            self.output_box.insert(tk.END, banner)
        self.status_var.set("正在本地离线推理生成 8086 汇编代码...")
        threading.Thread(target=self._stream_inference, args=(user_prompt,), daemon=True).start()

    def _on_generate(self):
        question = self.prompt_box.get("1.0", tk.END).strip()
        if not question:
            messagebox.showwarning("提示", "请先输入 8086 汇编实验题目或要求。")
            return
        self.last_question = question

        fmt = self.fmt_var.get()
        fmt_hint = ""
        if "EXE" in fmt:
            fmt_hint = "\n格式要求：输出标准 16 位 DOS EXE 格式（DATA/STACK/CODE SEGMENT 或 .MODEL SMALL，可用 JWasm -mz 汇编）。"
        elif "COM" in fmt:
            fmt_hint = "\n格式要求：输出 16 位 DOS COM 格式（.8086 / .model tiny / org 100h，可用 JWasm -bin 汇编）。"

        rag_text = ""
        banner = ""
        if self.use_rag_var.get():
            spec_hits, code_hits = self.rag.retrieve_hybrid(question, spec_k=1, code_k=1)
            parts = []
            banner_items = []
            if spec_hits:
                for h in spec_hits:
                    parts.append(
                        f"【本地汇编课程规范（{h['source_file']} · {h['location']}）】\n{h['text'][:380]}\n"
                    )
                    banner_items.append(f"规范:{h['source_file']}({h['location']})")
            if code_hits:
                for c in code_hits:
                    parts.append(
                        f"【相近已验证 8086 范例（{c['source_file']}，请参考其循环与段结构并严格按下方题目要求修改细节）】\n"
                        f"```asm\n{c['text']}\n```\n"
                    )
                    banner_items.append(f"范例:{c['source_file']}")
            if parts:
                rag_text = "\n".join(parts) + "\n"
                banner = "【命中本地混合 RAG】" + "；".join(banner_items) + "\n" + "-" * 66 + "\n"

        user_prompt = f"{rag_text}【实验题目】\n{question}{fmt_hint}"
        self._start_generation(user_prompt, banner=banner)

    def _on_check_asm(self):
        text = self.output_box.get("1.0", tk.END).strip()
        if not text:
            messagebox.showinfo("提示", "当前没有可校验的代码。")
            return
        code = extract_asm_code(text)
        res = check_asm_with_jwasm(code, self.jwasm_path)
        self.check_box.delete("1.0", tk.END)
        if res["ok"]:
            self.last_jwasm_error = ""
            self.btn_fix.config(state=tk.DISABLED)
            self.check_box.insert(
                tk.END,
                f"[通过] JWasm 离线汇编零错误！模式: {res['mode']} | 目标文件大小: {res['output_bytes']} 字节\n{res['message']}",
            )
            self.status_var.set("JWasm 离线汇编校验通过（0 错误）。")
        else:
            self.last_jwasm_error = res["message"]
            if self.server.proc is not None and not self.generating:
                self.btn_fix.config(state=tk.NORMAL)
            self.check_box.insert(
                tk.END,
                f"[汇编报错] 模式: {res['mode']}\n{res['message']}\n提示：可点击“根据报错自动修复”让本地模型重新修正代码。",
            )
            self.status_var.set("JWasm 检测到汇编错误，请查看下方日志或点击自动修复。")

    def _on_auto_fix(self):
        if not self.last_jwasm_error:
            return
        code = extract_asm_code(self.output_box.get("1.0", tk.END))[:8000]
        fix_prompt = (
            f"【原实验题目】\n{self.last_question}\n\n"
            f"【上一次生成的 8086 汇编代码】\n```asm\n{code}\n```\n\n"
            f"【JWasm 汇编器报错信息】\n{self.last_jwasm_error}\n\n"
            "请精准修复上述汇编错误，输出修正后的完整、可直接被 JWasm 零错误汇编的 ```asm 代码，并简述修改点。"
        )
        self._start_generation(fix_prompt, banner="【正在根据 JWasm 报错进行本地自动修复】\n" + "-" * 66 + "\n")

    def _stream_inference(self, user_prompt: str):
        url = f"http://127.0.0.1:{self.server.port}/v1/chat/completions"
        payload = {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": float(self.cfg.get("temperature", 0.25)),
            "top_p": 0.85,
            "top_k": 20,
            "repeat_penalty": 1.0,
            "presence_penalty": 0.25,
            "dry_multiplier": 0.8,
            "dry_base": 1.75,
            "dry_allowed_length": 3,
            "dry_penalty_last_n": 256,
            "max_tokens": int(self.cfg.get("max_tokens", 2560)),
            "stream": True,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        t0 = time.time()
        tok_n = 0
        try:
            with NO_PROXY_OPENER.open(req, timeout=300) as resp:
                for raw in resp:
                    if self.stop_flag.is_set():
                        break
                    line = raw.decode("utf-8", errors="ignore").strip()
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    chunk = json.loads(data_str)
                    delta = chunk["choices"][0].get("delta", {}).get("content", "")
                    if delta:
                        tok_n += 1
                        self.ui_queue.put(("token", delta))
            dt = max(0.01, time.time() - t0)
            self.ui_queue.put(("done", f"生成完成（耗时 {dt:.1f}s，纯离线 127.0.0.1），建议点击“JWasm 实时汇编检查”验证。"))
        except Exception as e:
            self.ui_queue.put(("done", f"推理中断或出错：{e}"))

    def _poll_queue(self):
        try:
            while True:
                item = self.ui_queue.get_nowait()
                kind = item[0]
                if kind == "server_ready":
                    _, ok, msg = item
                    self.status_var.set(msg)
                    if ok:
                        self.btn_gen.config(state=tk.NORMAL)
                    else:
                        messagebox.showerror("模型引擎启动提示", msg)
                elif kind == "token":
                    self.output_box.insert(tk.END, item[1])
                    self.output_box.see(tk.END)
                elif kind == "done":
                    self.generating = False
                    self.btn_gen.config(state=tk.NORMAL)
                    self.btn_stop.config(state=tk.DISABLED)
                    self.status_var.set(item[1])
        except queue.Empty:
            pass
        self.root.after(60, self._poll_queue)

    def _on_stop(self):
        self.stop_flag.set()

    def _copy_code_only(self):
        code = extract_asm_code(self.output_box.get("1.0", tk.END))
        self.root.clipboard_clear()
        self.root.clipboard_append(code)
        self.status_var.set("已复制提取出的 .ASM 代码到剪贴板。")

    def _save_asm_file(self):
        code = extract_asm_code(self.output_box.get("1.0", tk.END))
        if not code:
            messagebox.showinfo("提示", "当前没有可保存的代码。")
            return
        fp = filedialog.asksaveasfilename(
            title="保存为 8086 汇编文件",
            defaultextension=".ASM",
            filetypes=[("8086 Assembly", "*.ASM;*.asm"), ("All Files", "*.*")],
        )
        if fp:
            Path(fp).write_text(code, encoding="utf-8")
            self.status_var.set(f"已保存：{fp}")

    def _copy_all(self):
        text = self.output_box.get("1.0", tk.END).strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_var.set("已复制全部输出到剪贴板。")

    def _clear_all(self):
        self.prompt_box.delete("1.0", tk.END)
        self.output_box.delete("1.0", tk.END)
        self.check_box.delete("1.0", tk.END)
        self.btn_fix.config(state=tk.DISABLED)

    def _on_close(self):
        self.stop_flag.set()
        self.server.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    AsmAssistantApp(root)
    root.mainloop()
