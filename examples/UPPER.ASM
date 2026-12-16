.8086
DATA SEGMENT
    CRLF DB 0DH, 0AH, '$'    ; 09H 所需的结束符
DATA ENDS

STACK SEGMENT PARA STACK 'STACK'
    DW 128 DUP(?)
STACK ENDS

CODE SEGMENT
    ASSUME CS:CODE, DS:DATA, SS:STACK
START:
    MOV AX, DATA
    MOV DS, AX               ; 初始化数据段
    MOV AH, 01H
    INT 21H                  ; 回显并读取一个字符到 AL
    CMP AL, 'a'
    JB  QUIT                 ; 低于小写字母范围
    CMP AL, 'z'
    JA  QUIT                 ; 高于小写字母范围
    SUB AL, 20H              ; 按 ASCII 差值转为大写
    PUSH AX                  ; 保存结果，避免换行时 AL 被改写
    LEA DX, CRLF
    MOV AH, 09H
    INT 21H                  ; 输出换行字符串
    POP AX
    MOV DL, AL               ; DL 保存要显示的字符
    MOV AH, 02H
    INT 21H                  ; 输出 DL
QUIT:
    MOV AX, 4C00H
    INT 21H                  ; 返回 DOS
CODE ENDS
END START
