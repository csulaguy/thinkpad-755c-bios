# Changelog

Releases are 755C/755Cs (BIOS 91G1533) flash diskettes, built from IBM's `sytps143` update diskette.
Each one is named after the BIOS date it sets, and was flashed and tested on real hardware before release.
Write it with RawWrite for Windows (or `dd`) and check the SHA-256 first.

## Unreleased (built, not yet tested on hardware)

- **12/17/99:** fix for 8 GB CompactFlash cards and drives over 4.2 GB. Drives with 16 heads and more than 8192
  cylinders are set to 15 heads, which gives 240 logical heads and about 7.9 GB.
- **12/16/99:**
  - No-battery flasher: IBM's flasher no longer insists on a charged battery pack. Keep AC plugged in.
  - The boot screen is the summary only, with a countdown: F1 opens setup, Enter boots right away.
- **12/18/99:** Boot Summary Delay setting (2-30 s) in Advanced Setup, stored in CMOS 7Dh.
- 12/15/99: summary screen at the end of POST; POST errors go straight to IBM's Easy-Setup.
  Fixes a near-call/far-return trap in IBM's setup launcher.
- Better lh5 compressor: about 1 KB more room in the ROM.

## 755C 12/14/99: tpsetup + fast Easy-Setup

[`755c-tpsetup-121499.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-tpsetup-121499.img) (download), SHA-256 `0e3cd94d0f8f658fcf23e5149a0c4bab68b6e8852d44db4b4e25f5f54ddd9b8e`

- Everything in 12/13/99.
- IBM's Easy-Setup without its animation delays: six delay calls removed, so the icons respond at once.

## 755C 12/13/99: tpsetup in ROM

[`755c-tpsetup-121399.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-tpsetup-121399.img) (download), SHA-256 `3ab0bbd25071b62361ce38aff15d616e1f7e821726aed0db5bfe81a0b8ef9dd9`

- F1 at power-on opens tpsetup, an AMI-style text setup, instead of IBM's Easy-Setup.
- tpsetup's EASY-SETUP item starts IBM's graphical Easy-Setup (Password and Startup work).
- Advanced Setup writes the 755C's PS2.EXE-only settings straight to CMOS and keeps both checksums valid:
  - power profiles, standby, lid, resume on ring, low battery
  - display, ports, audio and its IRQ, speaker, keyboard repeat, TrackPoint
- System information; save and restart; color schemes (F2/F3).

## 755C 12/12/99: date only (recovery)

[`755c-dateonly-121299.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-dateonly-121299.img) (download), SHA-256 `16cdf0a90746079b14a84d345df950a66f8662aa01f624386ef74ccceefe64f1`

- IBM's own BIOS with only the date changed (02/15/96 to 12/12/99), so IBM's flasher accepts it.
- Use it to go back to IBM's setup from any of the tpsetup images. It's older than them, so the flasher warns
  "downlevel"; answer Y.
