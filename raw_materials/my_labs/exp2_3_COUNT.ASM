; Experiment 2.3: count ASCII letters, digits and other characters.
; 8086 / MASM syntax. Build: JWasm -bin -Fo=COUNT.COM COUNT.ASM
.8086
.model tiny
.code
org 100h

    jmp near ptr MAIN           ; 3 bytes: keeps counters at fixed offsets
letter  db 0                    ; DS:0103h
digit   db 0                    ; DS:0104h
other   db 0                    ; DS:0105h
INBUF   db 81,0,81 dup(0)       ; at most 80 characters, CR not counted
PROMPT  db 'Enter a line (max 80 characters): $'
LMSG    db 'letter = $'
DMSG    db 'digit  = $'
OMSG    db 'other  = $'
CRLF    db 13,10,'$'

MAIN:
    push cs
    pop ds
    push cs
    pop es
    cld
    lea dx,PROMPT
    mov ah,09h
    int 21h
    lea dx,INBUF
    mov ah,0Ah
    int 21h

CLASSIFY:
    mov letter,0
    mov digit,0
    mov other,0
    xor cx,cx
    mov cl,INBUF+1
    lea si,INBUF+2
    jcxz DEBUG_STOP             ; prevents LOOP wrapping on empty input
NEXT_CHAR:
    lodsb
    cmp al,'0'
    jb IS_OTHER
    cmp al,'9'
    jbe IS_DIGIT
    cmp al,'A'
    jb IS_OTHER
    cmp al,'Z'
    jbe IS_LETTER
    cmp al,'a'
    jb IS_OTHER
    cmp al,'z'
    jbe IS_LETTER
IS_OTHER:
    inc other
    jmp ADVANCE
IS_DIGIT:
    inc digit
    jmp ADVANCE
IS_LETTER:
    inc letter
ADVANCE:
    loop NEXT_CHAR

DEBUG_STOP:                     ; put DEBUG breakpoint here (see README)
    nop
    call NEWLINE
    lea dx,LMSG
    mov ah,09h
    int 21h
    mov al,letter
    call DEC_BYTE
    call NEWLINE
    lea dx,DMSG
    mov ah,09h
    int 21h
    mov al,digit
    call DEC_BYTE
    call NEWLINE
    lea dx,OMSG
    mov ah,09h
    int 21h
    mov al,other
    call DEC_BYTE
    call NEWLINE
    mov ax,4C00h
    int 21h

NEWLINE proc near
    lea dx,CRLF
    mov ah,09h
    int 21h
    ret
NEWLINE endp

; Input AL in 0..80; print decimal without a leading zero.
DEC_BYTE proc near
    push ax
    push bx
    push dx
    xor ah,ah
    mov bl,10
    div bl                     ; AL = tens, AH = units
    mov bh,ah
    cmp al,0
    je PRINT_UNITS
    mov dl,al
    add dl,'0'
    mov ah,02h
    int 21h
PRINT_UNITS:
    mov dl,bh
    add dl,'0'
    mov ah,02h
    int 21h
    pop dx
    pop bx
    pop ax
    ret
DEC_BYTE endp
end MAIN
