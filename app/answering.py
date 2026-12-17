"""Shared desktop and offline evaluation policy."""
import re
from dos_io import IO_RULES

TASKS = {
    "概念": "直接解答概念，必要时给一两条指令示例。不要生成完整程序。",
    "计算": "列出已知量、进制、计算过程和结果。缺少条件时指出缺失项。不要写完整程序。",
    "读程序": "按照给出的代码逐步分析寄存器、内存和标志位，说明运行结果，不改写程序。",
    "编程": "先给出完整的 ```asm 代码块，使用循环，遵守题目格式，正确初始化段寄存器。随后简述验证方法。",
    "纠错": "定位错误并给出完整的修正版 ```asm 代码块，简述原因，保留原有功能和格式。",
}

# Reviewed facts for common 8086 confusions. Only add matching material.
FACTS = {
    "MOV": "MOV 复制源操作数的值，可在寄存器间传送，如 MOV AX,BX。MOV AX,[BX] 读取 DS:BX 处的一个字。普通 MOV 不能直接在两个内存操作数间传送。",
    "LEA": "LEA AX,[BX+SI] 将有效地址的偏移量 BX+SI 送入 AX，不读取该地址中的数据，也不加段基址。",
    "CF": "加法的 CF 表示无符号进位，减法的 CF 表示无符号借位。8 位 FFH+01H 得 00H，CF=1，OF=0。",
    "OF": "OF 表示有符号溢出。8 位 7FH+01H 得 80H，OF=1，CF=0。",
    "寻址": "8086 的 16 位内存寻址允许 BX、BP、SI、DI 单独使用，或一个基址 BX/BP 配一个变址 SI/DI，可加位移。编码不支持 [CX] 或 [AX]。",
    "物理地址": "原始 8086 的物理地址为 (段值×10H+偏移量) 的低 20 位。",
    "0AH": "DOS INT 21H，AH=0AH，DS:DX 指向输入缓冲区。首字节为容量（含回车），第二字节初始为零，返回实际长度（不含回车），从偏移 2 起存字符和末尾回车。例如最多输入 20 个字符可用 BUF DB 21,0,21 DUP(?)。不会自动添加 $。",
    "09H": "DOS INT 21H，AH=09H，从 DS:DX 输出到 $ 为止。其他字符串是否使用 $ 取决于接口。",
}


def classify(q):
    if re.search(r"报错|纠错|修复|改错|修改以下|修正代码|Error A\d+", q, re.I):
        return "纠错"
    if re.search(r"并输出|逐行打印|编写|编程实现|写出.*程序|写.{0,10}(程序|代码)|完整代码|生成.*汇编|用汇编实现", q):
        return "编程"
    if re.search(r"分析.*(程序|代码)|执行后|运行结果|逐行|读程序|解释.*代码", q):
        return "读程序"
    if re.search(r"计算|求出|是多少|求.*地址", q):
        return "计算"
    if re.search(r"什么|为什么|解释|区别|如何理解|怎么用|怎样理解|原理|含义|定义|能否|[?？]", q):
        return "概念"
    if re.search(r"实验\s*\d|程序|实现|输出|显示|排序|统计|查找|输入|键入|读入|判断.*是否|EXE|(?<![A-Za-z])COM(?![A-Za-z])|汇编代码", q, re.I):
        return "编程"
    return "概念"


def prepare(q, rag=None, fmt="", task="自动"):
    task = classify(q) if task == "自动" else task
    system = "你是8086实模式课程助教，使用16位 MASM/JWasm 和 DOSBox。用中文回答，依据相关资料，条件不足时说明。"+TASKS[task]
    if task in ("编程", "纠错"):
        system += "\n" + IO_RULES + "代码须严格遵守16位8086规范并可直接通过 JWasm 汇编；说明只引用实际生成的代码，不宣称运行验证成功。"
    context, sources = [], []
    if task in ("概念", "计算", "读程序"):
        words = set(re.findall(r"[A-Z0-9]+", q.upper()))
        if "间址" in q or re.search(r"\[(CX|AX)\]", q, re.I):
            words.add("寻址")
        if "21H" in words:
            if "9H" in words:
                words.add("09H")
            if re.search(r"(?<![A-Z0-9=])0?AH\s*功能(?!号)", q.upper()):
                words.add("0AH")
        facts = [v for k,v in FACTS.items() if (k in words or (not k.isascii() and k in q))
                 and (k not in ("0AH","09H") or "21H" in words)]
        if facts:
            system += "\n课程要点（只使用与问题相关的部分）\n" + "\n".join(facts)
            sources.append("内置知识点")
    if rag and task != "纠错":
        specs, codes = rag.retrieve_hybrid(q, code_k=int(task == "编程"), prefer_fmt=fmt)
        for h in specs + codes:
            if h in specs and "内置知识点" in sources:
                continue
            name = h["source_file"] + " · " + h["location"]
            sources.append(name)
            context.append("【参考资料 "+name+"】\n"+h["text"])
    if task == "编程":
        if "COM" in fmt:
            q += "\n要求 DOS COM 格式，.model tiny 和 org 100h。"
        elif "EXE" in fmt:
            q += "\n要求 DOS EXE 格式，使用 .model small 或完整段定义。"
    prompt = "\n\n".join(context + ["【"+task+"】\n"+q])
    return (task, system, prompt), "【"+task+"】"+"；".join(sources)+"\n"


def repair(q, code, error):
    body = (
        f"【原实验题目】\n{q}\n\n"
        f"【上一次生成的 8086 汇编代码】\n```asm\n{code}\n```\n\n"
        f"【JWasm 汇编器报错信息】\n{error}\n\n"
        "请精准修复上述汇编错误，输出修正后的完整、可直接被 JWasm 零错误汇编的 ```asm 代码，并简述修改点。"
    )
    return prepare(body, task="纠错")[0]


def payload(request, cfg, stream=False):
    task, system, prompt = request
    limit = int(cfg.get("max_tokens", 5120))
    if task in ("概念", "计算"):
        limit = min(limit, 768)
    return dict(messages=[dict(role="system", content=system), dict(role="user", content=prompt)],
                temperature=float(cfg.get("temperature", .15)), top_p=.85, top_k=20,
                repeat_penalty=1., presence_penalty=.25, dry_multiplier=.8, dry_base=1.75,
                dry_allowed_length=3, dry_penalty_last_n=256, max_tokens=limit, stream=stream)


def extract_asm_code(text):
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    blocks = re.findall(r"```(?:asm|assembly|masm|x86asm|nasm)?[ \t]*\r?\n(.*?)```", cleaned, re.I | re.S)
    if blocks:
        return max(blocks, key=len).strip()
    cleaned = re.sub(r"^【[^\n]*\n", "", cleaned).strip()
    if "```" not in cleaned and re.search(r"(?im)^\s*(?:\.8086|\.model|org\s+100h|\w+\s+segment)\b", cleaned):
        return cleaned
    return ""
