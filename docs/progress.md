# Progress log

This is what has been done, in order, and what is still open. The technical detail is in [755c.md](755c.md)
(755C/Cs, 355/360) and [755ce.md](755ce.md) (755CE/CD/CV/CX).

## 2026-12-18: the 755CE/CD/CV/CX BIOS (91G2006, sytpe144)

- **Unpacked IBM's update diskette.** It holds one 512 KB image, `$0017000.FL1`, which contains:
  - two compressed blobs: A = Easy-Setup, B = the "We Love ThinkPad" module
  - four 64 KB banks: video ROM, F000 runtime, empty, hibernation ROM plus the reset vector

  Every region carries an 8-bit sum of 0, with the fix-up in its last byte.
- **Cracked the compression.** The blobs are raw LHA -lh5- streams. `tools/lh5.py` decodes and encodes them
  (checked against 7-Zip both ways). `tools/fl1.py` unpacks and repacks the whole image; an unmodified repack
  matches IBM's banks and checksums.
- **Got IBM's Easy-Setup running in QEMU**, with a boot sector that loads blob A like the BIOS does. That made
  it possible to measure its delay loops and write `patch_fastsetup.py`, which removes the icon animations
  (about 1.3 s per icon).
- **Found an IDE geometry bug.** The BIOS translates CHS by doubling heads in an 8-bit register. A 16-head
  drive over about 4.2 GB, which includes every CompactFlash card, wraps the head count to 0 and becomes
  invisible. A fix is planned: 255-head LBA-assisted translation.
- **Decoded PS2.EXE's SMAPI calls**, the hidden settings, from its disassembly.
- **Wrote tpsetup**, a text-mode AMI-style setup that replaces Easy-Setup's entry point and keeps IBM's
  Easy-Setup as a payload. It runs from a boot floppy, which also writes a debug log. Features:
  - main menu, advanced settings over SMAPI, system information
  - color schemes, save/no-save, restart, timeout
  - AMI-style memory count and summary screen, POST error list
  - BIOS dump to floppy
- **Took the first real flash dump** (755CX P75), read through the BIOS's own window switch. It matched IBM's
  file except for an older factory date kept in the top bank.
- **Worked out the flasher.** `UPDTFLSH.EXE` erases and programs an Intel 28F0x0-type chip at 12 V with no
  boot block. A failed flash needs an external programmer.
- **The first 755CE flash candidate was rejected.** Its power/keyboard controller was failing: no battery
  detect, dead power switch. Rule since then: only flash machines that pass IBM's POST cleanly.

## 2026-12-18 to 19: the 755C/Cs (91G1533, sytps143)

- **Unpacked the diskette.** It has four 256 KB images, one per machine:
  - 750, 750Ce: a different chipset
  - 355/360 and 755C/Cs: the same format, with a directory of lh5 modules in a 128 KB compressed area

  The window switch for reading the chip was found too, and the first 755C dump matched IBM's file exactly.
- **SMAPI:** the 755C has no BIOS SMAPI handler. The SMM trap on port 15EEh doesn't know the CE's functions,
  so its settings had to be found another way.
- **Mapped the CMOS with PS2.EXE**, using a minimal DOS shell (`ps2map/`). It runs each PS2 command and dumps
  the CMOS after every one, seven rounds in all. Results:
  - **CMOS 32h/33h** is a CRC-16/CCITT-FALSE over 10h-31h.
  - **CMOS 40h** is an 8-bit sum over 40h-63h.
  - Every PS2 setting on the 755C now has a known CMOS location, including the per-power-mode timer blocks
    and the resume alarm. The full table is in [755c.md](755c.md).
- **tpsetup writes the 755C's settings directly to CMOS.** It fixes both checksums and verifies them, and goes
  view-only if they don't verify at start-up. Confirmed on the real machine. Per-mode timers are shown as one
  power-profile picker, not sixteen rows.
- **First modded flash (BIOS date 12/12/99).** IBM's flasher compares BIOS dates. With an equal date it says
  "not necessary"; with an older one it warns "downlevel" but lets you continue. A date-only image flashed
  fine, and a dump afterwards matched the file byte for byte.
- **tpsetup in ROM (12/13/99).**
  - `tools/fl1c.py` replaces the Easy-Setup module with tpsetup, which carries IBM's Easy-Setup inside it.
    It moves the next module up, fixes the directory and checksums, and sets the date.
  - Before flashing, IBM's own decompressor, run from the BIOS code in QEMU, unpacked the new module byte for byte.
  - A real bug was caught first: the ROM build's return to the BIOS assembled as a 32-bit far return.
  - **Flashed and working:** F1 opens tpsetup, and EASY-SETUP opens IBM's setup with Password and Startup enabled.
- **Easy-Setup without animations (12/14/99):** the CE patch was ported to the 755C's copy of Easy-Setup.
  Flashed, and much faster.
- **Boot screen and error handling (12/15/99, built, not yet flashed).**
  - Two small patches in empty ROM space hook the end of POST.
  - On a normal boot, tpsetup shows the memory count and summary, and F1 during the count opens setup.
  - With POST errors, it goes straight to IBM's Easy-Setup.
  - The hook also fixes a trap in IBM's launcher: it is entered with a near call but setup leaves with a far return.
- **Better compression:** `lh5.py` now uses optimal parsing and picks the best block size. Easy-Setup went from
  76 KB to 75 KB packed, about 1 KB saved, which made room for the boot screen.

## Open

- Flash without a charged battery pack: tools/patch_nobattery.py written, to be tested on the 755C.
- Flash and check the summary-only boot screen image.
- Decide the release date: 12/12/99 or 01/01/00.
- 355/360: verify the CMOS map on a real machine before allowing writes.
- 755CE: flash tpsetup on a healthy machine.
- Write our own flasher with logging, instead of IBM's power-cycle procedure.
- IDE geometry fix for CompactFlash and drives over 4.2 GB: in fl1c.py --hook (15-head trick), to be tested with an 8 GB CF card.
- Resume alarm UI; the TIMER suspend/hibernate bit; the CMOS 5Ch-5Fh block.
