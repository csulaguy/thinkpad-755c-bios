#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Speed up IBM Easy-Setup (runs at 1000:0000) by removing animation delays.

  patch_fastsetup.py IN_setup.bin OUT_setup.bin

Works on the 755CE/CD/CV/CX Easy-Setup (blobA) and the 755C/Cs one (0015000_e1): the model is picked
by where the delay routine sits. The delay routine (AX x ~48 ms, timed by port 61h refresh toggles) is
1000:C819 (CE) / 1000:C787 (755C); the 755C call sites were found by matching the CE's code around them.
AX=0 would loop 65536 times, so the calls are replaced with NOPs instead.
Every patch checks the original bytes first.
"""
import sys

E8 = 0xE8
CE_PATCHES = [
    # (offset of CALL C819, description)
    (0xCB3D, "icon animation (door, ambulance...): 3 frames x 0.5 s"),
    (0x089C, "pause after every icon action: 0.5 s"),
    (0x2D09, "start-up device icon sequence, frame A: 0.7 s"),
    (0x2D38, "start-up device icon sequence, frame B: 0.7 s"),
    (0x2D72, "start-up device icon sequence, frame C: 0.7 s"),
    (0x2DAA, "start-up device icon sequence, end: 0.7 s"),
]
C_PATCHES = [
    (0xCAC8, "icon animation (door, ambulance...): 3 frames x 0.5 s"),
    (0x098C, "pause after every icon action: 0.5 s"),
    (0x2D0A, "start-up device icon sequence, frame A: 0.7 s"),
    (0x2D39, "start-up device icon sequence, frame B: 0.7 s"),
    (0x2D73, "start-up device icon sequence, frame C: 0.7 s"),
    (0x2DAB, "start-up device icon sequence, end: 0.7 s"),
]
DELAY_SIG = bytes.fromhex('60b93200e807004875f761c3')
MODELS = {0xC819: CE_PATCHES, 0xC787: C_PATCHES}


def main():
    d = bytearray(open(sys.argv[1], 'rb').read())
    DELAY = next(a for a in MODELS if d[a:a + len(DELAY_SIG)] == DELAY_SIG)
    for off, desc in MODELS[DELAY]:
        assert d[off] == E8, f"{off:#x}: not a CALL"
        tgt = (off + 3 + int.from_bytes(d[off + 1:off + 3], 'little', signed=True)) & 0xFFFF
        assert tgt == DELAY, f"{off:#x}: calls {tgt:#x}, expected {DELAY:#x}"
        d[off:off + 3] = b'\x90\x90\x90'
        print(f"1000:{off:04X}  NOP delay  ({desc})")
    open(sys.argv[2], 'wb').write(d)


if __name__ == '__main__':
    main()
