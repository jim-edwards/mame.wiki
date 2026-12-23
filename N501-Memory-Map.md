The Samsung DVD-N501's memory map: what is known, what is inferred, and what is still to be mapped.

The NUON chip's own map comes from VM Labs' *NUON architecture manual* (revision 26), the board from the N501 service manual's schematics and Guru's notes in [`src/mame/samsung/dvd-n5xx.cpp`](https://github.com/jim-edwards/mame/blob/nuon-dev/src/mame/samsung/dvd-n5xx.cpp), and the firmware layout from the official firmware update disc. The MAME driver's header carries the same map in text form.

| | Meaning |
|---|---|
| 🟢 **Known** | Documented by VM Labs, drawn in the service manual's schematics, or read from the firmware or a dump |
| 🟡 **Inferred** | Follows from how the firmware uses it; not yet confirmed on hardware |
| 🔴 **Unknown** | Still to be mapped (see [Gaps to map next](#gaps-to-map-next)) |
| ⚪ **Not emulated** | Known part, no MAME model yet (chip table only) |

## The board

![DVD-N501 main board block diagram](images/n501-board.svg)

Three processors share the work:

- **NUON** (NIC1, Aries 2.1): runs the BIOS, Samsung's player application, the MPEG/AC-3 decoder (VM Labs' Presentation Engine), the menus and NUON games. It drives video, audio and the controller ports, and takes the disc's data straight from the DSP.
- **TMP91C219F** (MIC1): a TLCS-900 microcontroller with its own 256 KB flash. It runs the drive through the S5L1454 servo DSP (SIC1) and the KS1462 RF amplifier (RIC1).
- **uPD780232** (FIC1, on the jack board): the front panel. It drives the VFD, reads the keys and the IR remote, sets up the audio DAC, and holds the reset line (MRST) for the whole board.

They talk through **NIC7**, a KS999F that the schematics call "Sally". It sits on the NUON's System Bus at `90000000` and turns register accesses into two clocked serial links, one to each microcontroller, each with a send and a receive request line. How the HAL and the host CPU use it is [below](#sally-nic7); the front controller's side is not known.

### How the NUON is wired

| NUON pins | Goes to |
|---|---|
| SDRAM interface (`X_SD_*`) | NIC12, 8 MB, 16-bit: the Main Bus |
| System Bus (`SYS_D0-15`, `SYS_A2-17`, `SYSRAS`, `SYSCAS`) | NIC2, 8 MB, 16-bit |
| System Bus chip select 0, `SYS_D16-23`, `SYS_A2-A6`, `SYS_A23` | NIC7 "Sally" |
| System Bus chip select 1 | a test point: nothing at `A0000000` |
| ROM bus (`ROM_D0-7`, `ROM_LAT_0-2`, `ROM_CS/OE/WE`) | three 74VHC574 latches (NIC8-10) for A0-A20, and the NIC11 flash |
| GPIO 2 and 3 (I2C) | KS24C021 EEPROM (address `A0`) and SAA7128H video encoder |
| GPIO 0 and 1 | Sally's `GP_IO0` and `GP_IO1` |
| GPIO 12, 13, 14 | the PLL1700's MD, MC and ML (found from the HAL's writes, not the schematic) |
| Coded data interface (`CVDATA0-7`, `CVCLK`, `CVREQ`, `CVENAB`) | the DSP's data port (`SDT0-7`, `STROBE`, `DATREQ`, `DATACK`) |
| Video out (`VDATA0-7`) | SAA7128H |
| Audio out (`SDAT0-2`, `SBCLK`, `SWCLK`, `SPDIF`) | AK4382A and the digital outputs, through the jack board |
| Controller ports (`CP_CLK`, `CP_DOUT1/2`, `CP_DIN1/2`) | a 74HC244 (JIC2), enabled by `CP_ENA_B`, to CN9 |

### Chips in MAME

| Chip | Job | In MAME | |
|---|---|---|---|
| NUON Aries 2.1 (NIC1) | everything | `NUON_ARIES2`: memory maps and registers, no instructions yet | 🟡 |
| KS24C021 (NIC5) | player settings | `I2C_24C02` with the dumped contents, on the NUON's [serial peripheral bus](#serial-peripheral-bus): the player reads its settings from it | 🟢 |
| SAA7128H (VIC1) | CCIR 656 to analogue video, set up over I2C | not emulated. The screen uses CCIR 601 NTSC timing: 13.5 MHz, 858 × 525, 720 × 480 visible | 🟡 |
| AK4382A (AIC1) | stereo I2S DAC, set up by FIC1 | passes the NUON's left and right channels to the speakers | 🟡 |
| PLL1700E (NIC13) | audio clocks from the NUON's 27 MHz | its mode register, set over GPIO 12-14: the sample rate ([below](#audio-output)) | 🟢 |
| MM1540A | analogue video driver | nothing to emulate | – |
| TMP91C219F (MIC1) | host CPU | `TMP91C219`, written for this from Toshiba's data sheet: ports, interrupts, micro DMA, timers, serial channel, A/D converter, watchdog. Runs the MIC2 program | 🟢 |
| uPD78F0233 (FIC1) | front panel, remote, VFD, reset | a uPD78053 stands in; its flash is not dumped. The schematic names the part uPD780232 | 🔴 |
| KS999F (NIC7) "Sally" | NUON to microcontroller bridge | in the driver: carries messages to the host CPU and its answers back; messages to the front controller complete without going anywhere | 🟡 |
| S5L1454 (SIC1) | servo DSP, disc data | in the driver: the servo's command memory and a model of what it measures, enough for the MIC2 program's start-up and calibration ([the drive](N501-Drive#s5l1454-servo-dsp-sic1)); the data processor's registers and buffer, filled from a DVD image ([the data processor](N501-Drive#the-data-processor)), sending sectors to the NUON's coded data interface | 🟡 |
| KS1462 (RIC1) | RF amplifier | its serial registers are kept for the servo model ([the drive](N501-Drive#ks1462-rf-amplifier-ric1)) | 🟡 |

## NUON address space

![NUON address space on the DVD-N501](images/nuon-address-space.svg)

An MPE can only execute from its own local memory. Everything else is reached by DMA, over one of two buses:

| Address | Size | Bus | Architecture | On the N501 | |
|---|---|---|---|---|---|
| `20000000`-`2FFFFFFF` | 32 × 8 MB | both | MPE local memory | MPEs 0-3 at `20000000`, `20800000`, `21000000`, `21800000` | 🟢 |
| `40000000`-`7FFFFFFF` | 1 GB | Main | Main Bus DRAM (media) | NIC12 SDRAM, 8 MB, 16-bit, at `40000000`-`407FFFFF` | 🟢 |
| `80000000`-`8FFFFFFF` | 256 MB | Other | System Bus DRAM | NIC2 SDRAM, 8 MB, 16-bit, at `80000000`-`807FFFFF` | 🟢 |
| `90000000`-`9FFFFFFF` | 256 MB | Other | System ROM / SRAM 0 | NIC7 "Sally" on chip select 0 (`90000000`-`90FFFFFF`): registers on A2-A6 and A23, data on D16-23 | 🟢 |
| `A0000000`-`AFFFFFFF` | 256 MB | Other | System ROM / SRAM 1 | nothing: chip select 1 only reaches a test point | 🟢 |
| `F0000000`-`F0FFFFFF` | 16 MB | Other | ROM bus | NIC11 flash, 2 MB at `F0000000`-`F01FFFFF`, repeating every 2 MB | 🟢 |
| `FFF00000`-`FFFFFFFF` | 1 MB | Other | Other Bus IO | contents undocumented | 🔴 |

Everything else is reserved. Whether the space above each SDRAM's 8 MB mirrors it is still to be tested on the player.

### Units on the Communication Bus

The MPEs program the rest of the chip with 128-bit packets on the Communication Bus, not with memory-mapped registers. The ids:

| Id | Unit | Id | Unit |
|---|---|---|---|
| 0-63 | MPEs (logical ids; MPE *n* is *n* at power on) | 70 (`$46`) | ROM bus interface |
| 65 (`$41`) | Video output (VDG) | 71 (`$47`) | DMA controller |
| 66 (`$42`) | Video input (answers nothing; see below) | 72 (`$48`) | External host |
| 67 (`$43`) | Audio interface | 73 (`$49`) | BDU (MPEG bitstream decoder) |
| 68 (`$44`) | Debug controller (watchdog, debug DMA) | 74 (`$4A`) | Coded data interface (disc data) |
| 69 (`$45`) | Miscellaneous IO (timers, controller ports, system bus setup) | 75 (`$4B`) | Serial peripheral bus |

When it starts, the NUON kernel sends unit 66 a packet of zeros, waits a few ticks and reads its receive buffer to empty it. Then it sends a request to the DMA controller and waits for the answer. If unit 66 answered like the others, its answer would arrive after the buffer was emptied, and the DMA controller's answer could never get in: MAME did this, and the Interactive Sampler stopped on the NUON logo once its program had loaded. So unit 66 takes packets and answers nothing; nothing on the N501 uses video input.

### Serial peripheral bus

Unit 75 (`$4B`) is an I2C master and slave on GPIO 2 (SCL) and 3 (SDA). On the N501 the master talks to the KS24C021 EEPROM (address `A0`) and the SAA7128H video encoder. VM Labs' architecture manual documents it. A packet's info byte picks the register, plus `$80` to read it; the HAL sends `00` (a command), `80` (read the command back) and `81` (read the status), and stores whatever unit 75 answers.

| Register | Name | What it holds | |
|---|---|---|---|
| `00` | master command | up to eight byte transfers, 16 bits each, the first in the top half of the packet's first long: a type in bits 8-10 and the byte in bits 0-7. Types: `0` end, `1` send, `2` receive, `3` start then send, `4` send then stop, `5` receive then stop, `6` repeated start then send (Aries 3 only). Read back, it holds the bytes received | 🟢 |
| `01` | master status (in the last long) | bit 31 abort, 30 400 kbit/s instead of 100, 29 no arbitration, 28 a command arrived while one was running, 27 a byte was not acknowledged (the master sends a stop and gives up), 26 arbitration lost; bits 0-3 count down the bytes left | 🟢 |
| `10`, `11` | slave transmit and receive data | four bytes each | ⚪ |
| `12` | slave status | bits 24-30 its address (`42` by default), 23 receive full, 22 hold the clock between longs, 21 the slave alone on GPIO 2-3 and the master on GPIO 10-11 | ⚪ |
| `20` | hysteresis | bits 20-31: how many 54 MHz ticks an input must hold still | – |

When a command is done the master raises intsrc bit 20 on the MPEs. In MAME the master drives the lines at once and reports the command done, and interrupts, after the time its bits take at 100 or 400 kbit/s. The slave is not emulated.

The HAL's driver for it registers as `i2c ` (`807644E0`); it reads the EEPROM at start-up. The player's settings sit at `800E3FDC` in the player program, as 24 halfwords: the menu language (`en`), the country (`US`), and the region code among them. The HAL keeps EEPROM bytes `10`-`9B` in RAM twice, at `8077AA74` and `8077AB10` (the update disc's HAL). The EEPROM holds the owner's settings, so a player's copy differs from the dump in MAME's sets: one N501 read over the debug link has a different word at `10` (`400F`, `B757` in the dump), parental level `FFFF` and a different value list from `4C` on.

### Video output and its DMA channels

The video output unit (`$41`) composes the picture: a border color, the main channel over it, then a DVD sub-picture, then the overlay. The DMA controller (`$47`) fetches each channel's pixels from Main Bus SDRAM. The two are set up separately, and the picture needs both.

**The video output's own registers** are written whole (mode 1, by address) or in 24-bit parts, four to a packet (mode 2, by a number in bits 24-29 of each long). Mode 2 splits two registers in two: vidCtrl and pixHscale.

| Register | Name | What MAME uses | |
|---|---|---|---|
| `000` | vidCtrl | main channel mode (bits 0-4) and on (7); overlay on (15) and mode (16-20); sub-picture on (24); the high bits of a 4-bit color (25-28). Modes: `0` 4-bit and `9` 8-bit through the color table (overlay only), `1` 16-bit, `2` 32-bit, `3` 32-bit with Z, `4`-`8` one map of a triple or double buffer map. MAME takes the pixels' layout from the DMA channel's pixel type in every mode, which picks the map too (the BIOS shows the buffer types in mode 1); whether modes 4-8 choose the map themselves is not checked | 🟢 |
| `014` | pixHscale | the main channel's horizontal step, map pixels to a screen pixel, 3.11 (bits 16-29), and where the first pixel starts (0-12) | 🟢 |
| `080` | border color | Y, Cr, Cb | 🟢 |
| `084`-`090` | pixel and line counters, line length and frame length | the BIOS sets 3432 ticks of 54 MHz a line and 525 lines (NTSC); software reads the counters to keep time | 🟢 |
| `094`-`0B8` | the windows | first and end tick of a line, first and last line of a field, for each channel | 🟢 |
| `128`, `12C` | vidHint, vidVint | where the beam interrupt comes (intsrc bit 31) | 🟢 |
| `150` | overlay control | pixel doubling (bit 8); a 16-bit overlay's transparency (0-7) | 🟢 |
| `200` on | color table | 256 colors, one a register: Y, Cr, Cb, transparency | 🟢 |
| `300`-`348` | the sub-picture unit | see [below](#dvd-sub-pictures) | 🟢 |

**The DMA controller** takes four commands to a packet, one per long. With bit 31 clear, a long writes a register: with bit 30 set, one of the controller's own (number in bits 24-29); with it clear, one of a channel's (channel in bits 28-29, register in 24-27, data in 0-23). Channel 0 feeds the main channel and channel 1 the overlay. The BIOS rewrites them every field from its video interrupt. Longs with bits 27-30 set are commands for the motion compensation unit (see [MPEG video](#mpeg-video)). Any other long with bit 31 set asks for an answer: the NUON kernel sends `E0000000`, which MAME takes to read the controller's register `20` and answers with its value; what the kernel does with it is not known.

| Channel register | What it holds | |
|---|---|---|
| `0` | the map's base, in 128-byte units | 🟢 |
| `8` | bits 0-9: the map's width in tiles, or in clusters with the cluster bit; bits 13-15: the vertical filter (`0` none, `2` the 2-tap filter, `7` the 4-tap filter; [below](#vertical-filters)); bits 16-19 `F` (`7` for the BIOS's MPEG frames) | 🟢 |
| `9` | bits 7-10: the pixel type, numbered as in an MPE's pixel DMA (`1` 4-bit, `2` 16-bit, `3` 8-bit, `4` 32-bit, `5` and `6` with Z, `8` 16-bit, `9`-`11` maps C, B and A of a triple buffer map, `13` and `14` maps B and A of a double buffer map; see [Hardware Tests](Hardware-Tests#pixel-dma-lays-pixel-maps-out-in-tiles-)); bit 14: the map is in clusters; bits 20-21: map lines to a field line (2 for a map of whole frames, 1 for a map of one field) | 🟢 |
| `A` | where the fetch is: bits 12-23 the map line, bits 0-11 the lines to fetch (`F0`, 240). The BIOS sets the line to 1 on the second field of a frame map, 0 otherwise; the player's presentation engine, showing the DVD-Video test disc's pictures (below), writes it in every line with the frame line the next line shows (both fields' lines in turn), so a field of 240 lines shows all 480 of the frame | 🟡 |
| `B` | pixels to fetch for a line; for the sub-picture channels, bits 14-17 move the start on in 16-byte units | 🟡 |
| `C` | the fraction of a line the fetch starts at, 1.14: the BIOS sets `0` for a field map's first field and `2000` (1/2) for its second, and `2000` for both fields of a frame map; with vertical scaling it centres the picture (Merlin Racing's race `2011`, Space Invaders XL `22BD`). Bit 14 is set for MPEG frames (`4000`, `5000`), and is not taken to move the fetch | 🟡 |
| `D` | the vertical step, 1.14 | 🟢 |

The pixel type in register 9 decides how the map is laid out, not the video output's mode. The BIOS's own NUON logo, shown before a game starts, is a 16-bit map shown in mode 2. MAME first read it as a 32-bit map from the mode, so it came out twice, side by side, in the wrong colors. With the type taken from register 9 it is right:

| Before | After |
|---|---|
| ![The NUON logo read as a 32-bit map](images/n501u-nuon-logo-before.png) | ![The NUON logo in MAME](images/n501u-nuon-logo.png) |

How the BIOS's `_VidSetup` sets the main channel for each kind of map, from a test program run in MAME (map at `40100000`):

| dmaflags | Map | Register 8 | Register 9 | Mode |
|---|---|---|---|---|
| `002CC020` | 16-bit, 352 × 240 | `F002C` | `129907` | 1 |
| `002CC820` | 16-bit clusters, 352 × 240 | `F0016` | `12D907` | 1 |
| `002CC040` | 32-bit, 352 × 240 | `F0058` | `129A07` | 2 |
| `002CC840` | 32-bit clusters, 352 × 240 | `F002C` | `12DA07` | 2 |
| `005AC020` | 16-bit, 720 × 480 | `F005A` | `229907` | 1 |
| `005AC840` | 32-bit clusters, 720 × 480 | `F005A` | `22DA07` | 2 |
| `002CC050` | 16-bit with Z | `F002C` | `129A87` | 1 |
| `002CC060` | 32-bit with Z | `F0058` | `129B07` | 2 |
| `002CC080` | type 8 | `F002C` | `129C07` | 1 |

Bits 14 and 15 of dmaflags make no difference. The logo itself (`16C907`, mode 2) and the player's start-up screen (`20EA07`) are set by other code, which also sets bits 13 and 17-18 of register 9; what those do is not known.


#### Vertical filters

Each line of a field, the vertical step (register `D`) is added to the fetch's position, which starts the field at the line in register `A` and the fraction in register `C`; each whole line the sum passes moves the fetch on register 9's bits 20-21 map lines. The filter in register 8 mixes the line with the map lines next to it. `_VidConfig`'s `vfilter` sets:

| vfilter | Register 8 bits 13-15 | Register 9 |
|---|---|---|
| `VID_VFILTER_NONE` | `0` | bits 11-12 set |
| `VID_VFILTER_2TAP` | `2` | bit 11 set |
| `VID_VFILTER_4TAP` | `7` | bit 16 set |

(32-bit cluster maps; what the register 9 bits do is not known.) The BIOS's start-up screens and NUON logo use the 2-tap filter, and so do pictures in Ballistic, Freefall, the Sampler, Merlin Racing (its race too, with vertical scaling) and Iron Soldier 3's movies (MPEG frames, where only Y is filtered, as the manual's list of chip bugs says). Tempest and Space Invaders XL use none, and no disc tried uses the 4-tap filter.

What an N501 shows was captured from a test program (a frame map of single white lines on black: every 16th line of the first field on the left half, of the second field on the right half). The capture shows only the first field, each line once with the capture's own interpolated line between:

![The vertical filter test on an N501: no filter, 2-tap, 4-tap on a 32-bit frame map, and 4-tap on a half-height map](images/n501-vfilter-capture.png)

- **No filter** (top): the first field shows only its own lines.
- **2-tap** (second): both halves show lines of half brightness in the first field: each line is the frame map's line and the next one mixed by the fraction (1/2). With a field map, whose first field starts at fraction 0, the first field's lines are unchanged.
- **4-tap on a 32-bit frame map** (third): broken lines. Four lines of 32-bit pixels for each line shown is more than the bus gives the video (the manual warns that vertical filtering costs bandwidth); a 16-bit frame map shows clean lines.
- **4-tap on a field map at fraction 0** (bottom): about 3/16, 10/16 and 3/16 of the lines before, at and after (measured against grey bars of known levels). On a frame map at fraction 1/2 it gave about half of each of the two lines. MAME moves from one set to the other between those fractions; the coefficients in between, and any negative taps (which would not show against black), are not known.

The capture goes through a component to HDMI converter, so these are levels to about 5 %, and the second field could not be seen.

#### DVD sub-pictures

The sub-picture unit draws a DVD sub-picture (subtitles, menu buttons) between the main channel and the overlay. It decodes the sub-picture's run-length coded pixels (2 bits a pixel, coded as in a DVD's sub-picture units) itself; the player's presentation engine only points it at the data, field by field. Channel 2 of the DMA controller fetches the pixel data, channel 3 the highlight commands. In each field the engine writes, at the sub-picture's first line:

| Register | What it holds | |
|---|---|---|
| `300` subCtrl | bits 0-3: the color table's upper bits (the engine sets `F`, entries `F0`-`FF`, where it puts the program chain's 16 colors); 4-8: data bytes to skip at the start of the field; 9-13: command bytes to skip; bit 14: transparency from the color table rather than the contrast | 🟢 (bit 14 not seen) |
| `304`, `308` | the window's first and last tick, as the main channel's (first pixel `21F` + 4 a pixel; the last is the start + 4 a pixel - 3) | 🟢 |
| `30C`, `310` | the window's first line of the field and the line after the last, as the main channel's | 🟢 |
| `314` | commands for each highlight line | 🟢 |
| `328`, `32C` | the highlight's first line and the line after the last; `106`/`107` when there is none | 🟢 |
| `330`, `334` | the four pixel values' colors (low 4 bits of a color table entry) and contrasts (0 transparent to `F` opaque), a byte each; mode 2 writes them 4 bits each | 🟢 |
| `340` | written once the field is set up | ⚪ |
| `348` | bit 0 holds the unit in reset; the BIOS sets and clears it at the start of every field | 🟢 |

A field's data starts at channel 2's base (register 0, 128-byte units), plus register `B` bits 14-17 in 16-byte units, plus subCtrl's skip in bytes: on the menu test disc `4018C200` + 4 for the top field (the 4 bytes skipped are the sub-picture unit's header) and + `E` × 16 + 12 for the bottom. Each line of data starts on a byte.

A highlight command is 6 bytes: the first pixel it applies to (bits 32-41, counted from the picture's left edge), then the colors of pixel values 3 to 0 (4 bits each), then their contrasts. In every line of the highlight the unit starts with `330` and `334` and changes to each command's colors at its pixel. The engine keeps a button's two commands (its left edge, with the selected colors, and the pixel after its right edge, with the normal ones) in the last 16 bytes of the sub-picture's buffer and points channel 3 at them.

The player sets the registers for each field during that field, and the highlight's at the highlight's first line, so MAME draws each field of the sub-picture as the field ends. Seen on a DVD-Video test disc made with `dvdauthor` and `spumux` (a two-button menu outlined by its sub-picture, two titles with subtitles):

| The menu, its first button highlighted | A subtitle |
|---|---|
| ![The menu test disc's menu in MAME](images/n501u-dvd-menu.png) | ![A subtitle over the first title](images/n501u-dvd-subtitle.png) |

Before register `A` was followed line by line, the menu's picture showed its top half doubled (the highlight was already right):

![The menu with its top half doubled](images/n501u-dvd-menu-before.png)

### Audio output

The audio output unit (`$43`) sends samples out as I2S on `SDAT0-2` (to the AK4382A) and as IEC 958 (S/PDIF). Its registers are written and read as the other IO units' are, and VM Labs' architecture manual documents them. Its DMA channel reads a circular buffer in Main Bus SDRAM; each frame in it is two, four or eight 16- or 32-bit values, the main left and right channels first.

| Register | Name | What it holds | |
|---|---|---|---|
| `000` | ssCtrl | bits 31-30 the sample period (64, 48 or 32 bit clocks); 23-21 mute left/right, surround, centre (set at reset); 20-14 the prescaler, dividing the audio clock by 2 × (*n* + 1), or bit 12 to use the audio clock as it is; 9-8 the bit clock, the prescaler's output divided by 1, 2 or 4 | 🟢 |
| `008` | iecCtrl | IEC 958: enable, 16 or 32 bits, raw sub-frames, validity | ⚪ |
| `00C`, `010` | iecChst0-1 | IEC 958 channel status | ⚪ |
| `018`-`03C` | ssData0-7 | samples written over the bus instead of by DMA | ⚪ |
| `028` | dmaMBase | the buffer, aligned to its size | 🟢 |
| `02C` | dmaCtrl | bit 0 DMA on; 7-5 the size, 1K << (*n* − 1) (0 stays at the base); 13 and 4-3 the frame (`0` two 16-bit values, `1` four, `2` two 32-bit, `3` eight 16-bit, `6` eight 32-bit, `7` four 32-bit); 8 interrupt when the pointer wraps, 9 when it passes half way | 🟢 |
| `030` (read) | dmaMPointer | the offset of the next fetch | 🟢 |
| `080`-`085` | fifoCtrl0-5 | the 320-byte FIFO between the DMA and the outputs | ⚪ |

The interrupt is intsrc bit 27. The software arms one of the two at a time. For a game, the BIOS sets up an 8K buffer at `40000000` with two 16-bit values a frame and sets bit 9. When the interrupt comes, MPE 0 refills the first half and sets bit 8; at the next one it refills the second half and sets bit 9 again. The player's presentation engine uses eight 32-bit values in a 16K buffer.

**The sample rate** is the audio clock, `X_aclk`, through the prescaler and the bit clock divider, over the sample period. The N501's software leaves the prescaler at 0 and the bit clock at divide by 2, so the rate is `X_aclk` / 256. `X_aclk` is the PLL1700's 256 fs output, and the HAL picks fs. It drives the PLL's three-wire interface on the NUON's GPIO pins: GPIO 12 is MD, GPIO 13 is MC and GPIO 14 is ML, through `gpioAt1` (`$45` register `029`). Each word is 16 bits, MSB first, clocked on MC's rising edge and latched on ML's. The mode register starts `011100`; bits 1-0 pick 48, 44.1 or 32 kHz and bits 3-2 standard or double rate. The HAL writes `7020` (48 kHz, SCKO2 on) at start-up and `7022` (32 kHz) when a game starts.

**GPIO pins** 0-15 are in the miscellaneous IO unit, eight to a register: `gpioCtrl0-1` (`020`, `021`) hold four bits a pin, the output enable, the output and the pin as read; `gpioAt0-1` (`028`, `029`) change pins atomically, four bits a pin: clear and set the enable, clear and set the output. Besides the PLL, the HAL drives GPIO 7 low before it sets up audio and toggles GPIO 9 now and then; what those do is not known yet.

In MAME, Tempest 3000 plays its music from when its title comes up, about a minute in. This is a spectrogram of 20 s of its attract mode:

![Spectrogram of Tempest 3000's attract music in MAME](images/n501u-tempest-audio-spectrum.png)

Not emulated yet: the surround, centre and IEC 958 outputs, samples written over the bus, the FIFO, and audio input.

### MPEG video

Two MPEs and two units decode MPEG video. MPE 1 takes the stream from the coded data interface and feeds it to the **BDU** (macroblock decoding unit, `$49`) through its **VLD DMA**. MPE 2 parses the stream above the macroblock with the BDU's bit shifter and has the BDU decode each macroblock: DC terms, run/level codes, de-zigzag, inverse quantization and the IDCT. The IDCT output goes to the **MCU** (motion compensation unit), which adds it to a prediction and writes the macroblock into a frame in Main Bus SDRAM under the control of motion predictor DMA commands. The video output shows the frame in an MPEG mode. VM Labs' architecture manual documents most of this; the rest is from the N501 player's decoder.

**VLD DMA** registers are in MPE 1's control register space:

| Address | Name | What it holds | |
|---|---|---|---|
| `20501100`, `20501110` | vdmactla, vdmactlb | bit 24 active (cleared when the run is done); bits 0-19 the bytes still to go | 🟢 |
| `20501120`, `20501130` | vdmaptra, vdmaptrb | the 16-byte vector being read, in MPE 1's memory | 🟢 |

Each channel reads a run of bytes from MPE 1's memory, 16 bits at a time as the bit shifter needs them. A channel raises vdmadone (intsrc bit 12) on MPE 1 when it finishes. vdmaready (bit 13) is held while a channel is idle. The BDU reads the channels in the order they were started: the player's decoder keeps a ring of 192-byte buffers and often starts both channels together, the older buffer on the channel that has just finished. An early MAME read the other channel first, skipped a buffer and lost the picture 14 rows down.

**BDU** registers are in MPE 2's control register space:

| Address | Name | What it holds | |
|---|---|---|---|
| `20501200` | vldcmd (write) | `1` find a start code, `2` reset the DC predictors, `3` reset the bit shifter, `4` reset the BDU, `5` decode a macroblock, `6` clear the error bits | 🟢 |
| `20501210` | vldmode | bit 0 intra_vlc_format, 2 alternate scan, 3-6 intra_dc_mult (2, 4, 8), 7 MPEG-1 | 🟢 |
| `20501220` | vldmblock | bits 0-6 the quantiser scale (the value, not the code), 7 intra, 8 field DCT | 🟢 |
| `20501230` | vlcbp | the coded block pattern, block 0 in bit 5 | 🟢 |
| `20501240` | vldbits | shift the bit shifter on by 0-28 bits | 🟢 |
| `20501250` | vldctrl | bit 0 start code detection, 1 bit shifter on | 🟢 |
| `20501260` | reset iqValid | | 🟢 |
| `20501300` | vldstatus | bit 7 iqValid, 1 bad DC code, 0 bad AC code | 🟢 |
| `20501310` | vlddata | the next 28 bits of the stream | 🟢 |
| `20501320` | vldzeros | vlddata's leading zeros, 0-15 | 🟢 |
| `20501330`-`50` | vlddebug1-3 | the registers and state machines, for debugging | 🟡 |

Two coprocessor flags in MPE 2's `cc` follow the BDU. cf0 is set while vlddata holds 28 valid bits. It is clear while the BDU has the bit shifter: while it searches for a start code, and while it decodes a macroblock, until it is done with the stream. cf1 is set when a start code has been found, and vlddata then starts with the code's value (the `00 00 01` is gone). The player's decoder polls cf0 before it reads the next macroblock header, and does not use the BDU's own interrupts (bdumbdone, bit 22, and bduerror, bit 21).

The BDU's Communication Bus packets have a command in bits 0-2 of the first long. `1` and `2` fill the intra and non-intra weights from the next four packets (64 bytes, raster order). `4` fills the de-zigzag memory from the next sixteen, one 12-bit value a long, in zigzag order as the VLD writes it. `5` and `6` copy the de-zigzag memory into the intra and non-intra weights and set iqValid. `3` and `7` read them back. The player's decoder loads both matrices with `4` and `5`, then `4` and `6`, for every sequence header; the default intra matrix arriving in raster order after the copy is how the zigzag order of `4` was settled.

**Motion predictor DMA** is Main Bus DMA command type 2: one vector of flags, the map's SDRAM address, X and Y. In the flags, bits 16-23 are the frame's width in macroblocks (`2D` for 720), bit 13 read (a prediction) or write (prediction plus IDCT output), bit 30 batch, and the mode bits:

| Bits | Meaning | |
|---|---|---|
| 11 | pixel mode instead of MCU mode | ⚪ not seen |
| 10 | the macroblock's last command | 🟢 |
| 9 | manual length | ⚪ not seen |
| 7-8 | passed to the MCU; no effect on a write | 🟢 |
| 6 | 4:3 scaling on a write: only the first 12 lines are stored (below) | 🟢 |
| 5 | average with the prediction held (bidirectional) | 🟢 |
| 3-4 | `0` Y, `1` Cr, `3` Cb | 🟢 |
| 0-2 | `0`-`1` 16 × 16 frame, `2`-`3` 16 × 16 field, `4`-`7` 16 × 8 field; with `6` and `7` bit 0 picks the macroblock's odd lines; `4` and `5` write the macroblock's first eight Y pixels on every line, in every component | 🟢 |

X and Y are in half pixels, of chroma for the chroma commands; for field transfers Y counts half lines of the frame, and bit 7 of the address picks the bottom field. The player's decoder sends a macroblock's commands as one batch (DMA bit 30 on all but the last). The first frame the Sampler decodes is at `4071C000`, with its chroma `54600` (720 × 480) after its Y.

**How a frame is laid out** 🟢: a map of Y, a byte a pixel, and a map of Cr and Cb, a byte each, at half the resolution each way, both a macroblock at a time: macroblock (mx, my) of a map w macroblocks wide is number my × w + mx, its Y at 256 × that from the map's start and its chroma at 128 × that. Inside a macroblock, for pixel (x, y) of it, the byte address bits are:

| Bit | Y (16 × 16) | Cr, Cb (8 × 8) |
|---|---|---|
| 0 | x0 | x0 |
| 1 | x1 ⊕ x2 | x1 ⊕ x2 |
| 2 | y0 ⊕ y1 ⊕ y2, inverted in odd macroblock columns | y1 ⊕ y2, inverted for Cr |
| 3 | y1 | y1 |
| 4 | x2 | x2 |
| 5 | y2 | y2 |
| 6 | x3 | y0 |
| 7 | y3 | |

Measured on the player by a test program that loads IDCT values into the MCU with `3C` commands (each value its own), writes macroblocks with motion predictor DMA and reads the maps back, for maps 2, 3, 4, 5 and 45 macroblocks wide. MAME lays frames out this way and shows them the same way; what it decodes looks just as it did with raster maps (the Sampler's intro, menu and strobe are pixel for pixel the same), since the decoder and the video unit agree on the layout.

The MCU's RAM holds pixels: a location is four of them, and a motion predictor write copies a macroblock's 96 locations out in this order (64 for Y, 16 each for Cr and Cb), as `3D`/`3E` wrote them. A 4:3 scaled write stores the first 12 lines and leaves the last four lines' locations for the next write, which stores them in place of its own. Pixel mode wrote nothing to the map from an intra macroblock.

The MCU interrupts every MPE when a macroblock's IDCT is in its RAM (mcudctdone, bit 23) and after a macroblock's last command (mcumbdone, bit 24); on the player mcumbdone came after the last prediction read, not after the last write. The player's decoder uses them in turn: on mcudctdone it sends the macroblock's prediction reads as a batch, the last one marked; on mcumbdone it sends the writes. An intra macroblock has writes only, and the decoder waits for Main Bus DMA to finish instead. A frame macroblock predicted by fields is written as two 16 × 8 halves, its even lines to the top field (`6`) and its odd lines to the bottom one (`7`, with address bit 7 set).

The MCU's RAM, 192 locations, is reached by commands in DMA controller packets (bits 25-31): `3C` writes two IDCT values (for software IDCT; each command names its block in bits 11-13, bit 14 starts the block's places over), `3D`/`3E` write a location's high and low halves, `78`/`79` test and set or clear a location's semaphore bits (its low byte), `7A`/`7B` the same for the semaphore register, and `7F` reads a location.

**Showing a frame**: the video output's main channel modes 16-19 show an MPEG frame. DMA channel 0 register 0 is the Y map, register 2 the chroma map and register 8 bits 0-9 the line length in 16-byte units. Modes 16 and 17 are for progressive pictures, 18 and 19 for interlaced ones, whose chroma lines alternate between the fields. Modes 16 and 18 show the nearest chroma line (of the line's own field in 18); 17 and 19 mix the two nearest, as the manual gives them (for 19, its approximation, which weighs every chroma line the same). The discs tried use 16 (Ballistic, Freefall, the Sampler, the DVD test disc) and 18 (Iron Soldier 3).

The Interactive Sampler's program plays its NUON intro and menu through the player's decoder in MAME, and the player's multi-picture strobe works:

| Menu (90 s) | Multi-picture strobe (94 s) |
|---|---|
| ![The Interactive Sampler's menu, decoded in MAME](images/n501u-sampler-menu.png) | ![The player's multi-picture strobe in MAME](images/n501u-sampler-strobe.png) |

Not emulated yet: MPEG-1 doubling (mode 20), the MCU's pixel mode and scaling, prediction reads after IDCT values from `3C` (on the player they did not build the prediction they do after the BDU's output in MAME), and reading the BDU's memories back. The BDU's time for a macroblock is measured ([Hardware Tests](Hardware-Tests#the-bdu-takes-the-same-time-for-every-macroblock-)), and a motion predictor write takes about as long as on the player ( 10-13 polls of `mdmactl` for Y against MAME's 9, 4-6 for each chroma write against 5-6). The strobe picture shows two stray 16 × 16 blocks, at the top left and the bottom right, not yet explained.

## MPE local memory

![MPE local memory map](images/mpe-local-memory.svg)

Every MPE sees its own memory at `20000000`, as if it were MPE 0. Other MPEs, and DMA, see MPE *n*'s memory at `20000000 + n × 00800000`.

| Address | Name | MPE 0 | MPE 1 | MPE 2 | MPE 3 | |
|---|---|---|---|---|---|---|
| `20000000` | `dtrom` data ROM | 16 KB | – | – | – | 🟢 dumped |
| `20100000` | `dtram` data RAM | 8 KB | 4 KB | 4 KB | 4 KB | 🟢 |
| `20200000` | `irom` instruction ROM | 128 B, repeated to 32 KB | – | – | ? | 🟢 dumped |
| `20300000` | `iram` instruction RAM | 8 KB | 4 KB | 4 KB | 4 KB | 🟢 |
| `20400000` | `dtags` data cache tags | 1 KB | – | – | 512 B | 🟢 |
| `20480000` | `itags` instruction cache tags | 1 KB | – | – | 512 B | 🟢 |
| `20500000` | `ctlreg` control registers | 256 slots, one per 16 bytes, up to `20500FF0` | | | | 🟢 |
| `20501100` | VLD DMA registers ([MPEG video](#mpeg-video)) | – | 4 registers | – | – | 🟢 |
| `20501200` | BDU registers ([MPEG video](#mpeg-video)) | – | – | `20501200`-`205013F0` | – | 🟢 |

MPE 0's data ROM holds lookup tables: reciprocal at `+0000`, sine at `+0200`, reciprocal square root at `+0604`, AC-3 tables at `+0940` and MPEG audio tables at `+2FF0`. Its instruction ROM is the boot loader. Both are on the [Hardware Tests](Hardware-Tests#local-memory-) page, with what a load past the end of each raises.

## Boot flash (NIC11)

![N501 flash layout](images/n501-flash.svg)

The NUON boots from the 2 MB AT49BV1614 flash on its ROM bus. That bus is 8 bits wide and multiplexed: three 74VHC574 latches (NIC8-10) catch address bits A0-A7, A8-A15 and A16-A20 off the data lines, one per latch strobe. A21-A23 go nowhere, so the flash repeats every 2 MB across the bus's 16 MB. The flash is in byte mode and its write enable is wired, which is how the update disc reprograms it. This layout is from the firmware update release (BIOS 1.3.52, MAME's `n501u`); the `ver1.2` dump in MAME's `n501` set is an older release (BIOS 1.03.42, HAL 1.03.45) with the same directory but different contents throughout. A player updated with that disc holds exactly the `n501u` image: its whole flash, read over the debug link, matches byte for byte.

```mermaid
flowchart LR
    R(["Reset: MPE 0 runs,<br/>MPEs 1-3 halted"]) --> I["MPE 0 instruction ROM<br/>(128-byte boot loader)"]
    I -- "top bits of mpectl clear:<br/>jmp F0000000" --> S["F0000000<br/>boot stub"]
    S --> D["F0000800<br/>SDRAM and clocks"]
    D --> L["F0004200 loader<br/>jump table to 80000000<br/>BIOS to 80785000"]
    L --> B["BIOS 1.3.52"]
    B --> H["hal (F0040000)<br/>Samsung HAL"]
    B --> T["target (F00B0000)<br/>player application"]
    T -- LoadPE --> P["pe (F0060000)<br/>Presentation Engine"]
```

`configa` on MPE 0 says it comes out of reset running its instruction ROM; MPEs 1-3 come out halted. The boot loader jumps straight to the flash, unless the top four bits of `mpectl` are set; then it runs code copied from the data ROM instead. What sets those bits is not known yet.

## Host CPU (MIC1)

![TMP91C219F memory map](images/host-cpu-map.svg)

The TMP91C219F's BOOT pin is tied high (Multi-Chip Mode), so it starts from the external flash at `FC0000` and its 2 KB boot ROM is not used. Its external bus is 8 bits wide and only A0-A19 are wired, so everything outside the chip repeats every 1 MB.

The windows above are the ones the MIC2 program sets up in its first few instructions (MSAR, MAMR and BnCS at `0000C2`-`0000CF`); the schematic says what sits in them:

- **CS3** selects the S5L1454 DSP's host port (`DSPCS`), with the DSP's `WAIT` on the CPU's WAIT pin. The DSP's `DAB` input picks its index or data register, which is why the program uses `500000` (index) and `500001` (data). Its registers and servo commands are on [the drive page](N501-Drive#s5l1454-servo-dsp-sic1).
- **CS2** selects the MIC2 flash, read only: its program pin is tied high.
- **Serial channel 0** (P80-P82) is the link to Sally, in I/O interface mode. The CPU drives the clock for every byte, both ways, by switching SCLK0 to an output. It raises `SRQ0` on P71 when it has an answer to send, and Sally pulses `RRQ0` (INT1 on P70, rising edge) to start a transfer. See [below](#sally-nic7).
- **P83-P85** shift settings into the RF amplifier (`RFDATA`, `STB`, `RFCLK`).
- **AN0-AN3** (PA1-PA4) read the DSP's `SENSE`, `SLOCK`, `MIRR` and the RF level.
- **P10-P13, P53, P54, PZ2, PA0, P90** are the deck's switches and motors, the DSP's reset and ready lines and the focus pulses: see [the drive](N501-Drive#host-cpu-pins).
- **Reset** comes from the front controller (`MRST`).
- The DSP's interrupt (`DSPIRQ`) most likely reaches INT0, which the program sets up on a falling edge. The schematic's lines are hard to follow there.

The program also disables the watchdog, sets the clock gear to full speed (20 MHz), and ticks a 1 ms timer interrupt whose handler keeps a decimal clock in RAM at `001238`-`00123F`. In MAME that clock stays exactly in step with emulated time.

## Sally (NIC7)

Nothing documents Sally. This is what the HAL 1.3.52 driver (`8076EA34`-`8076FB60`) and the MIC2 program do with it, and the model in MAME follows it: with it, the HAL's messages reach the MIC2 program and its answers come back.

The HAL reaches Sally with single-long DMA on the Other Bus (`odmacptr`), never with loads or stores, so its registers are longs 4 bytes apart from `90000000`, with the data in bits 16-23:

| Register | Address | Use |
|---|---|---|
| 0-4 | `90000000`-`90000010` | the bytes of a message, sent from register 4 down; the bytes of an answer, received from register 0 up |
| 5 | `90000014` | bits 0-2: the length of a message to the host CPU; bit 3 set: the message goes to the front controller instead (the HAL writes the length less one, with bit 3) |
| 6 | `90000018` | the command byte of a message to the front controller; read back with register 5 when the front controller sends one |
| 7 | `9000001C` | bit 0: the host's answer to this message will be 10 bytes, not 5 (the HAL sets it for command `43`) |
| 8 | `90000020` | written: bit 4 resets both links, bits 0-3 clear the status bits written as 1 (`07` at start-up, `06` after a message goes, `01` after an answer is read). Read: bit 0, an answer from the host has arrived; bits 1 and 2, a message has gone (the HAL takes either; which link sets which is not known); bit 3, the front controller has sent a message |
| 9-13 | `90000024`-`90000034` | bytes 5 to 9 of a 10-byte answer |

The driver keeps a queue of requests, each a buffer, a length, a link and flags, and runs it from a timer on MPE 3. A request to the host that wants an answer is two queued parts: send the command (one byte), then wait for the answer (5 or 10 bytes). After a message the HAL waits for status bit 1 or 2, 5 ms for the front controller and 1 s for the host, then resets Sally (`10`, then `00`) and goes on. After an answer it reads it from register 4 (or 13) down to 0 and writes `01`.

The MIC2 program's side (`FD1A44`-`FD20A4`, called from INT1 and from its 1 ms timer):

- **A message from the NUON:** on `RRQ0` the program clocks in one byte, the command, and then as many data bytes as the command takes, all in the one interrupt. It accepts `00`-`0C` (data bytes: `0 0 0 0 1 4 0 0 0 3 3 3 3`) and the requests `40`-`43`. Anything else is dropped.
- **An answer:** `40` asks for the status, `42` for a TOC entry (picked with `41`) and `43` for 10 bytes of disc information. Within 1 ms the program raises `SRQ0`. On the next `RRQ0` it clocks the whole answer out, then clocks one more byte in, which it ignores.
- **The status:** byte 0 is the drive's state, one of bits 0-3 for its last command's result plus flags above. Byte 1 holds more flags. Bytes 2-4 come from a value at `001264` in its RAM, perhaps a position. The HAL tests bit 6 of byte 0 and bit 7 of byte 1.

In MAME, with the servo DSP still a stub, the status is all zeros, and the HAL asks for it again about three times a second. Before Sally answered, it asked once a second, after each request timed out.

### The front controller and the remote

The front controller (FIC1, a uPD78F0233) reads the front panel's buttons and the remote's receiver and drives the display. It talks to the NUON through Sally; its program, in the chip's internal flash, is not dumped. What it does is known only from the HAL's side.

**To the front controller** the HAL sends a command byte (register 6) and one or four data bytes (registers 4 down to 1; register 5 holds the length less one, with bit 3 set). These are the HAL's `FL` calls (`FLSETMODE`, `FLSENDRAW`, `FLUPDATE` and so on), so most of them drive the display. Seen in MAME:

| Command | Data | When |
|---|---|---|
| `06` | 1 byte, `00` | start-up, and when a disc starts |
| `09` | 1 byte: `F0`, `04`, `F4` | start-up, and as the disc is identified |
| `05` | 4 bytes, `00 00 00 81` | start-up |
| `0D` | 4 bytes, `00 00 00 00`, then `00 00 01 01` for a DVD | start-up, disc start |
| `04`, `03`, `08`, `02` | 1 byte | start-up, disc start; `03` goes from `00` to `02` when the video starts |
| `00` | 1 byte, `07` or `04` | start-up, disc start |
| `07` | 1 byte, `30` | when the video starts |
| `0C` | 4 bytes: the first counts the seconds of play, in binary, the rest as `0D`'s | about once a second during play: the time on the display |

MAME completes them and does nothing else with them: what the display shows for each needs the front controller's program.

**From the front controller** a message is a command byte in register 6 and a data byte in register 5, with Sally's status bit 3 set until the HAL clears it (writing `08` to register 8). The HAL's remote driver (`ir  `, set up at `8076B7C0`) keeps a request waiting for one, and:

- commands `0`-`2` go into a 16-entry queue with their byte, as a remote code;
- commands `3` and `4` keep their byte (at `80772238` and `8077223C`), for what is not known;
- anything else is logged and dropped.

`IRGETKEY` takes the next code from the queue and turns it into the player's key number with a table (`80777C7C` in HAL 1.3.52, codes `00`-`49`, for the presentation engine's mode 1), or a second one for the BIOS's mode 3 (`80777DA4`, codes `00`-`3F`). The HAL also makes up a release (flag bit 7) when a key stops repeating. The key numbers are named by the BIOS's own table at flash `2824`, which turns them into the SDK's `IR_*` bits. Together:

| Code | Key | Code | Key |
|---|---|---|---|
| `00`-`09` | 0-9 | `16`-`19` | up, down, left, right |
| `0A`, `0B`, `3A` | power | `1A` | enter |
| `0C`, `3B` | open/close (13 or 14, by the tray's state) | `1B` | clear |
| `0E` | stop | `1C` | return |
| `0F` | play | `1D` | setup |
| `11`, `12` | skip back, skip forward | `1E`, `1F` | title menu, disc menu |
| `13`, `14` | fast forward, fast reverse | `20`-`22` | angle, subtitle, audio |
| `29` | zoom | `30` | display |
| `31` | NUON | | |

Codes `23`, `25`-`28`, `2A`, `2B`, `32`-`34`, `3E` and `3F` give key numbers the BIOS does not name (38, 41, 42, 70, 44, 46, 40, 52-54, 71, 54), and `40`-`49` give key 56 with the digit in the flags. The front panel's buttons send the remote's codes: on an N501, read from the HAL's queue over the debug link, skip back sent `11` and skip forward `12`. Screen Fit, which only the panel has, sent `3F`: key 54, the player's screen fit (its program has a `screenFitEvent`), the same key as code `34`. Play and Stop could not be read this way: at the debug monitor each one makes the player load the disc again, which starts the HAL again and empties its queue; they are taken to be the remote's `0F` and `0E`. The front controller also sends `3B` at power-on (after `0A`) and as a disc loads.

In MAME the remote's keys are inputs ("Remote Setup" and so on, the digits and Enter on the keypad), which stand for the panel's buttons too, plus "Screen Fit" for the panel's own button. Each goes as command `0` with its code, again after half a second and then every 108 ms while it is held (the player takes each one as a press). The setup menu opens and works with them on both sets:

![The player's setup menu, opened with the remote in MAME](images/n501u-setup-menu.png)

## Controller ports

The two controller ports are part of the miscellaneous IO unit (`$45`, registers `200`-`203` and `210`-`213`, as VM Labs' manual describes). The HAL loads the port it is not talking to with `01400000`, then writes the command to the other, so both ports clock a word out together; it sets commSend with the target MPE 3, and takes each answer from a Communication Bus packet whose first long is the controller number, 1 or 2 (the HAL ignores a packet whose number is 0). Null answers are not sent on. The device side follows the Polyface protocol as the joypad-os adapters answer it on an N501: the BIOS's broadcast commands (alive, magic, probe, brand, request), then commands by ID (configuration, switches, a state handshake of `A` then `Q`, analog channels). With no device the BIOS boots straight on; with a device whose answers it does not accept, it waits at start-up.

## Gaps to map next

Ordered roughly by how soon emulation needs them. "Probe disc" means [nuon-probe](https://github.com/jim-edwards/nuon-probe), the test disc for the N501.

| # | Gap | Why it matters | How to map it | Status |
|---|---|---|---|---|
| 1 | NUON instruction ROM (`20200000`): size and contents | Nothing boots without it | Dumped by DMA on discs 1.3 and 1.4: 128 bytes on MPE 0, nothing on MPEs 1 and 2. See [the boot loader](Hardware-Tests#mpe-0s-instruction-rom-the-boot-loader). Still open: what sets the `mpectl` bits the loader tests | 🟡 nearly |
| 2 | MPE 0 data ROM (`20000000`) | Audio decoding and BIOS math use its tables | Dumped on disc 1.2, by load and again by DMA on 1.3: 16 KB, CRC32 `2faf1c47`. See [the data ROM](Hardware-Tests#mpe-0s-data-rom) | 🟢 answered |
| 3 | Sally's registers and the messages on its links | Everything the player does with the drive, tray and front panel | Discs 1.2 and 1.3 tried a DMA of 64 KB from `90000000` (512 copies of the 32 registers, data on D16-23). The DMA never finished and raised no exception, so the read needs another route: find how the HAL reaches Sally. Then disassemble the HAL's drive and front panel calls, and put a logic analyser on the serial links. The A23 half (`90800000`) is for a later disc | 🟡 the host link mapped from the HAL and the MIC2 program and emulated ([above](#sally-nic7)); the front controller's side needs its program or the analyser |
| 4 | S5L1454 DSP's registers | Running the drive in MAME | Samsung's S5L1454A data sheet documents the data processor's registers, the buffer and the servo commands; the MIC2 program's disassembly shows how they are used | 🟢 answered ([the drive](N501-Drive)); what the servo measures is still modelled from the program's expectations |
| 5 | How the rest of each 1 MB local window decodes | Wrong mirrors break code that relies on them | The instruction ROM repeats through `20207FFF`. Loads past the data ROM (16 KB), the tag RAMs (1 KB) and the data and instruction RAMs (8 KB on MPE 0, 4 KB on the others) fault with `excepsrc` bit 7; nothing else repeats (disc 1.10). See [faults and hangs](Hardware-Tests#faults-and-hangs-) | 🟢 answered |
| 6 | Whether each SDRAM mirrors above its 8 MB | Code that strays past the end | Main Bus: an MPE 0 load 8 MB above a marker in SDRAM never finished and raised nothing; MPE 0 stayed stuck until power-off (probe 1.12). So no mirror, and no bus error either. System Bus: not measured, as MPE 0 was stuck | 🟡 Main Bus answered |
| 7 | Other Bus IO (`FFF00000`) | Unknown registers the BIOS may touch | Searched the whole flash (boot, BIOS, HAL, presentation engine and overlays, player program) for 32-bit immediates there: only masks and negative constants, none used as an address. Nothing the player runs touches it, so nothing for an emulator to provide; not read, as a read may hang the player | 🟢 not used |
| 8 | The NUON's coded data interface, and what the disc data interface's extra lines do (`TOS`, `SEL_CDI`, `DTER`, `CA_REQ`, `CAS_DATA`, through Sally) | Feeding sectors to the NUON | VM Labs' manual documents the CDI and its DVD section; HAL and MPE 1 disassembly | 🟡 emulated and the HAL reads through it ([the drive](N501-Drive#the-nuons-coded-data-interface)); the extra lines through Sally not yet |
| 9 | uPD78F0233 internal flash | Front panel and remote | Needs a dump from a real chip | 🔴 hardware |
| – | Where the EEPROM sits | | NUON GPIO 2 and 3 (I2C), address `A0`, with the video encoder; the NUON's serial peripheral bus drives them | 🟢 schematic, emulated |
| – | Which SDRAM is on which bus | | NIC12 on the Main Bus, NIC2 on the System Bus, both 16-bit | 🟢 schematic |
| – | NUON ↔ TMP91C219F link, and what NIC7 is | | Sally, at `90000000`, bridging to both microcontrollers | 🟢 schematic |
| – | What is at `90000000` and `A0000000` | | Sally; nothing | 🟢 schematic |
| – | The host CPU's external map | | CS2 flash, CS3 DSP; see above | 🟢 schematic |

📝 not started · 🟡 partly answered · 🔴 needs new hardware work · 🟢 answered

## Sources

- VM Labs, *NUON Multi-Media Architecture* (revision 26, OEM edition): memory map, MPE local memory, System Bus, ROM interface, Communication Bus ids. In the NUON SDK as `vmlabs/doc/NUON-Architecture-26-OEM.pdf`.
- Samsung, *DVD-N501 Service Manual* (AH68-00885A, May 2001): block diagram and schematics (servo/key, MPEG decoder, video, audio, front).
- Guru's board notes in MAME's `samsung/dvd-n5xx.cpp`.
- The N501 firmware update disc (`[BIOS] Samsung DVD-N501 Firmware Update (USA)`): the 2 MB flash image it writes.
- Olivier Galibert's notes in MAME's `cpu/nuon/nuondasm.cpp` (the instruction ROM's role).
