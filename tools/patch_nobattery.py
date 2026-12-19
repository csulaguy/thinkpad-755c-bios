#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Let IBM's 7xx flasher (UPDTFLSH.EXE from sytps143, 755C/Cs + 355/360) run without a charged battery.

  patch_nobattery.py IN_UPDTFLSH.EXE OUT_UPDTFLSH.EXE

The 755C is machine type 5 (INT 15h C0h, model F8 submodel 64h). Before flashing, type 5 calls the
power check at 01BD:0B51 (unpacked linear 2721h), which uses SMAPI (INT 15h 5380h BH=7Eh for the port).
Error codes and the message each one shows (from the dialog table at DS:1890):
  BX=8001h, BH bit 0 clear        -> 3  "The system power management is disabled"
  BX=8005h, BH bit 0 clear        -> 4  "Your battery needs to be charged"
  ECX: high word 0                 -> 5  "This process requires AC power"
       low*100/high below 10       -> 6  "This process requires AC power"
With no battery pack, 8005h and the ECX test fail (or 8005h itself errors, code 7). The patch keeps
the 8001h test and skips the 8005h call and everything after it:
  277B: mov cx,000Ah  ->  jmp 27CC (return 0 = OK)
The 355/360 (submodel 63h, and the other models whose table entry sets the second flag) are type 5 too,
but call the twin check at 01BD:0C05 (linear 27D5h), same tests, same error codes:
  2830: mov cx,000Ah  ->  jmp 2860 (return 0 = OK)
It does NOT check the AC adapter for you: keep it plugged in.
The file is EXEPACK-packed; the site sits in a literal run, so the bytes are patched in place.
The patch checks its context first.
"""
import sys

PATCHES = [  # (context before, old bytes, new bytes)
    (bytes.fromhex('7508b80300ba0000eb56'), bytes.fromhex('b90a00'), bytes.fromhex('eb4f00')),   # 01BD:0B51, 755C
    (bytes.fromhex('7508b80300ba0000eb60'), bytes.fromhex('b90a00'), bytes.fromhex('eb2e00')),   # 01BD:0C05, 355/360
]


def main():
    d = bytearray(open(sys.argv[1], 'rb').read())
    for ctx, old, new in PATCHES:
        n = d.count(ctx + old)
        assert n == 1, f"context {ctx.hex()}+{old.hex()} found {n} times: not the expected UPDTFLSH.EXE"
        i = d.find(ctx + old) + len(ctx)
        d[i:i + len(new)] = new
        print(f"file offset {i:05x}: {old.hex()} -> {new.hex()}")
    open(sys.argv[2], 'wb').write(d)


if __name__ == '__main__':
    main()
