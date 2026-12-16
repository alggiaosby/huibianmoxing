# scripts/dataset_parts/part5_extended_problems.py
"""
扩展实战与考题级 8086 汇编程序（覆盖实验 2.1~2.4 深度变形、BCD 乘除、校验和、
循环移位、矩阵对角线、括号匹配、命令行参数 PSP、十六进制内存转储、格雷码、频率统计等）。
"""


def get_samples():
    return [
        {
            "id": "ext_01_search_all_positions_hex",
            "group_id": "ext_search_all_hex",
            "topic": "exp2_2_string_search",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.2"],
            "instruction": (
                "实验 2.2 进阶变形：输入关键字与句子，找出关键字在句子中所有出现位置（1-based），"
                "以两位十六进制依次输出所有匹配位置；若一次未出现则输出 `No match!`（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    KEYBUF  DB 41, 0, 41 DUP(0)
    SENTBUF DB 121, 0, 121 DUP(0)
    P_K     DB 'Keyword: $'
    P_S     DB 'Sentence: $'
    M_POS   DB 'Positions (hex): $'
    M_NO    DB 'No match!', 0DH, 0AH, '$'
    CRLF    DB 0DH, 0AH, '$'
    HIT_FLG DB 0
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

    LEA DX, P_K
    MOV AH, 09H
    INT 21H
    LEA DX, KEYBUF
    MOV AH, 0AH
    INT 21H
    CALL NEWLINE

    LEA DX, P_S
    MOV AH, 09H
    INT 21H
    LEA DX, SENTBUF
    MOV AH, 0AH
    INT 21H
    CALL NEWLINE

    XOR AX, AX
    MOV AL, SENTBUF+1
    XOR DX, DX
    MOV DL, KEYBUF+1
    TEST DX, DX
    JZ  CHK_NONE
    CMP AX, DX
    JB  CHK_NONE

    SUB AX, DX
    INC AX
    MOV BP, AX
    LEA BX, SENTBUF+2
    MOV HIT_FLG, 0

SCAN_LP:
    LEA SI, KEYBUF+2
    MOV DI, BX
    MOV CX, DX
    REPZ CMPSB
    JNZ STEP_NEXT

    CMP HIT_FLG, 0
    JNE PRINT_THIS
    MOV HIT_FLG, 1
    PUSH DX
    LEA DX, M_POS
    MOV AH, 09H
    INT 21H
    POP DX

PRINT_THIS:
    MOV AX, BX
    SUB AX, OFFSET SENTBUF+2
    INC AX
    CALL PRINT_HEX8
    PUSH DX
    MOV DL, 'H'
    MOV AH, 02H
    INT 21H
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    POP DX

STEP_NEXT:
    INC BX
    DEC BP
    JNZ SCAN_LP

CHK_NONE:
    CMP HIT_FLG, 0
    JNE FINISH
    LEA DX, M_NO
    MOV AH, 09H
    INT 21H
    JMP EXIT_P
FINISH:
    CALL NEWLINE
EXIT_P:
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

PRINT_HEX8 PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV AH, AL
    MOV CL, 4
    SHR AL, CL
    CALL OUT_N
    MOV AL, AH
    AND AL, 0FH
    CALL OUT_N
    POP DX
    POP CX
    POP AX
    RET
PRINT_HEX8 ENDP

OUT_N PROC NEAR
    ADD AL, '0'
    CMP AL, '9'
    JBE ON_1
    ADD AL, 7
ON_1:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    RET
OUT_N ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 在实验 2.2 基础上用 `HIT_FLG` 标记是否至少命中一次，每次命中不中断而是打印当前 1-based 十六进制位置并继续扫描。"
            ),
        },
        {
            "id": "ext_02_ascii_table_col_major",
            "group_id": "ext_ascii_col_major",
            "topic": "exp2_1_ascii_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.1"],
            "instruction": (
                "实验 2.1 变形题：按 16 行 × 6 列以「列优先」顺序输出可打印 ASCII 字符 `20H~7FH`"
                "（即第 1 行输出 `20H, 30H, 40H, 50H, 60H, 70H`，相邻用空格隔开，16 位 EXE）。"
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

    MOV BL, 20H             ; 当前行首字符 20H..2FH
    MOV CX, 16
ROW_LP:
    PUSH CX
    MOV BH, BL              ; 本行第 0 列
    MOV CX, 6
COL_LP:
    MOV DL, BH
    MOV AH, 02H
    INT 21H
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD BH, 10H             ; 下一列步进 16 (10H)
    LOOP COL_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    INC BL
    POP CX
    LOOP ROW_LP

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 相比行优先的 `INC DL`，列优先只需外层每行 `INC BL`，内层每列 `ADD BH, 10H` 即可按列排布 `20H..7FH`。"
            ),
        },
        {
            "id": "ext_03_bcd_mul_aam",
            "group_id": "ext_bcd_aam_aad",
            "topic": "arithmetic_bcd",
            "source_refs": ["汇编1013.ppt#节选13"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：演示非压缩 BCD 乘法调整 `AAM` 与除法调整 `AAD`："
                "输入两个一位数字计算乘积并用 `AAM` 输出两位十进制结果，同时把十进制 73（`AH=7, AL=3`）用 `AAD` 除以 8 输出商和余数。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    P1   DB 'Digit 1 (0-9): $'
    P2   DB 0DH, 0AH, 'Digit 2 (0-9): $'
    MMUL DB 0DH, 0AH, 'Product = $'
    MDIV DB 0DH, 0AH, '73 / 8 -> Q=$'
    MREM DB ' R=$'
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

    LEA DX, P1
    MOV AH, 09H
    INT 21H
    MOV AH, 01H
    INT 21H
    SUB AL, '0'
    MOV BL, AL

    LEA DX, P2
    MOV AH, 09H
    INT 21H
    MOV AH, 01H
    INT 21H
    SUB AL, '0'

    MUL BL                  ; AL = 0..81
    AAM                     ; AH = 十位, AL = 个位
    OR  AX, 3030H
    MOV BX, AX

    LEA DX, MMUL
    MOV AH, 09H
    INT 21H
    MOV DL, BH
    MOV AH, 02H
    INT 21H
    MOV DL, BL
    MOV AH, 02H
    INT 21H

    ; AAD 示例: 非压缩 BCD 73 (AH=7, AL=3) 除以 8
    MOV AH, 7
    MOV AL, 3
    AAD                     ; AL = 7*10 + 3 = 73, AH = 0
    MOV BL, 8
    DIV BL                  ; AL = 9 (商), AH = 1 (余数)
    MOV BX, AX

    LEA DX, MDIV
    MOV AH, 09H
    INT 21H
    MOV DL, BL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LEA DX, MREM
    MOV AH, 09H
    INT 21H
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
                "1. `AAM` 在 `MUL` 之后把二进制 `AL` 拆成 `AH=AL/10, AL=AL%10`；`AAD` 在 `DIV` 之前把非压缩 BCD `AH:AL` 合成二进制 `AL=AH*10+AL, AH=0`。"
            ),
        },
        {
            "id": "ext_04_bracket_balance",
            "group_id": "ext_stack_brackets",
            "topic": "subroutines",
            "source_refs": ["汇编0929.pptx#幻灯片30"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行含括号 `()`、`[]`、`{}` 的表达式，"
                "利用 8086 硬件堆栈（`PUSH`/`POP`）判断括号是否完全匹配，输出 `Balanced!` 或 `Unbalanced!`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Input expression: $'
    M_OK   DB 0DH, 0AH, 'Balanced!', 0DH, 0AH, '$'
    M_BAD  DB 0DH, 0AH, 'Unbalanced!', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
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

    MOV BP, SP              ; 记录初始栈底，便于判断栈空及清理
    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    JCXZ CHECK_EMPTY

SCAN_LP:
    MOV AL, [SI]
    INC SI
    CMP AL, '('
    JE  PUSH_OPEN
    CMP AL, '['
    JE  PUSH_OPEN
    CMP AL, '{'
    JE  PUSH_OPEN

    CMP AL, ')'
    JE  EXPECT_P
    CMP AL, ']'
    JE  EXPECT_B
    CMP AL, '}'
    JE  EXPECT_C
    JMP NEXT_CH

PUSH_OPEN:
    XOR AH, AH
    PUSH AX
    JMP NEXT_CH

EXPECT_P:
    MOV BL, '('
    JMP MATCH_TOP
EXPECT_B:
    MOV BL, '['
    JMP MATCH_TOP
EXPECT_C:
    MOV BL, '{'

MATCH_TOP:
    CMP SP, BP              ; 栈空却遇右括号 -> 失配
    JE  NOT_BAL
    POP AX
    CMP AL, BL
    JNE NOT_BAL

NEXT_CH:
    LOOP SCAN_LP

CHECK_EMPTY:
    CMP SP, BP
    JNE NOT_BAL

    LEA DX, M_OK
    JMP SHOW_R

NOT_BAL:
    MOV SP, BP              ; 恢复栈指针
    LEA DX, M_BAD

SHOW_R:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 用 `BP` 记下初始 `SP` 作为栈底基准：遇左括号入栈，遇右括号先检查 `SP == BP`（防下溢）再出栈比对，扫描完若 `SP == BP` 则完全匹配。"
            ),
        },
        {
            "id": "ext_05_gray_code_table",
            "group_id": "ext_gray_code",
            "topic": "bitwise_xlat",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输出 0~15 对应的 4 位二进制格雷码（公式 `G = B XOR (B >> 1)`）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    HDR  DB 'Dec -> Gray', 0DH, 0AH, '$'
    SEP  DB ' -> $'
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

    LEA DX, HDR
    MOV AH, 09H
    INT 21H

    XOR BL, BL
LP:
    MOV AL, BL
    CALL PRINT_U8_2D
    LEA DX, SEP
    MOV AH, 09H
    INT 21H

    MOV AL, BL
    MOV AH, AL
    SHR AH, 1
    XOR AL, AH              ; G = B ^ (B >> 1)
    CALL PRINT_BIN4

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    INC BL
    CMP BL, 16
    JB  LP

    MOV AX, 4C00H
    INT 21H

PRINT_U8_2D PROC NEAR
    PUSH AX
    PUSH BX
    PUSH DX
    XOR AH, AH
    MOV BL, 10
    DIV BL
    MOV BH, AH
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    POP DX
    POP BX
    POP AX
    RET
PRINT_U8_2D ENDP

PRINT_BIN4 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    MOV BL, AL
    MOV CL, 4
    SHL BL, CL              ; 将低 4 位移到高 4 位
    MOV CX, 4
PB4:
    SHL BL, 1
    MOV DL, '0'
    ADC DL, 0
    MOV AH, 02H
    INT 21H
    LOOP PB4
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_BIN4 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 二进制转格雷码仅需右移 1 位再与原值异或（`SHR AH, 1 / XOR AL, AH`），相邻两行格雷码恰好仅有一位不同。"
            ),
        },
        {
            "id": "ext_06_hexdump_buffer",
            "group_id": "ext_mem_hexdump",
            "topic": "debug_dosbox",
            "source_refs": ["debug常用命令简介.txt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：模拟 `DEBUG` 的 `D` 命令，将一段 32 字节缓冲区 `SAMPLE` 按每行 16 字节的格式"
                "打印出偏移地址、16 个十六进制字节以及右侧可打印 ASCII 视图。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SAMPLE DB '8086 MASM DEBUG!'
           DB 00H, 01H, 0DH, 0AH, 'DOSBox-0.74!'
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

    LEA SI, SAMPLE
    MOV CX, 2               ; 2 行 × 16 字节 = 32 字节
ROW_LP:
    PUSH CX
    ; 1. 打印 4 位偏移地址
    MOV BX, SI
    CALL PRINT_HEX16
    MOV DL, ':'
    MOV AH, 02H
    INT 21H
    MOV DL, ' '
    MOV AH, 02H
    INT 21H

    ; 2. 打印 16 字节十六进制
    PUSH SI
    MOV CX, 16
HEX_LP:
    MOV AL, [SI]
    CALL PRINT_HEX8
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP HEX_LP
    POP SI

    MOV DL, '|'
    MOV AH, 02H
    INT 21H

    ; 3. 打印 ASCII 视图（不可打印字符显示 '.'）
    MOV CX, 16
ASC_LP:
    MOV AL, [SI]
    CMP AL, 20H
    JB  DOT_CH
    CMP AL, 7EH
    JA  DOT_CH
    MOV DL, AL
    JMP OUT_A
DOT_CH:
    MOV DL, '.'
OUT_A:
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP ASC_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    POP CX
    LOOP ROW_LP

    MOV AX, 4C00H
    INT 21H

PRINT_HEX16 PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV CH, 4
P16: MOV CL, 4
    ROL BX, CL
    MOV AL, BL
    AND AL, 0FH
    CALL OUT_NIB
    DEC CH
    JNZ P16
    POP DX
    POP CX
    POP AX
    RET
PRINT_HEX16 ENDP

PRINT_HEX8 PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV AH, AL
    MOV CL, 4
    SHR AL, CL
    CALL OUT_NIB
    MOV AL, AH
    AND AL, 0FH
    CALL OUT_NIB
    POP DX
    POP CX
    POP AX
    RET
PRINT_HEX8 ENDP

OUT_NIB PROC NEAR
    ADD AL, '0'
    CMP AL, '9'
    JBE ON_1
    ADD AL, 7
ON_1:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    RET
OUT_NIB ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 每行保存并恢复 `SI` 遍历两次：第一遍打印 16 字节十六进制，第二遍把 `20H..7EH` 范围外的控制字符替换为 `'.'`，完美复刻 DEBUG `d` 输出。"
            ),
        },
        {
            "id": "ext_07_com_psp_cmdline",
            "group_id": "ext_psp_args",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt#节选23"],
            "instruction": (
                "编写 16 位 DOS COM 程序（.model tiny / org 100h）：读取程序段前缀 PSP `80H` 处的命令行参数长度与 `81H` 处的参数文本，"
                "在屏幕打印该命令行参数；若未传参数则打印 `No arguments.`。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
    JMP START

MSG_ARG DB 'Args:$'
MSG_NO  DB 'No arguments.', 0DH, 0AH, '$'
CRLF    DB 0DH, 0AH, '$'

START:
    PUSH CS
    POP DS

    XOR CX, CX
    MOV CL, DS:[80H]        ; PSP 80H 存放命令行字节数
    JCXZ NO_ARGS

    LEA DX, MSG_ARG
    MOV AH, 09H
    INT 21H

    MOV SI, 81H
ECHO_LP:
    MOV DL, [SI]
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP ECHO_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    JMP EXIT_P

NO_ARGS:
    LEA DX, MSG_NO
    MOV AH, 09H
    INT 21H

EXIT_P:
    MOV AX, 4C00H
    INT 21H
    END START""",
            "explanation": (
                "1. DOS 加载 COM 程序时 `CS=DS=ES=SS=PSP`，命令行参数长度位于 `PSP:0080H`，参数内容从 `PSP:0081H` 开始以 `0DH` 结尾。\n"
                "2. 在 DOSBox 中运行 `ARGS.COM hello 8086` 即可看到回显。"
            ),
        },
        {
            "id": "ext_08_xor_checksum",
            "group_id": "ext_checksum_xor_sum",
            "topic": "bitwise_xlat",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：计算字节缓冲区 `PACKET`（8 字节）的 8 位累加和校验（mod 256）"
                "与 8 位异或校验（BCC），分别以两位十六进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PACKET DB 12H, 34H, 56H, 78H, 9AH, 0BCH, 0DEH, 0F0H
    LEN    EQU 8
    M_SUM  DB 'Sum8 = $'
    M_XOR  DB 'H  XOR8 = $'
    CRLF   DB 'H', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA SI, PACKET
    MOV CX, LEN
    XOR BL, BL              ; BL = 累加和
    XOR BH, BH              ; BH = 异或校验
LP:
    MOV AL, [SI]
    ADD BL, AL
    XOR BH, AL
    INC SI
    LOOP LP

    LEA DX, M_SUM
    MOV AH, 09H
    INT 21H
    MOV AL, BL
    CALL PRINT_HEX8

    LEA DX, M_XOR
    MOV AH, 09H
    INT 21H
    MOV AL, BH
    CALL PRINT_HEX8

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_HEX8 PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV AH, AL
    MOV CL, 4
    SHR AL, CL
    CALL OUT_N
    MOV AL, AH
    AND AL, 0FH
    CALL OUT_N
    POP DX
    POP CX
    POP AX
    RET
PRINT_HEX8 ENDP

OUT_N PROC NEAR
    ADD AL, '0'
    CMP AL, '9'
    JBE ON_1
    ADD AL, 7
ON_1:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    RET
OUT_N ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 单趟循环同时用 `ADD BL, AL` 与 `XOR BH, AL` 算出两种通信校验码。"
            ),
        },
        {
            "id": "ext_09_array_rotate_left",
            "group_id": "ext_array_rot",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将无符号字节数组 `ARR = 1, 2, 3, 4, 5, 6, 7` 循环左移 2 位"
                "（结果为 `3, 4, 5, 6, 7, 1, 2`）并打印。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR  DB 1, 2, 3, 4, 5, 6, 7
    LEN  EQU 7
    K    EQU 2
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

    MOV DX, K
ROT_K:
    MOV AL, ARR[0]          ; 保存首元素
    XOR SI, SI
    MOV CX, LEN - 1
SHIFT_LP:
    MOV BL, ARR[SI+1]
    MOV ARR[SI], BL
    INC SI
    LOOP SHIFT_LP
    MOV ARR[LEN-1], AL      ; 首元素放到末尾
    DEC DX
    JNZ ROT_K

    XOR SI, SI
    MOV CX, LEN
OUT_LP:
    MOV DL, ARR[SI]
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP OUT_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 外层执行 `K=2` 次单步循环左移，每次暂存 `ARR[0]` 并将后续元素依次前移 1 位。"
            ),
        },
        {
            "id": "ext_10_matrix_diag_sum",
            "group_id": "ext_matrix_diag",
            "topic": "loops_arrays",
            "source_refs": ["汇编0929.pptx#幻灯片11"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：求 4×4 无符号字矩阵 `MAT` 的主对角线元素之和与副对角线元素之和，并分别打印。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MAT   DW  1,  2,  3,  4
          DW  5,  6,  7,  8
          DW  9, 10, 11, 12
          DW 13, 14, 15, 16
    N     EQU 4
    M_PRI DB 'Main diag = $'
    M_SEC DB '  Anti diag = $'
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

    ; 主对角线: 步长为 (N+1)*2 = 10 字节
    XOR AX, AX
    XOR SI, SI
    MOV CX, N
PRI_LP:
    ADD AX, MAT[SI]
    ADD SI, (N + 1) * 2
    LOOP PRI_LP
    PUSH AX

    ; 副对角线: 起点 (N-1)*2 = 6, 步长 (N-1)*2 = 6 字节
    XOR AX, AX
    MOV SI, (N - 1) * 2
    MOV CX, N
SEC_LP:
    ADD AX, MAT[SI]
    ADD SI, (N - 1) * 2
    LOOP SEC_LP
    MOV BX, AX

    LEA DX, M_PRI
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16

    LEA DX, M_SEC
    MOV AH, 09H
    INT 21H
    MOV AX, BX
    CALL PRINT_U16

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
D1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ D1
D2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 在一维按行展开的 `N×N` 字矩阵中，主对角线元素间隔 `(N+1)*2` 字节，副对角线间隔 `(N-1)*2` 字节，示例两条对角线和均为 `34`。"
            ),
        },
        {
            "id": "ext_11_xlat_subst_cipher",
            "group_id": "ext_xlat_cipher",
            "topic": "bitwise_xlat",
            "source_refs": ["汇编0929.pptx#幻灯片48"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：使用 `XLAT` 查表指令实现数字字符替换加密"
                "（输入一行含数字和字母的字符串，把数字 `'0'..'9'` 按映射表 `'7','3','9','0','5','1','8','2','6','4'` 加密，其他字符不变）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MAP_TAB DB '7390518264'
    INBUF   DB 81, 0, 81 DUP(0)
    PROMPT  DB 'Input text: $'
    OUTMSG  DB 0DH, 0AH, 'Mapped: $'
    CRLF    DB 0DH, 0AH, '$'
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

    LEA BX, MAP_TAB
    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    JCXZ TERM_M

MAP_LP:
    MOV AL, [SI]
    CMP AL, '0'
    JB  MAP_NXT
    CMP AL, '9'
    JA  MAP_NXT
    SUB AL, '0'
    XLAT
    MOV [SI], AL
MAP_NXT:
    INC SI
    LOOP MAP_LP

TERM_M:
    MOV BYTE PTR [SI], '$'
    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF+2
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
                "1. 对数字字符减 `'0'` 得索引 0..9 后直接执行 `XLAT` 查 `MAP_TAB[AL]` 写回原缓冲区。"
            ),
        },
        {
            "id": "ext_12_celsius_to_fahrenheit",
            "group_id": "ext_temp_conv",
            "topic": "arithmetic_signed",
            "source_refs": ["汇编1013.ppt#节选13"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：把摄氏温度数组 `C_ARR = -40, 0, 25, 100` 按公式 `F = C * 9 / 5 + 32` "
                "转换为华氏温度并带符号十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    C_ARR DW -40, 0, 25, 100
    LEN   EQU 4
    SEP   DB 'C -> $'
    SUF   DB 'F', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    XOR SI, SI
    MOV CX, LEN
LP:
    MOV AX, C_ARR[SI]
    CALL PRINT_S16
    LEA DX, SEP
    MOV AH, 09H
    INT 21H

    MOV AX, C_ARR[SI]
    MOV BX, 9
    IMUL BX
    MOV BX, 5
    IDIV BX
    ADD AX, 32
    CALL PRINT_S16

    LEA DX, SUF
    MOV AH, 09H
    INT 21H
    ADD SI, 2
    LOOP LP

    MOV AX, 4C00H
    INT 21H

PRINT_S16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    TEST AX, AX
    JNS P1
    PUSH AX
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    POP AX
    NEG AX
P1: XOR CX, CX
    MOV BX, 10
P2: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ P2
P3: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP P3
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_S16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. `IMUL BX` 自动产生 32 位带符号结果 `DX:AX`，因此紧跟 `IDIV BX` 无需再 `CWD`；`-40C -> -40F, 0C -> 32F, 25C -> 77F, 100C -> 212F`。"
            ),
        },
        {
            "id": "ext_13_div_by_subtraction",
            "group_id": "ext_sub_div",
            "topic": "loops_arrays",
            "source_refs": ["第七章2.ppt#节选20"],
            "instruction": (
                "根据课件《第七章2.ppt》减法除法宏思路：不使用 `DIV` 指令，仅用减法循环求无符号被除数 `DIVIDEND = 100` "
                "除以 `DIVISOR = 7` 的商和余数，并输出验证（16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    DIVIDEND DW 100
    DIVISOR  DW 7
    QUOT     DW 0
    REM      DW 0
    M_Q      DB 'Q = $'
    M_R      DB '  R = $'
    CRLF     DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV AX, DIVIDEND
    MOV BX, DIVISOR
    XOR CX, CX
COMP_LP:
    CMP AX, BX
    JB  DIV_DONE
    SUB AX, BX
    INC CX
    JMP COMP_LP
DIV_DONE:
    MOV QUOT, CX
    MOV REM, AX

    LEA DX, M_Q
    MOV AH, 09H
    INT 21H
    MOV AX, QUOT
    CALL PRINT_U16

    LEA DX, M_R
    MOV AH, 09H
    INT 21H
    MOV AX, REM
    CALL PRINT_U16

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
P1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ P1
P2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP P2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 只要 `AX >= BX`（无符号 `JB` 退出），就执行 `SUB AX, BX` 且商 `CX` 加 1，退出时 `CX=14, AX=2`。"
            ),
        },
        {
            "id": "ext_14_filter_nonzero",
            "group_id": "ext_compact_nonzero",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：把字数组 `SRC`（10 项，含若干 0）中的非零元素按原顺序复制到 `DST`，"
                "记录有效个数并输出 `DST`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SRC   DW 0, 12, 0, 35, 7, 0, 0, 88, 4, 0
    DST   DW 10 DUP(0)
    N_SRC EQU 10
    N_DST DW 0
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

    LEA SI, SRC
    LEA DI, DST
    MOV CX, N_SRC
    MOV N_DST, 0
LP:
    MOV AX, [SI]
    ADD SI, 2
    TEST AX, AX
    JZ  SKIP_Z
    MOV [DI], AX
    ADD DI, 2
    INC N_DST
SKIP_Z:
    LOOP LP

    XOR SI, SI
    MOV CX, N_DST
    JCXZ EXIT_P
OUT_LP:
    MOV AX, DST[SI]
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP OUT_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
EXIT_P:
    MOV AX, 4C00H
    INT 21H

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
D1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ D1
D2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 使用 `TEST AX, AX / JZ` 过滤零值，非零项写入 `[DI]` 并累加 `N_DST`，输出 `12 35 7 88 4`。"
            ),
        },
        {
            "id": "ext_15_digit_histogram",
            "group_id": "ext_digit_freq",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串（最多 80 字符），"
                "统计数字 `'0'..'9'` 各自出现的次数，存入 10 字节数组 `DFREQ` 并打印非零项。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    DFREQ  DB 10 DUP(0)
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
    JCXZ SHOW_F
CNT_LP:
    MOV AL, [SI]
    INC SI
    CMP AL, '0'
    JB  NXT_C
    CMP AL, '9'
    JA  NXT_C
    SUB AL, '0'
    XOR BH, BH
    MOV BL, AL
    INC DFREQ[BX]
NXT_C:
    LOOP CNT_LP

SHOW_F:
    XOR BX, BX
    MOV CX, 10
OUT_F:
    MOV AL, DFREQ[BX]
    TEST AL, AL
    JZ  SKP_F
    MOV DL, BL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    MOV DL, ':'
    MOV AH, 02H
    INT 21H
    CALL PRINT_U8
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
SKP_F:
    INC BX
    LOOP OUT_F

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
    JZ  U1
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
U1: MOV DL, BH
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
                "1. 利用 `DFREQ[BX]` 桶计数数组统计 0~9 出现频次，跳过计数为 0 的数字。"
            ),
        },
        {
            "id": "ext_16_remove_digits_str",
            "group_id": "ext_strip_digits",
            "topic": "string_ops",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "编写 16 位 DOS COM 程序（.model tiny / org 100h）：输入一行字符串，删去其中所有数字字符 `'0'..'9'` 并输出剩余字符串。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
    JMP START

INBUF  DB 81, 0, 81 DUP(0)
OUTBUF DB 82 DUP('$')
PROMPT DB 'Input string: $'
OUTMSG DB 0DH, 0AH, 'No digits: $'
CRLF   DB 0DH, 0AH, '$'

START:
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

    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    LEA DI, OUTBUF
    JCXZ TERM_O

FILT:
    LODSB
    CMP AL, '0'
    JB  KEEP_C
    CMP AL, '9'
    JBE SKIP_C
KEEP_C:
    STOSB
SKIP_C:
    LOOP FILT

TERM_O:
    MOV AL, '$'
    STOSB
    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    LEA DX, OUTBUF
    MOV AH, 09H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
    END START""",
            "explanation": (
                "1. 使用 `LODSB`/`STOSB` 流式过滤 `'0'..'9'`，输出保留非数字部分。"
            ),
        },
        {
            "id": "ext_17_irpc_table_macro",
            "group_id": "ext_irpc_strings",
            "topic": "macros",
            "source_refs": ["第七章2.ppt#节选16"],
            "instruction": (
                "根据课件《第七章2.ppt》`IRPC` 例题：使用 `IRPC K, 12345` 在数据段编译期生成 `'NO.1'..'NO.5'` 提示标签并逐行打印（16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    TABLE LABEL BYTE
    IRPC K, 12345
        DB 'NO.&K', 0DH, 0AH
    ENDM
    DB '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, TABLE
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. `IRPC K, 12345` 逐字符展开循环体，`&K` 将哑元替换为字符 `'1'..'5'`，末尾补 `'$'` 后一次打印 5 行。"
            ),
        },
        {
            "id": "ext_18_find_min_with_index",
            "group_id": "ext_min_index",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：在无符号字数组 `ARR`（8 项）中寻找最小值及其首次出现的 0-based 下标，并输出两者。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR   DW 64, 29, 83, 15, 42, 15, 90, 31
    LEN   EQU 8
    M_VAL DB 'Min value = $'
    M_IDX DB '  Index = $'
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

    MOV AX, ARR[0]          ; 当前最小值
    XOR BX, BX              ; 当前最小值下标
    MOV SI, 2
    MOV DX, 1               ; 当前元素下标
    MOV CX, LEN - 1
LP:
    CMP ARR[SI], AX
    JAE NXT                 ; 仅严格小于时更新，保证记录首次下标
    MOV AX, ARR[SI]
    MOV BX, DX
NXT:
    ADD SI, 2
    INC DX
    LOOP LP

    PUSH BX
    PUSH AX
    LEA DX, M_VAL
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16

    LEA DX, M_IDX
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
D1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ D1
D2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 使用 `JAE` 仅在严格小于当前最小值时更新，因此多个并列最小值（如两处 `15`）会保留首次出现下标 `3`。"
            ),
        },
        {
            "id": "ext_19_phone_list_all",
            "group_id": "ext_phone_dump_table",
            "topic": "exp2_4_phone_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.4"],
            "instruction": (
                "实验 2.4 扩展题：编写 8086 子程序 `PRINT_ALL`，将按 28 字节/项（20 字节人名 + 8 字节电话）存放的 `tel_tab` "
                "全部记录按表头 `name                  tel.` 对齐打印出来（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
NAME_LEN EQU 20
TEL_LEN  EQU 8
REC_LEN  EQU 28

DATA SEGMENT
    tel_tab  DB 'ALICE               ', '88001234'
             DB 'BOB                 ', '88005678'
             DB 'ZHANGSAN            ', '13900001'
    rec_cnt  DW 3
    hdr      DB 'name                  tel.', 0DH, 0AH
             DB '----------------------------', 0DH, 0AH, '$'
    row_buf  DB NAME_LEN DUP(' '), '  ', TEL_LEN DUP(' '), 0DH, 0AH, '$'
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

    CALL PRINT_ALL
    MOV AX, 4C00H
    INT 21H

PRINT_ALL PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI

    LEA DX, hdr
    MOV AH, 09H
    INT 21H

    MOV CX, rec_cnt
    JCXZ PA_EXIT
    LEA BX, tel_tab
PA_LP:
    PUSH CX
    MOV SI, BX
    LEA DI, row_buf
    MOV CX, NAME_LEN
    REP MOVSB
    ADD DI, 2
    MOV CX, TEL_LEN
    REP MOVSB

    LEA DX, row_buf
    MOV AH, 09H
    INT 21H

    ADD BX, REC_LEN
    POP CX
    LOOP PA_LP

PA_EXIT:
    POP DI
    POP SI
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_ALL ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 与实验 2.4 的 `tel_tab` 内存布局完全兼容，可作为 `PHONE.ASM` 的扩展功能一键打印全表核对排序结果。"
            ),
        },
        {
            "id": "ext_20_count_zero_bits_word",
            "group_id": "ext_leading_zeros",
            "topic": "bitwise_xlat",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：计算无符号 16 位字 `VAL = 0038H` 的前导零个数（CLZ，应为 10）并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    VAL  DW 0038H           ; 0000 0000 0011 1000B -> 前导零 10 个
    MSG  DB 'Leading zeros = $'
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

    MOV AX, VAL
    XOR BX, BX              ; 前导零计数
    MOV CX, 16
CLZ_LP:
    SHL AX, 1
    JC  CLZ_DONE
    INC BX
    LOOP CLZ_LP

CLZ_DONE:
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, BX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
D1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ D1
D2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 从最高位逐位 `SHL AX, 1`，在首个 `CF=1` 出现前累计 `BX`；若 `VAL=0` 则循环完 16 次返回 16。"
            ),
        },
        {
            "id": "ext_21_multi_byte_sub",
            "group_id": "ext_64bit_sub",
            "topic": "arithmetic_32bit",
            "source_refs": ["汇编1013.ppt#节选10"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：实现两个 64 位无符号整数 `A - B`（各 4 个字，低字在前），"
                "结果存入 `DIFF64` 并以 16 位十六进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    A      DW 0000H, 0000H, 0002H, 0005H
    B      DW 0001H, 0000H, 0001H, 0001H
    DIFF64 DW 4 DUP(0)
    CRLF   DB 'H', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    CLC
    XOR SI, SI
    MOV CX, 4
SUB_LP:
    MOV AX, A[SI]
    SBB AX, B[SI]
    MOV DIFF64[SI], AX
    INC SI                  ; 用两次 INC 保护 CF 借位!
    INC SI
    LOOP SUB_LP

    MOV SI, 6
    MOV CX, 4
OUT_LP:
    MOV BX, DIFF64[SI]
    CALL PRINT_HEX16
    SUB SI, 2
    LOOP OUT_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_HEX16 PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV CH, 4
PH: MOV CL, 4
    ROL BX, CL
    MOV AL, BL
    AND AL, 0FH
    ADD AL, '0'
    CMP AL, '9'
    JBE PO
    ADD AL, 7
PO: MOV DL, AL
    MOV AH, 02H
    INT 21H
    DEC CH
    JNZ PH
    POP DX
    POP CX
    POP AX
    RET
PRINT_HEX16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 与多精度加法同理，`SBB` 循环内必须使用 `INC SI` 两次推进指针以免破坏 `CF` 借位标志；示例结果 `00040000FFFFFFFFH`。"
            ),
        },
        {
            "id": "ext_22_string_prefix_check",
            "group_id": "ext_startswith",
            "topic": "string_ops",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.2"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入主串和前缀串，用 `REPE CMPSB` 判断主串是否以该前缀开头，"
                "输出 `YES` 或 `NO`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    STR_B  DB 81, 0, 81 DUP(0)
    PRE_B  DB 41, 0, 41 DUP(0)
    P_S    DB 'Main string: $'
    P_P    DB 0DH, 0AH, 'Prefix: $'
    M_YES  DB 0DH, 0AH, 'YES', 0DH, 0AH, '$'
    M_NO   DB 0DH, 0AH, 'NO', 0DH, 0AH, '$'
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

    LEA DX, P_S
    MOV AH, 09H
    INT 21H
    LEA DX, STR_B
    MOV AH, 0AH
    INT 21H

    LEA DX, P_P
    MOV AH, 09H
    INT 21H
    LEA DX, PRE_B
    MOV AH, 0AH
    INT 21H

    MOV AL, STR_B+1
    MOV BL, PRE_B+1
    CMP AL, BL
    JB  NOT_PRE
    XOR CX, CX
    MOV CL, BL
    JCXZ IS_PRE

    LEA SI, STR_B+2
    LEA DI, PRE_B+2
    REPE CMPSB
    JNE NOT_PRE

IS_PRE:
    LEA DX, M_YES
    JMP SHOW
NOT_PRE:
    LEA DX, M_NO
SHOW:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 先判定主串长度不小于前缀长度；空前缀直接判为 `YES`，非空前缀只需一次 `REPE CMPSB` 即可完成判定。"
            ),
        },
        {
            "id": "ext_23_simple_delay_ticks",
            "group_id": "ext_bios_tick_delay",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：利用 BIOS `INT 1AH` AH=00H（读取系统 18.2Hz 滴答计数 `CX:DX`）"
                "实现精准约 1 秒延时（18 ticks），每间隔 1 秒输出数字 `3`、`2`、`1`、`GO!`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    M_GO DB 'GO!', 0DH, 0AH, '$'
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

    MOV CL, '3'
CD_LP:
    MOV DL, CL
    MOV AH, 02H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV BX, 18              ; 约 1 秒 (18 / 18.2 s)
    CALL DELAY_TICKS

    DEC CL
    CMP CL, '1'
    JAE CD_LP

    LEA DX, M_GO
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

; 入口 BX = 等待滴答数 (约 55ms/tick)
DELAY_TICKS PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    PUSH SI
    MOV AH, 00H
    INT 1AH                 ; DX = 起始 tick 低字
    MOV SI, DX
DT_WAIT:
    MOV AH, 00H
    INT 1AH
    SUB DX, SI              ; 无符号差值自动处理低字回绕
    CMP DX, BX
    JB  DT_WAIT
    POP SI
    POP DX
    POP CX
    POP AX
    RET
DELAY_TICKS ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 使用 BIOS `INT 1AH` AH=00H 读取系统滴答计数（约 18.2 次/秒），主循环用 `CL` 维护倒计时字符 `'3'..'1'`，`DELAY_TICKS` 内部保护 `CX` 避免寄存器冲突。"
            ),
        },
        {
            "id": "ext_24_nested_macro_print_line",
            "group_id": "ext_macro_nested",
            "topic": "macros",
            "source_refs": ["汇编1208.ppt#节选8"],
            "instruction": (
                "根据课件《汇编1208.ppt》宏嵌套调用例题：定义 `PUTC CH` 输出单字符宏和 `PRINTLN STR` 宏"
                "（内部嵌套调用 `PUTC 0DH` 和 `PUTC 0AH`），演示宏嵌套输出三行信息（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
PUTC MACRO CH_VAL
    PUSH AX
    PUSH DX
    MOV DL, CH_VAL
    MOV AH, 02H
    INT 21H
    POP DX
    POP AX
ENDM

PRINTLN MACRO STR_SYM
    PUSH AX
    PUSH DX
    LEA DX, STR_SYM
    MOV AH, 09H
    INT 21H
    POP DX
    POP AX
    PUTC 0DH
    PUTC 0AH
ENDM

DATA SEGMENT
    L1 DB 'Line 1: 8086 MASM$'
    L2 DB 'Line 2: Nested Macro$'
    L3 DB 'Line 3: DOSBox 0.74$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    PRINTLN L1
    PRINTLN L2
    PRINTLN L3

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 宏嵌套遵循“先定义后调用”原则，先定义 `PUTC`，再在 `PRINTLN` 宏体内调用 `PUTC 0DH` 和 `PUTC 0AH`。"
            ),
        },
        {
            "id": "ext_25_stack_reverse_string",
            "group_id": "ext_stack_rev_str",
            "topic": "string_ops",
            "source_refs": ["汇编0929.pptx#幻灯片30"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串，利用堆栈“先进后出”特性逐字符压栈再出栈逆序输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Input text: $'
    OUTMSG DB 0DH, 0AH, 'Stack reversed: $'
    CRLF   DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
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

    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    JCXZ DONE_S

    LEA SI, INBUF+2
    MOV BX, CX              ; BX 保存字符总数
PUSH_LP:
    XOR AH, AH
    MOV AL, [SI]
    PUSH AX
    INC SI
    LOOP PUSH_LP

    MOV CX, BX
POP_LP:
    POP DX
    MOV AH, 02H
    INT 21H
    LOOP POP_LP

DONE_S:
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 注意 8086 栈操作必须以 16 位字为单位（`PUSH AX` / `POP DX`），不能 `PUSH AL`。"
            ),
        },
        {
            "id": "ext_26_scasb_count_char",
            "group_id": "ext_scasb_count",
            "topic": "string_ops",
            "source_refs": ["汇编1027.ppt#节选6"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串和目标字符，利用 `REPNE SCASB` 循环统计目标字符在串中出现的总次数并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    P_STR  DB 'String: $'
    P_CH   DB 0DH, 0AH, 'Target char: $'
    M_RES  DB 0DH, 0AH, 'Count = $'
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

    LEA DX, P_STR
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H

    LEA DX, P_CH
    MOV AH, 09H
    INT 21H
    MOV AH, 01H
    INT 21H                 ; AL = 目标字符

    XOR CX, CX
    MOV CL, INBUF+1
    LEA DI, INBUF+2
    XOR BX, BX              ; 计数
SCAN_ALL:
    JCXZ SHOW_CNT
    REPNE SCASB
    JNE SHOW_CNT
    INC BX
    JMP SCAN_ALL

SHOW_CNT:
    LEA DX, M_RES
    MOV AH, 09H
    INT 21H
    MOV AX, BX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
D1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ D1
D2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 每次 `REPNE SCASB` 命中后 `DI` 已自动指向下一个待扫位置、`CX` 为剩余长度，递增 `BX` 后直接回到 `SCAN_ALL` 继续扫描直至 `CX=0` 或未命中。"
            ),
        },
        {
            "id": "ext_27_abs_signed_array",
            "group_id": "ext_array_abs",
            "topic": "loops_arrays",
            "source_refs": ["汇编1027.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将带符号字数组 `ARR = -12, 34, -56, 0, -1, 78` 中每个元素取绝对值并原地写回，然后输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR  DW -12, 34, -56, 0, -1, 78
    LEN  EQU 6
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

    XOR SI, SI
    MOV CX, LEN
ABS_LP:
    MOV AX, ARR[SI]
    TEST AX, AX
    JNS SKIP_NEG
    NEG AX
    MOV ARR[SI], AX
SKIP_NEG:
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP ABS_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
D1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ D1
D2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 用 `TEST AX, AX / JNS` 检测符号位，负数执行 `NEG AX` 写回，输出 `12 34 56 0 1 78`。"
            ),
        },
        {
            "id": "ext_28_nonblocking_key_poll",
            "group_id": "ext_int21_0bh",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：演示查询方式 I/O，使用 DOS `INT 21H` 0BH（检查键盘缓冲区状态）循环打印进度点 `.`，"
                "一旦检测到有按键按下则用 `08H` 读走按键并退出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    M_START DB 'Running (press any key to stop)...', 0DH, 0AH, '$'
    M_STOP  DB 0DH, 0AH, 'Key detected, stopped.', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, M_START
    MOV AH, 09H
    INT 21H

POLL_LP:
    MOV AH, 0BH             ; 检查是否有按键: AL=FFH 有键, AL=00H 无键
    INT 21H
    TEST AL, AL
    JNZ GOT_KEY

    MOV DL, '.'
    MOV AH, 02H
    INT 21H

    ; 简单延时约 3 个滴答
    MOV AH, 00H
    INT 1AH
    MOV SI, DX
DLY_W:
    MOV AH, 00H
    INT 1AH
    SUB DX, SI
    CMP DX, 3
    JB  DLY_W
    JMP POLL_LP

GOT_KEY:
    MOV AH, 08H             ; 清空缓冲区中的按键
    INT 21H
    LEA DX, M_STOP
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. `INT 21H` 0BH 属于非阻塞查询调用（返回 `AL=0FFH` 表示键盘缓冲区有字符可读），避免程序死等在 `01H`/`08H`。"
            ),
        },
        {
            "id": "ext_29_model_small_bsearch",
            "group_id": "ext_small_bsearch_byte",
            "topic": "sorting_searching",
            "source_refs": ["汇编1117.ppt", "第五章2.ppt"],
            "instruction": (
                "使用简化段定义（`.MODEL SMALL` / `.DATA` / `.CODE`）编写 8086 程序：在已排序的 10 字节无符号数组 `ARR` 中"
                "折半查找目标字节 `TARGET = 42`，输出其 0-based 下标或 `Not found.`。"
            ),
            "reference_code": """.8086
.MODEL SMALL
.STACK 100H

.DATA
    ARR    DB 4, 9, 15, 21, 33, 42, 58, 67, 79, 95
    LEN    EQU 10
    TARGET DB 42
    M_OK   DB 'Found at index: $'
    M_NO   DB 'Not found.', 0DH, 0AH, '$'
    CRLF   DB 0DH, 0AH, '$'

.CODE
START:
    MOV AX, @DATA
    MOV DS, AX

    XOR BX, BX              ; low = 0
    MOV DX, LEN - 1         ; high = 9
    MOV AL, TARGET

BS_LP:
    CMP BX, DX
    JG  BS_FAIL
    MOV SI, BX
    ADD SI, DX
    SHR SI, 1               ; mid
    CMP AL, ARR[SI]
    JE  BS_HIT
    JB  BS_LEFT
    MOV BX, SI
    INC BX
    JMP BS_LP
BS_LEFT:
    MOV DX, SI
    DEC DX
    JMP BS_LP

BS_HIT:
    LEA DX, M_OK
    MOV AH, 09H
    INT 21H
    MOV DX, SI
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    JMP DONE

BS_FAIL:
    LEA DX, M_NO
    MOV AH, 09H
    INT 21H

DONE:
    MOV AX, 4C00H
    INT 21H
    END START""",
            "explanation": (
                "1. 简化段定义需用 `MOV AX, @DATA / MOV DS, AX` 初始化数据段；`42` 位于 0-based 下标 `5`。"
            ),
        },
        {
            "id": "ext_30_sort_fixed_strings",
            "group_id": "ext_sort_5_words",
            "topic": "exp2_4_phone_table",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.4"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将预置的 5 个 8 字节定长英文单词表 `WORDS` 按字典序升序冒泡排序并逐行输出。"
            ),
            "reference_code": """.8086
WLEN EQU 8
WCNT EQU 5

DATA SEGMENT
    WORDS DB 'PEAR    '
          DB 'APPLE   '
          DB 'MANGO   '
          DB 'BANANA  '
          DB 'CHERRY  '
    TMP   DB WLEN DUP(' ')
    LINE  DB WLEN DUP(' '), 0DH, 0AH, '$'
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

    MOV BX, WCNT - 1
OUT_S:
    MOV CX, BX
    LEA SI, WORDS
IN_S:
    MOV DI, SI
    ADD DI, WLEN
    PUSH CX
    PUSH SI
    PUSH DI
    MOV CX, WLEN
    REPE CMPSB
    POP DI
    POP SI
    POP CX
    JBE NO_SW

    PUSH CX
    PUSH SI
    PUSH DI
    LEA DI, TMP
    MOV CX, WLEN
    REP MOVSB
    MOV BP, SP
    MOV SI, [BP]
    MOV DI, [BP+2]
    MOV CX, WLEN
    REP MOVSB
    LEA SI, TMP
    MOV DI, [BP]
    MOV CX, WLEN
    REP MOVSB
    POP DI
    POP SI
    POP CX
NO_SW:
    ADD SI, WLEN
    LOOP IN_S
    DEC BX
    JNZ OUT_S

    LEA SI, WORDS
    MOV CX, WCNT
PR_LP:
    PUSH CX
    LEA DI, LINE
    MOV CX, WLEN
    REP MOVSB
    LEA DX, LINE
    MOV AH, 09H
    INT 21H
    POP CX
    LOOP PR_LP

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 复用实验 2.4 的定长串记录冒泡排序骨架，使用 `REPE CMPSB` 比较和 3 次 `REP MOVSB` 完成交换，依次输出 `APPLE / BANANA / CHERRY / MANGO / PEAR`。"
            ),
        },
        {
            "id": "ext_31_sub_is_prime_list",
            "group_id": "ext_list_primes_50",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：封装子程序 `IS_PRIME`（入口 `BX=N`，出口 `CF=0` 为素数、`CF=1` 非素数），"
                "在主程序中输出 2~50 之间的所有素数。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MSG  DB 'Primes (2..50): $'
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

    LEA DX, MSG
    MOV AH, 09H
    INT 21H

    MOV BX, 2
PR_LP:
    CALL IS_PRIME
    JC  NEXT_N
    MOV AX, BX
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
NEXT_N:
    INC BX
    CMP BX, 50
    JBE PR_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

; 入口 BX=N, 出口 CF=0 素数, CF=1 合数
IS_PRIME PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    CMP BX, 2
    JB  IP_NO
    JE  IP_YES
    TEST BX, 1
    JZ  IP_NO
    MOV CX, 3
IP_LP:
    MOV AX, CX
    MUL CX
    CMP AX, BX
    JA  IP_YES
    MOV AX, BX
    XOR DX, DX
    DIV CX
    TEST DX, DX
    JZ  IP_NO
    ADD CX, 2
    JMP IP_LP
IP_YES:
    CLC
    JMP IP_RET
IP_NO:
    STC
IP_RET:
    POP DX
    POP CX
    POP AX
    RET
IS_PRIME ENDP

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
D1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ D1
D2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 利用进位标志 `CF` 作为布尔返回值是 8086 汇编子程序的惯用法（`CLC` 表示真、`STC` 表示假）。"
            ),
        },
        {
            "id": "ext_32_count_words_and_lines",
            "group_id": "ext_count_tokens_com",
            "topic": "exp2_3_char_count",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "用 16 位 DOS COM 格式（.model tiny / org 100h）统计一段多行预置文本 `TEXT`（以 `0` 结尾）中的"
                "行数（`0AH` 换行数）与可见字符数，并打印输出。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
    JMP START

TEXT   DB '8086 Assembly', 0DH, 0AH
       DB 'MASM & DOSBox', 0DH, 0AH
       DB 'Lab Practice!', 0DH, 0AH, 0
M_LN   DB 'Lines = $'
M_CH   DB '  Visible chars = $'
CRLF   DB 0DH, 0AH, '$'

START:
    PUSH CS
    POP DS

    LEA SI, TEXT
    XOR BX, BX              ; 行数
    XOR CX, CX              ; 可见字符数 (21H..7EH)
SCAN:
    MOV AL, [SI]
    TEST AL, AL
    JZ  SHOW
    INC SI
    CMP AL, 0AH
    JNE CHK_VIS
    INC BX
    JMP SCAN
CHK_VIS:
    CMP AL, 21H
    JB  SCAN
    CMP AL, 7EH
    JA  SCAN
    INC CX
    JMP SCAN

SHOW:
    PUSH CX
    LEA DX, M_LN
    MOV AH, 09H
    INT 21H
    MOV AX, BX
    CALL PRINT_U16

    LEA DX, M_CH
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
D1: XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ D1
D2: POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP D2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U16 ENDP
    END START""",
            "explanation": (
                "1. 遍历以 `0` 结尾的多行缓冲区，统计 `0AH` 为行数、统计 `21H..7EH`（不含空格与控制字符）为可见字符数。"
            ),
        },
        {
            "id": "ext_33_bcd_sub_unpacked_aas",
            "group_id": "ext_bcd_aas",
            "topic": "arithmetic_bcd",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：演示非压缩 BCD 减法调整指令 `AAS`，计算两位数十进制减法 `52 - 19 = 33` 并打印结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MSG  DB '52 - 19 = $'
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

    ; 被减数 52 -> AH=5, AL=2; 减数 19 -> BH=1, BL=9
    MOV AX, 0502H
    MOV BX, 0109H

    SUB AL, BL              ; 2 - 9 = -7 (F9H)
    AAS                     ; 借位: AL=3, AH=AH-1=4, CF=1
    SUB AH, BH              ; 4 - 1 = 3
    OR  AX, 3030H           ; 转为 ASCII '3', '3'
    MOV BX, AX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV DL, BH
    MOV AH, 02H
    INT 21H
    MOV DL, BL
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
                "1. `AAS` 调整个位减法 `AL` 时若产生借位会自动执行 `AH = AH - 1` 并置 `CF=1`，因此十位直接 `SUB AH, BH`（不用 `SBB`）即可得正确结果 `33`。"
            ),
        },
        {
            "id": "ext_34_macro_ifidn_copy",
            "group_id": "ext_macro_ifidn",
            "topic": "macros",
            "source_refs": ["第七章2.ppt#节选20-23"],
            "instruction": (
                "根据课件《第七章2.ppt》`MOVIF` 条件汇编宏：定义宏 `COPY_BLK MODE`（使用 `IFIDN` 判断实参为 `B` 时展开 `REP MOVSB`，"
                "为 `W` 时展开 `REP MOVSW`），演示拷贝字符串缓冲区并打印（16 位 EXE）。"
            ),
            "reference_code": """.8086
COPY_BLK MACRO TAG
    IFIDNI <TAG>, <B>
        REP MOVSB
    ELSE
        IFIDNI <TAG>, <W>
            REP MOVSW
        ELSE
            REP MOVSB
        ENDIF
    ENDIF
ENDM

DATA SEGMENT
    SRC  DB 'MASM-MACRO-TEST!'
    DST  DB 16 DUP(' '), 0DH, 0AH, '$'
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

    LEA SI, SRC
    LEA DI, DST
    MOV CX, 8               ; 8 个字 = 16 字节
    COPY_BLK W

    LEA DX, DST
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 使用大小写不敏感条件汇编伪指令 `IFIDNI`，调用 `COPY_BLK W` 时展开为 `REP MOVSW` 拷贝 8 个字（16 字节）。"
            ),
        },
        {
            "id": "ext_35_find_mode_byte_array",
            "group_id": "ext_array_mode",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：找出取值在 0~9 之间的字节数组 `ARR`（12 个元素）中出现次数最多的众数及其频次并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR   DB 3, 7, 2, 7, 5, 3, 7, 1, 7, 2, 3, 9
    LEN   EQU 12
    CNT   DB 10 DUP(0)
    M_MOD DB 'Mode = $'
    M_FRQ DB '  Freq = $'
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

    LEA SI, ARR
    MOV CX, LEN
B_LP:
    XOR BH, BH
    MOV BL, [SI]
    INC CNT[BX]
    INC SI
    LOOP B_LP

    XOR BX, BX              ; 当前索引 0..9
    XOR DL, DL              ; 最大频次
    XOR DH, DH              ; 众数
    MOV CX, 10
MAX_LP:
    MOV AL, CNT[BX]
    CMP AL, DL
    JBE NXT_M
    MOV DL, AL
    MOV DH, BL
NXT_M:
    INC BX
    LOOP MAX_LP

    PUSH DX
    LEA DX, M_MOD
    MOV AH, 09H
    INT 21H
    POP DX
    PUSH DX
    MOV DL, DH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H

    LEA DX, M_FRQ
    MOV AH, 09H
    INT 21H
    POP DX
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
                "1. 先桶计数到 10 字节数组 `CNT`，再扫描找出频次最高的值（众数 `7`，频次 `4`）。"
            ),
        },
        {
            "id": "ext_36_debug_flag_inspect",
            "group_id": "ext_debug_flags",
            "topic": "debug_dosbox",
            "source_refs": ["debug常用命令简介.txt", "汇编0919.pptx#幻灯片17"],
            "instruction": (
                "编写 16 位 DOS COM 程序（.model tiny / org 100h）演示课件《汇编0919.pptx》第 17 页的标志位实验："
                "先执行 `MOV AX, 0FFFFH / MOV BX, 1 / ADD AX, BX`（观察 `CF=1, ZF=1, OF=0`），"
                "再执行 `MOV AX, 7FFFH / ADD AX, 1`（观察 `OF=1, SF=1, CF=0`），并说明如何用 DEBUG 单步查看标志位。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
START:
    ; 试验 1: 无符号进位且结果为零 -> AX=0000H, CF=1(CY), ZF=1(ZR), OF=0(NV)
    MOV AX, 0FFFFH
    MOV BX, 1
    ADD AX, BX
    NOP

    ; 试验 2: 有符号正溢出 -> AX=8000H, OF=1(OV), SF=1(NG), CF=0(NC)
    MOV AX, 7FFFH
    ADD AX, 1
    NOP

    MOV AX, 4C00H
    INT 21H
    END START""",
            "explanation": (
                "1. 汇编：`JWASM -bin -Fo=FLAGS.COM FLAGS.ASM`。\n"
                "2. DOSBox + DEBUG 观察方法：`DEBUG FLAGS.COM`，反复执行 `t` 单步运行，观察最右侧标志缩写：\n"
                "   - 第 1 次 `ADD AX, BX` 后变为 `CY`（CF=1）、`ZR`（ZF=1）、`NV`（OF=0）；\n"
                "   - 第 2 次 `ADD AX, 1` 后变为 `OV`（OF=1）、`NG`（SF=1）、`NC`（CF=0）。\n"
                "   - 最后输入 `q` 退出。"
            ),
        },
    ]

