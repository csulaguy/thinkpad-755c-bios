#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Build a 755C/755Cs flash diskette with tpsetup in ROM.
#   make755c.sh STOCK.FL1 SYTPS143.IMG MM/DD/YY OUT.img
# STOCK.FL1    IBM's $0015000.FL1 (91G1533, 02/15/96), from your own sytps143 diskette
# SYTPS143.IMG IBM's BIOS update diskette image (the flasher, UPDTFLSH.EXE, stays IBM's)
# MM/DD/YY     BIOS date: newer than the one in the machine, or IBM's flasher warns ("downlevel")
# Needs mtools and tpsetup/build.sh run first (tpsetup/out/setup_755c.bin).
# UPDTFLSH.EXE on the diskette gets the no-battery patch (patch_nobattery.py) unless NOBATTERY=0.
set -e
T=$(dirname "$0")
[ $# -eq 4 ] || { sed -n 3,8p "$0"; exit 1; }
python3 -I "$T/fl1c.py" pack "$1" "$4.FL1" --setup "$T/../tpsetup/out/setup_755c.bin" --date "$3" --hook
cp "$2" "$4"
MTOOLS_SKIP_CHECK=1 mcopy -o -i "$4" "$4.FL1" '::$0015000.FL1'
MTOOLS_SKIP_CHECK=1 mcopy -n -i "$4" '::$0015000.FL1' "$4.chk"
if [ "${NOBATTERY:-1}" = 1 ]; then
  MTOOLS_SKIP_CHECK=1 mcopy -n -i "$4" ::UPDTFLSH.EXE "$4.updt"
  python3 -I "$T/patch_nobattery.py" "$4.updt" "$4.updt2"
  MTOOLS_SKIP_CHECK=1 mcopy -o -i "$4" "$4.updt2" ::UPDTFLSH.EXE
  rm -f "$4.updt" "$4.updt2"
fi
cmp "$4.chk" "$4.FL1" && rm -f "$4.chk"
sha256sum "$4" "$4.FL1"
