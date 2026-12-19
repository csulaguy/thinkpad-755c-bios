# Progress log

This is what has been done, in order, and what is still open. The technical detail is in [755c.md](755c.md).

## 2026-12-18 to 19: the 755C/Cs (91G1533, sytps143)

- **Unpacked the diskette.** It has four 256 KB images, one per machine:
  - 750, 750Ce: a different chipset
  - 355/360 and 755C/Cs: the same format, with a directory of lh5 modules in a 128 KB compressed area

  The window switch for reading the chip was found too, and the first 755C dump matched IBM's file exactly.
- **SMAPI:** the 755C has no BIOS SMAPI handler for its settings (the SMM trap on port 15EEh answers every
  function with an error), so they had to be found another way.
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
- **Easy-Setup without animations (12/14/99):** IBM's Easy-Setup was run in QEMU to measure its delay loops
  (about 1.3 s per icon), and `patch_fastsetup.py` removes the six delay calls. Flashed, and much faster.
- **Boot screen and error handling (12/15/99).**
  - Two small patches in empty ROM space hook the end of POST.
  - On a normal boot, tpsetup shows the memory count and summary, and F1 during the count opens setup.
  - With POST errors, it goes straight to IBM's Easy-Setup.
  - The hook also fixes a trap in IBM's launcher: it is entered with a near call but setup leaves with a far return.
- **Better compression:** `lh5.py` now uses optimal parsing and picks the best block size. Easy-Setup went from
  76 KB to 75 KB packed, about 1 KB saved, which made room for the boot screen.

## 2026-12-19: no battery needed, boot screen confirmed

- **No-battery flashing.** IBM's flasher (`UPDTFLSH.EXE`, EXEPACK-packed) was unpacked with
  `tools/unexepack.py` and its power check traced: SMAPI 8001h (power management on), 8005h (battery charged)
  and a battery-level ratio. `patch_nobattery.py` skips the last two with a 2-byte jump and keeps the first.
  **Flashed on a 755C with no battery installed.** All release diskettes now carry this flasher.
- **Summary boot screen (12/16/99 to 12/18/99).** The RAM count was dropped; the summary shows the drive as
  the BIOS presents it (a DBOA-2540 reports 1050/16/63 and the BIOS uses 524/32/63). F1 opens setup, Enter
  boots. Flashed and working.
- **CompactFlash and drives over 4.2 GB (12/17/99).** The BIOS doubles heads in an 8-bit register, so a
  16-head drive past 8192 cylinders wraps to 0 heads. A hook after IDENTIFY reports 15 heads instead
  (240 logical heads, about 7.9 GB). Built; waiting for a CF card to test.
- **A setup option for the countdown didn't work (12/18/99).** CMOS 7Dh looked unused, but IBM's BIOS owns
  it: POST error 185 and a wrong delay. The option is gone; the delay is set at build time (12/19/99).

## Open

- Test the CF geometry fix with an 8 GB card.
- Decide the release date: 12/12/99 or 01/01/00.
- 355/360: verify the CMOS map on a real machine before allowing writes.
- Write our own flasher with logging, instead of IBM's power-cycle procedure.
- Resume alarm UI; the TIMER suspend/hibernate bit; the CMOS 5Ch-5Fh block.
