; SPDX-License-Identifier: GPL-2.0-only
; DUMPBIOS.COM - read the whole 512 KB BIOS flash of a ThinkPad 755CE/CX into a file.
;   DUMPBIOS [file]        default OLDBIOS.BIN
; READ ONLY: nothing is ever written to the flash chip.
;
; The chip is seen through a 128 KB window at E000:0000-F000:FFFF. IBM's own BIOS
; (bank5 7A42..7B55, the Easy-Setup launcher) selects the window like this, and this
; program repeats exactly that sequence:
;   port 98h bits 4,2 = window: sel 3 -> flash 00000, 2 -> 20000, 1 -> 40000, 0 -> 60000
;   chipset index 20Fh (ports 24h/26h) |= C000h, index 200h &= E0FFh  (ROM visible, no shadow)
;   caches flushed around the switch.
; Interrupts are off while the window is switched (the BIOS itself is not there then).
; Output layout = IBM's $00xx000.FL1 layout, so it compares 1:1 with the flash file.
        org 100h
        cpu 486

start:  mov dx, banner
        call puts
        ; refuse V86 mode (EMM386, QEMM, Windows DOS box): ports and caches are not ours there
        smsw ax
        test al, 1
        jz .real
        mov dx, msg_v86
        jmp fail
.real:
%ifdef TEST
        jmp .known                      ; emulator test build only: skip the BIOS checks
%endif
        ; must be an IBM BIOS, model byte FC
        push ds
        mov ax, 0F000h
        mov es, ax
        pop ds
        cmp byte [es:0FFFEh], 0FCh
        jne .notibm
        mov si, s_ibm
        mov di, 0                       ; F000:0000 holds "91G2006 (C) COPYRIGHT IBM ..."
        mov cx, 40h
.find:  push cx
        push si
        push di
        mov cx, 3
        repe cmpsb
        pop di
        pop si
        pop cx
        je .isibm
        inc di
        loop .find
.notibm:
        mov dx, msg_notibm
        jmp fail
.isibm: ; show part number + date, warn if this is not the 755CE/CX BIOS we know
        mov dx, msg_bios
        call puts
        push ds
        mov ax, 0F000h
        mov ds, ax
        mov si, 0
        mov cx, 7
        call putn
        mov si, 0FFF5h
        mov dx, sp_
        push ds
        push cs
        pop ds
        call puts
        pop ds
        mov cx, 8
        call putn
        pop ds
        mov dx, crlf
        call puts
        push ds
        mov ax, 0F000h
        mov ds, ax
        cmp dword [0], '91G2'
        jne .other
        cmp word [4], '00'
        jne .other
        cmp byte [6], '6'
.other: pop ds
        je .known
        mov dx, msg_other
        call puts
        mov ah, 0
        int 16h
        or al, 20h
        cmp al, 'y'
        je .known
        mov dx, msg_abort
        jmp fail
.known:
        ; memory: buffer = 128 KB starting at the next 64 KB-aligned... just after us
        mov ax, cs
        add ax, 1000h                   ; skip our own 64 KB segment
        mov [bufseg], ax
        add ax, 2000h
        cmp ax, [2]                     ; PSP: top of memory
        jbe .mem
        mov dx, msg_mem
        jmp fail
.mem:   ; file name from the command tail
        mov si, 81h
.skip:  lodsb
        cmp al, ' '
        je .skip
        cmp al, 9
        je .skip
        cmp al, 0Dh
        je .defname
        dec si
        mov [fname], si
.term:  lodsb
        cmp al, ' '
        ja .term
        mov byte [si-1], 0
        jmp .create
.defname:
        mov word [fname], defname
.create:
        mov dx, [fname]
        mov ah, 3Ch
        xor cx, cx
        int 21h
        jnc .opened
        mov dx, msg_create
        jmp fail
.opened:
        mov [handle], ax

        mov byte [sel], 3
.window:
        mov dx, msg_read
        call puts
        mov al, 3
        sub al, [sel]
        add al, al
        mov bx, hexd
        xlat
        mov [msg_addr], al              ; "00000" "20000" "40000" "60000"
        mov dx, msg_addr
        call puts
        mov al, 3
        sub al, [sel]
        add al, al
        inc al
        mov bx, hexd
        xlat
        mov [msg_end], al
        mov dx, msg_end
        call puts

        call grab                       ; 128 KB of flash -> buffer (interrupts off inside)

        ; region checksums (IBM: 8-bit sum of each region is 00)
        mov dx, msg_sum
        call puts
        push ds
        mov ds, [bufseg]
        cmp byte [cs:sel], 2
        jb .banks
        call sum64k                     ; blob regions: one 128 KB sum
        mov bh, bl
        mov ax, ds
        add ax, 1000h
        mov ds, ax
        call sum64k
        add bl, bh
        pop ds
        call showsum
        jmp .write
.banks: call sum64k
        mov ax, ds
        add ax, 1000h
        mov ds, ax
        mov bh, bl
        call sum64k
        pop ds
        push bx
        mov bl, bh
        call showsum
        pop bx
        call showsum

.write: ; write 128 KB in 4 x 32 KB
        push ds
        mov bx, [handle]
        mov ax, [bufseg]
        mov cx, 4
.wr:    push cx
        push ax
        mov ds, ax
        xor dx, dx
        mov cx, 8000h
        mov ah, 40h
        int 21h
        jc .werr
        cmp ax, 8000h
        jne .werr
        pop ax
        add ax, 800h
        pop cx
        loop .wr
        pop ds
        mov dx, crlf
        call puts
        dec byte [sel]
        jns .window

        mov bx, [handle]
        mov ah, 3Eh
        int 21h
        jc .werr2
        mov dx, msg_done
        call puts
        mov si, [fname]
.pn:    lodsb
        or al, al
        jz .pe
        mov dl, al
        mov ah, 2
        int 21h
        jmp .pn
.pe:    mov dx, msg_done2
        call puts
        mov ax, 4C00h
        int 21h
.werr:  pop ax
        pop cx
        pop ds
.werr2: mov dx, msg_write
fail:   call puts
        mov ax, 4C01h
        int 21h

; ---- map flash window [sel] at E000-FFFF, copy 128 KB to bufseg:0, restore ----
grab:   pushf
        cli
        in al, 98h
        mov [save98], al
        mov ax, 200h
        out 24h, ax
        in ax, 26h
        mov [save200], ax
        mov ax, 20Fh
        out 24h, ax
        in ax, 26h
        mov [save20f], ax
        wbinvd
        ; window select, as IBM: AH = (sel ror 1, rcl 2, shl 2) & 14h
        mov ah, [sel]
        ror ah, 1
        clc
        rcl ah, 2
        shl ah, 2
        and ah, 14h
        in al, 98h
        and al, 0EBh
        or al, ah
        out 98h, al
        out 4Fh, al
        ; ROM visible: 20Fh |= C000h, 200h &= E0FFh
        mov ax, 20Fh
        out 24h, ax
        in ax, 26h
        or ax, 0C000h
        mov bx, ax
        mov ax, 20Fh
        out 24h, ax
        mov ax, bx
        out 26h, ax
        mov ax, 200h
        out 24h, ax
        in ax, 26h
        and ax, 0E0FFh
        mov bx, ax
        mov ax, 200h
        out 24h, ax
        mov ax, bx
        out 26h, ax
        wbinvd                          ; (IBM uses INVD; WBINVD is the safe form)
        call flushl2
        ; copy E000:0000 and F000:0000, 64 KB each
        push ds
        push es
        cld
        mov ax, [bufseg]
        mov es, ax
        mov ax, 0E000h
        mov ds, ax
        xor si, si
        xor di, di
        mov cx, 4000h
        rep movsd
        mov ax, es
        add ax, 1000h
        mov es, ax
        mov ax, 0F000h
        mov ds, ax
        xor si, si
        xor di, di
        mov cx, 4000h
        rep movsd
        pop es
        pop ds
        ; restore, as IBM: 20Fh, 200h, then port 98h
        wbinvd
        mov ax, 20Fh
        out 24h, ax
        mov ax, [save20f]
        out 26h, ax
        mov ax, 200h
        out 24h, ax
        mov ax, [save200]
        out 26h, ax
        mov al, [save98]
        out 98h, al
        out 4Fh, al
        wbinvd
        call flushl2
        popf
        ret

; read 6 x 64 KB of low RAM so the external cache drops stale ROM lines (IBM does the same)
flushl2:
        push ds
        push si
        push cx
        push eax
        xor ax, ax
.f:     mov ds, ax
        xor si, si
        mov cx, 4000h
        rep lodsd
        mov ax, ds
        add ax, 1000h
        cmp ax, 6000h
        jb .f
        pop eax
        pop cx
        pop si
        pop ds
        ret

; BL = 8-bit sum of DS:0000-FFFF
sum64k: xor si, si
        xor bl, bl
        mov cx, 8000h
.s:     lodsw
        add bl, al
        add bl, ah
        loop .s
        ret

showsum:
        mov al, bl
        shr al, 4
        push bx
        mov bx, hexd
        xlat
        pop bx
        mov [msg_hx], al
        mov al, bl
        and al, 0Fh
        push bx
        mov bx, hexd
        xlat
        pop bx
        mov [msg_hx+1], al
        mov dx, msg_hx
        or bl, bl
        jz .ok
        mov word [msg_hx+3], '!!'
        jmp .p
.ok:    mov word [msg_hx+3], 'ok'
.p:     call puts
        ret

puts:   mov ah, 9
        int 21h
        ret
putn:   lodsb                           ; print CX chars from DS:SI
        mov dl, al
        mov ah, 2
        int 21h
        loop putn
        ret

banner  db 'DUMPBIOS 1.0 - read the ThinkPad 755CE/CX BIOS flash to a file (read only)', 13, 10, '$'
msg_v86 db 'Run this from plain DOS: no EMM386/QEMM, not in Windows.', 13, 10, '$'
msg_notibm db 'This is not an IBM PC BIOS (model FC). Nothing done.', 13, 10, '$'
msg_bios db 'BIOS: $'
sp_     db '  $'
msg_other db 'This is not the 755CE/CX BIOS 91G2006 this tool was written for.', 13, 10
        db 'The flash window may work differently here. Continue anyway (y/N)? $'
msg_abort db 13, 10, 'Nothing done.', 13, 10, '$'
msg_mem db 'Not enough memory (needs about 200 KB free).', 13, 10, '$'
msg_create db 'Cannot create the output file.', 13, 10, '$'
msg_write db 13, 10, 'Write error (disk full or write-protected?).', 13, 10, '$'
msg_read db 'flash $'
msg_addr db '00000-', '$'
msg_end db '1FFFF$'
msg_sum db '   checksum: $'
msg_hx  db '00 ok  $'
msg_done db 'Done: 524288 bytes written to $'
msg_done2 db '. Checksums should all be 00.', 13, 10, '$'
crlf    db 13, 10, '$'
hexd    db '0123456789ABCDEF'
s_ibm   db 'IBM'
defname db 'OLDBIOS.BIN', 0
sel     db 0
save98  db 0
save200 dw 0
save20f dw 0
bufseg  dw 0
handle  dw 0
fname   dw 0
