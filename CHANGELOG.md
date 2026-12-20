# Changelog

Releases are 755C/755Cs (BIOS 91G1533), 355/360 (91G1534) and 750 (91G1719) flash diskettes, built from IBM's `sytps143` update diskette.
Each one is named after the BIOS date it sets, and was flashed and tested on real hardware before release.
Write it with RawWrite for Windows (or `dd`) and check the SHA-256 first.

## 2026-12-20: one flash disk for the 755C, the 355/360 and the 750

`7xx-tpsetup-755c-122299-360-010297-750-010497.img`, SHA-256 `4192f7fca9b23de81fd3161f0c8a365f45b7a0a8c5378583eb83063c7a46cf00`

IBM's flasher picks the BIOS file by model, so this one disk now carries all three of our BIOSes. It replaces
`7xx-tpsetup-755c-122299-360-010297.img`. Its 755C and 360 files are byte for byte the ones on that disk.
- 750/750C/750P (BIOS 91G1719), BIOS date 01/04/97, **flashed and working on a 750**: tpsetup in ROM (F1) with Advanced
  Setup for the 750's own CMOS layout (two checksums), boot summary screen with countdown, and the 750's Easy-Setup without
  the animation delays. The SMM module is packed with lh5 to free 16.9 KB, and IBM's decoder unpacks it into SMRAM.
- 755C 12/22/99 and 360 01/02/97: unchanged.
- No-battery flasher.

Audio on/off for the 750 (01/05/97) is built but hasn't been flashed yet.

Source only, no release yet: tpsetup 1.31 has a new two-column main menu, with Advanced Setup split into groups
(Date and Time, Power Management, Display, Ports and Devices, Boot) and a new default color scheme. The release
diskettes above still carry the tpsetup each one was tested with.

## 2026-12-19: no-battery flasher on all releases

All three release diskettes now carry the patched flasher, which runs without a battery pack (AC only).
The BIOS files on them are byte for byte the ones that were tested; only 2 bytes of `UPDTFLSH.EXE` changed.
New SHA-256s are in [releases/SHA256SUMS](releases/SHA256SUMS).

## 2026-12-19: one flash disk for the 755C and the 355/360

`7xx-tpsetup-755c-122299-360-010297.img`, SHA-256 `0af5ce3eb0a79f055cf4d2e7e1050e97afaa7f38b142b6571d654aaa00aa1d67`

IBM's update diskette holds one BIOS file per machine family and its flasher picks by model, so this disk carries
both our BIOSes. Flashed successfully on a 755C and on a 360CSE.
- 755C, BIOS date 12/22/99: everything since 12/14/99. Boot summary screen with port names (COM1 3F8, LPT1 378) and a
  Boot Summary Delay option (Advanced Setup > Startup, 2-30 s, CMOS 76h); live clock in Advanced Setup; POST errors
  straight to Easy-Setup; 8 GB CF fix; clears the 12/18/99 test build's leftover bits in CMOS 7Dh; smaller ROM build.
- 355/360, BIOS date 01/02/97: the same BIOS as `360-tpsetup-010297.img`.
- No-battery flasher, both of IBM's battery checks patched. Keep AC plugged in.

## 2026-12-19: 355/360 images

- `360-tpsetup-010297.img`, SHA-256 `531a4908d7b05cebfcc500a5fe9538a0fc05c57afa9a452acd89a4b9a9eb6ac7`: tpsetup in ROM for the 355/360
  with its own Easy-Setup (animation delays removed), boot summary screen, POST errors to Easy-Setup, CF fix, and the
  no-battery flasher (both of IBM's battery checks patched). **Flashed and working on a 360CSE.**
- `360-restore-stock.img`, SHA-256 `e354f99acf835187787816d940905a859017f669d227c6c23bf1697a7b66fab1`: IBM's original 360 BIOS with the
  no-battery flasher.

## Unreleased (built, not yet tested on hardware)
- **750/750C/750P (BIOS 91G1719)**, built from IBM's last 750 BIOS (03/13/96); works on any 750 whatever revision it
  has now (the original is 59G3970, 12/20/93). Details: docs/750.md.
  - Boot summary screen, F1 menu, POST errors to Easy-Setup, the 750's Easy-Setup without animation delays.
    Confirmed on a 750.
  - The 750's 50 KB SMM (power management) module, which IBM stored uncompressed, is packed with lh5 and unpacked into
    SMRAM at POST by IBM's own decoder (`fl1c.py --smm`): 16.9 KB freed, room for the full tpsetup. Confirmed on a 750
    (POST, power management, suspend/resume).
  - Fixed: the countdown froze on the 750 (its setup launcher leaves interrupts off). Confirmed on a 750.
  - Advanced Setup for the 750: display, screen expansion, keyboard repeat, volume, parallel port, TrackPoint,
    speaker indicator, audio IRQ, with the 750's two CMOS checksums (writes match PS2.EXE's bytes). Confirmed on a 750.
  - Audio on/off on the 750: not in CMOS there; set through the 750's SMAPI (8600h/8601h, SMI port from the 82360SL's
    second NVRAM bank), as PS2.EXE does. Not yet flashed. The 755C/360 build leaves all 750 code out.
- tpsetup floppy: DUMP BIOS TO FLOPPY works on the 750 family (checked on a 750 with the original 59G3970 BIOS).

- **No-battery flasher for the 355/360:** the 360 goes through a second copy of IBM's battery check, which the
  first patch missed. `patch_nobattery.py` now patches both (2 more bytes).
- **355/360, 01/01/97:** tpsetup in ROM for the 360 (F1), built with `make360.sh`. The 360's CMOS map turned out
  identical to the 755C's (checked with PS2 on a 360CSE), so its settings are writable; Speaker Indicator and EPP
  are hidden because the 360 doesn't have them. The POST hooks are ported too (the 360's POST is the 755C's
  code at shifted addresses): boot summary screen, POST errors straight to Easy-Setup, and the 8 GB CF fix.
- **12/22/99:** the ROM build leaves out the other models' settings code: 2.9 KB free in the 755C ROM instead of 0.8 KB.
- **12/21/99:**
  - Boot Summary Delay is a setup option again (Advanced Setup > Startup, 2-30 s), now stored in CMOS 76h.
    No IBM code uses that byte, and it's outside both checksums. Anything else in 76h means the default 5 s.
  - The clock in Advanced Setup ticks every second.
  - The summary screen lists the serial and parallel ports again (they came out blank), as COM1 3F8, LPT1 378.
  - Test floppy: a PS2 COMMAND SHELL menu item boots IBM DOS from the same floppy and runs PS2.EXE.
- **12/18/99 (test build, withdrawn):** a Boot Summary Delay option in Advanced Setup. Flashed, and the boot
  screen, the error handling and the no-battery flasher all worked. But the option stored its value in
  CMOS 7Dh, which IBM's BIOS uses itself: POST error 185 (it cleared after a restart), and the delay read
  back wrong. The option was removed.
- **12/17/99:** fix for 8 GB CompactFlash cards and drives over 4.2 GB. Drives with 16 heads and more than 8192
  cylinders are set to 15 heads, which gives 240 logical heads and about 7.9 GB.
- **12/16/99:** the boot screen is the summary only, with a countdown: F1 opens setup, Enter boots right away.
- **12/15/99:** summary screen at the end of POST; POST errors go straight to IBM's Easy-Setup.
  Fixes a near-call/far-return trap in IBM's setup launcher.
- Better lh5 compressor: about 1 KB more room in the ROM.

## 755C 12/14/99: tpsetup + fast Easy-Setup

[`755c-tpsetup-121499.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-tpsetup-121499.img) (download), SHA-256 `8195da5319a98336b234d7d1493bbc585e75c59415397ff0343c7e173089b1a9`

- Everything in 12/13/99.
- IBM's Easy-Setup without its animation delays: six delay calls removed, so the icons respond at once.

## 755C 12/13/99: tpsetup in ROM

[`755c-tpsetup-121399.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-tpsetup-121399.img) (download), SHA-256 `2eb41fb0a3a87e1355dd36b71d8ec60d75211cad2653d65e9a591e53216963ec`

- F1 at power-on opens tpsetup, an AMI-style text setup, instead of IBM's Easy-Setup.
- tpsetup's EASY-SETUP item starts IBM's graphical Easy-Setup (Password and Startup work).
- Advanced Setup writes the 755C's PS2.EXE-only settings straight to CMOS and keeps both checksums valid:
  - power profiles, standby, lid, resume on ring, low battery
  - display, ports, audio and its IRQ, speaker, keyboard repeat, TrackPoint
- System information; save and restart; color schemes (F2/F3).

## 755C 12/12/99: date only (recovery)

[`755c-dateonly-121299.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-dateonly-121299.img) (download), SHA-256 `91b2cfb2f67ca9fafbddf198ede0102dfdafdd07b914563421d22a553aac92bf`

- IBM's own BIOS with only the date changed (02/15/96 to 12/12/99), so IBM's flasher accepts it.
- Flashes without a battery pack, like the others.
- Use it to go back to IBM's setup from any of the tpsetup images. It's older than them, so the flasher warns
  "downlevel"; answer Y.
