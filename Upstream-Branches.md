How the NUON work in this fork is split so it can go to [mamedev/mame](https://github.com/mamedev/mame) as pull requests.

## Rules

- **`master`** follows `mamedev/mame` `master`. Nothing else is committed to it.
- **`nuon/NN-topic`** branches form a stack. Each holds one reviewable change and starts from the branch before it. They go upstream in number order: each pull request is opened after the one before it is merged, and the next branch is rebased onto the new upstream `master` first.
- **`nuon-dev`** is the working branch: the whole stack, plus work not yet split into a `nuon/` branch. New work starts here and is moved into `nuon/` branches before it goes upstream.
- Changes that don't depend on the stack (a new ROM set, a fix elsewhere in MAME) get their own branch from `master`, outside the numbering.

Before a pull request, check it against MAME's [contributing guidelines](https://docs.mamedev.org/contributing/index.html) and [C++ guidelines](https://docs.mamedev.org/contributing/cxx.html): descriptive commit messages, a full build that completes (and a `DEBUG=1` build), `VERBOSE` set to 0, no commented-out code, files cleaned with `srcclean`, and new files headed with `// license:BSD-3-Clause` and `// copyright-holders:`.

## The stack

```mermaid
gitGraph
    commit id: "upstream master"
    branch "nuon/01-aries2-device"
    commit id: "cpu/nuon: Aries 2 + MPEs"
    branch "nuon/02-n501-nuon-maps"
    commit id: "dvd-n5xx: NUON memory map"
    branch "nuon/03-n501-board"
    commit id: "dvd-n5xx: EEPROM, screen, stereo"
    branch "nuon/04-n501-host-cpu"
    commit id: "tlcs900: TMP91C219"
    commit id: "dvd-n5xx: TMP91C219 host CPU"
    branch "nuon/05-n501-schematic"
    commit id: "dvd-n5xx: maps from the schematics"
    branch nuon-dev
    commit id: "work in progress" type: HIGHLIGHT
```

| Order | Branch | Change | State |
|---|---|---|---|
| 1 | [`nuon/01-aries2-device`](https://github.com/jim-edwards/mame/tree/nuon/01-aries2-device) | `cpu/nuon`: an Aries 2 chip device (Main Bus and Other Bus spaces, the MPE windows) and four MPE devices with their local memory and registers. Builds the NUON core, which was disassembler-only. No instructions execute yet. | builds for the N501 and passes validation; full build still to do |
| 2 | [`nuon/02-n501-nuon-maps`](https://github.com/jim-edwards/mame/tree/nuon/02-n501-nuon-maps) | `samsung/dvd-n5xx.cpp`: the NUON hooked up with its SDRAM and boot flash; the memory map and the open questions in the driver header. | builds for the N501 and passes validation; full build still to do |
| 3 | [`nuon/03-n501-board`](https://github.com/jim-edwards/mame/tree/nuon/03-n501-board) | `samsung/dvd-n5xx.cpp`: the KS24C021 as an I2C 24C02 with the dumped contents (not connected yet), CCIR 601 NTSC screen timing, stereo speakers, and a list of how each chip on the board is emulated. | builds for the N501 and passes validation; full build still to do |
| 4 | [`nuon/04-n501-host-cpu`](https://github.com/jim-edwards/mame/tree/nuon/04-n501-host-cpu) | `cpu/tlcs900`: a TMP91C219 device, then `samsung/dvd-n5xx.cpp` using it for the host CPU, so the MIC2 program runs. | MIC2 runs and keeps time; full and `DEBUG=1` builds still to do |
| 5 | [`nuon/05-n501-schematic`](https://github.com/jim-edwards/mame/tree/nuon/05-n501-schematic) | `samsung/dvd-n5xx.cpp`: the memory maps and board wiring from the service manual's schematics, with logged stubs for Sally and the servo DSP. | builds for the N501 and passes validation; full build still to do |

### Outside the stack

| Branch | Change | Goes upstream |
|---|---|---|
| [`tlcs900/tmp91c219`](https://github.com/jim-edwards/mame/tree/tlcs900/tmp91c219) | `cpu/tlcs900`: the TMP91C219 device alone, from `master`. | Before `nuon/04`, which then only needs its driver commit. |

Commits marked `fixup!` are squashed into the commit they name (`git rebase -i --autosquash`) before a branch goes upstream. `nuon-dev` holds three for `nuon/01` beyond the stack: MPE 0's data ROM and instruction ROM (the boot loader) as dumped from the player, with the mirrors seen there, and MPE 0 starting in its instruction ROM as `configa` says.

### Next: MPE instruction execution

The next change makes the MPEs run code. It is written on `nuon-dev` and will go up as `nuon/06-mpe-core`, in two phases. The first is on `nuon-dev` (from `cpu/nuon: Fetch and decode instructions`, through pixel and bilinear operations), and the second has started there with the Communication Bus; every instruction test matches the player, timing included.

1. **What each instruction does.** Decoding every packet, the register writes that land a packet late (loads and `mul`), the port conflict that halts an MPE, then the ALU, loads and stores (with the faults past the end of local memory), branches and loop counters with their two delay slots, and the multiply unit. Run control comes first: starting and halting an MPE through `mpectl`.
2. **How long it takes.** Cycle timing, the caches, DMA and interrupts.

Each step is checked against the player. [nuon-probe](https://github.com/jim-edwards/nuon-probe) gets a bench that takes each test out of the probe program, runs it on an MPE in MAME through the Lua console, and compares every value with what the N501 returned (see [Hardware Tests](Hardware-Tests)). A step is done when its tests match.

After that, each its own branch: the Communication Bus, DMA, the video output unit, then the boot path.

## Building just the N501

```sh
make SUBTARGET=n501 SOURCES=src/mame/samsung/dvd-n5xx.cpp -j8
./n501 -validate n501
```
