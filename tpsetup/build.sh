#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Build tpsetup (floppy + ROM builds) and, when IBM's files are present, the payload blobs.
#   IBM=dir   folder with IBM's Easy-Setup module, unpacked from your own diskette:
#             0015000_e1.bin  755C/755Cs  ($0015000.FL1 from sytps143, tools/fl1c.py unpack)
#   Default: ../ibm.
# Outputs: out/setup_755c.bin (ROM module for tools/fl1c.py / make755c.sh), out/tpsetup.img (boot floppy).
#   FLOPPY_SETUP=file   Easy-Setup carried by the floppy (default: the 755C one, delays removed)
#   FLOPPY_PN=partno    its BIOS part number (default 91G1533)
#   FLOPPY_CFLAGS=...   extra compiler flags for the floppy build only
#   DOSDIR=dir          IBM DOS for the floppy's PS2 COMMAND SHELL item (default $IBM/dos if present): BOOTSECT.BIN
#                       (IBM DOS diskette boot sector), IBMBIO.COM, IBMDOS.COM, CONFIG.SYS, PS2.EXE, PS2.MSG, ...
#   BOOT_DELAY=n        seconds the ROM boot summary waits for F1 (default 5; not a setup option)
set -e
cd "$(dirname "$0")"
IBM=${IBM:-../ibm}
CF="-m16 -march=i486 -Os -ffreestanding -fno-pic -fno-pie -fno-stack-protector -fno-asynchronous-unwind-tables -fno-builtin -mregparm=0 -Wall -Wno-unused-function"
mkdir -p out
nasm -f bin ../emu/fboot.asm -o out/fboot.bin
gcc $CF -c crt0_rom.S -o out/crt0_rom.o
gcc $CF -c bios.S -o out/bios.o
gcc $CF -c lh5dec.c -o out/lh5dec.o
for v in rom floppy; do
  D="-DBOOT_DELAY=${BOOT_DELAY:-5}"; [ $v = floppy ] && D="$D -DFLOPPY $FLOPPY_CFLAGS"
  gcc $CF $D -c main.c -o out/main_$v.o
  ld -m elf_i386 -T link_rom.ld -nostdlib -o out/tpsetup_$v.elf out/crt0_rom.o out/main_$v.o out/lh5dec.o out/bios.o
  objcopy -O binary -j .text -j .rodata -j .data out/tpsetup_$v.elf out/tpsetup_$v.bin
done
if [ ! -f "$IBM/0015000_e1.bin" ]; then
  echo "no $IBM/0015000_e1.bin: built the programs only (unpack \$0015000.FL1 with tools/fl1c.py)"; exit 0
fi
# 755C/755Cs: Easy-Setup without animation delays, nested in the ROM build (tools/fl1c.py pack --setup)
python3 -I ../tools/patch_fastsetup.py "$IBM/0015000_e1.bin" out/0015000_e1_fast.bin >/dev/null
python3 -I mkblob.py out/tpsetup_rom.elf out/tpsetup_rom.bin out/0015000_e1_fast.bin out/setup_755c.bin 91G1533
python3 -I mkblob.py out/tpsetup_floppy.elf out/tpsetup_floppy.bin "${FLOPPY_SETUP:-out/0015000_e1_fast.bin}" out/floppy_payload.bin "${FLOPPY_PN:-91G1533}"
python3 -I mkfloppy.py out/fboot.bin out/floppy_payload.bin out/tpsetup.img ${DOSDIR:-$( [ -d "$IBM/dos" ] && echo "$IBM/dos")}
