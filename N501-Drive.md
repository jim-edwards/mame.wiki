How the DVD-N501's drive works, as the MAME model needs it: the host CPU's connections to the deck, the KS1454 servo DSP, the KS1462 RF amplifier, and what the MIC2 program does with them.

None of these chips' registers are documented anywhere we have found. Samsung's 161-page S5L1454A data sheet exists, but none of the sites that list it would serve it. Everything here comes from three places: the service manual's servo schematic (page 9-3), disassembly of the MIC2 program (`dvd-n501_xaa_ver1.2.mic2`, loaded at `FC0000`), and running that program in MAME and watching what it does. Addresses in the MIC2 program are given as `FCxxxx`; RAM variables are 4-digit addresses (`1540`).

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

## KS1454 servo DSP (SIC1)

The S5L1454A (`KS1454X` on the schematic) is a 160-pin servo controller and CD/DVD data processor with its own DRAM (SIC2, 256K × 16). From the schematic:

- **Host port:** `MDAT0-7` on the host's data bus, `MWRB`, `MRDB`, `CSB` (from CS3), `DAB` (from A0), `WAIT` to the host's WAIT, `IRQ`, `RSTB`.
- **Servo:** `FOD`, `TRD`, `SLD`, `SPD` (focus, tracking, sled and spindle drives to the KA3017), `FE`, `TE`, `ENV`, `RFI`, `MIRR`, `FOKB`, `DFCT`, `SENSE`, `FG`.
- **Disc data out to the NUON:** `SDT0-7`, `STROBE`, `DATREQ`, `DATACK`, `DTER`, `TOS`, `WDCK`, `FRSY`. These are the NUON's coded data interface pins.
- `CK27M`, `CK16M` and a 33.8688 MHz crystal (`XI`, `XO`).

### Host port

The host sees two registers: an index at even addresses (`500000`) and data at odd ones (`500001`). After writing an index, the program reads or writes that register's bytes one after another at the data address. 🟢

| Index | Size | Use | |
|---|---|---|---|
| `00`-`9F` | byte | the data processor's registers ([below](#the-data-processor)) | 🟡 |
| `A0`-`BF` | 4 bytes | servo commands `00`-`1F`. Written high byte first: two bytes of data, then two zeros | 🟢 |
| `C0`-`FF` | 4 bytes | servo commands `20`-`5F`: filter coefficients, mostly near `7FFF` or `8000`, written in groups of eight when the disc type changes | 🟡 |
| `D9` | 2 bytes, read | the servo memory word at the address set by command `1E`, high byte first. Commands never use `D9` (no command `39` is ever written) | 🟢 |
| `D4`-`DF` (some) | 4 bytes | also written as full 32-bit values (`FC2407`), e.g. `DF` = `4340F440` or `4342F440` depending on P87 | 🟡 |

The program sends a command with `FC217A`, which waits for [the ready line](#the-ready-line) first, or with `FC226B`, which does not (used for `00` `8000` only). Once the servo has timed out, `FC217A` drops every command but `00`. 🟢

### Servo commands

| Command | Data seen | Use | |
|---|---|---|---|
| `00` | `8000`, `C000` | `8000` without waiting for ready, between sled moves, after the focus search and whenever the program gives up on a disc; `C000` as a disc start begins. In MAME `8000` turns command `02` off | 🔴 |
| `01` | `B800`, `F900` | focus sweeps: the program samples `RFO` straight after each ([below](#focus-search-and-disc-type)) | 🟡 |
| `02` | `E000`, `6000` | focus servo on (`6000` for a DVD); the program then waits for P13 to go low | 🟡 |
| `05` | `2064`, `201D`, `A001`, ... | a track jump: bits 0-7 the number of tracks, at most 100; `2000` outwards, `A000` inwards. The program waits for the ready line, then for `SLOCK` | 🟡 |
| `03` | `B600` | sent as the disc comes up to speed, and again after the focus balance search; probably tracking on | 🔴 |
| `04` | `6000`, `4000`, `0000` | sled drive: `6000` in, `4000` out, `0000` stop | 🟡 |
| `08` | `0900`, `0D00` | the mode. After a reset the program writes it and waits until it reads back from servo address `1000`, as the low byte. `0900` for a DVD, `0D00` for a CD (`1254` bit 5 set) | 🟢 |
| `09`-`0F`, `1A`, `1B` | many | set-up values written at every servo start (`FC1E75`) and when the disc type changes. Command `0C`, `0D`, `0E` and `0F` are each written several times running with different data, so they are probably an indexed table | 🔴 |
| `11` | `2000`, `A000` | starts a measurement: `2000` for servo address `1083`, `A000` for `1085`. The program then waits for the ready line | 🟡 |
| `13`, `14`, `15` | `C000`, `0000`, `0000` | during the calibrations at the end of spin-up | 🔴 |
| `17` | `C861` (as the long `C861200C`) | written once per disc start | 🔴 |
| `18` | `0100`, `0300` | the value in `125C`, shifted up: `0100` after the servo set-up, `0300` after a disc type's coefficients are loaded and after a set-up that timed out | 🔴 |
| `1C` | `0503`, `0603`, ... | the focus actuator's position during the focus search: bits 4-15 from `12AE`, inverted when `124C` bit 3 is set; the low nibble is always 3 | 🟡 |
| `1E` | an address | sets the servo memory address for `1F` and for reads at `D9` | 🟢 |
| `1F` | a value | writes the servo memory word at that address | 🟢 |
| `20`-`5F` | coefficients | eight-word groups: `20`-`27`, `28`-`2F`, `40`-`47`, `48`-`4F` (each starting `8000`), `30`-`3E`, `50`-`5F` | 🟡 |
| `33` | `045B`, `0A79`, ... | a coefficient the program also changes during calibration | 🔴 |
| `38` | `0600`, `0800`-`4000` | spindle drive ([spindle](#spindle)) | 🟡 |

### Servo memory

Commands `1E` and `1F` write words into what looks like two areas, `0000`-`01FF` (gains and limits: `004A` = `FFFD`, `0062` = `7FFF`, ...) and `1000`-`10FF` (the servo's working values). The program reads back:

| Address | What the program does with it | |
|---|---|---|
| `1000` | low byte: the mode last set with command `08` | 🟢 |
| `1083` | after command `11` `2000`: a signed offset, averaged over four readings. The program trims RF amplifier register 5 until it changes sign | 🟡 |
| `1085` | after `11` `A000`: the same, trimmed with RF register 4 | 🟡 |
| `1008` | written: a gain, lowered by `1000` each time the readings of `1083` spread too far | 🟡 |
| `1088` | written and read back: the focus balance. Spin-up steps it until the average of three readings of `10D7` is within `0100` of a target: `12B2` (the result of the `1083` trim) with bit 15 flipped, less `0C00` for a CD with P87 high | 🟡 |
| `10D7` | read during that search, bit 15 flipped. In MAME it follows `1088`, so the search converges in one step | 🟡 |
| `001B` | read once the disc type is settled, kept in `12B6` | 🔴 |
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
```

The disc type is in `1254`: it starts at `C3` (meaning not known yet); the others are `43` (a DVD), `23` (a CD) and `33` (a CD with `1310` bit 7, perhaps a low-reflectivity one). When the focus sweeps find a different type from the one the servo was set up for, the program sets the servo up again for it and starts over. Bit 5 is set for the CD types: it picks mode `0D00`, servo addresses `0129` instead of `00A9`, the slower spindle window and CD values elsewhere. `C3` and `43` both lack bit 5, so `C3` is a DVD of some kind too. An earlier version of this page had DVD and CD the wrong way round; the spindle speeds settled it. The focus search's reference point depends on the type (`FC4D1D`: `05` for `43`, `16` for `C3`, `27` for `23`, `38` otherwise).

### Focus search and disc type

Sub-state `1E` (`FC3AA3`) reads the resting RF level (A/D channel 3, `RFO`) and fills a table at `1312` with it, sets `12AE` to `0500`, writes DSP byte register `16` = `C8`, and ramps the focus actuator: every millisecond it adds `0100` to `12AE` and sends it with command `1C`. For 500 ms it counts pulses on the INT5 line: the interrupt (`FC2BA2`) restarts timer B0 on each edge and counts a pulse when the time since the last one is over `2F` ticks. It stops early after three pulses, and writes register `16` = `C0`. Then it sends command `01` `B800` and samples (`FC3F1F`), sends `01` `F900` and samples again, and works out the disc type (`FC42B0`, `FC40AF`) into `128C`; zero means no disc.

Each sampling pass reads `RFO` up to 12,500 times, smoothing each reading with the one before, and waits for it to rise `50` (of 1023) above the resting level. From there it keeps 149 samples in the table at `1312`. The type, with P87 high:

- the peak is no more than `50` above rest: no disc;
- otherwise, no more than 10 samples are `8F` above rest: no disc;
- `166A` set (by the first pass, on a peak shaped a certain way): CD (`23`);
- more than `37` samples above `2BC`, or more than 100 samples `8F` above rest: CD (`23`), else DVD (`43`). So a CD's peak is the broader and higher one;
- before those tests, a peak of one particular shape gives `C3`, the type the program starts with; what disc that is, is not known yet.

`FC40AF` then sets `1310` bit 7 when fewer than 4 samples are `12C` above rest and more than 5 are `5A` above it.

The program samples about every 31 µs. In MAME `RFO` sits at `100` and reads `260` from 5 to 6.5 ms after each sweep command, about 48 samples: the program takes that for a DVD.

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

In MAME the NUON sees `08 80` while the drive comes up: tray closed, no disc yet.

## The data processor

The byte registers at `00`-`9F` belong to the S5L1454's data processor: sector headers, CD subcode, the buffer in its DRAM (SIC2, 512 KB) and the output to the NUON. What the MIC2 program does with them so far:

| Register | Use | |
|---|---|---|
| `0A`-`1F`, `44`-`46` | set-up, written at each disc start (`FCD8A1`-`FCDABB` for one type, `FCD570`-`FCD6D1` for another); `0D` is written `00` then `80` first, like a reset. `11` is written `0E` then `0C` often during reading, `12` = `04`, `16` = `C0`/`C6`/`C8` as the spindle and focus change | 🔴 |
| `20`-`22`, `23` | a buffer address (`20` high byte) and a byte to write there (`FD0B61`) | 🟡 |
| `4A`, `4B` | why DSPIRQ fired. `4A` bit 7: a DVD sector ID has been read; bits 3-6 start other handlers. `4B` bit 7: a CD subcode Q frame has been read; bit 6 clears `12EC` bit 0. The program reads both at the start of each interrupt; in MAME reading clears them | 🟡 |
| `4C` | the ID's status: bit 7 an error, after which the ID is ignored. For a CD's Q, bit 0 set means a bad frame | 🟡 |
| `50`-`59` | a CD's subcode Q: control and ADR, track, index, the relative and absolute times in BCD | 🟡 |
| `60`-`63` | a DVD's sector ID: `60` bit 0 (the layer), then the sector number, high byte first | 🟡 |
| `70`-`72`, `73` | a buffer address (`70` high byte) and the byte there; reading `73` steps the address on, so the program reads several bytes running (`FD0B13`, `FCD4D5`) | 🟡 |
| `80`-`8B` | the buffer's counters and pointers, read at every DVD sector ID. `88`-`89` read `03FF` when the buffer holds nothing useful | 🔴 |

DSPIRQ reaches INT0 (P56), set up on a falling edge: the vector at `FFFF28` goes to `FC0187`, which calls `FCDAC0` when `1240` is `80` (reading a DVD) and `FCCEF1` otherwise (a CD's subcode).

The buffer holds 2 KB sectors: the program forms an address as block × `800` plus an offset (`FD0BFA`), and reads some bytes of its own at `7E006` and `7E00B` (block `FC`).

### Finding where the pickup is

For a DVD, each sector ID goes into `119A`; after three IDs running (`11EA`, `11E6`, `11E2`, each one more than the last) the program takes it as the current sector in `1264` and sets `1248` bit 5 (`FD0496`).

To reach a target sector (`12FC`), state `04` compares it with `1264` and jumps tracks with servo command `05`, 100 at a time and then fewer. It stops when it is short of the target by little enough (`FCAE1C`: the gap × 10 against `1262` × `126E`) and lets the disc turn up to it, then sets `1248` bit 2.

In MAME a DVD's sectors pass at 676 a second (1x), each with a DSPIRQ, `4A` bit 7 and its number in `60`-`63`. A jump moves the sector number by the tracks jumped times the sectors in a turn at that radius: the data zone starts at sector `30000` at 24 mm, the track pitch is 0.74 µm, and a sector is 5.15 mm of track. The pickup starts at sector `2D000`, in the lead-in.

### Reading the control data

The first target is sector `2F1EF`, just before the lead-in's control data zone at `2F200`. When it gets there (sub-state `3C`, `FCA39A`), the program reads the first bytes of the physical format information from the buffer: byte 0 (book type and version) into `QIZH`, byte 2 (layers and track path) into `1306`, and two 3-byte sector numbers: the data area's last sector (bytes 9-11) into `1308`, and the last sector of layer 0 (bytes 13-15) into `130C`. From these it picks the disc type again, or when the buffer holds nothing yet it starts buffering: `FCEDFE` with start `2F200`, end `2F240`, mode `9`. Its set-up of the buffering (`FCF053`, `FCF089`, `FCF0A9`) is the next thing to map; until the buffer is modelled, the program keeps reading the disc from there.

For a CD, state `03` reads the TOC from subcode Q instead: the program copies each good frame to `1506`-`150F` (the same 10 bytes Sally's request `43` sends to the NUON) and sets `1248` bit 5. Track `00` with ADR 1 is the lead-in's TOC; ADR 5 the multisession pointers.
