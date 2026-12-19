# thinkpad-755c-bios

Custom BIOS work for the IBM ThinkPad 755 family. It covers mainly the 755C/755Cs (BIOS 91G1533),
plus the 755CE/CD/CV/CX (91G2006).

The main piece is **tpsetup**, a text-mode BIOS setup in the style of a 486-era AMI BIOS. It goes into
the BIOS flash in place of IBM's setup entry point, and keeps IBM's graphical Easy-Setup inside it. Also
here: the tools to unpack, repack and checksum IBM's flash images, the complete CMOS map of the 755C,
and the notes from reverse-engineering all of it.

The source code here is ours. The ready-to-write diskette images in [releases/](releases/) are built from
IBM's own BIOS update diskette (`sytps143`), so they contain IBM's BIOS, IBM's flasher and IBM's DOS
boot files, with our changes. IBM's part numbers, copyright strings and model bytes are never changed,
because some software checks them. The only change to IBM's own BIOS data is the BIOS date, which IBM's
flasher requires.

## Diskette images

Write them to a 1.44 MB floppy with **RawWrite for Windows** (or `dd` on Linux). Check the SHA-256
against [releases/SHA256SUMS](releases/SHA256SUMS) first.

| image | what | tested |
|---|---|---|
| [`755c-tpsetup-121499.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-tpsetup-121499.img) (flasher, latest) | **755C/755Cs:** tpsetup in ROM (F1), IBM Easy-Setup inside it without the animation delays. BIOS date 12/14/99 | flashed and working |
| [`755c-tpsetup-121399.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-tpsetup-121399.img) | 755C/755Cs: tpsetup in ROM, Easy-Setup with IBM's animations. BIOS date 12/13/99 | flashed and working |
| [`755c-dateonly-121299.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-dateonly-121299.img) (recovery) | 755C/755Cs: IBM's BIOS with only the date changed to 12/12/99. The way back from a tpsetup ROM | flashed and working |

Click an image name to download it. See [CHANGELOG.md](CHANGELOG.md) for what changed in each one.

To flash: boot the flash disk, answer the prompts, press Y, then power off and on with the disk still in
the drive. IBM's flasher only flashes a BIOS with a different date. With an older date it warns
"downlevel", and you can still continue.

**IBM's flasher needs a charged battery pack as well as AC power.** Most 755s don't have a working battery
anymore. `tools/patch_nobattery.py` removes that check from IBM's 755C/355/360 flasher, and `make755c.sh`
applies it to the diskettes it builds. Keep the AC adapter plugged in, because nothing checks it then. This is
not yet tested on a real machine, so the images in `releases/` still have IBM's unpatched flasher.

## Status (2026-12-19)

New images go into `releases/` only after they have been flashed and checked on a real machine.


| | 755C/755Cs (91G1533) | 755CE/CD/CV/CX (91G2006) | 355/360 (91G1534) |
|---|---|---|---|
| Unpack/repack flash image | done | done | done (same format as the 755C) |
| tpsetup from a boot floppy | done, settings writable | done | view-only (CMOS map not verified) |
| tpsetup in ROM (F1) | **flashed and working** | built, never flashed | not yet |
| Easy-Setup without animation delays | **flashed and working** | built | not yet |
| AMI-style boot screen in ROM | built, QEMU-tested, not yet flashed | no | no |

See [docs/progress.md](docs/progress.md) for the full history, and [docs/755c.md](docs/755c.md) and
[docs/755ce.md](docs/755ce.md) for the technical notes.

## tpsetup

- **Main menu:** EASY-SETUP (IBM's graphical setup), ADVANCED SETUP, SYSTEM INFORMATION, save and restart,
  restart without saving, and exit and continue booting.
- **Advanced setup:** the settings IBM only exposed through `PS2.EXE`. On the 755C these are:
  - power profiles: CPU speed, disk, LCD-off and suspend timers, per power mode
  - standby, lid-close suspend, resume on ring, low-battery action and beep
  - speaker LED, volume and beep; audio and its IRQ
  - serial, UltraBay serial and parallel port (LPT1-3, bidirectional, EPP)
  - typematic rate, TrackPoint and vertical expansion

  The 755C keeps these in CMOS under two checksums (CRC-16/CCITT over 10h-31h, 8-bit sum over 40h-63h).
  tpsetup refuses to write when it can't verify them.
- **Color schemes:** switch with F2/F3; F10 saves and restarts.
- **Boot screen (ROM, 755C):** an AMI-style memory count and system summary on every power-on, after IBM's
  POST. Press F1 during the count to open setup.
- **POST errors (ROM, 755C):** go straight to IBM's Easy-Setup, which shows them.
- **Floppy build:** the same program boots from a diskette. It adds a debug log (`LOG.TXT`) and a BIOS dump
  to the floppy (`OLDBIOS.BIN`).

## Building

Needs gcc (with `-m16`), binutils, nasm, python3 and mtools.

```sh
mkdir ibm
python3 tools/fl1c.py unpack '$0015000.FL1' ibm      # 755C/Cs, from sytps143 -> ibm/0015000_e1.bin
python3 tools/fl1.py  unpack '$0017000.FL1' ibm      # 755CE/CD/CV/CX, from sytpe144 -> ibm/blobA.bin
tpsetup/build.sh                                     # tpsetup/out/: tpsetup.img (floppy), setup_755c.bin
tools/make755c.sh '$0015000.FL1' sytps143.img 12/15/99 755cflash.img
```

`make755c.sh` builds a 755C flash diskette. It replaces `$0015000.FL1` on IBM's own update diskette;
IBM's flasher, `UPDTFLSH.EXE`, does the flashing. Choose a date newer than the BIOS in the machine, or
the flasher warns about a "downlevel" BIOS. You can still go ahead after that warning.

## Tools

| file | what |
|---|---|
| `tools/lh5.py` | LHA -lh5- codec. The encoder uses optimal parsing and comes out about 6% smaller than IBM's |
| `tools/fl1c.py` | 755C/355/360 images: check, unpack, pack (replace Easy-Setup, move modules, set date, POST hooks, fix sums) |
| `tools/fl1.py` | 755CE/CD/CV/CX images: check, unpack, pack |
| `tools/patch_fastsetup.py` | removes Easy-Setup's animation delays (755CE and 755C versions) |
| `tools/patch_date.py` | BIOS date patch, 755CE |
| `tools/patch_nobattery.py` | lets IBM's 755C/355/360 flasher run without a charged battery pack |
| `tools/unexepack.py` | unpacks EXEPACK-compressed DOS programs such as IBM's flasher, to read them |
| `tpsetup/` | the setup program (C and assembly, 16-bit real mode) |
| `emu/` | QEMU harness: boot sectors that run Easy-Setup or tpsetup like the BIOS does, plus screenshot and trace scripts |
| `dumpbios/` | DOS tool that reads the flash chip through the BIOS's own window switch |
| `ps2map/` | a minimal DOS shell and RAM disk used to map PS2.EXE settings to CMOS bytes |

## Safety

Flashing a ThinkPad 755 BIOS is risky. IBM's flasher erases the whole chip and there's no boot block,
so a bad image means desoldering the chip or using an external programmer. Before flashing:
- Check the floppy build on the machine first.
- Keep a diskette with a known-good image, and dump your original BIOS before anything else.
- Only flash a machine that passes IBM's own POST, with a working power switch and battery gauge.

## Disclaimer

The IBM ThinkPad BIOS, IBM Easy-Setup, the IBM flash utility (`UPDTFLSH.EXE`) and the IBM DOS boot files
in the diskette images are the property and copyright of IBM. They are included unchanged, except for the
modifications described in this repository (tpsetup, the POST hooks, the Easy-Setup delay patch and the
BIOS date). IBM and ThinkPad are trademarks of IBM, and ThinkPad is now a trademark of Lenovo. This project
is not affiliated with, endorsed by or supported by IBM or Lenovo.

Everything here is provided as is, with no warranty of any kind. Flashing a BIOS can make a machine
unbootable. You use these files at your own risk. **The author is not responsible if you brick your machine.**
Every image in `releases/` was flashed and tested successfully on the author's own hardware before it was
published. That doesn't guarantee it works on yours: check the SHA-256, keep a recovery disk, and only flash
a machine that passes IBM's POST.

## License

The source code written for this project (tpsetup, the tools, the test harness and the notes) is
GPL-2.0-only, see [LICENSE](LICENSE). The license covers only that code and the modified parts. It does not
cover IBM's BIOS or the other IBM files in the images.
