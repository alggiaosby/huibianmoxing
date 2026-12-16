# scripts/dataset_parts/part4_jwasm_bugfix_pairs.py
"""
真实 JWasm 报错自修复训练样本（18 种小模型写 8086 汇编最容易犯的经典错误）。
每条样本在生成数据集时都会用本机 tools/JWASM.EXE 实时编译 buggy_code，抓取真实 JWasm 报错信息，
构造与 app/main_gui.py「根据报错自动修复」完全一致的 Prompt -> 修复后 0 错误 8086 代码！
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "app"))
from asm_checker import check_asm_with_jwasm  # noqa: E402


RAW_BUGFIX_CASES = [
    {
        "id": "fix_01_32bit_regs",
        "group_id": "bugfix_32bit_regs",
        "orig_question": "求无符号字数组 ARR（5 个元素）之和并存入 TOTAL（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    ARR   DW 10, 20, 30, 40, 50
    TOTAL DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    XOR EAX, EAX
    XOR ESI, ESI
    MOV CX, 5
LP:
    ADD AX, ARR[ESI]
    ADD ESI, 2
    LOOP LP
    MOV TOTAL, AX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    ARR   DW 10, 20, 30, 40, 50
    TOTAL DW 0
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
    MOV CX, 5
LP:
    ADD AX, ARR[SI]
    ADD SI, 2
    LOOP LP
    MOV TOTAL, AX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. `.8086` 16 位实模式禁止使用 32 位寄存器 `EAX` 和 `ESI`。\n2. 已全部替换为 16 位寄存器 `AX` 和 `SI`，通过 JWasm 零错误汇编。",
    },
    {
        "id": "fix_02_illegal_indirect_cx",
        "group_id": "bugfix_indirect_reg",
        "orig_question": "遍历字节数组 BUF 并全部加 1（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    BUF DB 1, 2, 3, 4, 5
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    LEA CX, BUF
    MOV DX, 5
LP:
    INC BYTE PTR [CX]
    INC CX
    DEC DX
    JNZ LP
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    BUF DB 1, 2, 3, 4, 5
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    LEA BX, BUF
    MOV CX, 5
LP:
    INC BYTE PTR [BX]
    INC BX
    LOOP LP
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 8086 寄存器间接寻址仅允许 `BX`、`BP`、`SI`、`DI`，`[CX]` 非法。\n2. 改为 `BX` 作为指针、`CX` 作为 `LOOP` 计数器即可零错误汇编。",
    },
    {
        "id": "fix_03_shift_imm4",
        "group_id": "bugfix_shift_cl",
        "orig_question": "将 AL 高 4 位右移到低 4 位并转为十六进制 ASCII 字符输出（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    VAL DB 5AH
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AL, VAL
    SHR AL, 4
    ADD AL, '0'
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    VAL DB 5AH
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AL, VAL
    MOV CL, 4
    SHR AL, CL
    ADD AL, '0'
    CMP AL, '9'
    JBE OUT_CH
    ADD AL, 7
OUT_CH:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 纯 8086 处理器不支持 `SHR AL, 4` 这类大于 1 的立即数移位（需 80186+）。\n2. 改为先 `MOV CL, 4` 再 `SHR AL, CL`，并补充了 `A~F` 加 7 的十六进制转换。",
    },
    {
        "id": "fix_04_mov_ds_imm",
        "group_id": "bugfix_seg_imm",
        "orig_question": "显示字符串 Hello 8086（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    MSG DB 'Hello 8086!', 0DH, 0AH, '$'
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV DS, DATA
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    MSG DB 'Hello 8086!', 0DH, 0AH, '$'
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
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 8086 不允许将段地址立即数直接送入段寄存器（`MOV DS, DATA` 非法）。\n2. 改为通过通用寄存器中转：`MOV AX, DATA` / `MOV DS, AX`。",
    },
    {
        "id": "fix_05_mem_to_mem",
        "group_id": "bugfix_mem2mem",
        "orig_question": "将字变量 SRC 复制到 DST 并在其中交换 A 和 B（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    SRC DW 100
    DST DW 0
    A   DW 10
    B   DW 20
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV DST, SRC
    XCHG A, B
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    SRC DW 100
    DST DW 0
    A   DW 10
    B   DW 20
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AX, SRC
    MOV DST, AX
    MOV AX, A
    XCHG AX, B
    MOV A, AX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 8086 的 `MOV` 和 `XCHG` 均不允许两个操作数同时为内存单元。\n2. 通过 `AX` 中转拆分为寄存器-内存传送与交换。",
    },
    {
        "id": "fix_06_ptr_size_ambiguous",
        "group_id": "bugfix_ptr_ambiguous",
        "orig_question": "把字节数组 BUF 的前 5 个字节各自加 1 并把当前单元清零（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    BUF DB 1, 2, 3, 4, 5
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    LEA SI, BUF
    MOV CX, 5
LP:
    INC [SI]
    ADD [SI], 1
    INC SI
    LOOP LP
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    BUF DB 1, 2, 3, 4, 5
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    LEA SI, BUF
    MOV CX, 5
LP:
    INC BYTE PTR [SI]
    ADD BYTE PTR [SI], 1
    INC SI
    LOOP LP
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 对间接寻址内存单元执行 `INC [SI]` 或 `ADD [SI], 1` 时，汇编器无法确定操作宽度是字节还是字。\n2. 显式添加 `BYTE PTR`（字操作则加 `WORD PTR`）消除歧义。",
    },
    {
        "id": "fix_07_div_immediate",
        "group_id": "bugfix_div_imm",
        "orig_question": "把 AX 中的数除以 10 求商和余数（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    NUM  DW 123
    QUOT DW 0
    REM  DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AX, NUM
    XOR DX, DX
    DIV 10
    MOV QUOT, AX
    MOV REM, DX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    NUM  DW 123
    QUOT DW 0
    REM  DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AX, NUM
    XOR DX, DX
    MOV BX, 10
    DIV BX
    MOV QUOT, AX
    MOV REM, DX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 8086 的 `MUL`/`IMUL`/`DIV`/`IDIV` 均不允许使用立即数作操作数（`DIV 10` 非法）。\n2. 将除数 10 先装入寄存器 `BX` 再执行 `DIV BX`。",
    },
    {
        "id": "fix_08_push_immediate",
        "group_id": "bugfix_push_imm",
        "orig_question": "通过堆栈向子程序传入常数 5 并返回其两倍（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    RES DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    PUSH 5
    CALL DOUBLE_IT
    MOV RES, AX
    MOV AX, 4C00H
    INT 21H
DOUBLE_IT PROC NEAR
    PUSH BP
    MOV BP, SP
    MOV AX, [BP+4]
    SHL AX, 1
    POP BP
    RET 2
DOUBLE_IT ENDP
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    RES DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AX, 5
    PUSH AX
    CALL DOUBLE_IT
    MOV RES, AX
    MOV AX, 4C00H
    INT 21H
DOUBLE_IT PROC NEAR
    PUSH BP
    MOV BP, SP
    MOV AX, [BP+4]
    SHL AX, 1
    POP BP
    RET 2
DOUBLE_IT ENDP
CODE ENDS
    END START""",
        "explanation": "1. 8086 处理器不支持 `PUSH 立即数`（80186 起才支持）。\n2. 改为先 `MOV AX, 5` 再 `PUSH AX`。",
    },
    {
        "id": "fix_09_macro_missing_local",
        "group_id": "bugfix_macro_local",
        "orig_question": "定义求绝对值宏 ABS_W 并在主程序中调用两次（16 位 EXE）。",
        "buggy_code": """.8086
ABS_W MACRO V
    CMP V, 0
    JGE DONE_ABS
    NEG V
DONE_ABS:
ENDM

DATA SEGMENT
    X DW -10
    Y DW -25
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    ABS_W X
    ABS_W Y
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
ABS_W MACRO V
    LOCAL DONE_ABS
    CMP V, 0
    JGE DONE_ABS
    NEG V
DONE_ABS:
ENDM

DATA SEGMENT
    X DW -10
    Y DW -25
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    ABS_W X
    ABS_W Y
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 宏体内的标号 `DONE_ABS` 在展开两次时发生符号重定义。\n2. 在宏体第一行添加 `LOCAL DONE_ABS`，汇编器会为每次展开自动生成唯一内部标号。",
    },
    {
        "id": "fix_10_type_mismatch_mov",
        "group_id": "bugfix_operand_size",
        "orig_question": "读取字数组首字节和字节数组前两字节到寄存器（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    B_ARR DB 10H, 20H
    W_VAR DW 1234H
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AX, B_ARR
    MOV AL, W_VAR
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    B_ARR DB 10H, 20H
    W_VAR DW 1234H
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AX, WORD PTR B_ARR
    MOV AL, BYTE PTR W_VAR
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. `B_ARR` 为字节变量（`DB`）、`W_VAR` 为字变量（`DW`），跨类型传送会报操作数大小不匹配。\n2. 使用 `WORD PTR` 与 `BYTE PTR` 显式类型转换即可通过。",
    },
    {
        "id": "fix_11_illegal_base_combo",
        "group_id": "bugfix_addr_combo",
        "orig_question": "使用合法的基址变址寻址访问字节数组元素（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    ARR DB 10, 20, 30, 40
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV SI, 1
    MOV DI, 2
    MOV AL, ARR[SI+DI]
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    ARR DB 10, 20, 30, 40
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV BX, 1
    MOV SI, 2
    MOV AL, ARR[BX+SI]
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 8086 基址变址寻址必须是一个基址寄存器（`BX/BP`）加一个变址寄存器（`SI/DI`），`[SI+DI]` 和 `[BX+BP]` 均非法。\n2. 将 `SI+DI` 改为 `BX+SI`。",
    },
    {
        "id": "fix_12_cmp_mem_mem",
        "group_id": "bugfix_cmp_mem",
        "orig_question": "比较两个字变量 X 与 Y，将较大者存入 MAXV（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    X    DW 30
    Y    DW 50
    MAXV DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    CMP X, Y
    JGE USE_X
    MOV AX, Y
    JMP SAVE
USE_X:
    MOV AX, X
SAVE:
    MOV MAXV, AX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    X    DW 30
    Y    DW 50
    MAXV DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AX, X
    CMP AX, Y
    JGE SAVE
    MOV AX, Y
SAVE:
    MOV MAXV, AX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. `CMP` 指令不允许两个内存操作数直接比较（`CMP X, Y` 非法）。\n2. 先 `MOV AX, X` 再 `CMP AX, Y`，同时简化了分支结构。",
    },
    {
        "id": "fix_13_mov_ds_es",
        "group_id": "bugfix_seg_to_seg",
        "orig_question": "初始化 DS 与 ES 均指向 DATA 段（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    S1 DB 'ABC$'
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV ES, DS
    LEA DX, S1
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    S1 DB 'ABC$'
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
    LEA DX, S1
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 8086 禁止段寄存器之间直接 `MOV`（`MOV ES, DS` 非法）。\n2. 改为 `MOV ES, AX`（或 `PUSH DS / POP ES`）。",
    },
    {
        "id": "fix_14_in_port_gt255",
        "group_id": "bugfix_io_port_dx",
        "orig_question": "从 16 位端口地址 379H 读取打印机状态字节到 AL（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    STAT DB 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    IN AL, 379H
    MOV STAT, AL
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    STAT DB 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV DX, 379H
    IN AL, DX
    MOV STAT, AL
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. `IN`/`OUT` 指令直接写立即数端口号仅限 `00H~FFH`（8 位）；端口号 `>= 256`（如 `379H`）必须先送入 `DX` 再执行 `IN AL, DX`。",
    },
    {
        "id": "fix_15_missing_end_label",
        "group_id": "bugfix_missing_endp",
        "orig_question": "调用子程序 PRINT_HI 输出问候语（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    MSG DB 'Hi!', 0DH, 0AH, '$'
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    CALL PRINT_HI
    MOV AX, 4C00H
    INT 21H

PRINT_HI PROC NEAR
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    RET
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    MSG DB 'Hi!', 0DH, 0AH, '$'
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    CALL PRINT_HI
    MOV AX, 4C00H
    INT 21H

PRINT_HI PROC NEAR
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    RET
PRINT_HI ENDP
CODE ENDS
    END START""",
        "explanation": "1. 过程定义 `PRINT_HI PROC NEAR` 缺少配对的 `PRINT_HI ENDP`，导致段关闭报错。\n2. 补齐 `PRINT_HI ENDP` 即可通过汇编。",
    },
    {
        "id": "fix_16_loop_out_of_range",
        "group_id": "bugfix_loop_range",
        "orig_question": "在循环体超过 127 字节时修复 LOOP 跳转超界错误（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    MSG DB 'OK', 0DH, 0AH, '$'
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV CX, 3
BIG_LOOP:
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    REPT 140
        NOP
    ENDM
    LOOP BIG_LOOP
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    MSG DB 'OK', 0DH, 0AH, '$'
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV CX, 3
BIG_LOOP:
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    REPT 140
        NOP
    ENDM
    DEC CX
    JZ  LOOP_DONE
    JMP BIG_LOOP
LOOP_DONE:
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 8086 的 `LOOP` 与条件转移指令只能做 8 位短转移（-128~+127 字节），循环体过长时会触发 jump out of range 错误。\n2. 替换为 `DEC CX / JZ LOOP_DONE / JMP BIG_LOOP`（近转移 ±32KB）即可彻底解决。",
    },
    {
        "id": "fix_17_imul_3op_186",
        "group_id": "bugfix_imul_8086",
        "orig_question": "计算带符号字 X 乘 10 存入 Y（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    X DW -15
    Y DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    IMUL AX, X, 10
    MOV Y, AX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    X DW -15
    Y DW 0
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    MOV AX, X
    MOV BX, 10
    IMUL BX
    MOV Y, AX
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. 三操作数 `IMUL AX, X, 10` 属于 80186+ 指令，在 `.8086` 模式下非法。\n2. 改为 8086 单操作数 `MOV AX, X / MOV BX, 10 / IMUL BX`。",
    },
    {
        "id": "fix_18_lea_reg_invalid",
        "group_id": "bugfix_lea_src",
        "orig_question": "将数组首地址和下标相加得到元素指针并读取首元素（16 位 EXE）。",
        "buggy_code": """.8086
DATA SEGMENT
    ARR DB 'A', 'B', 'C'
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    LEA BX, AX
    MOV DL, ARR[BX]
    MOV AH, 02H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "fixed_code": """.8086
DATA SEGMENT
    ARR DB 'A', 'B', 'C'
DATA ENDS
STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX
    LEA BX, ARR
    MOV DL, [BX]
    MOV AH, 02H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
        "explanation": "1. `LEA` 的源操作数必须是存储器操作数，不能是寄存器（`LEA BX, AX` 非法）。\n2. 改为 `LEA BX, ARR` 取数组有效地址并通过 `[BX]` 间接读取。",
    },
]


def get_samples():
    jwasm = ROOT / "tools" / "JWASM.EXE"
    samples = []
    for c in RAW_BUGFIX_CASES:
        chk = check_asm_with_jwasm(c["buggy_code"], jwasm)
        if chk["ok"]:
            raise RuntimeError(f"Bugfix case {c['id']} unexpectedly assembled without error!")
        prompt = (
            f"【原实验题目】\n{c['orig_question']}\n\n"
            f"【上一次生成的 8086 汇编代码】\n```asm\n{c['buggy_code'].strip()}\n```\n\n"
            f"【JWasm 汇编器报错信息】\n{chk['message']}\n\n"
            "请精准修复上述汇编错误，输出修正后的完整、可直接被 JWasm 零错误汇编的 ```asm 代码，并简述修改点。"
        )
        samples.append({
            "id": c["id"],
            "group_id": c["group_id"],
            "topic": "jwasm_bugfix",
            "source_refs": ["tools/JWASM.EXE"],
            "instruction": prompt,
            "reference_code": c["fixed_code"].strip(),
            "explanation": c["explanation"],
            "skip_rag": True,
        })
    return samples
