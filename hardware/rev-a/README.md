# Board revision A

The circuit for the first ToothSayer board. It has not been built or tested,
and nothing here has been shown to be safe to wear.

## Files

| File | What it is |
|---|---|
| `circuit.py` | The source of the schematic, written in [SKiDL](https://github.com/devbisme/skidl), a Python library that describes circuits as code. Edit this, not the generated files. |
| `kicad/` | KiCad 10 project generated from `circuit.py` by the PCB service: schematic, netlist, and the project's own part library (`lcsc.*`). |
| `kicad/bom.csv` | Bill of materials exported from the schematic, with LCSC numbers. U4 (SDV01-003) has no JLCPCB stock: buy it (DigiKey) and supply it to JLCPCB. Pads (BT, J, TP) and C9/C10 are not assembled. |
| `kicad/GENERATED_FROM.sha256` | SHA-256 of the `circuit.py` the KiCad files were generated from; a test fails if they differ. |
| `tests/compare_netlists.py` | Compares the SKiDL netlist with KiCad's netlist exported from the drawn schematic (run in CI). |
| `tests/test_netlist.py` | Checks the generated netlist for the connections the design depends on, such as the battery protection wiring and the processor's clock pins. |

The 3D models (`kicad/lcsc.3dshapes/`, about 10 MB of STEP files) are not
committed; KiCad shows the parts without bodies until they are fetched again
with the PCB service's `library.import_lcsc`. They matter only for 3D views
and the enclosure fit, not for the schematic or its checks.

No board file is committed yet. The generator's starting board only scatters
the footprints; the outline and placement are worked out in issue #12 and a
later layout change, which adds `toothsayer_rev_a.kicad_pcb`. To read the
schematic without KiCad, export a PDF:
`kicad-cli sch export pdf hardware/rev-a/kicad/toothsayer_rev_a.kicad_sch`.

## Parts

Part choices and their reasons are recorded in GitHub issues #11 and #13.

| Ref | Function | Part | LCSC |
|---|---|---|---|
| U1 | Bluetooth module (Nordic nRF54L15) | HJSIP HJ-N54L_SIP | C54021748 |
| U2 | Charger, system rail and battery ADC | TI BQ25157YFPR | C3682440 |
| U3 | Battery protection | Lowpower LPB1010HQVF | C47345803 |
| U4 | Speech (vibration) sensor | Goertek SDV01-003 | C7310085, bought separately and supplied to JLCPCB |
| U5 | Motion sensor (accelerometer) | ST LIS2DUX12TR | C17548754 |
| D1 | Surge diode on the charging input | H7VL10B | C20615787 |
| TH1 | Battery thermistor | Murata NCP15XH103F03RC | C77131 |

The cell's positive net is called `VCELL` rather than `VBAT`: with `VBAT`
the PCB service's schematic generator split the net in the drawing.

Resistors and capacitors are JLCPCB basic parts. C9 and C10 (antenna tuning)
are deliberately left unfitted. The cell is a 10 x 4 mm lithium-ion button
cell, soldered by hand to BT1 (positive, round pad) and BT2 (negative, square
pad) after assembly.

The symbols and footprints in `kicad/lcsc.*` (and the uncommitted 3D models) come from the
JLCEDA/EasyEDA Official Library (<https://lceda.cn/>, <https://easyeda.com>);
see `kicad/lcsc.easyeda-notice.txt`.

## Checks

Run from the repository root:

```sh
python3 -m unittest discover -s hardware/rev-a/tests -v
docker run --rm --platform linux/amd64 -v "$PWD/hardware/rev-a/kicad:/project:ro" \
  kicad/kicad:10.0.7 sh -c 'kicad-cli sch erc --severity-error --exit-code-violations \
  -o /tmp/erc.rpt /project/toothsayer_rev_a.kicad_sch; s=$?; cat /tmp/erc.rpt; exit $s'
```

The KiCad image is published for amd64 only; `--platform linux/amd64` runs it
under emulation on an Apple-silicon Mac.

The CI workflow runs both, with the KiCad image pinned by digest. A clean
electrical rules check (ERC) and passing netlist tests do not prove the board
works; they catch wiring mistakes before anything is ordered.

## Regenerating the KiCad files

The files in `kicad/` are produced by the PCB service's `schematic.build`
action from `circuit.py`, with the parts imported by `library.import_lcsc`.
After changing `circuit.py`, rebuild through the service, replace the contents
of `kicad/` with the new revision's files, update `kicad/GENERATED_FROM.sha256`
(`shasum -a 256 circuit.py` from `hardware/rev-a/`), and run the checks above.
