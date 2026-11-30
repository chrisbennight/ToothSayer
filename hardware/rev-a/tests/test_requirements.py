"""Checks of the revision A requirements against the committed netlist.

kicad/pcb-requirements.json records what the board must do, as functions with
sourced criteria, and is what the PCB service's assessment reads. These tests
repeat its connection checks offline, so CI catches a netlist change that
breaks a recorded criterion, and a part that no function accounts for.
"""

import json
import pathlib
import unittest

from test_netlist import NETLIST, Netlist

REQUIREMENTS = NETLIST.parent / "pcb-requirements.json"


class RequirementsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nl = Netlist(NETLIST)
        cls.req = json.loads(REQUIREMENTS.read_text(encoding="utf-8"))
        cls.assessment = cls.req["assessment"]

    def criteria(self):
        for function in self.assessment["functions"]:
            for criterion in function["criteria"]:
                yield function["id"], criterion

    # Every physical part is accounted for by exactly one function.
    def test_every_part_belongs_to_one_function(self):
        assigned = []
        for refs in self.assessment["implementation"]["functions"].values():
            assigned.extend(refs)
        physical = sorted(ref for ref in self.nl.components if not ref.startswith("#"))
        self.assertEqual(sorted(assigned), physical)

    # Each connection criterion holds in the netlist: "connected" pins share
    # one net, "separated" pins are all on different nets.
    def test_connection_criteria_hold(self):
        evaluations = self.assessment["implementation"]["evaluations"]
        checked = 0
        for function_id, criterion in self.criteria():
            kind = criterion["expectation"]["kind"]
            if kind not in ("connected", "separated"):
                continue
            pins = evaluations[criterion["id"]]["pins"]
            self.assertEqual(sorted(pins), sorted(criterion["expectation"]["interfaces"]), criterion["id"])
            nets = [self.nl.net_of(p["reference"], p["pin"]) for p in pins.values()]
            self.assertNotIn(None, nets, criterion["id"])
            if kind == "connected":
                self.assertEqual(len(set(nets)), 1, "%s: %s" % (criterion["id"], nets))
            else:
                self.assertEqual(len(set(nets)), len(nets), "%s: %s" % (criterion["id"], nets))
            checked += 1
        self.assertGreater(checked, 0)

    # Every criterion cites at least one source and says when it is required.
    def test_criteria_are_sourced(self):
        stages = {"design_review", "prototype_fabrication", "measured_acceptance", "compliance"}
        for function_id, criterion in self.criteria():
            self.assertTrue(criterion["sources"], criterion["id"])
            self.assertIn(criterion["required_from"], stages, criterion["id"])

    # Decoupling capacitors carry a placement rule next to the pin they serve.
    def test_decoupling_capacitors_have_placement_rules(self):
        rules = {rule["reference"]: rule["to_reference"] for rule in self.req["proximity"]}
        expected = {"C1": "U2", "C2": "U2", "C3": "U2", "C4": "U2", "C5": "U2", "C6": "U2",
                    "C7": "U3", "C8": "U1", "C11": "U4", "C12": "U5"}
        for cap, chip in expected.items():
            self.assertEqual(rules.get(cap), chip, cap)


if __name__ == "__main__":
    unittest.main()
