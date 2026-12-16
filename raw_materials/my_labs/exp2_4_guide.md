# 实验 2.4 查找电话号码（`phone`）代码解析与 DOSBox 编译运行指导

---

## 一、实验要求与实现概览

本实验对应《IBM-PC 汇编语言程序设计实验教程》**实验 2.4 查找电话号码（`phone`）**，所有文件已保存在目录：

`%USERPROFILE%\.gemini\antigravity\scratch\exp2_4_phone`

| 实验要求 | 本程序实现方式 |
| :--- | :--- |
| 建立可存放 50 项的电话号码表 `tel_tab`（人名 20 字符 + 电话 8 字符） | `tel_tab DB 50 * 28 DUP(' ')`，共 1400 字节，每项 28 字节定长记录 |
| 接收输入人名及电话号码并加入表内 | 主循环调用 `input_name` → `stor_name` → `inphone`，在 `Input name:` 处直接按回车或存满 50 项时结束输入 |
| 有新输入后按人名对电话号码表重新排序 | 输入完成后调用 `name_sort` 对 `tel_tab` 按 20 字节人名 ASCII 字典序升序排序 |
| 接收待查人名并查出号码，按指定格式显示 | 循环询问 `Do you want a telephone number?(Y/N)`；选 `Y/y` 后调用 `input_name` → `name_search`（折半查找）→ `printline` 按对齐格式输出；选 `N/n` 退出 |
| 实验报告附加要求：模块层次图 & 各模块说明 | 见本文第二、四节 |

---

## 二、程序模块层次图

```mermaid
flowchart TD
    MAIN["MAIN (主程序)"]
    MAIN --> IN["input_name (接收并规范化人名)"]
    MAIN --> SN["stor_name (存入人名至 tel_tab)"]
    MAIN --> IP["inphone (接收并存入电话号码)"]
    MAIN --> NS["name_sort (按人名冒泡排序)"]
    MAIN --> NSH["name_search (折半查找人名)"]
    MAIN --> PL["printline (格式化输出结果)"]
    IN --> CRLF["print_crlf (输出回车换行)"]
    IP --> CRLF
    MAIN --> CRLF
```

文本树形结构（可直接贴入实验报告）：

```text
MAIN (主程序)
├── input_name   (接收人名并规范化为 20 字节)
│   └── print_crlf
├── stor_name    (将 20 字节人名存入 tel_tab)
├── inphone      (接收电话号码并存入 tel_tab 后 8 字节)
│   └── print_crlf
├── name_sort    (对 tel_tab 按人名升序排序)
├── name_search  (在有序 tel_tab 中折半查找人名)
├── printline    (按格式显示表头、人名和电话号码，或未找到提示)
└── print_crlf   (输出回车换行)
```

---

## 三、数据结构与内存布局设计

### 1. 电话号码表 `tel_tab`

每条记录占固定 **28 字节（`REC_LEN = 28`）**，共 50 条记录（`50 × 28 = 1400` 字节）：

```text
偏移 +0                  偏移 +20        偏移 +28
+------------------------+---------------+
|   人名 (20 字节)       | 电话 (8 字节) |   ← 第 0 条记录 (偏移 0)
+------------------------+---------------+
|   人名 (20 字节)       | 电话 (8 字节) |   ← 第 1 条记录 (偏移 28)
+------------------------+---------------+
|          ...           |      ...      |
+------------------------+---------------+
|   人名 (20 字节)       | 电话 (8 字节) |   ← 第 49 条记录 (偏移 1372)
+------------------------+---------------+
```

- **右补空格规范化**：输入人名不足 20 字符时右侧补空格 `20H`；电话号码不足 8 字符时右侧补空格 `20H`。这样做有两个核心好处：
  1. 排序与查找时，只需统一用 `MOV CX, 20` + `REPE CMPSB` 即可精确比较两个人名；
  2. 显示时直接按定长复制到输出行缓冲区 `out_line`，天然保持列对齐。

### 2. DOS `INT 21H / AH=0AH` 缓冲输入结构

DOS 功能 `0AH` 要求缓冲区满足如下 3 段格式：

| 相对偏移 | 大小 | 含义 |
| :---: | :---: | :--- |
| `+0` | 1 字节 | 预先填入允许输入的最大字符数（**包含**末尾回车符 `0DH`）。例如 `in_name_buf` 填 `21`（最多 20 字符 + 1 回车），`in_tel_buf` 填 `9`（最多 8 字符 + 1 回车） |
| `+1` | 1 字节 | DOS 返回的实际键入字符数（**不含** `0DH`） |
| `+2..` | 若干字节 | DOS 写入的字符序列，以 `0DH` 结尾 |

### 3. 输出对齐设计

- 表头 `msg_header`：`'name                  tel.'`（`name` 4 字符 + 18 空格 = `tel.` 从第 22 列开始）。
- 输出行 `out_line`：`20 字节人名` + `2 个空格` + `8 字节电话号码` + `0DH, 0AH, '$'`（电话号码也从第 22 列开始）。
- 即使人名填满 20 个字符，与电话号码之间仍有 2 个空格清晰分隔，且与表头 `tel.` 严格纵向对齐。

---

## 四、各模块详细说明与代码分析

### 1. 主程序 `MAIN`

主程序采用清晰的三阶段控制流：

1. **初始化段寄存器**：将 `DATA` 段地址同时装入 `DS` 和 `ES`（因为 8086 串操作指令 `MOVSB`、`STOSB`、`CMPSB` 的目的串默认使用 `ES:DI`）。
2. **第一阶段（录入循环 `INPUT_LOOP`）**：
   - 先检查 `name_count < 50`，若已满则显示提示并转入排序；
   - 显示 `'Input name:'`，调用 `input_name`；
   - 若返回有效字符数 `AL == 0`（用户直接按回车），则认为输入结束，跳转到 `DO_SORT`；
   - 否则调用 `stor_name` 保存人名，显示 `'Input a telephone number:'`，调用 `inphone` 读入并保存电话，随后 `cur_offset += 28`、`name_count += 1` 继续循环。
3. **第二阶段（排序 `DO_SORT`）**：调用 `name_sort` 对整张表按人名升序排序。
4. **第三阶段（循环查号 `QUERY_LOOP`）**：
   - 显示 `'Do you want a telephone number?(Y/N)'`；
   - 使用 `INT 21H / AH=08H`（无回显读单字符）过滤非法按键，仅在按下 `Y`/`y`/`N`/`n` 时回显并换行；
   - 按 `N`/`n` 调用 `INT 21H / AH=4CH` 正常退出；
   - 按 `Y`/`y` 显示 `'name?'`，依次调用 `input_name`、`name_search`、`printline`，然后回到 `QUERY_LOOP` 继续询问。

### 2. `input_name` 子程序

- **入口**：无。
- **出口**：规范化后的 20 字节人名存放在 `name_work`；`AL` 返回实际有效字符数（`0` 表示空回车）。
- **核心逻辑**：
  1. 用 `CLD` + `REP STOSB` 将 `name_work` 全部清为空格 `' '`；
  2. 调用 `INT 21H / AH=0AH` 读入一行，并调用 `print_crlf` 换行（因为 `0AH` 只回显回车 `0DH` 不换行）；
  3. 遍历 `in_name_buf + 2` 处的 `in_name_buf + 1` 个字符，逐字节复制到 `name_work`，同时跳过可能因重定向产生的 `0AH`（LF）字符，并以 `BX` 统计有效长度返回至 `AL`。

### 3. `stor_name` 子程序

- **入口**：`name_work` 中已就绪的 20 字节人名，`cur_offset` 指向当前记录槽位偏移。
- **出口**：`tel_tab[cur_offset .. cur_offset+19]` 写入完成。
- **核心逻辑**：设置 `SI = OFFSET name_work`、`DI = OFFSET tel_tab + cur_offset`、`CX = 20`，一条 `REP MOVSB` 完成定长拷贝。

### 4. `inphone` 子程序

- **入口**：`cur_offset` 指向当前记录偏移。
- **出口**：将读入并右补空格的 8 字节电话号码写入 `tel_tab[cur_offset + 20 .. cur_offset + 27]`。
- **核心逻辑**：与 `input_name` 类似，先清 `tel_work` 为 8 个空格，通过 `INT 21H / AH=0AH` 最多接收 8 个字符并换行，复制有效字符后用 `REP MOVSB` 写入当前记录后 8 字节。

### 5. `name_sort` 子程序

- **算法**：带提前终止标志（`DL`）的**冒泡排序**，按 20 字节人名无符号 ASCII 字典序升序排列。
- **关键实现细节**：
  1. 若 `name_count <= 1`，直接跳过排序；
  2. 外层计数 `BX` 从 `N - 1` 递减到 `1`，内层指针 `SI` 指向记录 `j`，`DI = SI + 28` 指向记录 `j + 1`；
  3. 比较前先 `PUSH CX / SI / DI`，执行 `MOV CX, 20; REPE CMPSB`，再 `POP DI / SI / CX`。**关键点**：8086 的 `POP` 指令不改变标志寄存器 `FLAGS`，因此 `POP` 之后可以直接用 `JBE NO_SWAP` 判断 `tel_tab[j] <= tel_tab[j+1]`；
  4. 当 `tel_tab[j] > tel_tab[j+1]` 时，必须交换**完整的 28 字节记录**（人名与电话号码绑定移动）。借助 `swap_buf` 和栈帧指针 `BP`（`[BP]` 为 `tel_tab[j+1]` 地址，`[BP+2]` 为 `tel_tab[j]` 地址）分三步 `REP MOVSB` 完成交换，并将 `DL` 置 `1`；
  5. 若整趟内层循环 `DL == 0`，说明表已完全有序，提前退出排序。

### 6. `name_search` 子程序

- **算法**：由于 `tel_tab` 已经由 `name_sort` 排好序，本子程序采用时间复杂度为 $O(\log n)$ 的**折半查找（二分查找）**。
- **入口**：`name_work`（20 字节待查人名）、`name_count`（有效记录数）。
- **出口**：找到时 `found_flag = 1` 且 `found_off = mid × 28`；未找到时 `found_flag = 0`。
- **关键实现细节**：
  1. `BX` 存下界 `low = 0`，`DX` 存上界 `high = name_count - 1`；
  2. 循环条件 `CMP BX, DX` 后必须使用**有符号跳转 `JG SEARCH_EXIT`**。原因：当待查人名小于第 0 项时，`mid = 0`，下一步 `high = mid - 1 = -1 (0FFFFH)`；若误用无符号 `JA`，会把 `0FFFFH` 当作 `65535` 导致越界死循环，而有符号 `JG` 可以正确判定 `0 > -1` 并退出；
  3. `mid = (low + high) / 2` 用 `ADD AX, DX` + `SHR AX, 1` 实现（因为 `low, high <= 49`，和不超过 98，不会溢出）；
  4. 计算偏移 `mid * 28` 时，`MUL CX` 会把高位清零写入 `DX`，因此在乘法前先 `PUSH DX`、`PUSH AX` 保存 `high` 和 `mid`；
  5. `REPE CMPSB` 计算的是 `DS:[SI] - ES:[DI]`（即 `name_work - tel_tab[mid]`）：
     - `JE`：相等，记录 `found_off = AX`（此时 `AX` 仍保存 `mid * 28`），置 `found_flag = 1`；
     - `JB`：`name_work < tel_tab[mid]`，令 `high = mid - 1` 查左半区；
     - 否则 `name_work > tel_tab[mid]`，令 `low = mid + 1` 查右半区。

### 7. `printline` 子程序

- 若 `found_flag == 0`，输出 `Not found.`；
- 若 `found_flag == 1`，先输出表头 `msg_header`，再从 `tel_tab + found_off` 依次复制 20 字节人名到 `out_line+0`、跳过 2 个分隔空格、复制紧随其后的 8 字节电话号码到 `out_line+22`，最后调用 `INT 21H / AH=09H` 整行输出。

---

## 五、完整汇编源代码（`PHONE.ASM`）

```asm
;=============================================================================
; 实验 2.4 : 查找电话号码 (PHONE.ASM)
; 兼容汇编器: MASM 5.0/6.x / JWasm (-mz)
; 运行环境  : DOSBox 0.74 (16-bit Real Mode DOS)
;=============================================================================

MAX_ENTRIES EQU 50
NAME_LEN    EQU 20
TEL_LEN     EQU 8
REC_LEN     EQU NAME_LEN + TEL_LEN      ; 每条记录 28 字节

DATA SEGMENT
    tel_tab      DB MAX_ENTRIES * REC_LEN DUP(' ') ; 电话号码表 (50 * 28 = 1400 字节)
    name_count   DW 0                              ; 当前有效记录数 (0..50)
    cur_offset   DW 0                              ; 当前待写入记录在 tel_tab 中的偏移

    in_name_buf  DB NAME_LEN + 1                   ; DOS 0AH 缓冲: 最多 20 字符 + CR
                 DB ?
                 DB NAME_LEN + 1 DUP(?)

    in_tel_buf   DB TEL_LEN + 1                    ; DOS 0AH 缓冲: 最多 8 字符 + CR
                 DB ?
                 DB TEL_LEN + 1 DUP(?)

    name_work    DB NAME_LEN DUP(' ')              ; 规范化人名工作区 (20 字节)
    tel_work     DB TEL_LEN DUP(' ')               ; 规范化电话工作区 (8 字节)
    swap_buf     DB REC_LEN DUP(?)                 ; 排序交换临时缓冲区 (28 字节)

    found_flag   DB 0                              ; 查找标志: 1=找到, 0=未找到
    found_off    DW 0                              ; 找到记录在 tel_tab 中的字节偏移

    msg_in_name  DB 'Input name:$'
    msg_in_tel   DB 'Input a telephone number:$'
    msg_full     DB 'Telephone table is full (50 entries).', 0DH, 0AH, '$'
    msg_ask      DB 'Do you want a telephone number?(Y/N)$'
    msg_name_q   DB 'name?$'
    msg_header   DB 'name                  tel.', 0DH, 0AH, '$'
    msg_notfound DB 'Not found.', 0DH, 0AH, '$'
    msg_crlf     DB 0DH, 0AH, '$'

    out_line     DB NAME_LEN DUP(' ')
                 DB '  '
                 DB TEL_LEN DUP(' ')
                 DB 0DH, 0AH, '$'
DATA ENDS

STACK SEGMENT STACK
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, ES:DATA, SS:STACK

MAIN PROC FAR
    MOV AX, DATA
    MOV DS, AX
    MOV ES, AX

;---------- 第一阶段：循环输入人名与电话号码 ----------
INPUT_LOOP:
    CMP name_count, MAX_ENTRIES
    JB  PROMPT_NAME
    MOV DX, OFFSET msg_full
    MOV AH, 09H
    INT 21H
    JMP DO_SORT

PROMPT_NAME:
    MOV DX, OFFSET msg_in_name
    MOV AH, 09H
    INT 21H

    CALL input_name
    OR  AL, AL
    JZ  DO_SORT

    CALL stor_name

    MOV DX, OFFSET msg_in_tel
    MOV AH, 09H
    INT 21H

    CALL inphone

    ADD cur_offset, REC_LEN
    INC name_count
    JMP INPUT_LOOP

;---------- 第二阶段：按人名对电话号码表排序 ----------
DO_SORT:
    CALL name_sort

;---------- 第三阶段：循环查询电话号码 ----------
QUERY_LOOP:
    MOV DX, OFFSET msg_ask
    MOV AH, 09H
    INT 21H

WAIT_YN:
    MOV AH, 08H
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
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    CALL print_crlf
    JMP EXIT_PROG

ACCEPT_Y:
    MOV DL, AL
    MOV AH, 02H
    INT 21H
    CALL print_crlf

    MOV DX, OFFSET msg_name_q
    MOV AH, 09H
    INT 21H

    CALL input_name
    CALL name_search
    CALL printline
    JMP QUERY_LOOP

EXIT_PROG:
    MOV AX, 4C00H
    INT 21H
MAIN ENDP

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

input_name PROC NEAR
    PUSH BX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI

    CLD
    MOV DI, OFFSET name_work
    MOV CX, NAME_LEN
    MOV AL, ' '
    REP STOSB

    MOV DX, OFFSET in_name_buf
    MOV AH, 0AH
    INT 21H
    CALL print_crlf

    MOV CL, in_name_buf + 1
    XOR CH, CH
    MOV SI, OFFSET in_name_buf + 2
    MOV DI, OFFSET name_work
    XOR BX, BX
    JCXZ IN_NAME_DONE

IN_NAME_COPY:
    LODSB
    CMP AL, 0AH
    JE  IN_NAME_NEXT
    CMP BX, NAME_LEN
    JAE IN_NAME_NEXT
    STOSB
    INC BX
IN_NAME_NEXT:
    DEC CX
    JNZ IN_NAME_COPY

IN_NAME_DONE:
    MOV AL, BL

    POP DI
    POP SI
    POP DX
    POP CX
    POP BX
    RET
input_name ENDP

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

inphone PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI

    CLD
    MOV DI, OFFSET tel_work
    MOV CX, TEL_LEN
    MOV AL, ' '
    REP STOSB

    MOV DX, OFFSET in_tel_buf
    MOV AH, 0AH
    INT 21H
    CALL print_crlf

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

name_sort PROC NEAR
    PUSH AX
    PUSH BX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI
    PUSH BP

    MOV BX, name_count
    CMP BX, 1
    JLE SORT_DONE
    DEC BX

SORT_OUTER:
    XOR DL, DL
    MOV CX, BX
    MOV SI, OFFSET tel_tab

SORT_INNER:
    MOV DI, SI
    ADD DI, REC_LEN

    PUSH CX
    PUSH SI
    PUSH DI
    CLD
    MOV CX, NAME_LEN
    REPE CMPSB
    POP DI
    POP SI
    POP CX
    JBE NO_SWAP

    PUSH CX
    PUSH SI
    PUSH DI
    CLD
    MOV DI, OFFSET swap_buf
    MOV CX, REC_LEN
    REP MOVSB

    MOV BP, SP
    MOV SI, [BP]
    MOV DI, [BP + 2]
    MOV CX, REC_LEN
    REP MOVSB

    MOV SI, OFFSET swap_buf
    MOV DI, [BP]
    MOV CX, REC_LEN
    REP MOVSB
    POP DI
    POP SI
    POP CX

    MOV DL, 1

NO_SWAP:
    ADD SI, REC_LEN
    DEC CX
    JNZ SORT_INNER

    TEST DL, DL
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

    XOR BX, BX
    DEC DX

SEARCH_LOOP:
    CMP BX, DX
    JG  SEARCH_EXIT

    MOV AX, BX
    ADD AX, DX
    SHR AX, 1

    PUSH DX
    PUSH AX

    MOV CX, REC_LEN
    MUL CX
    MOV DI, OFFSET tel_tab
    ADD DI, AX
    MOV SI, OFFSET name_work
    CLD
    MOV CX, NAME_LEN
    REPE CMPSB

    JE  SEARCH_FOUND
    JB  SEARCH_LEFT

    POP AX
    POP DX
    INC AX
    MOV BX, AX
    JMP SEARCH_LOOP

SEARCH_LEFT:
    POP AX
    POP DX
    DEC AX
    MOV DX, AX
    JMP SEARCH_LOOP

SEARCH_FOUND:
    MOV found_off, AX
    MOV found_flag, 1
    POP AX
    POP DX

SEARCH_EXIT:
    POP DI
    POP SI
    POP DX
    POP CX
    POP BX
    POP AX
    RET
name_search ENDP

printline PROC NEAR
    PUSH AX
    PUSH CX
    PUSH DX
    PUSH SI
    PUSH DI

    CMP found_flag, 0
    JE  PRINT_NOT_FOUND

    MOV DX, OFFSET msg_header
    MOV AH, 09H
    INT 21H

    CLD
    MOV SI, OFFSET tel_tab
    ADD SI, found_off
    MOV DI, OFFSET out_line
    MOV CX, NAME_LEN
    REP MOVSB

    ADD DI, 2
    MOV CX, TEL_LEN
    REP MOVSB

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
```

---

## 六、源代码编译指导

检测到你电脑上已安装 **DOSBox 0.74**（`C:\Program Files (x86)\DOSBox-0.74\DOSBox.exe`）以及 MASM 兼容汇编器 **JWasm**，但未单独安装传统的 16 位 `MASM.EXE` / `LINK.EXE`。项目目录内已经为你准备好了 `TOOLS\JWASM.EXE` 和一键编译脚本 `BUILD.CMD`。

下面分别给出**本机直接编译（JWasm，推荐）**与**传统 MASM + LINK（若在机房或自行下载了 MASM 5.0）**两种编译方式。

### 方法一：使用项目自带的 JWasm 编译（推荐，本机即可运行）

JWasm 是完全兼容 MASM 语法的汇编器，参数 `-mz` 可**一步直接生成 16 位 DOS 可执行文件 `.EXE`**，无需单独执行 `LINK`。

- **方式 A（最简单）**：双击项目目录中的 `BUILD.CMD`，看到 `[OK] Build succeeded` 即可。
- **方式 B（命令行手动编译）**：在 Windows PowerShell 或 CMD 中执行：

```powershell
cd %USERPROFILE%\.gemini\antigravity\scratch\exp2_4_phone
.\TOOLS\JWASM.EXE -mz -Fo=PHONE.EXE -Fl=PHONE.LST PHONE.ASM
```

参数说明：
- `-mz`：生成标准 16 位 DOS MZ 格式可执行文件（`.EXE`）；
- `-Fo=PHONE.EXE`：指定输出可执行文件名；
- `-Fl=PHONE.LST`：同时生成汇编列表文件（含机器码与偏移地址，写实验报告或用 `DEBUG` 调试时非常有用）。

成功输出示例：
```text
PHONE.ASM: 537 lines, 2 passes, 0 ms, 0 warnings, 0 errors
```

### 方法二：如果你在有 `MASM.EXE` + `LINK.EXE` 的环境中编译（如机房）

本代码严格使用纯 8086 指令与标准 MASM 分段语法（且全部条件跳转均为 8086 短跳转），可直接用传统 MASM 5.0 / 6.x 编译。将 `PHONE.ASM` 与 `MASM.EXE`、`LINK.EXE` 放在同一挂载目录后，在 DOSBox 内依次输入：

```dos
masm phone.asm;
link phone.obj;
```

说明：
1. `masm phone.asm;` 中的分号 `;` 表示全部使用默认文件名（自动生成 `PHONE.OBJ`），不需逐项回车确认；
2. `link phone.obj;` 链接生成 `PHONE.EXE`；
3. 如果想顺便生成 `.LST` 列表文件，可输入 `masm phone.asm, phone.obj, phone.lst;`。

---

## 七、在 DOSBox 中运行与调试指导

### 1. 启动 DOSBox 并挂载项目目录

#### 方式 A：手动操作（推荐熟悉流程，实验验收时常用）

1. 打开桌面上或开始菜单里的 **DOSBox 0.74**（路径：`C:\Program Files (x86)\DOSBox-0.74\DOSBox.exe`）；
2. 在 `Z:\>` 提示符下输入以下命令，将实验目录挂载为 DOS 下的 `C:` 盘并切换过去：

```dos
mount c %USERPROFILE%\.gemini\antigravity\scratch\exp2_4_phone
c:
dir
```

> **提示**：如果你以后把文件夹移动到其他路径（例如 `D:\asm`），只需把 `mount c` 后面的路径改成你的实际路径即可，**注意路径中尽量避免中文字符**，以防 DOSBox 无法识别。

#### 方式 B：一键启动脚本

直接双击项目目录里的 `RUN_DOSBOX.CMD`，它会自动启动 DOSBox 0.74、挂载当前目录为 `C:` 盘并切换到 `C:\>`。

### 2. 运行编译好的 `PHONE.EXE`

在 DOSBox 的 `C:\>` 提示符下输入：

```dos
phone
```

按回车即可运行。交互流程如下：

1. **录入阶段**：
   - 出现 `Input name:` → 输入人名（最多 20 个英文字符），按 **Enter**；
   - 出现 `Input a telephone number:` → 输入电话号码（最多 8 个字符），按 **Enter**；
   - 重复录入任意条数（最多 50 条）；
   - **结束录入**：在再次出现 `Input name:` 时**不输入任何字符，直接按 Enter**（若存满 50 条则会自动结束并排序）。
2. **查号阶段**：
   - 出现 `Do you want a telephone number?(Y/N)`：
     - 按键盘 **`Y`**（或 `y`，无需再按回车）→ 出现 `name?`，输入要查的人名后按 **Enter**，屏幕即按规定格式显示结果（未找到则显示 `Not found.`）；
     - 按键盘 **`N`**（或 `n`）→ 结束程序，返回 `C:\>` 提示符。

### 3. 选配：在 DOSBox 中使用 `DEBUG.EXE` 调试

项目目录已从你的 `F:\汇编课件\汇编DOSBOX\debug.exe` 复制了一份 `DEBUG.EXE`。在 DOSBox 的 `C:\>` 下可以输入：

```dos
debug phone.exe
```

常用调试命令：
- `r`：查看当前各寄存器（`CS:IP`、`DS`、`SS:SP` 等）和下一条待执行指令；
- `u 0 40`：反汇编代码段偏移 `0000H` 到 `0040H` 的指令；
- `t`：单步跟踪一条指令（进入子程序）；
- `p`：单步执行一条指令（跳过 `INT 21H` 和 `CALL`）；
- `d ds:0`：查看数据段起始处 `tel_tab` 电话号码表中的内容（执行完录入和排序后查看，可以直观验证排序结果！）；
- `g`：连续运行直到程序结束；
- `q`：退出 `DEBUG`。

---

## 八、本机 DOSBox 0.74 实测验证结果

以下为在本机 `DOSBox-0.74` 中实际运行 `PHONE.EXE` 的验证记录：

### 测试用例 1：乱序录入 5 人 + 多组查询（首项 / 尾项 / 中间项 / 不存在项）

```text
Input name:ZhangSan
Input a telephone number:87654321
Input name:Alice
Input a telephone number:12345678
Input name:LiSi
Input a telephone number:66668888
Input name:Bob
Input a telephone number:23456789
Input name:WangWu
Input a telephone number:99887766
Input name:
Do you want a telephone number?(Y/N)Y
name?Alice
name                  tel.
Alice                 12345678
Do you want a telephone number?(Y/N)y
name?ZhangSan
name                  tel.
ZhangSan              87654321
Do you want a telephone number?(Y/N)Y
name?LiSi
name                  tel.
LiSi                  66668888
Do you want a telephone number?(Y/N)Y
name?Charlie
Not found.
Do you want a telephone number?(Y/N)Y
name?AAA
Not found.
Do you want a telephone number?(Y/N)Y
name?ZZZ
Not found.
Do you want a telephone number?(Y/N)n
```

### 测试用例 2：边界验证（空表、20 字符极限人名、50 项满表逆序录入）

- **空表（0 项）查号**：直接回车跳过录入后查 `Nobody`，正确输出 `Not found.`，无越界崩溃；
- **满长度字段**：录入 20 字符人名 `ABCDEFGHIJKLMNOPQRST` 与 8 字符电话 `11223344`，输出为：
  ```text
  name                  tel.
  ABCDEFGHIJKLMNOPQRST  11223344
  ```
  列对齐准确、无截断串行；
- **50 项满容量逆序录入**（`User50` 倒序录至 `User01`）：录完第 50 条自动输出 `Telephone table is full (50 entries).` 并完成排序，随后折半查找 `User01`、`User25`、`User50` 全部命中，`User00`、`User51` 正确返回 `Not found.`。
