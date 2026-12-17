"""DOS I/O conventions and conservative static checks for generated 8086 listings."""
import re

IO_RULES = """INT 21H 约定：01H 回显输入并将字符返回 AL。02H 输出 DL 中的字符，不能用 LEA DX 传地址。
09H 输出 DS:DX 指向的以 '$' 结束的串，换行可用 DB 0DH,0AH,'$'。
0AH 输入缓冲区容量包括回车，读一个字符至少 DB 2,0,2 DUP(?)，先检查实际长度。
跨 DOS 调用先保存 AL。说明只能描述本程序实际执行的操作。"""

_REG16 = {"AX", "BX", "CX", "DX", "SI", "DI", "BP", "SP"}


def single_case(q):
    return bool(
        re.search(r"小写.{0,35}大写|大写.{0,35}小写", q)
        and not re.search(r"字符串|一串|一行|多个|数组|批量|文件|整行|所有字母|转换后的|计数|个数|统计", q)
    )


def _strip_comment(line: str) -> str:
    """Strip assembly comment starting at ';' while preserving quoted strings."""
    m = re.match(r"""(?:'[^']*'|"[^"]*"|[^;'"])*""", line)
    return m[0].strip() if m else ""


def _parse_int(token: str):
    t = token.strip().upper()
    try:
        if t.endswith("H") and len(t) > 1:
            return int(t[:-1], 16)
        return int(t)
    except ValueError:
        return None


def _collect_db_decls(lines: list[str]) -> dict[str, str]:
    """Collect DB declarations including anonymous multi-line DB continuations."""
    decls: dict[str, str] = {}
    current = None
    for ln in lines:
        m = re.match(r"^([A-Z_@?$][A-Z0-9_@?$]*)\s+DB\s+(.+)$", ln)
        if m:
            current = m[1]
            decls[current] = m[2]
            continue
        if current is not None:
            m_cont = re.match(r"^DB\s+(.+)$", ln)
            if m_cont:
                decls[current] += ", " + m_cont[1]
                continue
            current = None
    return decls


def diagnostics(code, question="", explanation=""):
    stripped_lines = [_strip_comment(x).upper() for x in code.splitlines()]
    lines = [x for x in stripped_lines if x]
    body = "\n".join(lines)
    decls = _collect_db_decls(lines)
    warnings = []

    def add_warn(msg: str):
        if msg not in warnings:
            warnings.append(msg)

    # Track label definitions, PROC definitions, and EXTRN symbols for undefined CALL detection.
    defined_syms = set(decls.keys())
    for ln in lines:
        lbl = re.match(r"^([A-Z_@?$][A-Z0-9_@?$]*):", ln)
        if lbl:
            defined_syms.add(lbl[1])
        proc = re.match(r"^([A-Z_@?$][A-Z0-9_@?$]*)\s+(?:PROC|EQU|DW|DD|LABEL|MACRO)\b", ln)
        if proc:
            defined_syms.add(proc[1])
        ext = re.match(r"^EXTRN\s+(.+)$", ln)
        if ext:
            for item in ext[1].split(","):
                sym = item.strip().split(":")[0].strip()
                if sym:
                    defined_syms.add(sym)

    # Order-independent static scan of INT 21H calls and undefined CALL targets.
    ah = None
    dx_sym = None
    dx_is_addr = False
    writes_dollar = bool(re.search(r"MOV\s+[^,]+,\s*(?:'\$'|\"\$\"|0?24H|\b36\b)", body))

    for ln in lines:
        # Remove leading label on the same line, resetting register tracking at control-flow merge.
        lbl = re.match(r"^([A-Z_@?$][A-Z0-9_@?$]*):\s*(.*)$", ln)
        if lbl:
            ah = None
            dx_sym = None
            dx_is_addr = False
            ln = lbl[2].strip()
            if not ln:
                continue

        parts = ln.split(None, 1)
        op = parts[0]
        args = parts[1] if len(parts) > 1 else ""

        if op == "CALL":
            target = re.sub(r"^(?:NEAR|FAR|SHORT)\s+(?:PTR\s+)?", "", args.strip())
            if re.fullmatch(r"[A-Z_@?$][A-Z0-9_@?$]*", target) and target not in _REG16 and target not in defined_syms:
                add_warn(f"调用了未定义的子程序 {target}，请补全其定义。")
            ah = None
            dx_sym = None
            dx_is_addr = False
            continue

        if op == "LEA":
            dest, _, src = args.partition(",")
            if dest.strip() == "DX":
                sym = src.strip().split("+")[0].split("-")[0].strip()
                dx_sym = sym
                dx_is_addr = True
            continue

        if op == "MOV":
            dest, _, src = args.partition(",")
            dest, src = dest.strip(), src.strip()
            if dest == "AH":
                ah = _parse_int(src)
            elif dest == "AX":
                val = _parse_int(src)
                ah = (val >> 8) if val is not None else None
            elif dest == "DX":
                m_off = re.match(r"^OFFSET\s+([A-Z_@?$][A-Z0-9_@?$]*)", src)
                if m_off:
                    dx_sym = m_off[1]
                    dx_is_addr = True
                else:
                    dx_sym = None
                    dx_is_addr = False
            elif dest == "DL":
                dx_sym = None
                dx_is_addr = False
            continue

        if op == "INT":
            num = _parse_int(args)
            if num == 33:
                if ah == 2 and dx_is_addr:
                    add_warn("02H 读取 DL 的字符，LEA DX / MOV DX, OFFSET 传入的是地址。请把字符值送入 DL。")
                elif ah == 9 and dx_sym and dx_sym in decls:
                    decl_val = decls[dx_sym]
                    is_buf = bool(re.search(r"\bDUP\b|\?", decl_val))
                    if not re.search(r"\$|\b0?24H\b|\b36\b", decl_val) and not (is_buf and writes_dollar):
                        add_warn(dx_sym + " 的声明缺少 09H 所需的 $，请确认运行时已补上结束符。")
                elif ah == 10 and dx_sym and dx_sym in decls:
                    if re.match(r"0*[01]H?\s*,", decls[dx_sym]):
                        add_warn("0AH 容量 1 只能容纳回车，单字符输入请分配至少 2,0,2 DUP(0)。")
            ah = None
            dx_sym = None
            dx_is_addr = False
            continue

        if op in ("JMP", "RET", "RETN", "RETF") or op.startswith("J") or op.startswith("LOOP"):
            ah = None
            dx_sym = None
            dx_is_addr = False

    if "注释" in question and not re.search(r"(?m)^\s*[A-Za-z_@?$][\w@?$]*\s+[^;\n]*;\s*\S", code):
        add_warn("题目要求的关键指令注释缺失。")

    # Ignore previously appended diagnostics section and negated mentions (e.g. "无法直接用 REPZ CMPSB").
    clean_exp = re.split(r"【程序检查】", explanation, maxsplit=1)[0]
    neg_re = r"(?:不|未|无|无需|没有|并非|无法|不能|避免|不要|不用)[^，。；\n]{0,12}"
    for word in ("CMPSB", "SCASB", "REPZ", "No match!"):
        if word.upper() in body:
            continue
        for m in re.finditer(re.escape(word), clean_exp, flags=re.I):
            prefix = clean_exp[max(0, m.start() - 14) : m.start()]
            if not re.search(neg_re + "$", prefix):
                add_warn("说明提到程序中未出现的 " + word + "，请核对说明。")
                break

    return warnings
