# scripts/dataset_parts/part1_labs_and_variants.py
"""
实验 2.1 ~ 2.4 原题（EXE/COM 双风格）、课程 PPT 例 2.1 及高频实验变形题。
所有参考代码均严格遵循 16 位 8086 MASM/JWasm 规范，后续由 JWASM.EXE 实测 0 错误入库。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def _read_lab(name: str) -> str:
    return (ROOT / "raw_materials" / "my_labs" / name).read_text(encoding="utf-8").strip()


def get_samples():
    smascii_code = _read_lab("exp2_1_SMASCII.ASM")
    search_code = _read_lab("exp2_2_SEARCH.ASM")
    count_code = _read_lab("exp2_3_COUNT.ASM")
    phone_code = _read_lab("exp2_4_PHONE.ASM")

    return [
        # ==================== 实验 2.1 及变形 ====================
        {
            "id": "lab21_orig_exe",
            "group_id": "lab21_smascii",
            "topic": "exp2_1_ascii_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.1", "my_labs/exp2_1_SMASCII.ASM"],
            "instruction": (
                "请完成汇编实验 2.1（SMASCII）：用 15 行 × 16 列的表格形式按行递增顺序显示 ASCII 码 "
                "10H~FFH（共 240 个字符）的所有字符，每行相邻字符之间用空格（20H）隔开，每行末尾输出回车换行。"
                "\n格式要求：输出标准 16 位 DOS EXE 格式（可用 JWasm -mz 汇编）。"
            ),
            "reference_code": smascii_code,
            "explanation": (
                "1. 使用双重循环：外层 `CX=15` 控制行数，内层 `SI=16` 控制每行 16 个字符，`DL` 从 `10H` 开始递增至 `FFH`。\n"
                "2. 通过 `INT 21H` 的 `02H` 号功能输出字符；输出空格（`20H`）和回车换行（`0DH`/`0AH`）前用 `PUSH DX`/`POP DX` 保护当前 ASCII 码。\n"
                "3. 汇编与运行：`JWASM -mz SMASCII.ASM`，在 DOSBox 0.74 中直接运行 `SMASCII.EXE`。"
            ),
        },
        {
            "id": "lab21_orig_fullseg",
            "group_id": "lab21_smascii",
            "topic": "exp2_1_ascii_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.1", "汇编1117.ppt"],
            "instruction": (
                "使用完整段定义（DATA/STACK/CODE SEGMENT）编写 8086 汇编程序，实现实验 2.1 SMASCII："
                "以 15 行×16 列输出 ASCII 码 10H 到 FFH，相邻字符用 00H 空白符隔开，每行结束输出 CRLF。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    CRLF DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV DL, 10H
    MOV CX, 15
ROW_LOOP:
    MOV BX, 16
COL_LOOP:
    MOV AH, 02H
    INT 21H
    DEC BX
    JZ  END_ROW

    PUSH DX
    MOV DL, 00H
    MOV AH, 02H
    INT 21H
    POP DX

    INC DL
    JMP COL_LOOP
END_ROW:
    PUSH DX
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    POP DX

    INC DL
    LOOP ROW_LOOP

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 采用教材标准完整段定义框架，数据段定义 `CRLF`，代码段显式初始化 `DS`。\n"
                "2. 用 `BX` 作内层 16 列计数，`CX` 作外层 15 行计数，行内字符间输出 `00H` 空白符，行尾用 `09H` 功能输出换行。\n"
                "3. 使用 `JWASM -mz` 汇编后在 DOSBox 0.74 中执行。"
            ),
        },
        {
            "id": "lab21_var_printable",
            "group_id": "lab21_printable_ascii",
            "topic": "exp2_1_ascii_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.1"],
            "instruction": (
                "编写 8086 汇编程序（标准 16 位 EXE），按 6 行 × 16 列输出所有可打印 ASCII 字符（20H~7FH），"
                "每行行首显示该行起始 ASCII 码的两位十六进制数（如 `20: `），字符间用空格隔开。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    COLON DB ': $'
    CRLF  DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV BL, 20H          ; 起始字符 20H
    MOV CX, 6            ; 共 6 行 (20H..7FH = 96 字符)
ROW_LP:
    MOV AL, BL
    CALL PRINT_HEX8
    LEA DX, COLON
    MOV AH, 09H
    INT 21H

    PUSH CX
    MOV CX, 16
COL_LP:
    MOV DL, BL
    MOV AH, 02H
    INT 21H
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC BL
    LOOP COL_LP
    POP CX

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    LOOP ROW_LP

    MOV AX, 4C00H
    INT 21H

PRINT_HEX8 PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV AH, AL
    MOV CL, 4
    SHR AL, CL
    CALL PRINT_NIBBLE
    MOV AL, AH
    AND AL, 0FH
    CALL PRINT_NIBBLE
    POP DX
    POP CX
    POP AX
    RET
PRINT_HEX8 ENDP

PRINT_NIBBLE PROC NEAR
    ADD AL, '0'
    CMP AL, '9'
    JBE PN_OUT
    ADD AL, 7
PN_OUT:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    RET
PRINT_NIBBLE ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. `BL` 保存当前 ASCII 字符（从 `20H` 增至 `7FH`），每行先调用 `PRINT_HEX8` 打印行首十六进制地址。\n"
                "2. 注意 8086 中移位位数大于 1 时必须经 `CL` 传递（`MOV CL, 4` / `SHR AL, CL`）。\n"
                "3. 外层 `CX` 在内层循环前后通过 `PUSH CX`/`POP CX` 保护。"
            ),
        },
        {
            "id": "lab21_var_com_az",
            "group_id": "lab21_az_grid",
            "topic": "exp2_1_ascii_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.1"],
            "instruction": (
                "编写 16 位 DOS COM 程序（.model tiny / org 100h），按每行 13 个字母分两行输出大写字母 A~Z，"
                "再分两行输出小写字母 a~z，相邻字符用空格分隔。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
START:
    MOV AL, 'A'
    CALL PRINT_26
    MOV AL, 'a'
    CALL PRINT_26
    MOV AX, 4C00H
    INT 21H

PRINT_26 PROC NEAR
    PUSH BX
    PUSH CX
    PUSH DX
    MOV BL, AL
    MOV CX, 2
P_ROW:
    PUSH CX
    MOV CX, 13
P_COL:
    MOV DL, BL
    MOV AH, 02H
    INT 21H
    CMP CX, 1
    JE  NO_SPC
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
NO_SPC:
    INC BL
    LOOP P_COL
    MOV DL, 0DH
    MOV AH, 02H
    INT 21H
    MOV DL, 0AH
    MOV AH, 02H
    INT 21H
    POP CX
    LOOP P_ROW
    POP DX
    POP CX
    POP BX
    RET
PRINT_26 ENDP
    END START""",
            "explanation": (
                "1. 抽取子程序 `PRINT_26`，入口 `AL` 指定起始字符 `'A'` 或 `'a'`，分 2 行×13 列输出。\n"
                "2. 每行最后一个字符前判断 `CMP CX, 1` 省略尾随空格，随后输出 `0DH/0AH` 换行。\n"
                "3. 用 `JWASM -bin -Fo=AZ.COM AZ.ASM` 汇编成 COM 文件运行。"
            ),
        },

        # ==================== 实验 2.2 及变形 ====================
        {
            "id": "lab22_orig_com",
            "group_id": "lab22_search",
            "topic": "exp2_2_string_search",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.2", "my_labs/exp2_2_SEARCH.ASM"],
            "instruction": (
                "请完成实验 2.2 查找匹配字符串（SEARCH）：先输入关键字，再循环输入句子；"
                "若句子中包含关键字则用十六进制输出首次匹配的 1-based 位置（格式 `Match at location: XX H of the sentence.`），"
                "否则输出 `No match!`。支持 Ctrl+C 退出。\n格式要求：输出 16 位 DOS COM 格式（可用 JWasm -bin 汇编）。"
            ),
            "reference_code": search_code,
            "explanation": (
                "1. 使用 `INT 21H` 的 `0AH` 号功能读取关键字与句子，`PUSH CS / POP DS` 与 `PUSH CS / POP ES` 使 `DS=ES=CS` 满足 `REPE CMPSB` 要求。\n"
                "2. 外层比较次数为 `句子长度 - 关键字长度 + 1`，用 `BX` 保存当前起点，找到后以 `BX - OFFSET(SENTBUF+2) + 1` 计算 1-based 位置并通过 `HEX_BYTE` 输出十六进制。\n"
                "3. 兼容 DOSBox 0.74 对 Ctrl+C 的缓冲行为，额外检查输入中的 `03H` 以便正常退出。"
            ),
        },
        {
            "id": "lab22_orig_exe",
            "group_id": "lab22_search",
            "topic": "exp2_2_string_search",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.2", "汇编1027.ppt"],
            "instruction": (
                "请用标准 16 位 EXE 格式（DATA/STACK/CODE SEGMENT）实现实验 2.2 字符串匹配 SEARCH："
                "使用 `INT 21H` 0AH 输入关键字和句子，用 `REPZ CMPSB` 查找首次出现位置，以两位十六进制输出 1-based 位置或 `No match.`，直接回车退出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    KEY_BUF  DB 81, 0, 81 DUP(0)
    SENT_BUF DB 201, 0, 201 DUP(0)
    P_KEY    DB 'Enter keyword: $'
    P_SENT   DB 'Enter Sentence: $'
    MSG_YES  DB 'Match at location: $'
    MSG_TAIL DB ' H of the sentence.', 0DH, 0AH, '$'
    MSG_NO   DB 'No match.', 0DH, 0AH, '$'
    CRLF     DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX
    CLD

    LEA DX, P_KEY
    MOV AH, 09H
    INT 21H
    LEA DX, KEY_BUF
    MOV AH, 0AH
    INT 21H
    CALL PRINT_CRLF
    CMP KEY_BUF+1, 0
    JE  DONE

READ_SENT:
    LEA DX, P_SENT
    MOV AH, 09H
    INT 21H
    LEA DX, SENT_BUF
    MOV AH, 0AH
    INT 21H
    CALL PRINT_CRLF
    CMP SENT_BUF+1, 0
    JE  DONE

    XOR AX, AX
    MOV AL, SENT_BUF+1
    XOR DX, DX
    MOV DL, KEY_BUF+1
    CMP AX, DX
    JB  NOT_FOUND

    SUB AX, DX
    INC AX
    MOV BP, AX                 ; 尝试次数 = n - m + 1
    LEA BX, SENT_BUF+2

NEXT_POS:
    LEA SI, KEY_BUF+2
    MOV DI, BX
    MOV CX, DX
    REPZ CMPSB
    JZ  MATCHED
    INC BX
    DEC BP
    JNZ NEXT_POS

NOT_FOUND:
    LEA DX, MSG_NO
    MOV AH, 09H
    INT 21H
    JMP READ_SENT

MATCHED:
    LEA DX, MSG_YES
    MOV AH, 09H
    INT 21H
    MOV AX, BX
    SUB AX, OFFSET SENT_BUF+2
    INC AX
    CALL PRINT_HEX8
    LEA DX, MSG_TAIL
    MOV AH, 09H
    INT 21H
    JMP READ_SENT

DONE:
    MOV AX, 4C00H
    INT 21H

PRINT_CRLF PROC NEAR
    PUSH AX
    PUSH DX
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    POP DX
    POP AX
    RET
PRINT_CRLF ENDP

PRINT_HEX8 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    MOV BL, AL
    MOV DL, BL
    MOV CL, 4
    SHR DL, CL
    CALL OUT_HEX_DIG
    MOV DL, BL
    AND DL, 0FH
    CALL OUT_HEX_DIG
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_HEX8 ENDP

OUT_HEX_DIG PROC NEAR
    CMP DL, 9
    JBE OHD_NUM
    ADD DL, 7
OHD_NUM:
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    RET
OUT_HEX_DIG ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 关键要求是让 `DS` 和 `ES` 均指向 `DATA` 段并执行 `CLD`，确保 `REPZ CMPSB` 正向比较 `DS:SI` 与 `ES:DI`。\n"
                "2. 当句子短于关键字时直接跳至 `NOT_FOUND`；若句子为空行则退出。\n"
                "3. 使用 `JWASM -mz SEARCH.ASM` 生成 `SEARCH.EXE`，在 DOSBox 0.74 中测试即可。"
            ),
        },
        {
            "id": "lab22_var_count_occ",
            "group_id": "lab22_count_occurrences",
            "topic": "exp2_2_string_search",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.2"],
            "instruction": (
                "实验 2.2 变形题：输入关键字和句子，统计关键字在句子中出现的总次数（允许重叠匹配），"
                "用十进制输出出现次数，并输出标准 16 位 EXE 格式的 8086 汇编程序。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    KEY_BUF  DB 41, 0, 41 DUP(0)
    SENT_BUF DB 121, 0, 121 DUP(0)
    MSG_K    DB 'Keyword: $'
    MSG_S    DB 'Sentence: $'
    MSG_CNT  DB 'Occurrences = $'
    CRLF     DB 0DH, 0AH, '$'
    OCC_CNT  DW 0
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX
    CLD

    LEA DX, MSG_K
    MOV AH, 09H
    INT 21H
    LEA DX, KEY_BUF
    MOV AH, 0AH
    INT 21H
    CALL NEWLINE

    LEA DX, MSG_S
    MOV AH, 09H
    INT 21H
    LEA DX, SENT_BUF
    MOV AH, 0AH
    INT 21H
    CALL NEWLINE

    MOV OCC_CNT, 0
    XOR AX, AX
    MOV AL, SENT_BUF+1
    XOR DX, DX
    MOV DL, KEY_BUF+1
    CMP DX, 0
    JE  SHOW_RES
    CMP AX, DX
    JB  SHOW_RES

    SUB AX, DX
    INC AX
    MOV BP, AX
    LEA BX, SENT_BUF+2

SCAN_LP:
    LEA SI, KEY_BUF+2
    MOV DI, BX
    MOV CX, DX
    REPZ CMPSB
    JNZ NO_HIT
    INC OCC_CNT
NO_HIT:
    INC BX
    DEC BP
    JNZ SCAN_LP

SHOW_RES:
    LEA DX, MSG_CNT
    MOV AH, 09H
    INT 21H
    MOV AX, OCC_CNT
    CALL PRINT_DEC16
    CALL NEWLINE

    MOV AX, 4C00H
    INT 21H

NEWLINE PROC NEAR
    PUSH AX
    PUSH DX
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    POP DX
    POP AX
    RET
NEWLINE ENDP

PRINT_DEC16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
PD_DIV:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    TEST AX, AX
    JNZ PD_DIV
PD_OUT:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP PD_OUT
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_DEC16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 在实验 2.2 的滑动窗口基础上，命中后不跳出而是 `INC OCC_CNT`，继续向后递增起点 `BX` 完成全部计数。\n"
                "2. `PRINT_DEC16` 采用除 10 取余压栈法输出任意无符号 16 位十进制数。\n"
                "3. 可在 DOSBox 中输入关键字 `aa`、句子 `aaaa`，验证输出为 `3`。"
            ),
        },
        {
            "id": "lab22_var_case_insensitive",
            "group_id": "lab22_case_insensitive",
            "topic": "exp2_2_string_search",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.2"],
            "instruction": (
                "实验 2.2 变形题：实现不区分大小写的字符串匹配程序（16 位 EXE），"
                "输入关键字和句子，若匹配则输出首次出现的 1-based 十进制位置，否则输出 `No match!`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    KEY_BUF  DB 41, 0, 41 DUP(0)
    SENT_BUF DB 121, 0, 121 DUP(0)
    MSG_K    DB 'Keyword: $'
    MSG_S    DB 'Sentence: $'
    MSG_OK   DB 'Match at (dec): $'
    MSG_NO   DB 'No match!', 0DH, 0AH, '$'
    CRLF     DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, MSG_K
    MOV AH, 09H
    INT 21H
    LEA DX, KEY_BUF
    MOV AH, 0AH
    INT 21H
    CALL NEWLINE

    LEA DX, MSG_S
    MOV AH, 09H
    INT 21H
    LEA DX, SENT_BUF
    MOV AH, 0AH
    INT 21H
    CALL NEWLINE

    XOR AX, AX
    MOV AL, SENT_BUF+1
    XOR DX, DX
    MOV DL, KEY_BUF+1
    CMP DX, 0
    JE  NOT_FOUND
    CMP AX, DX
    JB  NOT_FOUND

    SUB AX, DX
    INC AX
    MOV BP, AX
    LEA BX, SENT_BUF+2

TRY_START:
    LEA SI, KEY_BUF+2
    MOV DI, BX
    MOV CX, DX
CMP_LOOP:
    MOV AL, [SI]
    CALL TO_UPPER
    MOV AH, AL
    MOV AL, [DI]
    CALL TO_UPPER
    CMP AH, AL
    JNE MISMATCH
    INC SI
    INC DI
    LOOP CMP_LOOP
    JMP FOUND

MISMATCH:
    INC BX
    DEC BP
    JNZ TRY_START

NOT_FOUND:
    LEA DX, MSG_NO
    MOV AH, 09H
    INT 21H
    JMP EXIT_P

FOUND:
    LEA DX, MSG_OK
    MOV AH, 09H
    INT 21H
    MOV AX, BX
    SUB AX, OFFSET SENT_BUF+2
    INC AX
    CALL PRINT_DEC
    CALL NEWLINE

EXIT_P:
    MOV AX, 4C00H
    INT 21H

TO_UPPER PROC NEAR
    CMP AL, 'a'
    JB  TU_RET
    CMP AL, 'z'
    JA  TU_RET
    SUB AL, 20H
TU_RET:
    RET
TO_UPPER ENDP

NEWLINE PROC NEAR
    PUSH AX
    PUSH DX
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    POP DX
    POP AX
    RET
NEWLINE ENDP

PRINT_DEC PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
P_D1:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ P_D1
P_D2:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP P_D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_DEC ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 不区分大小写匹配无法直接用 `REPZ CMPSB`，改为逐字符调用 `TO_UPPER` 将小写字母 `'a'..'z'` 减 `20H` 统一为大写后再比较。\n"
                "2. 外层仍按 `n - m + 1` 次滑动起点 `BX`，找到时输出 1-based 十进制下标。"
            ),
        },

        # ==================== 实验 2.3 及变形 ====================
        {
            "id": "lab23_orig_com",
            "group_id": "lab23_count_char",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3", "my_labs/exp2_3_COUNT.ASM"],
            "instruction": (
                "请完成实验 2.3 分类统计字符个数（COUNT_CHAR）：接收一行不超过 80 个字符的输入（回车结束），"
                "统计英文字母、数字及其他字符个数并分别存入内存单元 `letter`、`digit`、`other`，同时在屏幕打印结果并便于 DEBUG 查看。\n"
                "格式要求：输出 16 位 DOS COM 格式（.model tiny / org 100h）。"
            ),
            "reference_code": count_code,
            "explanation": (
                "1. 在 `ORG 100H` 后用 3 字节 `JMP NEAR PTR MAIN` 将 `letter`、`digit`、`other` 固定在 `DS:0103H~0105H`，方便在 `DEBUG` 中执行 `d 103 105` 直接核对。\n"
                "2. 用 `INT 21H` 0AH 读取最多 80 字符，利用 `JCXZ` 防止空串导致 `LOOP` 回绕 65536 次。\n"
                "3. 依次比较 `'0'..'9'`、`'A'..'Z'`、`'a'..'z'` 区间归类计数，并用 `DEC_BYTE` 输出十进制。"
            ),
        },
        {
            "id": "lab23_orig_exe",
            "group_id": "lab23_count_char",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3", "汇编1117.ppt"],
            "instruction": (
                "使用标准 16 位 EXE 格式（DATA/STACK/CODE SEGMENT）完成实验 2.3：输入不超过 80 字符，"
                "按字母、数字、其他字符分类存入数据段开头的 `letter`、`digit`、`other` 字节单元，并在控制台打印三项统计值。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    letter DB 0
    digit  DB 0
    other  DB 0
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Input string (<=80 chars): $'
    MSG_L  DB 0DH, 0AH, 'letter = $'
    MSG_D  DB 0DH, 0AH, 'digit  = $'
    MSG_O  DB 0DH, 0AH, 'other  = $'
    CRLF   DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H

    MOV letter, 0
    MOV digit, 0
    MOV other, 0
    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    JCXZ SHOW_RESULT

NEXT_CH:
    MOV AL, [SI]
    INC SI
    CMP AL, '0'
    JB  CNT_OTHER
    CMP AL, '9'
    JBE CNT_DIGIT
    CMP AL, 'A'
    JB  CNT_OTHER
    CMP AL, 'Z'
    JBE CNT_LETTER
    CMP AL, 'a'
    JB  CNT_OTHER
    CMP AL, 'z'
    JBE CNT_LETTER
CNT_OTHER:
    INC other
    JMP LOOP_END
CNT_DIGIT:
    INC digit
    JMP LOOP_END
CNT_LETTER:
    INC letter
LOOP_END:
    LOOP NEXT_CH

SHOW_RESULT:
    LEA DX, MSG_L
    MOV AH, 09H
    INT 21H
    MOV AL, letter
    CALL PRINT_BYTE_DEC

    LEA DX, MSG_D
    MOV AH, 09H
    INT 21H
    MOV AL, digit
    CALL PRINT_BYTE_DEC

    LEA DX, MSG_O
    MOV AH, 09H
    INT 21H
    MOV AL, other
    CALL PRINT_BYTE_DEC

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

PRINT_BYTE_DEC PROC NEAR
    PUSH AX
    PUSH BX
    PUSH DX
    XOR AH, AH
    MOV BL, 10
    DIV BL
    MOV BH, AH
    CMP AL, 0
    JE  ONLY_UNIT
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
ONLY_UNIT:
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    POP DX
    POP BX
    POP AX
    RET
PRINT_BYTE_DEC ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. `letter`、`digit`、`other` 定义在 `DATA` 段首，偏移分别为 `0000H`、`0001H`、`0002H`，在 DEBUG 中 `d ds:0 2` 即可直接查看。\n"
                "2. 通过区间边界依次分拣数字、大写字母、小写字母与其他字符，回车符本身不包含在 `INBUF+1` 的有效计数中。"
            ),
        },
        {
            "id": "lab23_var_5class",
            "group_id": "lab23_five_class",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "实验 2.3 变形题：输入一行不超过 80 字符，分别统计大写字母、小写字母、数字、空格及其他字符个数，"
                "存入 `upper`、`lower`、`digit`、`space`、`other` 五个变量并屏幕打印（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    upper  DB 0
    lower  DB 0
    digit  DB 0
    space  DB 0
    other  DB 0
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Enter text: $'
    M_UP   DB 0DH, 0AH, 'Upper = $'
    M_LO   DB 0DH, 0AH, 'Lower = $'
    M_DI   DB 0DH, 0AH, 'Digit = $'
    M_SP   DB 0DH, 0AH, 'Space = $'
    M_OT   DB 0DH, 0AH, 'Other = $'
    CRLF   DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    JCXZ PRINT_ALL

LP:
    MOV AL, [SI]
    INC SI
    CMP AL, ' '
    JE  IS_SP
    CMP AL, '0'
    JB  IS_OT
    CMP AL, '9'
    JBE IS_DI
    CMP AL, 'A'
    JB  IS_OT
    CMP AL, 'Z'
    JBE IS_UP
    CMP AL, 'a'
    JB  IS_OT
    CMP AL, 'z'
    JBE IS_LO
IS_OT:
    INC other
    JMP LP_NEXT
IS_SP:
    INC space
    JMP LP_NEXT
IS_DI:
    INC digit
    JMP LP_NEXT
IS_UP:
    INC upper
    JMP LP_NEXT
IS_LO:
    INC lower
LP_NEXT:
    LOOP LP

PRINT_ALL:
    LEA DX, M_UP
    MOV AL, upper
    CALL SHOW_ITEM
    LEA DX, M_LO
    MOV AL, lower
    CALL SHOW_ITEM
    LEA DX, M_DI
    MOV AL, digit
    CALL SHOW_ITEM
    LEA DX, M_SP
    MOV AL, space
    CALL SHOW_ITEM
    LEA DX, M_OT
    MOV AL, other
    CALL SHOW_ITEM

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

SHOW_ITEM PROC NEAR
    PUSH AX
    MOV AH, 09H
    INT 21H
    POP AX
    XOR AH, AH
    MOV BL, 10
    DIV BL
    MOV BH, AH
    CMP AL, 0
    JE  SI_U
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
SI_U:
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    RET
SHOW_ITEM ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 在实验 2.3 基础上细分大小写与空格计数，并抽出 `SHOW_ITEM` 子程序复用标签+两位数输出逻辑。\n"
                "2. 数据段前 5 字节依次为 `upper, lower, digit, space, other`，支持 DEBUG `d ds:0 4` 验证。"
            ),
        },
        {
            "id": "lab23_var_word_count",
            "group_id": "lab23_word_count",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行英文句子（不超过 80 字符），"
                "以空格或制表符作为分隔，统计其中单词个数并输出结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Enter a sentence: $'
    OUTMSG DB 0DH, 0AH, 'Word count = $'
    CRLF   DB 0DH, 0AH, '$'
    WCNT   DW 0
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    XOR BL, BL             ; BL=0 表示当前在空白区, BL=1 表示在单词内
    MOV WCNT, 0
    JCXZ DISP_W

SCAN_W:
    MOV AL, [SI]
    INC SI
    CMP AL, ' '
    JE  SET_OUT
    CMP AL, 09H
    JE  SET_OUT
    TEST BL, BL
    JNZ NEXT_W
    MOV BL, 1
    INC WCNT
    JMP NEXT_W
SET_OUT:
    XOR BL, BL
NEXT_W:
    LOOP SCAN_W

DISP_W:
    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    MOV AX, WCNT
    CALL OUT_DEC
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

OUT_DEC PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
OD1:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ OD1
OD2:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP OD2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
OUT_DEC ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 用状态标志 `BL`（0=处于空白、1=处于单词内）扫描输入串：仅在由空白进入非空白字符时递增 `WCNT`，正确处理连续多个空格及首尾空格。\n"
                "2. 空行时 `JCXZ` 直接输出 0。"
            ),
        },
        {
            "id": "lab23_var_01h_char_by_char",
            "group_id": "lab23_int21_01h",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "按实验 2.3 教材提示的另一种思路：不经 0AH 缓冲输入，直接循环调用 `INT 21H` 01H 号功能逐字符读取键盘输入，"
                "遇到回车（0DH）或满 80 字符结束，实时统计 `letter`、`digit`、`other` 并打印结果（16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    letter DB 0
    digit  DB 0
    other  DB 0
    BUF    DB 80 DUP(0)
    PROMPT DB 'Type chars (Enter to finish): $'
    RES_L  DB 0DH, 0AH, 'letter=$'
    RES_D  DB '  digit=$'
    RES_O  DB '  other=$'
    CRLF   DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H

    LEA DI, BUF
    MOV CX, 80
READ_CH:
    MOV AH, 01H
    INT 21H
    CMP AL, 0DH
    JE  FINISH_IN
    MOV [DI], AL
    INC DI

    CMP AL, '0'
    JB  C_OTH
    CMP AL, '9'
    JBE C_DIG
    CMP AL, 'A'
    JB  C_OTH
    CMP AL, 'Z'
    JBE C_LET
    CMP AL, 'a'
    JB  C_OTH
    CMP AL, 'z'
    JBE C_LET
C_OTH:
    INC other
    JMP C_NEXT
C_DIG:
    INC digit
    JMP C_NEXT
C_LET:
    INC letter
C_NEXT:
    LOOP READ_CH

FINISH_IN:
    LEA DX, RES_L
    MOV AH, 09H
    INT 21H
    MOV AL, letter
    CALL PRINT_U8
    LEA DX, RES_D
    MOV AH, 09H
    INT 21H
    MOV AL, digit
    CALL PRINT_U8
    LEA DX, RES_O
    MOV AH, 09H
    INT 21H
    MOV AL, other
    CALL PRINT_U8
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

PRINT_U8 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH DX
    XOR AH, AH
    MOV BL, 10
    DIV BL
    MOV BH, AH
    TEST AL, AL
    JZ  PU_1
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
PU_1:
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    POP DX
    POP BX
    POP AX
    RET
PRINT_U8 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 采用 `INT 21H` 的 `01H` 号功能逐键读入并回显，遇到回车 `0DH` 立即跳出，上限 `CX=80`。\n"
                "2. 同时把字符存入 `BUF` 以便后续扩展或 DEBUG 观察内存。"
            ),
        },

        # ==================== 实验 2.4 及变形 / 教材例 2.1 ====================
        {
            "id": "lab24_orig_phone",
            "group_id": "lab24_phonebook",
            "topic": "exp2_4_phone_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.4", "my_labs/exp2_4_PHONE.ASM"],
            "instruction": (
                "请完成实验 2.4 查找电话号码（PHONE）：建立最多 50 项的电话号码表 `tel_tab`（每项 20 字节人名 + 8 字节电话号码，不足补空格），"
                "按模块化子程序 `input_name`、`stor_name`、`inphone`、`name_sort`、`name_search`、`printline` 实现录入、"
                "按人名 ASCII 排序、循环询问 `Do you want a telephone number?(Y/N)` 并按表格格式输出查询结果（标准 16 位 EXE）。"
            ),
            "reference_code": phone_code,
            "explanation": (
                "1. 全程采用标准 16 位 DOS EXE 段结构，初始化 `DS=ES=DATA`，用 `REP STOSB` 填空格规范化 20/8 字节定长字段。\n"
                "2. `name_sort` 对 28 字节定长记录做带提前终止标志的冒泡排序，`name_search` 在有序表上使用折半查找（`REPE CMPSB` 比较 20 字节人名）。\n"
                "3. 汇编命令：`JWASM -mz PHONE.ASM`，在 DOSBox 0.74 中运行 `PHONE.EXE` 交互测试。"
            ),
        },
        {
            "id": "lab24_var_student_score",
            "group_id": "lab24_student_table",
            "topic": "exp2_4_phone_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.4"],
            "instruction": (
                "实验 2.4 变形题：建立最多 20 项的学生成绩表（每项 12 字节姓名 + 4 字节成绩字符串，共 16 字节/项，不足补空格）。"
                "循环录入姓名和成绩（空姓名结束），按姓名升序冒泡排序后，支持输入姓名查询并输出对应成绩（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
MAX_STU  EQU 20
NAME_SZ  EQU 12
SCORE_SZ EQU 4
REC_SZ   EQU NAME_SZ + SCORE_SZ

DATA SEGMENT
    stu_tab  DB MAX_STU * REC_SZ DUP(' ')
    stu_cnt  DW 0
    cur_off  DW 0
    in_name  DB NAME_SZ+1, 0, NAME_SZ+1 DUP(0)
    in_score DB SCORE_SZ+1, 0, SCORE_SZ+1 DUP(0)
    w_name   DB NAME_SZ DUP(' ')
    swap_rec DB REC_SZ DUP(' ')
    out_buf  DB NAME_SZ DUP(' '), '  ', SCORE_SZ DUP(' '), 0DH, 0AH, '$'
    P_NAME   DB 'Name (Enter to finish): $'
    P_SCORE  DB 'Score (0-100): $'
    P_QUERY  DB 'Query name (Enter to quit): $'
    MSG_NF   DB 'Not found.', 0DH, 0AH, '$'
    CRLF     DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX
    CLD

IN_LOOP:
    CMP stu_cnt, MAX_STU
    JAE DO_SORT
    LEA DX, P_NAME
    MOV AH, 09H
    INT 21H
    CALL READ_NAME
    TEST AL, AL
    JZ  DO_SORT

    LEA SI, w_name
    LEA DI, stu_tab
    ADD DI, cur_off
    MOV CX, NAME_SZ
    REP MOVSB

    LEA DX, P_SCORE
    MOV AH, 09H
    INT 21H
    LEA DX, in_score
    MOV AH, 0AH
    INT 21H
    CALL NEWLINE

    LEA DI, stu_tab
    ADD DI, cur_off
    ADD DI, NAME_SZ
    XOR CX, CX
    MOV CL, in_score+1
    CMP CX, SCORE_SZ
    JBE CP_SC
    MOV CX, SCORE_SZ
CP_SC:
    JCXZ NEXT_STU
    LEA SI, in_score+2
    REP MOVSB
NEXT_STU:
    ADD cur_off, REC_SZ
    INC stu_cnt
    JMP IN_LOOP

DO_SORT:
    CALL SORT_STU

Q_LOOP:
    LEA DX, P_QUERY
    MOV AH, 09H
    INT 21H
    CALL READ_NAME
    TEST AL, AL
    JZ  QUIT_PROG

    CALL FIND_STU
    JC  Q_NF
    ; SI 返回匹配记录首址
    LEA DI, out_buf
    MOV CX, NAME_SZ
    REP MOVSB
    ADD DI, 2
    MOV CX, SCORE_SZ
    REP MOVSB
    LEA DX, out_buf
    MOV AH, 09H
    INT 21H
    JMP Q_LOOP

Q_NF:
    LEA DX, MSG_NF
    MOV AH, 09H
    INT 21H
    JMP Q_LOOP

QUIT_PROG:
    MOV AX, 4C00H
    INT 21H

READ_NAME PROC NEAR
    LEA DI, w_name
    MOV CX, NAME_SZ
    MOV AL, ' '
    REP STOSB
    LEA DX, in_name
    MOV AH, 0AH
    INT 21H
    CALL NEWLINE
    XOR CX, CX
    MOV CL, in_name+1
    MOV AL, CL
    JCXZ RN_END
    CMP CX, NAME_SZ
    JBE RN_CP
    MOV CX, NAME_SZ
RN_CP:
    LEA SI, in_name+2
    LEA DI, w_name
    REP MOVSB
RN_END:
    RET
READ_NAME ENDP

SORT_STU PROC NEAR
    MOV BX, stu_cnt
    CMP BX, 1
    JLE SS_RET
    DEC BX
SS_OUT:
    MOV CX, BX
    LEA SI, stu_tab
SS_IN:
    MOV DI, SI
    ADD DI, REC_SZ
    PUSH CX
    PUSH SI
    PUSH DI
    MOV CX, NAME_SZ
    REPE CMPSB
    POP DI
    POP SI
    POP CX
    JBE SS_NOSWAP
    PUSH CX
    PUSH SI
    PUSH DI
    MOV DI, OFFSET swap_rec
    MOV CX, REC_SZ
    REP MOVSB
    MOV BP, SP
    MOV SI, [BP]
    MOV DI, [BP+2]
    MOV CX, REC_SZ
    REP MOVSB
    MOV SI, OFFSET swap_rec
    MOV DI, [BP]
    MOV CX, REC_SZ
    REP MOVSB
    POP DI
    POP SI
    POP CX
SS_NOSWAP:
    ADD SI, REC_SZ
    LOOP SS_IN
    DEC BX
    JNZ SS_OUT
SS_RET:
    RET
SORT_STU ENDP

FIND_STU PROC NEAR
    MOV CX, stu_cnt
    JCXZ FS_FAIL
    LEA BX, stu_tab
FS_LP:
    PUSH CX
    LEA SI, w_name
    MOV DI, BX
    MOV CX, NAME_SZ
    REPE CMPSB
    POP CX
    JE  FS_OK
    ADD BX, REC_SZ
    LOOP FS_LP
FS_FAIL:
    STC
    RET
FS_OK:
    MOV SI, BX
    CLC
    RET
FIND_STU ENDP

NEWLINE PROC NEAR
    PUSH AX
    PUSH DX
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    POP DX
    POP AX
    RET
NEWLINE ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 与实验 2.4 一致采用定长记录表（16 字节/项），输入前先填满空格便于等长 `REPE CMPSB` 比较与对齐输出。\n"
                "2. `FIND_STU` 用进位标志 `CF` 返回查找结果（`CF=0` 且 `SI` 指向记录表示命中，`CF=1` 表示未找到）。"
            ),
        },
        {
            "id": "course_ex21_stoktab",
            "group_id": "course_ex21_stock_lookup",
            "topic": "exp2_4_phone_table",
            "source_refs": ["汇编1103.ppt#节选10-13"],
            "instruction": (
                "根据课件《汇编1103.ppt》例 2.1 实现库存商品查表程序（标准 16 位 EXE）："
                "在数据段建立 6 项 `stoktab`（每项 2 字节两位编号 + 12 字节商品名，共 14 字节），"
                "输入两位商品编号（如 `05`、`12`、`27`），查到则用 `REP MOVSW` 拷入输出区并显示，未查到显示提示，空回车退出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    mess1   DB 'stock number? $'
    mess_nf DB 'Stock number not in table!', 0DH, 0AH, '$'
    crlf    DB 0DH, 0AH, '$'
    stoknin LABEL BYTE
    max_len DB 3
    act_len DB ?
    stokn   DB 3 DUP(?)

    stoktab DB '05', ' Excavators '
            DB '08', ' Lifters    '
            DB '09', ' Presses    '
            DB '12', ' Valves     '
            DB '23', ' Processors '
            DB '27', ' Pumps      '
    TAB_CNT EQU 6
    descrn  DB 14 DUP(20H), 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK
MAIN PROC FAR
START:
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX
    CLD

QUERY:
    LEA DX, mess1
    MOV AH, 09H
    INT 21H

    LEA DX, stoknin
    MOV AH, 0AH
    INT 21H

    LEA DX, crlf
    MOV AH, 09H
    INT 21H

    CMP act_len, 0
    JE  EXIT_PROG
    CMP act_len, 2
    JNE NOT_IN_TAB

    MOV AL, stokn
    MOV AH, stokn+1
    MOV CX, TAB_CNT
    LEA SI, stoktab

A20:
    CMP AX, WORD PTR [SI]
    JE  A30
    ADD SI, 14
    LOOP A20

NOT_IN_TAB:
    LEA DX, mess_nf
    MOV AH, 09H
    INT 21H
    JMP QUERY

A30:
    MOV CX, 7
    LEA DI, descrn
    REP MOVSW
    LEA DX, descrn
    MOV AH, 09H
    INT 21H
    JMP QUERY

EXIT_PROG:
    MOV AX, 4C00H
    INT 21H
MAIN ENDP
CODE ENDS
    END MAIN""",
            "explanation": (
                "1. 完整还原课件《汇编1103.ppt》例 2.1：`stoknin` 使用 `LABEL BYTE` 定义 0AH 缓冲区，将两位编号合成字 `AX` 与 `WORD PTR [SI]` 直接比较。\n"
                "2. 每项 14 字节即 7 个字，命中后用 `MOV CX, 7` 配合 `REP MOVSW` 拷贝整条记录到 `descrn` 显示。"
            ),
        },
        {
            "id": "lab24_var_binary_search_str",
            "group_id": "lab24_sorted_names_bsearch",
            "topic": "exp2_4_phone_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.4"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：数据段预置 8 个已按字典序排好序的定长 10 字节英文人名表，"
                "用户输入待查姓名，使用折半查找输出该姓名在表中的 1-based 序号或 `Not found.`。"
            ),
            "reference_code": """.8086
REC_LEN EQU 10
N_ITEMS EQU 8

DATA SEGMENT
    NAMES  DB 'ALICE     '
           DB 'BOB       '
           DB 'CHARLIE   '
           DB 'DAVID     '
           DB 'FRANK     '
           DB 'HELEN     '
           DB 'JACK      '
           DB 'TOM       '
    INBUF  DB 11, 0, 11 DUP(0)
    KEY    DB REC_LEN DUP(' ')
    PROMPT DB 'Search name (UPPERCASE): $'
    FOUNDM DB 'Found at index: $'
    NFM    DB 'Not found.', 0DH, 0AH, '$'
    CRLF   DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX
    CLD

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    JCXZ NOT_F
    CMP CX, REC_LEN
    JBE COPY_K
    MOV CX, REC_LEN
COPY_K:
    LEA SI, INBUF+2
    LEA DI, KEY
    REP MOVSB

    XOR BX, BX               ; low = 0
    MOV DX, N_ITEMS - 1      ; high = 7
BS_LP:
    CMP BX, DX
    JG  NOT_F
    MOV AX, BX
    ADD AX, DX
    SHR AX, 1                ; mid
    PUSH DX
    PUSH AX
    MOV CX, REC_LEN
    MUL CX
    LEA DI, NAMES
    ADD DI, AX
    LEA SI, KEY
    MOV CX, REC_LEN
    REPE CMPSB
    JE  IS_FOUND
    JB  GO_LEFT
    POP AX
    POP DX
    INC AX
    MOV BX, AX
    JMP BS_LP
GO_LEFT:
    POP AX
    POP DX
    DEC AX
    MOV DX, AX
    JMP BS_LP

IS_FOUND:
    POP AX                   ; mid (0-based)
    POP DX
    INC AL
    ADD AL, '0'
    PUSH AX
    LEA DX, FOUNDM
    MOV AH, 09H
    INT 21H
    POP DX
    MOV AH, 02H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    JMP DONE

NOT_F:
    LEA DX, NFM
    MOV AH, 09H
    INT 21H

DONE:
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 输入串右补空格规范化为 10 字节 `KEY`，再在预排序 `NAMES` 表上折半查找。\n"
                "2. 注意 `CMP BX, DX / JG NOT_F` 必须用带符号跳转，避免 `high` 减到 `-1`（`FFFFH`）时无符号比较出错。"
            ),
        },
        {
            "id": "lab22_var_replace_char",
            "group_id": "lab22_replace_char",
            "topic": "exp2_2_string_search",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.2"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串，再输入两个单字符 `old_ch` 和 `new_ch`，"
                "将字符串中所有 `old_ch` 替换为 `new_ch` 并输出替换后的字符串及替换次数。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BUF   DB 81, 0, 81 DUP(0)
    M_STR DB 'Input string: $'
    M_OLD DB 0DH, 0AH, 'Old char: $'
    M_NEW DB 0DH, 0AH, 'New char: $'
    M_OUT DB 0DH, 0AH, 'Result: $'
    M_CNT DB 0DH, 0AH, 'Replaced count: $'
    CRLF  DB 0DH, 0AH, '$'
    RCNT  DB 0
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, M_STR
    MOV AH, 09H
    INT 21H
    LEA DX, BUF
    MOV AH, 0AH
    INT 21H

    LEA DX, M_OLD
    MOV AH, 09H
    INT 21H
    MOV AH, 01H
    INT 21H
    MOV BL, AL

    LEA DX, M_NEW
    MOV AH, 09H
    INT 21H
    MOV AH, 01H
    INT 21H
    MOV BH, AL

    XOR CX, CX
    MOV CL, BUF+1
    LEA SI, BUF+2
    MOV RCNT, 0
    JCXZ TERM_STR
REP_LP:
    CMP [SI], BL
    JNE SKIP_R
    MOV [SI], BH
    INC RCNT
SKIP_R:
    INC SI
    LOOP REP_LP

TERM_STR:
    MOV BYTE PTR [SI], '$'
    LEA DX, M_OUT
    MOV AH, 09H
    INT 21H
    LEA DX, BUF+2
    MOV AH, 09H
    INT 21H

    LEA DX, M_CNT
    MOV AH, 09H
    INT 21H
    XOR AH, AH
    MOV AL, RCNT
    MOV BL, 10
    DIV BL
    MOV BH, AH
    TEST AL, AL
    JZ  ONE_D
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
ONE_D:
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 原地扫描 `BUF+2` 长度为 `BUF+1` 的字符区，匹配 `BL` 时写回 `BH` 并累计 `RCNT`。\n"
                "2. 循环结束后在 `[SI]` 写入 `'$'` 结束符，即可直接调用 `INT 21H` 09H 打印修改后的字符串。"
            ),
        },
        {
            "id": "lab21_var_colored_box",
            "group_id": "lab21_ascii_frame",
            "topic": "exp2_1_ascii_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.1"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE），用字符 `+`、`-`、`|` 在屏幕上打印一个 6 行 20 列的矩形边框，"
                "内部填充空格。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    CRLF DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    CALL PRINT_BORDER
    MOV CX, 4
MID_ROWS:
    PUSH CX
    MOV DL, '|'
    MOV AH, 02H
    INT 21H
    MOV CX, 18
SPC_LP:
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    LOOP SPC_LP
    MOV DL, '|'
    MOV AH, 02H
    INT 21H
    CALL NEWLINE
    POP CX
    LOOP MID_ROWS

    CALL PRINT_BORDER
    MOV AX, 4C00H
    INT 21H

PRINT_BORDER PROC NEAR
    PUSH CX
    PUSH DX
    MOV DL, '+'
    MOV AH, 02H
    INT 21H
    MOV CX, 18
PB_LP:
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    LOOP PB_LP
    MOV DL, '+'
    MOV AH, 02H
    INT 21H
    CALL NEWLINE
    POP DX
    POP CX
    RET
PRINT_BORDER ENDP

NEWLINE PROC NEAR
    PUSH AX
    PUSH DX
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    POP DX
    POP AX
    RET
NEWLINE ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 顶边与底边抽取为子程序 `PRINT_BORDER`，中间 4 行由外层 `CX=4` 与内层 `CX=18` 双重循环打印 `|` 与空格。\n"
                "2. 所有内层循环前均通过堆栈保存外层 `CX`。"
            ),
        },
        {
            "id": "lab23_var_freq_az",
            "group_id": "lab23_letter_histogram",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "实验 2.3 进阶题：输入一行字符串（最多 80 字符），忽略大小写统计每个英文字母 A~Z 的出现次数，"
                "只输出出现次数大于 0 的字母及其次数（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    FREQ   DB 26 DUP(0)
    PROMPT DB 'Input text: $'
    CRLF   DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    JCXZ SHOW_FREQ

CNT_LP:
    MOV AL, [SI]
    INC SI
    CMP AL, 'a'
    JB  CHK_UP
    CMP AL, 'z'
    JA  NEXT_C
    SUB AL, 20H
CHK_UP:
    CMP AL, 'A'
    JB  NEXT_C
    CMP AL, 'Z'
    JA  NEXT_C
    SUB AL, 'A'
    XOR BH, BH
    MOV BL, AL
    INC FREQ[BX]
NEXT_C:
    LOOP CNT_LP

SHOW_FREQ:
    XOR BX, BX
    MOV CX, 26
DISP_LP:
    MOV AL, FREQ[BX]
    TEST AL, AL
    JZ  SKIP_D
    MOV DL, BL
    ADD DL, 'A'
    MOV AH, 02H
    INT 21H
    MOV DL, ':'
    MOV AH, 02H
    INT 21H
    CALL PRINT_U8
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
SKIP_D:
    INC BX
    LOOP DISP_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U8 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH DX
    XOR AH, AH
    MOV BL, 10
    DIV BL
    MOV BH, AH
    TEST AL, AL
    JZ  PU8_U
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
PU8_U:
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    POP DX
    POP BX
    POP AX
    RET
PRINT_U8 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 开辟 26 字节计数数组 `FREQ`，将输入字母统一转为大写后减 `'A'` 得下标 `BX`（0~25），直接 `INC FREQ[BX]`。\n"
                "2. 输出阶段遍历 26 项，跳过计数值为 0 的字母。"
            ),
        },
        {
            "id": "lab22_var_delete_substr",
            "group_id": "lab22_remove_char",
            "topic": "exp2_2_string_search",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.2"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串，删除其中所有的空格字符并将紧凑后的结果存入 `OUTSTR` 并显示。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    OUTSTR DB 82 DUP('$')
    PROMPT DB 'Input string: $'
    RESMSG DB 0DH, 0AH, 'Without spaces: $'
    CRLF   DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX
    CLD

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    LEA DI, OUTSTR
    JCXZ END_CP

FILT_LP:
    LODSB
    CMP AL, ' '
    JE  SKIP_SP
    STOSB
SKIP_SP:
    LOOP FILT_LP

END_CP:
    MOV AL, '$'
    STOSB

    LEA DX, RESMSG
    MOV AH, 09H
    INT 21H
    LEA DX, OUTSTR
    MOV AH, 09H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 结合串指令 `LODSB` 读取源串 `DS:SI` 与 `STOSB` 写入目的串 `ES:DI`，遇空格跳过写入。\n"
                "2. 末尾补 `'$'` 后直接用 `INT 21H` 09H 输出。"
            ),
        },
        {
            "id": "lab23_var_vowels",
            "group_id": "lab23_vowel_count",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串，统计其中元音字母（A/E/I/O/U，不区分大小写）"
                "的个数并显示结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    VOWELS DB 'AEIOUaeiou'
    PROMPT DB 'Input string: $'
    RESMSG DB 0DH, 0AH, 'Vowels = $'
    CRLF   DB 0DH, 0AH, '$'
    VCNT   DB 0
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX
    CLD

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    MOV VCNT, 0
    JCXZ DISP_V

OUTER_V:
    LODSB
    PUSH CX
    LEA DI, VOWELS
    MOV CX, 10
    REPNE SCASB
    POP CX
    JNE NOT_V
    INC VCNT
NOT_V:
    LOOP OUTER_V

DISP_V:
    LEA DX, RESMSG
    MOV AH, 09H
    INT 21H
    XOR AH, AH
    MOV AL, VCNT
    MOV BL, 10
    DIV BL
    MOV BH, AH
    TEST AL, AL
    JZ  V_ONE
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
V_ONE:
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 使用 `REPNE SCASB` 在 `VOWELS` 表（10 字节）中查找当前字符 `AL`，若 `ZF=1`（`JE`）则命中元音并累加 `VCNT`。\n"
                "2. 注意 `POP CX` 不影响标志位 `ZF`，因此可直接紧跟 `JNE` 判断结果。"
            ),
        },
        {
            "id": "lab24_var_insert_sorted_rec",
            "group_id": "lab24_phone_com_mini",
            "topic": "exp2_4_phone_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.4"],
            "instruction": (
                "用 16 位 DOS COM 格式（.model tiny / org 100h）实现精简版电话查询程序："
                "内置 5 条按人名排序的电话表（每项 10 字节姓名 + 8 字节电话），输入姓名查找并打印电话号码或 `Not found.`。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
    JMP MAIN

REC_LEN EQU 18
N_REC   EQU 5
TEL_TAB DB 'ALICE     ', '88001001'
        DB 'BOB       ', '88001002'
        DB 'DAVID     ', '88001003'
        DB 'LIHUA     ', '88001004'
        DB 'ZHANGSAN  ', '88001005'
PROMPT  DB 'Query name (UPPER): $'
NOFND   DB 'Not found.', 0DH, 0AH, '$'
CRLF    DB 0DH, 0AH, '$'
INBUF   DB 11, 0, 11 DUP(0)
KEYBUF  DB 10 DUP(' ')
OUTTEL  DB 8 DUP(' '), 0DH, 0AH, '$'

MAIN:
    PUSH CS
    POP DS
    PUSH CS
    POP ES
    CLD

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    JCXZ FAIL_Q
    CMP CX, 10
    JBE CP_KEY
    MOV CX, 10
CP_KEY:
    LEA SI, INBUF+2
    LEA DI, KEYBUF
    REP MOVSB

    MOV CX, N_REC
    LEA BX, TEL_TAB
SEARCH_LP:
    PUSH CX
    LEA SI, KEYBUF
    MOV DI, BX
    MOV CX, 10
    REPE CMPSB
    POP CX
    JE  HIT_Q
    ADD BX, REC_LEN
    LOOP SEARCH_LP

FAIL_Q:
    LEA DX, NOFND
    MOV AH, 09H
    INT 21H
    JMP DONE_Q

HIT_Q:
    MOV SI, BX
    ADD SI, 10
    LEA DI, OUTTEL
    MOV CX, 8
    REP MOVSB
    LEA DX, OUTTEL
    MOV AH, 09H
    INT 21H

DONE_Q:
    MOV AX, 4C00H
    INT 21H
    END MAIN""",
            "explanation": (
                "1. COM 程序入口 `ORG 100H` 处先 `JMP MAIN` 跳过内嵌数据区，再将 `DS`/`ES` 置为 `CS`。\n"
                "2. 按 18 字节步长遍历 `TEL_TAB`，匹配前 10 字节人名后拷贝后 8 字节电话号码输出。"
            ),
        },
    ]
