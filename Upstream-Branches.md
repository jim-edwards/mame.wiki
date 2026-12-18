How the NUON work in this fork is split so it can go to [mamedev/mame](https://github.com/mamedev/mame) as pull requests.

## Rules

- **`master`** follows `mamedev/mame` `master`. Nothing else is committed to it.
- **`nuon/NN-topic`** branches form a stack. Each holds one reviewable change and starts from the branch before it. They go upstream in number order: each pull request is opened after the one before it is merged, and the next branch is rebased onto the new upstream `master` first.
- **`nuon-dev`** is the working branch: the whole stack, plus work not yet split into a `nuon/` branch. New work starts here and is moved into `nuon/` branches before it goes upstream.
- Changes that don't depend on the stack (a new ROM set, a fix elsewhere in MAME) get their own branch from `master`, outside the numbering.

Before a pull request, check it against MAME's [contributing guidelines](https://docs.mamedev.org/contributing/index.html) and [C++ guidelines](https://docs.mamedev.org/contributing/cxx.html): descriptive commit messages, a full build that completes (and a `DEBUG=1` build), `VERBOSE` set to 0, no commented-out code, files cleaned with `srcclean`, and new files headed with `// license:BSD-3-Clause` and `// copyright-holders:`.

## The stack

Rebuilt on 18 December 2026 from `nuon-dev`: one linear series on `master`, the `fixup!` commits folded into the commits they fix. Each branch ends where the one before left off, so a branch's pull request shows only its own commits once the branches before it are merged. Every branch builds and validates on its own.

| Order | Branch | Commits | Change |
|---|---|---|---|
| 1 | [`tlcs900/tmp91c219`](https://github.com/jim-edwards/mame/tree/tlcs900/tmp91c219) | 3 | `cpu/tlcs900`: the TMP91C219 device, its serial channel 0 in I/O interface mode. Needs nothing else; can go up at any time. |
| 2 | [`imagedev/dvd-sector-count`](https://github.com/jim-edwards/mame/tree/imagedev/dvd-sector-count) | 1 | `imagedev/cdromimg`: a DVD image's sector count, for drives that need its size. Also independent of the rest. |
| 3 | [`nuon/01-aries2-device`](https://github.com/jim-edwards/mame/tree/nuon/01-aries2-device) | 1 | `cpu/nuon`: the Aries 2 chip device (Main Bus and Other Bus) and four MPE devices with their local memory, registers, data ROM and boot loader. |
| 4 | [`nuon/02-n501-nuon-maps`](https://github.com/jim-edwards/mame/tree/nuon/02-n501-nuon-maps) | 1 | `samsung/dvd-n5xx.cpp`: the NUON hooked up with its SDRAM and boot flash. |
| 5 | [`nuon/03-n501-board`](https://github.com/jim-edwards/mame/tree/nuon/03-n501-board) | 1 | The serial EEPROM, NTSC screen timing, stereo output. |
| 6 | [`nuon/04-n501-host-cpu`](https://github.com/jim-edwards/mame/tree/nuon/04-n501-host-cpu) | 1 | The TMP91C219 as the host CPU, running the MIC2 program. |
| 7 | [`nuon/05-n501-schematic`](https://github.com/jim-edwards/mame/tree/nuon/05-n501-schematic) | 1 | The memory maps and board wiring from the service manual's schematics. |
| 8 | [`nuon/06-mpe-execution`](https://github.com/jim-edwards/mame/tree/nuon/06-mpe-execution) | 7 | The MPEs execute: decode, run control, ALU, MEM, ECU and RCU with delay slots, MUL, pixel loads and stores, bilinear addressing. |
| 9 | [`nuon/07-comm-bus-dma`](https://github.com/jim-edwards/mame/tree/nuon/07-comm-bus-dma) | 3 | The Communication Bus (video counters, timers), linear DMA, pixel DMA with the N501's tiles. |
| 10 | [`nuon/08-caches-interrupts`](https://github.com/jim-edwards/mame/tree/nuon/08-caches-interrupts) | 7 | The data and instruction caches and their timing, interrupts, the MPEs in step, Communication Bus and DMA timing. |
| 11 | [`nuon/09-n501-bios`](https://github.com/jim-edwards/mame/tree/nuon/09-n501-bios) | 8 | What the N501's BIOS needs: IO units, system timers, DMA controller and video registers, fixes, and the `n501u` set (BIOS 1.3.52). |
| 12 | [`nuon/10-video-quickload`](https://github.com/jim-edwards/mame/tree/nuon/10-video-quickload) | 5 | The main channel and the overlay on screen, more pixel DMA, quickload of NUON programs. |
| 13 | [`nuon/11-controllers`](https://github.com/jim-edwards/mame/tree/nuon/11-controllers) | 3 | The controller interface, the `bus/nuon_ctrl` port and a Polyface gamepad. |
| 14 | [`nuon/12-drive`](https://github.com/jim-edwards/mame/tree/nuon/12-drive) | 11 | Sally, the S5L1454 servo and buffer, the coded data interface, batched DMA, the serial peripheral bus and the EEPROM on it: discs boot. |
| 15 | [`nuon/13-video-audio`](https://github.com/jim-edwards/mame/tree/nuon/13-video-audio) | 3 | The video channel's pixel format, audio output, the PLL1700. |
| 16 | [`nuon/14-mpeg-remote`](https://github.com/jim-edwards/mame/tree/nuon/14-mpeg-remote) | 4 | The video input fix, MPEG video, the remote, review fixes. |
| 17 | [`nuon/15-decode-cache`](https://github.com/jim-edwards/mame/tree/nuon/15-decode-cache) | 2 | Decoded instructions kept until their memory is written, and quicker cache tag lookups. |

`nuon-dev` is the working branch: `nuon/15-decode-cache` plus whatever is newer. New work starts there and is split into new `nuon/` branches before it goes upstream.

MAME's rules for AI assistance apply to every pull request: its description must say AI was used, with the model and version, and must be written in the contributor's own words, as must replies to review.

## Building just the N501

```sh
make SUBTARGET=n501 SOURCES=src/mame/samsung/dvd-n5xx.cpp -j8
./n501 -validate n501
```
