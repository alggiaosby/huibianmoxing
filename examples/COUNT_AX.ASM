.8086  ; 选择 8086 指令集
DATA SEGMENT  ; 开始定义段 DATA
    INBUF DB 255,0,255 DUP(?)  ; 按字节定义数据 INBUF
    CRLF DB 0DH,0AH,'$'  ; 按字节定义数据 CRLF
DATA ENDS  ; 结束段定义 DATA

STACK SEGMENT PARA STACK 'STACK'  ; 开始定义段 STACK
    DW 128 DUP(?)  ; 按字定义数据
STACK ENDS  ; 结束段定义 STACK

CODE SEGMENT  ; 开始定义段 CODE
    ASSUME CS:CODE, DS:DATA, SS:STACK  ; 向汇编器声明段关联，不加载段寄存器
START:  ; 定义标号 START
    MOV AX, DATA  ; AX ← DATA 的值
    MOV DS, AX  ; DS ← AX 的值
    LEA DX, INBUF  ; 把 INBUF 的有效偏移地址送入 DX，不读取该处数据
    MOV AH, 0AH  ; AH ← 0AH 的值
    INT 21H  ; DOS AH=0AH，按 DS:DX 缓冲区容量输入，长度写到 +1，字符从 +2 开始
    XOR BX, BX  ; BX ← BX 异或 BX，更新标志
    XOR CX, CX  ; CX ← CX 异或 CX，更新标志
    MOV CL, INBUF+1  ; CL ← INBUF+1 的值
    LEA SI, INBUF+2  ; 把 INBUF+2 的有效偏移地址送入 SI，不读取该处数据
    JCXZ SHOW_COUNT  ; CX=0 时转到 SHOW_COUNT，否则顺序执行
SCAN_CHAR:  ; 定义标号 SCAN_CHAR
    MOV AL, [SI]  ; 读取 [SI] 的内容送入 AL
    CMP AL, 'a'  ; 按 AL − 'a' 设置标志，不保存差值
    JB NEXT_CHAR  ; CF=1 时转到 NEXT_CHAR，否则顺序执行
    CMP AL, 'x'  ; 按 AL − 'x' 设置标志，不保存差值
    JA NEXT_CHAR  ; CF=0 且 ZF=0 时转到 NEXT_CHAR，否则顺序执行
    INC BX  ; BX 加 1，CF 保持
NEXT_CHAR:  ; 定义标号 NEXT_CHAR
    INC SI  ; SI 加 1，CF 保持
    LOOP SCAN_CHAR  ; CX 减 1 后若非零则转到 SCAN_CHAR
SHOW_COUNT:  ; 定义标号 SHOW_COUNT
    PUSH BX  ; 将 BX 压栈
    LEA DX, CRLF  ; 把 CRLF 的有效偏移地址送入 DX，不读取该处数据
    MOV AH, 09H  ; AH ← 09H 的值
    INT 21H  ; DOS AH=09H，从 DS:DX 输出到第一个 $，缺少结束符时可能越界
    POP AX  ; 弹出栈顶字到 AX
    MOV BX, 10  ; BX ← 10 的值
    XOR CX, CX  ; CX ← CX 异或 CX，更新标志
GET_DIGIT:  ; 定义标号 GET_DIGIT
    XOR DX, DX  ; DX ← DX 异或 DX，更新标志
    DIV BX  ; 无符号除以 BX，字节除数用 AX 得 AL 商、AH 余数，字除数用 DX:AX 得 AX 商、DX 余数
    PUSH DX  ; 将 DX 压栈
    INC CX  ; CX 加 1，CF 保持
    OR AX, AX  ; AX ← AX 按位或 AX，更新标志
    JNZ GET_DIGIT  ; ZF=0 时转到 GET_DIGIT，否则顺序执行
PRINT_DIGIT:  ; 定义标号 PRINT_DIGIT
    POP DX  ; 弹出栈顶字到 DX
    ADD DL, '0'  ; DL ← DL + '0'，更新标志
    MOV AH, 02H  ; AH ← 02H 的值
    INT 21H  ; DOS AH=02H，输出 DL 中的字符，不解引用 DX
    LOOP PRINT_DIGIT  ; CX 减 1 后若非零则转到 PRINT_DIGIT
    MOV AX, 4C00H  ; AX ← 4C00H 的值
    INT 21H  ; DOS AH=4CH，结束程序，AL 为退出码
CODE ENDS  ; 结束段定义 CODE
END START  ; 结束源文件，可指定入口