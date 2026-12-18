What MAME's NUON emulation does not do yet, in the order we plan to work on it. Each item says what needs it and how we expect to find out how the hardware behaves. Status: 📝 not started · 🟡 partly done · 🔴 needs new hardware work · 🟢 done.

Tried so far in MAME: Tempest 3000 (boots, plays, music), the Interactive Sampler (intro, menu, the player's strobe), VM Labs' Chomp sample (quickload), the player's own menus with the remote, and the nuon-probe bench (815 of 850 tests match an N501). Nothing else has been run yet.

## Order of work

| # | Item | Why now | How | Status |
|---|---|---|---|---|
| 1 | Front panel button codes | The remote works but the front panel's buttons do not | Read the HAL's remote queue over the debug link while each button is pressed | 🔴 needs the player |
| 2 | Run every disc in the software list | Only two discs have been tried; the rest will show which of the items below software actually needs | Boot each CHD to its title and into play; note the first thing that goes wrong | 📝 |
| 3 | Comparison harness with Nuance | A second emulator runs the whole library; where the two disagree is where to look | Run the same discs and programs in both and compare frames, sound and memory | 📝 |
| 4 | The video sub-picture unit | DVD subtitles and menu highlights, which the enhanced movies and the Sampler's DVD menus use | VM Labs' manual; what the player's presentation engine writes; compare with the player's picture | 📝 |
| 5 | The triple and double buffer video modes (4-8), MPEG chroma interpolation (modes 17 and 19), MPEG-1 display (mode 20), video filtering, the exact fetch positions, screen timing from the video registers | Games that use them; the MPEG picture's colour detail | Item 3 shows which; the manual describes them | 📝 |
| 6 | DMA modes: sparse and byte/word linear transfers, chained pixel DMA, the triple and double buffer pixel types; pixel DMA timing | Software that uses them (logged when it does) | The manual, and probe tests on the player | 📝 |
| 7 | The MPE data cache's replacement order and its miss timing to SDRAM | Most of the 35 bench tests that do not match | The probe's cache trace tests, already recorded on the player | 🟡 |
| 8 | MPEG: the BDU's and the MCU's timing; whether frames are kept in raster order; the MCU's pixel mode and 4:3 scaling; reading the BDU's memories back; MPEG-1 inverse quantization; two stray blocks in the strobe picture | Exact video timing; software that uses the rarer modes | Probe tests that time a macroblock and read back a decoded frame on the player | 🟡 |
| 9 | The drive: CDs (Video CD, audio CD, MP3), dual-layer DVDs, the slow loads (some reads stall for 3-5 s, then retry) | Discs other than single-layer DVDs; load times | The S5L1454's data sheet and the MIC2 program | 🟡 |
| 10 | CSS in the coded data interface | Encrypted DVDs (decrypted images play) | VM Labs' manual has the registers and the steps | 📝 |
| 11 | Audio: the surround, centre and S/PDIF outputs, samples written over the Communication Bus, the FIFO, audio input; the AK4382A's set-up | Digital audio out, and exact sound | The manual; the S/PDIF capture on the lab PC | 📝 |
| 12 | Controllers: several devices on one port, analog controllers and other types, the port's timing | Games that use analog controllers | joypad-os's protocol notes; probe tests | 📝 |
| 13 | Communication Bus units: the debug controller and its watchdog, the ROM bus interface, the external host interface; bus arbitration, and contention from the video and other units | Software that uses them; exact timing | The manual; probe tests | 📝 |
| 14 | The serial peripheral bus's slave and clock stretching | Nothing on the N501 uses them so far | The manual | 📝 |
| 15 | Boot details: the `mpectl` bits MPE 0's boot loader tests, the chip's version number, the Aries 2 bugs that software can see | Exactness | The manual's MMP-L3C bug list; probe tests | 📝 |
| 16 | MPE save states: writes still on their way are not saved | A state saved between a load and the tick its result lands loses the result | Save them | 📝 |
| 17 | The front display, and the rest of the front controller's messages | The display; what commands 1-4 from the front controller do | Needs the uPD78F0233's program, which is not dumped | 🔴 needs a chip dump |
| 18 | Sally's A23 half (`90800000`) | Unknown | Read it on the player | 🔴 needs the player |
| 19 | Speed: a recompiler (DRC) for the MPEs, using MAME's UML | Tempest runs at about a fifth of real time on a Ryzen 9 5950X with the decoded instructions kept; most of the rest is executing instructions and the scheduler switching between the four MPEs every tick (about a fifth of the time), which keeps their shared buses and the Communication Bus exact | The UML back ends MAME already has; the bench and a state comparison must not change | 📝 |

Not planned: the SAA7128H video encoder (MAME takes the picture before it), the MM1540A video driver.

## Done

| Item | When |
|---|---|
| Decoded instructions kept until their memory is written (a write tap on instruction RAM), including code through the instruction cache; tag lookups through pointers. Tempest 3000 runs about a quarter faster (from 16.7% to 21% of real time during its boot); its whole state after 40 s and the bench's results are unchanged | 18 December 2026 |
| A full dump of an N501's flash over the debug link (`F0000000`-`F01FFFFF`, 2 MB in 6.5 minutes): it matches the `n501u` set byte for byte (CRC32 `bc425c42`), so that set is now checked against a player, not only against the update disc | 18 December 2026 |
| MPEG video: VLD DMA, the BDU, motion compensation, the MPEG display modes | 18 December 2026 |
| The remote, through the front controller | 18 December 2026 |
| Audio output by DMA, with the PLL1700 setting the rate | 18 December 2026 |
| The video channel's pixel format from the DMA controller (the double NUON logo) | 18 December 2026 |
