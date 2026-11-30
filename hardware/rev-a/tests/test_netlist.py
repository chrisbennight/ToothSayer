"""Checks of the revision A netlist for the connections the design depends on.

The netlist is generated from circuit.py by the PCB service. These tests read
the committed KiCad netlist with the Python standard library only, so they run
anywhere without KiCad. Each test names the datasheet or design rule it
protects; see hardware/rev-a/README.md and GitHub issue #13.
"""

import pathlib
import re
import unittest

NETLIST = pathlib.Path(__file__).resolve().parents[1] / "kicad" / "toothsayer_rev_a.net"

# Assembly instructions, as written by circuit.py into a part's "Assembly"
# field. Blank means JLCPCB places the part from its own stock.
BY_JLCPCB = ""
SUPPLIED_BY_US = "JLCPCB, part supplied by us (buy from DigiKey)"
NOT_FITTED = "Not fitted"
BARE_PAD = "No part (bare pad)"
ASSEMBLY_VALUES = (BY_JLCPCB, SUPPLIED_BY_US, NOT_FITTED, BARE_PAD)
# An LCSC part number is "C" followed by digits, such as C52923.
LCSC_NUMBER = re.compile(r"C[0-9]+")
# Reference prefixes of the bare pads: test points, cell pads, charging contacts.
BARE_PAD_PREFIXES = ("TP", "BT", "J")


def parse_sexpr(text):
    """Parse a KiCad s-expression into nested lists of strings."""
    stack, current, i, n = [], [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "(":
            stack.append(current)
            current = []
            i += 1
        elif ch == ")":
            if not stack:
                raise ValueError("unbalanced ')' at offset %d" % i)
            done = current
            current = stack.pop()
            current.append(done)
            i += 1
        elif ch == '"':
            j, buf = i + 1, []
            while j < n and text[j] != '"':
                if text[j] == "\\" and j + 1 < n:
                    j += 1
                buf.append(text[j])
                j += 1
            if j >= n:
                raise ValueError("unterminated string at offset %d" % i)
            current.append("".join(buf))
            i = j + 1
        elif ch.isspace():
            i += 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in '()"':
                j += 1
            current.append(text[i:j])
            i = j
    if stack:
        raise ValueError("unbalanced '('")
    return current


def children(node, tag):
    return [c for c in node if isinstance(c, list) and c and c[0] == tag]


def child_value(node, tag):
    found = children(node, tag)
    return found[0][1] if found and len(found[0]) > 1 else None


class Netlist:
    def __init__(self, path):
        root = parse_sexpr(path.read_text(encoding="utf-8"))
        export = root[0]
        self.components = {}
        for comp in children(children(export, "components")[0], "comp"):
            ref = child_value(comp, "ref")
            fields = {}
            for fields_node in children(comp, "fields"):
                for field in children(fields_node, "field"):
                    name = child_value(field, "name")
                    value = field[-1] if isinstance(field[-1], str) and len(field) > 2 else ""
                    fields[name] = value
            sheetpath = children(comp, "sheetpath")
            self.components[ref] = {
                "value": child_value(comp, "value"),
                "footprint": child_value(comp, "footprint"),
                "fields": fields,
                # Schematic sheet the part is drawn on, such as "/charger1/".
                "sheet": child_value(sheetpath[0], "names") if sheetpath else None,
            }
        # net name -> set of (ref, pin); and (ref, pin) -> net name
        self.nets = {}
        self.pin_net = {}
        for net in children(children(export, "nets")[0], "net"):
            name = child_value(net, "name").lstrip("/")
            nodes = set()
            for node in children(net, "node"):
                key = (child_value(node, "ref"), child_value(node, "pin"))
                nodes.add(key)
                self.pin_net[key] = name
            self.nets[name] = nodes

    def net_of(self, ref, pin):
        return self.pin_net.get((ref, str(pin)))


class RevisionANetlistTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nl = Netlist(NETLIST)

    def assertOnNet(self, net, ref, *pins):
        for pin in pins:
            self.assertEqual(
                self.nl.net_of(ref, pin), net, "%s pin %s should be on %s" % (ref, pin, net)
            )

    # Battery protection (LPB1010HQVF datasheet rev 1.2, page 2): the chip sits
    # in the cell's negative lead. GND and the exposed pad go to the cell's
    # negative; VM is board ground. If the exposed pad or GND reached board
    # ground, the protection switch would be bypassed.
    def test_protection_chip_sits_in_cell_negative_lead(self):
        self.assertOnNet("CELL_N", "U3", 2, 5)
        self.assertOnNet("GND", "U3", 4)
        self.assertNotEqual(self.nl.net_of("U3", 2), self.nl.net_of("U3", 4))

    def test_protection_storage_mode_pin_is_tied_off(self):
        self.assertOnNet("CELL_N", "U3", 3)

    def test_protection_supply_filter_follows_datasheet(self):
        vdd = self.nl.net_of("U3", 1)
        self.assertNotIn(vdd, ("VCELL", "GND", "CELL_N"))
        refs = {ref for ref, _ in self.nl.nets[vdd]}
        self.assertIn("R4", refs)  # 1 k from VCELL
        self.assertIn("C7", refs)  # 0.1 uF to the cell negative
        self.assertEqual(self.nl.components["R4"]["value"], "1k")
        self.assertEqual({self.nl.net_of("R4", 1), self.nl.net_of("R4", 2)}, {"VCELL", vdd})
        self.assertEqual({self.nl.net_of("C7", 1), self.nl.net_of("C7", 2)}, {vdd, "CELL_N"})

    def test_cell_pads(self):
        self.assertOnNet("VCELL", "BT1", 1)
        self.assertOnNet("CELL_N", "BT2", 1)

    # Charger (BQ25157 datasheet, table 7-1). PMID must stay separate from IN:
    # the datasheet warns that joining them can drain the battery out through IN.
    def test_charger_power_pins(self):
        self.assertOnNet("VIN", "U2", "A1")
        self.assertOnNet("PMID", "U2", "A2", "B2", "E4")
        self.assertOnNet("VCELL", "U2", "A3", "B3")
        self.assertOnNet("GND", "U2", "A4")
        self.assertOnNet("VRAIL", "U2", "D4", "E1")

    # Every charger signal ball, so a swapped I2C or status line is caught.
    def test_charger_signal_pins(self):
        self.assertOnNet("CHG_PG_N", "U2", "B1")
        self.assertOnNet("CHG_INT_N", "U2", "D2")
        self.assertOnNet("CHG_LP_N", "U2", "D3")
        self.assertOnNet("CHG_VDD", "U2", "D1")
        self.assertOnNet("I2C_SDA", "U2", "E2")
        self.assertOnNet("I2C_SCL", "U2", "E3")
        self.assertOnNet("GND", "U2", "C4")  # ADCIN unused
        for ball in ("C1", "C2", "C3"):  # /MR, /CE (internal pull-down), NC
            net = self.nl.net_of("U2", ball)
            self.assertTrue(net is None or net.startswith("unconnected-"), "U2 %s on %s" % (ball, net))
        self.assertOnNet("CHG_INT_N", "U1", 11)  # P1.05
        self.assertOnNet("CHG_LP_N", "U1", 32)  # P1.14
        self.assertOnNet("CHG_PG_N", "U1", 36)  # P1.09

    # Charger capacitors are sized for the capacitance they keep at their
    # working DC voltage (Samsung DC-bias curves; see circuit.py), not their
    # nominal value: the BQ25157 pin table asks for at least 1 uF on IN,
    # BAT and VINLS, at least 3 uF on PMID and 2.2 uF on LS/LDO after
    # derating.
    def test_charger_capacitors_are_sized_for_dc_bias(self):
        c0603, c0402 = "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0402_1005Metric"
        chosen = {
            "C1": ("VIN", "C96446", c0603),     # 10 uF 25 V 0603
            "C2": ("PMID", "C96446", c0603),    # 10 uF 25 V 0603
            "C3": ("VCELL", "C23733", c0402),   # 4.7 uF 10 V 0402
            "C5": ("PMID", "C19702", c0603),    # 10 uF 10 V 0603
            "C6": ("VRAIL", "C19702", c0603),   # 10 uF 10 V 0603
        }
        for ref, (net, lcsc, footprint) in chosen.items():
            self.assertEqual({self.nl.net_of(ref, 1), self.nl.net_of(ref, 2)}, {net, "GND"}, ref)
            self.assertEqual(self.nl.components[ref]["fields"].get("LCSC"), lcsc, ref)
            self.assertEqual(self.nl.components[ref]["footprint"], footprint, ref)

    def test_charging_contacts_and_surge_diode(self):
        self.assertOnNet("VIN", "J1", 1)
        self.assertOnNet("GND", "J2", 1)
        self.assertEqual({self.nl.net_of("D1", 1), self.nl.net_of("D1", 2)}, {"VIN", "GND"})

    def test_battery_thermistor_on_ts(self):
        self.assertOnNet("CHG_TS", "U2", "B4", )
        self.assertEqual({self.nl.net_of("TH1", 1), self.nl.net_of("TH1", 2)}, {"CHG_TS", "GND"})
        self.assertEqual({self.nl.net_of("R1", 1), self.nl.net_of("R1", 2)}, {"CHG_TS", "GND"})

    def test_power_nets_are_distinct(self):
        names = ["VIN", "PMID", "VCELL", "CELL_N", "GND", "VRAIL"]
        for name in names:
            self.assertIn(name, self.nl.nets)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.assertFalse(self.nl.nets[a] & self.nl.nets[b], "%s and %s share a pin" % (a, b))

    # nRF54L15 (Nordic product specification, clock pins and QFN48 pin
    # assignments): I2C SCL and the PDM clock must use port-1 clock pins.
    # Module pins (HJSIP manual table 2-2): 30=P1.03, 33=P1.04, 10=P1.08,
    # 15=P1.11, 17=P1.12.
    PORT1_CLOCK_PINS = {"30", "33", "10", "15", "17"}
    PORT1_PINS = {"7", "8", "9", "10", "11", "14", "15", "17", "18", "30", "32", "33", "36"}

    def module_pins_on(self, net):
        return {pin for ref, pin in self.nl.nets[net] if ref == "U1"}

    def test_clock_signals_use_port1_clock_pins(self):
        for net in ("I2C_SCL", "PDM_CLK"):
            pins = self.module_pins_on(net)
            self.assertEqual(len(pins), 1, net)
            self.assertTrue(pins <= self.PORT1_CLOCK_PINS, "%s on module pin %s" % (net, pins))

    def test_serial_data_lines_are_on_port1(self):
        for net in ("I2C_SDA", "PDM_DATA"):
            pins = self.module_pins_on(net)
            self.assertEqual(len(pins), 1, net)
            self.assertTrue(pins <= self.PORT1_PINS, "%s on module pin %s" % (net, pins))

    def test_module_crystal_pins_are_unused(self):
        # P1.00 (34) and P1.01 (12) carry the module's built-in 32.768 kHz crystal.
        for pin in ("12", "34"):
            net = self.nl.net_of("U1", pin)
            self.assertTrue(net is None or net.startswith("unconnected-"), "U1 pin %s on %s" % (pin, net))

    def test_module_power_and_debug(self):
        self.assertOnNet("VDD_NRF", "U1", 42, 43, 44, 45)
        self.assertOnNet("GND", "U1", 19, 22, 25, 39)
        self.assertOnNet("SWDIO", "U1", 2)
        self.assertOnNet("SWDCLK", "U1", 28)
        self.assertOnNet("NRESET", "U1", 37)

    def test_antenna_pi_network(self):
        self.assertOnNet("RF_OUT", "U1", 23)
        self.assertOnNet("ANT_IN", "U1", 24)
        self.assertEqual({self.nl.net_of("R8", 1), self.nl.net_of("R8", 2)}, {"RF_OUT", "ANT_IN"})
        for shunt in ("C9", "C10"):
            self.assertEqual(self.nl.components[shunt]["value"], "DNP")
            self.assertIn("GND", {self.nl.net_of(shunt, 1), self.nl.net_of(shunt, 2)})

    # Each load has its own removable link from the system rail.
    def test_loads_have_measurement_links(self):
        for link, net in (("R5", "VDD_NRF"), ("R6", "VDD_MIC"), ("R7", "VDD_ACC")):
            self.assertEqual({self.nl.net_of(link, 1), self.nl.net_of(link, 2)}, {"VRAIL", net})

    # Speech sensor (SDV01-003 datasheet table 5): L/R low selects data on the
    # falling clock edge.
    def test_speech_sensor(self):
        self.assertOnNet("VDD_MIC", "U4", 1)
        self.assertOnNet("PDM_CLK", "U4", 2)
        self.assertOnNet("PDM_DATA", "U4", 3)
        self.assertOnNet("GND", "U4", 4, 5, 6)

    # Motion sensor (LIS2DUX12 datasheet table 1): CS high selects I2C, SA0 low
    # gives address 0x18, RES/EXT_CLK to ground when unused.
    def test_motion_sensor(self):
        self.assertOnNet("I2C_SCL", "U5", 1)
        self.assertOnNet("VDD_ACC", "U5", 2, 9, 10)
        self.assertOnNet("GND", "U5", 3, 6, 7, 8)
        self.assertOnNet("I2C_SDA", "U5", 4)
        self.assertOnNet("ACC_INT2", "U5", 11)
        self.assertOnNet("ACC_INT1", "U5", 12)

    def test_i2c_pullups_to_rail(self):
        for ref, net in (("R9", "I2C_SCL"), ("R10", "I2C_SDA")):
            self.assertEqual({self.nl.net_of(ref, 1), self.nl.net_of(ref, 2)}, {"VRAIL", net})

    def test_assembled_parts_have_lcsc_numbers(self):
        for ref, comp in self.nl.components.items():
            if ref.startswith("#") or comp["fields"].get("Assembly") in (NOT_FITTED, BARE_PAD):
                continue
            self.assertRegex(comp["fields"].get("LCSC", ""), LCSC_NUMBER.pattern + "$", "%s has no LCSC number" % ref)

    # Every part says how it gets onto the board, and the instruction agrees
    # with its LCSC number: the BOM is the assembler's only machine-readable
    # source for which parts to skip and which we supply.
    def test_every_part_has_an_assembly_instruction(self):
        for ref, comp in self.nl.components.items():
            if ref.startswith("#"):
                continue
            assembly = comp["fields"].get("Assembly", BY_JLCPCB)
            self.assertIn(assembly, ASSEMBLY_VALUES, ref)
            lcsc = comp["fields"].get("LCSC", "")
            if assembly in (BY_JLCPCB, SUPPLIED_BY_US):
                self.assertTrue(LCSC_NUMBER.fullmatch(lcsc), "%s needs an LCSC number, has %r" % (ref, lcsc))
            else:
                self.assertEqual(lcsc, "", "%s is not placed, so it must have no LCSC number" % ref)

    def test_assembly_instructions_for_special_parts(self):
        fields = {ref: comp["fields"].get("Assembly", BY_JLCPCB) for ref, comp in self.nl.components.items() if not ref.startswith("#")}
        self.assertEqual(fields["U4"], SUPPLIED_BY_US)  # SDV01-003: no JLCPCB stock
        self.assertEqual(fields["C9"], NOT_FITTED)  # antenna tuning, fitted only after measurement
        self.assertEqual(fields["C10"], NOT_FITTED)
        # Bare pads are exactly the test points, cell pads and charging
        # contacts; no real part may be marked as one.
        for ref, value in fields.items():
            self.assertEqual(value == BARE_PAD, ref.startswith(BARE_PAD_PREFIXES), ref)
        # Every pad the design needs is present: charging contacts, cell pads,
        # bench-supply wire pads, programming pads and test points.
        expected_pads = ["BT1", "BT2", "J1", "J2"] + ["TP%d" % n for n in range(1, 11)]
        self.assertEqual(sorted(r for r, v in fields.items() if v == BARE_PAD), sorted(expected_pads))
        self.assertEqual(sorted(r for r, v in fields.items() if v == SUPPLIED_BY_US), ["U4"])
        self.assertEqual(sorted(r for r, v in fields.items() if v == NOT_FITTED), ["C10", "C9"])

    # The semiconductors' LCSC numbers are the chosen parts listed in the
    # README's parts table, so the BOM orders (or tells us to consign) the
    # right part.
    def test_semiconductor_lcsc_numbers(self):
        chosen = {
            "U1": "C54021748",   # HJSIP HJ-N54L_SIP module
            "U2": "C3682440",    # TI BQ25157YFPR charger
            "U3": "C47345803",   # Lowpower LPB1010HQVF battery protection
            "U4": "C7310085",    # Goertek SDV01-003 speech sensor (consigned)
            "U5": "C17548754",   # ST LIS2DUX12TR motion sensor
            "D1": "C20615787",   # H7VL10B surge diode
            "TH1": "C77131",     # Murata NCP15XH103F03RC thermistor
        }
        for ref, lcsc in chosen.items():
            self.assertEqual(self.nl.components[ref]["fields"].get("LCSC"), lcsc, ref)

    # Each part is drawn on the sheet for its part of the board, so the
    # schematic can be read one function at a time.
    def test_parts_are_on_their_sheets(self):
        sheets = {
            "charging_contacts1": ["D1", "J1", "J2"],
            "charger1": ["C1", "C2", "C3", "C4", "C5", "C6", "R1", "R2", "R3", "TH1", "U2"],
            "cell_and_protection1": ["BT1", "BT2", "C7", "R4", "TP1", "TP2", "U3"],
            "measurement_links1": ["R5", "R6", "R7"],
            "bluetooth_module1": ["C10", "C8", "C9", "R10", "R8", "R9", "U1"],
            "speech_sensor1": ["C11", "U4"],
            "motion_sensor1": ["C12", "U5"],
            "test_pads1": ["TP%d" % n for n in range(3, 11)],
        }
        drawn = {}
        for ref, comp in self.nl.components.items():
            if not ref.startswith("#"):
                drawn.setdefault(comp["sheet"].strip("/"), []).append(ref)
        self.assertEqual({k: sorted(v) for k, v in drawn.items()}, {k: sorted(v) for k, v in sheets.items()})

    # The KiCad files are generated from circuit.py; this records which
    # version. Editing circuit.py without regenerating them fails here.
    def test_generated_files_match_circuit_code(self):
        import hashlib

        source = NETLIST.parents[1] / "circuit.py"
        recorded = (NETLIST.parent / "GENERATED_FROM.sha256").read_text(encoding="utf-8").split()[0]
        actual = hashlib.sha256(source.read_bytes()).hexdigest()
        self.assertEqual(
            recorded, actual,
            "circuit.py changed since kicad/ was generated: rebuild through the PCB service, "
            "replace kicad/, then update kicad/GENERATED_FROM.sha256",
        )

    # The committed bill of materials must list the same assembly numbers as
    # the netlist, so an order is placed for the parts the schematic uses.
    def test_bom_matches_netlist(self):
        import csv

        bom = NETLIST.parent / "bom.csv"
        seen = set()
        with bom.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                refs = expand_refs(row["Refs"])
                self.assertEqual(int(row["Qty"]), len(refs), row["Refs"])
                for ref in refs:
                    self.assertNotIn(ref, seen, "%s listed twice in the BOM" % ref)
                    self.assertIn(ref, self.nl.components, "%s in BOM but not in netlist" % ref)
                    self.assertEqual(row["LCSC"], self.nl.components[ref]["fields"].get("LCSC", ""), ref)
                    self.assertEqual(row["Assembly"], self.nl.components[ref]["fields"].get("Assembly", ""), ref)
                    seen.add(ref)
        physical = {ref for ref in self.nl.components if not ref.startswith("#")}  # "#" refs are ERC flags, not parts
        self.assertEqual(seen, physical, "BOM and netlist list different parts")


def expand_refs(text):
    """Expand a BOM reference list such as "R5-R8,R9" into individual refs."""
    refs = []
    for item in text.split(","):
        item = item.strip()
        if "-" in item:
            first, last = item.split("-")
            prefix = first.rstrip("0123456789")
            for n in range(int(first[len(prefix):]), int(last[len(prefix):]) + 1):
                refs.append("%s%d" % (prefix, n))
        elif item:
            refs.append(item)
    return refs


if __name__ == "__main__":
    unittest.main()
