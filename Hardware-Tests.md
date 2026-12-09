What a real NUON does, measured on a Samsung DVD-N501 with the [nuon-probe](https://github.com/jim-edwards/nuon-probe) test disc. These are the numbers the MAME core has to match.

The disc runs about 500 small tests on MPEs 0-2 and reports the results over the player's video output (data pages) and S/PDIF. Timings are in 54 MHz ticks, counted with the video timing generator's line and pixel counters over the Communication Bus.

| | Meaning |
|---|---|
| 🟢 **Measured** | Read from the hardware by the probe disc |
| 🟡 **Inferred** | Follows from measurements; not tested directly yet |

Runs so far:

| Date | Disc | What came back |
|---|---|---|
| 2026-12-09 | 1.0 | All 511 results (video). S/PDIF not bit-exact. |
| 2026-12-09 | 1.1 | All results, the BIOS RAM and table dumps (video), and where each fault stopped |

## The MPE pipeline

### No interlocks 🟢

Every timed loop ran at one tick per packet, whatever depended on what. The hardware never stalls for a data hazard.

### Load and multiply results arrive late 🟢

A producer and a consumer were run 0 to 6 packets apart; the test then reported what the consumer saw.

| Producer | Seen by the next packet | Seen from 2 packets on |
|---|---|---|
| ALU (`add`) | new value | new value |
| `mul` | **old value** | new value |
| `ld_s` | **old value** | new value |
| `ld_v` | **old value** | new value |

### A load followed by `mv_s` halts the MPE 🟢

A load followed in the very next packet by an `mv_s` sets `excepsrc` bit 4, *regfile mem-write port conflict*, and the MPE halts. With one packet between them, nothing happens.

This fits the latencies above. A load writes its register two ticks after it issues, an `mv_s` one tick after, and both go through the same register-file write port. With the `mv_s` straight after the load, the two writes land on the same tick. 🟡

What was seen:

- `ld_s (r19),r21` then `mv_s r18,r19`: fault.
- `ld_s (r19),r21` then `mv_s #imm,r1`: fault. `pcexec` pointed at the packet after the `mv_s`.
- `ld_s` or `ld_v`, a `nop`, then `mv_s`: no fault (the probe's own Communication Bus code does this all the time).
- `ld_s` then `st_s`, `ld_s` then `add`: no fault.

Disc 1.2 maps the pairs one at a time: a scalar, vector and control-register load each followed by `mv_s` at 0, 1 and 2 packets, plus two loads in a row.

### Branches 🟢

| Form | Ticks per packet |
|---|---|
| The other 69 instruction forms tested, on each of MPEs 0-2 | 1 |
| `bra`, taken or always, with a `nop` delay slot | 3 |
| `bra` with its delay slots filled | 1.67 |

## Caches and memory

### MPE 0's data cache lives in its data RAM 🟢

The BIOS leaves MPE 0's `dcachectl` at `0x211`: three ways of 2 KB with 32-byte blocks, 6 KB in all. The cache's lines are stored in MPE 0's local data RAM from `20100000`. Disc 1.0 stored a timestamp there before a loop of Main Bus loads, and the loop's cache fills overwrote it. 🟡 The exact placement of each way is not measured yet.

### Load costs 🟢

From MPE 0, ticks per load: each load is an `ld_s` and an `add` that steps the address, two packets. The cached row stays inside 256 bytes; the others step through 64 KB.

| Stride | Main Bus SDRAM | System Bus SDRAM |
|---|---|---|
| 4, cached | 2.1 | 2.3 |
| 4 | 6.8 | 9.1 |
| 8 | 15.2 | 19.9 |
| 16 | 27.1 | 38.0 |
| 32 or more | about 50 | about 76 |

Every load at stride 32 or more misses: about 50 ticks on the Main Bus and 76 on the System Bus, against 2 for a hit. At stride 4 one load in eight misses, so a block is 32 bytes. Local data RAM takes the plain two ticks at every stride.

### DMA 🟢

Ticks per linear transfer, started and waited for from MPE 1 or 2:

| Transfer | 4 bytes | 16 bytes | 64 bytes | 255 bytes |
|---|---|---|---|---|
| Main Bus read | 48 to 50 | 61 to 66 | 139 to 159 | |
| Other Bus read | 69 | 87 to 98 | 197 to 199 | 581 |
| Main Bus write | 32 | 50 | 159 | |
| Other Bus write | 64 | 95 | 199 | |

## Between MPEs 🟢

| | Ticks |
|---|---|
| Communication Bus packet to another MPE and back | 29 |
| The same, with the reply taken by interrupt | 35 |
| Software interrupt, from raising it to the handler | 17 |

## Setup the BIOS leaves 🟢

- `configa` reads `0x030300nn`, where `nn` is the MPE number.
- `mpectl`: `0x8002` on MPE 0, `0x8882` on MPEs 1 and 2.
- Video timing generator: `vid_hlen` 3432, `vid_vlen` 525, `vid_aline` 23, `vid_alen` 239, `vid_blen` 536 (NTSC).
- `timer1` did not count during the tests.
- `_MemAlloc` in `kMemSysRam` fails at every size from 2 MB down to 64 KB. Allocations in SDRAM work.

## The BIOS in RAM 🟢

The boot code copies the BIOS from flash `F0006060` to `80785000`. The RAM dump from this player matches **BIOS 1.3.52** from Samsung's firmware update disc byte for byte over its 116 KB, except 32 bytes of variables at `8078E8E0`. The flash in MAME's `n501` ROM set (`ver1.2`) differs from it in 9 bytes of that range, so this player has had the update.

`80000000` holds the BIOS call table: 47 entries of eight bytes, each a `jmp` into the BIOS (`80000000: jmp 8078A928`, ..., `80000040: jmp 80785000`), followed by more BIOS code.

## Where Nuance differs

Nuance, the other NUON emulator, ran the same disc. The useful differences for anyone writing a core:

- Nuance shows load and `mul` results to the very next packet, and has no port-conflict exception.
- ALU results and flags: 12 of the 19 operations tested (`add`, `sub`, `and`, `or`, `eor`, `cmp`, `abs`, `neg`, `as`, `ls`, `rot`, `msb`) match the hardware exactly over 128 operand sets once both start from the same flags. The rest differed only in flags inherited from earlier code, which disc 1.0 did not reset; disc 1.2 tests them from known flags, including carry in and `addwc`'s sticky Z.
