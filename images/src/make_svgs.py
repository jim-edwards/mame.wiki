#!/usr/bin/env python3
"""Draws the wiki's N501 diagrams: python3 images/src/make_svgs.py (writes images/*.svg)."""

from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent

SANS = "-apple-system, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

INK, MUTED, LINE, PAPER, PANEL = "#1f2328", "#59636e", "#d1d9e0", "#ffffff", "#f6f8fa"

# fill, stroke
BUS = {
    "main": ("#dbeafe", "#2563eb"),
    "other": ("#fef3c7", "#c2410c"),
    "both": ("#ede9fe", "#7c3aed"),
    "reserved": ("#f6f8fa", "#c8d1da"),
    "chip": ("#ffffff", "#57606a"),
    "nuon": ("#f5f3ff", "#7c3aed"),
}

# text, background
STATUS = {
    "known": ("#116329", "#dafbe1", "KNOWN"),
    "inferred": ("#7d4e00", "#fff8c5", "INFERRED"),
    "unknown": ("#a40e26", "#ffebe9", "UNKNOWN"),
}


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h = w, h
        self.parts = []
        self.title = title
        self.defs = []

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill, stroke, r=6, dash=None, sw=1.5):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, size=13, fill=INK, weight=400, anchor="start", mono=False, italic=False):
        fam = MONO if mono else SANS
        st = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{fill}" '
                 f'font-weight="{weight}" text-anchor="{anchor}"{st}>{escape(s)}</text>')

    def line(self, x1, y1, x2, y2, stroke=MUTED, sw=1.5, dash=None, arrow=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = ""
        if arrow in ("end", "both"):
            m += f' marker-end="url(#arrow-{stroke[1:]})"'
        if arrow in ("start", "both"):
            m += f' marker-start="url(#arrow-{stroke[1:]})"'
            self._marker(stroke, start=True)
        if arrow:
            self._marker(stroke)
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}{m}/>')

    def _marker(self, color, start=False):
        mid = f"arrow-{color[1:]}"
        if any(mid in d for d in self.defs):
            return
        self.defs.append(
            f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>')

    def badge(self, x, y, status, anchor="start"):
        fg, bg, label = STATUS[status]
        w = 14 + 7.6 * len(label)
        if anchor == "end":
            x -= w
        self.add(f'<rect x="{x}" y="{y - 13}" width="{w}" height="18" rx="9" fill="{bg}" stroke="{fg}" stroke-width="1"/>')
        self.text(x + w / 2, y, label, size=10.5, fill=fg, weight=700, anchor="middle")
        return w

    def header(self, title, subtitle):
        self.text(28, 40, title, size=21, weight=700)
        self.text(28, 63, subtitle, size=13, fill=MUTED)

    def legend(self, x, y, items):
        for kind, label in items:
            if kind in STATUS:
                w = self.badge(x, y + 4, kind)
                self.text(x + w + 8, y + 4, label, size=12, fill=MUTED)
                x += w + 16 + 6.4 * len(label)
            else:
                fill, stroke = BUS[kind]
                self.rect(x, y - 9, 18, 16, fill, stroke, r=3)
                self.text(x + 25, y + 4, label, size=12, fill=MUTED)
                x += 40 + 6.4 * len(label)

    def save(self, name):
        hatch = ('<pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                 '<rect width="8" height="8" fill="#f6f8fa"/><line x1="0" y1="0" x2="0" y2="8" stroke="#d1d9e0" stroke-width="3"/></pattern>')
        body = "\n".join(self.parts)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.title)}">\n'
               f'<title>{escape(self.title)}</title>\n<defs>{hatch}{"".join(self.defs)}</defs>\n'
               f'<rect x="0.5" y="0.5" width="{self.w - 1}" height="{self.h - 1}" rx="12" fill="{PAPER}" stroke="{LINE}"/>\n'
               f'{body}\n</svg>\n')
        (OUT / name).write_text(svg)


def address_space():
    s = Svg(1000, 945, "NUON address space on the Samsung DVD-N501")
    s.header("NUON address space on the DVD-N501",
             "One 32-bit space seen by every MPE, split between two buses. Not to scale.")
    s.legend(28, 96, [("main", "Main Bus"), ("other", "Other Bus"), ("both", "both buses"),
                      ("reserved", "reserved")])
    s.legend(560, 96, [("known", ""), ("inferred", ""), ("unknown", "")])

    x0, bw = 160, 300   # the bar
    nx = 500            # the N501 column
    s.text(x0 + bw / 2, 132, "Architecture (all NUON chips)", size=12, fill=MUTED, weight=600, anchor="middle")
    s.text(nx, 132, "Fitted on the N501", size=12, fill=MUTED, weight=600)

    rows = [
        # start, end, height, bus, label, sublabel, [n501 lines], status
        ("00000000", "1FFFFFFF", 34, "reserved", "Reserved", "", [], None),
        ("20000000", "2FFFFFFF", 150, "both", "MPE local memory", "8 MB window per MPE",
         ["4 MPEs fitted: MPE 0 to MPE 3", "Each window shows that MPE's own local memory",
          "(see the MPE local memory diagram)"], "known"),
        ("30000000", "3FFFFFFF", 34, "reserved", "Reserved", "", [], None),
        ("40000000", "7FFFFFFF", 92, "main", "Main Bus DRAM", "media memory, 1 GB space",
         ["NIC12 SDRAM, 8 MB at 40000000-407FFFFF", "16-bit, on the NUON's SDRAM pins;", "frame buffers up to 4071C000+"], "known"),
        ("80000000", "8FFFFFFF", 92, "other", "System Bus DRAM", "256 MB space",
         ["NIC2 SDRAM, 8 MB at 80000000-807FFFFF", "16-bit; BIOS jump table at 80000000,", "BIOS runs at 80785000"], "known"),
        ("90000000", "9FFFFFFF", 70, "other", "System ROM / SRAM 0", "chip select 0",
         ["NIC7 ‘Sally’ bridge: registers on A2-A6", "and A23, data on D16-23. Links to the", "host CPU and the front panel"], "known"),
        ("A0000000", "AFFFFFFF", 50, "other", "System ROM / SRAM 1", "chip select 1",
         ["Nothing fitted (a test point only)"], "known"),
        ("B0000000", "EFFFFFFF", 34, "reserved", "Reserved", "", [], None),
        ("F0000000", "F0FFFFFF", 92, "other", "ROM bus", "BIOS and audio wave tables",
         ["NIC11 AT49BV1614 flash, 2 MB, repeating", "every 2 MB: 8-bit bus, A0-A20 latched", "(see the flash layout diagram)"], "known"),
        ("F1000000", "FFEFFFFF", 34, "reserved", "Reserved", "", [], None),
        ("FFF00000", "FFFFFFFF", 62, "other", "Other Bus IO", "1 MB",
         ["Registers not documented in the manual"], "unknown"),
    ]
    y = 146
    for start, end, h, bus, label, sub, n501, status in rows:
        fill, stroke = BUS[bus]
        if bus == "reserved":
            s.rect(x0, y, bw, h, "url(#hatch)", stroke, r=0, sw=1)
            s.text(x0 + bw / 2, y + h / 2 + 4, label, size=12, fill=MUTED, anchor="middle", italic=True)
        else:
            s.rect(x0, y, bw, h, fill, stroke, r=0, sw=1.5)
            s.text(x0 + 14, y + 22, label, size=14, weight=700)
            if sub:
                s.text(x0 + 14, y + 40, sub, size=12, fill=MUTED)
        if bus == "both":
            for i, (a, name) in enumerate([("20000000", "MPE 0"), ("20800000", "MPE 1"),
                                           ("21000000", "MPE 2"), ("21800000", "MPE 3")]):
                bx = x0 + 14 + i * 70
                s.rect(bx, y + 56, 62, 46, "#ffffff", stroke, r=4, sw=1)
                s.text(bx + 31, y + 75, name, size=12, weight=700, anchor="middle")
                s.text(bx + 31, y + 93, a, size=9.5, fill=MUTED, anchor="middle", mono=True)
            s.text(x0 + 14, y + 124, "21C00000-2FFFFFFF: ids for MPEs 4-31", size=11.5, fill=MUTED)
            s.text(x0 + 14, y + 140, "(no MPE fitted on Aries 2)", size=11.5, fill=MUTED)
        s.text(x0 - 10, y + 13, start, size=12, anchor="end", mono=True, fill=INK)
        if n501:
            s.line(x0 + bw, y + 18, nx - 6, y + 18, stroke=LINE, sw=1, dash="3 3")
            ty = y + 22
            for i, ln in enumerate(n501):
                s.text(nx + (0 if i else 0), ty, ln, size=13 if i == 0 else 12,
                       weight=600 if i == 0 else 400, fill=INK if i == 0 else MUTED, mono=False)
                ty += 18
            if status:
                s.badge(970, y + 22, status, anchor="end")
        y += h
    s.text(x0 - 10, y + 4, "FFFFFFFF", size=12, anchor="end", mono=True)
    s.text(28, y + 32, "Sources: VM Labs NUON architecture manual rev. 26, the N501 service manual's schematics "
           "and the N501 firmware update release.", size=11.5, fill=MUTED)
    s.save("nuon-address-space.svg")


def mpe_local():
    s = Svg(1000, 600, "MPE local memory map")
    s.header("MPE local memory", "Every MPE sees its own memory here, as if it were MPE 0. "
             "Code runs only from this space.")
    x0, bw = 160, 330
    rows = [
        ("20000000", 54, "dtrom", "Data ROM", "MPE 0 only: math and audio tables", "unknown"),
        ("20100000", 54, "dtram", "Data RAM", "", "known"),
        ("20200000", 54, "irom", "Instruction ROM", "boot loader, size unknown", "unknown"),
        ("20300000", 54, "iram", "Instruction RAM", "", "known"),
        ("20400000", 50, "dtags", "Data cache tags", "MPE 0 and MPE 3", "known"),
        ("20480000", 50, "itags", "Instruction cache tags", "MPE 0 and MPE 3", "known"),
        ("20500000", 54, "ctlreg", "Control registers", "one per 16 bytes, up to 20500FF0", "known"),
        ("20600000", 44, None, "Reserved", "", None),
    ]
    y = 96
    for start, h, lab, name, note, status in rows:
        if lab is None:
            s.rect(x0, y, bw, h, "url(#hatch)", BUS["reserved"][1], r=0, sw=1)
            s.text(x0 + bw / 2, y + h / 2 + 4, name, size=12, fill=MUTED, anchor="middle", italic=True)
        else:
            fill, stroke = ("#fff1f0", "#cf222e") if status == "unknown" else BUS["both"]
            s.rect(x0, y, bw, h, fill, stroke, r=0, dash="5 3" if status == "unknown" else None)
            s.text(x0 + 14, y + 22, lab, size=13, weight=700, mono=True)
            s.text(x0 + 84, y + 22, name, size=13, weight=600)
            if note:
                s.text(x0 + 84, y + 40, note, size=11.5, fill=MUTED)
        s.text(x0 - 10, y + 13, start, size=12, anchor="end", mono=True)
        y += h
    s.text(x0 - 10, y + 4, "207FFFFF", size=12, anchor="end", mono=True)
    s.text(x0 - 120, y + 30, "Each window is 1 MB and only its start is populated. How the rest of a window decodes is unknown.",
           size=11.5, fill=MUTED)

    # sizes per MPE
    gx = 560
    s.text(gx, 112, "Fitted sizes on Aries 2 (bytes)", size=14, weight=700)
    cols = [("dtrom", "#cf222e"), ("dtram", "#7c3aed"), ("iram", "#2563eb"), ("tags", "#57606a")]
    sizes = {0: (16384, 8192, 8192, 1024), 1: (0, 4096, 4096, 0), 2: (0, 4096, 4096, 0), 3: (0, 4096, 4096, 512)}
    scale = 300 / 16384
    yy = 140
    for i, (name, color) in enumerate(cols):
        s.rect(gx + i * 95, yy - 10, 12, 12, color, color, r=2)
        s.text(gx + i * 95 + 18, yy, name, size=12, fill=MUTED, mono=True)
    yy = 176
    for mpe in range(4):
        s.text(gx, yy + 4, f"MPE {mpe}", size=13, weight=700)
        for i, (name, color) in enumerate(cols):
            v = sizes[mpe][i]
            by = yy - 12 + i * 13
            if v:
                s.rect(gx + 60, by, max(v * scale, 3), 10, color, color, r=2, sw=0.5)
                s.text(gx + 66 + v * scale, by + 9, f"{v // 1024}K" if v >= 1024 else f"{v}", size=10.5, fill=MUTED)
        yy += 70
    s.text(gx, yy - 6, "tags: each of the data and instruction tag RAMs", size=11.5, fill=MUTED)
    s.text(gx, yy + 12, "Aries 3 drops the data ROM and enlarges the RAMs.", size=11.5, fill=MUTED)
    w = s.badge(gx, yy + 40, "unknown")
    s.text(gx + w + 10, yy + 40, "neither ROM has been dumped", size=12, fill=MUTED)
    s.save("mpe-local-memory.svg")


def flash():
    s = Svg(1000, 470, "N501 flash layout")
    s.header("NIC11 flash (2 MB) at F0000000",
             "Layout of the firmware update release (BIOS 1.3.52). Offsets from F0000000.")
    x0, w, y, h = 40, 920, 110, 64
    total = 0x200000

    def X(off):
        return x0 + w * off / total

    parts = [
        (0x000000, 0x030000, "boot", "#ede9fe", "#7c3aed"),
        (0x030000, 0x040000, "dir", "#fef3c7", "#c2410c"),
        (0x040000, 0x060000, "hal", "#dbeafe", "#2563eb"),
        (0x060000, 0x0B0000, "pe", "#dbeafe", "#2563eb"),
        (0x0B0000, 0x120000, "target", "#dbeafe", "#2563eb"),
        (0x120000, 0x200000, "ui.dat (data ends at 1FC633)", "#dafbe1", "#1a7f37"),
    ]
    for a, b, name, fill, stroke in parts:
        s.rect(X(a), y, X(b) - X(a), h, fill, stroke, r=0)
        s.text((X(a) + X(b)) / 2, y + h / 2 + 5, name, size=13, weight=700, anchor="middle")
        if a == 0x030000:
            s.text(X(a), y - 8, f"{a:06X}", size=11, mono=True, anchor="middle", fill=MUTED)
        else:
            s.text(X(a), y + h + 18, f"{a:06X}", size=11, mono=True, anchor="start" if a == 0 else "middle", fill=MUTED)
    s.text(X(total), y + h + 18, "200000", size=11, mono=True, anchor="end", fill=MUTED)

    desc = [
        ("boot", "000000-02FFFF", "MPE boot code, SDRAM and clock setup, BIOS loader and BIOS"),
        ("dir", "030000", "NUONROM-DISK directory; entries count from here"),
        ("hal", "040000", "Samsung HAL 1.3.52 (COFF): drive, tray, IR remote, EEPROM settings"),
        ("pe", "060000", "VM Labs Presentation Engine 1.3.51 (COFF): MPEG, AC-3, subpictures"),
        ("target", "0B0000", "Samsung's player application (COFF, about 820 KB of code)"),
        ("ui.dat", "120000", "The player's menus: 149 files (images, palettes, fonts, strings, scripts)"),
    ]
    yy = 236
    for name, off, d in desc:
        s.text(40, yy, name, size=13, weight=700, mono=True)
        s.text(120, yy, off, size=12, mono=True, fill=MUTED)
        s.text(250, yy, d, size=13)
        yy += 24

    # zoom into the boot block
    zx, zy = 40, yy + 12
    s.text(zx, zy, "Inside the boot block", size=13, weight=700)
    marks = [("000000", "MPE boot stub"), ("000800", "SDRAM and clock setup"), ("000CC0", "BIOS data, copied to 80780000"),
             ("004200", "loader: jump table to 80000000"), ("006060", "BIOS 1.3.52, copied to 80785000")]
    bx = zx
    for off, label in marks:
        s.rect(bx, zy + 12, 178, 44, "#f5f3ff", "#7c3aed", r=4, sw=1)
        s.text(bx + 8, zy + 30, off, size=11.5, mono=True, weight=700)
        s.text(bx + 8, zy + 47, label, size=11, fill=MUTED)
        bx += 184
    s.save("n501-flash.svg")


def host_map():
    s = Svg(1000, 560, "TMP91C219F host CPU memory map")
    s.header("Host CPU (MIC1, TMP91C219F) memory map",
             "The drive controller. 8-bit bus with A0-A19 wired, so devices repeat every 1 MB; windows as MIC2 sets them up.")
    x0, bw = 160, 340
    rows = [
        ("000000", 48, "Internal IO", "4 KB of on-chip registers", "known", BUS["chip"]),
        ("001000", 48, "Internal RAM", "2 KB; stack at 001180", "known", BUS["chip"]),
        ("001800", 60, "No device", "outside the enabled windows", "known", BUS["reserved"]),
        ("400000", 76, "CS3: SIC1 host port", "KS1454 DSP; A0 picks index or data. The", "known", BUS["main"]),
        ("800000", 64, "No device", "CS0 and CS1 get windows here but are never enabled", "known", BUS["reserved"]),
        ("F80000", 64, "CS2: MIC2 flash", "256 KB A290021T, at F80000 and FC0000", "known", BUS["other"]),
        ("FFFF00", 44, "Vector table", "256 bytes, the top of the flash", "known", BUS["other"]),
    ]
    y = 96
    for start, h, name, note, status, (fill, stroke) in rows:
        s.rect(x0, y, bw, h, fill, stroke, r=0)
        s.text(x0 + 14, y + 21, name, size=14, weight=700)
        s.text(x0 + 14, y + 39, note, size=11.5, fill=MUTED)
        if start == "400000":
            s.text(x0 + 14, y + 55, "program uses 500000-500001; waits from DSPWAIT", size=11.5, fill=MUTED)
        s.text(x0 - 10, y + 13, start, size=12, anchor="end", mono=True)
        s.badge(x0 + bw - 10, y + 21, status, anchor="end")
        y += h
    s.text(x0 - 10, y + 4, "FFFFFF", size=12, anchor="end", mono=True)
    gx = 545
    notes = [
        ("Other connections", ["Serial channel 0 to Sally, the NUON's bridge:",
                               "SRQ0 out on P71, RRQ0 in on INT1",
                               "RF amp (RIC1) over P83-P85",
                               "AN0-AN3: SENSE, SLOCK, MIRR, RFO",
                               "Reset (MRST) from the front controller"]),
        ("What the program does", ["Ticks a 1 ms timer interrupt (TMRA01, level 6)",
                                   "Writes SIC1 registers A8 and BE, polls D9"]),
        ("Open questions", ["SIC1's registers and what D9 reports",
                            "Sally's protocol",
                            "Which pin the DSP's interrupt reaches (INT0?)"]),
    ]
    yy = 116
    for head, lines in notes:
        s.text(gx, yy, head, size=14, weight=700)
        yy += 22
        for ln in lines:
            s.text(gx, yy, ln, size=12.5, fill=MUTED)
            yy += 19
        yy += 14
    s.save("host-cpu-map.svg")


def board():
    s = Svg(1000, 700, "Samsung DVD-N501 block diagram")
    s.header("DVD-N501 main board", "Chips by board location and how they connect, from the service manual's schematics.")

    def box(x, y, w, h, loc, name, note, kind="chip", dash=None):
        fill, stroke = BUS[kind]
        s.rect(x, y, w, h, fill, stroke, r=8, dash=dash)
        s.text(x + 12, y + 21, loc, size=11, fill=MUTED, weight=700, mono=True)
        s.text(x + 12 + 7.2 * len(loc) + 8, y + 21, name, size=13.5, weight=700)
        if note:
            for i, ln in enumerate(note.split("\n")):
                s.text(x + 12, y + 40 + i * 16, ln, size=11.5, fill=MUTED)

    def label(x, y, t, anchor="middle", fill=MUTED):
        s.text(x, y, t, size=11, fill=fill, anchor=anchor)

    k = "#57606a"
    # top row
    box(40, 90, 240, 70, "MIC2", "A290021T flash", "256 KB host program, read only")
    box(380, 90, 260, 70, "MIC1", "TMP91C219F", "host CPU, 20 MHz: drive and servo")
    box(730, 90, 230, 70, "FIC1", "uPD780232", "front panel: VFD, keys, IR remote,\nresets the board (JACK board)")
    # Sally
    box(420, 186, 180, 50, "NIC7", "KS999F ‘Sally’", "System Bus to serial bridge")
    # left column
    box(40, 200, 240, 56, "RIC1", "KS1462 RF amp", "laser pick-up signals")
    box(40, 290, 240, 82, "SIC1", "KS1454 DSP", "servo, DVD/CD decoder,\n33.8688 MHz; drives SIC3 motors")
    box(40, 406, 240, 56, "SIC2", "EDO DRAM, 512 KB", "SIC1's buffer")
    box(40, 600, 240, 62, "JIC2", "74HC244", "to CN9: two controller ports")
    # NUON
    s.rect(380, 262, 260, 250, *BUS["nuon"], r=10, sw=2.5)
    s.text(510, 290, "NIC1  NUON Aries 2.1", size=15, weight=700, anchor="middle")
    s.text(510, 309, "XCMMP-L3CZP, 108 MHz in", size=12, fill=MUTED, anchor="middle")
    for i, m in enumerate(["MPE 0", "MPE 1", "MPE 2", "MPE 3"]):
        bx = 396 + i * 60
        s.rect(bx, 322, 52, 36, "#ffffff", "#7c3aed", r=4, sw=1)
        s.text(bx + 26, 345, m, size=11.5, weight=700, anchor="middle")
    for i, ln in enumerate(["Coded data in from SIC1", "Video out (CCIR 656), audio out (I2S)", "I2C on GPIO 2 and 3",
                            "Controller ports"]):
        s.text(396, 384 + i * 18, ln, size=11.5, fill=MUTED)
    s.text(396, 466, "Not dumped: instruction ROM,", size=11.5, fill=MUTED)
    s.text(396, 482, "MPE 0 data ROM", size=11.5, fill=MUTED)
    # right column
    box(730, 262, 230, 56, "VIC1", "SAA7128H", "video encoder, then MM1540A")
    box(730, 342, 230, 56, "AIC1", "AK4382A DAC", "stereo out; set up by FIC1")
    box(730, 422, 230, 56, "NIC13", "PLL1700E", "audio clocks from 27 MHz")
    box(730, 502, 230, 56, "NIC5", "KS24C021 EEPROM", "256 B settings, I2C address A0")
    # bottom row
    box(380, 600, 125, 62, "NIC12", "SDRAM", "8 MB, Main Bus", kind="main")
    box(515, 600, 125, 62, "NIC2", "SDRAM", "8 MB, System Bus", kind="other")
    box(730, 600, 110, 62, "NIC8-10", "", "74VHC574 x3\naddress latches")
    box(850, 600, 110, 62, "NIC11", "Flash", "2 MB")

    # host side
    s.line(280, 125, 380, 125, k, arrow="both")
    label(330, 117, "CS2")
    s.line(380, 145, 280, 222, k, arrow="end")
    label(318, 168, "serial", anchor="end")
    s.line(395, 160, 280, 312, k, arrow="both")
    label(300, 262, "CS3 host port", anchor="start")
    s.line(160, 256, 160, 290, k, arrow="end")
    s.line(160, 372, 160, 406, k, arrow="both")
    # Sally links
    s.line(480, 160, 480, 186, k, arrow="both")
    label(474, 178, "SIO0", anchor="end")
    s.line(760, 160, 600, 211, k, arrow="both")
    label(700, 200, "SIO1, via CN8")
    s.line(510, 236, 510, 262, BUS["other"][1], arrow="both")
    label(518, 254, "chip select 0, GPIO 0/1", anchor="start", fill=BUS["other"][1])
    # disc data
    s.line(280, 340, 380, 340, k, arrow="end")
    label(330, 332, "disc data")
    label(330, 356, "8-bit, CDI")
    # NUON outputs
    s.line(640, 290, 730, 290, k, arrow="end")
    label(685, 282, "CCIR 656")
    s.line(640, 370, 730, 370, k, arrow="end")
    label(685, 362, "I2S")
    s.line(640, 450, 730, 450, k, arrow="both")
    label(685, 442, "27 MHz")
    s.line(640, 490, 700, 490, k)
    s.line(700, 304, 700, 530, k)
    s.line(700, 304, 730, 304, k, arrow="end")
    s.line(700, 530, 730, 530, k, arrow="end")
    label(706, 520, "I2C", anchor="start")
    s.line(975, 125, 975, 370, k)
    s.line(960, 125, 975, 125, k)
    s.line(975, 370, 960, 370, k, arrow="end")
    # memory
    s.line(442, 512, 442, 600, BUS["main"][1], arrow="both")
    label(447, 560, "Main Bus", anchor="start", fill=BUS["main"][1])
    s.line(578, 512, 578, 600, BUS["other"][1], arrow="both")
    label(583, 560, "System Bus", anchor="start", fill=BUS["other"][1])
    s.line(640, 505, 760, 600, k, arrow="end")
    label(700, 585, "ROM bus", anchor="end")
    s.line(840, 631, 850, 631, k, arrow="end")
    s.line(380, 500, 280, 620, k, arrow="both")
    label(318, 580, "Polyface", anchor="end")
    s.text(28, 690, "From the N501 service manual (AH68-00885A, May 2001). FIC1's MRST resets MIC1, Sally and the NUON.",
           size=11.5, fill=MUTED)
    s.save("n501-board.svg")


if __name__ == "__main__":
    address_space()
    mpe_local()
    flash()
    host_map()
    board()
