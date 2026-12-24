How the DVD-N501's drive works, as the MAME model needs it: the host CPU's connections to the deck, the S5L1454 servo DSP and data processor, the KS1462 RF amplifier, and what the MIC2 program does with them.

The sources are:

- the service manual's servo schematic (page 9-3);
- Samsung's S5L1454A data sheet (161 pages), which documents the S5L1454's registers and servo commands. Where it settles something, the entry is marked 🟢;
- disassembly of the MIC2 program (`dvd-n501_xaa_ver1.2.mic2`, loaded at `FC0000`);
- running that program in MAME and watching what it does.

Nothing has been found on the KS1462. Addresses in the MIC2 program are given as `FCxxxx`; RAM variables are 4-digit addresses (`1540`).

| | Meaning |
|---|---|
| 🟢 | Drawn in the schematic, or certain from the code |
| 🟡 | Inferred from how the program uses it |
| 🔴 | Not known |

## The deck

The drive is a DP-7 deck on connectors DCN1 (35 pins: pickup, actuators, switches) and DCN2 (tray motor). The KA3017 (SIC3) drives the spindle, focus and tracking actuators, sled and tray motors from the DSP's outputs.

### Host CPU pins

The MIC2 program drives the deck through these TMP91C219F pins. The schematic names the nets; the program's use of them is what places the polarity.

| Pin | Net | Use | |
|---|---|---|---|
| P10 | `CLOSE` | tray fully closed switch, low when made | 🟢 |
| P11 | `OPEN` | tray fully open switch, low when made | 🟢 |
| P12 | `FR` | an output: the program sets it after starting the servo and clears it before a reset | 🟡 |
| P13 | `LIMITSW` | the sled's inner limit switch, low at the limit. It also reads low while the focus servo is locked: after turning focus on, the program waits for P13 to stay low for 30 ms, and the 1 ms timer then treats 20 ms of high as focus lost. How focus OK reaches the pin is not clear from the schematic | 🟡 |
| P53 | – | tray motor, open | 🟢 |
| P54 | – | tray motor, close (both low: stop) | 🟢 |
| P83 | `RFDATA` | serial data to the RF amplifier | 🟢 |
| P84 | `STB` | high for the whole of a write to the RF amplifier | 🟢 |
| P85 | `RFCLK` | serial clock to the RF amplifier, data taken on its rising edge | 🟢 |
| PZ2 | `RFRST` | resets the DSP (and the RF amplifier) while low; the program holds it low for 20 ms | 🟡 |
| PA0 | – | through a 100 Ω resistor: the servo's ready line. See [the servo's ready line](#the-ready-line) | 🟡 |
| PA1/AN0 | `SENSE` | from the DSP's `SENSE` pin (102). During spin-up the program only checks the spindle's speed while it is low, and speeds the spindle up while it is high | 🟢 pin, 🟡 use |
| PA2/AN1 | `SLOCK` | spindle lock, high when locked. Spin-up waits for 20 ms of high; the 1 ms timer treats 60 ms of low as lock lost | 🟢 pin, 🟡 use |
| PA3/AN2 | `MIRR_O` | the mirror signal (track crossings) | 🟢 |
| PA4/AN3 | `RFO` | the RF level. The focus search samples it with the A/D converter | 🟢 |
| P90/INT5, P94/TB0IN1 | – | one line on both pins: the spindle's FG pulses. See [spindle](#spindle) | 🟡 |
| P87 | – | read 93 times to pick between two variants of almost everything (servo values, offsets, thresholds); what it is wired to is not clear. MAME reads it high | 🔴 |
| CS3, A0, `RD`, `WR`, `WAIT` | `DSPCS`, `DAB`, `DSPWAIT` | the DSP's host port | 🟢 |

### Tray

The tray has a switch at each end and a DC motor. To close it, the program clears P53, sets P54, and waits for `CLOSE` to go low, for at most 600 ms; to open it, the other way round with `OPEN`. Both motor bits low stops the motor. At power-on the program closes the tray first. Once `CLOSE` reads low it starts the disc (state `0E`, [below](#the-mic2-programs-states)).

In MAME the tray takes 1 s to travel and starts closed.

### Sled

The sled has a limit switch (`LIMITSW`) at the inside of the disc. The program finds it in two ways:

- At power-on (`FC2E32`, the state machine in `1546`), it drives the sled inwards with servo command `04` `6000` for 1.5 s, sends `00` `8000`, drives it outwards with `04` `4000` for 150 ms, then stops it with `04` `0000`. It does not look at the switch.
- Before reading a disc (state `0E`, sub-states 3 to 6), it steps RF amplifier register 6 by one every 10 ms until `LIMITSW` changes: up (inwards) while the switch is open, then one step back; or down (outwards) until it opens. So register 6 seems to drive the sled in steps, though why a sled motor would hang off the RF amplifier is not clear.
- Before focusing (state `01`, sub-states 1 to 7), it finds the switch the same way, steps out until it opens, then goes a fixed distance further out: one step for a CD, 10 or 15 (by P87) for a DVD. That is presumably where each lens of the pickup meets the lead-in.

In MAME the sled moves one step per 10 ms while command `04` has bit 14 set (inwards with bit 13), and one step for each count of RF register 6. The switch closes at step 0 and opens again three steps out.

### Spindle

The spindle motor's FG output pulses P90 (INT5) and P94 (TB0IN1). Timer B0 runs from φT16 (6.4 µs at 20 MHz) with `TB0MOD` = `2B`, so each rising edge on TB0IN1 captures the count into `TB0CP1`. The INT5 handler (`FC2BA2`) reads the capture, restarts the timer, and when more than `2F` ticks have passed counts a pulse: it sets `124C` bit 1 and keeps the period in `1276`.

Spin-up (state `02`) drives the spindle with servo command `38` (`12AE`, raised by `0100` every 10 ms up to `1800` for a DVD or `4000` for a CD) until two periods running fall in a window (`FC6C69`, `FC6C83`):

| Disc | Fast limit (ticks) | Slow limit (ticks) |
|---|---|---|
| DVD | `0104` | `016E` (`025E` with `1260` bit 4) |
| CD | `02B5` (`015A` with `1250` bit 1) | `03A5` (`06C5` with `1260` bit 4; `02B5` with `1250` bit 1) |

A DVD turns about two and a half times as fast as a CD at the same radius, so its FG period is the shorter one. That is what settles which disc types are which ([below](#the-mic2-programs-states)).

Then it waits for `SLOCK`. In MAME the spindle is at speed as soon as command `38` is `0100` or more: FG pulses every 2 ms (312 ticks) for a DVD or 5.12 ms (800 ticks) for a CD, `SENSE` is low and `SLOCK` high.

## S5L1454 servo DSP (SIC1)

The S5L1454A (`KS1454X` on the schematic) is a 160-pin chip with two halves: a digital servo for focus, tracking, sled and spindle, and a CD/DVD data processor. The data processor demodulates and corrects what the pickup reads, keeps sectors in its own DRAM (SIC2, 256K × 16 = 4 Mbit) and sends them on. From the schematic:

- **Host port:** `MDAT0-7` on the host's data bus, `MWRB`, `MRDB`, `CSB` (from CS3), `DAB` (from A0), `WAIT` to the host's WAIT, `IRQ`, `RSTB`.
- **Servo:** `FOD`, `TRD`, `SLD`, `SPD` (focus, tracking, sled and spindle drives to the KA3017), `FE`, `TE`, `ENV`, `RFI`, `MIRR`, `FOKB`, `DFCT`, `SENSE`, `FG`.
- **Disc data out to the NUON:** `SDT0-7`, `STROBE`, `DATREQ`, `DATACK`, `DTER`, `TOS`, `WDCK`, `FRSY`. These are the NUON's coded data interface pins.
- `CK27M`, `CK16M` and a 33.8688 MHz crystal (`XI`, `XO`).

### Host port

The host sees two registers: an index at even addresses (`500000`) and data at odd ones (`500001`). After writing an index, the program reads or writes that register's bytes one after another at the data address. 🟢

| Index | Size | Use | |
|---|---|---|---|
| `00`-`9F` | byte | the data processor's registers ([below](#the-data-processor)) | 🟢 |
| `A0`-`BF` | 4 bytes | servo commands `00`-`1F`. Written high byte first: two bytes of data, then two zeros | 🟢 |
| `C0`-`FF` | 4 bytes | servo commands `20`-`5F`: mostly filter coefficients, written in groups of eight when the disc type changes. Bit 15 of a coefficient's data is a read/write flag | 🟢 |
| `D9` | 2 bytes, read | the servo memory word at the address set by command `1E`, high byte first (`SRDcmd`) | 🟢 |
| `D4`-`DF` (some) | 4 bytes | also written as full 32-bit values (`FC2407`), e.g. `DF`, the data PLL's set-up, = `4340F440` or `4342F440` depending on P87 | 🟢 |

The program sends a command with `FC217A`, which waits for [the ready line](#the-ready-line) first, or with `FC226B`, which does not (used for `00` `8000` only). Once the servo has timed out, `FC217A` drops every command but `00`. 🟢

### Servo commands

Each command takes 16 bits of data. Commands `00`-`06` act on the servo straight away and stop a repeated jump; the rest set it up. The names are the data sheet's.

| Command | Name | Data seen | What it does | |
|---|---|---|---|---|
| `00` | STP | `8000`, `C000` | stop. Bit 15 stops the servo, bit 14 also aborts a jump or an automatic adjustment; bits 13 and 12 are a power-save mode and the laser. The program sends `8000` without waiting for ready, between sled moves, after the focus search and whenever it gives up on a disc; `C000` as a disc start begins. In MAME `8000` turns focus off | 🟢 |
| `01` | DDT | `B800`, `F900` | a focus search: the actuator sweeps (bit 14 down, bit 15 manual mode) and the servo keeps the S-curve's peak at servo address `001B`, and flags for the disc (present, dual layer, CD-like) at bank 1 word `0A`. The program samples `RFO` straight after each ([below](#focus-search-and-disc-type)) | 🟢 |
| `02` | FON | `6000`, `E000` | focus on: pulls the lens in to the layer in bit 15 (`6000` layer 0); bit 13, set as the program sends it, stops the servo pulling in again by itself after a drop-out. The program then waits for P13 to go low | 🟢 |
| `03` | TON | `3600`, `B600` | tracking on, bit 15 again the layer. Sent as the disc comes up to speed and after the focus balance search | 🟢 |
| `04` | SLD | `6000`, `4000`, `0000` | sled: bits 14-13 `11` moves it back (inwards), `10` forwards, `00` stops it; bit 15 would home it by itself | 🟢 |
| `05` | JMP | `2064`, `201D`, `A001`, ... | a jump: bit 15 backwards (inwards), bits 14-13 the kind (`01` a tracking jump, `10` a sled move of 8 tracks a count, `11` repeated jumps at a rate in bits 12-10), bits 0-9 the count. The program jumps at most 100 tracks at a time, then waits for the ready line and for `SLOCK` | 🟢 |
| `06`-`0F` | CDS, EME, HDW, INI, MSC, SPD, TMS, OKS, AJK, LES | many | set-up, written at every servo start (`FC1E75`) and when the disc type changes. `0A` and `0C`-`0F` carry a selector in the low 4 bits and 12 bits of value above it, which is why each is written several times running | 🟢 |
| `08` | HDW | `0900`, `0D00` | the hardware set-up, the first command after a reset: bit 8 a 33.9 MHz crystal, bit 11 the pickup type, bit 10 lets focus go free after a defect instead of holding (set in `0D00`, for a CD), bit 14 whether the sled stops at the limit switch or when FG stops. After a reset the program waits until it reads back from servo address `1000`, as the low byte | 🟢 |
| `11` | OFA | `2000`, `A000` | measures the focus offset (`2000`) or the tracking offset (`A000`, bit 15), into servo addresses `1083` and `1085`; bit 13 is the way to move the lens. The program then waits for the ready line | 🟢 |
| `12`-`15` | FBA, TBA, FGA, TGA | `13` `C000`, `14` and `15` `0000` | automatic focus balance, tracking balance, focus gain and tracking gain adjustments. The program sends the last three at the end of spin-up; it does the focus balance itself ([servo memory](#servo-memory)) | 🟢 |
| `17` | EFMC | `C861` (as the long `C861200C`) | the RF slicer and equaliser | 🟢 |
| `18` | FcS | `0100`, `0300` | the value in `125C`, shifted up: `0100` after the servo set-up, `0300` after a disc type's coefficients are loaded and after a set-up that timed out | 🔴 |
| `1A`, `1B` | FLG, SNSC | `0011`, `0000` | flags, and what the `SENSE` pin shows | 🟢 |
| `1C` | DPRW | `0503`, `0603`, ... | writes a drive output directly: the low 4 bits pick it and the 12 bits above are the value. Output 3 is the spindle drive, so the program is driving the spindle by hand ([below](#focus-search-and-disc-type)). Other values read the A/D converter, the status or the track counter | 🟢 |
| `1E` | RamR | an address | sets the servo memory address for `1F` and for reads at `D9` ([servo memory](#servo-memory)) | 🟢 |
| `1F` | RamW | a value | writes the servo memory word there; the address then steps on | 🟢 |
| `20`-`33` | Fxk | | focus filter coefficients | 🟢 |
| `34`-`38` | SPKx | `38`: `0600`, `0800`-`4000` | spindle filter coefficients. The program raises `38` during spin-up ([spindle](#spindle)), and MAME takes `0100` or more as the spindle turning | 🟢 name, 🟡 use |
| `3A`-`3E` | SLKx | | sled filter coefficients | 🟢 |
| `3F` | PLL | `4340F440`, `4342F440` | the data PLL | 🟢 |
| `40`-`4F`, `51`-`53` | Txk, TLk | | tracking filter coefficients | 🟢 |
| `54`-`5F` | MNI, ASKx, EVA, TTKx, FTG, AVk, xGkx | | monitor output, anti-shock, gains | 🟢 |

### Servo memory

The servo keeps its working values in 1024 words of SRAM, in two banks of two 256-word pages. Command `1E`'s data addresses it: bit 12 the bank, bit 8 the page, bits 0-7 the word (bit 15 instead steps on from the last address). So the program's `0000`-`01FF` is bank 0 (gains and limits: `004A` = `FFFD`, `0062` = `7FFF`, ...) and `1000`-`11FF` bank 1. The program reads back:

| Address | What the program does with it | |
|---|---|---|
| `1000` | low byte: the mode last set with command `08` | 🟢 |
| `1083` | the focus offset, after command `11` `2000`: signed, averaged over four readings. The program trims RF amplifier register 5 until it changes sign | 🟢 |
| `1085` | the tracking offset, after `11` `A000`, trimmed with RF register 4 | 🟢 |
| `1008` | written: a gain, lowered by `1000` each time the readings of `1083` spread too far | 🟡 |
| `1088` | written and read back: the focus balance. Spin-up steps it until the average of three readings of `10D7` is within `0100` of a target: `12B2` (the result of the `1083` trim) with bit 15 flipped, less `0C00` for a CD with P87 high | 🟡 |
| `10D7` | read during that search, bit 15 flipped. In MAME it follows `1088`, so the search converges in one step | 🟡 |
| `001B` | the focus S-curve's peak from the last focus search (command `01`), kept in `12B6` | 🟢 |
| `00A9`, `00B9` (`0129`, `0139` for a CD) | read during play into `12A8`/`1298` and `12AA`/`129A` | 🔴 |
| `1093`, `1099`, `10E7` | read during play: signed values, with the same sign-bit flip as `1083` | 🔴 |

The signed values come back in two's complement; the program flips bit 15 to make them offset binary, averages them, and flips it back.

### The ready line

PA0 has to read high five times running before `FC217A` sends a command. If it does not within 1.5 s (`127E` = 1500), the program records error `81` in `11F2` and sets `1258` bit 5, after which only command `00` gets through. After command `11` the program waits until PA0 reads high at least four times in five. So PA0 is most likely the DSP's `IRQ`, low while it is busy. In MAME it always reads high. 🟡

## KS1462 RF amplifier (RIC1)

The host writes the KS1462 over three wires (`FC21DF`): with `STB` high it clocks out 16 bits, high bit first, on `RFCLK`'s rising edges: a register number, then its value. 🟢

| Register | Use | |
|---|---|---|
| `00` | written with `1256`, whose bits the program sets and clears as it goes | 🔴 |
| `01`-`03`, `08`, `0F` | written in groups when the disc type changes (`FC5F29`-`FC70D0`) | 🔴 |
| `04` | trimmed until servo address `1085` crosses zero (in `12BC`) | 🟡 |
| `05` | trimmed until servo address `1083` crosses zero (in `12BD`) | 🟡 |
| `06` | counted up and down to step the sled to `LIMITSW` (in `12BE`) | 🟡 |
| `0A`, `0B` | written together (`FCA7A3`) | 🔴 |
| `10` | `12C7` with bit 3 set during the focus search on decks with P87 high, cleared after | 🔴 |

## The MIC2 program's states

The main loop dispatches on `1540`, with a sub-state in `1542`; a separate machine in `1546` homes the sled at power-on. The 1 ms timer interrupt (`FC01EF`) counts down the timers at `127A`, `127C`, `127E` and `1280`, watches `LIMITSW` and `SLOCK`, and runs the Sally link.

```mermaid
flowchart TD
    P["Power-on: tray closes<br/>(1542 = 1, 3)"] --> S["Sled home by time<br/>(1546 = 1 ... 7)"]
    S --> R["Servo reset and set-up<br/>(FC1D92: PZ2 low 20 ms, mode 08,<br/>wait for 1000 to read back)"]
    R --> E["1540 = 0E: disc start"]
    E --> L["Sled to LIMITSW<br/>(sub-states 3-7)"]
    L --> O1["Trim RF 5 against 1083<br/>(sub-states 0A-14)"]
    O1 --> O2["Trim RF 4 against 1085<br/>(sub-states 15-1A)"]
    O2 --> F["Focus sweeps, sampling RFO<br/>(sub-states 1E, 1F)"]
    F --> T{"disc type"}
    T -- "none" --> N["1542 = 28: servo reset, try again"]
    T -- "new type" --> E
    T -- "same type" --> U["1540 = 01: sled to the lead-in,<br/>focus on (02), wait for P13 low"]
    U --> V["1540 = 02: spin up (38) until<br/>the FG period is in its window,<br/>wait for SLOCK, tracking (03)"]
    V --> B["Focus balance search<br/>(1088 against 10D7)"]
    B --> D["1540 = 03 (CD): read the TOC<br/>1540 = 04 (DVD): seek to the lead-in,<br/>read the control data"]
    D --> Y["1540 = 05: ready, holding its place;<br/>04 again to seek for the NUON"]
```

The disc type is in `1254`: it starts at `C3` (a two-layer DVD, as reading the control data shows); the others are `43` (a one-layer DVD), `23` (a CD) and `33` (a CD with `1310` bit 7, perhaps a low-reflectivity one). When the focus sweeps find a different type from the one the servo was set up for, the program sets the servo up again for it and starts over. Bit 5 is set for the CD types: it picks mode `0D00`, servo addresses `0129` instead of `00A9`, the slower spindle window and CD values elsewhere. An earlier version of this page had DVD and CD the wrong way round; the spindle speeds settled it. The focus search's reference point depends on the type (`FC4D1D`: `05` for `43`, `16` for `C3`, `27` for `23`, `38` otherwise).

### Focus search and disc type

Sub-state `1E` (`FC3AA3`) first checks that something turns. It reads the resting RF level (A/D channel 3, `RFO`) and fills a table at `1312` with it, then sets the data processor's spindle control (register `16`) to `C8`, a kick. It sets `12AE` to `0500` and every millisecond adds `0100` and writes it to the spindle drive with command `1C`. For up to 500 ms it counts the spindle's FG pulses on INT5: the interrupt (`FC2BA2`) restarts timer B0 on each edge and counts a pulse when the time since the last one is over `2F` ticks. It stops after three pulses and sets register `16` back to `C0` (stop). Then it runs the focus search: command `01` `B800` and a sampling pass (`FC3F1F`), `01` `F900` and another, and it works out the disc type (`FC42B0`, `FC40AF`) into `128C`; zero means no disc.

Each sampling pass reads `RFO` up to 12,500 times, smoothing each reading with the one before, and waits for it to rise `50` (of 1023) above the resting level. From there it keeps 149 samples in the table at `1312`. The type, with P87 high:

- the peak is no more than `50` above rest: no disc;
- otherwise, no more than 10 samples are `8F` above rest: no disc;
- `166A` set (by the first pass, on a peak shaped a certain way): CD (`23`);
- more than `37` samples above `2BC`, or more than 100 samples `8F` above rest: CD (`23`), else DVD (`43`). So a CD's peak is the broader and higher one;
- before those tests, a peak of one particular shape gives `C3`, a two-layer DVD.

`FC40AF` then sets `1310` bit 7 when fewer than 4 samples are `12C` above rest and more than 5 are `5A` above it.

The program samples about every 31 µs. In MAME `RFO` sits at `100` and, when a disc image is loaded, reads `260` from 5 to 6.5 ms after each sweep command, about 48 samples: the program takes that for a DVD. With no image it stays at `100`, and the program reports no disc (`1254` = `00`, status `04 80`).

### Status

The status the host sends to the NUON (Sally request `40`, [see Sally](N501-Memory-Map#sally-nic7)) is built at `FD20A5`:

| Byte | Bit | Set when |
|---|---|---|
| 0 | 7 | `1310` bit 3 set and bit 1 clear |
| 0 | 6 | the tray is fully open (`OPEN` low) |
| 0 | 5 | error `84` happened (cleared when reported) |
| 0 | 4 | the disc is ready and of type `C3` |
| 0 | 3 | the tray is closed (`15C0` bit 5) and the disc is not ready yet |
| 0 | 2 | the disc is ready (`1236` bit 0), except in state `06`, and in `08` unless `125A` bit 0 |
| 0 | 1 | state `06` busy |
| 0 | 0 | state `08`, sub-state `06` |
| 1 | 7 | the tray is closed (`15C0` bit 5) |
| 1 | 6 | ready, and `1240` = `41` |
| 1 | 5 | state `04`, and `1248` bit 0 clear |
| 1 | 2 | `1248` bit 0 |
| 1 | 1 | ready, and `1240` not zero |
| 1 | 0 | ready, and a CD |

Bytes 2-4 are a sector number, high byte first: where the pickup is. 🟡

In MAME the NUON sees `08 80` while the drive comes up (tray closed, no disc yet), `08 A0` while it seeks to the control data, then `04 82` and the sector (`02 F2 7D`) once the disc is ready.

## The data processor

The byte registers `00`-`9F` belong to the S5L1454's data processor. It demodulates what the pickup reads, finds each sector's ID, corrects the data a whole ECC block (16 sectors) at a time, descrambles it, and sends it to the NUON's coded data interface. Its sectors live in the DRAM (SIC2, 4 Mbit = 512 KB). The data sheet documents all of the registers; the tables give the ones the MIC2 program uses, with the values it writes for a DVD.

Registers the host writes:

| Register | Use | Program writes | |
|---|---|---|---|
| `0A` | interrupt enables for `4A`, bit for bit | `F8` (or `80`, `98`) | 🟢 |
| `0B` | interrupt enables for `4B` | `00` | 🟢 |
| `0C` | bits 2-4: one ID interrupt per 1, 2, 4, 8 or 16 sectors; bit 0: reading `4A`/`4B` clears them | `01` | 🟢 |
| `0D` | bit 7 low resets the decoder; bits 3-4 the DRAM size (`00` = 4 Mbit); bits 0-2 the disc type (`100` DVD, `000` CD-DA, `001` Video CD, `010` CD-ROM) | `00`, then `84` | 🟢 |
| `0E`, `0F` | sync detection and the data PLL | `6C`, `F0` | 🟢 |
| `11` | bit 7 descrambling on; bit 6 cancels a transfer; bits 0-3 the sync window. The program sets and clears bit 1 (open the window, so a new sync is caught quickly) around every jump | `0C`/`0E`, `8C`/`8E`, `4C`, `CC` | 🟢 |
| `12` | bit 7 lets sectors into the buffer; bit 6 starts a transfer to the NUON; bit 5 lets error correction run; bit 4 skips a block that will not correct; bits 1-3 the correction (`010` = PI, PO, PI); bit 0 starts a block copy | `04`, `84`, `A4`, `E4`, `24`, `64`, `44` | 🟢 |
| `13`-`16` | the CLV spindle control. `16` bits 0-3 pick its mode: `0000` stop, `1000` kick (full speed up), `1010` brake, `0110` automatic CLV, `1001` CAV | `16` = `C0`, `C8`, `C6` | 🟢 |
| `19` | the transfer: bit 2 a byte every 240 ns (else 480); bit 0 2064-byte sectors (the ID, IEC and CPR_MAI, 2048 bytes of data and the EDC) instead of 2048 | `05` | 🟢 |
| `1A`-`1F` | CD speed, mute and error correction | | 🟢 |
| `20`-`22`, `23` | a DRAM address (21 bits, `20` high) and a byte to write there; the address steps on after each byte (`FD0B61`) | | 🟢 |
| `30`/`31` | the [unit](#the-buffer) buffering starts at | `0000` | 🟢 |
| `32`/`33` | the unit error correction starts at | `0000` | 🟢 |
| `34`/`35` | the unit the transfer starts at | | 🟢 |
| `36`/`37`, `38`/`39` | the fill levels for the over and under interrupts | `0010`, `0090` | 🟢 |
| `3A`/`3B` | how many sectors to send (`FFFF` for no end) | `FFFF`, then `0001` | 🟢 |
| `3C` | how many ECC blocks of the DRAM to keep for the host | `00` | 🟢 |
| `3D`/`3E`, `40`/`41` | the source and target units of a block copy | | 🟢 |
| `42`/`43` | the unit descrambling starts at | `0000` | 🟢 |
| `44`-`46` | test bits; `45` bit 3 sets the pointers' reset values; `46` the transfer handshake's polarities (`00`: active low, data on the strobe's rising edge) | `00`, `08`, `00` | 🟢 |

Registers the host reads:

| Register | Use | |
|---|---|---|
| `4A` | why DSPIRQ fired: bit 7 a sector ID has been read, 6 the sector just descrambled is a DSI (navigation) pack, 5 a sector's transfer is starting, 4 the transfer is complete, 3 an ECC block is corrected, 2 nothing left to send, 1 and 0 the buffer is over or under its fill levels | 🟢 |
| `4B` | bit 7 a CD subcode Q frame has been read, bit 6 a block copy is done | 🟢 |
| `4C` | errors: bit 7 the ID, 6 the DSI pack's EDC, 5 the last two IDs were in sequence, 3 the ECC block did not correct, 2 the sector being sent fails its EDC, 0 the subcode Q fails its CRC | 🟢 |
| `4D`, `4E` | sync status; `4E` bit 6 the spindle is locked | 🟢 |
| `50`-`59` | a CD's subcode Q: control and ADR, track, index, the relative and absolute times in BCD, the CRC | 🟢 |
| `60`-`63` | the ID of the sector being read: `60` the sector information (bit 0 the layer, bits 2-3 the zone: data, lead-in or lead-out), then the sector number, high byte first | 🟢 |
| `64`-`67` | the ID of the sector being sent | 🟢 |
| `70`-`72`, `73` | a DRAM address (`70` high) and the byte there; reading `73` steps the address on, so the program reads several bytes running (`FD0B13`, `FCD4D5`) | 🟢 |
| `80`/`81` | the last unit written | 🟢 |
| `82`/`83` | the first unit of the last corrected ECC block | 🟢 |
| `84`/`85` | the last unit sent | 🟢 |
| `86`/`87` | the unit holding the last DSI pack | 🟢 |
| `88`/`89` | the last unit descrambled | 🟢 |
| `8A`/`8B` | how many sectors are descrambled and not yet sent | 🟢 |
| `94`-`97` | the ID of the last corrected block's first sector | 🟢 |
| `9C`-`9F` | the ID of the last DSI pack | 🟢 |

DSPIRQ reaches INT0 (P56), set up on a falling edge. The data processor holds it low while any bit of `4A` or `4B` is set and enabled in `0A` or `0B`; reading them clears them. The vector at `FFFF28` goes to `FC0187`, which calls `FCDAC0` when `1240` is `80` (reading a DVD) and `FCCEF1` otherwise (a CD's subcode). `FCDAC0` reads `4A` and `4B` and handles each bit: bit 7 at `FCDC91` (reads `4C`, `60`-`63` and `80`-`8B`), bit 3 at `FCDB7F` (reads `4C`, `94`-`97`, `82`/`83`), bit 5 at `FCDEF5` (reads `64`-`67`).

### The buffer

The buffer is counted in sector units: bits 8-9 are a bank of 4 Mbit (the player has one), bits 4-7 an ECC block (0-12), bits 0-3 a sector in it. With one bank the units run `000`-`0CF` and wrap round, 208 sectors. `3FF` means none yet; the transfer's pointer starts at `1FF`. The DRAM holds, for unit n:

| Address | What | |
|---|---|---|
| n × `800` | the 2048 bytes of data | 🟢 |
| `68000` + n × `80` | its PI parity | 🟢 |
| `70000` + n × `100` | its PO parity | 🟢 |
| `7E000` + n × `20` | its ID (4 bytes), IEC (2), CPR_MAI (6) and, at `+10`, EDC (4) | 🟢 |

Sectors go through four steps, each with a start unit the host sets and an end unit it can read:

1. **Buffering** (`12` bit 7): each sector as it is read goes to the next unit from `30`/`31`; `80`/`81` is the last one.
2. **Error correction** (`12` bit 5): once a block's 16 sectors are in, it is corrected and `4A` bit 3 fires, with the block's first unit in `82`/`83` and its first ID in `94`-`97`.
3. **Descrambling** (`11` bit 7): `88`/`89` follows the last unit done.
4. **Transfer** (`12` bit 6): the sectors from `34`/`35` go out, as many as `3A`/`3B` says, with `4A` bit 5 as each starts and bit 4 at the end.

Setting a step's start unit resets its end unit to none.

The program forms a data address as unit × `800` plus an offset (`FD0BFA`). At `FD0E96` it reads bytes 0 and 5 of unit 2's CPR_MAI (`7E046`, `7E04B`), the disc's copy protection information, into `158C` and `158E`.

In MAME the buffer fills from a DVD image (a CHD) at 1x, one sector each 1/676 s while the disc turns and focus is on. Writing starts at the sector whose place in its ECC block matches the start unit's, error correction and descrambling are instant, and transfers take 500 µs a sector. The data is already corrected and descrambled in the image, so nothing is done to it. The sectors sent go nowhere yet: they should reach the NUON's coded data interface (`SDT0-7`, `STROBE`, `DATREQ`, `DATACK`, `TOS`).

### Finding where the pickup is

For a DVD, each sector ID goes into `119A`; after three IDs running (`11EA`, `11E6`, `11E2`, each one more than the last) the program takes it as the current sector in `1264` and sets `1248` bit 5 (`FD0496`).

To reach a target sector (`12FC`), state `04` compares it with `1264` and jumps tracks with servo command `05`, 100 at a time and then fewer. It stops when it is short of the target by little enough (`FCAE1C`: the gap × 10 against `1262` × `126E`) and lets the disc turn up to it, then sets `1248` bit 2.

The ID interrupt also watches for the sector before the one wanted (`12F8`, with `119E` counting on from the last good ID). When it comes round and buffering is armed (`12F4` bit 0), the program sets the start units and turns buffering on (`FCE836`), so the first sector wanted is the first one in.

In MAME a DVD's sectors pass at 676 a second (1x). A jump moves the sector number by the tracks jumped times the sectors in a turn at that radius: the data zone starts at sector `30000` at 24 mm, the track pitch is 0.74 µm, and a sector is 5.15 mm of track. The pickup starts at sector `2D000`, in the lead-in.

### Reading the control data

The first target is sector `2F1EF`, just before the lead-in's control data zone at `2F200`. That zone repeats one 16-sector block: the physical format information, the disc manufacturing information, and 14 reserved sectors. Sub-state `3C` (`FCA39A`) starts buffering there: `FCEDFE` with start `2F200`, end `2F240`, mode `9` (into the buffer, not to the NUON). When `88`/`89` shows the whole block descrambled (`1302`: the number of sectors asked for, less one), it reads from the start of the physical format information:

- byte 0 (book type and version) into `QIZH`;
- byte 2 (layers, track path, layer type) into `1306`;
- the data area's last sector (bytes 9-11) into `1308`;
- the last sector of layer 0 (bytes 13-15) into `130C`.

If the number of layers disagrees with the disc type (`43` for one layer, `C3` for two), it swaps the type and starts the disc again (`FCB378`). Otherwise the disc is ready (`1236` bit 0) and the program goes to state `05`.

A disc image holds only the data zone, from sector `30000`. MAME makes up the physical format information from the image's size: a single-layer DVD-ROM, version 1, 120 mm, the data zone from `30000` to the last sector of the image. The other sectors of the lead-in read as zeros.

### Reading for the NUON

The NUON asks for sectors with Sally command `05`, giving a sector number and a mode. Its first request is mode `5` from `2F200`, the control data again. The program seeks there (state `04`) and starts buffering as above, then:

- at `FCF244` it sets `3A`/`3B` to one sector and `34`/`35` to its unit, and sets and clears `12` bit 6 to send it;
- on each top-of-sector and transfer-complete interrupt it sends the next one the same way;
- when `70` or more sectors are descrambled and not yet sent (the program works this out from `88`/`89` and `84`/`85`), it stops buffering (`FCE136`), jumps back a track and waits in state `05` for room, so the pickup holds its place.

Each sector goes to the NUON's coded data interface ([below](#the-nuons-coded-data-interface)) as 2064 bytes: the 12-byte header (ID, IEC, CPR_MAI), the data, and the EDC (register `19` = `05`). The S5L1454 marks the first byte with `TOS` and sends while the NUON holds `DATREQ`.

`8A`/`8B` counts from the first sector not yet sent to the last one descrambled. A transfer's start unit passes over the sectors before it: the program starts buffering at the start of an ECC block and then sends only the sector it wants, which can be the block's last. MAME first counted every sector descrambled, so a transfer could run past what was buffered and send stale sectors.

In MAME the program does all this, and the NUON reads the disc: Tempest 3000 boots from its image through the BIOS and plays ([below](#reading-a-nuon-disc-in-mame)).

### Reading a CD

For a CD, state `03` reads the TOC from subcode Q instead: the program copies each good frame to `1506`-`150F` (the same 10 bytes Sally's request `43` sends to the NUON) and sets `1248` bit 5. Track `00` with ADR 1 is the lead-in's TOC; ADR 5 the multisession pointers.

The data does not go through the data processor's buffer. On a CD the HAL sets the NUON's coded data interface to I2S mode (configuration `23BFF026`: bit 29, the DVD section bypassed), and the program unmutes the S5L1454's CD output (register `1B` `14` to `10`, bit 2). What comes in is the disc as it is, frame by frame: data sectors whole (2352 bytes) and still scrambled, with each 16-bit word's high byte first (I2S order). The player's CD program on MPE 1 does the CD-ROM decoder's work:

1. it swaps the bytes of each 16-bit word back (`203006D6`);
2. it looks for the 12-byte sync, `00 FF ... FF 00` (`2030085E`);
3. it descrambles the header and the data with the CD-ROM scrambler's sequence (from a table at `20100040`), and takes the header's address (`20100E00`, BCD minutes, seconds and frames);
4. it passes on the sectors from the first one asked for (`20100DFC`) to the last (`20100E04`), and clears its "reading" flag (`20100E98`) there. The flag is set again for each read, and not by MPE 1's own code.

The same program also looks for MPEG start codes (`1BA` packs, `1BB` system headers, `1E0` video, `1C0` audio), for Video CDs. 🟡

In MAME the drive sends each frame's sector while unmuted, 16 bytes at a time as the interface has room. A sector the image holds only the 2048 data bytes of (an ISO image) gets its sync, header (the absolute time, so LBA + 150), EDC and ECC, and is scrambled as it would be on the disc. An audio track's frames go out as they are. The debug monitor's CD-R then boots: the player asks "Play Enhanced Mode", shows the uncertified disc warning, and starts the monitor, which reads its program from the disc.

## Two-layer discs

The enhanced movies are two-layer DVDs (about 8 GB). As MAME has them:

- Layer 1 runs from the outside in (an opposite track path, as is usual): its sector numbers are the complements of layer 0's at the same radius, and its sector IDs have bit 24 set. The physical format information says two layers on opposite paths (byte 2 `31`), the data zone's end on layer 1 and layer 0's end. A disc image does not record where the layer break is, so MAME puts it at half the image, in whole ECC blocks; nothing seen so far depends on where it is.
- Servo command 02 (`FONcmd`) moves the focus to the layer its bit 15 (`LYRX`) names, keeping the radius. 🟢 (the data sheet's layer jump) The MIC2 program looks at layer 1 as it starts the disc (a jump to it and back at about 10 s), and moves between the layers as the player reads.

![Bedazzled's menu in MAME](images/n501u-bedazzled-menu.png) ![Its film, letterboxed](images/n501u-bedazzled-film.png)

Bedazzled boots, shows "Loading NUON Features", and plays its trailers, film and menus with their NUON effects. Its NUON program and data (`/NUON`) are the last files on the disc, at the end of layer 1, so they come from there. Not checked: the film's crossing of the layer break (about 45 minutes in), and the focus search's peak shape for two layers (`C3`), which MAME does not make (how the program comes to use layer 1 without it was not followed).

## The NUON's coded data interface

On the NUON side the sectors arrive at the Aries' coded data interface (CDI), Communication Bus unit `4A` (74). It packs the bytes into 16-byte packets, most significant byte first, and sends them to one MPE. VM Labs' architecture manual documents it, including a section meant for DVD drives that picks out the sectors wanted. The HAL drives it with the packet's info byte:

| Info | First long | What it does | |
|---|---|---|---|
| `80` | – | reads the configuration back, answered with info `80` | 🟢 |
| `90` | the configuration | writes it. The HAL waits for an answer before going on, so MAME answers as for `80` | 🟢 write, 🟡 answer |
| `A0` | register (bits 0-15), bit 31 set for a write | reads or writes one of the DVD section's registers; the second long is the value | 🟢 |
| `C0` | – | aligns the stream to a long | 🟢 |
| `E0` | – | flushes what is left over | 🟢 |

The configuration's fields: bit 0 a soft reset, bit 1 enable, bits 2-4 the stream type, bits 5-11 the MPE to send to, the rest the pins' polarities and modes. The HAL writes `03BBC025` at start-up and before each read, then `03BBC065` (reset, to MPE 3), `03BBC024` and `03BBC026`: a program stream, parallel, synchronous, to MPE 1, enabled. 🟢

The DVD section's registers, as the HAL sets them for a read (`807708CE`-`80770B5E`, called from `8076D7A0`):

| Register | Name | HAL writes | Meaning | |
|---|---|---|---|---|
| `0` | sector | the first sector, e.g. `2F200` | the ID to wait for | 🟢 |
| `1`, `2` | key in | `0`, `0` | CSS keys | 🟢 |
| `3` | command | `2` | read sectors (`1` halts) | 🟢 |
| `4` | control | `1`, `0`, then `4` (or `24`) | bit 0 resets the CSS logic, bit 2 reads on past the first sector, bit 3 passes every sector unfiltered, bit 5 turns descrambling off, bit 7 drops each sector's 12-byte header | 🟢 |
| `8` | post filter | `4` | bytes after the first 2060 to pass on: the EDC | 🟢 |
| `9` | full margin | – | how close to full the FIFO gets before the request line drops | 🟢 |

So the CDI waits for the sector whose ID matches, then passes it and each one after it whole, 2064 bytes. In a program stream each packet's info byte is `00`, or `2n` when byte n of it starts a sector.

MPE 1 takes the packets. Its receive interrupt (in the code it runs during a read, at `20300412`) handles packets from `4A`:

- a packet with info bit 5 set must start a sector: its first long's sector number must be the one expected (`20100EC0`), which then goes up by one. A start arriving part way through a sector is an error;
- the bytes of each sector are counted (`20100F9C`) up to `810` (2064);
- each whole sector is stored, if there is room for 9 more blocks of 256 bytes in its buffer (`20100210`). If not, it stops the read with state 7 (`20100FB8`), and the HAL asks for the rest again later;
- the read is done when the sector after the last one wanted (`20100EC4`) starts to arrive.

MPE 1 tells MPE 3 about each sector it stores. Packets from MPE 0 add to the buffer's free space, so MPE 0 seems to be what empties it. 🟡

MPE 1 writes each sector out to Main Bus SDRAM (`40184000` for the first of a read) with a batch of DMA commands, one per 256 bytes: each command has the `BATCH` flag, and the DMA controller runs the next one on the vector after it. MAME first ran only the first command of a batch, which left most of every sector as it was, and the file system unreadable. 🟢

MAME's CDI FIFO holds 64 bytes, a guess; CSS is not emulated.

## Reading a NUON disc in MAME

![Tempest 3000's title, booted from its disc image in MAME](images/n501u-tempest-title.png) ![Its attract demo](images/n501u-tempest-demo.png)

With a DVD image as a CHD (`chdman createdvd -hs 2048`) on `-cdrom`, `n501u` boots Tempest 3000 through the drive, the HAL and the BIOS: the Samsung screen, the NUON logo at about 35 s, then the game's title and attract demo at about 75 s. No warning screen appears. The Interactive Sampler asks whether to play in enhanced mode ([below](#how-the-player-starts-a-disc)), then loads its NUON program (by about 67 s), which shows its own "Loading" screen and plays its intro and menu through the player's [MPEG decoder](N501-Memory-Map#mpeg-video) from about 77 s.

Three fixes got it there:

1. the KS24C021 EEPROM on the NUON's [serial peripheral bus](N501-Memory-Map#serial-peripheral-bus), so the player reads its settings;
2. batched DMA, so MPE 1 writes out whole sectors ([above](#the-nuons-coded-data-interface));
3. the S5L1454's count of sectors ready to send ([reading for the NUON](#reading-for-the-nuon)).

Before them both discs stopped at "This disc cannot be played": the player could not read the file system, so it took the disc for an unknown one.

On the way, the presentation engine reads lead-in sector `2F202` (at `805B2CA2`) and checks it: that sector of each control data block holds a CSS disc's key block, and the check decrypts and compares 5-byte keys. Neither disc here is CSS-protected (no scrambled packs in the Sampler), so the sector is empty, as MAME gives it.

### Reading sectors on the player

To compare, a program run from the debug monitor can ask the BIOS for raw sectors. `_MediaRead` (BIOS call 93) takes physical sector numbers: the BIOS itself reads `2F200` with its DVD handle `80781EDC` and mode `MCB_END` (`40000000`). Under the monitor, which boots from a CD-R, the DVD driver is not set up: its request queue (`807B8660`) is empty until `_MediaOpen(MEDIA_DVD, "", 0, &size)` runs the driver's set-up (`80795F1A`). `_DiskEject` and `_DiskRetract` (calls 135 and 136) swap discs under program control. With a DVD in after a swap, though, the set-up waits for the HAL to identify the disc (`80796D5A`, HAL `80006338`, then its busy flag `80777650`) and never comes back, and the debug link stops with it; without the set-up a read fails after 5 s. So reading a pressed disc this way does not work yet. A player left with its tray open turns itself off after a few minutes.

## How the player starts a disc

Once the disc is mounted, the player program (`target`, in the flash) reads the first 64 bytes of `/udf/NUON/nuon.run` (`80013AFC`). They are the "Bles" header: `Bles`, version `0001`, then at byte 6 the kind of disc, 0 for a game and 1 for a NUON enhanced movie (a DVD-Video with a NUON program alongside, as the Interactive Sampler is).

- **A game** (header right, byte 6 = 0) prints "NUON Game Disc" and boots `nuon.run` straight away (`800141BC`). A header that is not right prints "Unauthenticated NUON Game Disc" and boots it the same way. Nothing else is checked here, and Tempest 3000 boots this way in MAME.
- **An enhanced movie** (byte 6 = 1) runs the player's UI script `hybridPrompt.bbo`. It brings up "Play Enhanced Mode No / Yes" over the start-up screen, and the player waits (`800EBD00` = 1) for the answer. The script hands the answer back with the player's `SetChallengeResult` command (`8001D450`, in the table of named commands at `800DA700` that the scripts call). In MAME, pressing A goes on to the NUON logo and reads the whole of `nuon.run`.

![The Interactive Sampler's prompt in MAME](images/n501u-sampler-prompt.png)

The same `SetChallengeResult` command answers the player's other "password challenge", `pwChallenge.bbo`: it shows `pw_Challenge.npg` and checks what is entered against the player's parental lock password (setting `psPassword`). Neither goes to the drive. The drive's program has no part in deciding which discs play, so MAME needs nothing extra for it.
