# scripts/dataset_parts/part2_course_examples.py
"""
源自课程课件（汇编0929/1013/1027/1117/1124/第五章2.ppt）的经典例题与扩展编程题：
寻址方式、多精度算术、带符号表达式、BCD 调整、分支跳跃表、逻辑尺、循环与数组、排序查找、进制转换、位运算与查表。
"""


def get_samples():
    return [
        # ==================== 第三章：寻址方式与字符串输出 ====================
        {
            "id": "ch3_addr_indirect_str",
            "group_id": "ch3_happy_new_year",
            "topic": "addressing_modes",
            "source_refs": ["汇编0929.pptx#幻灯片15-17"],
            "instruction": (
                "根据课件《汇编0929.pptx》例题：在数据段定义字符串 `HAPPY NEW YEAR!`，"
                "使用寄存器间接寻址（`[BX]`）结合 `LOOP` 循环逐字符显示该字符串（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    STRING DB 'HAPPY NEW YEAR!', 0DH, 0AH
    COUNT  DW 17
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV CX, COUNT
    MOV BX, OFFSET STRING
NEXT:
    MOV DL, [BX]
    MOV AH, 02H
    INT 21H
    INC BX
    LOOP NEXT

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 8086 寄存器间接寻址只允许使用 `BX/BP/SI/DI`，此处以 `BX` 指向 `STRING` 偏移地址，`[BX]` 默认访问 `DS` 段。\n"
                "2. 每次循环通过 `INT 21H` 02H 显示一字节并 `INC BX`，循环 `COUNT=17` 次完成输出。"
            ),
        },
        {
            "id": "ch3_addr_indexed_str",
            "group_id": "ch3_happy_new_year",
            "topic": "addressing_modes",
            "source_refs": ["汇编0929.pptx#幻灯片16-17"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE），使用寄存器相对寻址 `STRING[SI]` 逐字符显示 "
                "`HAPPY NEW YEAR!`，再用 DOS `INT 21H` 09H 号功能重新显示一次。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    STRING DB 'HAPPY NEW YEAR!', 0DH, 0AH, '$'
    COUNT  DW 17
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    ; 方式 1: 寄存器相对寻址逐字符显示
    MOV CX, COUNT
    XOR SI, SI
NEXT_CH:
    MOV DL, STRING[SI]
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP NEXT_CH

    ; 方式 2: DOS 09H 整串显示
    LEA DX, STRING
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 演示了课件中两种常用方式：寄存器相对寻址 `STRING[SI]` 逐字符输出，以及以 `'$'` 结尾的 `INT 21H` 09H 整串输出。\n"
                "2. 注意 `COUNT=17` 不包含末尾 `'$'`，避免把 `'$'` 打在屏幕上。"
            ),
        },

        # ==================== 第三章：多精度算术、带符号运算、BCD ====================
        {
            "id": "ch3_double_prec_expr",
            "group_id": "ch3_32bit_addsub",
            "topic": "arithmetic_32bit",
            "source_refs": ["汇编1013.ppt#节选10"],
            "instruction": (
                "根据课件《汇编1013.ppt》例题：`x`、`y`、`z` 均为 32 位双精度数，低字与高字分别存放在 "
                "`X, X+2`、`Y, Y+2`、`Z, Z+2` 单元中。编写 8086 汇编程序计算 `w = x + y + 24 - z`，"
                "结果存入 `W, W+2` 并以 8 位十六进制显示出来（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    X    DW 5678H, 0001H    ; x = 00015678H
    Y    DW 0ABCDH, 0002H   ; y = 0002ABCDH
    Z    DW 1000H, 0001H    ; z = 00011000H
    W    DW 2 DUP(0)
    MSG  DB 'W = $'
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

    MOV AX, X
    MOV DX, X+2
    ADD AX, Y
    ADC DX, Y+2             ; DX:AX = x + y
    ADD AX, 24
    ADC DX, 0               ; DX:AX = x + y + 24
    SUB AX, Z
    SBB DX, Z+2             ; DX:AX = x + y + 24 - z
    MOV W, AX
    MOV W+2, DX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV BX, W+2
    CALL PRINT_HEX16
    MOV BX, W
    CALL PRINT_HEX16
    MOV DL, 'H'
    MOV AH, 02H
    INT 21H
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
PH_LP:
    MOV CL, 4
    ROL BX, CL
    MOV AL, BL
    AND AL, 0FH
    ADD AL, 30H
    CMP AL, 3AH
    JL  PH_OUT
    ADD AL, 7
PH_OUT:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    DEC CH
    JNZ PH_LP
    POP DX
    POP CX
    POP AX
    RET
PRINT_HEX16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 16 位 8086 处理 32 位加减法必须低字用 `ADD`/`SUB`、高字紧跟带进位/借位的 `ADC`/`SBB`，中间不能插入破坏 `CF` 的指令。\n"
                "2. 输出时先打印高字 `W+2`，再打印低字 `W`，结果应为 `0002F25DH`。"
            ),
        },
        {
            "id": "ch3_signed_formula_idiv",
            "group_id": "ch3_signed_idiv",
            "topic": "arithmetic_signed",
            "source_refs": ["汇编1013.ppt#节选13"],
            "instruction": (
                "根据课件《汇编1013.ppt》例题：`x, y, z, v` 均为 16 位带符号数，"
                "编写 8086 汇编程序计算 `(v - (x * y + z - 540)) / x`，商存入 `QUOT`，余数存入 `REM`，"
                "并以十六进制输出商和余数（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    X    DW 10
    Y    DW 60
    Z    DW 40
    V    DW 1000
    QUOT DW ?
    REM  DW ?
    M_Q  DB 'Quotient (hex) = $'
    M_R  DB 0DH, 0AH, 'Remainder(hex) = $'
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

    MOV AX, X
    IMUL Y                  ; DX:AX = x * y
    MOV CX, AX
    MOV BX, DX              ; BX:CX = x * y

    MOV AX, Z
    CWD                     ; 符号扩展至 DX:AX
    ADD CX, AX
    ADC BX, DX              ; BX:CX = x * y + z

    SUB CX, 540
    SBB BX, 0               ; BX:CX = x * y + z - 540

    MOV AX, V
    CWD
    SUB AX, CX
    SBB DX, BX              ; DX:AX = v - (x * y + z - 540)

    IDIV X                  ; AX = 商, DX = 余数
    MOV QUOT, AX
    MOV REM, DX

    LEA DX, M_Q
    MOV AH, 09H
    INT 21H
    MOV BX, QUOT
    CALL SHOW_HEX16

    LEA DX, M_R
    MOV AH, 09H
    INT 21H
    MOV BX, REM
    CALL SHOW_HEX16

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

SHOW_HEX16 PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV CH, 4
SH_LP:
    MOV CL, 4
    ROL BX, CL
    MOV AL, BL
    AND AL, 0FH
    ADD AL, '0'
    CMP AL, '9'
    JBE SH_P
    ADD AL, 7
SH_P:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    DEC CH
    JNZ SH_LP
    POP DX
    POP CX
    POP AX
    RET
SHOW_HEX16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 16 位带符号乘法 `IMUL Y` 产生 32 位结果 `DX:AX`，因此将 16 位有符号数 `Z`、`V` 参与运算前必须执行 `CWD` 符号扩展到 `DX`。\n"
                "2. `IDIV X` 的隐含被除数为 `DX:AX`，商在 `AX`、余数在 `DX`；示例数据 `(1000-(600+40-540))/10 = 90 = 005AH`，余数 `0`。"
            ),
        },
        {
            "id": "ch3_bcd_daa_das",
            "group_id": "ch3_packed_bcd",
            "topic": "arithmetic_bcd",
            "source_refs": ["汇编1013.ppt#节选17-18"],
            "instruction": (
                "根据课件《汇编1013.ppt》压缩 BCD 调整例题：`BCD1` 存 `34H, 18H`（表示 1834），"
                "`BCD2` 存 `89H, 27H`（表示 2789）。用 `ADD`/`ADC`/`DAA` 计算 `BCD1 + BCD2` 存入 `SUM_BCD`，"
                "用 `SUB`/`SBB`/`DAS` 计算 `BCD1 - BCD2` 存入 `DIF_BCD`，并输出两者的 BCD 十六进制形式。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BCD1    DB 34H, 18H       ; (1834)BCD
    BCD2    DB 89H, 27H       ; (2789)BCD
    SUM_BCD DB 2 DUP(0)       ; 期望 23H, 46H -> 4623
    DIF_BCD DB 2 DUP(0)       ; 期望 45H, 90H -> 9045 (-955的补码BCD)
    M_ADD   DB 'BCD1 + BCD2 = $'
    M_SUB   DB 0DH, 0AH, 'BCD1 - BCD2 = $'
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

    ; (1) 压缩 BCD 加法
    MOV AL, BCD1
    ADD AL, BCD2
    DAA
    MOV SUM_BCD, AL

    MOV AL, BCD1+1
    ADC AL, BCD2+1
    DAA
    MOV SUM_BCD+1, AL

    ; (2) 压缩 BCD 减法
    MOV AL, BCD1
    SUB AL, BCD2
    DAS
    MOV DIF_BCD, AL

    MOV AL, BCD1+1
    SBB AL, BCD2+1
    DAS
    MOV DIF_BCD+1, AL

    LEA DX, M_ADD
    MOV AH, 09H
    INT 21H
    MOV AL, SUM_BCD+1
    CALL OUT_BCD_BYTE
    MOV AL, SUM_BCD
    CALL OUT_BCD_BYTE

    LEA DX, M_SUB
    MOV AH, 09H
    INT 21H
    MOV AL, DIF_BCD+1
    CALL OUT_BCD_BYTE
    MOV AL, DIF_BCD
    CALL OUT_BCD_BYTE

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    MOV AX, 4C00H
    INT 21H

OUT_BCD_BYTE PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV AH, AL
    MOV CL, 4
    SHR AL, CL
    ADD AL, '0'
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    MOV AL, AH
    AND AL, 0FH
    ADD AL, '0'
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    POP DX
    POP CX
    POP AX
    RET
OUT_BCD_BYTE ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. `DAA`/`DAS` 仅对 `AL` 生效，且必须紧跟在 `ADD`/`ADC` 或 `SUB`/`SBB` 之后执行，以同时更新 `CF` 供高字节运算使用。\n"
                "2. 输出为 `4623` 与 `9045`（十进制 10000 补码表示 `-955`），与课件完全一致。"
            ),
        },
        {
            "id": "ch3_unpacked_bcd_add",
            "group_id": "ch3_unpacked_bcd",
            "topic": "arithmetic_bcd",
            "source_refs": ["汇编1013.ppt#节选13"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入两个一位十进制数字字符（`'0'..'9'`），"
                "利用非压缩 BCD 调整指令 `AAA` 计算两数之和并输出两位十进制结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    P1   DB 'First digit (0-9): $'
    P2   DB 0DH, 0AH, 'Second digit (0-9): $'
    MRES DB 0DH, 0AH, 'Sum = $'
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
    MOV BL, AL

    LEA DX, P2
    MOV AH, 09H
    INT 21H
    MOV AH, 01H
    INT 21H

    XOR AH, AH
    ADD AL, BL
    AAA                     ; AH = 进位(十位), AL = 个位 (均为 0..9)
    OR  AX, 3030H           ; 转为 ASCII 码
    MOV BX, AX

    LEA DX, MRES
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
                "1. 两位 ASCII 数字相加前先将 `AH` 清零，执行 `ADD AL, BL` 后紧跟 `AAA`，会自动将十位进位送入 `AH`、个位保留在 `AL` 且清零高半字节。\n"
                "2. 执行 `OR AX, 3030H` 即可一步转回两位 ASCII 字符输出。"
            ),
        },

        # ==================== 第三章 & 第五章：条件转移、分支与跳跃表 ====================
        {
            "id": "ch3_ex364_abs_diff",
            "group_id": "ch3_abs_diff_overflow",
            "topic": "branching",
            "source_refs": ["汇编1027.ppt#节选13"],
            "instruction": (
                "根据课件《汇编1027.ppt》例 3.64 编写完整 8086 程序（16 位 EXE）："
                "带符号字变量 `X`、`Y`，若 `X > 50` 显示 `TOO HIGH`；否则计算 `X - Y`，若发生有符号溢出显示 `OVERFLOW`，"
                "否则将 `|X - Y|` 存入 `RESULT` 并用十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    X       DW 20
    Y       DW 45
    RESULT  DW 0
    M_HIGH  DB 'TOO HIGH', 0DH, 0AH, '$'
    M_OVF   DB 'OVERFLOW', 0DH, 0AH, '$'
    M_RES   DB '|X - Y| = $'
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

    MOV AX, X
    CMP AX, 50
    JG  TOO_HIGH
    SUB AX, Y
    JO  OVERFLOW
    JNS NONNEG
    NEG AX
NONNEG:
    MOV RESULT, AX
    LEA DX, M_RES
    MOV AH, 09H
    INT 21H
    MOV AX, RESULT
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    JMP EXIT_P

TOO_HIGH:
    LEA DX, M_HIGH
    MOV AH, 09H
    INT 21H
    JMP EXIT_P

OVERFLOW:
    LEA DX, M_OVF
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
                "1. 带符号比较使用 `JG`（大于），减法溢出检查 `OF=1` 使用 `JO`，符号判断使用 `JNS`（`SF=0` 则非负，否则 `NEG AX` 取相反数）。\n"
                "2. 示例 `X=20, Y=45` 计算得 `|20-45|=25`。"
            ),
        },
        {
            "id": "ch3_ex365_cmp_double",
            "group_id": "ch3_double_compare",
            "topic": "branching",
            "source_refs": ["汇编1027.ppt#节选13"],
            "instruction": (
                "根据课件《汇编1027.ppt》例 3.65：`alpha` 和 `beta` 是两个 32 位带符号双精度数，"
                "分别存于 `DX:AX` 和 `BX:CX` 中。编写 8086 汇编程序比较两者大小，若 `alpha > beta` 输出 `ALPHA > BETA`，否则输出 `ALPHA <= BETA`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ALPHA_LO DW 0FFFFH
    ALPHA_HI DW 0001H
    BETA_LO  DW 0005H
    BETA_HI  DW 0001H
    MSG_GT   DB 'ALPHA > BETA', 0DH, 0AH, '$'
    MSG_LE   DB 'ALPHA <= BETA', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV AX, ALPHA_LO
    MOV DX, ALPHA_HI
    MOV CX, BETA_LO
    MOV BX, BETA_HI

    CMP DX, BX              ; 高字按带符号数比较
    JG  IS_GT
    JL  IS_LE
    CMP AX, CX              ; 高字相等时低字必须按无符号数比较!
    JA  IS_GT
IS_LE:
    LEA DX, MSG_LE
    MOV AH, 09H
    INT 21H
    JMP DONE
IS_GT:
    LEA DX, MSG_GT
    MOV AH, 09H
    INT 21H
DONE:
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 核心考点：32 位带符号数比较时，高 16 位含符号位应使用 `JG`/`JL`；高字相等时，低 16 位是补码的数值低部，必须使用无符号跳转 `JA`。\n"
                "2. 例如 `0001FFFFH` 大于 `00010005H`，若低字误用 `JG` 会把 `FFFFH` 当负数判错。"
            ),
        },
        {
            "id": "ch5_logic_ruler",
            "group_id": "ch5_logic_ruler",
            "topic": "branching",
            "source_refs": ["第五章2.ppt#节选17"],
            "instruction": (
                "根据课件《第五章2.ppt》逻辑尺例题：数组 `X` 与 `Y` 各含 10 个字元素，按逻辑尺 `00DCH`（低位先移出，`0` 做加法 `x+y`，`1` 做减法 `x-y`）"
                "计算数组 `Z`，并用十六进制依次打印 `Z` 的 10 个元素（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    X          DW 10, 20, 30, 40, 50, 60, 70, 80, 90, 100
    Y          DW  1,  2,  3,  4,  5,  6,  7,  8,  9,  10
    Z          DW 10 DUP(0)
    LOGIC_RULE DW 00DCH       ; 二进制 00 1101 1100 (从bit0到bit9)
    CRLF       DB 0DH, 0AH, '$'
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
    MOV DX, LOGIC_RULE
CALC_LP:
    MOV AX, X[BX]
    SHR DX, 1
    JC  DO_SUB
    ADD AX, Y[BX]
    JMP SAVE_Z
DO_SUB:
    SUB AX, Y[BX]
SAVE_Z:
    MOV Z[BX], AX
    ADD BX, 2
    LOOP CALC_LP

    ; 打印 Z 数组
    XOR SI, SI
    MOV CX, 10
OUT_LP:
    MOV BX, Z[SI]
    CALL PRINT_HEX16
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

PRINT_HEX16 PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    MOV CH, 4
PH1:
    MOV CL, 4
    ROL BX, CL
    MOV AL, BL
    AND AL, 0FH
    ADD AL, '0'
    CMP AL, '9'
    JBE PH2
    ADD AL, 7
PH2:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    DEC CH
    JNZ PH1
    POP DX
    POP CX
    POP AX
    RET
PRINT_HEX16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 每次循环通过 `SHR DX, 1` 将逻辑尺最低位移入 `CF`，`JC` 决定执行减法还是加法，免去复杂条件表。\n"
                "2. `Z` 数组字元素以步长 2 存取并调用 `PRINT_HEX16` 输出。"
            ),
        },
        {
            "id": "ch5_jump_table_bits",
            "group_id": "ch5_jump_table",
            "topic": "branching",
            "source_refs": ["第五章2.ppt#节选21-22"],
            "instruction": (
                "根据课件《第五章2.ppt》跳跃表例题：根据 `AL` 中从低位到高位第一个为 1 的位位置（bit0~bit7），"
                "通过段内间接转移 `JMP WORD PTR [BX]` 跳转到 8 个对应分支并显示分支编号（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BRANCH_TABLE DW R0, R1, R2, R3, R4, R5, R6, R7
    TEST_VAL     DB 00010000B    ; bit4 = 1 -> 应跳转 R4
    M0 DB 'Branch 0', 0DH, 0AH, '$'
    M1 DB 'Branch 1', 0DH, 0AH, '$'
    M2 DB 'Branch 2', 0DH, 0AH, '$'
    M3 DB 'Branch 3', 0DH, 0AH, '$'
    M4 DB 'Branch 4', 0DH, 0AH, '$'
    M5 DB 'Branch 5', 0DH, 0AH, '$'
    M6 DB 'Branch 6', 0DH, 0AH, '$'
    M7 DB 'Branch 7', 0DH, 0AH, '$'
    MZ DB 'AL is zero', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV AL, TEST_VAL
    TEST AL, AL
    JZ  ALL_ZERO
    LEA BX, BRANCH_TABLE
SCAN_BIT:
    SHR AL, 1
    JNC NEXT_ENT
    JMP WORD PTR [BX]
NEXT_ENT:
    ADD BX, 2
    JMP SCAN_BIT

R0: LEA DX, M0
    JMP SHOW
R1: LEA DX, M1
    JMP SHOW
R2: LEA DX, M2
    JMP SHOW
R3: LEA DX, M3
    JMP SHOW
R4: LEA DX, M4
    JMP SHOW
R5: LEA DX, M5
    JMP SHOW
R6: LEA DX, M6
    JMP SHOW
R7: LEA DX, M7
    JMP SHOW
ALL_ZERO:
    LEA DX, MZ
SHOW:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. `BRANCH_TABLE` 存放 8 个段内近标号的 16 位偏移地址，每项 2 字节。\n"
                "2. `SHR AL, 1` 逐位检测 `CF`，遇到第一个 1 时由 `JMP WORD PTR [BX]` 间接跳转。"
            ),
        },
        {
            "id": "ch5_switch_menu",
            "group_id": "ch5_switch_case_menu",
            "topic": "branching",
            "source_refs": ["第五章2.ppt#节选23"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：提示用户输入数字 `1`~`4`，使用地址跳跃表 `JMP MENU_TAB[BX]` "
                "分派到 4 个菜单处理分支打印对应信息，输入其他字符提示 `Invalid choice!`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT   DB 'Select menu (1-4): $'
    MENU_TAB DW CASE1, CASE2, CASE3, CASE4
    MSG1     DB 0DH, 0AH, 'You chose 1: Add', 0DH, 0AH, '$'
    MSG2     DB 0DH, 0AH, 'You chose 2: Sub', 0DH, 0AH, '$'
    MSG3     DB 0DH, 0AH, 'You chose 3: Mul', 0DH, 0AH, '$'
    MSG4     DB 0DH, 0AH, 'You chose 4: Div', 0DH, 0AH, '$'
    MSG_ERR  DB 0DH, 0AH, 'Invalid choice!', 0DH, 0AH, '$'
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
    MOV AH, 01H
    INT 21H

    CMP AL, '1'
    JB  BAD_CH
    CMP AL, '4'
    JA  BAD_CH

    SUB AL, '1'
    XOR BH, BH
    MOV BL, AL
    SHL BX, 1              ; 每个表项 2 字节
    JMP MENU_TAB[BX]

CASE1:
    LEA DX, MSG1
    JMP PRINT_M
CASE2:
    LEA DX, MSG2
    JMP PRINT_M
CASE3:
    LEA DX, MSG3
    JMP PRINT_M
CASE4:
    LEA DX, MSG4
    JMP PRINT_M
BAD_CH:
    LEA DX, MSG_ERR
PRINT_M:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 先校验输入字符在 `'1'..'4'` 范围内防止越界跳转，减 `'1'` 后左移 1 位（乘 2）得到字偏移 `BX`。\n"
                "2. 通过寄存器相对间接转移 `JMP MENU_TAB[BX]` 在 O(1) 时间内分派分支。"
            ),
        },
        {
            "id": "ch5_signum_func",
            "group_id": "ch5_piecewise_sgn",
            "topic": "branching",
            "source_refs": ["汇编1027.ppt#节选13"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：实现符号函数 `Y = SGN(X)`，当带符号字变量 `X > 0` 时 `Y = 1`，"
                "`X = 0` 时 `Y = 0`，`X < 0` 时 `Y = -1`（`0FFFFH`），并将结果打印到屏幕。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    X     DW -25
    Y     DW 0
    M_POS DB 'Y = +1', 0DH, 0AH, '$'
    M_ZER DB 'Y = 0', 0DH, 0AH, '$'
    M_NEG DB 'Y = -1', 0DH, 0AH, '$'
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
    CMP AX, 0
    JG  IS_POS
    JL  IS_NEG
    MOV Y, 0
    LEA DX, M_ZER
    JMP OUT_Y
IS_POS:
    MOV Y, 1
    LEA DX, M_POS
    JMP OUT_Y
IS_NEG:
    MOV Y, -1
    LEA DX, M_NEG
OUT_Y:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 使用带符号条件转移 `JG`/`JL` 实现三分支符号函数。\n"
                "2. 在 DEBUG 中修改 `X` 内存单元可测试正、零、负三种情况。"
            ),
        },
        {
            "id": "ch5_grade_level",
            "group_id": "ch5_score_grade",
            "topic": "branching",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：在数据段中给定 8 名学生的百分制成绩数组 `SCORES`，"
                "按 `>=90:A, >=80:B, >=70:C, >=60:D, <60:F` 依次输出每个成绩对应的等级字母。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SCORES DB 95, 82, 74, 60, 58, 100, 89, 45
    N_STU  EQU 8
    MSG    DB 'Grades: $'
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

    LEA DX, MSG
    MOV AH, 09H
    INT 21H

    XOR SI, SI
    MOV CX, N_STU
G_LP:
    MOV AL, SCORES[SI]
    CMP AL, 90
    JAE GR_A
    CMP AL, 80
    JAE GR_B
    CMP AL, 70
    JAE GR_C
    CMP AL, 60
    JAE GR_D
    MOV DL, 'F'
    JMP GR_OUT
GR_A: MOV DL, 'A'
    JMP GR_OUT
GR_B: MOV DL, 'B'
    JMP GR_OUT
GR_C: MOV DL, 'C'
    JMP GR_OUT
GR_D: MOV DL, 'D'
GR_OUT:
    MOV AH, 02H
    INT 21H
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP G_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 百分制成绩为无符号字节（0~100），由高到低采用无符号大于等于跳转 `JAE` 依次判定等级。\n"
                "2. 输出为 `A B C D F A B F`。"
            ),
        },

        # ==================== 循环、数组统计与经典数论算法 ====================
        {
            "id": "ch3_ex367_array_sum",
            "group_id": "ch3_array_sum",
            "topic": "loops_arrays",
            "source_refs": ["汇编1027.ppt#节选14-15"],
            "instruction": (
                "根据课件《汇编1027.ppt》例 3.67：求首地址为 `ARRAY` 的 `M` 个无符号字元素之和，"
                "结果存入 `TOTAL` 并用十进制打印（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARRAY DW 12, 25, 38, 45, 50, 60, 70, 100
    M     DW 8
    TOTAL DW 0
    MSG   DB 'TOTAL = $'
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

    MOV CX, M
    XOR AX, AX
    XOR SI, SI
SUM_LP:
    ADD AX, ARRAY[SI]
    ADD SI, 2
    LOOP SUM_LP
    MOV TOTAL, AX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, TOTAL
    CALL PRINT_DEC
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_DEC PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR CX, CX
    MOV BX, 10
PD1:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    TEST AX, AX
    JNZ PD1
PD2:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP PD2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_DEC ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 字数组每个元素占 2 字节，指针 `SI` 每轮递增 2，循环次数 `CX=M`。\n"
                "2. 示例数组求和得 `400` 并通过 `PRINT_DEC` 输出。"
            ),
        },
        {
            "id": "ch5_array_max_min_signed",
            "group_id": "ch5_signed_max_min",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：找出带符号字数组 `ARR`（10 个元素，含正负数）中的最大值与最小值，"
                "分别存入 `MAXV` 与 `MINV`，并支持带负号十进制打印输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR   DW 15, -42, 128, 0, -9, 305, -120, 77, 19, -3
    COUNT EQU 10
    MAXV  DW ?
    MINV  DW ?
    M_MAX DB 'MAX = $'
    M_MIN DB 0DH, 0AH, 'MIN = $'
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
    MOV AX, [SI]            ; AX = 当前最大值
    MOV BX, AX              ; BX = 当前最小值
    ADD SI, 2
    MOV CX, COUNT - 1

SCAN_LP:
    MOV DX, [SI]
    CMP DX, AX
    JLE CHK_MIN
    MOV AX, DX
CHK_MIN:
    CMP DX, BX
    JGE NEXT_EL
    MOV BX, DX
NEXT_EL:
    ADD SI, 2
    LOOP SCAN_LP

    MOV MAXV, AX
    MOV MINV, BX

    LEA DX, M_MAX
    MOV AH, 09H
    INT 21H
    MOV AX, MAXV
    CALL PRINT_S16

    LEA DX, M_MIN
    MOV AH, 09H
    INT 21H
    MOV AX, MINV
    CALL PRINT_S16

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_S16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    TEST AX, AX
    JNS PS_POS
    PUSH AX
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    POP AX
    NEG AX
PS_POS:
    XOR CX, CX
    MOV BX, 10
PS_DIV:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    TEST AX, AX
    JNZ PS_DIV
PS_OUT:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP PS_OUT
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_S16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 带符号比较必须用 `JLE`/`JGE` 而非 `JBE`/`JAE`；初始化最大/最小值为首元素并循环 `COUNT-1` 次。\n"
                "2. `PRINT_S16` 先检测最高符号位（`TEST AX, AX / JNS`），为负则输出 `'-'` 并 `NEG AX` 后按无符号十进制打印。"
            ),
        },
        {
            "id": "ch5_array_pos_neg_zero",
            "group_id": "ch5_count_pos_neg",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：统计带符号字节数组 `BUF`（12 个元素）中正数、负数和零的个数，"
                "分别存入 `POS_CNT`、`NEG_CNT`、`ZERO_CNT` 并输出结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    BUF      DB 12, -5, 0, 44, -128, 0, 7, -1, 99, 0, -20, 3
    LEN      EQU 12
    POS_CNT  DB 0
    NEG_CNT  DB 0
    ZERO_CNT DB 0
    M_P      DB 'Positive = $'
    M_N      DB '  Negative = $'
    M_Z      DB '  Zero = $'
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

    LEA SI, BUF
    MOV CX, LEN
LP:
    MOV AL, [SI]
    INC SI
    TEST AL, AL
    JZ  IS_Z
    JS  IS_N
    INC POS_CNT
    JMP NXT
IS_Z:
    INC ZERO_CNT
    JMP NXT
IS_N:
    INC NEG_CNT
NXT:
    LOOP LP

    LEA DX, M_P
    MOV AH, 09H
    INT 21H
    MOV AL, POS_CNT
    CALL OUT_U8

    LEA DX, M_N
    MOV AH, 09H
    INT 21H
    MOV AL, NEG_CNT
    CALL OUT_U8

    LEA DX, M_Z
    MOV AH, 09H
    INT 21H
    MOV AL, ZERO_CNT
    CALL OUT_U8

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

OUT_U8 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH DX
    XOR AH, AH
    MOV BL, 10
    DIV BL
    MOV BH, AH
    TEST AL, AL
    JZ  O1
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
O1: MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    POP DX
    POP BX
    POP AX
    RET
OUT_U8 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 使用 `TEST AL, AL` 同时更新 `ZF` 和 `SF`（且不修改 `AL`），配合 `JZ` 与 `JS` 高效区分零、负数与正数。\n"
                "2. 示例数组统计结果为 Positive=5, Negative=4, Zero=3。"
            ),
        },
        {
            "id": "ch5_fibonacci_15",
            "group_id": "ch5_fibonacci",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：计算斐波那契数列前 15 项（1, 1, 2, 3, 5, ...），"
                "存入字数组 `FIB` 并以空格分隔十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    FIB  DW 15 DUP(0)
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

    MOV FIB[0], 1
    MOV FIB[2], 1
    MOV SI, 4
    MOV CX, 13
GEN_FIB:
    MOV AX, FIB[SI-4]
    ADD AX, FIB[SI-2]
    MOV FIB[SI], AX
    ADD SI, 2
    LOOP GEN_FIB

    XOR SI, SI
    MOV CX, 15
OUT_FIB:
    MOV AX, FIB[SI]
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP OUT_FIB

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
                "1. 字数组 `FIB` 前两项置 1，利用寄存器相对寻址 `FIB[SI-4]` 与 `FIB[SI-2]` 递推后续 13 项（第 15 项为 610，远小于 65535 无溢出）。"
            ),
        },
        {
            "id": "ch5_mul_table_9x9",
            "group_id": "ch5_mul_table",
            "topic": "loops_arrays",
            "source_refs": ["汇编1027.ppt#节选15"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：使用双重循环在 DOSBox 屏幕输出下三角九九乘法表（如 `1*1=1` ... `9*9=81`）。"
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

    MOV BL, 1               ; 行 i = 1..9
ROW_LP:
    MOV BH, 1               ; 列 j = 1..i
COL_LP:
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    MOV DL, '*'
    MOV AH, 02H
    INT 21H
    MOV DL, BL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    MOV DL, '='
    MOV AH, 02H
    INT 21H

    MOV AL, BL
    MUL BH                  ; AX = i * j (1..81)
    CALL PRINT_2D
    MOV DL, ' '
    MOV AH, 02H
    INT 21H

    INC BH
    CMP BH, BL
    JBE COL_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    INC BL
    CMP BL, 9
    JBE ROW_LP

    MOV AX, 4C00H
    INT 21H

PRINT_2D PROC NEAR
    PUSH AX
    PUSH BX
    PUSH DX
    MOV BL, 10
    DIV BL                  ; AL=十位, AH=个位
    MOV BH, AH
    TEST AL, AL
    JZ  PAD_SP
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    JMP OUT_U
PAD_SP:
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
OUT_U:
    MOV DL, BH
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    POP DX
    POP BX
    POP AX
    RET
PRINT_2D ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 外层 `BL` 为行号 1~9，内层 `BH` 为列号 1~`BL`，通过 `MUL BH` 计算乘积。\n"
                "2. `PRINT_2D` 在一位数前补空格实现等宽列对齐。"
            ),
        },
        {
            "id": "ch5_gcd_euclid",
            "group_id": "ch5_gcd_euclid",
            "topic": "loops_arrays",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：用辗转相除法求两个 16 位无符号正整数 `NUM1` 与 `NUM2` 的最大公约数（GCD）与最小公倍数（LCM）并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    NUM1  DW 48
    NUM2  DW 18
    GCDV  DW 0
    LCMV  DW 0
    M_GCD DB 'GCD = $'
    M_LCM DB 0DH, 0AH, 'LCM = $'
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

    MOV AX, NUM1
    MOV BX, NUM2
GCD_LP:
    TEST BX, BX
    JZ  GCD_DONE
    XOR DX, DX
    DIV BX                  ; DX = AX % BX
    MOV AX, BX
    MOV BX, DX
    JMP GCD_LP
GCD_DONE:
    MOV GCDV, AX

    ; LCM = (NUM1 / GCD) * NUM2
    MOV AX, NUM1
    XOR DX, DX
    DIV GCDV
    MUL NUM2
    MOV LCMV, AX

    LEA DX, M_GCD
    MOV AH, 09H
    INT 21H
    MOV AX, GCDV
    CALL PRINT_U16

    LEA DX, M_LCM
    MOV AH, 09H
    INT 21H
    MOV AX, LCMV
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
                "1. 每次 16 位无符号除法 `DIV BX` 前必须执行 `XOR DX, DX` 清零被除数高字。\n"
                "2. 计算最小公倍数采用 `(NUM1 / GCD) * NUM2` 先除后乘，降低 16 位乘法溢出风险。"
            ),
        },
        {
            "id": "ch5_prime_check",
            "group_id": "ch5_prime_test",
            "topic": "loops_arrays",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：从键盘输入一个 16 位无符号十进制整数，判断它是否为素数并输出 `Prime` 或 `Not prime`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT DB 'Enter N (1..65535): $'
    M_YES  DB 0DH, 0AH, 'Prime', 0DH, 0AH, '$'
    M_NO   DB 0DH, 0AH, 'Not prime', 0DH, 0AH, '$'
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
    CALL READ_U16           ; 返回 BX = N

    CMP BX, 2
    JB  NOT_P
    JE  IS_P
    TEST BX, 1
    JZ  NOT_P

    MOV CX, 3               ; 试除奇数 3, 5, 7...
TEST_LP:
    MOV AX, CX
    MUL CX                  ; DX:AX = CX * CX
    TEST DX, DX
    JNZ IS_P
    CMP AX, BX
    JA  IS_P

    MOV AX, BX
    XOR DX, DX
    DIV CX
    TEST DX, DX
    JZ  NOT_P

    ADD CX, 2
    JMP TEST_LP

IS_P:
    LEA DX, M_YES
    JMP OUT_RES
NOT_P:
    LEA DX, M_NO
OUT_RES:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

READ_U16 PROC NEAR
    XOR BX, BX
RU_LP:
    MOV AH, 01H
    INT 21H
    CMP AL, '0'
    JB  RU_END
    CMP AL, '9'
    JA  RU_END
    SUB AL, '0'
    XOR AH, AH
    PUSH AX
    MOV AX, BX
    MOV DX, 10
    MUL DX
    POP DX
    ADD AX, DX
    MOV BX, AX
    JMP RU_LP
RU_END:
    RET
READ_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 特判 `<2` 非素数、`=2` 为素数、偶数非素数，之后以步长 2 试除至 `CX*CX > N`。\n"
                "2. 检测 `TEST DX, DX / JNZ IS_P` 可在 `CX*CX >= 65536` 时立即终止，避免 16 位比较回绕。"
            ),
        },

        # ==================== 排序与查找（第五章重点） ====================
        {
            "id": "ch5_bubble_sort_signed",
            "group_id": "ch5_bubble_sort",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt#节选15"],
            "instruction": (
                "根据课件《第五章2.ppt》冒泡排序例题：对带符号字数组 `A = 100, 30, 78, 99, 15, -1, 66, 45, 189, 256` "
                "按升序冒泡排序，并以十进制打印排序后的全部元素（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    A     DW 100, 30, 78, 99, 15, -1, 66, 45, 189, 256
    LEN   EQU 10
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

    MOV CX, LEN - 1
OUTER_LP:
    MOV DI, CX
    XOR BX, BX
INNER_LP:
    MOV AX, A[BX]
    CMP AX, A[BX+2]
    JLE NO_EXG              ; 升序: 若 A[i] <= A[i+1] 不交换
    XCHG AX, A[BX+2]
    MOV A[BX], AX
NO_EXG:
    ADD BX, 2
    LOOP INNER_LP
    MOV CX, DI
    LOOP OUTER_LP

    XOR SI, SI
    MOV CX, LEN
SHOW_LP:
    MOV AX, A[SI]
    CALL PRINT_S16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP SHOW_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_S16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    TEST AX, AX
    JNS PS1
    PUSH AX
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    POP AX
    NEG AX
PS1:
    XOR CX, CX
    MOV BX, 10
PS2:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ PS2
PS3:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP PS3
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_S16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 与课件《第五章2.ppt》结构一致：用 `DI` 保存外层 `CX`，通过 `XCHG AX, A[BX+2]` 与 `MOV A[BX], AX` 完成相邻元素交换。\n"
                "2. 带符号升序排序用 `JLE` 跳过交换（降序则用 `JGE`），输出 `-1 15 30 45 66 78 99 100 189 256`。"
            ),
        },
        {
            "id": "ch5_selection_sort_desc",
            "group_id": "ch5_selection_sort",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：使用选择排序将无符号字节数组 `ARR`（10 个元素）按降序排列并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR  DB 23, 85, 12, 99, 41, 7, 64, 52, 85, 19
    LEN  EQU 10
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

    XOR SI, SI              ; i = 0 .. LEN-2
OUT_S:
    MOV BX, SI              ; max_idx = i
    MOV DI, SI
    INC DI                  ; j = i + 1
IN_S:
    MOV AL, ARR[DI]
    CMP AL, ARR[BX]
    JBE SKIP_S
    MOV BX, DI
SKIP_S:
    INC DI
    CMP DI, LEN
    JB  IN_S

    ; 交换 ARR[SI] 与 ARR[BX]
    MOV AL, ARR[SI]
    XCHG AL, ARR[BX]
    MOV ARR[SI], AL

    INC SI
    CMP SI, LEN - 1
    JB  OUT_S

    XOR SI, SI
    MOV CX, LEN
DISP_S:
    MOV AL, ARR[SI]
    CALL PRINT_U8
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP DISP_S

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_U8 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    XOR AH, AH
    XOR CX, CX
    MOV BL, 10
PU1:
    DIV BL
    MOV DL, AH
    XOR DH, DH
    PUSH DX
    INC CX
    XOR AH, AH
    TEST AL, AL
    JNZ PU1
PU2:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP PU2
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_U8 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 每趟固定 `SI` 为当前待放位置，用 `DI` 扫描右侧找最大值下标 `BX`，最后一次交换到位。\n"
                "2. 无符号字节比较使用 `JBE`/`JB`，避免把大于 127 的无符号字节误判为负数。"
            ),
        },
        {
            "id": "ch5_insert_sorted_array",
            "group_id": "ch5_insert_sorted",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt#节选8-9"],
            "instruction": (
                "根据课件《第五章2.ppt》有序数组插入例题：将正数 `N=32` 插入已有序的正数字数组 "
                "`3, 5, 15, 23, 37, 49, 52, 65, 78, 99, 105` 中（利用哨兵单元 `0FFFFH` 或边界判断），"
                "并输出插入后的全部 12 个元素（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SENTINEL   DW -1
    ARRAY_HEAD DW 3, 5, 15, 23, 37, 49, 52, 65, 78, 99
    ARRAY_END  DW 105
    EXTRA_SLOT DW 0
    INS_VAL    DW 32
    CRLF       DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    MOV AX, INS_VAL
    MOV SENTINEL, -1        ; 哨兵 0FFFFH (带符号 -1 小于所有正数)
    XOR SI, SI              ; 从 ARRAY_END 向前扫描 (负偏移)
COMPARE_LP:
    CMP ARRAY_END[SI], AX
    JLE DO_INSERT
    MOV BX, ARRAY_END[SI]
    MOV ARRAY_END[SI+2], BX
    SUB SI, 2
    JMP COMPARE_LP
DO_INSERT:
    MOV ARRAY_END[SI+2], AX

    ; 输出 12 个元素
    XOR SI, SI
    MOV CX, 12
OUT_ARR:
    MOV AX, ARRAY_HEAD[SI]
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP OUT_ARR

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
                "1. 在 `ARRAY_HEAD` 前放一个 `-1`（`0FFFFH`）哨兵并在 `ARRAY_END` 后留出 1 个空字槽位，从尾向前边比较边后移元素。\n"
                "2. 与课件算法一致，插值 `32` 会精确落在 `23` 与 `37` 之间。"
            ),
        },
        {
            "id": "ch5_binary_search_word",
            "group_id": "ch5_binary_search",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt#节选18-19"],
            "instruction": (
                "根据课件《第五章2.ppt》折半查找例题：`ARRAY` 首字存放元素个数 12，后跟 12 个升序无符号字 "
                "`11, 22, 33, 44, 55, 66, 77, 88, 99, 111, 222, 333`。查找 `NUMBER=55`，"
                "找到则 `CF=0` 并输出 1-based 位置，未找到则 `CF=1` 并输出 `Not found.`（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARRAY    DW 12, 11, 22, 33, 44, 55, 66, 77, 88, 99, 111, 222, 333
    NUMBER   DW 55
    LOW_IDX  DW ?
    HIGH_IDX DW ?
    M_OK     DB 'Found at 1-based index: $'
    M_NO     DB 'Not found.', 0DH, 0AH, '$'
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

    LEA BX, ARRAY
    MOV AX, NUMBER
    MOV LOW_IDX, 1
    MOV DX, [BX]            ; 元素个数 12
    MOV HIGH_IDX, DX

MID_LP:
    MOV CX, LOW_IDX
    MOV DX, HIGH_IDX
    CMP CX, DX
    JA  NO_MATCH
    ADD CX, DX
    SHR CX, 1               ; CX = mid (1..12)
    MOV SI, CX
    SHL SI, 1               ; 字偏移 = mid * 2
    CMP AX, [BX+SI]
    JE  MATCHED
    JA  GO_HIGH
    DEC CX
    MOV HIGH_IDX, CX
    JMP MID_LP
GO_HIGH:
    INC CX
    MOV LOW_IDX, CX
    JMP MID_LP

NO_MATCH:
    STC
    LEA DX, M_NO
    MOV AH, 09H
    INT 21H
    JMP DONE

MATCHED:
    CLC
    PUSH CX
    LEA DX, M_OK
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

DONE:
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
                "1. 因 `ARRAY[0]` 存长度 12，有效数据下标恰好从 1 到 12，字偏移为 `mid * 2`（`SHL SI, 1`）。\n"
                "2. 查找 `55` 返回 1-based 序号 `5` 且 `CF=0`。"
            ),
        },

        # ==================== 进制转换与位运算（第五、六章核心） ====================
        {
            "id": "ch6_ex63_dec_to_hex",
            "group_id": "ch6_decihex",
            "topic": "radix_conversion",
            "source_refs": ["汇编1124.ppt#节选4-5", "第五章2.ppt#节选7-8"],
            "instruction": (
                "根据课件《汇编1124.ppt》例 6.3 编写完整 8086 程序（标准 16 位 EXE）："
                "通过子程序 `decibin` 从键盘接收无符号十进制整数存入 `BX`，再调用 `binihex` 将 `BX` 以 4 位十六进制输出到屏幕（遇回车结束输入）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT DB 'Enter decimal (0..65535): $'
    OUTMSG DB 0DH, 0AH, 'Hex = $'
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
    CALL DECIBIN

    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    CALL BINIHEX
    MOV DL, 'H'
    MOV AH, 02H
    INT 21H

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

DECIBIN PROC NEAR
    XOR BX, BX
NEWCHAR:
    MOV AH, 01H
    INT 21H
    SUB AL, 30H
    JL  DB_EXIT
    CMP AL, 9
    JG  DB_EXIT
    CBW
    XCHG AX, BX
    MOV CX, 10
    MUL CX
    XCHG AX, BX
    ADD BX, AX
    JMP NEWCHAR
DB_EXIT:
    RET
DECIBIN ENDP

BINIHEX PROC NEAR
    MOV CH, 4
ROTATE:
    MOV CL, 4
    ROL BX, CL
    MOV AL, BL
    AND AL, 0FH
    ADD AL, 30H
    CMP AL, 3AH
    JL  PRINTIT
    ADD AL, 7
PRINTIT:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    DEC CH
    JNZ ROTATE
    RET
BINIHEX ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 严格遵循课件例 6.3 的寄存器传参约定：`DECIBIN` 通过 `BX = BX * 10 + digit` 累加十进制输入并返回在 `BX`。\n"
                "2. `BINIHEX` 循环 4 次，每次 `ROL BX, 4` 把最高 4 位转到 `BL` 低 4 位，转 ASCII（`>9` 加 7）后打印。"
            ),
        },
        {
            "id": "ch6_ex69_hex_to_dec",
            "group_id": "ch6_hexidec",
            "topic": "radix_conversion",
            "source_refs": ["汇编1124.ppt#节选14-15"],
            "instruction": (
                "根据课件《汇编1124.ppt》例 6.9 编写完整 8086 程序（标准 16 位 EXE）："
                "调用 `hexibin` 从键盘接收十六进制数（支持 0~9、a~f、A~F）存入 `BX`，"
                "再调用 `binidec` / `dec_div` 以 5 位无符号十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT DB 'Enter hex (0..FFFF): $'
    OUTMSG DB 0DH, 0AH, 'Decimal = $'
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
    CALL HEXIBIN

    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    CALL BINIDEC

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

HEXIBIN PROC NEAR
    XOR BX, BX
HB_LOOP:
    MOV AH, 01H
    INT 21H
    CMP AL, '0'
    JB  HB_EXIT
    CMP AL, '9'
    JBE HB_DIG
    CMP AL, 'A'
    JB  HB_EXIT
    CMP AL, 'F'
    JBE HB_UP
    CMP AL, 'a'
    JB  HB_EXIT
    CMP AL, 'f'
    JA  HB_EXIT
    SUB AL, 'a' - 10
    JMP HB_ADD
HB_UP:
    SUB AL, 'A' - 10
    JMP HB_ADD
HB_DIG:
    SUB AL, '0'
HB_ADD:
    MOV CL, 4
    SHL BX, CL
    XOR AH, AH
    ADD BX, AX
    JMP HB_LOOP
HB_EXIT:
    RET
HEXIBIN ENDP

BINIDEC PROC NEAR
    MOV CX, 10000
    CALL DEC_DIV
    MOV CX, 1000
    CALL DEC_DIV
    MOV CX, 100
    CALL DEC_DIV
    MOV CX, 10
    CALL DEC_DIV
    MOV CX, 1
    CALL DEC_DIV
    RET
BINIDEC ENDP

DEC_DIV PROC NEAR
    MOV AX, BX
    XOR DX, DX
    DIV CX
    MOV BX, DX
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    RET
DEC_DIV ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 相比原课件仅支持小写 `a~f`，此处同时兼容大写 `A~F` 和小写 `a~f`，每次左移 4 位拼入 `BX`。\n"
                "2. `BINIDEC` 按万/千/百/十/个位依次调用 `DEC_DIV` 除权输出 5 位十进制数。"
            ),
        },
        {
            "id": "ch5_binary_print_and_popcount",
            "group_id": "ch5_bit_count_bin",
            "topic": "bitwise_xlat",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将 16 位字变量 `VAL = 0A53CH` 以 16 位二进制形式输出到屏幕，"
                "并统计其中二进制位 `1` 的个数输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    VAL   DW 0A53CH
    M_BIN DB 'Binary = $'
    M_ONE DB 'B', 0DH, 0AH, 'Ones count = $'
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

    LEA DX, M_BIN
    MOV AH, 09H
    INT 21H

    MOV BX, VAL
    MOV CX, 16
    XOR SI, SI              ; SI 统计 1 的个数
BIT_LP:
    SHL BX, 1
    JC  IS_ONE
    MOV DL, '0'
    JMP OUT_B
IS_ONE:
    INC SI
    MOV DL, '1'
OUT_B:
    MOV AH, 02H
    INT 21H
    LOOP BIT_LP

    LEA DX, M_ONE
    MOV AH, 09H
    INT 21H
    MOV AX, SI
    MOV BL, 10
    DIV BL
    MOV BH, AH
    TEST AL, AL
    JZ  ONE_DG
    MOV DL, AL
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
ONE_DG:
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
                "1. 循环 16 次，每次 `SHL BX, 1` 将最高位移入 `CF`，依据 `CF` 输出 `'0'` 或 `'1'` 并累加 `SI`。\n"
                "2. `0A53CH` 二进制为 `1010010100111100B`，含 `8` 个 1。"
            ),
        },
        {
            "id": "ch3_xlat_hex_table",
            "group_id": "ch3_xlat_lookup",
            "topic": "bitwise_xlat",
            "source_refs": ["汇编0929.pptx#幻灯片48"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：利用查表指令 `XLAT` 将字节数组 `DATA_B` 中的 6 个字节全部转换为两位十六进制 ASCII 字符输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    HEX_TAB DB '0123456789ABCDEF'
    DATA_B  DB 05H, 1AH, 7FH, 80H, 0C3H, 0FFH
    LEN     EQU 6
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

    LEA BX, HEX_TAB
    LEA SI, DATA_B
    MOV CX, LEN
LP:
    MOV AH, [SI]
    MOV AL, AH
    PUSH CX
    MOV CL, 4
    SHR AL, CL
    XLAT                    ; AL = DS:[BX + AL]
    MOV DL, AL
    MOV AH, 02H
    INT 21H

    MOV AL, [SI]
    AND AL, 0FH
    XLAT
    MOV DL, AL
    MOV AH, 02H
    INT 21H

    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    POP CX
    INC SI
    LOOP LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. `XLAT` 隐含执行 `AL <- DS:[BX + AL]`，用 16 字节查表法替代分支比较完成半字节到十六进制字符的转换。\n"
                "2. 因 `SHR AL, CL` 要借用 `CL`，循环计数 `CX` 通过 `PUSH CX`/`POP CX` 保护。"
            ),
        },
        {
            "id": "ch5_pack_unpack_bcd",
            "group_id": "ch5_pack_unpack",
            "topic": "bitwise_xlat",
            "source_refs": ["汇编1013.ppt#节选13"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将 4 字节压缩 BCD 缓冲区 `PACKED`（如 `12H, 34H, 56H, 78H`）"
                "拆包为 8 个 ASCII 数字字符存入 `ASCII_OUT` 并用 `INT 21H` 09H 输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PACKED    DB 12H, 34H, 56H, 78H
    ASCII_OUT DB 8 DUP(0), 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA SI, PACKED
    LEA DI, ASCII_OUT
    MOV CX, 4
UNPACK_LP:
    MOV AL, [SI]
    MOV AH, AL
    PUSH CX
    MOV CL, 4
    SHR AL, CL
    POP CX
    OR  AL, 30H
    MOV [DI], AL
    INC DI

    MOV AL, AH
    AND AL, 0FH
    OR  AL, 30H
    MOV [DI], AL
    INC DI

    INC SI
    LOOP UNPACK_LP

    LEA DX, ASCII_OUT
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 每字节压缩 BCD 的高 4 位右移 4 位后 `OR 30H` 转为高位 ASCII，低 4 位掩码 `0FH` 后 `OR 30H` 转为低位 ASCII。\n"
                "2. 输出为 `12345678`。"
            ),
        },
        {
            "id": "ch5_merge_sorted_arrays",
            "group_id": "ch5_merge_sorted",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将两个已按升序排列的无符号字数组 `A`（5 项）与 `B`（5 项）"
                "归并到升序数组 `C`（10 项）中，并打印 `C` 的全部元素。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    A     DW 5, 18, 29, 44, 70
    B     DW 2, 18, 35, 60, 88
    ARR_C DW 10 DUP(0)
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

    LEA SI, A
    LEA BX, B
    LEA DI, ARR_C
    MOV CX, 5               ; A 剩余数
    MOV DX, 5               ; B 剩余数

MERGE_LP:
    TEST CX, CX
    JZ  COPY_B
    TEST DX, DX
    JZ  COPY_A
    MOV AX, [SI]
    CMP AX, [BX]
    JBE TAKE_A
    MOV AX, [BX]
    MOV [DI], AX
    ADD BX, 2
    ADD DI, 2
    DEC DX
    JMP MERGE_LP
TAKE_A:
    MOV [DI], AX
    ADD SI, 2
    ADD DI, 2
    DEC CX
    JMP MERGE_LP

COPY_A:
    TEST CX, CX
    JZ  SHOW_C
    MOV AX, [SI]
    MOV [DI], AX
    ADD SI, 2
    ADD DI, 2
    DEC CX
    JMP COPY_A

COPY_B:
    TEST DX, DX
    JZ  SHOW_C
    MOV AX, [BX]
    MOV [DI], AX
    ADD BX, 2
    ADD DI, 2
    DEC DX
    JMP COPY_B

SHOW_C:
    XOR SI, SI
    MOV CX, 10
OUT_C:
    MOV AX, ARR_C[SI]
    CALL PRINT_U16
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    ADD SI, 2
    LOOP OUT_C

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
                "1. 双指针 `SI`、`BX` 分别指向 `A`、`B`，`CX`、`DX` 记录两数组剩余长度，每次将较小字写入 `C`（`[DI]`）。\n"
                "2. 其中一方耗尽后，将另一方剩余元素直接拷贝收尾，输出 `2 5 18 18 29 35 44 60 70 88`。"
            ),
        },
        {
            "id": "ch5_remove_duplicates",
            "group_id": "ch5_dedup_sorted",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：对已排序的无符号字节数组 `SRC`（10 项，含重复值）原地去重，"
                "将去重后的长度存入 `NEW_LEN` 并输出去重后的数组元素。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    SRC     DB 2, 2, 5, 7, 7, 7, 12, 19, 19, 25
    OLD_LEN EQU 10
    NEW_LEN DW 0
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
    LEA DI, SRC
    INC SI
    MOV CX, OLD_LEN - 1
    MOV NEW_LEN, 1

DEDUP_LP:
    MOV AL, [SI]
    CMP AL, [DI]
    JE  SKIP_DUP
    INC DI
    MOV [DI], AL
    INC NEW_LEN
SKIP_DUP:
    INC SI
    LOOP DEDUP_LP

    XOR SI, SI
    MOV CX, NEW_LEN
OUT_LP:
    XOR AH, AH
    MOV AL, SRC[SI]
    CALL PRINT_U16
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
                "1. 使用快慢双指针 `SI`（读指针）与 `DI`（写指针），仅当 `[SI] != [DI]` 时前移 `DI` 写入并递增 `NEW_LEN`。\n"
                "2. 输出 `2 5 7 12 19 25`（长度 6）。"
            ),
        },
        {
            "id": "ch5_parity_check",
            "group_id": "ch5_even_parity",
            "topic": "bitwise_xlat",
            "source_refs": ["汇编0919.pptx"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入一个 ASCII 字符（低 7 位），利用奇偶标志位 `PF`（`JP`/`JNP`）"
                "为其最高位 b7 添加偶校验位，并以两位十六进制输出带偶校验位的字节值。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT DB 'Press a key: $'
    OUTMSG DB 0DH, 0AH, 'With even parity (hex): $'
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
    MOV AH, 01H
    INT 21H

    AND AL, 7FH             ; 清最高位同时根据低 7 位更新 PF
    JP  EVEN_OK             ; PF=1 表示已有偶数个 1
    OR  AL, 80H             ; 奇数个 1 则置最高位 b7=1
EVEN_OK:
    MOV BL, AL

    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H
    MOV AL, BL
    CALL PRINT_HEX8
    MOV DL, 'H'
    MOV AH, 02H
    INT 21H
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
    JBE ON_P
    ADD AL, 7
ON_P:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    RET
OUT_NIB ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 8086 的 `PF` 标志专门反映结果低 8 位中 `1` 的个数是否为偶数。先 `AND AL, 7FH` 清空 b7 并置标志位，若 `JNP`（奇数个 1）则 `OR AL, 80H`。\n"
                "2. 例如字符 `'A'`（`41H` = `01000001B`，2 个 1）保持 `41H`；`'C'`（`43H`，3 个 1）变为 `C3H`。"
            ),
        },
        {
            "id": "ch5_array_average_signed",
            "group_id": "ch5_signed_avg",
            "topic": "loops_arrays",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：求 8 个带符号字数组 `TEMPS` 的平均值（整数商），"
                "存入 `AVG_VAL` 并带符号十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    TEMPS   DW -12, 8, -4, 16, -20, 4, -8, 0
    N_TEMP  DW 8
    AVG_VAL DW 0
    MSG     DB 'Average = $'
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

    XOR AX, AX
    XOR SI, SI
    MOV CX, N_TEMP
SUM_T:
    ADD AX, TEMPS[SI]
    ADD SI, 2
    LOOP SUM_T

    CWD                     ; 有符号除法前必须符号扩展 AX -> DX:AX
    IDIV N_TEMP
    MOV AVG_VAL, AX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, AVG_VAL
    CALL PRINT_S16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_S16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    TEST AX, AX
    JNS PS_P
    PUSH AX
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    POP AX
    NEG AX
PS_P:
    XOR CX, CX
    MOV BX, 10
PS_D:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ PS_D
PS_O:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP PS_O
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_S16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 有符号除法 `IDIV` 前务必执行 `CWD` 把 `AX` 符号位扩展到 `DX`；若误用 `XOR DX, DX`，负数求和 `-16` 会变成 `65520` 算错。\n"
                "2. 示例数组和为 `-16`，平均值为 `-2`。"
            ),
        },
        {
            "id": "ch5_dec_input_signed",
            "group_id": "ch5_signed_io_add",
            "topic": "radix_conversion",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：从键盘输入两个带符号十进制整数（可带正负号 `+`/`-`），"
                "计算它们的和并以带符号十进制输出结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    P1   DB 'A = $'
    P2   DB 0DH, 0AH, 'B = $'
    MRES DB 0DH, 0AH, 'A + B = $'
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
    CALL READ_S16
    MOV SI, AX

    LEA DX, P2
    MOV AH, 09H
    INT 21H
    CALL READ_S16
    ADD AX, SI

    PUSH AX
    LEA DX, MRES
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_S16

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

READ_S16 PROC NEAR
    PUSH BX
    PUSH CX
    PUSH DX
    XOR BX, BX
    XOR CX, CX              ; CL=0 正数, CL=1 负数
    MOV AH, 01H
    INT 21H
    CMP AL, '-'
    JE  RS_NEG
    CMP AL, '+'
    JE  RS_NEXT
    JMP RS_CHK
RS_NEG:
    MOV CL, 1
RS_NEXT:
    MOV AH, 01H
    INT 21H
RS_CHK:
    CMP AL, '0'
    JB  RS_DONE
    CMP AL, '9'
    JA  RS_DONE
    SUB AL, '0'
    XOR AH, AH
    PUSH AX
    MOV AX, BX
    MOV DX, 10
    MUL DX
    POP DX
    ADD AX, DX
    MOV BX, AX
    JMP RS_NEXT
RS_DONE:
    MOV AX, BX
    TEST CL, CL
    JZ  RS_RET
    NEG AX
RS_RET:
    POP DX
    POP CX
    POP BX
    RET
READ_S16 ENDP

PRINT_S16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    TEST AX, AX
    JNS PS_POS
    PUSH AX
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    POP AX
    NEG AX
PS_POS:
    XOR CX, CX
    MOV BX, 10
PS_D:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ PS_D
PS_O:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP PS_O
    POP DX
    POP CX
    POP BX
    POP AX
    RET
PRINT_S16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. `READ_S16` 处理可选首字符 `'-'`/`'+'`，记录符号标志 `CL`，读入完毕后按需 `NEG AX`。\n"
                "2. 支持如 `-120 + 45 = -75` 的交互计算。"
            ),
        },
        {
            "id": "ch5_factorial_iter",
            "group_id": "ch5_factorial_loop",
            "topic": "loops_arrays",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：从键盘输入一个一位数字 N（0~8），"
                "用循环计算阶乘 N!（8! = 40320 可在 16 位无符号字内表示）并输出十进制结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT DB 'Input N (0-8): $'
    MRES   DB 0DH, 0AH, 'N! = $'
    MERR   DB 0DH, 0AH, 'Out of range (0-8)!', 0DH, 0AH, '$'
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
    MOV AH, 01H
    INT 21H
    CMP AL, '0'
    JB  BAD_N
    CMP AL, '8'
    JA  BAD_N

    SUB AL, '0'
    XOR CX, CX
    MOV CL, AL
    MOV AX, 1
    JCXZ FACT_DONE
FACT_LP:
    MUL CX
    LOOP FACT_LP

FACT_DONE:
    PUSH AX
    LEA DX, MRES
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    JMP EXIT_F

BAD_N:
    LEA DX, MERR
    MOV AH, 09H
    INT 21H

EXIT_F:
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
                "1. 16 位无符号整数最大 65535，因此限制 `N <= 8`（`8! = 40320`，`9! = 362880` 会溢出 16 位）。\n"
                "2. `JCXZ FACT_DONE` 保证 `0! = 1`。"
            ),
        },
        {
            "id": "ch5_leap_year",
            "group_id": "ch5_leap_year",
            "topic": "branching",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：从键盘输入一个四位年份（如 2024），"
                "判断是否为闰年（能被 400 整除，或能被 4 整除但不能被 100 整除）并输出结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT DB 'Enter year (e.g. 2024): $'
    M_YES  DB 0DH, 0AH, 'Leap year.', 0DH, 0AH, '$'
    M_NO   DB 0DH, 0AH, 'Common year.', 0DH, 0AH, '$'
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
    CALL READ_U16           ; BX = year

    MOV AX, BX
    XOR DX, DX
    MOV CX, 400
    DIV CX
    TEST DX, DX
    JZ  IS_LEAP

    MOV AX, BX
    XOR DX, DX
    MOV CX, 100
    DIV CX
    TEST DX, DX
    JZ  NOT_LEAP

    TEST BX, 0003H          ; 能被 4 整除等价于低两位全 0
    JZ  IS_LEAP

NOT_LEAP:
    LEA DX, M_NO
    JMP SHOW_LY
IS_LEAP:
    LEA DX, M_YES
SHOW_LY:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

READ_U16 PROC NEAR
    XOR BX, BX
RLP:
    MOV AH, 01H
    INT 21H
    CMP AL, '0'
    JB  REND
    CMP AL, '9'
    JA  REND
    SUB AL, '0'
    XOR AH, AH
    PUSH AX
    MOV AX, BX
    MOV DX, 10
    MUL DX
    POP DX
    ADD AX, DX
    MOV BX, AX
    JMP RLP
REND:
    RET
READ_U16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 依次检查 `%400 == 0`、`%100 == 0` 和 `%4 == 0`（利用 `TEST BX, 3` 位测试替代除 4）。"
            ),
        },
        {
            "id": "ch5_bin_input_to_hex",
            "group_id": "ch5_bin_to_hex",
            "topic": "radix_conversion",
            "source_refs": ["第五章2.ppt#节选7"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：从键盘输入最多 16 位二进制数（`'0'` 和 `'1'`，回车结束），"
                "存入 `BX` 并以 4 位十六进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PROMPT DB 'Enter binary (<=16 bits): $'
    OUTMSG DB 0DH, 0AH, 'Hex = $'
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

    XOR BX, BX
    MOV CX, 16
IN_BIN:
    MOV AH, 01H
    INT 21H
    CMP AL, 0DH
    JE  SHOW_H
    CMP AL, '0'
    JE  PUT_0
    CMP AL, '1'
    JE  PUT_1
    JMP SHOW_H
PUT_0:
    SHL BX, 1
    JMP NEXT_B
PUT_1:
    SHL BX, 1
    OR  BX, 1
NEXT_B:
    LOOP IN_BIN

SHOW_H:
    LEA DX, OUTMSG
    MOV AH, 09H
    INT 21H

    MOV CH, 4
H_LP:
    MOV CL, 4
    ROL BX, CL
    MOV AL, BL
    AND AL, 0FH
    ADD AL, '0'
    CMP AL, '9'
    JBE H_OUT
    ADD AL, 7
H_OUT:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    DEC CH
    JNZ H_LP

    MOV DL, 'H'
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
                "1. 每读入一个 `'0'`/`'1'` 将 `BX` 左移 1 位并按位或入最低位，最多读 16 位。\n"
                "2. 循环左移 4 位拆出每组 4 bit 转为十六进制字符输出。"
            ),
        },
        {
            "id": "ch5_sum_1_to_n",
            "group_id": "ch5_sum_1_to_n",
            "topic": "loops_arrays",
            "source_refs": ["汇编1027.ppt"],
            "instruction": (
                "编写 16 位 DOS COM 程序（.model tiny / org 100h）：计算 `1 + 2 + ... + 100` 的和（5050），"
                "将结果保存在变量 `SUM` 中并十进制输出到屏幕。"
            ),
            "reference_code": """.8086
.MODEL TINY
.CODE
    ORG 100H
    JMP START

SUM  DW 0
MSG  DB '1+2+...+100 = $'
CRLF DB 0DH, 0AH, '$'

START:
    PUSH CS
    POP DS
    XOR AX, AX
    MOV CX, 100
ADD_LP:
    ADD AX, CX
    LOOP ADD_LP
    MOV SUM, AX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, SUM
    CALL PRINT_DEC
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_DEC PROC NEAR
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
    RET
PRINT_DEC ENDP
    END START""",
            "explanation": (
                "1. `CX` 从 100 递减到 1 直接累加至 `AX`，仅需两句核心循环即可算出 5050。\n"
                "2. 用 `JWASM -bin -Fo=SUM100.COM SUM100.ASM` 汇编。"
            ),
        },
        {
            "id": "ch5_dot_product",
            "group_id": "ch5_vector_dot",
            "topic": "loops_arrays",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：计算两个长度为 6 的无符号字节向量 `VEC_A` 与 `VEC_B` 的点积 "
                "`sum(A[i] * B[i])`，结果存入字变量 `DOT` 并十进制输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    VEC_A DB 2, 4, 6, 8, 10, 12
    VEC_B DB 1, 3, 5, 7, 9, 11
    N_VEC EQU 6
    DOT   DW 0
    MSG   DB 'Dot product = $'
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
    XOR SI, SI
    MOV CX, N_VEC
DOT_LP:
    MOV AL, VEC_A[SI]
    MUL VEC_B[SI]           ; AX = AL * VEC_B[SI]
    ADD BX, AX
    INC SI
    LOOP DOT_LP
    MOV DOT, BX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, DOT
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
                "1. 8 位无符号乘法 `MUL VEC_B[SI]` 将 `AL * mem8` 存入 16 位 `AX`，累加至 `BX`（示例结果 `2+12+30+56+90+132 = 322`）。"
            ),
        },
        {
            "id": "ch5_matrix_row_sum",
            "group_id": "ch5_matrix_rows",
            "topic": "loops_arrays",
            "source_refs": ["汇编0929.pptx#幻灯片10-11"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：定义 3 行 × 4 列的无符号字矩阵 `MAT`，"
                "使用基址变址寻址 `MAT[BX][SI]` 计算每一行的元素之和并依次输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    MAT  DW 1, 2, 3, 4
         DW 10, 20, 30, 40
         DW 5, 15, 25, 35
    ROWS EQU 3
    COLS EQU 4
    RMSG DB 'Row sum: $'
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

    XOR BX, BX              ; 行偏移 (每行 4*2 = 8 字节)
    MOV CX, ROWS
ROW_LP:
    PUSH CX
    XOR SI, SI              ; 列偏移 (0, 2, 4, 6)
    XOR AX, AX
    MOV CX, COLS
COL_LP:
    ADD AX, MAT[BX][SI]
    ADD SI, 2
    LOOP COL_LP

    PUSH AX
    LEA DX, RMSG
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_U16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    ADD BX, COLS * 2
    POP CX
    LOOP ROW_LP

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
                "1. 二维数组按行优先存储，用基址 `BX` 存行偏移（每行递增 `COLS*2=8`）、变址 `SI` 存列偏移，完美契合 8086 相对基址变址寻址 `MAT[BX][SI]`。\n"
                "2. 三行输出分别为 `10`、`100`、`80`。"
            ),
        },
        {
            "id": "ch5_swap_nibbles_array",
            "group_id": "ch5_ror_nibble",
            "topic": "bitwise_xlat",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将字节数组 `ARR` 中每个字节的高 4 位与低 4 位互换（如 `1AH` 变为 `A1H`），"
                "并以十六进制输出互换后的数组。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR  DB 1AH, 2BH, 3CH, 4DH, 0F0H
    LEN  EQU 5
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

    LEA SI, ARR
    MOV CX, LEN
SWAP_LP:
    MOV AL, [SI]
    PUSH CX
    MOV CL, 4
    ROR AL, CL              ; 循环右移 4 位即高低半字节互换
    POP CX
    MOV [SI], AL
    CALL PRINT_HEX8
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    INC SI
    LOOP SWAP_LP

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
                "1. 对 8 位寄存器执行 `MOV CL, 4` 与 `ROR AL, CL` 即可原位交换高低 4 位。\n"
                "2. 输出为 `A1 B2 C3 D4 0F`。"
            ),
        },
        {
            "id": "ch5_64bit_add",
            "group_id": "ch5_multiprec_add",
            "topic": "arithmetic_32bit",
            "source_refs": ["汇编1013.ppt#节选10"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：实现两个 64 位无符号整数（各占 4 个字，低字在前）的相加，"
                "结果存入 `SUM64` 并按从高字到低字输出 16 位十六进制数。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    NUM1  DW 0FFFFH, 0FFFFH, 1234H, 0001H
    NUM2  DW 0001H,  0000H,  0001H, 0002H
    SUM64 DW 4 DUP(0)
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

    CLC                     ; 初始清进位标志
    XOR SI, SI
    MOV CX, 4
ADD64_LP:
    MOV AX, NUM1[SI]
    ADC AX, NUM2[SI]
    MOV SUM64[SI], AX
    INC SI                  ; 注意用 INC 代替 ADD SI, 2 以免破坏 CF!
    INC SI
    LOOP ADD64_LP

    MOV SI, 6               ; 从最高字开始打印
    MOV CX, 4
OUT64_LP:
    MOV BX, SUM64[SI]
    CALL PRINT_HEX16
    SUB SI, 2
    LOOP OUT64_LP

    MOV DL, 'H'
    MOV AH, 02H
    INT 21H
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
                "1. 多精度循环加法的关键陷阱：`ADD SI, 2` 会改写 `CF`，而 `INC SI` 两次和 `LOOP` 都不影响 `CF`，因此能完好传递字间进位。\n"
                "2. 示例结果应为 `0003123600000000H`。"
            ),
        },
        {
            "id": "ch5_ascii_jump_table_classify",
            "group_id": "ch5_ascii_jmptab",
            "topic": "branching",
            "source_refs": ["第五章2.ppt#节选27-29"],
            "instruction": (
                "根据课件《第五章2.ppt》ASCII 跳转表思路：输入一个字符，"
                "利用 128 项地址跳转表 `JMP_TAB[BX]` 直接按字符 ASCII 码分派到数字/字母/回车/其他 4 个分支并打印类别（标准 16 位 EXE）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    JMP_TAB DW 128 DUP(IS_OTHER)
    PROMPT  DB 'Press any ASCII key: $'
    M_DIG   DB 0DH, 0AH, 'Type: DIGIT', 0DH, 0AH, '$'
    M_LET   DB 0DH, 0AH, 'Type: LETTER', 0DH, 0AH, '$'
    M_CR    DB 0DH, 0AH, 'Type: ENTER', 0DH, 0AH, '$'
    M_OTH   DB 0DH, 0AH, 'Type: OTHER', 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    ; 运行期填充表项 (避免 ORG 覆盖问题且严格标准)
    MOV WORD PTR JMP_TAB[0DH*2], OFFSET IS_CR

    MOV CX, 10
    MOV BX, '0' * 2
FILL_D:
    MOV WORD PTR JMP_TAB[BX], OFFSET IS_DIGIT
    ADD BX, 2
    LOOP FILL_D

    MOV CX, 26
    MOV BX, 'A' * 2
FILL_U:
    MOV WORD PTR JMP_TAB[BX], OFFSET IS_LETTER
    ADD BX, 2
    LOOP FILL_U

    MOV CX, 26
    MOV BX, 'a' * 2
FILL_L:
    MOV WORD PTR JMP_TAB[BX], OFFSET IS_LETTER
    ADD BX, 2
    LOOP FILL_L

    LEA DX, PROMPT
    MOV AH, 09H
    INT 21H
    MOV AH, 01H
    INT 21H

    AND AL, 7FH
    XOR BH, BH
    MOV BL, AL
    SHL BX, 1
    JMP JMP_TAB[BX]

IS_DIGIT:
    LEA DX, M_DIG
    JMP SHOW
IS_LETTER:
    LEA DX, M_LET
    JMP SHOW
IS_CR:
    LEA DX, M_CR
    JMP SHOW
IS_OTHER:
    LEA DX, M_OTH
SHOW:
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 相比在数据段用 `ORG` 覆盖，先初始化默认 `IS_OTHER` 再写入数字/字母/回车表项更稳妥且完全兼容 MASM/JWasm。\n"
                "2. 查表跳转只需 `SHL BX, 1` 与 `JMP JMP_TAB[BX]` 两条指令。"
            ),
        },
        {
            "id": "ch5_simplified_small_model",
            "group_id": "ch4_model_small_demo",
            "topic": "addressing_modes",
            "source_refs": ["汇编1117.ppt#节选5-6"],
            "instruction": (
                "根据课件《汇编1117.ppt》简化段定义（`.MODEL SMALL` / `.STACK 100H` / `.DATA` / `.CODE` / `MOV AX, @DATA`），"
                "编写程序计算两数组 `A` 和 `B` 对应元素之和写入 `C` 并打印。"
            ),
            "reference_code": """.8086
.MODEL SMALL
.STACK 100H

.DATA
    A     DW 11, 22, 33, 44, 55
    B     DW  9,  8,  7,  6,  5
    ARR_C DW  5 DUP(0)
    CRLF  DB 0DH, 0AH, '$'

.CODE
START:
    MOV AX, @DATA
    MOV DS, AX

    XOR SI, SI
    MOV CX, 5
ADD_LP:
    MOV AX, A[SI]
    ADD AX, B[SI]
    MOV ARR_C[SI], AX
    ADD SI, 2
    LOOP ADD_LP

    XOR SI, SI
    MOV CX, 5
OUT_LP:
    MOV AX, ARR_C[SI]
    CALL OUT_DEC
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

OUT_DEC PROC NEAR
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
OUT_DEC ENDP

    END START""",
            "explanation": (
                "1. 使用 `.MODEL SMALL` 简化段定义时，数据段地址符号为 `@DATA`，程序入口需执行 `MOV AX, @DATA / MOV DS, AX`。\n"
                "2. 输出结果为 `20 30 40 50 60`。"
            ),
        },
        {
            "id": "ch5_min_max_3nums",
            "group_id": "ch5_max_of_3",
            "topic": "branching",
            "source_refs": ["第七章2.ppt#节选18"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：输入或预置 3 个带符号字变量 `A, B, C`，找出其中的最大值存入 `MAX3` 并输出。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    VAL_A DW -15
    VAL_B DW 42
    VAL_C DW 18
    MAX3  DW ?
    MSG   DB 'MAX(A,B,C) = $'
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

    MOV AX, VAL_A
    CMP VAL_B, AX
    JLE CHK_C
    MOV AX, VAL_B
CHK_C:
    CMP VAL_C, AX
    JLE SAVE_M
    MOV AX, VAL_C
SAVE_M:
    MOV MAX3, AX

    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AX, MAX3
    CALL PRINT_S16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H

PRINT_S16 PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    TEST AX, AX
    JNS PS_P
    PUSH AX
    MOV DL, '-'
    MOV AH, 02H
    INT 21H
    POP AX
    NEG AX
PS_P:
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
PRINT_S16 ENDP

CODE ENDS
    END START""",
            "explanation": (
                "1. 先设 `AX=A`，依次与 `B`、`C` 做有符号比较（`JLE` 跳过更新），简洁高效。"
            ),
        },
        {
            "id": "ch5_star_triangle",
            "group_id": "ch5_nested_stars",
            "topic": "loops_arrays",
            "source_refs": ["汇编1027.ppt#节选15"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：使用双重循环输出 7 行等腰星号金字塔图案。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ROWS EQU 7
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

    MOV BX, 1               ; 当前行号 r = 1..7
ROW_LP:
    ; 打印 ROWS - r 个空格
    MOV CX, ROWS
    SUB CX, BX
    JCXZ STARS
SP_LP:
    MOV DL, ' '
    MOV AH, 02H
    INT 21H
    LOOP SP_LP

STARS:
    ; 打印 2*r - 1 个 '*'
    MOV CX, BX
    SHL CX, 1
    DEC CX
ST_LP:
    MOV DL, '*'
    MOV AH, 02H
    INT 21H
    LOOP ST_LP

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

    INC BX
    CMP BX, ROWS
    JBE ROW_LP

    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 第 `r` 行打印 `ROWS - r` 个前导空格和 `2*r - 1` 个星号，最后一行 `ROWS - r = 0` 时用 `JCXZ` 跳过空格循环避免回绕。"
            ),
        },
        {
            "id": "ch5_linear_search_word",
            "group_id": "ch5_linear_search",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：使用串扫描指令 `REPNE SCASW` 在字数组 `TABLE` 中查找目标值 `KEY`，"
                "若找到输出其 0-based 下标，否则输出 `Not found.`。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    TABLE DW 105, 210, 315, 420, 525, 630, 735, 840
    LEN   EQU 8
    KEY   DW 525
    M_OK  DB 'Found at index: $'
    M_NO  DB 'Not found.', 0DH, 0AH, '$'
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

    LEA DI, TABLE
    MOV AX, KEY
    MOV CX, LEN
    REPNE SCASW
    JNE NOT_F

    ; 命中时 DI 已多前移 2 字节，下标 = (LEN - 1) - CX
    MOV AX, LEN - 1
    SUB AX, CX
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

NOT_F:
    LEA DX, M_NO
    MOV AH, 09H
    INT 21H
DONE:
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. `REPNE SCASW` 比较 `AX` 与 `ES:[DI]` 并自动使 `DI += 2, CX -= 1`；必须保证 `ES=DATA` 且 `CLD`。\n"
                "2. 查找 `525` 时循环 5 次命中，剩余 `CX=3`，下标 `8-1-3 = 4`。"
            ),
        },
        {
            "id": "ch5_insertion_sort_word",
            "group_id": "ch5_insertion_sort",
            "topic": "sorting_searching",
            "source_refs": ["第五章2.ppt#节选9"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：用直接插入排序将带符号字数组 `ARR`（8 个元素）按升序排列并打印。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR  DW 34, -12, 8, 99, 0, -5, 21, 13
    LEN  EQU 8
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

    MOV SI, 2               ; i = 1 (字节偏移 2)
OUT_INS:
    MOV AX, ARR[SI]         ; key = ARR[i]
    MOV DI, SI
    SUB DI, 2               ; j = i - 1
IN_INS:
    CMP DI, 0
    JL  PLACE_KEY
    CMP ARR[DI], AX
    JLE PLACE_KEY
    MOV DX, ARR[DI]
    MOV ARR[DI+2], DX
    SUB DI, 2
    JMP IN_INS
PLACE_KEY:
    MOV ARR[DI+2], AX
    ADD SI, 2
    CMP SI, LEN * 2
    JB  OUT_INS

    XOR SI, SI
    MOV CX, LEN
OUT_LP:
    MOV AX, ARR[SI]
    CALL PRINT_S16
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
                "1. 内层循环以 `DI` 作为有符号字节偏移向 0 回退（当 `DI` 减到 `-2` 时 `CMP DI, 0 / JL` 退出），将大于 `key` 的元素后移一位。\n"
                "2. 输出 `-12 -5 0 8 13 21 34 99`。"
            ),
        },
        {
            "id": "ch5_dec_to_octal",
            "group_id": "ch5_dec_to_octal",
            "topic": "radix_conversion",
            "source_refs": ["汇编1124.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将无符号 16 位字变量 `NUM = 519` 转换为八进制字符串并打印（例如 `1007Q`）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    NUM  DW 519
    MSG  DB 'Octal = $'
    CRLF DB 'Q', 0DH, 0AH, '$'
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

    MOV AX, NUM
    XOR CX, CX
    MOV BX, 8
OCT_DIV:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    OR  AX, AX
    JNZ OCT_DIV
OCT_OUT:
    POP DX
    ADD DL, '0'
    MOV AH, 02H
    INT 21H
    LOOP OCT_OUT

    LEA DX, CRLF
    MOV AH, 09H
    INT 21H
    MOV AX, 4C00H
    INT 21H
CODE ENDS
    END START""",
            "explanation": (
                "1. 除 8 取余压栈法可泛化到任意进制输出；`519 = 1*512 + 0*64 + 0*8 + 7`，输出 `1007Q`。"
            ),
        },
        {
            "id": "ch5_reverse_word_array",
            "group_id": "ch5_reverse_array",
            "topic": "loops_arrays",
            "source_refs": ["第五章2.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：将字数组 `ARR`（7 个元素）原地逆序并打印逆序结果。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    ARR  DW 10, 20, 30, 40, 50, 60, 70
    LEN  EQU 7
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

    LEA SI, ARR
    LEA DI, ARR + (LEN - 1) * 2
REV_LP:
    CMP SI, DI
    JAE REV_DONE
    MOV AX, [SI]
    XCHG AX, [DI]
    MOV [SI], AX
    ADD SI, 2
    SUB DI, 2
    JMP REV_LP

REV_DONE:
    XOR SI, SI
    MOV CX, LEN
OUT_LP:
    MOV AX, ARR[SI]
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
                "1. 首尾双指针 `SI`、`DI` 向中间靠拢，通过 `XCHG AX, [DI]` 原地交换，遇 `SI >= DI` 结束。"
            ),
        },
        {
            "id": "ch5_calc_four_ops",
            "group_id": "ch5_simple_calc",
            "topic": "branching",
            "source_refs": ["汇编1013.ppt"],
            "instruction": (
                "编写 8086 汇编程序（16 位 EXE）：从键盘依次输入两位无符号十进制数 A、运算符（`+`/`-`/`*`/`/`）和无符号十进制数 B，"
                "计算并输出结果（除法检测除数为 0）。"
            ),
            "reference_code": """.8086
DATA SEGMENT
    PA   DB 'Enter A: $'
    POPM DB 0DH, 0AH, 'Operator (+ - * /): $'
    PB   DB 0DH, 0AH, 'Enter B: $'
    MRES DB 0DH, 0AH, 'Result = $'
    MDZ  DB 0DH, 0AH, 'Error: Divide by zero!', 0DH, 0AH, '$'
    MBAD DB 0DH, 0AH, 'Unknown operator!', 0DH, 0AH, '$'
    CRLF DB 0DH, 0AH, '$'
    VALA DW 0
    VALB DW 0
    OPCH DB 0
DATA ENDS

STACK SEGMENT STACK
    DW 64 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX

    LEA DX, PA
    MOV AH, 09H
    INT 21H
    CALL READ_U16
    MOV VALA, BX

    LEA DX, POPM
    MOV AH, 09H
    INT 21H
    MOV AH, 01H
    INT 21H
    MOV OPCH, AL

    LEA DX, PB
    MOV AH, 09H
    INT 21H
    CALL READ_U16
    MOV VALB, BX

    MOV AL, OPCH
    CMP AL, '+'
    JE  DO_ADD
    CMP AL, '-'
    JE  DO_SUB
    CMP AL, '*'
    JE  DO_MUL
    CMP AL, '/'
    JE  DO_DIV
    LEA DX, MBAD
    MOV AH, 09H
    INT 21H
    JMP DONE

DO_ADD:
    MOV AX, VALA
    ADD AX, VALB
    JMP SHOW_S
DO_SUB:
    MOV AX, VALA
    SUB AX, VALB
    JMP SHOW_S
DO_MUL:
    MOV AX, VALA
    MUL VALB
    JMP SHOW_S
DO_DIV:
    CMP VALB, 0
    JE  DIV_ZERO
    MOV AX, VALA
    XOR DX, DX
    DIV VALB
    JMP SHOW_S

DIV_ZERO:
    LEA DX, MDZ
    MOV AH, 09H
    INT 21H
    JMP DONE

SHOW_S:
    PUSH AX
    LEA DX, MRES
    MOV AH, 09H
    INT 21H
    POP AX
    CALL PRINT_S16
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H

DONE:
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
R2: RET
READ_U16 ENDP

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
                "1. 交互读入 `A`、运算符、`B`，分支计算四则运算；减法允许负数输出，除法先判 `VALB == 0` 避免触发 `INT 0` 除法错中断。"
            ),
        },
    ]
