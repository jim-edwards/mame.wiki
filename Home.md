This fork of [MAME](https://github.com/mamedev/mame) works on emulating the **VM Labs NUON** accurately, starting with the **Samsung DVD-N501** player. The goal is MAME's usual one: document the hardware precisely and emulate it as it is, then send the work upstream.

![NUON address space on the DVD-N501](images/nuon-address-space.svg)

## Pages

- **[N501 Memory Map](N501-Memory-Map)**: the board, the NUON's address space, MPE local memory, the boot flash, the host CPU, and the gaps still to map.
- **[N501 Drive](N501-Drive)**: the disc drive: the host CPU's pins to the deck, the S5L1454's servo commands and data processor (its registers, buffer and transfers), the KS1462 RF amplifier, the MIC2 program's start-up, focus search, seeking and reading, the NUON's coded data interface, and booting a disc in MAME.
- **[Hardware Tests](Hardware-Tests)**: what a real N501 does, measured with the probe disc: pipeline latencies, the load/`mv_s` port conflict, local memory and faults, the data cache's tags and replacement, how pixel DMA lays out pixel maps, DMA costs, the BIOS in RAM.
- **[Emulation Status](Emulation-Status)**: what is not emulated yet, in the order we plan to work on it.
- **[Upstream Branches](Upstream-Branches)**: how the work is split into pull requests, and in what order.

## Where things stand

![The N501's start-up screen in MAME (n501u)](images/n501u-startup.png) ![VM Labs' Chomp sample, quickloaded](images/n501u-chomp.png) ![Tempest 3000, booted from its disc image](images/n501u-tempest-title.png)

| Area | State |
|---|---|
| NUON chip and MPE devices | 🟡 the MPEs execute instructions, with run control through `mpectl`, the Communication Bus between them, DMA, MPE 0's data and instruction caches, and interrupts |
| Boot | 🟡 both firmware sets (`n501`, BIOS 1.03.42, and `n501u`, BIOS 1.3.52 from the update disc) boot through the BIOS, the HAL and the presentation engine to the start-up screen. With a DVD image on `-cdrom`, `n501u` reads the disc through the drive and boots Tempest 3000 to its title and attract demo ([how](N501-Drive#reading-a-nuon-disc-in-mame)); the Interactive Sampler plays its NUON intro and menu through the player's MPEG decoder ([MPEG video](N501-Memory-Map#mpeg-video)). A NUON program (`.cof`) can also be quickloaded (`-quik`): nuon-probe runs its suite this way; with a gamepad on controller port 1 (`-ctrl1 gamepad`, the default), VM Labs' Chomp sample plays |
| N501 NUON memory map | 🟡 SDRAM and flash mapped; several areas still unknown |
| MPE instruction set | 🟢 every operation, pixel and bilinear form included, matches the player in the probe's tests, results, flags and instruction timing alike ([the MAME bench](Hardware-Tests#the-mame-bench)) |
| Communication Bus, DMA, video, audio | 🟡 the Communication Bus carries packets between MPEs and to the IO units (video output, DMA controller, system timers, controller interface); Main Bus, Other Bus and pixel DMA move data as on the player, with timing; the video output shows 16- and 32-bit main channels and 4-, 8-, 16- and 32-bit overlays with transparency and scaling, laid out as the DMA controller's channel type says ([video output](N501-Memory-Map#video-output-and-its-dma-channels)); the [audio output](N501-Memory-Map#audio-output) plays its main left and right channels by DMA, at the rate the PLL1700 is set to; the [MPEG units](N501-Memory-Map#mpeg-video) (VLD DMA, BDU, motion compensation and the MPEG display modes) decode the player's video |
| Host CPU (TMP91C219F) | 🟡 new TMP91C219 device runs the MIC2 program, with a 1 ms timer interrupt that keeps exact time; it takes the HAL's messages through Sally and answers them. With a model of the servo DSP, the tray, the sled, the spindle and the S5L1454's buffer, it closes the tray, homes the sled, trims its offsets, finds a DVD, focuses and spins it up, seeks, and sends sectors from a DVD image to the NUON ([the drive](N501-Drive)) |
| Front panel and remote | 🟡 the remote's keys reach the player through the front controller's messages, as the HAL decodes them ([the front controller](N501-Memory-Map#the-front-controller-and-the-remote)); the display and the front panel's buttons need the front controller's program, which is not dumped |
| Reference measurements | 🟢 thirteen probe runs on a real N501, four from disc and nine over the controller-port link, the latest with about 850 tests: see [Hardware Tests](Hardware-Tests) |
| Board wiring | 🟢 mapped from the service manual's schematics: both SDRAMs, the ROM bus, the "Sally" bridge at `90000000`, the I2C bus, the host CPU's devices. See [the board](N501-Memory-Map#the-board) |
| Other board chips | 🟡 the EEPROM on the NUON's serial peripheral bus, so the player reads its settings ([how](N501-Memory-Map#serial-peripheral-bus)); NTSC screen timing; stereo output; Sally carries messages between the NUON and the host CPU ([how](N501-Memory-Map#sally-nic7)); the servo DSP's commands and measurements are partly modelled ([the drive](N501-Drive)) |

Ground truth comes from a real DVD-N501 running test discs built with the NUON SDK ([nuon-probe](https://github.com/jim-edwards/nuon-probe)): their results become MAME's reference for timing and behaviour.
