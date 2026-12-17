"""Composable 8086 single-line INT 21H / AH=0AH program templates.

Covers four composable variation axes while preserving all seven core 8086
checkpoints (complete EXE segments, 0AH buffer layout, JCXZ empty-input guard,
predicate/state logic, count preservation across DOS calls, multi-digit decimal
output, and factual line-by-line annotations):
  1. Predicate: character ranges, categories, and character sets (e.g. vowels).
  2. Multi-counter: single, separate per-line, or combined counts.
  3. State transitions: contiguous run/block counting and space-separated word counting.
  4. Transform/accumulate: in-place case conversion + count, and digit value sum.
"""
import re
import unicodedata
from annotations import annotate

INTERVAL = re.compile(
    r"(?<![a-zA-Z0-9])([a-zA-Z0-9])(?:至|到|~|－|-|—|–|\.{2}|…)([a-zA-Z0-9])(?![a-zA-Z0-9])"
)
LIMITS = {"大写": "AZ", "小写": "az", "数字": "09"}

# Each group is one result. A group may contain several inclusive intervals.
CATEGORIES = {
    "大写": ("AZ",),
    "小写": ("az",),
    "数字": ("09",),
    "英文字母": ("AZ", "az"),
    "空格": ("  ",),
}
CATEGORY = re.compile(
    r"大写(?:英文)?(?:字母)?|小写(?:英文)?(?:字母)?|(?:十进制)?数字(?:字符)?|空格|(?:英文)?字母"
)

# Hard exclusions checked BEFORE stripping technical boilerplate.
_HARD_EXCLUDE_RE = re.compile(
    r"实验\s*2[.．][1-4]|"
    r"(?<![A-Za-z])COM(?![A-Za-z])|org\s*100h|\.model\s*tiny|"
    r"二进制|十六进制|八进制|"
    r"逐个输入|逐字输入|(?:01|07|08)H|"
    r"各自出现次数|逐个统计|每个|每种|每一|频率|最多|至少|"
    r"不含|不包括|不包含|不在|以外|之外|排除|开区间|大于|小于|"
    r"排序|位置|多行|多次|固定|文件|"
    r"禁止|不允许|不得|不能|不用|不要|子程序|宏|递归|仅用|"
    r"改错|报错|为什么|解释|分析|关键点|思路|如何|怎么|"
    r"[<>≤≥]|倒序|逆序|删除|其他|其它|标点|特殊|辅音|奇数|偶数|"
    r"制表|汉字|长度|不同|去重|提示符|提示信息|逗号|结束符|"
    r"以.{1,5}结束(?!符)|(?<!回车)截止",
    re.I,
)

# Common 8086 DOS technical boilerplate stripped before predicate/range parsing.
_BOILERPLATE_PATTERNS = [
    # Remove inline worked examples so sample letters/counts do not confuse parsing.
    re.compile(r"(?:例如|比如|示例|举例)[:：]?[^。\n]*[。\n]?"),
    # Remove standard 8086 DOS / INT 21H / 0AH technical requirements.
    re.compile(r"INT\s*21H|AH\s*=\s*0?AH|0AH|21H|4C00H|4CH|8086|16\s*位|MASM|JWASM|DOSBOX|DOS|EXE", re.I),
    re.compile(r"INBUF(?:\+[12])?|DATA|STACK|CODE|SEGMENT", re.I),
    re.compile(
        r"以回车键?结束|完整的数据段[、,，]?代码段[和与、,，]?堆栈段|"
        r"数据段|代码段|堆栈段|栈段|关键指令添加注释|添加注释|加注释|"
        r"返回|与母题一样|母题|输入缓冲区使用|输入缓冲区|缓冲区|"
        r"十进制形式?|十进制结果|十进制数?|显示在屏幕上|在屏幕上显示|屏幕上|其他字符保持不变"
    ),
]

# Matching redundant category+range annotations (e.g. "数字字符0～9" -> "数字字符").
_REDUNDANT_CAT_RANGES = [
    (re.compile(r"(大写(?:英文)?(?:字母)?(?:字符)?)(?:A)(?:至|到|~|－|-|—|–|\.{2}|…)Z"), r"\1"),
    (re.compile(r"(小写(?:英文)?(?:字母)?(?:字符)?)(?:a)(?:至|到|~|－|-|—|–|\.{2}|…)z"), r"\1"),
    (re.compile(r"((?:十进制)?数字(?:字符)?)(?:0)(?:至|到|~|－|-|—|–|\.{2}|…)9"), r"\1"),
]


def _normalize(question: str) -> str:
    return re.sub(r"""[\s'"‘’“”\x60]""", "", unicodedata.normalize("NFKC", question))


def _has_line_input(q: str) -> bool:
    return bool(
        re.search(r"输入|读入|读取|键入|录入|敲入|接收", q)
        and re.search(r"字符串|一串|一行|单行|回车|一段|若干字符|字符序列|一组字符|英文句子|句子", q)
    )


def _strip_boilerplate(q_raw: str) -> str:
    s = unicodedata.normalize("NFKC", q_raw)
    for pat in _BOILERPLATE_PATTERNS:
        s = pat.sub("", s)
    s = re.sub(r"""[\s'"‘’“”\x60]""", "", s)
    return s


def _check_exclusions(q_full: str, q_body: str, *, allow_digit_sum: bool = False) -> bool:
    """Return True if the question violates hard scope constraints."""
    cleaned = q_full.replace("以回车结束", "").replace("以回车键结束", "")
    cleaned = cleaned.replace("其他字符保持不变", "")
    if allow_digit_sum:
        cleaned = re.sub(r"把?每个数字(?:字符)?", "数字字符", cleaned)
    # Remove inline examples before checking [0-9]+个 / 非... constraints.
    cleaned_no_ex = re.sub(r"(?:例如|比如|示例|举例)[:：]?[^。\n]*[。\n]?", "", cleaned)
    if _HARD_EXCLUDE_RE.search(cleaned_no_ex):
        return True
    if re.search(r"[0-9]+个|[0-9]+位数", cleaned_no_ex):
        return True
    # Check "非[大小数英字]" unless it is explicitly "忽略...非数字字符" in digit-sum mode.
    non_check = re.sub(r"忽略(?:其中)?(?:所有)?非数字(?:字符)?", "", cleaned_no_ex) if allow_digit_sum else cleaned_no_ex
    if re.search(r"非[大小数英字]", non_check):
        return True
    # Custom output separator (excluding "用空格分隔" in word counting).
    if re.search(r"分隔", q_body) and not re.search(r"空格分隔", q_body):
        return True
    return False


def _extract_predicate(q_body: str):
    """Extract a single character predicate (name, spec_dict) for counting/run modes."""
    # Check vowel set predicate.
    if "元音" in q_body:
        if "小写元音" in q_body and "不区分大小写" not in q_body:
            return ("小写元音", {"type": "set", "chars": "aeiou", "ignore_case": False})
        if "大写元音" in q_body and "不区分大小写" not in q_body:
            return ("大写元音", {"type": "set", "chars": "AEIOU", "ignore_case": False})
        return ("元音字母(A/E/I/O/U)", {"type": "set", "chars": "AEIOU", "ignore_case": True})

    # Normalize matching category+range annotations before range parsing.
    q_clean = q_body
    for pat, repl in _REDUNDANT_CAT_RANGES:
        q_clean = pat.sub(repl, q_clean)

    pairs = INTERVAL.findall(q_clean)
    if pairs:
        if len(pairs) != 1:
            return None
        lo, hi = pairs[0]
        kind = next((k for k, (a, b) in LIMITS.items() if a <= lo <= hi <= b), None)
        rest = INTERVAL.sub("", q_clean)
        if not kind or any(k in rest and k != kind for k in (*LIMITS, "空格")):
            return None
        if re.search("字母", rest) and kind == "数字":
            return None
        if re.search(r"(?<![a-zA-Z])[a-zA-Z](?![a-zA-Z])", rest):
            return None
        return (lo + "～" + hi, {"type": "intervals", "intervals": (lo + hi,)})

    if re.search(r"[a-zA-Z0-9](?:到|至|~|-)|(?<![a-zA-Z])[a-zA-Z](?![a-zA-Z])", q_clean):
        return None

    groups = []
    for match in CATEGORY.finditer(q_clean):
        word = match[0]
        name = next((k for k in ("大写", "小写", "数字", "空格") if k in word), "英文字母")
        if name not in groups:
            groups.append(name)
    if len(groups) == 1:
        name = groups[0]
        return (name, {"type": "intervals", "intervals": CATEGORIES[name]})
    return None


def analyze(question: str):
    """Parse a single-line 0AH task into a composable generation plan, or None."""
    q_full = _normalize(question)
    if not _has_line_input(q_full):
        return None
    q_body = _strip_boilerplate(question)

    is_digit_sum = bool(
        re.search(r"数字", q_body)
        and re.search(r"累加|求和|之和|总和|相加", q_body)
        and not re.search(r"(?<!每)个数|次数|几个|多少个|分别|分类", q_body)
    )
    if _check_exclusions(q_full, q_body, allow_digit_sum=is_digit_sum):
        return None

    # --- Axis 4a: Digit value accumulation (numeric sum) ---
    if is_digit_sum:
        q_clean = q_body
        for pat, repl in _REDUNDANT_CAT_RANGES:
            q_clean = pat.sub(repl, q_clean)
        pairs = INTERVAL.findall(q_clean)
        if pairs:
            if len(pairs) != 1:
                return None
            lo, hi = pairs[0]
            if not ("0" <= lo <= hi <= "9"):
                return None
        else:
            if re.search(r"(?<![a-zA-Z])[a-zA-Z](?![a-zA-Z])", q_clean):
                return None
            lo, hi = "0", "9"
        return {"kind": "digit_sum", "label": f"数字求和({lo}～{hi})", "lo": lo, "hi": hi}

    # --- Axis 4b: In-place case conversion + count (2-line output) ---
    has_convert = bool(re.search(r"转换|转为|变成|改为|互换", q_body))
    has_count = bool(re.search(r"统计|计数|个数|出现次数|数一数|多少个|数量|总数|有几个|次数", q_body))
    if has_convert:
        if not has_count:
            return None
        q_clean = q_body
        for pat, repl in _REDUNDANT_CAT_RANGES:
            q_clean = pat.sub(repl, q_clean)
        if re.search(r"小写.{0,12}(?:转换|转为|变成|改为).{0,6}大写", q_clean):
            mode, lo, hi, label = "lower_to_upper", "a", "z", "小写转大写并计数"
        elif re.search(r"大写.{0,12}(?:转换|转为|变成|改为).{0,6}小写", q_clean):
            mode, lo, hi, label = "upper_to_lower", "A", "Z", "大写转小写并计数"
        elif re.search(r"大小写(?:互换|转换|翻转)", q_clean):
            mode, lo, hi, label = "toggle", "a", "z", "大小写互换并计数"
        else:
            return None
        pairs = INTERVAL.findall(q_clean)
        if pairs:
            if len(pairs) != 1 or mode == "toggle":
                return None
            lo, hi = pairs[0]
            if mode == "lower_to_upper" and not ("a" <= lo <= hi <= "z"):
                return None
            if mode == "upper_to_lower" and not ("A" <= lo <= hi <= "Z"):
                return None
            label = f"{lo}～{hi}转换并计数"
        return {"kind": "transform_count", "mode": mode, "lo": lo, "hi": hi, "label": label}

    # Remaining axes require counting intent.
    if not has_count:
        return None
    if re.search(r"替换", q_body):
        return None

    # --- Axis 3a: Word counting (space-separated tokens) ---
    if "单词" in q_body:
        if re.search(r"分别|分类|长度|最长|最短|字母|数字|元音", q_body):
            return None
        return {"kind": "word_count", "label": "单词计数"}

    # --- Axis 3b: Contiguous run / block counting ---
    if re.search(r"连续", q_body) and re.search(r"块|段|组|串", q_body):
        q_run = re.sub(r"连续|块|段|组", "", q_body)
        pred = _extract_predicate(q_run)
        if not pred:
            return None
        name, spec = pred
        return {"kind": "run_count", "label": f"连续{name}块计数", "name": name, "pred": spec}

    # --- Axis 1 & 2: Character set / range / multi-category counting ---
    if "元音" in q_body:
        if re.search(r"分别|分类|数字|空格", q_body):
            return None
        # Ensure enumerated letters are only A/E/I/O/U (any case).
        letters = {ch.upper() for ch in re.findall(r"(?<![A-Za-z])[A-Za-z](?![A-Za-z])", q_body)}
        if letters and not letters.issubset(set("AEIOU")):
            return None
        pred = _extract_predicate(q_body)
        if not pred:
            return None
        name, spec = pred
        return {"kind": "count", "label": name, "items": [(name, spec)]}

    separate = bool(re.search(r"分别|各类|分类|各有|各自|各多少", q_body))
    total = bool(re.search(r"总数|合计|总共|共计|一共|总个数|总数量", q_body))
    if separate and total:
        return None

    q_work = q_body.replace("不区分大小写", "").replace(
        "大小写字母", "大写字母和小写字母" if separate else "英文字母"
    )
    # Strip redundant matching category+range annotations (e.g. "数字字符0～9" -> "数字字符"),
    # while leaving contradictory or custom ranges (e.g. "大写字母a-x", "a-x") intact!
    q_norm = q_work
    for pat, repl in _REDUNDANT_CAT_RANGES:
        q_norm = pat.sub(repl, q_norm)

    pairs = INTERVAL.findall(q_norm)
    if pairs:
        if len(pairs) != 1 or separate:
            return None
        lo, hi = pairs[0]
        kind = next((k for k, (a, b) in LIMITS.items() if a <= lo <= hi <= b), None)
        rest = INTERVAL.sub("", q_norm)
        if not kind or any(k in rest and k != kind for k in (*LIMITS, "空格")):
            return None
        if re.search("字母", rest) and kind == "数字":
            return None
        if re.search(r"(?<![a-zA-Z])[a-zA-Z](?![a-zA-Z])", rest):
            return None
        return {
            "kind": "count",
            "label": lo + "～" + hi,
            "items": [(lo + "～" + hi, {"type": "intervals", "intervals": (lo + hi,)})],
        }

    if re.search(r"[a-zA-Z0-9](?:到|至|~|-)|(?<![a-zA-Z])[a-zA-Z](?![a-zA-Z])", q_norm):
        return None

    groups = []
    for match in CATEGORY.finditer(q_norm):
        word = match[0]
        name = next((k for k in ("大写", "小写", "数字", "空格") if k in word), "英文字母")
        if name not in groups:
            groups.append(name)
    if not groups or (len(groups) > 1 and not (separate or total)):
        return None
    if "英文字母" in groups and ("大写" in groups or "小写" in groups):
        return None
    if separate or len(groups) == 1:
        items = [(name, {"type": "intervals", "intervals": CATEGORIES[name]}) for name in groups]
        return {"kind": "count", "label": "、".join(groups), "items": items}
    merged = tuple(pair for name in groups for pair in CATEGORIES[name])
    label = "、".join(groups) + "合计"
    return {"kind": "count", "label": label, "items": [(label, {"type": "intervals", "intervals": merged})]}


def plan(question: str):
    """Return list of (name, intervals_tuple) for interval/category count queries, else None."""
    spec = analyze(question)
    if not spec or spec["kind"] != "count":
        return None
    if not all(item[1]["type"] == "intervals" for item in spec["items"]):
        return None
    return [(name, item["intervals"]) for name, item in spec["items"]]


def bounds(question: str):
    """Return (lo, hi) tuple for a single-interval count query, else None."""
    groups = plan(question)
    if groups and len(groups) == 1 and len(groups[0][1]) == 1:
        return tuple(groups[0][1][0])
    return None


def _emit_header() -> str:
    return """.8086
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
    INT 21H"""


def _emit_print_ax(index: int) -> str:
    return f"""    MOV BX, 10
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
    LOOP PRINT_DIGIT_{index}"""


def _emit_footer() -> str:
    return """    MOV AX, 4C00H
    INT 21H
CODE ENDS
END START"""


def _emit_predicate_check(index: int, pred: dict, hit_label: str, miss_label: str) -> list[str]:
    lines = []
    if pred["type"] == "intervals":
        for j, (lo, hi) in enumerate(pred["intervals"]):
            lines.extend([
                f"    CMP AL, '{lo}'",
                f"    JB SKIP_{index}_{j}",
                f"    CMP AL, '{hi}'",
                f"    JBE {hit_label}",
                f"SKIP_{index}_{j}:",
            ])
        lines.append(f"    JMP {miss_label}")
        return lines

    # Character set predicate (with optional ASCII case folding).
    if pred.get("ignore_case"):
        lines.extend([
            "    CMP AL, 'a'",
            f"    JB CHK_{index}",
            "    CMP AL, 'z'",
            f"    JA CHK_{index}",
            "    SUB AL, 20H",
            f"CHK_{index}:",
        ])
    for ch in pred["chars"]:
        lines.extend([f"    CMP AL, '{ch}'", f"    JE {hit_label}"])
    lines.append(f"    JMP {miss_label}")
    return lines


def _emit_count_pass(index: int, pred: dict) -> str:
    lines = [
        "    XOR BX, BX",
        "    XOR CX, CX",
        "    MOV CL, INBUF+1",
        "    LEA SI, INBUF+2",
        f"    JCXZ SHOW_{index}",
        f"SCAN_{index}:",
        "    MOV AL, [SI]",
    ]
    lines.extend(_emit_predicate_check(index, pred, f"HIT_{index}", f"NEXT_{index}"))
    lines.extend([
        f"HIT_{index}:",
        "    INC BX",
        f"NEXT_{index}:",
        "    INC SI",
        f"    LOOP SCAN_{index}",
        f"SHOW_{index}:",
        "    PUSH BX",
        "    LEA DX, CRLF",
        "    MOV AH, 09H",
        "    INT 21H",
        "    POP AX",
    ])
    return "\n".join(lines)


def _emit_run_count(pred: dict) -> str:
    lines = [
        "    XOR BX, BX",
        "    XOR DL, DL",
        "    XOR CX, CX",
        "    MOV CL, INBUF+1",
        "    LEA SI, INBUF+2",
        "    JCXZ SHOW_0",
        "SCAN_0:",
        "    MOV AL, [SI]",
    ]
    lines.extend(_emit_predicate_check(0, pred, "IN_RUN_0", "OUT_RUN_0"))
    lines.extend([
        "IN_RUN_0:",
        "    TEST DL, DL",
        "    JNZ NEXT_0",
        "    INC BX",
        "    MOV DL, 1",
        "    JMP NEXT_0",
        "OUT_RUN_0:",
        "    XOR DL, DL",
        "NEXT_0:",
        "    INC SI",
        "    LOOP SCAN_0",
        "SHOW_0:",
        "    PUSH BX",
        "    LEA DX, CRLF",
        "    MOV AH, 09H",
        "    INT 21H",
        "    POP AX",
    ])
    return "\n".join(lines)


def _emit_word_count() -> str:
    return "\n".join([
        "    XOR BX, BX",
        "    XOR DL, DL",
        "    XOR CX, CX",
        "    MOV CL, INBUF+1",
        "    LEA SI, INBUF+2",
        "    JCXZ SHOW_0",
        "SCAN_0:",
        "    MOV AL, [SI]",
        "    CMP AL, ' '",
        "    JE OUT_WORD_0",
        "    CMP AL, 09H",
        "    JE OUT_WORD_0",
        "    TEST DL, DL",
        "    JNZ NEXT_0",
        "    INC BX",
        "    MOV DL, 1",
        "    JMP NEXT_0",
        "OUT_WORD_0:",
        "    XOR DL, DL",
        "NEXT_0:",
        "    INC SI",
        "    LOOP SCAN_0",
        "SHOW_0:",
        "    PUSH BX",
        "    LEA DX, CRLF",
        "    MOV AH, 09H",
        "    INT 21H",
        "    POP AX",
    ])


def _emit_transform_count(mode: str, lo: str, hi: str) -> str:
    lines = [
        "    XOR BX, BX",
        "    XOR CX, CX",
        "    MOV CL, INBUF+1",
        "    LEA SI, INBUF+2",
        "    JCXZ PRINT_LINE_0",
        "CONV_0:",
        "    MOV AL, [SI]",
    ]
    if mode == "lower_to_upper":
        lines.extend([
            f"    CMP AL, '{lo}'",
            "    JB CONV_NEXT_0",
            f"    CMP AL, '{hi}'",
            "    JA CONV_NEXT_0",
            "    SUB AL, 20H",
            "    MOV [SI], AL",
            "    INC BX",
        ])
    elif mode == "upper_to_lower":
        lines.extend([
            f"    CMP AL, '{lo}'",
            "    JB CONV_NEXT_0",
            f"    CMP AL, '{hi}'",
            "    JA CONV_NEXT_0",
            "    ADD AL, 20H",
            "    MOV [SI], AL",
            "    INC BX",
        ])
    else:  # toggle
        lines.extend([
            "    CMP AL, 'a'",
            "    JB CHK_UP_0",
            "    CMP AL, 'z'",
            "    JA CHK_UP_0",
            "    SUB AL, 20H",
            "    MOV [SI], AL",
            "    INC BX",
            "    JMP CONV_NEXT_0",
            "CHK_UP_0:",
            "    CMP AL, 'A'",
            "    JB CONV_NEXT_0",
            "    CMP AL, 'Z'",
            "    JA CONV_NEXT_0",
            "    ADD AL, 20H",
            "    MOV [SI], AL",
            "    INC BX",
        ])
    # Output transformed string byte-by-byte via AH=02H so embedded '$' is preserved literally.
    lines.extend([
        "CONV_NEXT_0:",
        "    INC SI",
        "    LOOP CONV_0",
        "PRINT_LINE_0:",
        "    PUSH BX",
        "    LEA DX, CRLF",
        "    MOV AH, 09H",
        "    INT 21H",
        "    XOR CX, CX",
        "    MOV CL, INBUF+1",
        "    LEA SI, INBUF+2",
        "    JCXZ SKIP_STR_0",
        "PRINT_STR_0:",
        "    MOV DL, [SI]",
        "    MOV AH, 02H",
        "    INT 21H",
        "    INC SI",
        "    LOOP PRINT_STR_0",
        "SKIP_STR_0:",
        "    LEA DX, CRLF",
        "    MOV AH, 09H",
        "    INT 21H",
        "    POP AX",
    ])
    return "\n".join(lines)


def _emit_digit_sum(lo: str, hi: str) -> str:
    return "\n".join([
        "    XOR BX, BX",
        "    XOR CX, CX",
        "    MOV CL, INBUF+1",
        "    LEA SI, INBUF+2",
        "    JCXZ SHOW_0",
        "SCAN_0:",
        "    MOV AL, [SI]",
        f"    CMP AL, '{lo}'",
        "    JB NEXT_0",
        f"    CMP AL, '{hi}'",
        "    JA NEXT_0",
        "    SUB AL, '0'",
        "    XOR AH, AH",
        "    ADD BX, AX",
        "NEXT_0:",
        "    INC SI",
        "    LOOP SCAN_0",
        "SHOW_0:",
        "    PUSH BX",
        "    LEA DX, CRLF",
        "    MOV AH, 09H",
        "    INT 21H",
        "    POP AX",
    ])


def preset(question: str, fmt: str = "", task: str = "自动") -> str:
    if task not in ("自动", "编程") or "COM" in fmt.upper():
        return ""
    spec = analyze(question)
    if not spec:
        return ""

    kind = spec["kind"]
    sections = [_emit_header()]

    if kind == "count":
        for index, (_, pred) in enumerate(spec["items"]):
            sections.append(_emit_count_pass(index, pred))
            sections.append(_emit_print_ax(index))
        desc = (
            f"按顺序输出 {spec['label']} 的十进制计数，每项占一行。区间包含两端，"
            "0AH 最多接收 254 个字符，另留一字节存回车。每项从 INBUF+1 取长度，从 INBUF+2 开始扫描，"
            "空行通过 JCXZ 直接输出零。换行前压入 BX，随后弹到 AX，用 DIV 10 拆位并用 AH=02H 逐位显示。"
        )
    elif kind == "run_count":
        sections.append(_emit_run_count(spec["pred"]))
        sections.append(_emit_print_ax(0))
        desc = (
            f"使用状态标志 DL 记录前一字符是否属于 {spec['name']}：仅在由“非目标→目标”状态切换时将计数 BX 加 1，"
            "离开目标区间时清零 DL。空行经 JCXZ 直接输出 0，最终通过 DIV 10 以十进制显示块数。"
        )
    elif kind == "word_count":
        sections.append(_emit_word_count())
        sections.append(_emit_print_ax(0))
        desc = (
            "使用状态标志 DL 记录当前是否处于单词内：遇到空格（20H）或制表符（09H）时清零 DL，"
            "从空白进入非空白字符时将单词计数 BX 加 1 并置 DL=1。连续空格与首尾空格不会重复计数，空行直接输出 0。"
        )
    elif kind == "transform_count":
        sections.append(_emit_transform_count(spec["mode"], spec["lo"], spec["hi"]))
        sections.append(_emit_print_ax(0))
        desc = (
            "原地遍历 INBUF+2 开始的字符并完成大小写转换，同时在 BX 中累计实际被转换的字符数。"
            "第一行使用 AH=02H 按长度逐字节输出转换后的字符串（避免输入含 '$' 时被 09H 截断），"
            "第二行通过 DIV 10 输出十进制转换个数；空输入不读取数据区，直接输出 0。"
        )
    elif kind == "digit_sum":
        sections.append(_emit_digit_sum(spec["lo"], spec["hi"]))
        sections.append(_emit_print_ax(0))
        desc = (
            f"遍历 INBUF+2 开始的字符，忽略非 '{spec['lo']}'～'{spec['hi']}' 的字符，"
            "对数字字符减 '0' 转为数值并用 16 位寄存器 BX 累加（最高可安全容纳 254×9=2286），"
            "最后通过 DIV 10 输出十进制累加和；空行经 JCXZ 直接输出 0。"
        )
    else:
        return ""

    sections.append(_emit_footer())
    code = annotate("\n".join(sections))
    return f"【预设模板 · {spec['label']}】\n```asm\n{code}\n```\n\n{desc}"
