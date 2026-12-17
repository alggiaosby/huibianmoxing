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
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog

from rag_engine import LocalRAGEngine
from asm_checker import check_asm_with_jwasm

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

from dos_io import diagnostics
from annotations import annotated_reply
from range_count import preset
from answering import TASKS, prepare, repair, payload, extract_asm_code


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LlamaServerManager:
    def __init__(self, base_dir: Path, cfg: dict):
        self.base_dir = base_dir
        self.cfg = cfg
        self.port = find_free_port()
        self.proc = None
        self._stderr_file = None
        self._stderr_path: Path | None = None

    def _resolve_server_and_model(self) -> tuple[Path | None, str | None, str]:
        server_exe = self.base_dir / self.cfg["server_rel_path"]
        if not server_exe.exists() and not getattr(sys, "frozen", False):
            dev_exe = self.base_dir / "tools" / "llama-bin" / "llama-server.exe"
            if dev_exe.exists():
                server_exe = dev_exe
        if not server_exe.exists():
            return None, None, f"找不到离线推理引擎：{server_exe}\n请确认 runtime\\llama-server.exe 存在。"

        model_rel = self.cfg["model_rel_path"]
        model_abs = self.base_dir / model_rel
        if not model_abs.exists():
            search_dirs = [self.base_dir / "models"]
            if not getattr(sys, "frozen", False):
                search_dirs.append(self.base_dir / "work_models" / "gguf")
            ggufs = [p for d in search_dirs if d.exists() for p in sorted(d.glob("*.gguf"))]
            if not ggufs:
                return None, None, f"找不到 GGUF 模型文件：{model_abs}\n请将量化后的 .gguf 模型放入 models 目录。"
            model_rel = ggufs[0].relative_to(self.base_dir).as_posix()
        return server_exe, model_rel, ""

    def _read_stderr_tail(self, limit: int = 800) -> str:
        if not self._stderr_path or not self._stderr_path.exists():
            return ""
        try:
            if self._stderr_file:
                self._stderr_file.flush()
            return self._stderr_path.read_text(encoding="utf-8", errors="replace")[-limit:].strip()
        except Exception:
            return ""

    def _cleanup_stderr(self):
        if self._stderr_file:
            try:
                self._stderr_file.close()
            except Exception:
                pass
            self._stderr_file = None
        if self._stderr_path:
            try:
                self._stderr_path.unlink(missing_ok=True)
            except Exception:
                pass
            self._stderr_path = None

    def start(self) -> tuple[bool, str]:
        server_exe, model_rel, err_msg = self._resolve_server_and_model()
        if not server_exe or not model_rel:
            return False, err_msg

        threads = self.cfg.get("threads") or max(2, (os.cpu_count() or 4) // 2)
        cmd = [
            str(server_exe),
            "-m", model_rel,
            "--host", "127.0.0.1",
            "--port", str(self.port),
            "-c", str(self.cfg.get("ctx_size", 12288)),
            "-np", "1",
            "-t", str(threads),
            "-ngl", str(self.cfg.get("gpu_layers", 0)),
        ]
        creationflags = 0x08000000 if os.name == "nt" else 0
        self._cleanup_stderr()
        tmp = tempfile.NamedTemporaryFile(prefix="llama_srv_", suffix=".log", delete=False)
        self._stderr_file = tmp
        self._stderr_path = Path(tmp.name)
        self.proc = subprocess.Popen(
            cmd,
            cwd=str(self.base_dir),
            stdout=subprocess.DEVNULL,
            stderr=self._stderr_file,
            creationflags=creationflags,
        )
        atexit.register(self.stop)

        url = f"http://127.0.0.1:{self.port}/health"
        deadline = time.time() + 120
        while time.time() < deadline:
            if self.proc.poll() is not None:
                err = self._read_stderr_tail()
                rc = self.proc.returncode
                self._cleanup_stderr()
                return False, f"推理引擎异常退出（代码 {rc}）：\n{err or '（无stderr输出，请检查 DLL 或模型完整性）'}"
            try:
                with NO_PROXY_OPENER.open(url, timeout=2) as resp:
                    if resp.status == 200:
                        return True, f"纯离线就绪 | 127.0.0.1:{self.port} | 模型: {Path(model_rel).name}"
            except Exception:
                time.sleep(0.5)
        err = self._read_stderr_tail()
        self.stop()
        return False, f"模型加载超时（120秒），请检查内存是否充足或改用更小量化模型。\n{err}"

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
        self._cleanup_stderr()


class AsmAssistantApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("8086 汇编助手 V1.6（MASM / DOSBox · 纯本地断网版）")
        self.root.geometry("1080x780")

        self.base_dir = get_base_dir()
        self.cfg = self._load_config()
        self.server = LlamaServerManager(self.base_dir, self.cfg)
        self.rag = LocalRAGEngine(self.base_dir / self.cfg.get("rag_db_rel_path", "rag_data/rag_index.db"))
        self.jwasm_path = self.base_dir / self.cfg.get("jwasm_rel_path", "tools/JWASM.EXE")

        self.ui_queue: queue.Queue = queue.Queue()
        self.stop_flag = threading.Event()
        self.generating = False
        self.server_ok = False
        self._active_resp = None
        self.answer_banner = ""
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
            "ctx_size": 12288,
            "threads": 4,
            "gpu_layers": 0,
            "temperature": 0.15,
            "max_tokens": 5120,
        }

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=tk.X)

        self.task_var = tk.StringVar(value="自动")
        ttk.Combobox(top, textvariable=self.task_var, values=["自动", *TASKS],
                     width=8, state="readonly").pack(side=tk.LEFT, padx=5)
        ttk.Label(top, text="目标格式:").pack(side=tk.LEFT)
        self.fmt_var = tk.StringVar(value="自动选择")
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
        in_frame = ttk.LabelFrame(self.root, text="输入课程问题、程序或实验要求", padding=8)
        in_frame.pack(fill=tk.X, padx=10, pady=(0, 6))
        self.prompt_box = scrolledtext.ScrolledText(in_frame, height=6, font=("Consolas", 11))
        self.prompt_box.pack(fill=tk.X)

        # 操作按钮栏
        btn_bar = ttk.Frame(self.root, padding=(10, 2))
        btn_bar.pack(fill=tk.X)
        self.btn_gen = ttk.Button(btn_bar, text="开始回答", command=self._on_generate, state=tk.DISABLED)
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
        out_frame = ttk.LabelFrame(self.root, text="回答与参考资料", padding=8)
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

    def _start_generation(self, user_prompt: tuple, banner: str = ""):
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
        self.answer_banner = banner
        if banner:
            self.output_box.insert(tk.END, banner)
        task_name = user_prompt[0] if user_prompt else ""
        if task_name in ("编程", "纠错"):
            self.status_var.set("正在生成代码草稿，结束后逐行标注…")
        else:
            self.status_var.set(f"正在生成【{task_name or '回答'}】…")
        threading.Thread(target=self._stream_inference, args=(user_prompt,), daemon=True).start()

    def _on_generate(self):
        question = self.prompt_box.get("1.0", tk.END).strip()
        if not question:
            messagebox.showwarning("提示", "请先输入 8086 汇编实验题目或要求。")
            return
        self.last_question = question

        answer = preset(question, self.fmt_var.get(), self.task_var.get())
        if answer:
            self.last_jwasm_error = ""
            self.btn_fix.config(state=tk.DISABLED)
            self.check_box.delete("1.0", tk.END)
            self.output_box.delete("1.0", tk.END)
            self.output_box.insert(tk.END, answer)
            self.status_var.set("已按题目关键知识点生成预设模板程序，可用 JWasm 检查。")
            return

        request, banner = prepare(question, self.rag if self.use_rag_var.get() else None,
                                  self.fmt_var.get(), self.task_var.get())
        self._start_generation(request, banner)

    def _on_check_asm(self):
        text = self.output_box.get("1.0", tk.END).strip()
        if not text:
            messagebox.showinfo("提示", "当前没有可校验的代码。")
            return
        code = extract_asm_code(text)
        if not code:
            self.status_var.set("未找到完整汇编代码块。")
            return
        res = check_asm_with_jwasm(code, self.jwasm_path)
        self.check_box.delete("1.0", tk.END)
        notes = diagnostics(code, self.last_question, text.replace(code, ""))
        if res["ok"] and notes:
            res["ok"] = False
            res["message"] = "汇编已通过，以下是逻辑或说明疑点：\n" + "\n".join(notes)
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
                f"[需要检查] 模式: {res['mode']}\n{res['message']}\n提示：可点击“根据报错自动修复”让本地模型重新修正代码。",
            )
            self.status_var.set("请核对代码或说明，请查看下方日志或点击自动修复。")

    def _on_auto_fix(self):
        if not self.last_jwasm_error:
            return
        code = extract_asm_code(self.output_box.get("1.0", tk.END))
        if code:
            self._start_generation(repair(self.last_question, code, self.last_jwasm_error), "【纠错】\n")

    def _stream_inference(self, request):
        url = f"http://127.0.0.1:{self.server.port}/v1/chat/completions"
        body = payload(request, self.cfg, stream=True)
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        t0 = time.time()
        generated = []
        finish = None
        try:
            with NO_PROXY_OPENER.open(req, timeout=300) as resp:
                self._active_resp = resp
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
                    finish = chunk["choices"][0].get("finish_reason") or finish
                    delta = chunk["choices"][0].get("delta", {}).get("content", "")
                    if delta:
                        generated.append(delta)
                        self.ui_queue.put(("token", delta))
            dt = max(0.01, time.time() - t0)
            status = "已停止" if self.stop_flag.is_set() else (
                "生成完成" if finish == "stop" else "回答可能不完整，请检查长度或分段提问")
            raw_reply = "".join(generated)
            if raw_reply:
                reply = annotated_reply(raw_reply)
                self.ui_queue.put(("annotated", reply))
                code = extract_asm_code(reply)
                if code and request[0] in ("编程", "纠错"):
                    notes = diagnostics(code, self.last_question, reply.replace(code, ""))
                    if notes:
                        status = "发现需要核对的问题"
                        self.ui_queue.put(("token", "\n\n【程序检查】\n" + "\n".join(notes)))
            self.ui_queue.put(("done", f"{status}（耗时 {dt:.1f}s）"))
        except Exception as e:
            if self.stop_flag.is_set():
                dt = max(0.01, time.time() - t0)
                self.ui_queue.put(("done", f"已停止（耗时 {dt:.1f}s）"))
            else:
                self.ui_queue.put(("done", f"推理中断或出错：{e}"))
        finally:
            self._active_resp = None

    def _poll_queue(self):
        try:
            while True:
                item = self.ui_queue.get_nowait()
                kind = item[0]
                if kind == "server_ready":
                    _, ok, msg = item
                    self.server_ok = ok
                    self.status_var.set(msg)
                    if ok:
                        self.btn_gen.config(state=tk.NORMAL)
                    else:
                        messagebox.showerror("模型引擎启动提示", msg)
                elif kind == "annotated":
                    self.output_box.delete("1.0", tk.END)
                    self.output_box.insert(tk.END, self.answer_banner + item[1])
                    self.output_box.see("1.0")
                elif kind == "token":
                    self.output_box.insert(tk.END, item[1])
                    self.output_box.see(tk.END)
                elif kind == "done":
                    self.generating = False
                    if self.server_ok:
                        self.btn_gen.config(state=tk.NORMAL)
                    self.btn_stop.config(state=tk.DISABLED)
                    self.status_var.set(item[1])
        except queue.Empty:
            pass
        self.root.after(60, self._poll_queue)

    def _on_stop(self):
        self.stop_flag.set()
        resp = self._active_resp
        if resp is not None:
            try:
                resp.close()
            except Exception:
                pass

    def _copy_code_only(self):
        code = extract_asm_code(self.output_box.get("1.0", tk.END))
        if not code:
            self.status_var.set("未找到完整汇编代码块。")
            return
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
        self.last_question = ""
        self.last_jwasm_error = ""
        self.answer_banner = ""
        self.btn_fix.config(state=tk.DISABLED)

    def _on_close(self):
        self.stop_flag.set()
        self.server.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    AsmAssistantApp(root)
    root.mainloop()
