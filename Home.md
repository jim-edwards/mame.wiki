This fork of [MAME](https://github.com/mamedev/mame) works on emulating the **VM Labs NUON** accurately, starting with the **Samsung DVD-N501** player. The goal is MAME's usual one: document the hardware precisely and emulate it as it is, then send the work upstream.

![NUON address space on the DVD-N501](images/nuon-address-space.svg)

## Pages

- **[N501 Memory Map](N501-Memory-Map)**: the board, the NUON's address space, MPE local memory, the boot flash, the host CPU, and the gaps still to map.
- **[Upstream Branches](Upstream-Branches)**: how the work is split into pull requests, and in what order.

## Where things stand

| Area | State |
|---|---|
| NUON chip and MPE devices | 🟡 skeleton: memory maps and registers, no instruction execution |
| N501 NUON memory map | 🟡 SDRAM and flash mapped; several areas still unknown |
| MPE instruction set | ⚪ disassembler only (Olivier Galibert's `nuondasm.cpp`) |
| Communication Bus, DMA, video, audio | ⚪ not started |
| Host CPU (TMP91C219F) | 🟡 new TMP91C219 device runs the MIC2 program, with a 1 ms timer interrupt that keeps exact time; the device it talks to at `500000` is not mapped yet |
| Other board chips | 🟡 EEPROM loaded but not connected; NTSC screen timing; stereo output. See [the board](N501-Memory-Map#chips-in-mame) |

Ground truth comes from a real DVD-N501 running test discs built with the NUON SDK ([nuon-probe](https://github.com/jim-edwards/nuon-probe)): their results become MAME's reference for timing and behaviour.
