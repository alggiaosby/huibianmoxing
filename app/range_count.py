"""ASCII character predicates, one DOS input line, one decimal count."""
import re
import unicodedata
from annotations import annotate

INTERVAL = re.compile(r"(?<![a-zA-Z0-9])([a-zA-Z0-9])(?:至|到|~|－|-|—|–|\.{2}|…)([a-zA-Z0-9])(?![a-zA-Z0-9])")
LIMITS = {"大写": "AZ", "小写": "az", "数字": "09"}


# Each group is one result. A group may contain several inclusive intervals.
CATEGORIES = {
    "大写": ("AZ",), "小写": ("az",), "数字": ("09",),
    "英文字母": ("AZ", "az"), "空格": ("  ",),
}
CATEGORY = re.compile(r"大写(?:英文)?(?:字母)?|小写(?:英文)?(?:字母)?|(?:十进制)?数字(?:字符)?|空格|(?:英文)?字母")


def plan(question):
    q = re.sub(r"""[\s'"‘’“”\x60]""", "", unicodedata.normalize("NFKC", question))
    if not (re.search("输入|读入|读取|键入|录入|敲入|接收",q)
            and re.search("统计|计数|个数|出现次数|数一数|多少个|数量|总数|有几个|次数",q)
            and re.search("字符串|一串|一行|单行|回车|一段|若干字符|字符序列|一组字符",q)):
        return
    if re.search(r"各自出现次数|逐个统计|每个|每种|每一|频率|最多|至少|不含|不包括|不包含|不在|以外|之外|排除|开区间|大于|小于|非[大小数英字]|转换|转为|排序|位置|多行|多次|固定|文件|二进制|十六进制|八进制|禁止|不允许|不得|不能|不用|不要|子程序|宏|递归|仅用|改错|报错|为什么|解释|分析|关键点|思路|如何|怎么|逐个输入|逐字输入|[<>≤≥]|COM\b|[0-9]+个|[0-9]+位数|(?:01|08|07)H|倒序|逆序|替换|删除|其他|其它|标点|特殊|元音|辅音|奇数|偶数|连续|空白|制表|单词|汉字|长度|总和|求和|不同|去重|提示符|提示信息|分隔|逗号|结束符|以.{1,5}结束(?!符)|(?<!回车)截止",q.replace("以回车结束","").replace("以回车键结束",""),re.I):
        return
    separate = bool(re.search("分别|各类|分类|各有|各自|各多少",q))
    total = bool(re.search("总数|合计|总共|共计|一共|总个数|总数量",q))
    if separate and total:
        return
    q = q.replace("不区分大小写","").replace("大小写字母","大写字母和小写字母" if separate else "英文字母")
    pairs = INTERVAL.findall(q)
    if pairs:
        if len(pairs)!=1 or separate:
            return
        lo, hi = pairs[0]
        kind = next((k for k,(a,b) in LIMITS.items() if a<=lo<=hi<=b),None)
        rest = INTERVAL.sub("",q)
        if not kind or any(k in rest and k!=kind for k in (*LIMITS,"空格")):
            return
        if re.search("字母",rest) and kind=="数字":
            return
        if re.search(r"(?<![a-zA-Z])[a-zA-Z](?![a-zA-Z])",rest):
            return
        return [(lo+"～"+hi,(lo+hi,))]
    if re.search(r"[a-zA-Z0-9](?:到|至|~|-)|(?<![a-zA-Z])[a-zA-Z](?![a-zA-Z])",q):
        return
    groups = []
    for match in CATEGORY.finditer(q):
        word = match[0]
        name = next((k for k in ("大写","小写","数字","空格") if k in word),"英文字母")
        if name not in groups:
            groups.append(name)
    if not groups or (len(groups)>1 and not (separate or total)):
        return
    if "英文字母" in groups and ("大写" in groups or "小写" in groups):
        return
    if separate or len(groups)==1:
        return [(name,CATEGORIES[name]) for name in groups]
    return [("、".join(groups)+"合计",tuple(pair for name in groups for pair in CATEGORIES[name]))]


def bounds(question):
    groups = plan(question)
    if groups and len(groups)==1 and len(groups[0][1])==1:
        return tuple(groups[0][1][0])


def scan(index, intervals):
    # Reuse the input line. Each pass has a short LOOP target and a fresh count.
    lines = ["    XOR BX, BX", "    XOR CX, CX", "    MOV CL, INBUF+1",
             "    LEA SI, INBUF+2", f"    JCXZ SHOW_{index}",
             f"SCAN_{index}:", "    MOV AL, [SI]"]
    for j,(lo,hi) in enumerate(intervals):
        lines.extend([f"    CMP AL, '{lo}'", f"    JB SKIP_{index}_{j}",
                      f"    CMP AL, '{hi}'", f"    JBE HIT_{index}", f"SKIP_{index}_{j}:"])
    lines.extend([f"    JMP NEXT_{index}", f"HIT_{index}:", "    INC BX",
                  f"NEXT_{index}:", "    INC SI", f"    LOOP SCAN_{index}",
                  f"SHOW_{index}:", "    PUSH BX","    LEA DX, CRLF",
                  "    MOV AH, 09H","    INT 21H","    POP AX"])
    return "\n".join(lines)


def preset(question, fmt="", task="自动"):
    if task not in ("自动","编程") or "COM" in fmt.upper():
        return ""
    groups = plan(question)
    if not groups:
        return ""
    sections = [""".8086
DATA SEGMENT
    INBUF DB 255,0,255 DUP(?)
    CRLF DB 0DH,0AH,'$'
DATA ENDS

STACK SEGMENT PARA STACK 'STACK'
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H"""]
    for index, (_, intervals) in enumerate(groups):
        sections.append(scan(index, intervals))
        sections.append(f"""    MOV BX, 10
    XOR CX, CX
GET_DIGIT_{index}:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR AX, AX
    JNZ GET_DIGIT_{index}
PRINT_DIGIT_{index}:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP PRINT_DIGIT_{index}""")
    sections.append("""    MOV AX, 4C00H
    INT 21H
CODE ENDS
END START""")
    names = "、".join(name for name,_ in groups)
    code = annotate("\n".join(sections))
    return (f"【预设模板 · 单行计数 · {names}】\n```asm\n{code}\n```\n\n"
            f"按顺序输出 {names} 的十进制计数，每项占一行。区间包含两端，"
            "0AH 最多接收 254 个字符，另留一字节存回车。每项从 INBUF+1 取长度，从 INBUF+2 开始扫描，"
            "空行通过 JCXZ 直接输出零。匹配任一对应区间时 BX 加一，每个字符每项最多计一次。"
            "换行前压入 BX，随后弹到 AX。清零 DX 后除以 10，余数压栈并倒序弹出，用 DL 逐位显示。")
