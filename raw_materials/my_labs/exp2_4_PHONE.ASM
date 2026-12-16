;=============================================================================
; 实验 2.4 : 查找电话号码 (PHONE.ASM)
; 兼容汇编器: MASM 5.0/6.x / JWasm (-mz)
; 运行环境  : DOSBox 0.74 (16-bit Real Mode DOS)
; 功能说明  :
;   1. 建立最多可存放 50 项的电话号码表 tel_tab，每项 28 字节：
;      前 20 字节存放人名（不足补空格），后 8 字节存放电话号码（不足补空格）。
;   2. 循环接收人名与电话号码输入；在 "Input name:" 处直接按回车结束输入
;      （或存满 50 项自动结束）。
;   3. 输入结束后调用 name_sort 按人名 ASCII 字典序升序排序。
;   4. 循环询问是否查号，支持 Y/y 继续查号、N/n 退出；查号使用折半查找，
;      按题目规定格式输出结果。
;=============================================================================

MAX_ENTRIES EQU 50
NAME_LEN    EQU 20
TEL_LEN     EQU 8
REC_LEN     EQU NAME_LEN + TEL_LEN      ; 每条记录 28 字节

;-----------------------------------------------------------------------------
; 数据段
;-----------------------------------------------------------------------------
DATA SEGMENT
    tel_tab      DB MAX_ENTRIES * REC_LEN DUP(' ') ; 电话号码表 (50 * 28 = 1400 字节)
    name_count   DW 0                              ; 当前有效记录数 (0..50)
    cur_offset   DW 0                              ; 当前待写入记录在 tel_tab 中的偏移

    ; DOS INT 21H / AH=0AH 缓冲输入结构:
    ;   字节0: 最大字符数(含回车0DH)
    ;   字节1: 实际读入字符数(不含0DH)
    ;   字节2..: 输入字符内容
    in_name_buf  DB NAME_LEN + 1                   ; 最多 20 个字符 + 1 个回车
                 DB ?
                 DB NAME_LEN + 1 DUP(?)

    in_tel_buf   DB TEL_LEN + 1                    ; 最多 8 个字符 + 1 个回车
                 DB ?
                 DB TEL_LEN + 1 DUP(?)

    name_work    DB NAME_LEN DUP(' ')              ; 规范化人名工作区 (20 字节)
    tel_work     DB TEL_LEN DUP(' ')               ; 规范化电话工作区 (8 字节)
    swap_buf     DB REC_LEN DUP(?)                 ; 排序交换临时缓冲区 (28 字节)

    found_flag   DB 0                              ; 查找标志: 1=找到, 0=未找到
    found_off    DW 0                              ; 找到记录在 tel_tab 中的字节偏移

    ; 提示信息与输出缓冲区
    msg_in_name  DB 'Input name:$'
    msg_in_tel   DB 'Input a telephone number:$'
    msg_full     DB 'Telephone table is full (50 entries).', 0DH, 0AH, '$'
    msg_ask      DB 'Do you want a telephone number?(Y/N)$'
    msg_name_q   DB 'name?$'
    msg_header   DB 'name                  tel.', 0DH, 0AH, '$'
    msg_notfound DB 'Not found.', 0DH, 0AH, '$'
    msg_crlf     DB 0DH, 0AH, '$'

    ; 格式化输出行: 20字节人名 + 2空格 + 8字节电话 + 回车换行 + '$'
    out_line     DB NAME_LEN DUP(' ')
                 DB '  '
                 DB TEL_LEN DUP(' ')
                 DB 0DH, 0AH, '$'
DATA ENDS

;-----------------------------------------------------------------------------
; 堆栈段
;-----------------------------------------------------------------------------
STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

;-----------------------------------------------------------------------------
; 代码段
;-----------------------------------------------------------------------------
CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK

;=============================================================================
; 主程序 MAIN
;=============================================================================
MAIN PROC FAR
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX                          ; 字符串指令(MOVSB/STOSB/CMPSB)共用 DATA 段

;---------- 第一阶段：循环输入人名与电话号码 ----------
INPUT_LOOP:
    CMP name_count, MAX_ENTRIES
    JB  PROMPT_NAME
    MOV DX, OFFSET msg_full
    MOV AH, 09H
    INT 21H
    JMP DO_SORT

PROMPT_NAME:
    MOV DX, OFFSET msg_in_name          ; 显示 'Input name:'
    MOV AH, 09H
    INT 21H

    CALL input_name                     ; 接收人名，返回实际有效长度 AL
    OR  AL, AL                          ; 空输入(直接按回车)表示输入结束
    JZ  DO_SORT

    CALL stor_name                      ; 将人名存入 tel_tab 当前项前 20 字节

    MOV DX, OFFSET msg_in_tel           ; 显示 'Input a telephone number:'
    MOV AH, 09H
    INT 21H

    CALL inphone                        ; 接收电话号码并存入 tel_tab 当前项后 8 字节

    ADD cur_offset, REC_LEN             ; 指向下一条记录槽位 (+28)
    INC name_count                      ; 记录总数 +1
    JMP INPUT_LOOP

;---------- 第二阶段：按人名对电话号码表排序 ----------
DO_SORT:
    CALL name_sort

;---------- 第三阶段：循环查询电话号码 ----------
QUERY_LOOP:
    MOV DX, OFFSET msg_ask              ; 显示 'Do you want a telephone number?(Y/N)'
    MOV AH, 09H
    INT 21H

WAIT_YN:
    MOV AH, 08H                         ; 无回显读单字符，屏蔽误按键
    INT 21H
    CMP AL, 'Y'
    JE  ACCEPT_Y
    CMP AL, 'y'
    JE  ACCEPT_Y
    CMP AL, 'N'
    JE  ACCEPT_N
    CMP AL, 'n'
    JE  ACCEPT_N
    JMP WAIT_YN

ACCEPT_N:
    MOV DL, AL                          ; 回显 N/n
    MOV AH, 02H
    INT 21H
    CALL print_crlf
    JMP EXIT_PROG

ACCEPT_Y:
    MOV DL, AL                          ; 回显 Y/y
    MOV AH, 02H
    INT 21H
    CALL print_crlf

    MOV DX, OFFSET msg_name_q           ; 显示 'name?'
    MOV AH, 09H
    INT 21H

    CALL input_name                     ; 接收待查人名到 name_work
    CALL name_search                    ; 在 tel_tab 中折半查找
    CALL printline                      ; 按格式输出结果或 Not found.
    JMP QUERY_LOOP

EXIT_PROG:
    MOV AX, 4C00H                       ; 正常返回 DOS
    INT 21H
MAIN ENDP

;=============================================================================
; 子程序: print_crlf
; 功能  : 输出回车换行 (CR + LF)
;=============================================================================
print_crlf PROC NEAR
    PUSH AX
    PUSH DX
    MOV DX, OFFSET msg_crlf
    MOV AH, 09H
    INT 21H
    POP DX
    POP AX
    RET
print_crlf ENDP

;=============================================================================
; 子程序: input_name
; 功能  : 从键盘接收人名，存入规范化 20 字节缓冲区 name_work（右侧补空格）
; 出口  : AL = 实际有效字符数 (0 表示用户直接按回车)
;=============================================================================
input_name PROC NEAR
    PUSH BX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI

    ; 1. 将 name_work 全部初始化为空格 (20H)
    CLD
    MOV DI, OFFSET name_work
    MOV CX, NAME_LEN
    MOV AL, ' '
    REP STOSB

    ; 2. 使用 DOS 0AH 功能读入一行字符串
    MOV DX, OFFSET in_name_buf
    MOV AH, 0AH
    INT 21H
    CALL print_crlf

    ; 3. 拷贝有效字符到 name_work，并过滤可能残留的 LF (0AH)
    MOV CL, in_name_buf + 1
    XOR CH, CH
    MOV SI, OFFSET in_name_buf + 2
    MOV DI, OFFSET name_work
    XOR BX, BX                          ; BX 记录有效字符数
    JCXZ IN_NAME_DONE

IN_NAME_COPY:
    LODSB
    CMP AL, 0AH                         ; 忽略重定向输入可能带来的 LF
    JE  IN_NAME_NEXT
    CMP BX, NAME_LEN
    JAE IN_NAME_NEXT
    STOSB
    INC BX
IN_NAME_NEXT:
    DEC CX
    JNZ IN_NAME_COPY

IN_NAME_DONE:
    MOV AL, BL                          ; 返回有效字符数

    POP DI
    POP SI
    POP DX
    POP CX
    POP BX
    RET
input_name ENDP

;=============================================================================
; 子程序: stor_name
; 功能  : 将 name_work 中的 20 字节人名存入 tel_tab[cur_offset]
;=============================================================================
stor_name PROC NEAR
    PUSH CX
    PUSH SI
    PUSH DI

    CLD
    MOV SI, OFFSET name_work
    MOV DI, OFFSET tel_tab
    ADD DI, cur_offset
    MOV CX, NAME_LEN
    REP MOVSB

    POP DI
    POP SI
    POP CX
    RET
stor_name ENDP

;=============================================================================
; 子程序: inphone
; 功能  : 接收电话号码（最多 8 字符，右侧补空格），
;         存入 tel_tab[cur_offset + NAME_LEN]
;=============================================================================
inphone PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI

    ; 1. 将 tel_work 初始化为空格
    CLD
    MOV DI, OFFSET tel_work
    MOV CX, TEL_LEN
    MOV AL, ' '
    REP STOSB

    ; 2. 读取电话号码
    MOV DX, OFFSET in_tel_buf
    MOV AH, 0AH
    INT 21H
    CALL print_crlf

    ; 3. 拷贝有效字符到 tel_work
    MOV CL, in_tel_buf + 1
    XOR CH, CH
    MOV SI, OFFSET in_tel_buf + 2
    MOV DI, OFFSET tel_work
    XOR BX, BX
    JCXZ STORE_TEL

IN_TEL_COPY:
    LODSB
    CMP AL, 0AH
    JE  IN_TEL_NEXT
    CMP BX, TEL_LEN
    JAE IN_TEL_NEXT
    STOSB
    INC BX
IN_TEL_NEXT:
    DEC CX
    JNZ IN_TEL_COPY

STORE_TEL:
    ; 4. 存入 tel_tab 当前记录的后 8 字节
    MOV SI, OFFSET tel_work
    MOV DI, OFFSET tel_tab
    ADD DI, cur_offset
    ADD DI, NAME_LEN
    MOV CX, TEL_LEN
    REP MOVSB

    POP DI
    POP SI
    POP DX
    POP CX
    POP BX
    POP AX
    RET
inphone ENDP

;=============================================================================
; 子程序: name_sort
; 功能  : 采用带提前终止标志的冒泡排序，按人名(20 字节) ASCII 升序
;         对 tel_tab 中前 name_count 条记录（每条 28 字节）排序
;=============================================================================
name_sort PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI
    PUSH BP

    MOV BX, name_count
    CMP BX, 1                           ; 0 条或 1 条记录无需排序
    JLE SORT_DONE
    DEC BX                              ; 外层循环次数 = N - 1

SORT_OUTER:
    XOR DL, DL                          ; DL = 本趟是否发生交换标志 (0=否, 1=是)
    MOV CX, BX                          ; 内层比较对数 = BX
    MOV SI, OFFSET tel_tab              ; SI 指向当前记录 j

SORT_INNER:
    MOV DI, SI
    ADD DI, REC_LEN                     ; DI 指向相邻下一条记录 j+1

    ; 比较记录 j 与记录 j+1 的前 20 字节人名
    PUSH CX
    PUSH SI
    PUSH DI
    CLD
    MOV CX, NAME_LEN
    REPE CMPSB                          ; 比较 DS:[SI] 与 ES:[DI]
    POP DI                              ; POP 不影响标志位
    POP SI
    POP CX
    JBE NO_SWAP                         ; 若 tel_tab[j] <= tel_tab[j+1]，不交换

    ; 交换完整的 28 字节记录 (含人名和电话号码)
    PUSH CX
    PUSH SI
    PUSH DI
    CLD
    ; Step 1: swap_buf <- tel_tab[j]
    MOV DI, OFFSET swap_buf
    MOV CX, REC_LEN
    REP MOVSB
    ; Step 2: tel_tab[j] <- tel_tab[j+1]
    MOV BP, SP
    MOV SI, [BP]                        ; 原 DI (tel_tab[j+1])
    MOV DI, [BP + 2]                    ; 原 SI (tel_tab[j])
    MOV CX, REC_LEN
    REP MOVSB
    ; Step 3: tel_tab[j+1] <- swap_buf
    MOV SI, OFFSET swap_buf
    MOV DI, [BP]                        ; 原 DI (tel_tab[j+1])
    MOV CX, REC_LEN
    REP MOVSB
    POP DI
    POP SI
    POP CX

    MOV DL, 1                           ; 记录本趟发生过交换

NO_SWAP:
    ADD SI, REC_LEN                     ; 移动到下一条记录
    DEC CX
    JNZ SORT_INNER

    TEST DL, DL                         ; 若本趟无交换，说明已有序，提前结束
    JZ  SORT_DONE
    DEC BX
    JNZ SORT_OUTER

SORT_DONE:
    POP BP
    POP DI
    POP SI
    POP DX
    POP CX
    POP BX
    POP AX
    RET
name_sort ENDP

;=============================================================================
; 子程序: name_search
; 功能  : 在已按人名升序排列的 tel_tab 中使用折半查找匹配 name_work
; 出口  : found_flag = 1 且 found_off = 记录偏移 (找到)
;         found_flag = 0 (未找到)
;=============================================================================
name_search PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI

    MOV found_flag, 0
    MOV DX, name_count
    CMP DX, 0
    JLE SEARCH_EXIT

    XOR BX, BX                          ; BX = low = 0
    DEC DX                              ; DX = high = name_count - 1

SEARCH_LOOP:
    CMP BX, DX                          ; 有符号比较: low > high 则查找失败
    JG  SEARCH_EXIT

    MOV AX, BX
    ADD AX, DX
    SHR AX, 1                           ; AX = mid = (low + high) / 2

    PUSH DX                             ; 保存 high
    PUSH AX                             ; 保存 mid

    MOV CX, REC_LEN
    MUL CX                              ; AX = mid * 28 (DX 清零)
    MOV DI, OFFSET tel_tab
    ADD DI, AX                          ; DI -> tel_tab[mid]
    MOV SI, OFFSET name_work            ; SI -> 待查人名
    CLD
    MOV CX, NAME_LEN
    REPE CMPSB                          ; 比较 name_work 与 tel_tab[mid]

    JE  SEARCH_FOUND                    ; 相等 -> 找到!
    JB  SEARCH_LEFT                     ; name_work < tel_tab[mid] -> 查左半区

    ; name_work > tel_tab[mid] -> 查右半区: low = mid + 1
    POP AX                              ; AX = mid
    POP DX                              ; 恢复 high
    INC AX
    MOV BX, AX
    JMP SEARCH_LOOP

SEARCH_LEFT:
    ; name_work < tel_tab[mid] -> 查左半区: high = mid - 1
    POP AX                              ; AX = mid
    POP DX                              ; 丢弃旧 high
    DEC AX
    MOV DX, AX
    JMP SEARCH_LOOP

SEARCH_FOUND:
    MOV found_off, AX                   ; AX 仍保存着 mid * 28
    MOV found_flag, 1
    POP AX                              ; 清理栈中保存的 mid
    POP DX                              ; 清理栈中保存的 high

SEARCH_EXIT:
    POP DI
    POP SI
    POP DX
    POP CX
    POP BX
    POP AX
    RET
name_search ENDP

;=============================================================================
; 子程序: printline
; 功能  : 根据查找结果按题目要求格式输出人名及电话号码
;=============================================================================
printline PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI

    CMP found_flag, 0
    JE  PRINT_NOT_FOUND

    ; 1. 输出表头: "name                  tel."
    MOV DX, OFFSET msg_header
    MOV AH, 09H
    INT 21H

    ; 2. 拼接输出行: 20字节人名 + 2空格 + 8字节电话
    CLD
    MOV SI, OFFSET tel_tab
    ADD SI, found_off
    MOV DI, OFFSET out_line
    MOV CX, NAME_LEN
    REP MOVSB                           ; 复制人名

    ADD DI, 2                           ; 跳过 2 个分隔空格
    MOV CX, TEL_LEN
    REP MOVSB                           ; 复制紧跟在后的 8 字节电话号码

    ; 3. 输出整行结果
    MOV DX, OFFSET out_line
    MOV AH, 09H
    INT 21H
    JMP PRINT_EXIT

PRINT_NOT_FOUND:
    MOV DX, OFFSET msg_notfound
    MOV AH, 09H
    INT 21H

PRINT_EXIT:
    POP DI
    POP SI
    POP DX
    POP CX
    POP AX
    RET
printline ENDP

CODE ENDS
    END MAIN
