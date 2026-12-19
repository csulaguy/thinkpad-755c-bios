; SPDX-License-Identifier: GPL-2.0-only
; test MBR: print a message
[org 0x7c00]
        xor ax,ax
        mov ds,ax
        mov si,m
.l:     lodsb
        or al,al
        jz $
        mov ah,0x0e
        int 0x10
        jmp .l
m db 'Hard disk MBR booted OK (DL=80h)',0
times 510-($-$$) db 0
dw 0xaa55
