#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Unpack a Microsoft EXEPACK-compressed DOS .EXE (used by IBM's UPDTFLSH.EXE).

  unexepack.py IN.EXE OUT.EXE

EXEPACK: the load image is RLE-packed and decoded backwards from its end. At the entry CS:0
there is a header (real IP, real CS, mem start, exepack size, real SP, real SS, dest length in
paragraphs, skip length, "RB"), then the unpacker stub, then a packed relocation table: for each
of 16 segments (0000h, 1000h, ... F000h) a word count and that many offsets.
Commands, read backwards: B0/B1 = fill (word count, byte), B2/B3 = copy (word count, bytes);
odd = last command. Trailing FFh bytes before the first command are padding.
"""
import struct, sys


def unpack(d):
    (sig, lastp, npages, nrel, hdrp, minalloc, maxalloc, ss, sp, csum, ip, cs, relo, ovl) = \
        struct.unpack_from('<14H', d)
    assert sig == 0x5A4D
    size = npages * 512 - (512 - lastp if lastp else 0)
    img = bytearray(d[hdrp * 16:size])
    eh = cs * 16
    names = ('real_ip', 'real_cs', 'mem_start', 'exepack_size', 'real_sp', 'real_ss', 'dest_len')
    vals = struct.unpack_from('<7H', img, eh)
    h = dict(zip(names, vals))
    if img[eh + 14:eh + 16] == b'RB':
        skip, sigoff = 1, 14
    else:
        skip, = struct.unpack_from('<H', img, eh + 14)
        sigoff = 16
    assert img[eh + sigoff:eh + sigoff + 2] == b'RB', "not EXEPACK"
    # relocation table: after the stub; the stub is followed by the error message "Packed file is corrupt"
    msg = img.find(b'Packed file is corrupt', eh)
    assert msg > 0
    rp = msg + len(b'Packed file is corrupt')
    relocs = []
    for seg in range(16):
        n, = struct.unpack_from('<H', img, rp); rp += 2
        for _ in range(n):
            off, = struct.unpack_from('<H', img, rp); rp += 2
            relocs.append((seg * 0x1000, off))
    # decompress backwards: source = packed data before CS:0, dest length = dest_len paragraphs
    src = bytearray(img[:eh])
    out = bytearray(h['dest_len'] * 16)
    s = len(src) - 1
    while src[s] == 0xFF:
        s -= 1
    dpos = len(out)
    while True:
        cmd = src[s]; s -= 1
        cnt = src[s] << 8 | src[s - 1]; s -= 2
        if cmd & 0xFE == 0xB0:
            b = src[s]; s -= 1
            out[dpos - cnt:dpos] = bytes([b]) * cnt
            dpos -= cnt
        elif cmd & 0xFE == 0xB2:
            out[dpos - cnt:dpos] = src[s - cnt + 1:s + 1]
            s -= cnt; dpos -= cnt
        else:
            raise ValueError(f"bad command {cmd:#x}")
        if cmd & 1:
            break
    # bytes below what the commands covered are copied unchanged
    out[:dpos] = src[:dpos]
    # new header
    hdr_paras = (0x1C + 4 * len(relocs) + 15) // 16
    total = hdr_paras * 16 + len(out)
    hdr = bytearray(hdr_paras * 16)
    struct.pack_into('<14H', hdr, 0, 0x5A4D, total % 512, (total + 511) // 512, len(relocs), hdr_paras,
                     minalloc, maxalloc, h['real_ss'], h['real_sp'], 0, h['real_ip'], h['real_cs'], 0x1C, 0)
    for i, (seg, off) in enumerate(relocs):
        struct.pack_into('<HH', hdr, 0x1C + 4 * i, off, seg)
    return bytes(hdr + out), h, len(relocs)


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    out, h, n = unpack(d)
    open(sys.argv[2], 'wb').write(out)
    print(f"{sys.argv[1]}: real CS:IP {h['real_cs']:04x}:{h['real_ip']:04x} SS:SP {h['real_ss']:04x}:{h['real_sp']:04x}, "
          f"{len(out)} bytes, {n} relocations")
