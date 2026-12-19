#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Set the BIOS date in unpacked banks (so a modded BIOS is recognisable).

  patch_date.py BANKDIR MM/DD/YY      edits bank4/5/7.bin in place

Copies of IBM's "11/07/96" (91G2006):
  bank7 FFF5, bank5 FFF5   date at F000:FFF5 (the one DOS/Windows read; both banks map at F000)
  bank5 DEAC               length-prefixed copy (\\x02 + date) used by BIOS code
  bank4 00C5               copy next to the "... VERSION 1.00" string
Only the date changes; IBM's part number, copyright and model bytes stay as they are.
fl1.py pack fixes the region checksums afterwards.
"""
import re, sys

OLD = b'11/07/96'
SITES = [('bank7', 0xFFF5), ('bank5', 0xFFF5), ('bank5', 0xDEAC), ('bank4', 0x00C5)]


def main():
    d, new = sys.argv[1], sys.argv[2].encode()
    assert re.fullmatch(rb'(0[1-9]|1[0-2])/(0[1-9]|[12]\d|3[01])/\d\d', new), "date must be MM/DD/YY"
    banks = {}
    for b, o in SITES:
        img = banks.setdefault(b, bytearray(open(f"{d}/{b}.bin", 'rb').read()))
        cur = bytes(img[o:o + 8])
        assert cur in (OLD, new), f"{b}:{o:04x} holds {cur!r}, expected {OLD!r}"
        img[o:o + 8] = new
        print(f"{b} {o:04X}: {cur.decode()} -> {new.decode()}")
    for b, img in banks.items():
        assert img.count(OLD) == 0, f"{b}: another copy of {OLD!r} left"
        open(f"{d}/{b}.bin", 'wb').write(img)


if __name__ == '__main__':
    main()
