; SPDX-License-Identifier: GPL-2.0-only
; Boot floppy: load IBM Easy-Setup (the unpacked module) to 1000:0000 and far-call it.
[org 0x7c00]
[bits 16]
NSECT equ 506
start:  cli
        xor ax,ax
        mov ds,ax
        mov ss,ax
        mov sp,0x7c00
        sti
        mov [drive],dl
        mov ax,0x1000
        mov es,ax
        xor bx,bx
        mov word [lba],1
        mov cx,NSECT
.next:  push cx
        mov ax,[lba]          ; LBA -> CHS (18 spt, 2 heads)
        xor dx,dx
        mov si,18
        div si                ; ax = lba/18, dx = sector-1
        mov cl,dl
        inc cl
        xor dx,dx
        mov si,2
        div si                ; ax = cyl, dx = head
        mov ch,al
        mov dh,dl
        mov dl,[drive]
        mov ax,0x0201
        int 0x13
        jc err
        inc word [lba]
        mov ax,es
        add ax,0x20           ; 512 bytes
        mov es,ax
        pop cx
        loop .next
        mov si,msg1
        call puts
        mov bx,2
        push cs
        pop es
        mov di,errlist
        call 0x1000:0x0000
        mov si,msg2
        call puts
        jmp $
err:    mov si,msge
        call puts
        jmp $
puts:   lodsb
        or al,al
        jz .d
        mov ah,0x0e
        int 0x10
        jmp puts
.d:     ret
errlist dw 0x013D, 0x013F
drive db 0
lba   dw 0
msg1 db 'Calling Easy-Setup...',13,10,0
msg2 db 'Setup returned.',13,10,0
msge db 'disk error',0
times 510-($-$$) db 0
dw 0xaa55
