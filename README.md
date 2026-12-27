# Rosetta ROM

A single 8KB ROM image that boots in place of the system ROM on 41 machines,
from a ZX81 to an Amiga. They span twelve CPU families: Z80, 8085, 6502, 6803,
6809, 68000, 8088, PDP-11, TMS9900, 1802, F8 and 2650.

Each computer and console draws a Christmas tree and most play *We Wish You a
Merry Christmas*, with the lights changing on the beat. A 1541 disk drive
flashes the tune on its drive light.

![The tree on every machine](gallery.png)

[piers.rocks/rosetta](https://piers.rocks/rosetta/) shows how each CPU reads the
shared bytes and which machines read each byte of the ROM.

## How it works

Eight of the CPU families start at the bottom of the ROM, so its first bytes
have to work for all of them:

```
C3 13 02 01 38 00 1B 08 23 01 C0 0F 00 90 06
```

- A Z80 or 8085 reads `C3 13 02` as a jump to `$0213`.
- A TMS9900 reads `02 01` as its start address. Bit 0 is ignored so it starts
  at `$0200`.
- A 68000 reads the second four bytes as its start address. A 68008 has 20
  address lines and a 68000 has 24, so the `38` is ignored.
- A PDP-11 reads a harmless `MOV` then a branch over the 68000's address to a
  second branch.
- An 1802 skips the `00`, which would halt it, and reaches a jump at `C0`.
- A 2650 reaches a branch at `1B 08`.
- An F8 runs every byte as something harmless until the branch at `90`.

The other families start from the top of the ROM. An 8088 starts 16 bytes from
the end. A 6502 reads its start address from `$FFFC` and a 6803 or 6809 reads
one from `$FFFE`.

The CoCo and Dragon have this ROM at `$A000` and the other 6803 and 6809
machines have it at `$E000`, but they all read the same start address. The
ROM's last 32 bytes also appear at `$FFE0` on all of them, so the code there
checks which machine it is on using instructions that are the same on both
CPUs.

Once running, the code for each CPU identifies the machine by testing for its
RAM and video chip.

[`src/header.s`](src/header.s) contains the overlapping bytes. They are
assembled once for each CPU, and assembly stops if the results differ.

## Machines

| Machine | CPU | ROMs |
| --- | --- | --- |
| Sinclair ZX81, Timex Sinclair 1000 | Z80 | One 8KB |
| ZX Spectrum | Z80 | 16KB, image repeated |
| ColecoVision | Z80 | One 8KB |
| Sega Master System | Z80 | One 8KB |
| Sord M5 | Z80 | One 8KB |
| Memotech MTX500, MTX512 | Z80 | One 8KB |
| VZ200 | Z80 | One 8KB |
| Mattel Aquarius | Z80 | One 8KB |
| TRS-80 Model I | Z80 | Two 4KB |
| TRS-80 Model III | Z80 | One 8KB |
| DEC VT102 | 8085 | One 8KB |
| Commodore 64 | 6510 | One 8KB |
| VIC-20 | 6502 | One 8KB |
| Commodore 1541 | 6502 | One 8KB |
| Commodore Plus/4, 16 | 7501 | 16KB, image repeated |
| Atari 800 | 6502 | Two 4KB |
| Atari 800XL | 6502C | 16KB, image repeated |
| Apple II Plus | 6502 | Four 2KB |
| Apple IIe | 6502 | One 8KB |
| BBC Micro | 6502 | 16KB, image repeated |
| BBC Master | 65C12 | 128KB, image repeated |
| Tandy MC-10, Matra Alice | 6803 | One 8KB |
| TRS-80 Color Computer | 6809E | One 8KB |
| Dragon 32 | 6809E | One 8KB |
| Thomson MO5 | 6809E | 16KB, image repeated |
| Vectrex | 6809 | One 8KB |
| Sinclair QL | 68008 | 48KB, image repeated |
| Amiga 500, 2000 | 68000 | 256KB, image repeated |
| Amiga 600 | 68000 | 512KB, image repeated |
| IBM PC | 8088 | One 8KB |
| IBM PC XT | 8088 | 32KB, image repeated |
| Elektronika BK-0010 | K1801VM1 | One 8KB |
| TI-99/4A | TMS9900 | Two 4KB, even and odd bytes |
| COMX-35 | CDP1802 | 16KB, image repeated |
| Fairchild Channel F | F8 | First 2KB only |
| Central Data 2650 | 2650 | First 1KB only |

## Building

[`rosetta_xmas.bin`](rosetta_xmas.bin) is the built image. Building it from source
requires Python 3:

```
make
```

- `build/rosetta_xmas.bin` is the image. `make image` copies it to `rosetta_xmas.bin`.
- `build/rosetta_xmas_amiga_512k.bin` is the [Amiga version](#amiga).

`python3 build.py -v` also lists the free bytes.

[`asm/`](asm/) is an assembler written for this image. It has an encoder for
each CPU family except the 8085, which uses the Z80's, and all the source
shares one symbol table.

## Testing

Requires MAME.

```
make test
```

- `rosetta_xmas.bin` is compared with the image built from source.
- `test/run.py` boots every machine, and checks that the lights change and the
  machine doesn't restart.
- `test/tune.py` records every machine with sound and compares the notes with
  the tune.
- `test/drive.py` compares the 1541's drive light with the tune.

MAME runs headless. The machines' other ROMs are replaced by blank files, and
character ROMs by the image's own font. Two chips have to work for their
machine to run, and the tests fail without a dump of each:

- the C64's PLA, `906114-01.u17`
- the Amiga 600's keyboard controller, `6570-036`

Set `ROSETTA_DUMPS` to the directories containing them, separated by colons.

`make page` rebuilds `gallery.png` and the page at piers.rocks/rosetta.

## Programming a One ROM

For a C64's kernal socket:

```
onerom program --slot file=rosetta_xmas.bin,type=2364,cs1=active-low
```

For a shortboard C64's combined BASIC and kernal socket, repeating the image to
fill 16KB:

```
onerom program --slot file=rosetta_xmas.bin,type=23128,cs1=active-low,cs2=active-low,cs3=active-high,size-handling=duplicate
```

Other machines use the ROM type and chip selects of the ROM being replaced.

### Amiga

For a 512KB Kickstart socket on a 16-bit Amiga, after running `make`:

```
onerom program --slot file=build/rosetta_xmas_amiga_512k.bin,type=27c400,transform=swap_bytes
```

The file is the image repeated 64 times, with the start address in the first
copy changed. An Amiga maps the ROM at address 0 only after a reset, and the
image's own start address is in that mapping. A bootloader switches the mapping
off before it jumps to an image, so the first copy starts from the ROM's
permanent address.

The file isn't byte-swapped. `transform=swap_bytes` does that.

## Limitations

- The C64 and Amiga 600 have been tested on real hardware. The other machines
  have only been tested in emulators.
- The ZX81, Timex Sinclair 1000, VT102, QL, Channel F and Central Data 2650
  don't play the tune.
- The Plus/4 and 16 display is set up for PAL.
- A COMX-35 with an expansion box doesn't boot. The box maps its own ROM over
  part of the image.
- MAME 0.289 displays the VT102 in reverse video and plays the Plus/4 and 16
  two octaves low. VICE plays the Plus/4 at the right pitch.

## Licence

MIT. See [`LICENSE`](LICENSE).
