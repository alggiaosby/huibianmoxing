"""DOS single character examples and conservative checks for generated listings."""
import re

IO_RULES = """INT 21H 约定：01H 回显输入并将字符返回 AL。02H 输出 DL 中的字符，不能用 LEA DX 传地址。
09H 输出 DS:DX 指向的以 '$' 结束的串，换行可用 DB 0DH,0AH,'$'。
0AH 输入缓冲区容量包括回车，读一个字符至少 DB 2,0,2 DUP(?)，先检查实际长度。
跨 DOS 调用先保存 AL。按题意用分号注释关键指令。说明只能描述本程序实际执行的操作。"""


def single_case(q):
    return bool(re.search(r"小写.{0,35}大写|大写.{0,35}小写", q)
                and not re.search(r"字符串|一串|一行|多个|数组|批量|文件|整行|所有字母", q))


def diagnostics(code, question="", explanation=""):
    lines = [x.split(";")[0].strip().upper() for x in code.splitlines()]
    body = "\n".join(x for x in lines if x)
    warnings = []
    for m in re.finditer(r"(?m)^LEA\s+DX\s*,\s*([^\n]+)\nMOV\s+AH\s*,\s*0?([29A])H\nINT\s+21H\b", body):
        operand, fn = m.groups()
        if fn == "2":
            warnings.append("02H 读取 DL 的字符，LEA DX 传入的是地址。请把字符值送入 DL。")
            continue
        decl = re.search(r"(?m)^"+re.escape(operand)+r"\s+DB\s+(.+)$", body)
        if decl and fn == "9" and not re.search(r"\$|\b0?24H\b|\b36\b", decl[1]):
            warnings.append(operand+" 的声明缺少 09H 所需的 $，请确认运行时已补上结束符。")
        if decl and fn == "A" and re.match(r"0*1H?\s*,",decl[1]):
            warnings.append("0AH 容量 1 只能容纳回车，单字符输入请分配 2,0,2 DUP(0)。")
    if "注释" in question and not re.search(r"(?m)^\s*[A-Za-z]+\s+[^;\n]*;\s*\S",code):
        warnings.append("题目要求的关键指令注释缺失。")
    for word in ("CMPSB", "SCASB", "REPZ", "No match!"):
        if word.upper() in explanation.upper() and word.upper() not in body:
            warnings.append("说明提到程序中未出现的 "+word+"，请核对说明。")
    return warnings
