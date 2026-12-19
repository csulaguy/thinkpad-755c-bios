#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Make the setup blob: tpsetup.bin (code+data) padded to _end_image, then IBM's Easy-Setup as a raw lh5 stream.
   mkblob.py tpsetup.elf tpsetup.bin IBM_setup.bin OUT.bin [PARTNO]   (PARTNO default 91G2006 = 755CE/CD/CV/CX)"""
import subprocess, struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import lh5
elf, binf, ibm, out = sys.argv[1:5]
pn = (sys.argv[5] if len(sys.argv) > 5 else '91G2006').encode()
assert len(pn) == 7
syms = {}
for line in subprocess.run(['nm', elf], capture_output=True, text=True).stdout.splitlines():
    p = line.split()
    if len(p) == 3: syms[p[2]] = int(p[0], 16)
img = bytearray(open(binf, 'rb').read())
end = syms['_end_image']
assert len(img) <= end, (len(img), end)
img += bytes(end - len(img))
assert end + 0x1000 < 0xF000, f"program too big: {end:#x}"
raw = open(ibm, 'rb').read()
stream = lh5.encode(raw)
struct.pack_into('<II', img, syms['payload_len'], len(stream), len(raw))
img[syms['payload_pn']:syms['payload_pn'] + 8] = pn + b'\0'
img += stream
open(out, 'wb').write(img)
print(f"program {end:#x} bytes (bss to {syms['_bss_end']:#x}), payload {len(stream):#x} -> blob {len(img):#x}")
