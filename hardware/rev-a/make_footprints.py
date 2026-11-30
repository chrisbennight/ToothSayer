"""Make the revision A footprints corrected to the manufacturers' land patterns.

Usage: python3 make_footprints.py [kicad_dir] [out_dir]

Reads the EasyEDA imports in <kicad_dir>/lcsc.pretty and writes corrected copies
to <out_dir> (default <kicad_dir>/toothsayer.pretty). Each copy keeps the
import's silkscreen, fabrication outline and 3D model; its copper is replaced
with the land pattern cited below, and its courtyard (the keep-out outline that
placement checks use) is redrawn around the body and the new copper.
tests/test_footprints.py regenerates the files and checks they match.
Standard library only.
"""

import math
import pathlib
import re
import sys
import uuid

HERE = pathlib.Path(__file__).resolve().parent
COURTYARD_MARGIN = 0.1  # IPC-7351 least-density courtyard excess, chosen to keep the board small
COURTYARD_GRID = 0.01


def fmt(value):
    text = ("%.4f" % value).rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def blocks(text, head):
    """Yield (start, end) of each s-expression in text that starts with head."""
    i = 0
    while True:
        start = text.find(head, i)
        if start < 0:
            return
        depth, j = 0, start
        while True:
            c = text[j]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            elif c == '"':
                j = text.index('"', j + 1)
            j += 1
        yield start, j + 1
        i = j + 1


class Footprint:
    """Copper for one footprint, with a stable identity for each generated item."""

    def __init__(self, name):
        self.name = name
        self.items = []
        self.extent = []  # (x, y) points the copper reaches

    def uid(self):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "toothsayer/%s/%d" % (self.name, len(self.items))))

    def rect(self, num, x, y, w, h, mask=None, rot=0):
        margin = "\n\t\t(solder_mask_margin %s)" % fmt(mask) if mask is not None else ""
        at = "(at %s %s%s)" % (fmt(x), fmt(y), " %s" % fmt(rot) if rot else "")
        self.items.append('\t(pad "%s" smd rect\n\t\t%s\n\t\t(size %s %s)\n\t\t(layers "F.Cu" "F.Mask" "F.Paste")%s\n\t\t(uuid "%s")\n\t)\n'
                          % (num, at, fmt(w), fmt(h), margin, self.uid()))
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for a, b in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
            self.extent.append((x + a * c - b * s, y + a * s + b * c))

    def circle(self, num, x, y, d, mask=None):
        margin = "\n\t\t(solder_mask_margin %s)" % fmt(mask) if mask is not None else ""
        self.items.append('\t(pad "%s" smd circle\n\t\t(at %s %s)\n\t\t(size %s %s)\n\t\t(layers "F.Cu" "F.Mask" "F.Paste")%s\n\t\t(uuid "%s")\n\t)\n'
                          % (num, fmt(x), fmt(y), fmt(d), fmt(d), margin, self.uid()))
        self.extent += [(x - d / 2, y - d / 2), (x + d / 2, y + d / 2)]

    def polygon(self, num, ax, ay, points):
        rel = " ".join("(xy %s %s)" % (fmt(px - ax), fmt(py - ay)) for px, py in points)
        self.items.append('\t(pad "%s" smd custom\n\t\t(at %s %s)\n\t\t(size 0.1 0.1)\n\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n'
                          '\t\t(options\n\t\t\t(clearance outline)\n\t\t\t(anchor circle)\n\t\t)\n\t\t(primitives\n\t\t\t(gr_poly\n\t\t\t\t(pts %s)\n'
                          '\t\t\t\t(width 0)\n\t\t\t\t(fill yes)\n\t\t\t)\n\t\t)\n\t\t(uuid "%s")\n\t)\n'
                          % (num, fmt(ax), fmt(ay), rel, self.uid()))
        self.extent += points



def layer_of(block):
    m = re.search(r'\(layer "([^"]+)"\)', block)
    return m.group(1) if m else None


def build(source, footprint, description, body_size, src_dir, out_dir):
    """Write footprint, keeping the import's graphics. body_size is the datasheet's
    maximum package outline (width along x, height along y), centred on the origin."""
    text = (src_dir / source).read_text(encoding="utf-8")
    pads = list(blocks(text, "\t(pad "))
    if not pads:
        raise SystemExit("no pads in " + source)
    text = text[: pads[0][0]] + "".join(footprint.items) + text[pads[-1][1]:]

    # Drop the import's courtyard; the new one is drawn below.
    courtyard_spans = []
    for head in ("\t(fp_line", "\t(fp_rect", "\t(fp_poly", "\t(fp_arc", "\t(fp_circle"):
        for start, end in blocks(text, head):
            if layer_of(text[start:end]) == "F.CrtYd":
                courtyard_spans.append((start, end))
    for start, end in sorted(courtyard_spans, reverse=True):
        text = text[:start] + text[end:]
    bw, bh = body_size
    body = [(-bw / 2, -bh / 2), (bw / 2, bh / 2)]
    points = body + footprint.extent
    lo_x = math.floor((min(p[0] for p in points) - COURTYARD_MARGIN) / COURTYARD_GRID) * COURTYARD_GRID
    lo_y = math.floor((min(p[1] for p in points) - COURTYARD_MARGIN) / COURTYARD_GRID) * COURTYARD_GRID
    hi_x = math.ceil((max(p[0] for p in points) + COURTYARD_MARGIN) / COURTYARD_GRID) * COURTYARD_GRID
    hi_y = math.ceil((max(p[1] for p in points) + COURTYARD_MARGIN) / COURTYARD_GRID) * COURTYARD_GRID
    courtyard = ('\t(fp_rect\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(stroke\n\t\t\t(width 0.05)\n\t\t\t(type solid)\n\t\t)\n'
                 '\t\t(fill no)\n\t\t(layer "F.CrtYd")\n\t\t(uuid "%s")\n\t)\n'
                 % (fmt(lo_x), fmt(lo_y), fmt(hi_x), fmt(hi_y), footprint.uid()))
    first_pad = text.find("\t(pad ")
    text = text[:first_pad] + courtyard + text[first_pad:]

    old_name = source[: -len(".kicad_mod")]
    text = text.replace('(footprint "%s"' % old_name, '(footprint "%s"' % footprint.name, 1)
    text = text.replace('(footprint "lcsc:%s"' % old_name, '(footprint "%s"' % footprint.name, 1)
    descr = '(descr "%s Graphics and 3D model from the JLCEDA/EasyEDA Official Library footprint %s.")' % (description, old_name)
    existing = next(blocks(text, "(descr "), None)
    if existing:
        text = text[: existing[0]] + descr + text[existing[1]:]
    else:
        text = text.replace("\n", "\n\t" + descr + "\n", 1)
    (out_dir / (footprint.name + ".kicad_mod")).write_text(text, encoding="utf-8")


def make(kicad_dir, out_dir):
    src = kicad_dir / "lcsc.pretty"
    out_dir.mkdir(parents=True, exist_ok=True)

    # TI BQ25157, package YFP0020 (TI drawing 4222895, example board layout):
    # 0.23 mm round non-solder-mask-defined lands, 0.4 mm pitch, mask 0.05 mm per side.
    fp = Footprint("BQ25157_DSBGA-20_YFP0020")
    for col, letter in enumerate("ABCDE"):
        for row in range(1, 5):
            fp.circle("%s%d" % (letter, row), -0.8 + 0.4 * col, 0.6 - 0.4 * (row - 1), 0.23, mask=0.05)
    build("DSBGA-20_L2.0-W1.6-R4-C5-P0.40-BL-1.kicad_mod", fp,
          "TI BQ25157 YFP0020 DSBGA-20, 0.4 mm pitch. Lands 0.23 mm round, non-solder-mask-defined, mask 0.05 mm per side (TI 4222895 example board layout).",
          (2.045, 1.645), src, out_dir)  # body D x E maximum (datasheet package option table)

    # H7VL10B datasheet Rev 2.0 p3, suggested pad layout: J 0.50-0.60, M 0.55-0.65, gap K 0.25-0.35.
    fp = Footprint("H7VL10B_DFN1006-2L")
    fp.rect("1", -0.425, 0, 0.55, 0.60)
    fp.rect("2", 0.425, 0, 0.55, 0.60)
    build("DFN1006-2L-BI.kicad_mod", fp,
          "H7VL10B DFN1006-2L. Pads 0.55 x 0.60 mm, gap 0.30 mm (datasheet Rev 2.0 p3, suggested pad layout, mid-range).",
          (1.05, 0.65), src, out_dir)  # body A x B maximum (datasheet p3)

    # ST LIS2DUX12 (DS14071 Rev 6 fig 19): package pads 0.275 mm, 0.5 mm pitch. TN0018 Rev 8 sec 3.7:
    # land length = pad + 0.1 mm. Width pad + 0.05 mm keeps gaps >= 0.15 mm (JLCPCB). Mask 0.025 mm per side.
    fp = Footprint("LIS2DUX12_LGA-12_2x2")
    length, width = 0.375, 0.325
    for num, (x, y) in (("1", (-0.7625, -0.75)), ("2", (-0.7625, -0.25)), ("3", (-0.7625, 0.25)), ("4", (-0.7625, 0.75)),
                        ("7", (0.7625, 0.75)), ("8", (0.7625, 0.25)), ("9", (0.7625, -0.25)), ("10", (0.7625, -0.75))):
        fp.rect(num, x, y, length, width, mask=0.025)
    for num, (x, y) in (("5", (-0.25, 0.7625)), ("6", (0.25, 0.7625)), ("11", (0.25, -0.7625)), ("12", (-0.25, -0.7625))):
        fp.rect(num, x, y, width, length, mask=0.025)
    build("LGA-12_L2.0-W2.0-P0.50-TL_LIS2DUX12TR.kicad_mod", fp,
          "ST LIS2DUX12 LGA-12 2.0 x 2.0 mm. Package pads 0.275 mm, 0.5 mm pitch (DS14071 Rev 6 fig 19). Lands 0.375 mm long (pad + 0.1 mm, TN0018 Rev 8 sec 3.7) x 0.325 mm wide (pad + 0.05 mm, keeps gaps >= 0.15 mm), mask 0.025 mm per side.",
          (2.1, 2.1), src, out_dir)  # body 2.0 +/- 0.1 mm (DS14071 fig 19)

    # Goertek SDV01-003 datasheet v1.2 p10: lands 1.032 long; outer 0.622, middle 0.5 wide; 0.323 gaps; rows 1.176 apart.
    fp = Footprint("SDV01-003_LGA-6")
    row_y = 1.176 / 2 + 1.032 / 2
    outer_x = 0.5 / 2 + 0.323 + 0.622 / 2
    for num, x, w in (("1", outer_x, 0.622), ("2", 0.0, 0.5), ("3", -outer_x, 0.622)):
        fp.rect(num, x, -row_y, w, 1.032)
    for num, x, w in (("4", -outer_x, 0.622), ("5", 0.0, 0.5), ("6", outer_x, 0.622)):
        fp.rect(num, x, row_y, w, 1.032)
    build("MIC-SMD_6P-L3.5-W2.7-P0.884-TR.kicad_mod", fp,
          "Goertek SDV01-003 LGA-6 3.5 x 2.65 mm. Lands per datasheet v1.2 p10 (Figure 4, PCB layout pattern): 1.032 mm long, outer 0.622 mm and middle 0.5 mm wide, 0.323 mm gaps, rows 1.176 mm apart.",
          (2.75, 3.6), src, out_dir)  # body 2.65 x 3.5 +/- 0.1 mm (datasheet v1.2 sec 4.2)

    # Lowpower LPB1010HQVF datasheet Rev 1.2 p9, recommended land pattern: 0.25 mm pads at 0.65 mm pitch,
    # 1.3 mm overall; pads 3-4 0.40 mm and 1-2 0.47 mm long; inner corners chamfered 0.2 mm from a
    # 0.48 mm diamond exposed pad (diamond edge |x| + |y| = 0.339; chamfer line |x| + |y| = 0.63).
    fp = Footprint("LPB1010HQVF_TDFN-4_1x1")
    chamfer = 0.63
    for num, sx in (("4", -1), ("3", 1)):
        fp.polygon(num, sx * 0.325, -0.45, [(sx * 0.45, -0.65), (sx * 0.20, -0.65), (sx * 0.20, -(chamfer - 0.20)),
                                            (sx * (chamfer - 0.25), -0.25), (sx * 0.45, -0.25)])
    for num, sx in (("1", -1), ("2", 1)):
        fp.polygon(num, sx * 0.325, 0.50, [(sx * 0.45, 0.65), (sx * 0.20, 0.65), (sx * 0.20, chamfer - 0.20),
                                           (sx * 0.45, chamfer - 0.45)])
    fp.rect("5", 0, 0, 0.48, 0.48, rot=45)
    build("XDFN-4_L1.0-W1.0-P0.65-BL-EP.kicad_mod", fp,
          "Lowpower LPB1010HQVF TDFN-4 1 x 1 mm. Recommended land pattern (datasheet Rev 1.2 p9): 0.25 mm wide pads at 0.65 mm pitch, 1.3 mm overall, pads 1-2 0.47 mm and 3-4 0.40 mm long, 0.48 mm diamond exposed pad, chamfers 0.2 mm from it.",
          (1.05, 1.05), src, out_dir)  # body D x E maximum (datasheet p9)

    # Murata NCP15 (1.0 x 0.5 mm) reflow land: gap a 0.4, b 0.4-0.5 along the chip, c 0.5 across.
    fp = Footprint("NCP15_0402_Murata")
    fp.rect("1", -0.425, 0, 0.45, 0.5)
    fp.rect("2", 0.425, 0, 0.45, 0.5)
    build("R0402.kicad_mod", fp,
          "Murata NCP15 thermistor, 1.0 x 0.5 mm. Reflow land per Murata catalog (Standard Land Pattern Dimensions): gap 0.4 mm, pads 0.45 x 0.5 mm.",
          (1.05, 0.55), src, out_dir)  # NCP15 body 1.0 x 0.5 +/- 0.05 mm


if __name__ == "__main__":
    kicad = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "kicad"
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else kicad / "toothsayer.pretty"
    make(kicad, out)
