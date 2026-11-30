"""Checks of the revision A footprints against the manufacturers' land patterns.

Each expected value below cites the document it comes from. The footprints in
kicad/toothsayer.pretty were made from the EasyEDA imports with their copper
corrected to these values; the module footprint (kicad/lcsc.pretty) already
matched its drawing and is checked as imported. Standard library only.
"""

import itertools
import math
import pathlib
import re
import unittest

from test_netlist import NETLIST, Netlist

KICAD = pathlib.Path(__file__).resolve().parents[1] / "kicad"
JLCPCB_MIN_PAD_GAP = 0.15  # JLCPCB capabilities: SMD pad to pad clearance, different nets
X, Y = 1, 2  # positions of the centre coordinates in a pad tuple


def pads(library, name):
    """Return {number: (shape, x, y, w, h, polygon or None)} in mm, board orientation."""
    text = (KICAD / library / (name + ".kicad_mod")).read_text(encoding="utf-8")
    result = {}
    for match in re.finditer(r'\(pad "([^"]*)" smd (\w+)(.*?)\(uuid', text, re.S):
        number, shape, body = match.groups()
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", body)
        size = re.search(r"\(size ([-\d.]+) ([-\d.]+)\)", body)
        x, y, rot = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)
        w, h = float(size.group(1)), float(size.group(2))
        polygon = None
        if shape == "custom":
            # KiCad rotates a pad's primitives with the pad (counterclockwise on
            # screen, y down), so apply the rotation before measuring.
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            pts = [(float(a), float(b)) for a, b in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", body)]
            polygon = [(x + a * c + b * s, y - a * s + b * c) for a, b in pts]
        elif rot % 180 == 90:
            w, h = h, w
        result[number] = (shape, x, y, w, h, rot, polygon)
    return result


def outline(pad):
    """Corner points of a pad for gap measurement."""
    shape, x, y, w, h, rot, polygon = pad
    if polygon:
        return polygon
    if shape == "circle":
        return [(x + w / 2 * math.cos(a / 16 * math.pi), y + w / 2 * math.sin(a / 16 * math.pi)) for a in range(32)]
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    if rot % 90:
        corners = [(a * c - b * s, a * s + b * c) for a, b in corners]
    return [(x + a, y + b) for a, b in corners]


def segment_distance(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def gap(a, b):
    """Smallest distance between two convex pad outlines (0 if they touch)."""
    pa, pb = outline(a), outline(b)
    best = math.inf
    for poly, other in ((pa, pb), (pb, pa)):
        for p in poly:
            for i in range(len(other)):
                best = min(best, segment_distance(p, other[i], other[(i + 1) % len(other)]))
    return best


class FootprintTest(unittest.TestCase):
    def assertSize(self, pad, w, h, tol=0.001):
        self.assertAlmostEqual(pad[3], w, delta=tol)
        self.assertAlmostEqual(pad[4], h, delta=tol)

    # TI BQ25157, package YFP0020 (TI drawing 4222895, example board layout):
    # 20 round lands 0.23 mm, 0.4 mm pitch, non-solder-mask-defined.
    def test_charger_dsbga_lands(self):
        p = pads("toothsayer.pretty", "BQ25157_DSBGA-20_YFP0020")
        self.assertEqual(len(p), 20)
        for pad in p.values():
            self.assertEqual(pad[0], "circle")
            self.assertSize(pad, 0.23, 0.23)
        # Every ball on its own grid position: letters A-E along x, numbers 1-4 along y.
        for col, letter in enumerate("ABCDE"):
            for row in range(1, 5):
                pad = p["%s%d" % (letter, row)]
                self.assertAlmostEqual(pad[X], -0.8 + 0.4 * col, places=3, msg=letter + str(row))
                self.assertAlmostEqual(pad[Y], 0.6 - 0.4 * (row - 1), places=3, msg=letter + str(row))

    # H7VL10B datasheet Rev 2.0 p3, suggested pad layout: J 0.50-0.60, M 0.55-0.65, K (gap) 0.25-0.35.
    def test_surge_diode_lands(self):
        p = pads("toothsayer.pretty", "H7VL10B_DFN1006-2L")
        for pad in p.values():
            self.assertTrue(0.50 <= pad[3] <= 0.60 and 0.55 <= pad[4] <= 0.65, pad)
        self.assertTrue(0.25 <= gap(p["1"], p["2"]) <= 0.35)

    # Murata NCP15 standard land (reflow): gap a 0.4, b 0.4-0.5, c 0.5.
    def test_thermistor_lands(self):
        p = pads("toothsayer.pretty", "NCP15_0402_Murata")
        for pad in p.values():
            self.assertTrue(0.40 <= pad[3] <= 0.50, pad)
            self.assertAlmostEqual(pad[4], 0.5, places=3)
        self.assertAlmostEqual(gap(p["1"], p["2"]), 0.4, places=3)

    # Goertek SDV01-003 datasheet v1.2 p10: lands 1.032 long; outer 0.622, middle 0.5 wide;
    # 0.323 gaps; rows 1.176 apart (inner edges). Pin 1 at the corner shown in Figure 3.
    def test_speech_sensor_lands(self):
        p = pads("toothsayer.pretty", "SDV01-003_LGA-6")
        for n in ("1", "3", "4", "6"):
            self.assertSize(p[n], 0.622, 1.032)
        for n in ("2", "5"):
            self.assertSize(p[n], 0.5, 1.032)
        self.assertAlmostEqual(gap(p["1"], p["2"]), 0.323, places=3)
        self.assertAlmostEqual(gap(p["2"], p["5"]), 1.176, places=3)
        # Pins 1-3 share a row, 4-6 the opposite row, numbered counterclockwise (top view).
        self.assertAlmostEqual(p["1"][Y], p["3"][Y], places=3)
        self.assertAlmostEqual(p["4"][Y], p["6"][Y], places=3)
        self.assertGreater(p["1"][X], p["3"][X])
        self.assertLess(p["4"][X], p["6"][X])

    # Lowpower LPB1010HQVF datasheet Rev 1.2 p9, recommended land pattern.
    def test_protection_chip_lands(self):
        p = pads("toothsayer.pretty", "LPB1010HQVF_TDFN-4_1x1")
        for n in "1234":
            self.assertEqual(p[n][5], 0, "U3 pad %s must not be rotated" % n)
        xs = {n: [q[0] for q in p[n][6]] for n in "1234"}
        ys = {n: [q[1] for q in p[n][6]] for n in "1234"}
        for n in "1234":
            self.assertAlmostEqual(max(xs[n]) - min(xs[n]), 0.25, places=3)
        self.assertAlmostEqual(max(ys["1"]) - min(ys["1"]), 0.47, places=3)
        self.assertAlmostEqual(max(ys["4"]) - min(ys["4"]), 0.40, places=3)
        self.assertAlmostEqual(max(max(ys[n]) for n in "1234") - min(min(ys[n]) for n in "1234"), 1.3, places=3)
        self.assertAlmostEqual((sum(xs["2"]) / len(xs["2"]) > 0) and (min(xs["2"]) - min(xs["1"])), 0.65, places=3)
        self.assertSize(p["5"], 0.48, 0.48)
        self.assertEqual(p["5"][5] % 90, 45)
        for n in "1234":
            self.assertAlmostEqual(gap(p[n], p["5"]), 0.2, delta=0.01)

    # ST LIS2DUX12 (DS14071 Rev 6 fig 19): 0.275 mm pads, 0.5 mm pitch. TN0018 Rev 8 sec 3.7:
    # land length = pad + 0.1 mm. Width pad + 0.05 mm keeps gaps at JLCPCB's 0.15 mm or more.
    def test_accelerometer_lands(self):
        p = pads("toothsayer.pretty", "LIS2DUX12_LGA-12_2x2")
        self.assertEqual(len(p), 12)
        for n, pad in p.items():
            self.assertEqual(sorted((round(pad[3], 3), round(pad[4], 3))), [0.325, 0.375], n)
        for a, b in itertools.combinations(p.values(), 2):
            self.assertGreaterEqual(gap(a, b), JLCPCB_MIN_PAD_GAP - 1e-6)

    # HJSIP HJ-N54L_SIP hardware design manual v1.2, figure 6.1: pads 0.35 mm (0.30-0.40),
    # outer pitch 0.55 mm, inner (pins 42-45) pitch 0.45 mm. The imported footprint matches.
    def test_module_lands_match_drawing(self):
        p = pads("lcsc.pretty", "COMM-SMD_L4.5-W4.5-P0.55-S0.55-TR_HJ-N54_SIP-L15")
        self.assertEqual(len(p), 45)
        for pad in p.values():
            self.assertSize(pad, 0.35, 0.35)
        # The imported positions are rounded to 0.01 mm (0.44 here); the drawing's
        # position tolerance is 0.10 mm.
        self.assertAlmostEqual(abs(p["42"][X] - p["43"][X]), 0.45, delta=0.015)

    # Only pads on the same net may sit closer than JLCPCB's 0.15 mm: on the module
    # that is pins 42-45, all VDD_NRF.
    def test_module_close_pads_share_a_net(self):
        p = pads("lcsc.pretty", "COMM-SMD_L4.5-W4.5-P0.55-S0.55-TR_HJ-N54_SIP-L15")
        nl = Netlist(NETLIST)
        close = [(a, b) for a, b in itertools.combinations(p, 2) if gap(p[a], p[b]) < JLCPCB_MIN_PAD_GAP - 1e-6]
        self.assertTrue(close)
        for a, b in close:
            self.assertEqual(nl.net_of("U1", a), nl.net_of("U1", b), "U1 pads %s and %s" % (a, b))

    # Each courtyard must enclose the datasheet body and all copper, so
    # placement checks keep neighbours off the solder lands.
    BODY = {  # maximum package outline from each datasheet (x, y)
        "BQ25157_DSBGA-20_YFP0020": (2.045, 1.645),
        "H7VL10B_DFN1006-2L": (1.05, 0.65),
        "LIS2DUX12_LGA-12_2x2": (2.1, 2.1),
        "SDV01-003_LGA-6": (2.75, 3.6),
        "LPB1010HQVF_TDFN-4_1x1": (1.05, 1.05),
        "NCP15_0402_Murata": (1.05, 0.55),
    }

    def test_courtyards_enclose_body_and_copper(self):
        for name, (bw, bh) in self.BODY.items():
            text = (KICAD / "toothsayer.pretty" / (name + ".kicad_mod")).read_text(encoding="utf-8")
            rects = re.findall(r"\(fp_rect\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\).*?\(layer \"F.CrtYd\"\)", text, re.S)
            self.assertEqual(len(rects), 1, name)
            x0, y0, x1, y1 = (float(v) for v in rects[0])
            points = [(-bw / 2, -bh / 2), (bw / 2, bh / 2)]
            for pad in pads("toothsayer.pretty", name).values():
                points += outline(pad)
            for px, py in points:
                self.assertTrue(x0 <= px <= x1 and y0 <= py <= y1, "%s: (%.3f, %.3f) outside courtyard" % (name, px, py))

    # The committed footprints are exactly what make_footprints.py produces from
    # the imports, so every pad value traces to its cited source in that script.
    def test_footprints_are_regenerated_exactly(self):
        import importlib.util
        import tempfile

        spec = importlib.util.spec_from_file_location("make_footprints", KICAD.parent / "make_footprints.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            module.make(KICAD, out)
            made = sorted(q.name for q in out.iterdir())
            committed = sorted(q.name for q in (KICAD / "toothsayer.pretty").iterdir())
            self.assertEqual(made, committed)
            for name in made:
                self.assertEqual((out / name).read_text(encoding="utf-8"),
                                 (KICAD / "toothsayer.pretty" / name).read_text(encoding="utf-8"), name)

    # Every pad number must sit at the position its datasheet pin map gives,
    # so a mirrored or swapped footprint (which keeps sizes and gaps) fails.
    # Positions are in the footprint's top view, KiCad axes (y down), mm.
    PAD_POSITIONS = {
        # LPB1010HQVF p2 top view: VDD(1) bottom-left, GND(2) bottom-right,
        # CTL(3) top-right, VM(4) top-left; pitch 0.65 mm.
        "LPB1010HQVF_TDFN-4_1x1": {"1": (-0.325, None, "+"), "2": (0.325, None, "+"),
                                   "3": (0.325, None, "-"), "4": (-0.325, None, "-"), "5": (0.0, 0.0, None)},
        # SDV01-003 figure 3 top view (rotated 90 degrees): 1 VDD, 2 CLK, 3 DATA in one
        # row from right to left; 4 GND, 5 L/R, 6 GND in the other row from left to right.
        "SDV01-003_LGA-6": {"1": (0.884, -1.104, None), "2": (0.0, -1.104, None), "3": (-0.884, -1.104, None),
                            "4": (-0.884, 1.104, None), "5": (0.0, 1.104, None), "6": (0.884, 1.104, None)},
        # LIS2DUX12 (DS14071 table 1 and fig 19): pin 1 top-left, numbered
        # counterclockwise: 1-4 down the left side, 5-6 bottom, 7-10 up the right, 11-12 top.
        "LIS2DUX12_LGA-12_2x2": {"1": (-0.7625, -0.75, None), "2": (-0.7625, -0.25, None), "3": (-0.7625, 0.25, None),
                                 "4": (-0.7625, 0.75, None), "5": (-0.25, 0.7625, None), "6": (0.25, 0.7625, None),
                                 "7": (0.7625, 0.75, None), "8": (0.7625, 0.25, None), "9": (0.7625, -0.25, None),
                                 "10": (0.7625, -0.75, None), "11": (0.25, -0.7625, None), "12": (-0.25, -0.7625, None)},
        # Two-terminal parts: pad 1 on the left.
        "H7VL10B_DFN1006-2L": {"1": (-0.425, 0.0, None), "2": (0.425, 0.0, None)},
        "NCP15_0402_Murata": {"1": (-0.425, 0.0, None), "2": (0.425, 0.0, None)},
    }

    def test_pad_numbers_sit_at_datasheet_positions(self):
        for name, expected in self.PAD_POSITIONS.items():
            p = pads("toothsayer.pretty", name)
            self.assertEqual(set(p), set(expected), name)
            for num, (ex, ey, side) in expected.items():
                points = outline(p[num])
                cx = (min(q[0] for q in points) + max(q[0] for q in points)) / 2
                cy = (min(q[1] for q in points) + max(q[1] for q in points)) / 2
                where = "%s pad %s at (%.3f, %.3f)" % (name, num, cx, cy)
                self.assertAlmostEqual(cx, ex, delta=0.01, msg=where)
                if ey is not None:
                    self.assertAlmostEqual(cy, ey, delta=0.01, msg=where)
                if side == "+":
                    self.assertGreater(cy, 0.2, where)  # bottom row in the top view
                elif side == "-":
                    self.assertLess(cy, -0.2, where)  # top row in the top view

    # The schematic must use the corrected footprints.
    def test_parts_use_corrected_footprints(self):
        nl = Netlist(NETLIST)
        expected = {
            "U2": "toothsayer:BQ25157_DSBGA-20_YFP0020",
            "D1": "toothsayer:H7VL10B_DFN1006-2L",
            "TH1": "toothsayer:NCP15_0402_Murata",
            "U3": "toothsayer:LPB1010HQVF_TDFN-4_1x1",
            "U4": "toothsayer:SDV01-003_LGA-6",
            "U5": "toothsayer:LIS2DUX12_LGA-12_2x2",
        }
        for ref, footprint in expected.items():
            self.assertEqual(nl.components[ref]["footprint"], footprint, ref)


if __name__ == "__main__":
    unittest.main()
