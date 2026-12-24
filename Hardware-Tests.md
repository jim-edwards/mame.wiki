What a real NUON does, measured on a Samsung DVD-N501 with the [nuon-probe](https://github.com/jim-edwards/nuon-probe) test disc. These are the numbers the MAME core has to match.

From version 1.4 the probe also runs without a disc: [nuon-llvm](https://github.com/jim-edwards/nuon-llvm)'s debugger loads it over the controller-port link adapter onto a player at its debug monitor, and reads the results back from memory.

The disc runs about 550 small tests on MPEs 0-2, plus a few reads on MPE 3, where its own program runs; the link build has grown to about 850. It reports the results over the player's video output (data pages) and S/PDIF. Timings are in 54 MHz ticks, counted with the video timing generator's line and pixel counters over the Communication Bus.

| | Meaning |
|---|---|
| 🟢 **Measured** | Read from the hardware by the probe disc |
| 🟡 **Inferred** | Follows from measurements; not tested directly yet |
| 🔵 **Reported** | Measured independently on another N501; not yet repeated by the probe disc |

Runs so far:

| Date | Disc | What came back |
|---|---|---|
| 2026-12-09 | 1.0 | All 511 results (video). S/PDIF not bit-exact. |
| 2026-12-09 | 1.1 | All results, the BIOS RAM and table dumps (video), and where each fault stopped |
| 2026-12-09 | 1.2 | All 547 results; the conflict mapped; ALU flags from known `cc`; MPE 0's data ROM, cache tags and control registers |
| 2026-12-09 | 1.3 | All 550 results; MPE 0's instruction ROM (the boot loader); what a failed access raises |
| 2026-12-14 | 1.4 (link) | All 668 results in four minutes, no disc. Within 2% of 1.3 on 462 of 486 timings. More latencies, flags, the data cache's store policy, DMA with two MPEs, every MPE's control registers |
| 2026-12-14 | 1.5 (link) | All 706 results. More ALU, vector and pixel operations against Nuance; the instruction cache; the data cache's ways |
| 2026-12-14 | 1.6 (link) | All 726 results. Bilinear addressing, the remaining pixel types, the data cache's replacement |
| 2026-12-14 | 1.7 (link) | All 736 results. Branch conditions, loop counters, `modulo`, `range` and `addr`; the data cache traced load by load |
| 2026-12-14 | 1.8 (link) | All 753 results. Pixel DMA and how it lays out pixel maps in SDRAM; bilinear scalar and vector loads |
| 2026-12-14 | 1.9 (link) | All 761 results. The pixel map layout, bit by bit |
| 2026-12-15 | 1.10 (link) | All 846 results. The data cache's tags read after every access: its replacement rule; the local RAM windows; wide maps, clusters, backward transfers and Z in pixel DMA |
| 2026-12-15 | 1.11 (link) | All 854 results. One replacement pointer for the whole data cache; dirty bits; 8- and 4-bit pixel maps |
| 2026-12-15 | 1.12 (link, mirror tests only) | A Main Bus load above 8 MB never finishes; MPE 0 stuck until power-off |
| 2026-12-15 | 1.13 (link, DMA tests only) | DMA time to the tick: a fixed cost plus about a tick a long, with jumps that depend on more than the length |
| 2026-12-15 | 1.13 (link) | All 916 results. A cache miss costs the same at any SDRAM distance; DMA times move between runs |
| 2026-12-21 | 1.13 (link, pixel DMA timing tests only) | All 52 results. Pixel DMA time to the tick: by the longs the pixels fill in MPE memory, much more with Z |
| 2026-12-23 | 1.14 (link, cache miss tests only) | All results. What a miss costs and what comes after it; the display's fetches hold misses up; SDRAM's open row |
| 2026-12-23 | 1.14 (link, BDU tests only) | All 9 results. The BDU takes the same time for every macroblock |
| 2026-12-23 | 1.15 (link, vidmap tests only) | All 5 results. Where in a line the display holds a miss up; a vidCtrl write takes effect at the next field |
| 2026-12-24 | 1.16 (link, vidpair tests only) | Both results. Two misses in a row against the display |
| 2026-12-24 | 1.16 (link, vidstream tests only) | Both results. 4 and 8 misses in a row against the display; something else takes the bus every half millisecond |

## The MPE pipeline

### No interlocks 🟢

Every timed loop ran at one tick per packet, whatever depended on what. The hardware never stalls for a data hazard.

### Load and multiply results arrive late 🟢

A producer and a consumer were run 0 to 6 packets apart; the test then reported what the consumer saw.

| Producer | Seen by the next packet | Seen from 2 packets on |
|---|---|---|
| ALU (`add`) | new value | new value |
| Flags: `cmp` then `bra eq`, `sub` then `addwc` | new value | new value |
| `mul`, `mul_sv`, `mul_p`, `dotp` | **old value** | new value |
| `ld_s`, `ld_b`, `ld_w` | **old value** | new value |
| `ld_v`, `ld_sv`, `ld_p` | **old value** | new value |

The same on MPEs 0, 1 and 2. Flags are ready for the very next packet, for a branch and for `addwc` alike.

### A load followed by `mv_s` halts the MPE 🟢

A load followed in the very next packet by an `mv_s` sets `excepsrc` bit 4, *regfile mem-write port conflict*, and the MPE halts. With one packet between them, nothing happens.

| Load, then | `mv_s` next packet | one `nop` between | two `nop`s |
|---|---|---|---|
| `ld_s (r19),r21` | fault | ok | ok |
| `ld_v (r19),v6` | fault | ok | ok |
| `ld_s rx,r21` (control register) | fault | ok | |

The same on MPEs 0, 1 and 2. A load followed straight away by another load, or by a store to a control register, does not fault.

This fits the latencies above. A load writes its register two ticks after it issues, an `mv_s` one tick after, and both go through the same register-file write port. With the `mv_s` straight after the load, the two writes land on the same tick. 🟡

What was seen:

- `ld_s (r19),r21` then `mv_s r18,r19`: fault.
- `ld_s (r19),r21` then `mv_s #imm,r1`: fault. `pcexec` pointed at the packet after the `mv_s`.
- `ld_s` or `ld_v`, a `nop`, then `mv_s`: no fault (the probe's own Communication Bus code does this all the time).
- `ld_s` then `st_s`, `ld_s` then `add`: no fault.

### Results that arrive at once 🟢

Each of these reads the new value in the very next packet:

- `st_s r20,rx`, then `ld_s rx,r21`: a control register write.
- `st_s r20,(r19)`, then `ld_s (r19),r21`: a store.
- `mv_s r18,r19`, then `ld_s (r19),r21`: the load uses the new address.

### Branches 🟢

| Form | Ticks per packet |
|---|---|
| The other 69 instruction forms tested, on each of MPEs 0-2 | 1 |
| `bra`, taken or always, with a `nop` delay slot | 3 |
| `bra` with its delay slots filled | 1.67 |

## Local memory 🟢

What MPE 0's loads could read, and where they faulted:

| Region | MPE 0 | MPEs 1 and 2 |
|---|---|---|
| Data ROM, `20000000` | 16 KB, then a fault at `20004000` | faults at once |
| Instruction ROM, `20200000` | faults at once (`ld_s`); 128 bytes by DMA | faults at once; zeros by DMA |
| Data tags, `20400000` | 1 KB, then a fault | |
| Instruction tags, `20480000` | 1 KB, then a fault | |
| Data RAM, `20100000` | 8 KB, then a fault to the end of the 1 MB window | 4 KB, then a fault |
| Instruction RAM, `20300000` | 8 KB, then a fault to the end of the 1 MB window | 4 KB, then a fault |

Disc 1.10 loaded from offsets `1000` to `FF000` past each RAM's start: nothing repeats.

### MPE 0's data ROM

The probe read all 16 KB, and its CRC matched the one the player computed:

- CRC32 `2faf1c47`
- SHA-1 `9348633ce32fbbe2f2691722b4e0b3e548a4ce8c`

The tables start where the Aries device's notes say: reciprocal at `0000`, sine at `0200`, reciprocal square root at `0604`, AC-3 at `0940`, MPEG audio at `2ff0`. The last non-zero word is at `3fc4`.

Two stretches stand out:

- **`0900-0933`:** `20000000`, then 12 longs pointing into the instruction ROM's window: `202001F4`, `202001FA`, `20200202`, `2020020C`, `202002DE`, `202002E0`, `20200330`, `20200334`, `20200424`, `2020042C`, `20200436`, `20200442`. The instruction ROM is only 128 bytes, so they point past its code. They sit inside `0000-093F`, the part the boot loader's second path copies into instruction RAM. 🟡 What they are for is not known.
- **`3DB0-3FC7`:** the end of the ROM. 🔵 Reported to be MPEG-2 multichannel audio data.

### Cache tags

The data tags are one word per line, way-major: way w, set s at `20400000 + w × 100 + s × 4` (3 ways × 64 sets = `300` bytes). A word holds the line's address, with bit 0 set when valid. A store sets bit 1 (dirty), and bit 4 as well when it writes the upper 16 bytes (words 4-7); no bit marks the lower half alone. The 256 bytes from `20400300` read 0. After the tests of disc 1.2, MPE 0's data tags held addresses in the System Bus region the probe had swept. Its instruction tags held addresses inside the BIOS in System Bus SDRAM (`8078C000-807A05C0`): MPE 0 runs BIOS code through its instruction cache. The instruction tags are 128 words, one per 64-byte line of the direct-mapped 8 KB cache, the line's address with bit 0 set when valid; the other 512 bytes read 0. 🟡 Bits 4 and 5 vary from line to line, and what they mean is not known.

### MPE 0's instruction ROM: the boot loader

`ld_s` cannot read the instruction ROM, but a DMA from the MPE's own local memory can. MPE 0's instruction ROM is 128 bytes, repeated through `20200000-20207FFF`:

- CRC32 `2a906ed2`
- SHA-1 `513439918a1bafaaedb4aebff547cf8b3f9e2910`

It holds 76 bytes of code:

```
20200000  ld_s    mpectl,r31
20200002  nop
20200004  asr     #28,r31
20200006  bra     ne,2020001a,nop
2020000a  mv_s    #$20480000,r0
20200010  st_s    r0,(r0)            ; first instruction tag
20200012  mv_s    #$f,r1
20200014  asl     #28,r1
20200016  jmp     (r1),nop           ; F0000000, the flash
2020001a  mv_s    #$20000000,r0      ; data ROM
20200020  mv_s    #$20000940,r1
20200026  mv_s    #$20300000,r2      ; instruction RAM
2020002c  mv_s    r2,r3
2020002e  ld_s    (r0),r4 / add #4,r0     (four times, into v1)
2020003e  cmp     r0,r1
20200040  bra     ne,2020002e
20200042  st_v    v1,(r2)
20200046  add     #16,r2
20200048  jmp     (r3)               ; 20300000
```

- **Top four bits of `mpectl` clear:** MPE 0 writes its first instruction tag and jumps to the flash at `F0000000`.
- **Otherwise:** it copies the first `940` bytes of the data ROM into instruction RAM and runs them.

During the tests those bits read clear. `configa` says MPE 0 comes out of reset running this ROM, and MPEs 1-3 come out halted (see [Setup the BIOS leaves](#setup-the-bios-leaves-)). 🟡 Which path a real boot takes, and what sets those bits, is not measured.

MPEs 1 and 2 read zeros over the same range, so only MPE 0 has an instruction ROM.

A DMA from `20208000-2020FFFF` finishes but writes nothing. Disc 1.3 seemed to find an unknown 32 KB there, the same on MPEs 0 and 2. It was the dump buffer's earlier contents: on 1.4 the same offsets held what a previous test had left in the buffer.

### Faults and hangs 🟢

- A load from something that is not fitted sets `excepsrc` bit 7 (`0x80`). That covers the instruction ROM, the data ROM past 16 KB (or on MPEs 1 and 2), the tag RAMs past 1 KB, and the data and instruction RAMs past their size.
- Other Bus DMA from the flash (`F0000000`) or SRAM 0 (`90000000`) never finishes, and raises no exception.
- Main Bus DMA from MPE 2's `21200000` returned 32 KB of zeros, then never finished.
- A load from MPE 0 8 MB above Main Bus SDRAM (`40xxxxxx + 800000`) never finishes, raises no exception, and leaves MPE 0 unable to run anything until the player is switched off (disc 1.12). The rest of the player keeps working.

## Branch unit and index registers 🟢

Disc 1.7, all matching Nuance:

- `rc0` and `rc1` are 16 bits wide. `dec` counts down to 0 and stays there, with the counter's zero flag (`cc` `$20` for `rc0`, `$40` for `rc1`) set at 0.
- `modulo` adds or subtracts the range once: with a range of 10, -12 gives -2 and 25 gives 15. Below 0 sets `modmi` (`$100`); at or over the range sets `modge` (`$80`). `range` sets the same flags and leaves the register alone.
- `addr` adds its operand unshifted: `addr #1,rx` turns `$20000` into `$20001`.

## Bilinear addressing 🟢

Disc 1.6 ran `ld_p (xy)` and `ld_p (uv)` over a table where every word and halfword holds its own index. They agree with Nuance in every case:

- **Address:** base + (`ry` × width + `rx`) × pixel size, using the integer parts. Fractions are dropped. Width 0 leaves `ry` out.
- **`xy_mipmap` n:** the binary point moves n bits left (`rx` = 2.0 with mipmap 1 reads pixel 1).
- **`x_tile`, `y_tile` n:** the top n bits of the register are cleared first. With 12, only 4 integer bits are left: `rx` = 21 reads pixel 5.
- **`x_rev`:** the integer bits are reversed from the top of `rx`: `rx` = `$80000000` reads pixel 1, `$10000000` pixel 8.
- **Pixel size:** 2 bytes for type 2, 4 for type 4, 8 for type 6.
- **UV:** the UV generator behaves the same as XY.

## Pixel DMA lays pixel maps out in tiles 🟢

Discs 1.8 to 1.10 wrote blocks with pixel DMA and found where every pixel landed in SDRAM, and read linear patterns back the other way. Pixel DMA reads and writes use the same layout. Each bit of a pixel's address is one bit of x or y, or an XOR of a few. In halfwords from the map's base (byte address = 2 × h):

**32-bit pixels (type 4):**

| Address bit | h0 | h1 | h2 | h3 | h4 | h5 | h6 and up |
|---|---|---|---|---|---|---|---|
| Is | x0 | x1 ^ y0 ^ y1 ^ y2 | y0 | x0 | y1 | y2 | x2, x3, ... then y3, y4, ... |

**16-bit pixels (type 2):**

| Address bit | h0 | h1 | h2 | h3 | h4 | h5 | h6 and up |
|---|---|---|---|---|---|---|---|
| Is | x0 | x1 ^ x2 ^ y1 ^ y2 | x1 | y0 | y1 | y2 | x3, x4, ... then y3, ... |

**8-bit (type 3) and 4-bit (type 1) pixels**, in bytes B from the map's base (disc 1.11). For 4-bit pixels x0 picks the nibble, even x in the high nibble:

| Pixel size | B0 | B1 | B2 | B3 | B4 | B5 | B6 | above |
|---|---|---|---|---|---|---|---|---|
| 8-bit | x0 | x1 | x2 ^ x3 ^ y1 ^ y2 | x2 | y0 | y1 | y2 | x4, ... then y3, ... |
| 4-bit | x1 | x2 | x3 ^ x4 ^ y1 ^ y2 | x3 | y0 | y1 | y2 | x5, ... then y3, ... |

- **Tiles:** each is 128 bytes: 4 × 8 pixels of 32 bits, 8 × 8 of 16 bits, 16 × 8 of 8 bits or 32 × 8 of 4 bits. They run across the map, then down in rows of 8 lines: tile = (y >> 3) × tiles per row + tile x, at any width (24 and 360 checked). For a 16-pixel-wide 32-bit map that is h6 = x2, h7 = x3, h8 = y3.
- **Tiles per row are counted mod 128.** A 32-bit map 720 pixels wide (180 tiles) put row 8 at 52 tiles; a 16-bit map 720 wide (90 tiles) is laid out in full. So a 32-bit map can be at most 508 pixels wide. With the cluster bit, it is the clusters in a row that are counted: the player's start-up screen is a 32-bit cluster map 720 pixels wide (90 clusters), and it only comes out whole that way. The probe's 720-wide cluster test covers one row of clusters, so this is from the firmware, not measured yet.
- **Half order:** for 32-bit pixels, h0 = x0: an odd x stores the pixel with its 16-bit halves swapped.
- **Cluster bit:** clusters of 2 × 2 tiles, 512 bytes, 8 pixels by 16 rows. For 32-bit pixels, h6 = x2 ^ y3 and h7 = y3 inside the cluster; then x3, ... (clusters across) and y4, ... (down). Checked on maps 16, 32 and 720 wide.
- **Vertical transfers (V):** they take the pixels in MPE memory in columns, and lay them out in SDRAM as a horizontal transfer does.
- **Backward transfers:** mode bit A (bit 0) counts x down from the given x, and B (bit 9) counts y down from the given y; with V, A counts y down. The block ends at x − length + 1. Below 0, x wraps at 1024 and the address follows, with no clipping to the map.
- **Z (types 5 and 6):** every tile of pixels has a tile of Zs just before it, so a tile takes 256 bytes. A Z sits where its pixel would, with h1 inverted; a 32-bit Z has its halves swapped for odd x, as its pixel does (found by the MAME bench against run 11's maps). With ZZZ = 7 (pixels only), type 5 takes the MPE side as plain 16-bit pixels, two to a long.
- **Base:** added to the tiled offset, not ORed: a base 128 or 512 bytes off a 512-byte boundary moved every pixel by that much.
- **Z compare** works as the manual says.
- **Z alone (types 0 and 7):** type 0 moves only the Zs of a type 5 map, 16 bits each, and type 7 only those of a type 6 map, 32 bits each, where those types keep them (measured through the debug monitor on 21 December 2026, below).
- **Triple and double buffer maps (types 9 to 15):** 16-bit pixels with a 16-bit Z, laid out as type 5, but every tile of Zs is followed by a tile of each map's pixels: A, B and C for a triple buffer (512 bytes in all), A and B for a double buffer (384). Type 9 moves map C's pixels with the Zs, 10 map B's, 11 map A's, 12 the Zs alone; 13 moves map B's, 14 map A's, 15 the Zs alone. Read back as another of its maps' types, a map gives that map's pixels with the same Zs (measured the same way).
- **Checked against:** maps 8, 16, 24, 32, 360 and 720 pixels wide, blocks up to 32 × 16, and blocks at x = 704 and y = 56-63.

## Caches and memory

### Cache setup the BIOS leaves 🟢

Only MPEs 0 and 3 have caches; MPEs 1 and 2 read 0 from both control registers. Decoded with the field layout in VM Labs' architecture manual:

| | `icachectl` | Instruction cache | `dcachectl` | Data cache |
|---|---|---|---|---|
| MPE 0 | `0x00000032` | direct-mapped, 8 KB, 64-byte blocks | `0x211` | 3 ways of 2 KB, 32-byte blocks (6 KB) |
| MPE 3 | `0x50000022` | direct-mapped, 4 KB, 64-byte blocks | `0x201` | 3 ways of 1 KB, 32-byte blocks (3 KB) |

The `5` at the top of MPE 3's `icachectl` is the diagnostic `cState` field.

### MPE 0's data cache is write-back, and a store miss allocates 🟢

Disc 1.4 filled a line of SDRAM with a pattern by DMA, which bypasses the cache, then:

| Step | Read | Meaning |
|---|---|---|
| Load the line | the pattern | |
| Store to it, then load | the stored word | |
| Read the line back by DMA | the pattern | memory was not written: **write-back** |
| Write it by DMA, then load | the stored word | DMA does not update or invalidate the cache |
| Store to a line not in the cache, read it back by DMA | the old pattern | the store miss stayed in the cache: **write-allocate** |
| Evict everything, read the first line back by DMA | the stored word | the dirty line was written back over the DMA's data |

One pass of loads over 64 lines just stored to takes 1.47 ticks a packet, the same as over lines just loaded. Lines not touched take 23. So a store miss fetches its line.

The fill comes after the store. Straight after a store miss (disc 1.10) the tags were unchanged, `dcachectl`'s way field already pointed at the way to fill, and `dcachectl` bit 29 was set. By the next access the line was in that way, marked dirty.

Software has to write back or invalidate lines around any DMA to cached memory, as the BIOS's `_DCacheSyncRegion` and `_DCacheInvalidateRegion` do.

### MPE 3's data cache keeps DMA out the same way 🟢

On 18 December 2026 a test program run through the debug monitor (MPE 3, its cache set up by the BIOS as three ways of 1 KB with 32-byte lines) repeated these checks on both buses, and MAME ran the same program:

| Step | System RAM and Main Bus SDRAM |
|---|---|
| DMA read of a line just stored to | the old memory: DMA does not see the cache |
| DMA write to a line the cache holds clean, then a load | the old cached word; memory has the DMA's |
| DMA write next to a dirty word, then the line written back | the whole 32-byte line goes back, over the DMA's word |
| Loads one way size apart | the dirty line is written back |
| `_DCacheSyncRegion`, `_DCacheSync`, `_DCacheFlush` over 1024 dirty longs | every long in memory |
| `_DCacheInvalidateRegion` on a dirty line | the store is lost; memory keeps the old value |

MAME gave the same values in every step. One difference: in Main Bus SDRAM a load that missed straight after a Main Bus DMA returned 0, not the word in memory. The manual lists this as a chip bug (a data cache miss while a Main Bus DMA is in progress); MAME does not emulate it.

### MPE 0's instruction cache lives in its instruction RAM 🟢

MPE 0's instruction cache is 8 KB and direct-mapped (`icachectl` `0x032`), the size of its instruction RAM. Disc 1.5 copied 1 KB of `nop`s into SDRAM at an address ending in `1800` and called it.

- The word at `20301800` changed to `81008100`, two `nop`s. A line from address A is kept at `20300000 + (A & 1FFF)`, as the data cache keeps its lines in data RAM. Code running from instruction RAM on MPE 0 is overwritten by cache fills that map onto it.
- Cold, the call took 1008 ticks more than warm for 16 lines of 64 bytes: **about 63 ticks per instruction cache miss** from Main Bus SDRAM. Warm, the code ran at one tick per packet.

### MPE 0's data cache is three-way, and fills the way after the one used last 🟢

Loads going round n lines that are 2 KB apart, which all fall in one set:

| Lines | Ticks per load |
|---|---|
| 1 | 2.3 |
| 2 | 3.6 |
| 3 | 3.1 |
| 4 | 53.0 |
| 5 to 8 | about 50 |

Three lines stay in the cache. From four on, every load misses, so replacement is not random.

Discs 1.7 and 1.8 went round four lines of one set in six patterns, then timed two passes load by load. A miss costs about 46 ticks more. Both discs saw the same misses (M) and hits (.):

| Pattern | Second pass |
|---|---|
| ABCAD | `A. BM C. A. DM` |
| ABACAD | `A. BM A. C. A. DM` |
| ABCABD | `A. B. CM A. B. DM` |
| ADCDBDAC | `A. D. C. D. BM D. AM C.` |
| ADCDACAB | `A. D. CM D. AM CM A. BM` |
| ABCD | `AM BM CM DM` |

Disc 1.10 read the set's three tags and `dcachectl` after every access of four sequences (65 fills):

- **`dcachectl` bits 12-13** hold the way last used, by a hit or a fill, in any set. It is the cache's only replacement state: disc 1.11 interleaved two sets, and every fill followed the one pointer (a pointer per set would have got 27 of 47 accesses wrong).
- **A miss fills the next way**, (that way + 1) mod 3, whatever the line in it. Every fill did.

All six timed patterns are steady states of this rule. ABACAD, ADCDBDAC and ADCDACAB can each settle into two cycles, depending on what the set held first, which is why the rule seemed not to fit when simulated from one starting state.

### MPE 0's data cache lives in its data RAM 🟢

The BIOS leaves MPE 0's `dcachectl` at `0x211`: three ways of 2 KB with 32-byte blocks, 6 KB in all. The cache's lines are stored in MPE 0's local data RAM from `20100000`. Disc 1.0 stored a timestamp there before a loop of Main Bus loads, and the loop's cache fills overwrote it. A line in way w, set s is kept at `20100000 + w × 800 + s × 20` (disc 1.10 found its lines there, in the ways the tags gave).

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

Disc 1.13 cycled loads over four lines from 2 KB to 1 MB apart, so every load missed: 49.5 to 53 ticks on the Main Bus and 75.6 to 77 on the System Bus, with no pattern in the distance. Every one of those distances is more than an SDRAM row (1 KB, below), so each miss opened another. The same sweep varies by up to 5% between runs: that is the display (below).

### What a miss costs, and the display's share of the bus 🟢

Disc 1.14's `missgap`, `vidbus` and `sdrow` tests ([run 17](https://github.com/jim-edwards/nuon-probe/blob/disc-v1.4/docs/results/2026-12-23-n501-run17-cache.md)) time misses one at a time from MPE 0, each on lines it has not touched before.

- **A miss holds the MPE until its whole line is in**: every nop put between it and the next access adds a tick. A load that misses alone takes 94 ticks of a step that a hit takes 49 of (most of both is the counter's read).
- **What comes after it costs what it would anyway**: a hit in the same line (any word), in another line, or in another line of the same set, and a second miss, even in the very next packet.
- **A dirty line is written back first**: about 14 ticks more for a 32-byte line.
- **The display holds misses up.** With the VDG's channels turned off (vidCtrl, which the debug monitor leaves at `182`: the main channel on, 16-bit pixels), each of 24 misses took exactly 94 ticks, and 64 misses in a row 3230 ticks. With the picture on, a third of the misses waited 1 to 22 ticks more and the 64 took 3341. Misses only wait while a line is displayed: the trace tests' stamps show none in horizontal blanking, and hits never wait. This is most of what changes from run to run, and all of what made `replace_*` slower than MAME.
- **Main Bus SDRAM keeps one row open**, the 1 KB row read last, and a miss in it is 3 ticks quicker. With the display off, ticks per miss for fresh lines at each stride:

| Stride | 32 | 64 | 128 | 256 | 512 | 1 KB | 2 KB | 4 KB |
|---|---|---|---|---|---|---|---|---|
| ticks per miss | 48.9 | 48.6 | 49.0 | 49.1 | 49.9 | 51.4 | 51.4 | 51.4 |

Two streams of lines in turn never gain, from 2 KB to 1 MB apart, so it is one row in all, not one a bank. The row stays open however long the bus is idle (1100 ticks tried), but the display's fetches close it: with the picture on, a line read 250 ticks before never made a miss quicker.

### Where in a line the display holds a miss up 🟢

Disc 1.15's `vidmap` tests ([run 19](https://github.com/jim-edwards/nuon-probe/blob/disc-v1.4/docs/results/2026-12-23-n501-run19-vidmap.md)) make 286 single misses to each quarter of a line. Each miss waits for its target place in the line, and its time is stamped with the line and pixel counters, with the debug monitor's 16-bit picture, 720 pixels wide, on.

- A miss alone takes 101 ticks from stamp to stamp. In horizontal blanking, and on the lines above and below the picture, every miss took that.
- In the picture's 240 lines of each field, a miss whose stamp is from about pixel tick 516 to 3376 is held up. The hold depends only on where the stamp falls in a round of 64 ticks: the same place gave the same hold on every line.

| Stamp mod 16 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 0 | 1 | 2-3 | 4-7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hold, in three rounds of every four | 14 | 8 | 3 | 6 | 5 | 4 | 3 | 2 | 1 | 0 | 0 | 0 |
| hold, in the fourth (stamp 56-63, then 0-3, mod 64) | 14 | 11 | 6 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2, 1 | 0 |

So the main channel's fetch takes the bus every 16 ticks: four 16-bit pixels, 8 bytes. Over its first 60 ticks or so the holds are larger and irregular. The round starts afresh each line (a line, 3432 ticks, is not a multiple of 16). The first field is the longer: its line 262 is still in the picture.

- **A vidCtrl write takes effect at the next field.** With the display turned off part way through the first field, misses were held up to its end, and from line 263 on never.

Two misses in packets one after the other (`vidpair`, [run 20](https://github.com/jim-edwards/nuon-probe/blob/disc-v1.4/docs/results/2026-12-24-n501-run20-vidpair.md)) take 146 ticks in blanking when the second is in the same row, 149 when it is not. In the picture the two take the same time: the display's fetch has closed the row between them every time. They are held as the first would be alone, plus 0 to 3 ticks for the second.

Four or eight misses in a row (`vidstream`, [run 21](https://github.com/jim-edwards/nuon-probe/blob/disc-v1.4/docs/results/2026-12-24-n501-run21-vidstream.md)) take 236 and 416 ticks in blanking, and in the picture 242-262 and 433-468, by where the first starts. About every eight lines (half a millisecond), wherever that falls in the line and in vertical blanking too, something else takes the Main Bus for about 200 ticks. It is most likely the BIOS or the debug monitor on MPE 3, which run on while a test does. Run 19's rare single misses held 19-29 ticks were this.

MAME's stamp falls 41 ticks before its fill starts. With the table, every MAME miss in the steady part of the line gets the player's hold (744 of 744), and for two, four or eight in a row it is within about 2 ticks of the player at most places. The bench's long sweeps of misses, though, are held less on the player than single misses would be: there the bench's sweeps come out 1 to 3 ticks a miss slower in MAME than the player's average, and the player's own time for them goes between two values about 3 ticks apart from run to run.

### MPEG frames are kept a macroblock at a time 🟢

Test programs run through the debugger (not part of the probe) load IDCT values straight into the MCU with DMA controller command `3C`, write macroblocks into SDRAM with motion predictor DMA and read the maps back. A frame's Y and its chroma are both kept a macroblock at a time, each macroblock's pixels in an order of their own; [N501 Memory Map](N501-Memory-Map#mpeg-video) has the address bits. They also show the shapes, mode bits 7 and 8, 4:3 scaling and pixel mode, and that each `3C` command names its block. MAME's MCU and video unit use this layout, and every write the programs made matches.

### The BDU takes the same time for every macroblock 🟢

The `bdu_*` tests ([run 18](https://github.com/jim-edwards/nuon-probe/blob/disc-v1.4/docs/results/2026-12-23-n501-run18-bdu.md)) have MPE 1 feed one macroblock's block data through VLD DMA and MPE 2 time its decode. From `vldcmd` 5 to `bdumbdone` is 759 ticks, with `cf0` clear all that time, and the IDCT is in the MCU 150 ticks later, whether each block has 0 or 63 coefficients, one block is coded or six, intra or not. The BDU's resets leave what VLD DMA has brought in the bit shifter, and do not stop a decode that is waiting for more data.

### DMA 🟢

Ticks per linear transfer, started and waited for from MPE 1 or 2. The length field counts longs:

| Transfer | 4 longs | 16 longs | 64 longs | 255 longs |
|---|---|---|---|---|
| Main Bus read | 48 to 50 | 61 to 66 | 139 to 159 | |
| Other Bus read | 69 | 87 to 98 | 197 to 199 | 581 |
| Main Bus write | 32 | 50 | 159 | |
| Other Bus write | 64 | 95 | 199 | |

Disc 1.13 timed single transfers to the tick, by sampling `mdmactl` or `odmactl` every tick (eight transfers each, MPE 1):

| Longs | 1 | 4 | 16 | 32 | 64 | 127/128 | 255 |
|---|---|---|---|---|---|---|---|
| Main Bus read | 26.5 | 37.5 | 41.6 | 60.8 | 135.6 | 253.9 | |
| Main Bus write | 16.4 | 18.4 | 30.8 | 43.4 | 82.6 | 204.3 | |
| Other Bus read | 59.4 | 46.6 | 83.0 | 100.3 | 165.3 | 262.6 | 484.8 |
| Other Bus write | 51.0 | 47.5 | 60.4 | 106.1 | 157.4 | 257.0 | 477.1 |

Short transfers cost a fixed amount and about a tick a long more, but the time jumps between some lengths (Main Bus reads from 79 to 136 ticks between 48 and 64 longs) and some longer transfers finish before shorter ones.

The full 1.13 run repeated these. Most lengths came out within a few ticks, but the jumps moved: a 127-long Main Bus read took 254 ticks in the first run and 125 in the second, and a 127-long write 204 and 297. So the jumps are not a function of length or address. Something else on the bus holds transfers up at times, such as the video unit's fetches or the BIOS's own MPEs. The back-to-back tests above also move by up to 11.5% between runs. The Other Bus is close to a straight line, about 45 ticks plus 1.73 a long.

Back to back, a transfer costs about 2 ticks a long on either bus, against 1.0 to 1.7 for one alone, so the bus stays busy for a while after the MPE sees a transfer done.

### Pixel DMA timing 🟢

The pixtick tests time a pixel transfer as the 1.13 DMA tests time a linear one: one transfer into a 64-wide map, `mdmactl` sampled every tick, eight times (21 December 2026; the full table is in nuon-probe's [run 16 report](https://github.com/jim-edwards/nuon-probe/blob/disc-v1.4/docs/results/2026-12-21-n501-run16-pixtick.md)). Ticks per transfer:

| Pixels (type) | Longs in MPE memory | Read | Write |
|---|---|---|---|
| 1 (32-bit) | 1 | 30.5 | 17.2 |
| 8 (32-bit) | 8 | 40.1 | 22.2 |
| 32 (32-bit) | 32 | 58.5 | 45.6 |
| 64 (16-bit) | 32 | 59.0 | 45.4 |
| 64 (32-bit) | 64 | 107.4 | 90.8 |
| 8 × 8 (32-bit) | 64 | 110.1 | 105.5 |
| 8 × 8 vertical (32-bit) | 64 | 134.2 | 67.2 |
| 32 (type 5, with Z) | 32 | 135.8 | 55.2 |
| 32 (type 6, with Z) | 64 | 291.4 | 123.8 |
| 64 direct (32-bit) | | | 19.4 |

- The time goes by the longs the pixels fill in MPE memory, whatever the pixel size, and without Z is close to a linear transfer's: writes about 17 ticks and a tick a long, reads about 31 and a tick a long.
- Moving the Zs too costs about 1.7 ticks a long to write and 4.4 to read.
- A direct write costs the same at any length. Type 8 (32-bit pixels stored as 16-bit) hardly grows with its length.
- Blocks of 64 longs vary with their shape, from 67 to 134 ticks.

### DMA modes, through the debug monitor 🟢

Measured on 21 December 2026 through the debug monitor, with test programs on MPE 3 that issue Main Bus DMA themselves and read SDRAM back only by DMA:

- **Sparse reads** gather what sparse writes scatter: every second, fourth or eighth long, or (modes 3, 5 and 7) every second, fourth or eighth halfword, two to a long, from a long or a halfword boundary.
- **Sparse writes from a halfword that is not a long's:** every eighth halfword (mode 7) is written as it should be; every second or fourth (modes 3 and 5) wrote nothing in the 256 bytes around it. The HAL's are all from a long.
- **Byte and word mode** (mode 1, UL in bits 4-3): one halfword (UL 3), the first byte (bits 15-8, UL 2) or the second (bits 7-0, UL 1) moves between the bus and the top half of a long in MPE memory, in the same place in it as on the bus. A read clears the rest of the long. A read of 3 from a long boundary read three successive halfwords into the same long, which held the last.
- **A byte or word mode read from a halfword that is not a long's locks the player up**: the program never finishes, its own time-out never fires, and the debug stub stops answering. It took a power cycle, three times.
- **Chained pixel DMA** (flag bit 29): after the command, each long gives a block's x (with V, y) in bits 10-0, its width in 25-16, and in 15-14 whether it is a line below the last block's start (`0`), level with it (`1`) or above it (`2`); the chain ends at a long with bit 30 set. Every block is as tall as the command's (with V, as wide). A long with bit 31 set (PLAST) does not end it.
- **A pixel read that ends inside a long** clears the rest of it.
- **The done counters** in `mdmactl`: bits 31-24 count Main Bus writes finished and 23-16 reads, from 0 to `1D`, then `FE` (overflow); counted down past 0 they read `FF` (underflow). They count whether enabled or not. Bit 11 reads set while the write count holds a count from 1 to `1D`, bit 10 the same for reads, bit 9 while the counters are enabled. Writing bits 9 and 8 together empties both counts and enables; bit 8 alone disables; 11 and 10 count down. A pixel write counts as a write.
- **`intsrc` bits 17 and 19** (`mdmaotf` and `mdmafinish`) read set at every look, and clearing them changes nothing. Bit 20 (`iicperiph`) read set too.

### DMA with two MPEs 🟢

MPE 1's 64-long reads, in ticks each, while MPE 2 runs 64-long reads back to back:

| MPE 1 reads on | MPE 1 alone | MPE 2 on the Main Bus | MPE 2 on the Other Bus |
|---|---|---|---|
| Main Bus | 168.5 | 316.4 | 158.4 |
| Other Bus | 203.5 | 203.6 | 207.6 |

- **Main Bus:** a second MPE halves the first one's rate, so one MPE's back-to-back reads already take most of the bus.
- **Other Bus:** a second MPE barely slows the first.
- **Across buses:** neither bus slows the other.

### Pending: how many commands the DMA controller takes 🟢

Measured on 18 December 2026 on MPE 3, reading `mdmactl` or `odmactl` after each write to the command pointer:

- After every write, `pending` (bit 4) is set for about 8 ticks while the controller takes the command; `active` (bits 3-0) counts it from the first read.
- **Main Bus:** with 64-long writes written as soon as `pending` cleared, `active` rose 1, 2, 3, 4, 5. With five active, `pending` stayed set until one finished.
- **Other Bus:** two active at most (a transfer and one waiting), as the manual says.

Ballistic's picture decoders on MPEs 1 and 2 write commands as fast as `pending` allows. MAME used to take every command at once and never set `pending`, so they filled its queue and the rest were lost, leaving parts of the picture unwritten.

### Communication Bus: the receive interrupt, and the coded data interface's answers 🟢

Measured on 18 December 2026 through the debug monitor:

- **`commrecv` in `intsrc` is an edge.** MPE 2, interrupts off, got a packet from MPE 3, cleared `intsrc` bit 4 with the packet still in its receive buffer, and read `intsrc` again one tick and five ticks later: the bit stayed clear. MAME does the same. (The manual says the bits are set "when the corresponding hardware interrupt signal is high", which reads like a level; it is not.) With the packet there, `intsrc` was `000A0290`: bits 7 and 9 (the DMA ready interrupts) and 17 and 19 (Main Bus DMA debug interrupts) were set too, which MAME did not set then and does now.
- **Reading the receive buffer does not clear `commrecv` in `intsrc` either**: with the bit set and the packet there, a `ld_v commrecv` left it set.
- **The coded data interface answers reads of its configuration (info `80`) but not writes (info `90`)**, whatever the value written.

### Controller ports: when the answer comes 🟢

Measured on 19 December 2026 through the debug monitor, with the link adapter in port 1 and a Logitech gamepad in port 2. MPE 2, interrupts off, sent the commands to the miscellaneous IO unit itself, with the answers forwarded to it (`commSend`, `commID` 2) and MPE 3's interrupts masked so the HAL sent nothing meanwhile, and counted turns of a loop reading `commctl` until each answer came. The system timer counts 1 µs on the N501 (it reloads at 5000), and the loop runs at the same speed there as in MAME: 2000 turns took 299 counts and 4000 turns of a plain `sub`/`bra` loop 297, against 300 and 297 in MAME. A turn is 0.15 µs.

| Command, written to both ports | Gamepad (port 2) | Adapter (port 1) | MAME before |
|---|---|---|---|
| error poll `03110880` | 87 µs | 105 µs | 98 µs |
| request poll `03090880` | 87 µs | 106.5 µs | 98 µs |

- The HAL runs the bus at 1 µs a bit (`ctrlStat` `0103001b`: `commSend`, to MPE 3, `preScale` 27).
- A word written to port 2 alone waits: port 2's transmit-full bit stayed set and nothing came, until a word was written to port 1.
- Each port's answer is forwarded as its own packet, the port's number (1 or 2) in the first long with bit 25 set (`02000001`, `02000002`); the second long is the answer. The third and fourth longs are whatever the unit sent last.
- Repeat runs agree to a turn or two.

MAME's 98 µs had put the answer to the BIOS's last poll before starting a program inside the few ticks between its `intclr` and its read of the receive buffer, which hung every program started (see Merlin Racing on [Emulation Status](Emulation-Status)). MAME now answers after 86 bus clocks, the gamepad's time.

### Video: the vertical filters 🟢

Measured on 20 December 2026 through the debug monitor, watching the player's video through the capture dongle (component to HDMI). Two test programs showed a map through `_VidConfig` with each `vfilter` for three seconds; the capture shows only the first field. Details and the capture are on [N501 Memory Map](N501-Memory-Map#vertical-filters).

| Map, filter | First field shows |
|---|---|
| 32-bit frame map, none | its own lines only |
| 32-bit frame map, 2-tap | each line half and half with the next frame line |
| 32-bit frame map, 4-tap | broken lines: more fetching than the bus gives the video |
| 16-bit frame map, 4-tap | each line about half and half with the next frame line |
| field map scaled 2×, none or 2-tap | its lines unchanged (fraction 0) |
| field map scaled 2×, 4-tap | about 3/16, 10/16 and 3/16 of the lines before, at and after |

Grey bars of nine known levels gave the capture's scale (linear to about 5 %, white clipped). `src_yoff` made no difference to the registers the BIOS set, in MAME, and the picture went black on the player.

### Reported on MPE 3 and the shared bus 🔵

Measured independently on another N501; the probe disc has not repeated these yet.

- On MPE 3, a data cache miss costs about 53 cycles and an instruction cache miss about 65.
- Code whose instruction cache lines collide with the BIOS's `_DMABiLinear` collapses the frame rate.
- With every MPE running DMA, the bus carries about 124 to 139 MB/s, depending on the shape of the blocks. Two MPEs already fill it. On the Main Bus the probe agrees (above).

## Between MPEs 🟢

| | Ticks |
|---|---|
| Communication Bus packet to another MPE and back | 29 |
| The same, with the reply taken by interrupt | 35 |
| Software interrupt, from raising it to the handler | 17 |

## Setup the BIOS leaves 🟢

- `configa` reads `0x0303nn0r`: Aries 2 chip and MPE releases, `nn` the MPE number, and `r` what the MPE does coming out of reset. MPE 0 reads `0x03030001` (runs its instruction ROM); MPEs 1, 2 and 3 read `0x03030100`, `0x03030200` and `0x03030300` (halted).
- `mpectl`: `0x8002` on MPE 0, `0x8882` on MPEs 1 and 2.
- Video timing generator: `vid_hlen` 3432, `vid_vlen` 525, `vid_aline` 23, `vid_alen` 239, `vid_blen` 536 (NTSC).
- `timer1` did not count during the tests.
- `_MemAlloc` in `kMemSysRam` fails at every size from 2 MB down to 64 KB. Allocations in SDRAM work.
- Control registers, as dumped from MPEs 0, 1 and 2 by disc 1.4 (not worked through yet):
  - `20500700-205007D0` repeat `configa` on every MPE.
  - `20500500-205005F0` repeat one pair of registers eight times, and so do `20500600-205006F0`.
  - `20500360` and `20500370` read `4A6F686E 204D6174` on every MPE: ASCII "John Mat".

## The BIOS in RAM 🟢

The boot code copies the BIOS from flash `F0006060` to `80785000`. The RAM dump from this player matches **BIOS 1.3.52** from Samsung's firmware update disc byte for byte over its 116 KB, except 32 bytes of variables at `8078E8E0`. The flash in MAME's `n501` ROM set (`ver1.2`) differs from it in 9 bytes of that range, so this player has had the update.

`80000000` holds the BIOS call table: 47 entries of eight bytes, each a `jmp` into the BIOS (`80000000: jmp 8078A928`, ..., `80000040: jmp 80785000`), followed by more BIOS code.

## The MAME bench

nuon-probe's `mame-bench` command runs the link build's tests on the MPEs of MAME's `n501` machine, the way the probe runs them on the player, and compares every value with run 12. A timed test is compared by the cycles per packet it works out from its counter stamps, within 2%, not by the raw stamps, which depend on when it ran. DMA tests are compared within 12%, since the player's own DMA times vary that much between runs. What one test leaves for the next (`cc_at_start`, a vector element `ld_p` does not write) is set aside.

Latest full run, 23 December 2026, against `nuon-dev` with every instruction, the Communication Bus with the video counters on it, Main Bus, Other Bus and pixel DMA, MPE 0's data and instruction caches, interrupts, the Communication Bus's timing and DMA timing, with the MPEs run in step and the tests that need a partner MPE included: 850 tests compared. Dumps are checked by CRC; cache tests start from the tags and way pointer the player recorded when it began them, and the display is on as the debug monitor had it (vidCtrl `182`).

| | Tests |
|---|---|
| Every value matches the player | 819 |
| Values differ | 30 |
| No timing figures | 1 |

| Group | Match | Left over, and why |
|---|---|---|
| T0 identity | 2 of 5 | `mpectl` bits the BIOS sets, the video unit's configuration registers |
| T1 time base | 3 of 3 | |
| T2 instructions | 216 of 216 | |
| T3 hazards | 306 of 306 | |
| T4 memory | 122 of 139 | loops of cache misses with the display on, 2-12% quicker in MAME: the display's fetches hold misses up on the player, which MAME does not do yet (with the display off the same loops match within 1%) |
| T5 DMA | 23 of 25 | 16-long Main Bus reads and writes, where the player's times are not linear in length |
| T6 Communication Bus | 8 of 8 | |
| T7 interrupts | 3 of 3 | |
| T8 results and flags | 81 of 81 | |
| T9 dumps | 55 of 64 | control register dumps, which hold live pipeline state and BIOS values; the second half of `irom_dma`, which is what MPE 0's data cache left in the buffer |

Every data cache tag and trace test matches (a trace is compared by which loads missed, its median hit and its quickest miss). With the manual's search rule (a tick per way past the one last used), a miss of 45 ticks from Main Bus SDRAM and 72 from the System Bus, 3 fewer from the open row and 14 more to write a dirty line back, so do the tests of disc 1.14 with the display off.

All 46 pixel DMA and pixel map tests match, so MAME lays pixel maps out exactly as the player does.

In MAME a DMA transfer takes a fixed time plus a time per long, by bus and direction, fitted to disc 1.13's single transfers. After that the bus stays busy for 13 ticks and part of a tick per long more, fitted to T5's back-to-back transfers. The Main Bus is shared by all the MPEs; each MPE's Other Bus transfers wait only for its own. Against run 15 (disc 1.13, 916 tests), 852 match. The single-transfer tests that differ are the lengths where the player jumped.

Every result and flag, and every instruction timing the probe measures, matches: one tick per packet, two more for a taken branch in the `nop` form, load and multiply results a tick late, and the port conflict that halts the MPE. The 58 loads past the end of local memory fault with the same `excepsrc` and `pcexec`.

Things the bench showed about the hardware:

- A load that faults raises its exception when its result would land, a tick after the load: the player's `pcexec` is the packet after the one following the load.
- Relative branches count from the start of the instruction holding the branch, as VM Labs' assembler encodes them; the manual says from the packet after it.
- Without chrominance normalisation, `st_p` and `st_pz` saturate chroma to 0..255, as they do luma; the manual says -128..127.
- A 32-bit Z in a type 6 pixel map has its halves swapped for odd x, as its pixel does.
- On the Communication Bus a packet takes 5 ticks to cross, a refused one fails after 3, and a read from the video unit or the timers is answered 18 ticks after it was sent (fitted to the round trips and the time base test).

## Where Nuance differs

Nuance, the other NUON emulator, ran the same disc. The useful differences for anyone writing a core:

- Nuance shows load and `mul` results to the very next packet, and has no port-conflict exception.
- ALU results and flags match the hardware exactly. Disc 1.2 ran 25 operations from known flags, 128 operand sets each, and every result and flag agreed. The operations:
  - `add`, `sub`, `addwc` and `subwc`, with carry and Z preset
  - `mul`, `addm`, `subm` and `butt`
  - `msb`, `abs`, `neg` and `cmp`
  - the shifts and the logic operations
- The flags one test leaves for the next differ. Before `t8_add`, `cc` was `0x01` on the player and `0x81` in Nuance.
- Disc 1.5 added these, all matching Nuance in every result and flag:
  - scalar: `sat`, `bits`, `ftst`, `not`, `btst`, shifts and rotates by an immediate, three-operand `add` and `sub`, and `mul` with shifts of 8, 24 and 30
  - vector: `add_sv`, `sub_sv`, `add_p`, `sub_p`, `mul_sv` and `mul_p` by a vector or a scalar, and `dotp`
- **Pixel type 6 differs** (discs 1.5 and 1.6). Types 1 to 5 matched, with and without chroma normalisation, and so did type 4's control byte through `ld_pz` and `st_pz`. In types 2 and 4, `ld_p` leaves the fourth element unchanged, as the manual says.
  - The pixel's low byte, unused in the manual, loads into the low byte of the third element: `479106c5` gives `018000c5` for that element. `st_p` and `st_pz` write that byte back. Nuance dropped it on the load (`01800000`) and stored `00`.
  - `st_pz` stores the Z word, the fourth element, after the pixel. In Nuance that store was commented out.
  - Nuance's [PR #164](https://github.com/andkrau/NuanceResurrection/pull/164) fixes both; the probe's type 6 results then match the player.
- Nuance has neither ROM, and nothing faults past their ends. Every data ROM and instruction ROM dump, on every MPE, came back with the same 4 KB.
- **`cc` bits 9 and 10** (`cf0`, `cf1`) cannot be set with `st_s` on the player: `$7FF` reads back `$1FF`, so `cf0lo` and `cf1lo` branch and `cf0hi` and `cf1hi` do not. Nuance keeps the bits. Every other branch condition matched Nuance for 32 `cc` values (disc 1.7).
- **Pixel maps in SDRAM:** Nuance stores them row by row, and keeps no Z for type 5 where the player does. That is consistent as long as everything goes through pixel DMA, but linear DMA or loads of a pixel map see different bytes than on the player (disc 1.8).
- **Nuance's libretro core crashes** on a backward pixel DMA: its copy loops use unsigned indexes, and the steps are negative (disc 1.8). Nuance's [PR #164](https://github.com/andkrau/NuanceResurrection/pull/164) fixes the crash.
- **Backward pixel DMA** fills the block from its far end in Nuance (x + length − 1 down to x); the player counts down from x (disc 1.10). Nuance's [PR #165](https://github.com/andkrau/NuanceResurrection/pull/165) makes it count down from x; all six backward tests then match the player.
- **Type 6 pixel DMA** wrote nothing in Nuance builds before mid-December 2026; current Nuance implements it (disc 1.10).
- Nuance has no cache tag RAM, way field or holes in the local windows: those reads return `CDCDCDCD` or 0 where the player has tags or faults (disc 1.10).
- **Bilinear `ld_sv` and `ld_v`:** the player steps 8 bytes per element for `ld_sv (xy)` and 16 for `ld_v (xy)`. Nuance builds from before 8 December 2026 got these wrong; current Nuance matches (disc 1.8).
- `configa` reads `0x03030000` on MPE 0 in Nuance: halted out of reset, where the hardware has it running its instruction ROM.
- `icachectl` and `dcachectl` read 0 on MPEs 0 and 3 in Nuance, where the hardware has the cache settings above.
