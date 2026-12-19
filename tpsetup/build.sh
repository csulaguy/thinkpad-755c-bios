#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Build tpsetup (floppy + ROM builds) and, when IBM's files are present, the payload blobs.
#   IBM=dir   folder with IBM's Easy-Setup modules, unpacked from your own diskettes:
#             blobA.bin       755CE/CD/CV/CX  ($0017000.FL1, tools/fl1.py unpack)
#             0015000_e1.bin  755C/755Cs      ($0015000.FL1, tools/fl1c.py unpack)
#   Default: ../ibm. Nothing from IBM is in this repository.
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
  D=""; [ $v = floppy ] && D="-DFLOPPY"
  gcc $CF $D -c main.c -o out/main_$v.o
  ld -m elf_i386 -T link_rom.ld -nostdlib -o out/tpsetup_$v.elf out/crt0_rom.o out/main_$v.o out/lh5dec.o out/bios.o
  objcopy -O binary -j .text -j .rodata -j .data out/tpsetup_$v.elf out/tpsetup_$v.bin
done
if [ -f "$IBM/blobA.bin" ]; then
  # 755CE/CD/CV/CX: ROM blob and the boot floppy (out/tpsetup.img, carries the CE Easy-Setup)
  python3 -I mkblob.py out/tpsetup_rom.elf out/tpsetup_rom.bin "$IBM/blobA.bin" out/blobA_tpsetup.bin
  python3 -I mkblob.py out/tpsetup_floppy.elf out/tpsetup_floppy.bin "$IBM/blobA.bin" out/floppy_payload.bin
  python3 -I mkfloppy.py out/fboot.bin out/floppy_payload.bin out/tpsetup.img
else
  echo "no $IBM/blobA.bin: skipping the 755CE blob and the floppy"
fi
if [ -f "$IBM/0015000_e1.bin" ]; then
  # 755C/755Cs: Easy-Setup without animation delays, nested in the ROM build (tools/fl1c.py pack --setup)
  python3 -I ../tools/patch_fastsetup.py "$IBM/0015000_e1.bin" out/0015000_e1_fast.bin >/dev/null
  python3 -I mkblob.py out/tpsetup_rom.elf out/tpsetup_rom.bin out/0015000_e1_fast.bin out/setup_755c.bin 91G1533
else
  echo "no $IBM/0015000_e1.bin: skipping the 755C ROM blob"
fi
