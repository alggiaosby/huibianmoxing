; Experiment 2.2: first substring match, 1-based hexadecimal position.
; 8086 / MASM syntax. Build: JWasm -bin -Fo=SEARCH.COM SEARCH.ASM
.8086
.model tiny
.code
org 100h

    jmp MAIN
KEYBUF  db 81,0,81 dup(0)       ; at most 80 characters plus CR
SENTBUF db 255,0,255 dup(0)     ; at most 254 characters plus CR
KEYMSG  db 'Enter keyword: $'
SENTMSG db 'Enter Sentence: $'
BADKEY  db 'Keyword must not be empty.',13,10,'$'
YESMSG  db 'Match at location: $'
SUFFIX  db ' H of the sentence.',13,10,'$'
NOMSG   db 'No match!',13,10,'$'
CRLF    db 13,10,'$'

MAIN:
    push cs
    pop ds
    push cs
    pop es                     ; CMPSB uses DS:SI and ES:DI
    cld
READ_KEY:
    lea dx,KEYMSG
    mov ah,09h
    int 21h
    mov byte ptr KEYBUF+1,0
    lea dx,KEYBUF
    mov ah,0Ah
    int 21h
    call CHECK_BREAK
    call NEWLINE
    cmp byte ptr KEYBUF+1,0
    jne READ_SENTENCE
    lea dx,BADKEY
    mov ah,09h
    int 21h
    jmp READ_KEY

READ_SENTENCE:
    lea dx,SENTMSG
    mov ah,09h
    int 21h
    mov byte ptr SENTBUF+1,0
    lea dx,SENTBUF
    mov ah,0Ah
    int 21h
    call CHECK_BREAK
    call NEWLINE
    xor ax,ax
    mov al,SENTBUF+1
    xor dx,dx
    mov dl,KEYBUF+1
    cmp ax,dx
    jb NOT_FOUND
    sub ax,dx
    inc ax
    mov bp,ax                  ; number of candidate starts = n-m+1
    lea bx,SENTBUF+2            ; BX preserves current candidate start
TRY_NEXT:
    lea si,KEYBUF+2
    mov di,bx                  ; reset both pointers for every attempt
    mov cx,dx
    repe cmpsb
    je FOUND
    inc bx
    dec bp
    jnz TRY_NEXT
NOT_FOUND:
    lea dx,NOMSG
    mov ah,09h
    int 21h
    jmp READ_SENTENCE           ; keep keyword; Ctrl+C then Enter terminates
FOUND:
    lea dx,YESMSG
    mov ah,09h
    int 21h
    mov ax,bx
    sub ax,offset SENTBUF+2
    inc ax                     ; first character has position 1
    call HEX_BYTE
    lea dx,SUFFIX
    mov ah,09h
    int 21h
    jmp READ_SENTENCE

NEWLINE proc near
    lea dx,CRLF
    mov ah,09h
    int 21h
    ret
NEWLINE endp

; DOSBox 0.74 may buffer Ctrl+C as byte 03h instead of invoking INT 23h.
; Scan the completed input line so Ctrl+C followed by Enter also exits.
CHECK_BREAK proc near
    push ax
    push cx
    push si
    mov si,dx
    xor cx,cx
    mov cl,[si+1]
    add si,2
    jcxz BREAK_DONE
BREAK_SCAN:
    lodsb
    cmp al,3
    je EXIT_PROGRAM
    loop BREAK_SCAN
BREAK_DONE:
    pop si
    pop cx
    pop ax
    ret
EXIT_PROGRAM:
    mov ax,4C00h
    int 21h
CHECK_BREAK endp

; Input AL, output exactly two hexadecimal digits; preserves BX/CX/DX.
HEX_BYTE proc near
    push bx
    push cx
    push dx
    mov bl,al
    mov dl,bl
    mov cl,4
    shr dl,cl
    call HEX_DIGIT
    mov dl,bl
    and dl,0Fh
    call HEX_DIGIT
    pop dx
    pop cx
    pop bx
    ret
HEX_BYTE endp
HEX_DIGIT proc near
    cmp dl,9
    jbe HEX_NUMBER
    add dl,7
HEX_NUMBER:
    add dl,'0'
    mov ah,02h
    int 21h
    ret
HEX_DIGIT endp
end MAIN
