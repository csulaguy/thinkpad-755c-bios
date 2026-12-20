# thinkpad-755c-bios

Custom BIOS work for the IBM ThinkPad 755C/755Cs (BIOS 91G1533). The 355/360 (91G1534) uses the same
flash format and is supported too, and so is the 750/750C/750P (91G1719, see
[docs/750.md](docs/750.md)).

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

All these diskettes **flash without a battery pack**: their copy of IBM's flasher has the battery check
removed (see below). Each BIOS image is unchanged from the version that was tested.

| image | what | tested |
|---|---|---|
| [`7xx-tpsetup-755c-122299-360-010297-750-010497.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/7xx-tpsetup-755c-122299-360-010297-750-010497.img) (**one disk for all three**, latest) | **755C/755Cs, 355/360 and 750/750C/750P:** IBM's flasher picks the right BIOS by model. 755C 12/22/99: tpsetup, fast Easy-Setup, boot summary with settable delay (2-30 s), live clock, port names, CF fix. 360 01/02/97: same as `360-tpsetup-010297.img`. 750 01/04/97: tpsetup with the 750's Advanced Setup, boot summary, fast Easy-Setup (see below) | each BIOS on it flashed OK: 755C, 360CSE, 750 |
| [`755c-tpsetup-121499.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-tpsetup-121499.img) | **755C/755Cs:** tpsetup in ROM (F1), IBM Easy-Setup inside it without the animation delays. BIOS date 12/14/99 | flashed and working |
| [`755c-tpsetup-121399.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-tpsetup-121399.img) | 755C/755Cs: tpsetup in ROM, Easy-Setup with IBM's animations. BIOS date 12/13/99 | flashed and working |
| [`755c-dateonly-121299.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/755c-dateonly-121299.img) (recovery) | 755C/755Cs: IBM's BIOS with only the date changed to 12/12/99. The way back from a tpsetup ROM | flashed and working |

### 355/360 (BIOS 91G1534) only

These are for the ThinkPad 355/360 family. **Don't use them on a 755C** (IBM's flasher picks the BIOS file by model,
but keep it simple: one disk per machine).

| image | what | status |
|---|---|---|
| [`360-tpsetup-010297.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/360-tpsetup-010297.img) | **355/360:** tpsetup in ROM (F1), the 360's own Easy-Setup without animation delays, boot summary screen, POST errors to Easy-Setup, 8 GB CF fix, no-battery flasher. BIOS date 01/02/97 | **flashed and working** (360CSE) |
| [`360-restore-stock.img`](https://github.com/csulaguy/thinkpad-755c-bios/raw/main/releases/360-restore-stock.img) (recovery) | 355/360: IBM's original 02/21/96 BIOS with the no-battery flasher. The way back; the flasher warns "downlevel", answer Y | testing (stock BIOS) |

Click an image name to download it. See [CHANGELOG.md](CHANGELOG.md) for what changed in each one.

To flash: boot the flash disk, answer the prompts, press Y, then power off and on with the disk still in
the drive. IBM's flasher only flashes a BIOS with a different date. With an older date it warns
"downlevel", and you can still continue.

### Flashing without a battery

IBM's stock flasher refuses to run unless a charged battery pack is installed as well as AC power. Most 755s
don't have a working battery anymore. The flasher on these diskettes has that check removed
(`tools/patch_nobattery.py`, 2 bytes in `UPDTFLSH.EXE`). It has been used to flash a 755C with no battery
installed.

- **Keep the AC adapter plugged in for the whole flash.** With no battery, nothing checks the power any more,
  and a power cut halfway through the flash bricks the machine. There's no boot block to recover from.
- The flasher still refuses to run if power management is disabled.
- `make755c.sh` applies the patch to every diskette it builds (`NOBATTERY=0` keeps IBM's original).

### 750/750C/750P (BIOS 91G1719)

The 750's BIOS is on the combined disk above (`7xx-tpsetup-755c-122299-360-010297-750-010497.img`), BIOS date 01/04/97: tpsetup in ROM (F1) with Advanced Setup
for the 750's CMOS settings, boot summary screen with countdown, the 750's Easy-Setup without animation delays, POST hooks.
The SMM module is packed with lh5 to make room (IBM's decoder unpacks it into SMRAM). **Flashed and working on a 750.**

**Why the 750 needed extra work:** at first there wasn't enough room in the 750's flash for tpsetup. IBM stores the
750's 50 KB SMM (power management) module raw, uncompressed, so the stock image has only 6,719 bytes free, against
about 14 KB that tpsetup needs. The 755C and 360 BIOSes, a later design, store their modules compressed with lh5, and
the 750's own BIOS already has IBM's lh5 decoder for Easy-Setup. So `tools/fl1c.py --smm` packs the SMM module with
that same lh5 compression, which frees about 16.9 KB. IBM's own decoder unpacks it into SMRAM at boot, and the
unpacked result is byte for byte IBM's original module. That made room for the full tpsetup build, the same one the 755C and 360
get, and it works on the real machine: POST, power management and suspend/resume all run normally.

Next: audio on/off in Advanced Setup (the 750's CS4248 audio, through its SMAPI). That build (01/05/97) is ready and goes
into the combined disk once it has been flashed on a 750. How the 750's BIOS differs, and every change made to it, is in [docs/750.md](docs/750.md). Build it yourself with
`tools/make750.sh`.

## Status (2026-12-20)

New images go into `releases/` only after they have been flashed and checked on a real machine.

| | 755C/755Cs (91G1533) | 355/360 (91G1534) | 750/750C/750P (91G1719) |
|---|---|---|---|
| Unpack/repack flash image | done | done (same format as the 755C) | done (SMM module packed to make room) |
| tpsetup from a boot floppy | done, settings writable | done, settings writable (CMOS map checked with PS2 on a 360CSE) | done |
| tpsetup in ROM (F1) | **flashed and working** | **flashed and working** (360CSE) | **flashed and working** |
| Advanced Setup | **flashed and working** | **flashed and working** | **flashed and working**; audio on/off built, not flashed |
| Easy-Setup without animation delays | **flashed and working** | **flashed and working** | **flashed and working** |
| Flashing without a battery pack | **flashed and working** | patched (second battery check) | patched (the 750 flasher doesn't check) |
| Boot summary screen with countdown | **flashed and working** (12/18/99 test build) | **flashed and working** | **flashed and working** |
| 8 GB CompactFlash geometry fix | built, waiting for a CF card to test | built | not built |

See [docs/progress.md](docs/progress.md) for the full history and [docs/755c.md](docs/755c.md) for the
technical notes.

## tpsetup

- **Main menu:** IBM Easy-Setup (IBM's graphical setup), Advanced Setup, System Information, save and restart,
  restart without saving, and continue booting. In the source (tpsetup 1.31, not in a release yet) this is a
  two-column menu with Advanced Setup split into groups: Date and Time, Power Management, Display, Ports and Devices,
  and Boot.
- **Advanced setup:** the settings IBM only exposed through `PS2.EXE`. On the 755C these are:
  - power profiles: CPU speed, disk, LCD-off and suspend timers, per power mode
  - standby, lid-close suspend, resume on ring, low-battery action and beep
  - speaker LED, volume and beep; audio and its IRQ
  - serial, UltraBay serial and parallel port (LPT1-3, bidirectional, EPP)
  - typematic rate, TrackPoint and vertical expansion

  The 755C keeps these in CMOS under two checksums (CRC-16/CCITT over 10h-31h, 8-bit sum over 40h-63h).
  tpsetup refuses to write when it can't verify them.
- **Color schemes:** switch with F2/F3; F10 saves and restarts.
- **Boot screen (ROM, 755C):** after IBM's POST, a system summary with the disk geometry and a countdown
  (5 s by default; `BOOT_DELAY=n tpsetup/build.sh` changes it). F1 opens setup, Enter boots at once.
- **POST errors (ROM, 755C):** go straight to IBM's Easy-Setup, which shows them.
- **Floppy build:** the same program boots from a diskette. It adds a debug log (`LOG.TXT`) and a BIOS dump
  to the floppy (`OLDBIOS.BIN`).

## Building

Needs gcc (with `-m16`), binutils, nasm, python3 and mtools.

```sh
mkdir ibm
python3 tools/fl1c.py unpack '$0015000.FL1' ibm      # 755C/Cs, from sytps143 -> ibm/0015000_e1.bin
python3 tools/fl1c.py unpack '$0014000.FL1' ibm      # 355/360, same diskette -> ibm/0014000_e1.bin
tpsetup/build.sh                                     # tpsetup/out/: tpsetup.img (floppy), setup_755c.bin
tools/make755c.sh '$0015000.FL1' sytps143.img 12/15/99 755cflash.img
tools/make360.sh  '$0014000.FL1' sytps143.img 01/01/97 360flash.img   # needs ibm/0014000_e1.bin
```

`make755c.sh` builds a 755C flash diskette. It replaces `$0015000.FL1` on IBM's own update diskette;
IBM's flasher, `UPDTFLSH.EXE`, does the flashing. Choose a date newer than the BIOS in the machine, or
the flasher warns about a "downlevel" BIOS. You can still go ahead after that warning.

## Tools

| file | what |
|---|---|
| `tools/lh5.py` | LHA -lh5- codec. The encoder uses optimal parsing and comes out about 6% smaller than IBM's |
| `tools/fl1c.py` | 755C/355/360 images: check, unpack, pack (replace Easy-Setup, move modules, set date, POST hooks, fix sums) |
| `tools/patch_fastsetup.py` | removes Easy-Setup's animation delays |
| `tools/make750.sh` | 750/750C/750P flash diskette: tpsetup in ROM, SMM module packed (`fl1c.py --smm`) |
| `tools/patch_nobattery.py` | lets IBM's 755C/355/360 flasher run without a charged battery pack |
| `tools/unexepack.py` | unpacks EXEPACK-compressed DOS programs such as IBM's flasher, to read them |
| `tpsetup/` | the setup program (C and assembly, 16-bit real mode) |
| `emu/` | QEMU harness: boot sectors that run Easy-Setup or tpsetup like the BIOS does, plus screenshot and trace scripts |
| `ps2map/` | a minimal DOS shell and RAM disk used to map PS2.EXE settings to CMOS bytes |

## Safety

Flashing a ThinkPad 755 BIOS is risky. IBM's flasher erases the whole chip and there's no boot block,
so a bad image means desoldering the chip or using an external programmer. Before flashing:
- Check the floppy build on the machine first.
- Keep a diskette with a known-good image, and dump your original BIOS before anything else.
- Only flash a machine that passes IBM's own POST, with a working power switch.
- With no battery installed, a power cut during the flash bricks the machine. Keep the AC adapter plugged in
  and don't touch it until the flasher says it's done.

## Disclaimer

The IBM ThinkPad BIOS, IBM Easy-Setup, the IBM flash utility (`UPDTFLSH.EXE`) and the IBM DOS boot files
in the diskette images are the property and copyright of IBM. They are included unchanged, except for the
modifications described in this repository (tpsetup, the POST hooks, the Easy-Setup delay patch, the BIOS
date and the flasher's battery check). IBM and ThinkPad are trademarks of IBM, and ThinkPad is now a trademark of Lenovo. This project
is not affiliated with, endorsed by or supported by IBM or Lenovo.

Everything here is provided as is, with no warranty of any kind. Flashing a BIOS can make a machine
unbootable, and flashing without a battery removes IBM's last protection against a power cut. You use these files at your own risk. **The author is not responsible if you brick your machine.**
Every 755C image in `releases/` was flashed and tested successfully on the author's own hardware before it was
published. The 355/360 tpsetup image was flashed and tested on a 360CSE; the 360 recovery disk is marked as testing. That doesn't guarantee it works on yours: check the SHA-256, keep a recovery disk, and only flash
a machine that passes IBM's POST.

## License

The source code written for this project (tpsetup, the tools, the test harness and the notes) is
GPL-2.0-only, see [LICENSE](LICENSE). The license covers only that code and the modified parts. It does not
cover IBM's BIOS or the other IBM files in the images.
