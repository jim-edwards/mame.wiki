What MAME's NUON emulation does not do yet, in the order we plan to work on it. Each item says what needs it and how we expect to find out how the hardware behaves. Status: 📝 not started · 🟡 partly done · 🔴 needs new hardware work · 🟢 done.

Tried so far in MAME: Tempest 3000 (boots, plays, music), the Interactive Sampler (intro, menu, the player's strobe), VM Labs' Chomp sample (quickload), the player's own menus with the remote, the other discs in the software list ([below](#discs)), and the nuon-probe bench (815 of 850 tests match an N501).

## Order of work

| # | Item | Why now | How | Status |
|---|---|---|---|---|
| 1 | Front panel Play and Stop codes | Taken to be the remote's `0F` and `0E`; the other buttons are read (they send the remote's codes, and Screen Fit `3F` is in MAME) | Not readable from the HAL's queue: at the debug monitor each makes the player reload the disc, which empties it. A stub that keeps the queue across the reload, or a logic analyser on Sally's lines, would show them | 🟡 assumed |
| 2 | Run every disc in the software list | Six of the eight have been tried ([below](#discs)); all get to their titles or introductions | Boot each CHD to its title and into play; note the first thing that goes wrong. Left: Jjanggu 3 and the Toshiba sampler (CHDs too big for the free disk space just now) | 🟡 |
| 3 | Comparison harness with Nuance | A second emulator runs the whole library; where the two disagree is where to look | Done for the probe: nuon-probe's `emu-compare` puts MAME and Nuance next to the player test by test (no test Nuance gets right is wrong in MAME; both miss the same `mpectl` bits). Left: discs, where MAME boots the real BIOS first (35-75 s) and Nuance starts the game at once, so pictures must be lined up from the game's start; Ballistic's title is clean in Nuance | 🟡 |
| 4 | The video sub-picture unit | DVD subtitles and menu highlights, which the enhanced movies and the Sampler's DVD menus use | VM Labs' manual; what the player's presentation engine writes; compare with the player's picture | 📝 |
| 5 | The triple and double buffer video modes (4-8), MPEG chroma interpolation (modes 17 and 19), MPEG-1 display (mode 20), video filtering, the exact fetch positions, screen timing from the video registers | Games that use them; the MPEG picture's colour detail | Item 3 shows which; the manual describes them | 📝 |
| 6 | DMA modes: sparse linear reads and byte/word linear transfers, chained pixel DMA, the triple and double buffer pixel types; pixel DMA timing; the Main Bus DMA debug interrupts (`mdmaotf`, `mdmafinish`, intsrc bits 17 and 19), which an N501's idle MPEs read set | Software that uses them (logged when it does) | The manual, and probe tests on the player | 📝 |
| 7 | The MPE data cache's replacement order and its miss timing to SDRAM | Most of the 35 bench tests that do not match. How the cache works with DMA matches the player ([Hardware Tests](Hardware-Tests#mpe-3s-data-cache-keeps-dma-out-the-same-way-)); it was not what spoiled Ballistic's title | The probe's cache trace tests, already recorded on the player | 🟡 |
| 8 | MPEG: the BDU's and the MCU's timing; whether frames are kept in raster order; the MCU's pixel mode and 4:3 scaling; reading the BDU's memories back; MPEG-1 inverse quantization; two stray blocks in the strobe picture | Exact video timing; software that uses the rarer modes | Probe tests that time a macroblock and read back a decoded frame on the player | 🟡 |
| 9 | The drive: CDs (Video CD, audio CD, MP3), dual-layer DVDs, the slow loads (some reads stall for 3-5 s, then retry) | Discs other than single-layer DVDs; load times | The S5L1454's data sheet and the MIC2 program | 🟡 |
| 10 | CSS in the coded data interface | Encrypted DVDs (decrypted images play) | VM Labs' manual has the registers and the steps | 📝 |
| 11 | Audio: the surround, centre and S/PDIF outputs, samples written over the Communication Bus, the FIFO, audio input; the AK4382A's set-up | Digital audio out, and exact sound | The manual; the S/PDIF capture on the lab PC | 📝 |
| 12 | Controllers: several devices on one port, analog controllers and other types, the reset and reframe timing and other devices' answer times (a gamepad's is measured) | Games that use analog controllers | joypad-os's protocol notes; probe tests | 📝 |
| 13 | Communication Bus units: the debug controller and its watchdog, the ROM bus interface, the external host interface; bus arbitration, and contention from the video and other units | Software that uses them; exact timing | The manual; probe tests | 📝 |
| 14 | The serial peripheral bus's slave and clock stretching | Nothing on the N501 uses them so far | The manual | 📝 |
| 15 | Boot details: the `mpectl` bits MPE 0's boot loader tests, the chip's version number, the Aries 2 bugs that software can see | Exactness | The manual's MMP-L3C bug list; probe tests | 📝 |
| 16 | MPE save states: writes still on their way are not saved | A state saved between a load and the tick its result lands loses the result | Save them | 📝 |
| 17 | The front display, and the rest of the front controller's messages | The display; what commands 1-4 from the front controller do | Needs the uPD78F0233's program, which is not dumped | 🔴 needs a chip dump |
| 18 | Sally's A23 half (`90800000`) | Unknown | Read it on the player | 🔴 needs the player |
| 19 | Speed: a recompiler (DRC) for the MPEs, using MAME's UML | Tempest runs at about a fifth of real time on a Ryzen 9 5950X with the decoded instructions kept; most of the rest is executing instructions and the scheduler switching between the four MPEs every tick (about a fifth of the time), which keeps their shared buses and the Communication Bus exact | The UML back ends MAME already has; the bench and a state comparison must not change | 📝 |

## Discs

Run on 18 December 2026 from CHDs (`chdman createdvd -hs 2048`; MAME reads DVDs only from CHDs, and the player refuses an `.iso`, which MAME opens as a CD), 180 s each, `nuon-dev` at `0f2f1088e5`; run again on 19 December 2026 for 100 s each at `40bf5c8693`, and at `2105732cc9` with Iron Soldier 3 (to 130 s).

![Iron Soldier 3's title movie in MAME at 90 s](images/n501u-is3-intro.png)

| Disc | What happens | First thing wrong |
|---|---|---|
| Tempest 3000 (`tempest3`) | title, attract demo, music | nothing seen |
| Ballistic (`ballstic`) | title by 60 s, clean since DMA `pending` (below), then its "How to Play" attract screens | nothing seen yet |
| Merlin Racing (`merlinr`) | title menu ("Password", "Options") and a demo race by 80 s, since the controller timing fix below | nothing seen yet |
| Space Invaders XL (`spacinvx`) | title, attract mode, the original game's screen | nothing seen yet |
| Iron Soldier 3 (`is3`) | its introduction movies by 50 s (the NUON logo, Eclipse's logo, the title), since the DMA ready interrupts and the coprocessor flags below | nothing seen yet |
| Freefall 3050 A.D. (`freefall`) | introduction (the newspaper, "Crime syndicates are taking over") since the track jump fix below | nothing seen yet |
| Jjanggu 3 (`jm3`), Toshiba sampler (`toshsamp`) | not run yet | |

Main channel set-ups seen, all modes MAME shows: Ballistic 16-bit 360 wide doubled, Merlin 32-bit 360 wide, Space Invaders XL 32-bit 272 wide scaled. The only DMA these games ask for that MAME did not do is the HAL's sparse write at start-up (done now); none uses chained or other pixel DMA modes after the title.

### The coded data interface's answers

MAME used to answer a configuration write (info `90`) to the coded data interface as it answers a read. An N501 does not: tested on 18 December 2026 with the debug monitor, writing the player's own values (`03bbc065`, `03bbc024`, `03bbc026`, `03bbc025`) and others with reset and enable on and off. None was answered within about 20 ms; a read (info `80`) was. The unread answers filled MPE 3's BIOS receive queue (four packets), which then dropped the games' own packets.

Without them the player stopped at "Loading": at start-up it reads the control data zone (from sector `2F200`) and then asks the CSS section for a key with `gIMK` (command 6), and waits for the answer, which VM Labs' manual says comes as a 40-bit key. A stray answer to a configuration write used to do instead. MAME now answers the key commands (4-6), with zero for the key, since the player's master keys are not known; discs without CSS do not need it.

Not planned: the SAA7128H video encoder (MAME takes the picture before it), the MM1540A video driver.

## Done

| Item | When |
|---|---|
| The Main and Other Bus DMA ready interrupts (`mdmaready`, `odmaready`, intsrc bits 7 and 9), held while the MPE may write its command pointer; an N501's idle MPEs read both set (nuon-probe's identity tests). Iron Soldier 3's video player on MPE 1 starts each Other Bus transfer from `odmaready`: without it the game read its movie from the disc and the player never fetched it, and the screen stayed black | 19 December 2026 |
| The coprocessor flags `cf0` and `cf1` are not loaded into `cc`: a pop of `cc` in an interrupt handler on MPE 2 had put back a clear `cf0` while the BDU had data waiting, and Iron Soldier 3's decoder stopped after its first picture. The bench (815/850) and the other six discs are unchanged | 19 December 2026 |
| Controller answers 86 bus clocks after the command, as measured with a gamepad on an N501 (98 before). MAME's answer to the BIOS's last controller poll landed between its clearing MPE 3's interrupts and emptying the receive buffer when a program starts, which left the receive interrupt set with nothing there and its handler entered for ever: Merlin Racing stopped at the Samsung screen and quickloaded programs hung. Merlin now reaches its title and demo race; the other discs and the bench (815/850) are unchanged | 19 December 2026 |
| The coded data interface: no answer to configuration writes (as measured), an answer to the CSS key commands (zero for now). Space Invaders XL plays | 18 December 2026 |
| The drive's track jumps: an 11-bit count (Freefall's seek back to sector `30111` is one jump of 1099 counts; read as 10 bits the drive never got there), and long jumps follow the spiral (otherwise Tempest 3000's seek back to the lead-in overshot) | 18 December 2026 |
| DMA `pending` and the controllers' depth (five commands on the Main Bus, two on the Other Bus), measured on an N501. Before, commands written faster than the bus moved them were lost: Ballistic's title and Merlin Racing's copyright screen were half drawn. The bench is unchanged | 18 December 2026 |
| Front panel buttons: the remote's codes, and Screen Fit (`3F`), read on an N501 | 18 December 2026 |
| Sparse linear DMA writes (every second, fourth or eighth long or halfword) | 18 December 2026 |
| Decoded instructions kept until their memory is written (a write tap on instruction RAM), including code through the instruction cache; tag lookups through pointers. Tempest 3000 runs about a quarter faster (from 16.7% to 21% of real time during its boot); its whole state after 40 s and the bench's results are unchanged | 18 December 2026 |
| A full dump of an N501's flash over the debug link (`F0000000`-`F01FFFFF`, 2 MB in 6.5 minutes): it matches the `n501u` set byte for byte (CRC32 `bc425c42`), so that set is now checked against a player, not only against the update disc | 18 December 2026 |
| MPEG video: VLD DMA, the BDU, motion compensation, the MPEG display modes | 18 December 2026 |
| The remote, through the front controller | 18 December 2026 |
| Audio output by DMA, with the PLL1700 setting the rate | 18 December 2026 |
| The video channel's pixel format from the DMA controller (the double NUON logo) | 18 December 2026 |
