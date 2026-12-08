The Samsung DVD-N501's memory map: what is known, what is inferred, and what is still to be mapped.

The NUON chip's own map comes from VM Labs' *NUON architecture manual* (revision 26), the board from Guru's notes in [`src/mame/samsung/dvd-n5xx.cpp`](https://github.com/jim-edwards/mame/blob/nuon-dev/src/mame/samsung/dvd-n5xx.cpp), and the firmware layout from the official firmware update disc. The MAME driver's header carries the same map in text form.

| | Meaning |
|---|---|
| 🟢 **Known** | Documented by VM Labs, or read from the firmware or a dump |
| 🟡 **Inferred** | Follows from how the firmware uses it; not yet confirmed on hardware |
| 🔴 **Unknown** | Still to be mapped (see [Gaps to map next](#gaps-to-map-next)) |
| ⚪ **Not emulated** | Known part, no MAME model yet (chip table only) |

## The board

![DVD-N501 main board block diagram](images/n501-board.svg)

Two processors share the work:

- **NUON** (NIC1, Aries 2.1): runs the BIOS, Samsung's player application, the MPEG/AC-3 decoder (VM Labs' Presentation Engine), the menus and NUON games. It drives video, audio and the controller ports.
- **TMP91C219F** (MIC1): a TLCS-900 microcontroller with its own 256 KB flash. It presumably runs the drive through the S5L1454 servo DSP. How it talks to the NUON is one of the open questions.

### Chips in MAME

| Chip | Job | In MAME | |
|---|---|---|---|
| NUON Aries 2.1 (NIC1) | everything | `NUON_ARIES2`: memory maps and registers, no instructions yet | 🟡 |
| KS24C021 (NIC5) | player settings | `I2C_24C02` with the dumped contents; not connected. The NUON's Serial Peripheral Bus (I2C, GPIO 2 and 3) is the likely host | 🟡 |
| SAA7128H (VIC1) | CCIR 656 to analogue video, set up over I2C | not emulated. The screen uses CCIR 601 NTSC timing: 13.5 MHz, 858 × 525, 720 × 480 visible | 🟡 |
| AK4382A | stereo I2S DAC | not emulated; the speakers are stereo to match | 🟡 |
| PLL1700E (NIC13) | audio clocks from the NUON's 27 MHz | not emulated | ⚪ |
| MM1540A | analogue video driver | nothing to emulate | – |
| TMP91C219F (MIC1) | host CPU | `TMP91C219`, written for this from Toshiba's data sheet: ports, interrupts, micro DMA, timers, serial channel, A/D converter, watchdog. Runs the MIC2 program | 🟡 |
| uPD78F0233 (FIC1) | front panel, remote, VFD | a uPD78053 stands in; its flash is not dumped | 🔴 |
| KS999F, S5L1462A, S5L1454A | glue, RF, servo DSP | not emulated | ⚪ |

## NUON address space

![NUON address space on the DVD-N501](images/nuon-address-space.svg)

An MPE can only execute from its own local memory. Everything else is reached by DMA, over one of two buses:

| Address | Size | Bus | Architecture | On the N501 | |
|---|---|---|---|---|---|
| `20000000`-`2FFFFFFF` | 32 × 8 MB | both | MPE local memory | MPEs 0-3 at `20000000`, `20800000`, `21000000`, `21800000` | 🟢 |
| `40000000`-`7FFFFFFF` | 1 GB | Main | Main Bus DRAM (media) | SDRAM, 8 MB at `40000000`-`407FFFFF` | 🟡 |
| `80000000`-`8FFFFFFF` | 256 MB | Other | System Bus DRAM | SDRAM, 8 MB at `80000000`-`807FFFFF` | 🟡 |
| `90000000`-`9FFFFFFF` | 256 MB | Other | System ROM / SRAM 0 | nothing known | 🔴 |
| `A0000000`-`AFFFFFFF` | 256 MB | Other | System ROM / SRAM 1 | nothing known | 🔴 |
| `F0000000`-`F0FFFFFF` | 16 MB | Other | ROM bus | NIC11 flash, 2 MB at `F0000000`-`F01FFFFF` | 🟢 |
| `FFF00000`-`FFFFFFFF` | 1 MB | Other | Other Bus IO | contents undocumented | 🔴 |

Everything else is reserved. Why the SDRAM rows are only inferred: the board has two 8 MB SDRAM chips (NIC2, NIC12), the BIOS runs from `80785000` and the player's frame buffers sit up to `4071C000` and beyond, so each bus most likely gets one chip. Which chip is which, the bus widths, and whether the space above 8 MB mirrors are not confirmed.

### Units on the Communication Bus

The MPEs program the rest of the chip with 128-bit packets on the Communication Bus, not with memory-mapped registers. The ids:

| Id | Unit | Id | Unit |
|---|---|---|---|
| 0-63 | MPEs (logical ids; MPE *n* is *n* at power on) | 70 (`$46`) | ROM bus interface |
| 65 (`$41`) | Video output (VDG) | 71 (`$47`) | DMA controller |
| 66 (`$42`) | Video input | 72 (`$48`) | External host |
| 67 (`$43`) | Audio interface | 73 (`$49`) | BDU (MPEG bitstream decoder) |
| 68 (`$44`) | Debug controller (watchdog, debug DMA) | 74 (`$4A`) | Coded data interface (disc data) |
| 69 (`$45`) | Miscellaneous IO (timers, controller ports, system bus setup) | 75 (`$4B`) | Serial peripheral bus |

## MPE local memory

![MPE local memory map](images/mpe-local-memory.svg)

Every MPE sees its own memory at `20000000`, as if it were MPE 0. Other MPEs, and DMA, see MPE *n*'s memory at `20000000 + n × 00800000`.

| Address | Name | MPE 0 | MPE 1 | MPE 2 | MPE 3 | |
|---|---|---|---|---|---|---|
| `20000000` | `dtrom` data ROM | 16 KB | – | – | – | 🔴 not dumped |
| `20100000` | `dtram` data RAM | 8 KB | 4 KB | 4 KB | 4 KB | 🟢 |
| `20200000` | `irom` instruction ROM | ? | ? | ? | ? | 🔴 not dumped |
| `20300000` | `iram` instruction RAM | 8 KB | 4 KB | 4 KB | 4 KB | 🟢 |
| `20400000` | `dtags` data cache tags | 1 KB | – | – | 512 B | 🟢 |
| `20480000` | `itags` instruction cache tags | 1 KB | – | – | 512 B | 🟢 |
| `20500000` | `ctlreg` control registers | 256 slots, one per 16 bytes, up to `20500FF0` | | | | 🟢 |

MPE 0's data ROM holds lookup tables: reciprocal at `+0000`, sine at `+0200`, reciprocal square root at `+0604`, AC-3 tables at `+0940` and MPEG audio tables at `+2FF0`.

## Boot flash (NIC11)

![N501 flash layout](images/n501-flash.svg)

The NUON boots from the 2 MB AT49BV1614 flash on its ROM bus. This layout is from the firmware update release (BIOS 1.3.52); the `ver1.2` dump in MAME's set is an older release whose layout may differ.

```mermaid
flowchart LR
    R([Reset]) --> I["Instruction ROM<br/>(not dumped)"]
    I -. "copies the start of the flash<br/>into IRAM (guess)" .-> S["F0000000<br/>boot stub"]
    S --> D["F0000800<br/>SDRAM and clocks"]
    D --> L["F0004200 loader<br/>jump table to 80000000<br/>BIOS to 80785000"]
    L --> B["BIOS 1.3.52"]
    B --> H["hal (F0040000)<br/>Samsung HAL"]
    B --> T["target (F00B0000)<br/>player application"]
    T -- LoadPE --> P["pe (F0060000)<br/>Presentation Engine"]
    classDef unknown stroke:#cf222e,stroke-dasharray:5 3,fill:#ffebe9;
    class I unknown;
```

## Host CPU (MIC1)

![TMP91C219F memory map](images/host-cpu-map.svg)

The TMP91C219F's BOOT pin is tied high (Multi-Chip Mode), so it starts from the external flash at `FC0000` and its 2 KB boot ROM is not used.

The windows above are the ones the MIC2 program sets up in its first few instructions (MSAR, MAMR and BnCS at `0000C2`-`0000CF`). Running it in MAME shows the rest:

- It disables the watchdog, sets the clock gear to full speed (20 MHz), and runs timers 0 and 1 as one 16-bit timer on a 1 ms period. The interrupt handler keeps a decimal clock in RAM at `001238`-`00123F`, which stays exactly in step with emulated time.
- Its only external accesses are to two byte registers at `500000` and `500001`: more than 200,000 a second, written and read. The pattern looks like an address register and a data register. The S5L1454 servo DSP (SIC1) is the likely owner.
- INT0 (falling edge), INT1, INT4 and INT5 (rising edges), serial channel 0 (I/O interface mode, clocked from outside) and analogue inputs AN2 and AN3 are all set up. What drives them is still to be found.

## Gaps to map next

Ordered roughly by how soon emulation needs them. "Probe disc" means [nuon-probe](https://github.com/jim-edwards/nuon-probe), the test disc for the N501.

| # | Gap | Why it matters | How to map it | Status |
|---|---|---|---|---|
| 1 | NUON instruction ROM (`20200000`): size and contents | Nothing boots without it | Probe disc v1 dumps 64 KB of it from MPEs 0-2 (by load and by DMA) | ⏳ disc v1 |
| 2 | MPE 0 data ROM (`20000000`) | Audio decoding and BIOS math use its tables | Probe disc v1 dumps 64 KB from MPEs 0-2 | ⏳ disc v1 |
| 3 | SDRAM: which chip on which bus, size, mirrors, width | Every memory access | Probe disc test writing marks at 8 MB steps on both buses; the schematic | 📝 next disc |
| 4 | How the rest of each 1 MB local window decodes | Wrong mirrors break code that relies on them | Probe disc v1's dumps run past the ends of the ROMs and tag RAMs; the data and instruction RAM windows still need a test | ⏳ disc v1 |
| 5 | Other Bus IO (`FFF00000`) | Unknown registers the BIOS may touch | Probe disc reads, BIOS disassembly | 📝 next disc |
| 6 | System ROM / SRAM 0 and 1 (`90000000`, `A0000000`) | Whether anything is fitted | Probe disc v1 reads 64 KB at `90000000`; `A0000000` still to do; system bus setup registers | ⏳ disc v1 |
| 7 | Where the KS24C021 EEPROM is wired | Player settings | Disassemble the HAL's `NVREAD`/`NVWRITE` (no hardware needed); check whether it uses the Serial Peripheral Bus | 📝 desk work |
| 8 | NUON ↔ TMP91C219F link | Drive control, tray, front panel | HAL disassembly (drive calls), schematic, logic analyser | 📝 desk work |
| 9 | NIC7 (KS999F "Sally") | ROM bus address latches? Glue? | Schematic | 📝 needs the service manual |
| 10 | TMP91C219F external map | Running the host CPU at all | Chip selects found from the MIC2 program; the device at `500000` and what drives INT0, INT1, INT4, INT5 and the serial link are left | 🟡 partly mapped |
| 11 | Disc data path (S5L1454 to the NUON's coded data interface) | Playing anything from a disc | Schematic, HAL disassembly | 📝 desk work |
| 12 | uPD78F0233 internal flash | Front panel and remote | Needs a dump from a real chip | 🔴 hardware |

⏳ waiting on the first probe disc run · 🟡 partly mapped · 📝 not started · 🔴 needs new hardware work

## Sources

- VM Labs, *NUON Multi-Media Architecture* (revision 26, OEM edition): memory map, MPE local memory, System Bus, ROM interface, Communication Bus ids. In the NUON SDK as `vmlabs/doc/NUON-Architecture-26-OEM.pdf`.
- Guru's board notes in MAME's `samsung/dvd-n5xx.cpp`.
- The N501 firmware update disc (`[BIOS] Samsung DVD-N501 Firmware Update (USA)`): the 2 MB flash image it writes.
- Olivier Galibert's notes in MAME's `cpu/nuon/nuondasm.cpp` (the instruction ROM's role).
