"""Check that two KiCad netlists describe the same connections.

Usage: python3 compare_netlists.py <committed.net> <exported.net>

The committed netlist is written by SKiDL from circuit.py; the exported one is
produced by KiCad from the drawn schematic. Matching connections show that
the committed schematic still draws the circuit the tests check. Net names
and ERC-only symbols (references starting with "#") are ignored; each net is
compared as its set of (reference, pin) pairs, and pins on no net are skipped.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_netlist import Netlist  # noqa: E402


def connections(path):
    netlist = Netlist(pathlib.Path(path))
    groups = set()
    for nodes in netlist.nets.values():
        pins = frozenset((ref, pin) for ref, pin in nodes if not ref.startswith("#"))
        if len(pins) > 1:
            groups.add(pins)
    return groups


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    committed, exported = connections(argv[1]), connections(argv[2])
    if committed == exported:
        print("netlists match: %d connected nets" % len(committed))
        return 0
    for label, extra in (("only in %s" % argv[1], committed - exported), ("only in %s" % argv[2], exported - committed)):
        for group in sorted(extra, key=sorted):
            print("%s: %s" % (label, ", ".join("%s.%s" % p for p in sorted(group))))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
