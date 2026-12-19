#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Build a 750/750C/750P flash diskette (IBM BIOS 91G1719) with tpsetup in ROM (F1). SETUP=none: date only.
# Full tpsetup ROM build (as the 755C) with the 750's Easy-Setup without delays, POST hooks. Room comes from packing
# the SMM module with lh5 (fl1c.py --smm, see docs/750.md); IBM's decoder unpacks it into SMRAM.
#   make750.sh STOCK.FL1 SYTPS143.IMG MM/DD/YY OUT.img
# STOCK.FL1    IBM's $000E000.FL1 (91G1719, 03/13/96), from your own sytps143 diskette
# SYTPS143.IMG IBM's BIOS update diskette image (the flasher, UPDTFLSH.EXE, stays IBM's)
# MM/DD/YY     BIOS date: newer than the one in the machine, or IBM's flasher warns ("downlevel")
# Needs mtools and tpsetup/build.sh run first with 000E000_e1.bin (tpsetup/out/setup_750.bin).
# The flasher does not check the battery on the 750; the no-battery patch is applied anyway (NOBATTERY=0: off).
set -e
T=$(dirname "$0")
[ $# -eq 4 ] || { sed -n 3,8p "$0"; exit 1; }
S=${SETUP:-$T/../tpsetup/out/setup_750.bin}
if [ "$S" = none ]; then python3 -I "$T/fl1c.py" pack "$1" "$4.FL1" --date "$3"
else python3 -I "$T/fl1c.py" pack "$1" "$4.FL1" --setup "$S" --date "$3" --hook --smm; fi
cp "$2" "$4"
MTOOLS_SKIP_CHECK=1 mcopy -o -i "$4" "$4.FL1" '::$000E000.FL1'
MTOOLS_SKIP_CHECK=1 mcopy -n -i "$4" '::$000E000.FL1' "$4.chk"
if [ "${NOBATTERY:-1}" = 1 ]; then
  MTOOLS_SKIP_CHECK=1 mcopy -n -i "$4" ::UPDTFLSH.EXE "$4.updt"
  python3 -I "$T/patch_nobattery.py" "$4.updt" "$4.updt2"
  MTOOLS_SKIP_CHECK=1 mcopy -o -i "$4" "$4.updt2" ::UPDTFLSH.EXE
  rm -f "$4.updt" "$4.updt2"
fi
cmp "$4.chk" "$4.FL1" && rm -f "$4.chk"
# keep IBM's directory timestamps on the replaced files (the flasher worked with them; looks stock)
python3 -I - "$2" "$4" <<'PY'
import sys
o = open(sys.argv[1], 'rb').read(); n = bytearray(open(sys.argv[2], 'rb').read())
root = 0x2600                                     # 1.44 MB FAT12: boot + 2 x 9 FAT sectors
for e in range(224):
    a = root + e * 32
    if n[a] == 0: break
    for b in range(224):
        oa = root + b * 32
        if o[oa] and o[oa:oa + 11] == n[a:a + 11]:
            n[a + 13:a + 20] = o[oa + 13:oa + 20]; n[a + 22:a + 26] = o[oa + 22:oa + 26]
open(sys.argv[2], 'wb').write(n)
PY
sha256sum "$4" "$4.FL1"
