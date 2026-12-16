# scripts/dataset_parts/part3_subroutines_macros_io_debug.py
"""
第六章（子程序、多种传参、递归）、第七章（宏汇编、LOCAL、REPT/IRP/IRPC、条件汇编）、
第八章（I/O、DOS/BIOS 中断、定时器中断向量、扬声器发声）、字符串综合与 DEBUG 调试题。
"""


def get_samples():
    return [
        # ==================== 第六章：子程序参数传递与递归 ====================
        {
            "id": "ch6_ex64_param_table",
            "group_id": "ch6_sum_addr_table",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt#节选6"],
            "instruction": (
                "根据课件《汇编1124.ppt》例 6.4（通过地址表传送参数地址）：编写 8086 汇编程序（16 位 EXE），"
                "主程序把数组 `ARY`、长度 `COUNT`、结果 `SUM` 的偏移地址依次填入地址表 `TABLE`，"
                "令 `BX = OFFSET TABLE` 后调用子程序 `PROADD` 求和，最后用十六进制输出 `SUM`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARY   DW 10H, 20H, 30H, 40H, 50H, 60H, 70H, 80H, 90H, 100H
    COUNT DW 10
    SUM   DW 0
    TABLE DW 3 DUP(?)
    MSG   DB 'SUM (hex) = $'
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

    MOV TABLE,   OFFSET ARY
    MOV TABLE+2, OFFSET COUNT
    MOV TABLE+4, OFFSET SUM
    MOV BX, OFFSET TABLE
    CALL PROADD

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV BX, SUM
    CALL PRINT_HEX16
    MOV DL, 'H'
    MOV AH, 02H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

PROADD PROC NEAR
    PUSH AX
    PUSH CX
    PUSH SI
    PUSH DI

    MOV SI, [BX]            ; SI -> ARY
    MOV DI, [BX+2]
    MOV CX, [DI]            ; CX = COUNT
    MOV DI, [BX+4]          ; DI -> SUM
    XOR AX, AX
PA_LP:
    ADD AX, [SI]
    ADD SI, 2
    LOOP PA_LP
    MOV [DI], AX

    POP DI
    POP SI
    POP CX
    POP AX
    RET
PROADD ENDP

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
                "1. 地址表传参将多个变量的地址打包进连续内存 `TABLE`，仅用 `BX` 一个寄存器即可传入所有参数，方便同一子程序复用给多个数组。\n"
                "2. 示例和为 `10H+20H+...+100H = 0370H`。"
            ),
        },
        {
            "id": "ch6_ex64_param_stack",
            "group_id": "ch6_sum_stack_frame",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt#节选10-13"],
            "instruction": (
                "根据课件《汇编1124.ppt》例 6.4（通过堆栈传送参数地址）：主程序依次压入 `OFFSET ARY`、"
                "`OFFSET COUNT`、`OFFSET SUM` 后调用子程序 `PROADD`；子程序建立 `BP` 栈帧取出参数求和，并用 `RET 6` 平衡堆栈（16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARY   DW 10, 20, 30, 40, 50, 60, 70, 80, 90, 100
    COUNT DW 10
    SUM   DW 0
    MSG   DB 'Stack-frame SUM = $'
    CRLF  DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 100 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV BX, OFFSET ARY
    PUSH BX
    MOV BX, OFFSET COUNT
    PUSH BX
    MOV BX, OFFSET SUM
    PUSH BX
    CALL PROADD

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, SUM
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

; 近调用栈布局 (PUSH BP; MOV BP, SP 后):
; [BP+0] = 旧 BP
; [BP+2] = 返回地址 IP
; [BP+4] = OFFSET SUM
; [BP+6] = OFFSET COUNT
; [BP+8] = OFFSET ARY
PROADD PROC NEAR
    PUSH BP
    MOV BP, SP
    PUSH AX
    PUSH CX
    PUSH SI
    PUSH DI

    MOV SI, [BP+8]
    MOV DI, [BP+6]
    MOV CX, [DI]
    MOV DI, [BP+4]
    XOR AX, AX
SUM_LP:
    ADD AX, [SI]
    ADD SI, 2
    LOOP SUM_LP
    MOV [DI], AX

    POP DI
    POP SI
    POP CX
    POP AX
    POP BP
    RET 6                   ; 弹出返回地址后自动释放 3 个字参数 (6 字节)
PROADD ENDP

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
                "1. 注意 8086 不允许 `PUSH OFFSET ARY`（立即数入栈），需先 `MOV BX, OFFSET ...` 再 `PUSH BX`。\n"
                "2. 近调用（`PROC NEAR`）压入 2 字节返回地址，因此参数从 `[BP+4]` 开始（若为跨段远调用 `PROC FAR` 则压入 4 字节 CS:IP，参数从 `[BP+6]` 开始）。\n"
                "3. 子程序末尾 `RET 6` 由被调者清栈，示例输出 `550`。"
            ),
        },
        {
            "id": "ch6_recursive_reverse_str",
            "group_id": "ch6_rec_reverse",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt#节选13-14"],
            "instruction": (
                "根据课件《汇编1124.ppt》递归子程序例题：编写递归子程序 `REVERS`，"
                "将由 `'$'` 结尾的字符串（如 `'8086 ASSEMBLY$'`）反序输出到屏幕（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    STR1 DB '8086 ASSEMBLY$'
    MSG  DB 'Reversed: $'
    CRLF DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H

    LEA BX, STR1
    PUSH BX
    CALL REVERS
    ADD SP, 2

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

REVERS PROC NEAR
    PUSH BP
    MOV BP, SP
    PUSH AX
    PUSH BX
    PUSH DX

    MOV BX, [BP+4]          ; 当前字符指针
    MOV AL, [BX]
    CMP AL, '$'
    JE  REV_RET

    PUSH BX
    INC BX
    PUSH BX
    CALL REVERS
    ADD SP, 2
    POP BX

    MOV DL, [BX]
    MOV AH, 02H
    INT 21H

REV_RET:
    POP DX
    POP BX
    POP AX
    POP BP
    RET
REVERS ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 每次递归先检查 `[BX] == '$'` 作为终止条件；否则将 `BX+1` 压栈递归，回溯时再输出 `[BX]`，自然实现逆序输出。\n"
                "2. 输出为 `YLBMESSA 6808`。"
            ),
        },
        {
            "id": "ch6_recursive_factorial",
            "group_id": "ch6_rec_fact",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：用递归子程序 `FACT` 计算 `N!`，通过堆栈传递参数 `N`（如 `N=6`），"
                "返回值放在 `AX` 中并十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    N_VAL DW 6
    MSG   DB '6! = $'
    CRLF  DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV AX, N_VAL
    PUSH AX
    CALL FACT               ; 返回值在 AX

    PUSH AX
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

FACT PROC NEAR
    PUSH BP
    MOV BP, SP
    PUSH BX
    PUSH DX

    MOV BX, [BP+4]
    CMP BX, 1
    JA  FACT_REC
    MOV AX, 1
    JMP FACT_END

FACT_REC:
    MOV AX, BX
    DEC AX
    PUSH AX
    CALL FACT               ; AX = (n-1)!
    MUL BX                  ; AX = n * (n-1)!

FACT_END:
    POP DX
    POP BX
    POP BP
    RET 2
FACT ENDP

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
                "1. `FACT` 通过 `BP` 栈帧读取参数 `n`，`n <= 1` 返回 1，否则递归求 `FACT(n-1)` 后与 `BX(n)` 相乘，并用 `RET 2` 自动释放栈参。\n"
                "2. 输出 `6! = 720`。"
            ),
        },
        {
            "id": "ch6_recursive_sum",
            "group_id": "ch6_rec_sum",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：用递归子程序 `REC_SUM` 计算 `1 + 2 + ... + N`（入口寄存器 `BX = N`，出口 `AX = 结果`），"
                "测试 `N = 20` 并十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MSG  DB 'Sum(1..20) = $'
    CRLF DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV BX, 20
    CALL REC_SUM

    PUSH AX
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

REC_SUM PROC NEAR
    CMP BX, 0
    JNE RS_GO
    XOR AX, AX
    RET
RS_GO:
    PUSH BX
    DEC BX
    CALL REC_SUM
    POP BX
    ADD AX, BX
    RET
REC_SUM ENDP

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
                "1. 每层递归保存当前 `BX`，递归计算 `REC_SUM(BX-1)` 后恢复 `BX` 并执行 `ADD AX, BX`，输出 `210`。"
            ),
        },
        {
            "id": "ch6_far_proc_two_codeseg",
            "group_id": "ch6_far_call",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt#节选2"],
            "instruction": (
                "根据课件《汇编1124.ppt》例 6.2：主程序位于 `CODE1` 段，求平方子程序 `SQR_FAR` 位于另一个代码段 `CODE2` 中"
                "（`PROC FAR`），演示跨段远调用 `CALL FAR PTR SQR_FAR` 并输出结果（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    VAL  DW 12
    RES  DW 0
    MSG  DB '12^2 = $'
    CRLF DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE2 SEGMENT
    ASSUME CS:CODE2
SQR_FAR PROC FAR
    PUSH DX
    MUL AX                  ; AX = AX * AX
    POP DX
    RET                     ; FAR 过程自动编译为 RETF
SQR_FAR ENDP
CODE2 ENDS

CODE1 SEGMENT
    ASSUME CS:CODE1, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV AX, VAL
    CALL FAR PTR SQR_FAR
    MOV RES, AX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, RES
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
CODE1 ENDS
    END START""",
            "explanation": (
                "1. 跨代码段调用须将子程序声明为 `PROC FAR`，汇编器会自动将过程内 `RET` 翻译为段间返回 `RETF`（弹出 `IP` 和 `CS`）。\n"
                "2. 输出 `12^2 = 144`。"
            ),
        },

        # ==================== 第七章：宏汇编、LOCAL、重复与条件汇编 ====================
        {
            "id": "ch7_macro_abs_local",
            "group_id": "ch7_macro_absol",
            "topic": "macros",
            "source_refs": ["第七章2.ppt#节选3", "汇编1208.ppt#节选8"],
            "instruction": (
                "根据课件《第七章2.ppt》宏汇编例题：定义带 `LOCAL` 标号的求绝对值宏 `ABSOL OPER`、"
                "字符串显示宏 `PRINT_S MSG` 与乘法宏 `MULTIPLY OPR1, OPR2, RES`，在主程序中多次调用 `ABSOL` 并输出结果（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
ABSOL MACRO OPER
    LOCAL NEXT
    CMP OPER, 0
    JGE NEXT
    NEG OPER
NEXT:
ENDM

MULTIPLY MACRO OPR1, OPR2, RES
    PUSH DX
    PUSH AX
    MOV AX, OPR1
    IMUL OPR2
    MOV RES, AX
    POP AX
    POP DX
ENDM

PRINT_S MACRO MSG
    PUSH AX
    PUSH DX
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    POP DX
    POP AX
ENDM

DATA SEGMENT
    V1   DW -35
    V2   DW -12
    PROD DW 0
    M1   DB '|V1| = $'
    M2   DB '  |V2| = $'
    M3   DB '  |V1|*|V2| = $'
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

    ABSOL V1                ; 第一次展开 -> 唯一标号 ??0000
    MOV BX, V2
    ABSOL BX                ; 第二次展开 -> 唯一标号 ??0001
    MOV V2, BX
    MULTIPLY V1, V2, PROD

    PRINT_S M1
    MOV AX, V1
    CALL PRINT_U16
    PRINT_S M2
    MOV AX, V2
    CALL PRINT_U16
    PRINT_S M3
    MOV AX, PROD
    CALL PRINT_U16
    PRINT_S CRLF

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
                "1. 宏体内部含标号且被调用超过一次时，第一行必须写 `LOCAL 标号名`，否则汇编器报标号重定义错误。\n"
                "2. 输出 `|V1| = 35  |V2| = 12  |V1|*|V2| = 420`。"
            ),
        },
        {
            "id": "ch7_rept_irp_irpc",
            "group_id": "ch7_repeat_macros",
            "topic": "macros",
            "source_refs": ["第七章2.ppt#节选13-16"],
            "instruction": (
                "根据课件《第七章2.ppt》重复汇编例题：使用 `REPT` 在数据段编译期生成 `'A'..'Z'` 字符表，"
                "使用 `IRP` 在子程序入口/出口批量压栈和出栈 `AX, BX, CX, DX`，并打印该字母表（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
SAVE_REGS MACRO
    IRP REG, <AX, BX, CX, DX>
        PUSH REG
    ENDM
ENDM

REST_REGS MACRO
    IRP REG, <DX, CX, BX, AX>
        POP REG
    ENDM
ENDM

DATA SEGMENT
    CHAR = 'A'
    AZ_TAB LABEL BYTE
    REPT 26
        DB CHAR
        CHAR = CHAR + 1
    ENDM
    DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    CALL SHOW_AZ
    MOV AX, 4C00H
    INT 21H

SHOW_AZ PROC NEAR
    SAVE_REGS
    LEA DX, AZ_TAB
    MOV AH, 09H
    INT 21H
    REST_REGS
    RET
SHOW_AZ ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. `=` 伪操作允许汇编期重新赋值，`REPT 26` 自动生成 26 个连续 `DB` 字节；注意 `REST_REGS` 的 `IRP` 寄存器顺序须与 `SAVE_REGS` 相反。\n"
                "2. 加上 `JWASM -Fl` 生成 `.LST` 列表文件即可查看所有宏展开行。"
            ),
        },
        {
            "id": "ch7_cond_macro_disp_max",
            "group_id": "ch7_cond_asm",
            "topic": "macros",
            "source_refs": ["第七章2.ppt#节选18-23"],
            "instruction": (
                "根据课件《第七章2.ppt》条件汇编例题：定义 `DISP CHAR` 宏（若实参为空则通过 `IFB` 输出空格，否则输出该字符）"
                "和 `MAX3 A, B, C` 宏（含 `LOCAL` 标号，返回三者带符号最大值于 `AX`），编写完整可运行程序演示。"
            ),
            "reference_code": """.8086
DISP MACRO CH_ARG
    PUSH AX
    PUSH DX
    IFB <CH_ARG>
        MOV DL, ' '
    ELSE
        MOV DL, CH_ARG
    ENDIF
    MOV AH, 02H
    INT 21H
    POP DX
    POP AX
ENDM

MAX3 MACRO A, B, C
    LOCAL L1, L2
    MOV AX, A
    CMP B, AX
    JLE L1
    MOV AX, B
L1:
    CMP C, AX
    JLE L2
    MOV AX, C
L2:
ENDM

DATA SEGMENT
    P    DW 17
    Q    DW 53
    R    DW 29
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

    DISP 'M'
    DISP 'A'
    DISP 'X'
    DISP                ; 空参数 -> IFB 触发输出空格
    DISP '='
    DISP

    MAX3 P, Q, R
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
                "1. `IFB <CH_ARG>` 在汇编阶段检查实参是否为空，为空生成 `MOV DL, ' '`，否则生成 `MOV DL, CH_ARG`。\n"
                "2. 输出 `MAX = 53`。"
            ),
        },

        # ==================== 第八章：I/O、中断向量、DOS/BIOS 调用 ====================
        {
            "id": "ch8_speaker_sound",
            "group_id": "ch8_port61_sound",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt#节选4", "汇编0929.pptx#幻灯片39"],
            "instruction": (
                "根据课件《第八章2.ppt》/《汇编0929.pptx》例 8.1：通过端口 `61H` 控制 PC 扬声器发出短促提示音，"
                "同时在屏幕打印 `Beep done!`（标准 16 位 EXE，可在 DOSBox 0.74 中运行）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MSG DB 'Beep done!', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    CALL SOUND
    LEA DX, MSG
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

SOUND PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV DX, 120
    IN  AL, 61H
    PUSH AX                 ; 保存原端口 61H 状态
    AND AL, 11111100B
SND_LP:
    XOR AL, 00000010B       ; 翻转 bit1 驱动扬声器振膜
    OUT 61H, AL
    MOV CX, 0400H
WAIT1:
    LOOP WAIT1
    DEC DX
    JNZ SND_LP
    POP AX
    OUT 61H, AL             ; 恢复端口 61H 关闭蜂鸣
    POP DX
    POP CX
    POP AX
    RET
SOUND ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 端口 `61H` 为系统控制端口 B，低两位控制扬声器与定时器 2 门控；翻转 bit1 并插入延时循环即可输出方波声音。\n"
                "2. 发声结束后恢复原 `61H` 值避免持续长鸣。"
            ),
        },
        {
            "id": "ch8_int1ch_timer_bell",
            "group_id": "ch8_int_vector_1ch",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt#节选17-19"],
            "instruction": (
                "根据课件《第八章2.ppt》中断向量存取例题：使用 DOS `INT 21H` 35H/25H 功能保存并接管 `1CH` 号时钟滴答中断"
                "（约每秒 18.2 次），每累计 18 次滴答（约 1 秒）设置标志由主程序打印一个 `Tick!`，打印 3 次后恢复原 `1CH` 中断向量并安全退出（16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    OLD_IP   DW 0
    OLD_CS   DW 0
    TICK_CNT DW 18
    TICK_FLG DB 0
    MSG_T    DB 'Tick!', 0DH, 0AH, '$'
    MSG_END  DB 'INT 1CH restored, exit.', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    ; 1. 取原 INT 1CH 向量 (AH=35H, AL=1CH -> ES:BX)
    MOV AX, 351CH
    INT 21H
    MOV OLD_IP, BX
    MOV OLD_CS, ES

    ; 2. 安装自定义中断处理程序 (AH=25H, DS:DX = 新入口)
    PUSH DS
    MOV AX, SEG NEW_1CH
    MOV DS, AX
    LEA DX, NEW_1CH
    MOV AX, 251CH
    INT 21H
    POP DS

    ; 3. 主循环等待 3 次秒脉冲（不在 ISR 中直接调非重入 DOS INT 21H）
    MOV CX, 3
WAIT_TICKS:
    CMP TICK_FLG, 0
    JE  WAIT_TICKS
    MOV TICK_FLG, 0
    LEA DX, MSG_T
    MOV AH, 09H
    INT 21H
    LOOP WAIT_TICKS

    ; 4. 恢复原 INT 1CH 中断向量
    PUSH DS
    MOV DX, OLD_IP
    MOV AX, OLD_CS
    MOV DS, AX
    MOV AX, 251CH
    INT 21H
    POP DS

    LEA DX, MSG_END
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

NEW_1CH PROC FAR
    PUSH AX
    PUSH DS
    MOV AX, DATA
    MOV DS, AX
    DEC TICK_CNT
    JNZ ISR_DONE
    MOV TICK_CNT, 18
    MOV TICK_FLG, 1
ISR_DONE:
    POP DS
    POP AX
    IRET
NEW_1CH ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 遵循 DOS 安全中断编程规范：在 `INT 1CH` 回调中只重设 `DS`、更新计数器并置位标志 `TICK_FLG`，由主循环调用 `INT 21H` 输出，彻底避免 DOS 重入死机。\n"
                "2. 程序退出前必须用保存的 `OLD_CS:OLD_IP` 恢复 `INT 1CH`，否则退出后时钟中断会跳入已释放内存崩溃。"
            ),
        },
        {
            "id": "ch8_dos_time_date",
            "group_id": "ch8_dos_datetime",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：调用 DOS `INT 21H` 2AH（取日期）和 2CH（取时间）功能，"
                "按 `YYYY-MM-DD HH:MM:SS` 格式输出当前 DOSBox 系统日期与时间。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MSG  DB 'Current Date/Time: $'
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

    ; 取系统日期: CX=年, DH=月, DL=日
    MOV AH, 2AH
    INT 21H
    PUSH DX
    MOV AX, CX
    CALL PRINT_U16
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    POP DX
    PUSH DX
    MOV AL, DH
    CALL PRINT_2D
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    POP DX
    MOV AL, DL
    CALL PRINT_2D

    MOV DL, ' '
    MOV AH, 02H
    INT 21H

    ; 取系统时间: CH=时, CL=分, DH=秒
    MOV AH, 2CH
    INT 21H
    PUSH DX
    PUSH CX
    MOV AL, CH
    CALL PRINT_2D
    MOV DL, ':'
    MOV AH, 02H
    INT 21H
    POP CX
    MOV AL, CL
    CALL PRINT_2D
    MOV DL, ':'
    MOV AH, 02H
    INT 21H
    POP DX
    MOV AL, DH
    CALL PRINT_2D

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_2D PROC NEAR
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
PRINT_2D ENDP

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
                "1. `INT 21H` 2AH 返回 `CX=年, DH=月, DL=日`；2CH 返回 `CH=时, CL=分, DH=秒`。\n"
                "2. `PRINT_2D` 强制补前导零输出两位十进制数字。"
            ),
        },
        {
            "id": "ch8_bios_int10h_color",
            "group_id": "ch8_bios_screen",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：调用 BIOS `INT 10H` 清屏（AH=06H）、定位光标到第 10 行第 25 列（AH=02H），"
                "并用蓝底亮黄字属性（1EH）循环输出字符串 `HELLO 8086 DOSBOX!`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    TEXT DB 'HELLO 8086 DOSBOX!'
    TLEN EQU 18
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    ; 1. BIOS INT 10H AH=06H 清屏 (AL=0 全屏, BH=属性 07H 白字黑底)
    MOV AX, 0600H
    MOV BH, 07H
    MOV CX, 0000H
    MOV DX, 184FH
    INT 10H

    ; 2. 设置初始光标: 第 10 行, 第 25 列, 第 0 页
    MOV DH, 10
    MOV DL, 25
    XOR SI, SI
    MOV CX, TLEN

DRAW_LP:
    PUSH CX
    MOV AH, 02H
    MOV BH, 0
    INT 10H

    MOV AH, 09H             ; 在当前光标位置写字符和属性
    MOV AL, TEXT[SI]
    MOV BH, 0
    MOV BL, 1EH             ; 蓝底(1) 亮黄字(E)
    MOV CX, 1
    INT 10H

    INC DL
    INC SI
    POP CX
    LOOP DRAW_LP

    ; 将光标移到下一行并等待按键后退出
    MOV AH, 02H
    MOV BH, 0
    MOV DH, 12
    MOV DL, 0
    INT 10H

    MOV AH, 00H
    INT 16H

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. `INT 10H` AH=09H 写属性字符不会自动推进光标，因此每写一字需递增列号 `DL` 并调 `AH=02H` 更新光标。\n"
                "2. 最后用 BIOS `INT 16H` AH=00H 等待任意键后退出。"
            ),
        },
        {
            "id": "ch8_dos_file_write_read",
            "group_id": "ch8_dos_file_io",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：利用 DOS 文件句柄功能（`3CH` 创建、`40H` 写入、`3EH` 关闭、`3DH` 打开、`3FH` 读取），"
                "向 `OUT.TXT` 写入一行文字后再读回并打印到屏幕。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    FNAME   DB 'OUT.TXT', 0
    WDATA   DB '8086 DOS File IO OK!', 0DH, 0AH
    WLEN    EQU $ - WDATA
    RBUF    DB 64 DUP('$')
    HANDLE  DW 0
    ERRMSG  DB 'File I/O error!', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    ; 1. 创建文件 (AH=3CH, CX=0 普通属性)
    MOV AH, 3CH
    XOR CX, CX
    LEA DX, FNAME
    INT 21H
    JC  IO_ERR
    MOV HANDLE, AX

    ; 2. 写入数据 (AH=40H)
    MOV AH, 40H
    MOV BX, HANDLE
    MOV CX, WLEN
    LEA DX, WDATA
    INT 21H
    JC  IO_ERR

    ; 3. 关闭文件 (AH=3EH)
    MOV AH, 3EH
    MOV BX, HANDLE
    INT 21H

    ; 4. 只读打开 (AH=3DH, AL=0)
    MOV AX, 3D00H
    LEA DX, FNAME
    INT 21H
    JC  IO_ERR
    MOV HANDLE, AX

    ; 5. 读取内容 (AH=3FH)
    MOV AH, 3FH
    MOV BX, HANDLE
    MOV CX, 60
    LEA DX, RBUF
    INT 21H
    JC  IO_ERR
    MOV SI, AX
    MOV RBUF[SI], '$'

    ; 6. 关闭并打印
    MOV AH, 3EH
    MOV BX, HANDLE
    INT 21H

    LEA DX, RBUF
    MOV AH, 09H
    INT 21H
    JMP EXIT_F

IO_ERR:
    LEA DX, ERRMSG
    MOV AH, 09H
    INT 21H

EXIT_F:
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. DOS 文件名必须是 ASCIIZ 字符串（以字节 `0` 结尾，而非 `'$'`）；所有句柄调用失败时均置位 `CF=1`。\n"
                "2. 读入字节数返回在 `AX`，在 `RBUF[AX]` 写入 `'$'` 即可用 09H 打印。"
            ),
        },

        # ==================== 字符串处理综合（CMPSB / SCASB / MOVSB / 密码等） ====================
        {
            "id": "str_ex361_first_mismatch",
            "group_id": "str_cmpsb_mismatch",
            "topic": "string_ops",
            "source_refs": ["汇编1027.ppt#节选2-6"],
            "instruction": (
                "根据课件《汇编1027.ppt》例 3.61：使用 `REPE CMPSB` 比较两个长度均为 8 的字符串 `MESS1` 与 `MESS2`，"
                "若完全相同输出 `MATCH`，否则输出首个不匹配字符的 1-based 位置（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MESS1 DB 'PERSONAL'
    MESS2 DB 'PERSPNAL'
    LEN   EQU 8
    M_EQ  DB 'MATCH', 0DH, 0AH, '$'
    M_NE  DB 'First mismatch at position: $'
    CRLF  DB 0DH, 0AH, '$'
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

    LEA SI, MESS1
    LEA DI, MESS2
    MOV CX, LEN
    REPE CMPSB
    JE  IS_EQ

    ; 不等时 SI 已指向不匹配字符的下一个字节，位置 = SI - OFFSET MESS1
    MOV AX, SI
    SUB AX, OFFSET MESS1
    PUSH AX
    LEA DX, M_NE
    MOV AH, 09H
    INT 21H
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    JMP DONE

IS_EQ:
    LEA DX, M_EQ
    MOV AH, 09H
    INT 21H
DONE:
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. `REPE CMPSB` 发现不等后仍会将 `SI`/`DI` 加 1，因此 `SI - OFFSET MESS1` 恰好等于不匹配字符的 1-based 序号。\n"
                "2. 示例中第 5 个字符 `'O'` vs `'P'` 不匹配，输出 `5`。"
            ),
        },
        {
            "id": "str_ex360_scasb_find_char",
            "group_id": "str_scasb_char",
            "topic": "string_ops",
            "source_refs": ["汇编1027.ppt#节选6"],
            "instruction": (
                "根据课件《汇编1027.ppt》例 3.60：使用 `REPNE SCASB` 在字符串 `'COMPUTER'` 中查找字符 `'T'`，"
                "若找到输出其 1-based 位置，否则输出 `Not found.`（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MESS DB 'COMPUTER'
    LEN  EQU 8
    M_OK DB 'Found T at position: $'
    M_NO DB 'Not found.', 0DH, 0AH, '$'
    CRLF DB 0DH, 0AH, '$'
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

    LEA DI, MESS
    MOV AL, 'T'
    MOV CX, LEN
    REPNE SCASB
    JNE NO_HIT

    MOV AX, DI
    SUB AX, OFFSET MESS     ; DI 指向匹配字符下一字节，故直接得 1-based 位置
    PUSH AX
    LEA DX, M_OK
    MOV AH, 09H
    INT 21H
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    JMP DONE

NO_HIT:
    LEA DX, M_NO
    MOV AH, 09H
    INT 21H
DONE:
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. `REPNE SCASB` 隐含访问 `ES:DI`，必须提前置 `ES=DATA` 并执行 `CLD`。\n"
                "2. `'T'` 在 `'COMPUTER'` 中是第 6 个字符，输出 `6`。"
            ),
        },
        {
            "id": "str_palindrome_check",
            "group_id": "str_palindrome",
            "topic": "string_ops",
            "source_refs": ["pdf_labs_2_1_to_2_4.md"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串（最多 80 字符），"
                "判断该字符串是否为回文串（如 `level`、`abccba`），输出 `Palindrome!` 或 `Not palindrome.`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Input string: $'
    M_YES  DB 0DH, 0AH, 'Palindrome!', 0DH, 0AH, '$'
    M_NO   DB 0DH, 0AH, 'Not palindrome.', 0DH, 0AH, '$'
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
    CMP CX, 1
    JBE IS_PAL

    LEA SI, INBUF+2
    MOV DI, SI
    ADD DI, CX
    DEC DI                  ; DI 指向最后一个字符

PAL_LP:
    CMP SI, DI
    JAE IS_PAL
    MOV AL, [SI]
    CMP AL, [DI]
    JNE NOT_PAL
    INC SI
    DEC DI
    JMP PAL_LP

IS_PAL:
    LEA DX, M_YES
    JMP OUT_P
NOT_PAL:
    LEA DX, M_NO
OUT_P:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 首指针 `SI` 与尾指针 `DI` 向中间逼近逐字节比较；空串或单字符默认判定为回文。"
            ),
        },
        {
            "id": "str_upper_lower_toggle",
            "group_id": "str_case_toggle",
            "topic": "string_ops",
            "source_refs": ["pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串，将其中大写字母转小写、小写字母转大写，"
                "其他字符保持不变，并输出转换后的字符串。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Input text: $'
    OUTMSG DB 0DH, 0AH, 'Toggled: $'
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
    JCXZ TERM_S

TOG_LP:
    MOV AL, [SI]
    CMP AL, 'A'
    JB  NEXT_T
    CMP AL, 'Z'
    JBE FLIP_BIT
    CMP AL, 'a'
    JB  NEXT_T
    CMP AL, 'z'
    JA  NEXT_T
FLIP_BIT:
    XOR BYTE PTR [SI], 20H  ; ASCII 大小写仅相差 bit5 (20H)
NEXT_T:
    INC SI
    LOOP TOG_LP

TERM_S:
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
                "1. 巧妙利用 ASCII 编码规律：`'A'(41H)` 与 `'a'(61H)` 仅差第 5 位 `20H`，判定为字母后一条 `XOR BYTE PTR [SI], 20H` 即可完成大小写互转。"
            ),
        },
        {
            "id": "str_caesar_cipher",
            "group_id": "str_caesar",
            "topic": "string_ops",
            "source_refs": ["pdf_labs_2_1_to_2_4.md"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行英文字符串，对所有大写字母 `A~Z` 和小写字母 `a~z` 做凯撒加密"
                "（循环右移 3 位，如 `X->A`, `z->c`），非字母字符不变，输出密文。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Plaintext: $'
    OUTMSG DB 0DH, 0AH, 'Cipher (+3): $'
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
    JCXZ TERM_C

ENC_LP:
    MOV AL, [SI]
    CMP AL, 'A'
    JB  ENC_NXT
    CMP AL, 'Z'
    JBE SHIFT_UP
    CMP AL, 'a'
    JB  ENC_NXT
    CMP AL, 'z'
    JA  ENC_NXT
    ADD AL, 3
    CMP AL, 'z'
    JBE WRITE_C
    SUB AL, 26
    JMP WRITE_C
SHIFT_UP:
    ADD AL, 3
    CMP AL, 'Z'
    JBE WRITE_C
    SUB AL, 26
WRITE_C:
    MOV [SI], AL
ENC_NXT:
    INC SI
    LOOP ENC_LP

TERM_C:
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
                "1. 字母加 3 超过 `'Z'` 或 `'z'` 时减去 26 实现模 26 回绕，无需除法指令。"
            ),
        },
        {
            "id": "str_overlap_memmove",
            "group_id": "str_movsb_overlap",
            "topic": "string_ops",
            "source_refs": ["汇编1027.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：演示当目的地址高于源地址且存在内存重叠时（将 `BUF` 前 10 字节右移 4 字节到 `BUF+4`），"
                "如何设置方向标志 `STD` 从高地址向低地址执行 `REP MOVSB` 避免覆盖原数据，并打印移动前后的结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BUF  DB 'ABCDEFGHIJ----', 0DH, 0AH, '$'
    M1   DB 'Before: $'
    M2   DB 'After : $'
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

    LEA DX, M1
    MOV AH, 09H
    INT 21H
    LEA DX, BUF
    MOV AH, 09H
    INT 21H

    ; 目的 > 源且重叠: 必须 STD 从末尾向前搬移
    STD
    LEA SI, BUF + 9         ; 指向 'J'
    LEA DI, BUF + 13        ; 指向最后一个 '-'
    MOV CX, 10
    REP MOVSB
    CLD                     ; 及时恢复正向标志!

    LEA DX, M2
    MOV AH, 09H
    INT 21H
    LEA DX, BUF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 若目的区位于源区高地址重叠处，正向 `CLD + REP MOVSB` 会提前覆盖未拷贝数据；改为 `STD` 并把 `SI`/`DI` 指向尾字节即可无损搬运。\n"
                "2. 搬运完成后务必执行 `CLD` 恢复默认方向，避免影响后续串指令。"
            ),
        },
        {
            "id": "str_concat_two_strings",
            "group_id": "str_concat",
            "topic": "string_ops",
            "source_refs": ["汇编1027.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入两个字符串 `S1` 和 `S2`，使用 `REP MOVSB` 将两者拼接为 `DEST` 并显示拼接结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    S1   DB 41, 0, 41 DUP(0)
    S2   DB 41, 0, 41 DUP(0)
    DEST DB 84 DUP('$')
    P1   DB 'String 1: $'
    P2   DB 0DH, 0AH, 'String 2: $'
    MOUT DB 0DH, 0AH, 'Concat: $'
    CRLF DB 0DH, 0AH, '$'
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

    LEA DX, P1
    MOV AH, 09H
    INT 21H
    LEA DX, S1
    MOV AH, 0AH
    INT 21H

    LEA DX, P2
    MOV AH, 09H
    INT 21H
    LEA DX, S2
    MOV AH, 0AH
    INT 21H

    LEA DI, DEST
    XOR CX, CX
    MOV CL, S1+1
    LEA SI, S1+2
    REP MOVSB

    XOR CX, CX
    MOV CL, S2+1
    LEA SI, S2+2
    REP MOVSB

    MOV BYTE PTR [DI], '$'

    LEA DX, MOUT
    MOV AH, 09H
    INT 21H
    LEA DX, DEST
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
                "1. 第一次 `REP MOVSB` 结束后 `DI` 自动停在 `S1` 末尾下一字节，接着执行第二次 `REP MOVSB` 直接无缝拼接 `S2`，最后写入 `'$'`。"
            ),
        },
        {
            "id": "str_xor_encrypt_decrypt",
            "group_id": "str_xor_cipher",
            "topic": "string_ops",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：定义子程序 `XOR_CRYPT` 用密钥 `5AH` 对缓冲区逐字节异或加解密，"
                "先对字符串 `'SECRET8086'` 加密并以十六进制输出密文，再调用同一子程序解密还原明文输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BUF  DB 'SECRET8086', '$'
    LEN  EQU 10
    KEY  EQU 5AH
    M1   DB 'Encrypted (hex): $'
    M2   DB 0DH, 0AH, 'Decrypted text : $'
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

    ; 加密
    LEA SI, BUF
    MOV CX, LEN
    MOV BL, KEY
    CALL XOR_CRYPT

    LEA DX, M1
    MOV AH, 09H
    INT 21H
    LEA SI, BUF
    MOV CX, LEN
HEX_LP:
    MOV AL, [SI]
    CALL PRINT_HEX8
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP HEX_LP

    ; 再次异或即解密
    LEA SI, BUF
    MOV CX, LEN
    MOV BL, KEY
    CALL XOR_CRYPT

    LEA DX, M2
    MOV AH, 09H
    INT 21H
    LEA DX, BUF
    MOV AH, 09H
    INT 21H
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

XOR_CRYPT PROC NEAR
    PUSH CX
    PUSH SI
XC_LP:
    XOR BYTE PTR [SI], BL
    INC SI
    LOOP XC_LP
    POP SI
    POP CX
    RET
XOR_CRYPT ENDP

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
                "1. 利用异或的自反性 `(X XOR K) XOR K = X`，同一个 `XOR_CRYPT` 子程序即可完成加密与解密。\n"
                "2. 密文字节可能含不可打印字符或 `'$'`，故密文以十六进制打印，解密后再用 `09H` 完整打印明文。"
            ),
        },
        {
            "id": "debug_memory_watch_demo",
            "group_id": "debug_workflow_demo",
            "topic": "debug_dosbox",
            "source_refs": ["debug常用命令简介.txt", "pdf_labs_2_1_to_2_4.md#2.3"],
            "instruction": (
                "编写一个便于在 DOSBox `DEBUG` 中单步观察寄存器与内存变化的 16 位 COM 示例程序（.model tiny / org 100h）："
                "把 `DATA_A = 1234H` 与 `DATA_B = 5678H` 相加结果存入固定偏移的 `RES_SUM` 单元，"
                "并在说明中给出完整的 DEBUG 调试命令序列（`u`、`r`、`t`、`g`、`d`、`q`）。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
    JMP NEAR PTR MAIN       ; 3 字节 (0100H..0102H)

DATA_A  DW 1234H            ; DS:0103H (小端: 34 12)
DATA_B  DW 5678H            ; DS:0105H (小端: 78 56)
RES_SUM DW 0000H            ; DS:0107H (运行后: AC 68 -> 68ACH)

MAIN:
    MOV AX, DATA_A
    ADD AX, DATA_B
    MOV RES_SUM, AX
STOP_BP:
    NOP                     ; 供 DEBUG g 断点停在此处观察
    MOV AX, 4C00H
    INT 21H
    END MAIN""",
            "explanation": (
                "1. 在 COM 程序首部用 3 字节 `JMP NEAR PTR MAIN` 将变量锚定在固定偏移 `0103H~0108H`，小端序存储低字节在前。\n"
                "2. DOSBox + DEBUG 调试步骤：\n"
                "   - 汇编：`JWASM -bin -Fo=DBGADD.COM DBGADD.ASM`\n"
                "   - 启动调试：`DEBUG DBGADD.COM`\n"
                "   - 反汇编代码：`u 100 118`\n"
                "   - 查看运行前内存：`d 103 108`（可见 `34 12 78 56 00 00`）\n"
                "   - 单步执行并看寄存器：`t`（重复 4 次，观察 `AX` 变为 `68AC`）\n"
                "   - 查看运行后内存：`d 103 108`（`0107H~0108H` 变为 `AC 68`）\n"
                "   - 退出 DEBUG：`q`"
            ),
        },
        {
            "id": "str_strip_leading_zeros_hex",
            "group_id": "str_hex_no_leading_zero",
            "topic": "radix_conversion",
            "source_refs": ["汇编1124.ppt#节选5"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将无符号字 `AX` 以十六进制输出但省略多余的前导零"
                "（例如 `001AH` 输出 `1AH`，`0000H` 输出 `0H`）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    TESTS DW 0000H, 0009H, 001AH, 0F05H, 0ABCDH
    CNT   EQU 5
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

    XOR SI, SI
    MOV CX, CNT
LP:
    MOV BX, TESTS[SI]
    CALL PRINT_HEX_TRIM
    MOV DL, 'H'
    MOV AH, 02H
    INT 21H
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_HEX_TRIM PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    MOV CH, 4
    XOR DH, DH              ; DH=0 尚未输出非零位
PHT_LP:
    MOV CL, 4
    ROL BX, CL
    MOV AL, BL
    AND AL, 0FH
    TEST AL, AL
    JNZ DO_PRINT
    TEST DH, DH
    JNZ DO_PRINT
    CMP CH, 1               ; 最后一位即使是 0 也必须输出
    JNE SKIP_Z
DO_PRINT:
    MOV DH, 1
    ADD AL, '0'
    CMP AL, '9'
    JBE PHT_OUT
    ADD AL, 7
PHT_OUT:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
SKIP_Z:
    DEC CH
    JNZ PHT_LP
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_HEX_TRIM ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 引入标志 `DH` 记录是否已经输出过非零数字；当 `DH=0` 且当前半字节为 0 且不是最后一位（`CH != 1`）时跳过输出。\n"
                "2. 输出为 `0H 9H 1AH F05H ABCDH`。"
            ),
        },
        {
            "id": "ch6_sub_strlen_strcmp",
            "group_id": "ch6_cstr_utils",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：实现两个以 `0` 结尾字符串（ASCIIZ）的通用子程序 "
                "`STRLEN`（入口 `SI`，出口 `CX=长度`）和 `STRCMP`（入口 `SI, DI`，出口 `AX=-1/0/+1`），并测试输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    S1   DB 'MASM8086', 0
    S2   DB 'MASM8088', 0
    M_L  DB 'Len(S1) = $'
    M_LT DB 0DH, 0AH, 'S1 < S2', 0DH, 0AH, '$'
    M_EQ DB 0DH, 0AH, 'S1 == S2', 0DH, 0AH, '$'
    M_GT DB 0DH, 0AH, 'S1 > S2', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA SI, S1
    CALL STRLEN
    PUSH CX
    LEA DX, M_L
    MOV AH, 09H
    INT 21H
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H

    LEA SI, S1
    LEA DI, S2
    CALL STRCMP
    CMP AX, 0
    JL  IS_LT
    JG  IS_GT
    LEA DX, M_EQ
    JMP SHOW_C
IS_LT:
    LEA DX, M_LT
    JMP SHOW_C
IS_GT:
    LEA DX, M_GT
SHOW_C:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

STRLEN PROC NEAR
    PUSH SI
    XOR CX, CX
SL_LP:
    CMP BYTE PTR [SI], 0
    JE  SL_END
    INC SI
    INC CX
    JMP SL_LP
SL_END:
    POP SI
    RET
STRLEN ENDP

STRCMP PROC NEAR
    PUSH SI
    PUSH DI
SC_LP:
    MOV AL, [SI]
    MOV AH, [DI]
    CMP AL, AH
    JB  SC_LT
    JA  SC_GT
    TEST AL, AL
    JZ  SC_EQ
    INC SI
    INC DI
    JMP SC_LP
SC_LT:
    MOV AX, -1
    JMP SC_RET
SC_GT:
    MOV AX, 1
    JMP SC_RET
SC_EQ:
    XOR AX, AX
SC_RET:
    POP DI
    POP SI
    RET
STRCMP ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 两个子程序均保存并恢复指针寄存器 `SI`/`DI`，不污染调用现场。\n"
                "2. `'MASM8086'` 长度为 8 且字典序小于 `'MASM8088'`。"
            ),
        },
        {
            "id": "ch8_password_masked_input",
            "group_id": "ch8_password_mask",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：使用 `INT 21H` 08H（无回显读键）实现密码输入，"
                "每键入一字符在屏幕回显 `*`，按回车结束并与内置密码 `'8086'` 比对，输出 `Access Granted!` 或 `Wrong Password!`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SECRET DB '8086'
    SLEN   EQU 4
    INPWD  DB 16 DUP(0)
    PROMPT DB 'Password: $'
    M_OK   DB 0DH, 0AH, 'Access Granted!', 0DH, 0AH, '$'
    M_BAD  DB 0DH, 0AH, 'Wrong Password!', 0DH, 0AH, '$'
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

    LEA DI, INPWD
    XOR BX, BX              ; 实际输入长度
READ_PWD:
    MOV AH, 08H             ; 无回显读字符
    INT 21H
    CMP AL, 0DH
    JE  CHECK_PWD
    CMP BX, 16
    JAE READ_PWD
    MOV [DI], AL
    INC DI
    INC BX
    MOV DL, '*'
    MOV AH, 02H
    INT 21H
    JMP READ_PWD

CHECK_PWD:
    CMP BX, SLEN
    JNE PWD_FAIL
    LEA SI, SECRET
    LEA DI, INPWD
    MOV CX, SLEN
    REPE CMPSB
    JNE PWD_FAIL

    LEA DX, M_OK
    JMP SHOW_P
PWD_FAIL:
    LEA DX, M_BAD
SHOW_P:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 使用 `INT 21H` 08H 无回显读取按键，手动用 `02H` 打印 `'*'` 隐藏明文；比对前先检查长度是否等于 4，再执行 `REPE CMPSB`。"
            ),
        },
        {
            "id": "ch7_macro_swap_and_newline",
            "group_id": "ch7_macro_utils_com",
            "topic": "macros",
            "source_refs": ["汇编1208.ppt#节选3-4"],
            "instruction": (
                "用 16 位 DOS COM 格式（.model tiny / org 100h）定义交换两个字变量的宏 `SWAPW A, B` 和打印换行宏 `NEWLINE`，"
                "交换 `X=123` 与 `Y=456` 后输出交换前后的值。"
            ),
            "reference_code": """.8086
.MODEL TINY

SWAPW MACRO A, B
    PUSH AX
    MOV AX, A
    XCHG AX, B
    MOV A, AX
    POP AX
ENDM

NEWLINE MACRO
    PUSH AX
    PUSH DX
    MOV DL, 0DH
    MOV AH, 02H
    INT 21H
    MOV DL, 0AH
    MOV AH, 02H
    INT 21H
    POP DX
    POP AX
ENDM

.CODE
    ORG 100H
    JMP START

X    DW 123
Y    DW 456
M_B  DB 'Before: $'
M_A  DB 'After : $'

START:
    PUSH CS
    POP DS

    LEA DX, M_B
    MOV AH, 09H
    INT 21H
    CALL SHOW_XY

    SWAPW X, Y

    LEA DX, M_A
    MOV AH, 09H
    INT 21H
    CALL SHOW_XY

    MOV AX, 4C00H
    INT 21H

SHOW_XY PROC NEAR
    MOV AX, X
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    MOV AX, Y
    CALL PRINT_U16
    NEWLINE
    RET
SHOW_XY ENDP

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
                "1. 8086 不允许 `XCHG X, Y`（两内存操作数直接交换），宏 `SWAPW` 通过 `AX` 中转并保存恢复 `AX`。"
            ),
        },
        {
            "id": "ch6_sub_is_digit_atoi",
            "group_id": "ch6_atoi_buf",
            "topic": "subroutines",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行十进制数字字符串（用 `0AH` 缓冲输入），"
                "编写子程序 `STR_TO_U16` 将缓冲区字符串转为 16 位无符号数并返回在 `AX` 中，将其乘 2 后输出结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 7, 0, 7 DUP(0)
    PROMPT DB 'Enter number (0..32767): $'
    OUTMSG DB 0DH, 0AH, '2 * N = $'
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

    LEA SI, INBUF+2
    XOR CX, CX
    MOV CL, INBUF+1
    CALL STR_TO_U16         ; AX = N
    SHL AX, 1               ; AX = 2 * N

    PUSH AX
    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

STR_TO_U16 PROC NEAR
    PUSH BX
    PUSH DX
    XOR AX, AX
    JCXZ STU_END
    MOV BX, 10
STU_LP:
    MOV DL, [SI]
    INC SI
    CMP DL, '0'
    JB  STU_END
    CMP DL, '9'
    JA  STU_END
    SUB DL, '0'
    XOR DH, DH
    PUSH DX
    MUL BX
    POP DX
    ADD AX, DX
    LOOP STU_LP
STU_END:
    POP DX
    POP BX
    RET
STR_TO_U16 ENDP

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
                "1. 与逐键读入不同，`STR_TO_U16` 直接解析 `0AH` 缓冲区，支持用户退格修改后再按回车提交。\n"
                "2. `SHL AX, 1` 等价于无符号乘 2。"
            ),
        },
        {
            "id": "ch8_wait_esc_echo_hex",
            "group_id": "ch8_key_ascii_viewer",
            "topic": "io_interrupts",
            "source_refs": ["第八章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：循环监听键盘按键（`INT 16H` AH=00H），"
                "实时显示每个按键的扫描码（AH）和 ASCII 码（AL）的十六进制值，按下 `ESC`（ASCII=1BH）退出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BANNER DB 'Press keys to see Scan/ASCII (ESC to quit):', 0DH, 0AH, '$'
    M_SC   DB 'Scan=$'
    M_AS   DB 'H  ASCII=$'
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

    LEA DX, BANNER
    MOV AH, 09H
    INT 21H

KEY_LP:
    MOV AH, 00H
    INT 16H                 ; AH=扫描码, AL=ASCII码
    MOV BX, AX

    LEA DX, M_SC
    MOV AH, 09H
    INT 21H
    MOV AL, BH
    CALL PRINT_HEX8

    LEA DX, M_AS
    MOV AH, 09H
    INT 21H
    MOV AL, BL
    CALL PRINT_HEX8

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    CMP BL, 1BH             ; ESC 键退出
    JNE KEY_LP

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
                "1. BIOS `INT 16H` AH=00H 一次返回扫描码（`AH`）和字符码（`AL`），功能键/方向键的 `AL=00H` 也能观察到对应扫描码。"
            ),
        },
        {
            "id": "ch5_matrix_transpose",
            "group_id": "ch5_matrix_transpose",
            "topic": "loops_arrays",
            "source_refs": ["汇编0929.pptx#幻灯片11"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将 3×3 字节矩阵 `MAT` 原地转置（交换 `MAT[i][j]` 与 `MAT[j][i]`），"
                "并按 3 行 × 3 列打印转置后的矩阵。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MAT  DB 1, 2, 3
         DB 4, 5, 6
         DB 7, 8, 9
    N    EQU 3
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

    ; 原地转置: 仅交换上三角 (i < j)
    XOR BX, BX              ; i = 0..2
TR_I:
    MOV SI, BX
    INC SI                  ; j = i+1..2
TR_J:
    CMP SI, N
    JAE NEXT_I
    ; 算 off1 = i*3 + j
    MOV AX, BX
    MOV DL, N
    MUL DL
    ADD AX, SI
    MOV DI, AX
    ; 算 off2 = j*3 + i
    MOV AX, SI
    MUL DL
    ADD AX, BX
    PUSH BX                 ; 保护外层行号 i
    MOV BX, AX              ; 用 BX 访问 DS:MAT[BX]（避免 BP 默认寻址 SS 段）

    MOV AL, MAT[DI]
    XCHG AL, MAT[BX]
    MOV MAT[DI], AL
    POP BX

    INC SI
    JMP TR_J
NEXT_I:
    INC BX
    CMP BX, N
    JB  TR_I

    ; 打印 3x3 矩阵
    XOR SI, SI
    MOV CX, N
PR_R:
    PUSH CX
    MOV CX, N
PR_C:
    MOV DL, MAT[SI]
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP PR_C
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    POP CX
    LOOP PR_R

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 仅遍历上三角 `i < j`，用 `i*3+j` 与 `j*3+i` 计算对称位置偏移；注意避免用 `BP` 直接索引 `DATA` 段（`BP` 默认段寄存器是 `SS`），通过压栈保护外层 `BX` 并用 `DI`/`BX` 寻址 `DS` 段确保运行正确。\n"
                "2. 输出转置矩阵 `1 4 7 / 2 5 8 / 3 6 9`。"
            ),
        },
        {
            "id": "ch5_count_set_bits_byte_arr",
            "group_id": "ch5_array_bit_count",
            "topic": "bitwise_xlat",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：统计 5 字节数组 `BYTES` 中所有二进制位 `1` 的总个数并十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BYTES DB 0FFH, 0F0H, 55H, 01H, 80H   ; 8+4+4+1+1 = 18
    LEN   EQU 5
    MSG   DB 'Total 1-bits = $'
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

    XOR BX, BX
    LEA SI, BYTES
    MOV CX, LEN
OUT_B:
    MOV AL, [SI]
    PUSH CX
    MOV CX, 8
IN_B:
    SHL AL, 1
    ADC BX, 0               ; 直接把移出的 CF 加到计数器 BX
    LOOP IN_B
    POP CX
    INC SI
    LOOP OUT_B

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
                "1. 使用无分支技巧 `SHL AL, 1` 配合 `ADC BX, 0`，把每次移出的位直接累加进 `BX`，输出 `18`。"
            ),
        },
        {
            "id": "ch5_separate_even_odd",
            "group_id": "ch5_split_even_odd",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将无符号字节数组 `SRC`（10 项）中的偶数分离存入 `EVEN_A`、"
                "奇数分离存入 `ODD_A`，记录各自个数并分别输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SRC     DB 12, 7, 4, 19, 28, 33, 6, 11, 40, 5
    LEN     EQU 10
    EVEN_A  DB 10 DUP(0)
    ODD_A   DB 10 DUP(0)
    EV_CNT  DW 0
    OD_CNT  DW 0
    M_EV    DB 'Even: $'
    M_OD    DB 0DH, 0AH, 'Odd : $'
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

    LEA SI, SRC
    LEA DI, EVEN_A
    LEA BX, ODD_A
    MOV CX, LEN
SP_LP:
    MOV AL, [SI]
    INC SI
    TEST AL, 1
    JNZ IS_ODD
    MOV [DI], AL
    INC DI
    INC EV_CNT
    JMP SP_NXT
IS_ODD:
    MOV [BX], AL
    INC BX
    INC OD_CNT
SP_NXT:
    LOOP SP_LP

    LEA DX, M_EV
    MOV AH, 09H
    INT 21H
    LEA SI, EVEN_A
    MOV CX, EV_CNT
    CALL PRINT_ARR

    LEA DX, M_OD
    MOV AH, 09H
    INT 21H
    LEA SI, ODD_A
    MOV CX, OD_CNT
    CALL PRINT_ARR

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_ARR PROC NEAR
    JCXZ PA_DONE
PA_LP:
    XOR AH, AH
    MOV AL, [SI]
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP PA_LP
PA_DONE:
    RET
PRINT_ARR ENDP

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
                "1. 用 `TEST AL, 1` 检测最低位判奇偶（`ZF=1` 为偶数，`ZF=0` 为奇数），分别写入 `EVEN_A` 和 `ODD_A`。"
            ),
        },
        {
            "id": "ch3_str_to_hex_byte",
            "group_id": "ch3_parse_hex_byte",
            "topic": "radix_conversion",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 16 位 DOS COM 程序（.model tiny / org 100h）：从键盘输入两位十六进制字符（如 `3F`），"
                "转换为一个字节二进制值并输出其对应的十进制数（如 `63`）。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
    JMP START

PROMPT DB 'Enter 2 hex digits (e.g. 3F): $'
OUTMSG DB 0DH, 0AH, 'Decimal = $'
CRLF   DB 0DH, 0AH, '$'

START:
    PUSH CS
    POP DS

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H

    CALL READ_HEX_DIG
    MOV CL, 4
    SHL AL, CL
    MOV BL, AL
    CALL READ_HEX_DIG
    OR  BL, AL              ; BL = 两位数合成的字节值

    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    XOR AH, AH
    MOV AL, BL
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

READ_HEX_DIG PROC NEAR
    MOV AH, 01H
    INT 21H
    CMP AL, 'a'
    JB  RHD1
    SUB AL, 'a' - 10
    RET
RHD1:
    CMP AL, 'A'
    JB  RHD2
    SUB AL, 'A' - 10
    RET
RHD2:
    SUB AL, '0'
    RET
READ_HEX_DIG ENDP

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
                "1. 首位十六进制数转 0..15 后经 `CL=4` 左移 4 位，再与第二位按位或组成完整字节值。"
            ),
        },
        {
            "id": "ch5_sum_squares_1_to_10",
            "group_id": "ch5_sum_squares",
            "topic": "loops_arrays",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：计算平方和 `1^2 + 2^2 + ... + 10^2`（385），存入 `SUM_SQ` 并十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SUM_SQ DW 0
    MSG    DB '1^2 + ... + 10^2 = $'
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

    XOR BX, BX
    MOV CX, 10
SQ_LP:
    MOV AX, CX
    MUL CX                  ; AX = CX^2
    ADD BX, AX
    LOOP SQ_LP
    MOV SUM_SQ, BX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, SUM_SQ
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
                "1. 从 10 递减到 1 逐项 `MUL CX` 并累加至 `BX`，结果 `385`。"
            ),
        },
        {
            "id": "ch5_bcd_to_binary_word",
            "group_id": "ch5_bcd_to_bin",
            "topic": "arithmetic_bcd",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将 2 字节压缩 BCD 数 `BCD_IN = 2598H`（表示十进制 2598）"
                "转换为纯二进制字存入 `BIN_OUT`，并以十六进制和十进制两种方式打印验证。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BCD_IN  DW 2598H        ; 压缩 BCD 表示十进制 2598 (= 0A26H)
    BIN_OUT DW 0
    M_HEX   DB 'Binary in Hex = $'
    M_DEC   DB 'H  Dec = $'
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

    MOV BX, BCD_IN
    XOR AX, AX              ; 累加器
    MOV CH, 4
    MOV SI, 10
CONV_LP:
    MOV CL, 4
    ROL BX, CL              ; 依次把千/百/十/个位转到 BL 低 4 位
    MOV DL, BL
    AND DL, 0FH
    XOR DH, DH
    PUSH DX
    MUL SI                  ; AX = AX * 10
    POP DX
    ADD AX, DX
    DEC CH
    JNZ CONV_LP

    MOV BIN_OUT, AX

    LEA DX, M_HEX
    MOV AH, 09H
    INT 21H
    MOV BX, BIN_OUT
    CALL PRINT_HEX16

    LEA DX, M_DEC
    MOV AH, 09H
    INT 21H
    MOV AX, BIN_OUT
    CALL PRINT_U16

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
                "1. 采用秦九韶（Horner）算法：`ROL BX, 4` 按高位到低位依次取出 4 个 BCD 数字，每轮执行 `AX = AX * 10 + digit`。\n"
                "2. 十进制 `2598` 转为十六进制 `0A26H`。"
            ),
        },
        {
            "id": "ch5_power_x_n",
            "group_id": "ch5_int_power",
            "topic": "loops_arrays",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：用快速幂或循环计算无符号整数幂 `BASE^EXP`（如 `3^7 = 2187`），"
                "封装为子程序 `POW_U16`（入口 `AX=BASE, CX=EXP`，出口 `AX=结果`）并打印结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MSG  DB '3^7 = $'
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

    MOV AX, 3
    MOV CX, 7
    CALL POW_U16

    PUSH AX
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

POW_U16 PROC NEAR
    PUSH BX
    PUSH DX
    MOV BX, AX              ; BX = base
    MOV AX, 1               ; res = 1
    JCXZ POW_RET
POW_LP:
    MUL BX
    LOOP POW_LP
POW_RET:
    POP DX
    POP BX
    RET
POW_U16 ENDP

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
                "1. 指数 `CX=0` 时由 `JCXZ` 直接返回 1；否则累乘 `CX` 次，输出 `2187`。"
            ),
        },
        {
            "id": "ch5_digit_sum_16bit",
            "group_id": "ch5_sum_of_digits",
            "topic": "radix_conversion",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一个无符号十进制整数（0~65535），"
                "计算它各位十进制数字之和（例如 `2026` -> `2+0+2+6=10`）并输出结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT DB 'Enter N (0..65535): $'
    OUTMSG DB 0DH, 0AH, 'Digit sum = $'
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
    CALL READ_U16           ; AX = N

    XOR SI, SI              ; SI 累计各位数字和
    MOV BX, 10
DS_LP:
    XOR DX, DX
    DIV BX
    ADD SI, DX
    OR  AX, AX
    JNZ DS_LP

    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    MOV AX, SI
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

READ_U16 PROC NEAR
    XOR BX, BX
R1: MOV AH, 01H
    INT 21H
    CMP AL, '0'
    JB  R2
    CMP AL, '9'
    JA  R2
    SUB AL, '0'
    XOR AH, AH
    PUSH AX
    MOV AX, BX
    MOV DX, 10
    MUL DX
    POP DX
    ADD AX, DX
    MOV BX, AX
    JMP R1
R2: MOV AX, BX
    RET
READ_U16 ENDP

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
                "1. 不断对 `AX` 除以 10，把余数 `DX` 累加进 `SI` 直至商为 0。"
            ),
        },
        {
            "id": "ch5_find_second_largest",
            "group_id": "ch5_second_max",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：在一趟遍历中找出无符号字数组 `ARR`（8 个互不相同元素）的最大值与次大值并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR  DW 45, 12, 88, 34, 99, 76, 61, 23
    LEN  EQU 8
    M1   DB 'Max1 = $'
    M2   DB '  Max2 = $'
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

    XOR AX, AX              ; AX = max1
    XOR BX, BX              ; BX = max2
    LEA SI, ARR
    MOV CX, LEN
LP:
    MOV DX, [SI]
    CMP DX, AX
    JBE CHK2
    MOV BX, AX
    MOV AX, DX
    JMP NXT
CHK2:
    CMP DX, BX
    JBE NXT
    MOV BX, DX
NXT:
    ADD SI, 2
    LOOP LP

    PUSH BX
    PUSH AX
    LEA DX, M1
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16

    LEA DX, M2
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
                "1. 单趟扫描维护最大 `AX` 与次大 `BX`：遇到大于 `AX` 的元素先将旧 `AX` 降为 `BX` 再更新 `AX`；否则若大于 `BX` 则更新 `BX`。\n"
                "2. 输出 `Max1 = 99  Max2 = 88`。"
            ),
        },
        {
            "id": "ch5_prefix_sum_array",
            "group_id": "ch5_prefix_sum",
            "topic": "loops_arrays",
            "source_refs": ["汇编1027.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：给定无符号字数组 `A = 3, 5, 2, 8, 4, 6`，"
                "计算其前缀和数组 `P`（`P[i] = A[0]+...+A[i]`）并依次十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    A    DW 3, 5, 2, 8, 4, 6
    P    DW 6 DUP(0)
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

    XOR AX, AX
    XOR SI, SI
    MOV CX, LEN
PRE_LP:
    ADD AX, A[SI]
    MOV P[SI], AX
    ADD SI, 2
    LOOP PRE_LP

    XOR SI, SI
    MOV CX, LEN
OUT_LP:
    MOV AX, P[SI]
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP OUT_LP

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
                "1. 维护滚动累加器 `AX`，每轮加当前项并存入 `P[SI]`，输出 `3 8 10 18 22 28`。"
            ),
        },
        {
            "id": "ch5_count_matching_bytes",
            "group_id": "ch5_array_filter_range",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：统计无符号字节数组 `SCORES`（10 项）中落在区间 `[60, 89]` 内的元素个数并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SCORES DB 55, 60, 72, 89, 90, 100, 68, 42, 85, 79
    LEN    EQU 10
    CNT    DW 0
    MSG    DB 'Count in [60,89] = $'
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

    LEA SI, SCORES
    MOV CX, LEN
    MOV CNT, 0
LP:
    MOV AL, [SI]
    INC SI
    CMP AL, 60
    JB  NXT
    CMP AL, 89
    JA  NXT
    INC CNT
NXT:
    LOOP LP

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, CNT
    ADD AL, '0'
    MOV DL, AL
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
                "1. 闭区间判定使用 `CMP AL, 60 / JB` 与 `CMP AL, 89 / JA` 排除区间外元素，满足条件即递增 `CNT`（示例输出 `6`）。"
            ),
        },
        {
            "id": "str_word_reverse_inplace",
            "group_id": "str_reverse_inplace",
            "topic": "string_ops",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串（最多 80 字符），用非递归的双指针原地反转字符串并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Input string: $'
    OUTMSG DB 0DH, 0AH, 'Reversed: $'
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
    MOV DI, SI
    ADD DI, CX
    MOV BYTE PTR [DI], '$'
    CMP CX, 1
    JBE SHOW_R
    DEC DI

REV_LP:
    CMP SI, DI
    JAE SHOW_R
    MOV AL, [SI]
    XCHG AL, [DI]
    MOV [SI], AL
    INC SI
    DEC DI
    JMP REV_LP

SHOW_R:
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
                "1. 先在 `INBUF+2+len` 写入 `'$'` 终止符，随后 `SI`/`DI` 从首尾向中心对调字节。"
            ),
        },
        {
            "id": "str_trim_spaces",
            "group_id": "str_trim_ends",
            "topic": "string_ops",
            "source_refs": ["pdf_labs_2_1_to_2_4.md"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一行字符串，去除首尾多余空格（保留中间空格），用方括号 `[...]` 括起输出结果以便观察。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    INBUF  DB 81, 0, 81 DUP(0)
    PROMPT DB 'Input string: $'
    OUTMSG DB 0DH, 0AH, 'Trimmed: [$'
    TAIL   DB ']', 0DH, 0AH, '$'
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
    MOV DI, SI
    ADD DI, CX              ; DI 指向尾后一位

TRIM_L:
    CMP SI, DI
    JAE PUT_END
    CMP BYTE PTR [SI], ' '
    JNE TRIM_R
    INC SI
    JMP TRIM_L

TRIM_R:
    CMP DI, SI
    JBE PUT_END
    CMP BYTE PTR [DI-1], ' '
    JNE PUT_END
    DEC DI
    JMP TRIM_R

PUT_END:
    MOV BYTE PTR [DI], '$'

    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    MOV DX, SI
    MOV AH, 09H
    INT 21H
    LEA DX, TAIL
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 左指针 `SI` 跳过前导空格，右指针 `DI` 回退跳过尾随空格并在 `[DI]` 放 `'$'`，直接输出 `[SI..DI)`。"
            ),
        },
        {
            "id": "ch3_endian_swap_word",
            "group_id": "ch3_bswap_16",
            "topic": "bitwise_xlat",
            "source_refs": ["汇编0929.pptx"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将字数组 `WORDS`（4 个字）中每个字的高低字节互换（大小端转换，如 `1234H -> 3412H`），"
                "并以十六进制输出转换结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    WORDS DW 1234H, 0ABCDH, 00FFH, 5678H
    LEN   EQU 4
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

    XOR SI, SI
    MOV CX, LEN
LP:
    MOV AX, WORDS[SI]
    XCHG AL, AH
    MOV WORDS[SI], AX
    MOV BX, AX
    CALL PRINT_HEX16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP LP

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
                "1. 16 位 8086 没有 `BSWAP`，一条 `XCHG AL, AH` 即可完成单字高低字节交换，输出 `3412 CDAB FF00 7856`。"
            ),
        },
        {
            "id": "ch5_mul_32x16_display",
            "group_id": "ch5_mul_16x16_32out",
            "topic": "arithmetic_32bit",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：计算两个无符号 16 位数 `A = 50000` 与 `B = 40000` 的 32 位乘积（`DX:AX`），"
                "存入 `PROD_LO`、`PROD_HI` 并以 8 位十六进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    A       DW 50000
    B       DW 40000
    PROD_LO DW 0
    PROD_HI DW 0
    MSG     DB '50000 * 40000 (hex) = $'
    CRLF    DB 'H', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV AX, A
    MUL B                   ; DX:AX = 2,000,000,000 = 77359400H
    MOV PROD_LO, AX
    MOV PROD_HI, DX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV BX, PROD_HI
    CALL PRINT_HEX16
    MOV BX, PROD_LO
    CALL PRINT_HEX16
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
                "1. 16 位无符号乘法 `MUL B` 将 32 位乘积放于 `DX:AX`，结果 `50000 * 40000 = 2000000000 = 77359400H`。"
            ),
        },
        {
            "id": "ch5_bit_reverse_byte",
            "group_id": "ch5_reverse_bits",
            "topic": "bitwise_xlat",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将字节 `VAL = 11010010B`（`D2H`）的 8 个二进制位按位反转（变为 `01001011B` = `4BH`），"
                "以二进制形式打印反转前与反转后的结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    VAL  DB 11010010B
    M1   DB 'Before: $'
    M2   DB 0DH, 0AH, 'After : $'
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

    LEA DX, M1
    MOV AH, 09H
    INT 21H
    MOV AL, VAL
    CALL PRINT_BIN8

    MOV AL, VAL
    XOR BL, BL
    MOV CX, 8
REV_B:
    SHR AL, 1               ; 从低位逐位移入 CF
    RCL BL, 1               ; 从 CF 移入 BL 低位并左推
    LOOP REV_B
    MOV VAL, BL

    LEA DX, M2
    MOV AH, 09H
    INT 21H
    MOV AL, VAL
    CALL PRINT_BIN8

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_BIN8 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    MOV BL, AL
    MOV CX, 8
PB_LP:
    SHL BL, 1
    MOV DL, '0'
    ADC DL, 0
    MOV AH, 02H
    INT 21H
    LOOP PB_LP
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_BIN8 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. `SHR AL, 1` 配合带进位循环左移 `RCL BL, 1` 循环 8 次即实现 8 位按位反转；`PRINT_BIN8` 用 `MOV DL, '0' / ADC DL, 0` 无分支打印 `'0'`/`'1'`。"
            ),
        },
        {
            "id": "ch5_check_sorted_array",
            "group_id": "ch5_is_sorted",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：判断带符号字数组 `ARR`（6 个元素）是否已按非降序排列，"
                "若是输出 `Sorted`，否则输出 `Not sorted`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR  DW -10, -2, 0, 5, 5, 19
    LEN  EQU 6
    M_OK DB 'Sorted', 0DH, 0AH, '$'
    M_NO DB 'Not sorted', 0DH, 0AH, '$'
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
    MOV CX, LEN - 1
CHK_LP:
    MOV AX, ARR[SI]
    CMP AX, ARR[SI+2]
    JG  NOT_SORTED
    ADD SI, 2
    LOOP CHK_LP

    LEA DX, M_OK
    JMP SHOW
NOT_SORTED:
    LEA DX, M_NO
SHOW:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 依次比较相邻两项 `ARR[i]` 与 `ARR[i+1]`，一旦出现 `ARR[i] > ARR[i+1]`（有符号 `JG`）立即判定无序。"
            ),
        },
        {
            "id": "ch5_str_to_upper_com",
            "group_id": "ch5_upper_com",
            "topic": "string_ops",
            "source_refs": ["pdf_labs_2_1_to_2_4.md"],
            "instruction": (
                "用 16 位 DOS COM 格式（.model tiny / org 100h）编写程序：输入一行字符串，将所有小写字母转为大写并输出。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
    JMP START

INBUF  DB 81, 0, 81 DUP(0)
PROMPT DB 'Enter text: $'
OUTMSG DB 0DH, 0AH, 'UPPER: $'
CRLF   DB 0DH, 0AH, '$'

START:
    PUSH CS
    POP DS

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    LEA DX, INBUF
    MOV AH, 0AH
    INT 21H

    XOR CX, CX
    MOV CL, INBUF+1
    LEA SI, INBUF+2
    JCXZ FINISH
UP_LP:
    MOV AL, [SI]
    CMP AL, 'a'
    JB  UP_NXT
    CMP AL, 'z'
    JA  UP_NXT
    SUB BYTE PTR [SI], 20H
UP_NXT:
    INC SI
    LOOP UP_LP

FINISH:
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
    END START""",
            "explanation": (
                "1. 仅对 `'a'..'z'` 范围内的字节减去 `20H` 转为大写，其余字符保持不变。"
            ),
        },
    ]
