; MASM/TASM source for the textbook toolchain (produces an EXE).
; Same output algorithm as SMASCII.NSM (the supplied COM version).
.8086
.MODEL SMALL
.STACK 100h
.CODE

start:
    mov dl, 10h
    mov cx, 15

next_row:
    mov si, 16

next_char:
    mov ah, 02h
    int 21h
    dec si
    jz end_row

    push dx
    mov dl, 20h
    mov ah, 02h
    int 21h
    pop dx

    inc dl
    jmp next_char

end_row:
    push dx
    mov dl, 0Dh
    mov ah, 02h
    int 21h
    mov dl, 0Ah
    mov ah, 02h
    int 21h
    pop dx

    inc dl
    loop next_row

    mov ax, 4C00h
    int 21h
END start
