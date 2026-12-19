#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""755C/755Cs and 355/360 flash images (256 KB, see docs/755c.md).

  fl1c.py check  IMAGE
  fl1c.py unpack IMAGE OUTDIR    -> OUTDIR/<part>_e0.bin, _e1.bin (Easy-Setup), _e2.bin, decoded
  fl1c.py pack  BASE.FL1 OUT.FL1 [--setup RAW_SETUP.bin] [--date MM/DD/YY] [--hook]
  --hook: 755C and 355/360: run entry 1 at the end of every POST (tpsetup boot screen), see hook_post()

Layout: 00000 bank 0 (E000), 10000 bank 1 (F000), 20000 compressed area (window sel 1: E000 = 20000-2FFFF,
F000 = 30000-3FFFF). Directory at 20000: three (far ptr, len) entries, the BIOS launcher (F000:8589) reads
entry AH from it. Each entry: dd packed, dd unpacked, raw -lh5- stream; len = packed + 8.
  entry 0 -> B000:0000, entry 1 = Easy-Setup -> 1000:0000 (F1), entry 2 -> 1000:0000.
Every region (bank 0, bank 1, compressed 128K) sums to 00; the fix-up byte is the region's last byte.

pack: replaces entry 1 with --setup (recompressed), moves entry 2 up behind it, zero-fills the rest,
sets the BIOS date (all copies of the base image's date at F000:FFF5) and fixes the sums.
IBM's part number, copyright strings and model bytes are never touched.
"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lh5

C0, CSZ = 0x20000, 0x20000


def regions():
    return ((0, 0x10000), (0x10000, 0x10000), (C0, CSZ))


def sums(img):
    return [sum(img[o:o + n]) & 0xFF for o, n in regions()]


def fix_sums(img):
    for o, n in regions():
        img[o + n - 1] = 0
        img[o + n - 1] = -sum(img[o:o + n]) & 0xFF


def ptr2off(seg, off):
    assert seg in (0xE000, 0xF000), hex(seg)
    return (seg - 0xE000) * 16 + off


def off2ptr(o):
    return (0xE000, o) if o < 0x10000 else (0xF000, o - 0x10000)


# 750/750C/750P (91G1719): two entries. Entry 0 = the SMM code, stored raw (POST copies it into SMRAM, F000:436B),
# entry 1 = Easy-Setup (lh5, same decoder). No third module.
RAW0 = (b'91G1719',)


def nents(img):
    return 2 if bytes(img[0:7]) in RAW0 else 3


def directory(img):
    ents = []
    for i in range(nents(img)):
        off, seg, ln = struct.unpack_from('<HHI', img, C0 + i * 8)
        o = ptr2off(seg, off)
        packed, unp = struct.unpack_from('<II', img, C0 + o)
        if i == 0 and bytes(img[0:7]) in RAW0 and packed + 8 != ln:   # IBM's raw SMM module (not --smm packed)
            ents.append((o, ln, ln, ln))
            continue
        assert ln == packed + 8, (i, ln, packed)
        ents.append((o, ln, packed, unp))
    return ents


def check(path):
    img = open(path, 'rb').read()
    assert len(img) == 0x40000
    print(img[:7].decode(), 'date', img[0x1FFF5:0x1FFFD].decode(), 'model', hex(img[0x1FFFE]))
    for i, (o, ln, packed, unp) in enumerate(directory(img)):
        print(f"entry {i}: {o:05x}-{o + ln:05x} packed {packed:#x} unpacked {unp:#x}")
    print('sums', ' '.join(f'{s:02x}' for s in sums(img)))


# ---- 755C (91G1533) POST hooks, bank 1 = F000. See docs/755c.md "boot screen".
# F000:66F5 decides about setup at the end of POST (inside the bootstrap, after POST code 6Fh):
#   6721  33 DB EB 42   xor bx,bx / jmp 6767   no F1, no errors -> boot      => call BOOTSTUB / ret
#   6753  E8 2D 25      call 8C83              F1 or errors -> run entry 1   => call F1STUB
# 8C83 ends in ljmp 1000:0000 and setup leaves with RETF, but 6753 is a near call: the stubs give it
# a far frame (push cs). After setup, F1STUB undoes de0a (call dda5) and boots (bx=0) instead of
# IBM's post-setup path. BOOTSTUB tells tpsetup "boot screen" with "TPBS" at 0:04F0 (BIOS ICA).
HOOK_AT = 0xEBA0              # bank 1 padding before the fixed INT 13h entry at F000:EC59 (zeros)
# per BIOS: boot point (xor bx,bx; jmp ret), F1 call to the setup launcher, the call after it, launcher, IDENTIFY use.
# The 360's POST is the 755C's code shifted (the drive table builder is byte-identical).
HOOK_SITES = {
    b'91G1533': dict(boot=0x6721, f1=0x6753, after=0xDDA5, launch=0x8C83, cf=0xBC12),   # 755C/755Cs
    b'91G1534': dict(boot=0x6F2B, f1=0x6F5D, after=0xDE2D, launch=0x90A4, cf=0xBC9A),   # 355/360
    # 750/750C/750P: the same decision code (F000:519F). Its launcher 7E63 starts with PUSHF, which Easy-Setup's
    # RETF exit cannot pop: the stubs enter at 7E64. IBM's own call (to 7E63) is checked. No CF fix (other disk code).
    b'91G1719': dict(boot=0x51CB, f1=0x51FB, after=0xDAF9, launch=0x7E64, f1call=0x7E63, cf=None),
}


def _rel(frm, to):
    return ((to - frm) & 0xFFFF).to_bytes(2, 'little')


def hook_post(img):
    b1 = 0x10000
    assert bytes(img[0:7]) in HOOK_SITES, "POST hooks: known for the 755C (91G1533) and 355/360 (91G1534) only"
    h = HOOK_SITES[bytes(img[0:7])]
    BOOT, F1, DDA5, LAUNCH, CF = h['boot'], h['f1'], h['after'], h['launch'], h['cf']
    assert img[b1 + BOOT:b1 + BOOT + 3] == bytes.fromhex('33dbeb'), f"{BOOT:04X} not as expected"
    assert img[b1 + BOOT + 4 + img[b1 + BOOT + 3]] == 0xC3, f"{BOOT:04X}: jmp does not go to a ret"
    assert img[b1 + F1:b1 + F1 + 3] == b'\xe8' + _rel(F1 + 3, h.get('f1call', LAUNCH)), f"{F1:04X} is not the setup call"
    assert img[b1 + F1 + 3:b1 + F1 + 6] == b'\xe8' + _rel(F1 + 6, DDA5), f"{F1 + 3:04X} is not call {DDA5:04X}"
    # all registers are kept: POST's BP points at its stack frame, and setup returns with DS=ES=1000
    boot = bytearray(bytes.fromhex('601e0631c08ed8c706f0045450c706f204425 3'.replace(' ', '')))
    boot += b'\x0e\xe8'; boot += _rel(HOOK_AT + len(boot) + 2, LAUNCH)
    boot += bytes.fromhex('31c08ed8a3f004a3f204071f6131dbc3')   # clear TPBS, pop es/ds, popa, bx=0, ret
    f1_at = HOOK_AT + len(boot)
    f1 = bytearray(bytes.fromhex('601e060ee8')); f1 += _rel(f1_at + len(f1) + 2, LAUNCH)
    f1 += bytes.fromhex('071f61e8'); f1 += _rel(f1_at + len(f1) + 2, DDA5)
    f1 += bytes.fromhex('83c40231dbc3')                          # drop the return to 6756, bx=0 -> boot
    # CF/large-drive fix: the table builder at F000:BC00 reads IDENTIFY from 0:7C00 (BC12: mov di,7C00) and
    # doubles heads while halving cylinders to <= 1024 (in a byte: 16 heads x 16 = 256 -> 0 = broken).
    # For 16 heads and > 8192 cylinders (> 4.2 GB, every 8 GB CF card) make IDENTIFY say 15 heads: tables become
    # 15 phys / 240 logical heads, and the INT 13h reset (C0BA -> C205, ATA 91h) programs the drive to 15 heads.
    # CHS stays consistent with LBA because the drive converts CHS with the geometry set by 91h. ~7.9 GB usable.
    cf_at = HOOK_AT + len(boot) + len(f1)
    cf = bytes.fromhex('bf007c'              # mov di,7C00 (the instruction we replaced)
                       '26837d0610' '752f'   # cmp word es:[di+6],16 / jne ret
                       '26817d020020' '7627' # cmp word es:[di+2],2000h / jbe ret
                       '26c745060f00'        # mov word es:[di+6],15
                       '505251'              # push ax/dx/cx: cylinders *= 16/15 (cyl + cyl/15), max 3FFFh
                       '268b4502' '31d2' 'b90f00' 'f7f1' '26034502'
                       '3dff3f' '7603' 'b8ff3f' '26894502'
                       '595a58'              # pop cx/dx/ax
                       'c3')
    assert cf[8:10] == b'\x75\x2f' and len(cf) == 10 + 0x2f + 1, len(cf)
    if CF is None:
        cf = b''
    stubs = boot + f1 + cf
    assert not any(img[b1 + HOOK_AT - 16:b1 + HOOK_AT + len(stubs) + 16]), "hook area not free"
    img[b1 + HOOK_AT:b1 + HOOK_AT + len(stubs)] = stubs
    img[b1 + BOOT:b1 + BOOT + 4] = b'\xe8' + _rel(BOOT + 3, HOOK_AT) + b'\xc3'
    img[b1 + F1:b1 + F1 + 3] = b'\xe8' + _rel(F1 + 3, f1_at)
    if CF is not None:
        assert img[b1 + CF:b1 + CF + 3] == bytes.fromhex('bf007c'), f"{CF:04X} not as expected"
        img[b1 + CF:b1 + CF + 3] = b'\xe8' + _rel(CF + 3, cf_at)
    print(f"POST hooks: boot screen F000:{HOOK_AT:04X}, F1/errors F000:{f1_at:04X}, CF heads F000:{cf_at:04X} ({len(stubs)} bytes)")


# ---- 750 (91G1719): SMM module (entry 0) packed with lh5, see docs. POST F000:4324 calls 4347, which copies the
# loader 436B..447A to 0:7C00 and runs it there (it switches the flash window): it opens SMRAM (486SL 302h = 8) and
# copies entry 0 word by word to 3000:3A00 (offset from the module's bytes 5-6: "1.66\0:" = 3A00h), 43C9..43CF.
# --smm: 433D calls SMMPREP instead, which copies IBM's decoder block (7E8F..868C, built to run at offset 0 of a
# segment; work area CS:868C..CS:FC5B) to 6000:0000 like the Easy-Setup launcher does, plus a trampoline at
# 6000:0800 (ES:DI = 3000:3A00, call the decoder, retf), then jumps to 4347. 43C9: call far 6000:0800.
SMM = {b'91G1719': dict(call=0x433D, loader=0x4347, copy=0x43C9, blk=(0x7E8F, 0x868C), dec=0x8034, dst=0x3A00,
                        at=0xEC00)}


def smm_lh5(img):
    b1 = 0x10000
    h = SMM[bytes(img[0:7])]
    call, loader, cp, (b0, b9), dec, at = h['call'], h['loader'], h['copy'], h['blk'], h['dec'], h['at']
    assert img[b1 + call:b1 + call + 3] == b'\xe8' + _rel(call + 3, loader), f"{call:04X} is not call {loader:04X}"
    assert img[b1 + cp:b1 + cp + 7] == bytes.fromhex('b800308ec0f3a5'), f"{cp:04X} not as expected"
    assert img[b1 + loader + 9:b1 + loader + 12] == b'\xbe' + (loader + 0x24).to_bytes(2, 'little')
    raw0 = bytes(img[C0 + 0x10:C0 + 0x10 + 6])
    tramp = bytearray(bytes.fromhex('b800308ec0bf') + h['dst'].to_bytes(2, 'little') + b'\xe8')
    tramp += _rel(0x800 + len(tramp) + 2, dec - b0) + b'\xcb'
    words = (b9 - b0 + 2) // 2                       # IBM's own count (7E78): 7E8F..868C inclusive
    code = bytearray(bytes.fromhex('601e060e1fb800608ec0be') + b0.to_bytes(2, 'little') + bytes.fromhex('31ffb9')
                     + words.to_bytes(2, 'little') + bytes.fromhex('fcf3a5be'))
    t_ref = len(code); code += b'\0\0'
    code += bytes.fromhex('bf0008b9') + len(tramp).to_bytes(2, 'little') + bytes.fromhex('f3a4071f61e9')
    code += _rel(at + len(code) + 2, loader)
    code[t_ref:t_ref + 2] = (at + len(code)).to_bytes(2, 'little')
    code += tramp
    assert not any(img[b1 + at - 4:b1 + at + len(code) + 16]), "SMM prep area not free"
    img[b1 + at:b1 + at + len(code)] = code
    img[b1 + call:b1 + call + 3] = b'\xe8' + _rel(call + 3, at)
    img[b1 + cp:b1 + cp + 7] = bytes.fromhex('9a00080060') + b'\x90\x90'
    print(f"SMM module lh5: prep F000:{at:04X} ({len(code)} bytes), loader {cp:04X} -> call far 6000:0800")
    return raw0


def unpack(path, outdir):
    img = open(path, 'rb').read()
    os.makedirs(outdir, exist_ok=True)
    stem = os.path.basename(path).lstrip('$').split('.')[0]
    for i, (o, ln, packed, unp) in enumerate(directory(img)):
        if i == 0 and bytes(img[0:7]) in RAW0:
            raw = bytes(img[C0 + o:C0 + o + ln])
        else:
            raw = lh5.decode(img[C0 + o + 8:C0 + o + ln], unp)
        out = os.path.join(outdir, f'{stem}_e{i}.bin')
        open(out, 'wb').write(raw)
        print(out, len(raw))


def pack(base, out, setup=None, date=None, hook=False, smm=False):
    img = bytearray(open(base, 'rb').read())
    assert len(img) == 0x40000 and sums(img) == [0, 0, 0], "base image is not a clean FL1"
    ents = directory(img)
    if smm:                                      # 750: entry 0 (SMM code) packed, entry 1 moved down behind it
        assert len(ents) == 2 and ents[0][2] == ents[0][3], "--smm: 750 image with IBM's raw SMM module only"
        assert bytes(img[C0 + 0x10 + 5:C0 + 0x10 + 7]) == b'\x00\x3a', "SMM module does not load at 3A00h"
        raw0 = bytes(img[C0 + ents[0][0]:C0 + ents[0][0] + ents[0][1]])
        s0 = lh5.encode(raw0)
        assert lh5.decode(s0, len(raw0)) == raw0
        e1 = ents[1]
        blob1 = bytes(img[C0 + e1[0]:C0 + e1[0] + e1[1]])
        o0 = ents[0][0]
        o1 = (o0 + 8 + len(s0) + 15) & ~15
        area = img[C0:C0 + CSZ]
        area[o0:] = bytes(CSZ - o0)
        area[o0:o0 + 8] = struct.pack('<II', len(s0), len(raw0))
        area[o0 + 8:o0 + 8 + len(s0)] = s0
        area[o1:o1 + len(blob1)] = blob1
        struct.pack_into('<HHI', area, 0, *off2ptr(o0)[::-1], len(s0) + 8)
        struct.pack_into('<HHI', area, 8, *off2ptr(o1)[::-1], len(blob1))
        img[C0:C0 + CSZ] = area
        smm_lh5(img)
        print(f"entry 0 (SMM): {len(raw0):#x} -> {len(s0) + 8:#x}, entry 1 moved to {o1:05x}")
        ents = directory(img)
    if setup is not None:
        raw = open(setup, 'rb').read()
        stream = lh5.encode(raw)
        assert lh5.decode(stream, len(raw)) == raw
        if len(ents) == 2:                       # 750: entry 1 is the last one, rewrite it in place
            o1 = ents[1][0]
            end = o1 + 8 + len(stream)
            assert end <= CSZ - 1, f"does not fit: ends at {end:#x}, {end - (CSZ - 1)} bytes too many"
            area = img[C0:C0 + CSZ]
            area[o1:] = bytes(CSZ - o1)
            area[o1:o1 + 8] = struct.pack('<II', len(stream), len(raw))
            area[o1 + 8:end] = stream
            seg, off = off2ptr(o1)
            struct.pack_into('<HHI', area, 8, off, seg, len(stream) + 8)
            img[C0:C0 + CSZ] = area
            print(f"entry 1 (setup): {o1:05x}+{len(stream) + 8:#x}, free {CSZ - 1 - end} bytes")
            ents = None
    if setup is not None and ents is not None:
        e0, e1, e2 = ents
        blob2 = bytes(img[C0 + e2[0]:C0 + e2[0] + e2[1]])
        o1 = e1[0]
        o2 = (o1 + 8 + len(stream) + 15) & ~15
        end = o2 + len(blob2)
        assert end <= CSZ - 1, f"does not fit: ends at {end:#x}, {end - (CSZ - 1)} bytes too many"
        area = img[C0:C0 + CSZ]
        area[o1:] = bytes(CSZ - o1)
        area[o1:o1 + 8] = struct.pack('<II', len(stream), len(raw))
        area[o1 + 8:o1 + 8 + len(stream)] = stream
        area[o2:end] = blob2
        for i, (o, ln) in ((1, (o1, len(stream) + 8)), (2, (o2, len(blob2)))):
            seg, off = off2ptr(o)
            struct.pack_into('<HHI', area, i * 8, off, seg, ln)
        img[C0:C0 + CSZ] = area
        print(f"entry 1 (setup): {o1:05x}+{len(stream) + 8:#x}, entry 2 moved to {o2:05x}, "
              f"free {CSZ - 1 - end} bytes")
    if date is not None:
        new = date.encode()
        assert re.fullmatch(rb'(0[1-9]|1[0-2])/(0[1-9]|[12]\d|3[01])/\d\d', new), "date must be MM/DD/YY"
        old = bytes(img[0x1FFF5:0x1FFFD])
        sites = [m.start() for m in re.finditer(re.escape(old), bytes(img[:C0]))]
        assert 0x1FFF5 in sites and len(sites) == 3, (old, [hex(s) for s in sites])
        for s in sites:
            img[s:s + 8] = new
        print(f"date {old.decode()} -> {date} at {', '.join(f'{s:05x}' for s in sites)}")
    if hook:
        hook_post(img)
    fix_sums(img)
    assert sums(img) == [0, 0, 0]
    open(out, 'wb').write(img)
    check(out)


def main():
    a = sys.argv[1:]
    if a[:1] == ['check']:
        check(a[1])
    elif a[:1] == ['unpack']:
        unpack(a[1], a[2])
    elif a[:1] == ['pack']:
        hook, smm = '--hook' in a, '--smm' in a
        a = [x for x in a if x not in ('--hook', '--smm')]
        opts = dict(zip(a[3::2], a[4::2]))
        pack(a[1], a[2], opts.get('--setup'), opts.get('--date'), hook, smm)
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
