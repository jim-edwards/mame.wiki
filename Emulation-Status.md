What MAME's NUON emulation does not do yet, in the order we plan to work on it. Each item says what needs it and how we expect to find out how the hardware behaves. Status: 📝 not started · 🟡 partly done · 🔴 needs new hardware work · 🟢 done.

Tried so far in MAME: Tempest 3000 (boots, plays, music), the Interactive Sampler (intro, menu, the player's strobe), VM Labs' Chomp sample (quickload), the player's own menus with the remote, and the nuon-probe bench (815 of 850 tests match an N501). Nothing else has been run yet.

## Order of work

| # | Item | Why now | How | Status |
|---|---|---|---|---|
| 1 | Front panel button codes | The remote works but the front panel's buttons do not | Read the HAL's remote queue over the debug link while each button is pressed | 🔴 needs the player |
| 2 | A cache of decoded MPE instructions | Tempest runs at about 1/12 of real time on a Ryzen 9 5950X, and about half of that time is spent fetching and decoding instructions again each time they run; every test after this goes faster | Decode each instruction packet once and keep it until its instruction RAM is written | 📝 |
| 3 | Run every disc in the software list | Only two discs have been tried; the rest will show which of the items below software actually needs | Boot each CHD to its title and into play; note the first thing that goes wrong | 📝 |
| 4 | Comparison harness with Nuance | A second emulator runs the whole library; where the two disagree is where to look | Run the same discs and programs in both and compare frames, sound and memory | 📝 |
| 5 | The video sub-picture unit | DVD subtitles and menu highlights, which the enhanced movies and the Sampler's DVD menus use | VM Labs' manual; what the player's presentation engine writes; compare with the player's picture | 📝 |
| 6 | The triple and double buffer video modes (4-8), MPEG chroma interpolation (modes 17 and 19), MPEG-1 display (mode 20), video filtering, the exact fetch positions, screen timing from the video registers | Games that use them; the MPEG picture's colour detail | Item 3 shows which; the manual describes them | 📝 |
| 7 | DMA modes: sparse and byte/word linear transfers, chained pixel DMA, the triple and double buffer pixel types; pixel DMA timing | Software that uses them (logged when it does) | The manual, and probe tests on the player | 📝 |
| 8 | The MPE data cache's replacement order and its miss timing to SDRAM | Most of the 35 bench tests that do not match | The probe's cache trace tests, already recorded on the player | 🟡 |
| 9 | MPEG: the BDU's and the MCU's timing; whether frames are kept in raster order; the MCU's pixel mode and 4:3 scaling; reading the BDU's memories back; MPEG-1 inverse quantization; two stray blocks in the strobe picture | Exact video timing; software that uses the rarer modes | Probe tests that time a macroblock and read back a decoded frame on the player | 🟡 |
| 10 | The drive: CDs (Video CD, audio CD, MP3), dual-layer DVDs, the slow loads (some reads stall for 3-5 s, then retry) | Discs other than single-layer DVDs; load times | The S5L1454's data sheet and the MIC2 program | 🟡 |
| 11 | CSS in the coded data interface | Encrypted DVDs (decrypted images play) | VM Labs' manual has the registers and the steps | 📝 |
| 12 | Audio: the surround, centre and S/PDIF outputs, samples written over the Communication Bus, the FIFO, audio input; the AK4382A's set-up | Digital audio out, and exact sound | The manual; the S/PDIF capture on the lab PC | 📝 |
| 13 | Controllers: several devices on one port, analog controllers and other types, the port's timing | Games that use analog controllers | joypad-os's protocol notes; probe tests | 📝 |
| 14 | Communication Bus units: the debug controller and its watchdog, the ROM bus interface, the external host interface; bus arbitration, and contention from the video and other units | Software that uses them; exact timing | The manual; probe tests | 📝 |
| 15 | The serial peripheral bus's slave and clock stretching | Nothing on the N501 uses them so far | The manual | 📝 |
| 16 | Boot details: the `mpectl` bits MPE 0's boot loader tests, the chip's version number, the Aries 2 bugs that software can see | Exactness | The manual's MMP-L3C bug list; probe tests | 📝 |
| 17 | MPE save states: writes still on their way are not saved | A state saved between a load and the tick its result lands loses the result | Save them | 📝 |
| 18 | The front display, and the rest of the front controller's messages | The display; what commands 1-4 from the front controller do | Needs the uPD78F0233's program, which is not dumped | 🔴 needs a chip dump |
| 19 | Sally's A23 half (`90800000`) | Unknown | Read it on the player | 🔴 needs the player |

Not planned: the SAA7128H video encoder (MAME takes the picture before it), the MM1540A video driver.

## Done

| Item | When |
|---|---|
| A full dump of an N501's flash over the debug link (`F0000000`-`F01FFFFF`, 2 MB in 6.5 minutes): it matches the `n501u` set byte for byte (CRC32 `bc425c42`), so that set is now checked against a player, not only against the update disc | 18 December 2026 |
| MPEG video: VLD DMA, the BDU, motion compensation, the MPEG display modes | 18 December 2026 |
| The remote, through the front controller | 18 December 2026 |
| Audio output by DMA, with the PLL1700 setting the rate | 18 December 2026 |
| The video channel's pixel format from the DMA controller (the double NUON logo) | 18 December 2026 |
