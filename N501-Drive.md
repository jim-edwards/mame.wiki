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
| P13 | `LIMITSW` | the sled's inner limit switch, high at the limit | 🟡 |
| P53 | – | tray motor, open | 🟢 |
| P54 | – | tray motor, close (both low: stop) | 🟢 |
| P83 | `RFDATA` | serial data to the RF amplifier | 🟢 |
| P84 | `STB` | high for the whole of a write to the RF amplifier | 🟢 |
| P85 | `RFCLK` | serial clock to the RF amplifier, data taken on its rising edge | 🟢 |
| PZ2 | `RFRST` | resets the DSP (and the RF amplifier) while low; the program holds it low for 20 ms | 🟡 |
| PA0 | – | through a 100 Ω resistor: the servo's ready line. See [the servo's ready line](#the-ready-line) | 🟡 |
| PA1/AN0 | `SENSE` | from the DSP's `SENSE` pin (102) | 🟢 |
| PA2/AN1 | `SLOCK` | spindle lock; the 1 ms timer counts how long it stays low | 🟢 |
| PA3/AN2 | `MIRR_O` | the mirror signal (track crossings) | 🟢 |
| PA4/AN3 | `RFO` | the RF level. The focus search samples it with the A/D converter | 🟢 |
| P90/INT5, P94/TB0IN0 | – | one line on both pins: each edge interrupts, and timer B0 captures the time since the last one. See [the focus search](#focus-search-and-disc-type) | 🟡 |
| CS3, A0, `RD`, `WR`, `WAIT` | `DSPCS`, `DAB`, `DSPWAIT` | the DSP's host port | 🟢 |

### Tray

The tray has a switch at each end and a DC motor. To close it, the program clears P53, sets P54, and waits for `CLOSE` to go low, for at most 600 ms; to open it, the other way round with `OPEN`. Both motor bits low stops the motor. At power-on the program closes the tray first. Once `CLOSE` reads low it starts the disc (state `0E`, [below](#the-mic2-programs-states)).

In MAME the tray takes 1 s to travel and starts closed.

### Sled

The sled has a limit switch (`LIMITSW`) at the inside of the disc. The program finds it in two ways:

- At power-on (`FC2E32`, the state machine in `1546`), it drives the sled inwards with servo command `04` `6000` for 1.5 s, sends `00` `8000`, drives it outwards with `04` `4000` for 150 ms, then stops it with `04` `0000`. It does not look at the switch.
- Before reading a disc (state `0E`, sub-states 3 to 6), it steps RF amplifier register 6 by one every 10 ms until `LIMITSW` changes: down while the switch is open, then up until it opens again. That moves the sled in and out, so register 6 seems to drive it in steps, but why a sled motor would hang off the RF amplifier is not clear.

In MAME the sled moves one step per 10 ms while command `04` has bit 14 set (inwards with bit 13), and one step for each count of RF register 6. `LIMITSW` reads high at step 0.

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
| `00`-`9F` | byte | the data processor's registers (written at disc start-up, `FCD8A1`-`FCDABB`; not yet mapped) | 🔴 |
| `A0`-`BF` | 4 bytes | servo commands `00`-`1F`. Written high byte first: two bytes of data, then two zeros | 🟢 |
| `C0`-`FF` | 4 bytes | servo commands `20`-`5F`: filter coefficients, mostly near `7FFF` or `8000`, written in groups of eight when the disc type changes | 🟡 |
| `D9` | 2 bytes, read | the servo memory word at the address set by command `1E`, high byte first. Commands never use `D9` (no command `39` is ever written) | 🟢 |
| `D4`-`DF` (some) | 4 bytes | also written as full 32-bit values (`FC2407`), e.g. `DF` = `4340F440` or `4342F440` depending on P87 | 🟡 |

The program sends a command with `FC217A`, which waits for [the ready line](#the-ready-line) first, or with `FC226B`, which does not (used for `00` `8000` only). Once the servo has timed out, `FC217A` drops every command but `00`. 🟢

### Servo commands

| Command | Data seen | Use | |
|---|---|---|---|
| `00` | `8000`, `C000` | `8000` without waiting for ready, between sled moves and after the focus search; `C000` as a disc start begins | 🔴 |
| `01` | `B800`, `F900` | `B800` when the focus ramp ends, `F900` as the program looks at what it found | 🔴 |
| `04` | `6000`, `4000`, `0000` | sled drive: `6000` in, `4000` out, `0000` stop | 🟡 |
| `08` | `0900`, `0D00` | the mode. After a reset the program writes it and waits until it reads back from servo address `1000`, as the low byte. `0D00` is used when `1254` bit 5 is set (DVD) | 🟢 |
| `09`-`0F`, `1A`, `1B` | many | set-up values written at every servo start (`FC1E75`) and when the disc type changes. Command `0C`, `0D`, `0E` and `0F` are each written several times running with different data, so they are probably an indexed table | 🔴 |
| `11` | `2000`, `A000` | starts a measurement: `2000` for servo address `1083`, `A000` for `1085`. The program then waits for the ready line | 🟡 |
| `17` | `C861` (as the long `C861200C`) | written once per disc start | 🔴 |
| `18` | `0100`, `0300` | the value in `125C`, shifted up: `0100` after the servo set-up, `0300` after a disc type's coefficients are loaded and after a set-up that timed out | 🔴 |
| `1C` | `0503`, `0603`, ... | the focus actuator's position during the focus search: bits 4-15 from `12AE`, inverted when `124C` bit 3 is set; the low nibble is always 3 | 🟡 |
| `1E` | an address | sets the servo memory address for `1F` and for reads at `D9` | 🟢 |
| `1F` | a value | writes the servo memory word at that address | 🟢 |
| `20`-`5F` | coefficients | eight-word groups: `20`-`27`, `28`-`2F`, `40`-`47`, `48`-`4F` (each starting `8000`), `30`-`3E`, `50`-`5F` | 🟡 |

### Servo memory

Commands `1E` and `1F` write words into what looks like two areas, `0000`-`01FF` (gains and limits: `004A` = `FFFD`, `0062` = `7FFF`, ...) and `1000`-`10FF` (the servo's working values). The program reads back:

| Address | What the program does with it | |
|---|---|---|
| `1000` | low byte: the mode last set with command `08` | 🟢 |
| `1083` | after command `11` `2000`: a signed offset, averaged over four readings. The program trims RF amplifier register 5 until it changes sign | 🟡 |
| `1085` | after `11` `A000`: the same, trimmed with RF register 4 | 🟡 |
| `1008` | written: a gain, lowered by `1000` each time the readings of `1083` spread too far | 🟡 |
| `001B` | read once the disc type is settled, kept in `12B6` | 🔴 |
| `00A9`, `00B9` (`0129`, `0139` for DVD) | read during play into `12A8`/`1298` and `12AA`/`129A` | 🔴 |
| `1093`, `1099`, `10D7`, `10E7` | read during play: signed values, with the same sign-bit flip as `1083` | 🔴 |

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
    O2 --> F["Focus search, sampling RFO<br/>(sub-state 1E)"]
    F --> T{"disc type found?"}
    T -- yes --> D["1542 = 20: start that type"]
    T -- no --> N["1542 = 28: servo reset, try again"]
```

The disc type is in `1254`: it starts at `C3`; the others tried are `43`, `23` and `33`. Bit 5 is set for the DVD types: it picks mode `0D00`, the DVD servo addresses (`0129` instead of `00A9`) and DVD values elsewhere. The focus search's reference point depends on the type (`FC4D1D`: `05` for `43`, `16` for `C3`, `27` for `23`, `38` otherwise).

### Focus search and disc type

Sub-state `1E` (`FC3AA3`) reads the resting RF level (A/D channel 3, `RFO`) and fills a table at `1312` with it, sets `12AE` to `0500`, writes DSP byte register `16` = `C8`, and ramps the focus actuator: every millisecond it adds `0100` to `12AE` and sends it with command `1C`. For 500 ms it counts pulses on the INT5 line: the interrupt (`FC2BA2`) restarts timer B0 on each edge and counts a pulse when the time since the last one is over `2F` ticks. It stops early after three pulses, and writes register `16` = `C0`. Then `FC3F1F`, `FC42B0` and `FC40AF` work out the disc type from what was seen into `128C`; zero means no disc.

This is where MAME stops for now: nothing pulses INT5 and `RFO` stays flat, so the program finds no disc and starts again. The next step is a model of the pickup: RF level and focus pulses as the lens passes a disc's surfaces.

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
| 1 | 0 | ready, and a DVD |

In MAME the NUON now sees `08 80`: tray closed, no disc yet.
