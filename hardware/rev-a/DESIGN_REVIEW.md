# Revision A design review

A part-by-part review of the revision A circuit against its datasheets, done
before layout. It covers every component value and the checks the PCB service
ran on the saved design. It is a paper review: nothing here has been built or
measured, and nothing here shows the device is safe to wear.

Reviewed design: PCB service project `toothsayer-rev-a-b71b5f`, revision 24
(the KiCad files in [kicad/](kicad/)).

## Checks that ran

| Check | Result |
|---|---|
| Functional assessment, design-review stage (`check.assessment`) | Ready. 26 mandatory criteria passed; none failed. Seven criteria need bench measurement and can't be decided before a board exists (see [Still open](#still-open)). |
| Datasheet check (`check.datasheets`) | 0 findings. The pin tables of U1-U5 (67 pins) match the recorded manufacturer pin tables, and every rail stays within the recorded voltage limits. |
| Electrical rules check (ERC), KiCad 10.0.7 | 0 errors. The warnings are symbol-library copy mismatches and the imported symbols' "unspecified" pin types. |
| Repository tests | Netlist, footprint and requirements tests; see [README](README.md#checks). |

The criteria, their sources and their pin bindings are in
[kicad/pcb-requirements.json](kicad/pcb-requirements.json), with placement
rules for every decoupling capacitor. Its connection criteria are also
checked offline by `tests/test_requirements.py`.

DRC (the design rules check of the copper) and the placement rules can't pass
yet: the board file is the generator's unplaced starting board, with no
outline. They apply once the layout is done (issues #12 and #14).

## Capacitors under DC voltage

Ceramic capacitors of the X5R type lose much of their capacitance when a DC
voltage is applied. The charger's datasheet (TI BQ25157, table 7-1) gives
minimum capacitances and, for PMID and the LDO output, says to allow for this
loss. The values below are read from Samsung's typical DC-bias curves for the
exact parts. "Kept" is the capacitance left at the working voltage, before the
part's ±10-20 % tolerance.

| Ref | Pin | Requirement | Was | Kept | Now | Kept |
|---|---|---|---|---|---|---|
| C1 | IN, 5 V | at least 1 µF | 1 µF 25 V 0402 | about 0.43 µF | 10 µF 25 V 0603 (same part as C2) | not read; see note |
| C2 | PMID, 5 V (6.2 V at the over-voltage limit) | at least 3 µF after derating | 10 µF 25 V 0603 | not read; see note | unchanged | C5 on the same net adds about 3.2 µF at 5 V and 2.5 µF at 6.2 V |
| C3 | BAT, up to 4.35 V | at least 1 µF | 1 µF 25 V 0402 | about 0.5 µF | 4.7 µF 10 V 0402 | about 1.4 µF at 4.2 V, about 1.35 µF at 4.35 V (about 1.1 µF at its −20 % tolerance) |
| C5 | VINLS (on PMID), 5-6.2 V | at least 1 µF | 1 µF 25 V 0402 | about 0.43 µF | 10 µF 10 V 0603 | about 3.2 µF at 5 V, 2.5 µF at 6.2 V |
| C6 | LS/LDO output, 3.0 V | 2.2 µF after derating, for stability | 2.2 µF 6.3 V 0402 | about 1.1 µF | 10 µF 10 V 0603 | about 4.8 µF |
| C4 | VDD (internal 1.8 V) | 2.2 µF | 2.2 µF 6.3 V 0402 | about 1.6 µF | unchanged | the datasheet asks for 2.2 µF but, unlike PMID and LS/LDO, does not ask for derating; kept |

Curves used (Samsung characteristic data sheets): CL05A105KA5NQNC (1 µF 25 V
0402), CL05A225MQ5NSNC (2.2 µF 6.3 V 0402), CL05A475MP5NRNC (4.7 µF 10 V
0402) and CL10A106KP8NNNC (10 µF 10 V 0603). No part-specific curve was found
for CL10A106MA8NRNC (10 µF 25 V 0603, C1 and C2). A 25 V part keeps more
than a 10 V part of the same size, so C1 is expected to keep well over 1 µF;
confirm both at bring-up. On PMID, C5 keeps about 3.2 µF at 5 V typical, about
2.9 µF at its −10 % tolerance, and about 2.5 µF typical (2.25 µF at tolerance)
at the 6.2 V over-voltage limit. Meeting 3 µF there therefore relies on C2
keeping at least about 0.75 µF of its 10 µF, which is very likely but
unmeasured; measure PMID's capacitance at bring-up.

Larger input capacitance on IN draws a larger current spike when the contacts
touch the charging stand, which is a question for the stand's supply in #12.
It also holds charge on the contacts for a moment after the device is lifted
off the stand, until the charger's input and D1 discharge it; the decay is a
recorded bench criterion.

Board area: the three capacitors that grew from 0402 to 0603 (C1, C5, C6)
need about 2.7 mm² more courtyard each (KiCad's 0603 courtyard is 2.96 x 1.46
mm; 0402 is 1.82 x 0.92 mm), about 8 mm² in total. Removing TP9 gives back
about 3 mm² (its courtyard is a 2 mm circle), so the net growth is about 5 mm². The 0402 alternative for C6 (4.7 µF) keeps only about 2.0 µF at
3 V, short of the 2.2 µF the LDO needs, so the extra area was taken for the
LDO's stability.

## Every other value

| Ref | Value | Requirement and source | Outcome |
|---|---|---|---|
| R1, TH1 | 10 k parallel with a 10 k NTC (B 3380) | BQ25157 table 7-1, TS: "a 10-kΩ NTC thermistor in parallel to a 10-kΩ resistor" | Matches. TH1 has a placement rule next to the cell. |
| R2 | 100 k pull-up on /INT | open-drain output | Matches. |
| R3 | 100 k pull-up on /PG | table 7-1: 1 k to 100 k | Matches. |
| R9, R10 | 4.7 k I2C pull-ups | table 7-1 suggests 10 k | Kept at 4.7 k: three devices share the bus, and the extra current flows only while a line is low during a transaction. Revisit if measured idle current says otherwise. |
| /MR, /CE, NC, ADCIN | /MR and /CE left open; NC open; ADCIN grounded | table 7-1: /MR has a 125 k pull-up to BAT; /CE has a 900 k pull-down, which keeps charging on; NC may float; ADCIN may be grounded | Matches. |
| /LP | driven by the module | table 7-1: must be high for I2C when VIN is absent; 900 k pull-down | Matches; firmware must drive it high before I2C on battery. |
| R4, C7 | 1 k and 100 nF on the protection chip's VDD | LPB1010HQVF typical application | Matches. |
| U3 CTL | tied to the cell's negative | storage-mode pin with an internal pull-down | Storage mode unused; see the comment in `circuit.py`. |
| D1 | H7VL10B | 7 V working voltage; clamps at 10 V at 1 A and 16.7 V at 12 A (datasheet p2) | Below the charger input's 20 V absolute maximum. |
| C8 | 1 µF at the module's supply | HJSIP manual 5.2: place it close to the supply pins; it may be left off where space is short, because the module has internal capacitors | Kept: with R5 lifted and a meter in its place, it holds the module's supply up during radio bursts. Placement rule added. |
| U1 unused pins | left open | HJSIP manual 5.2: unused pins may float | Matches. |
| R8, C9, C10 | 0 ohm link; two shunts not fitted | HJSIP manual 3.2.1, antenna matching | Matches; tuning is a bench task. |
| C11 | 100 nF at the speech sensor | the SDV01-003 datasheet gives no value | Conventional choice; placement rule added. |
| C12 | one 100 nF for Vdd and Vdd_IO | LIS2DUX12 figure 8 shows 100 nF at each of pins 9 and 10, and 10 µF at pin 9 | Deliberate deviation to save a part: pins 9 and 10 are adjacent and on the same net, so one capacitor at the pins serves both. There is no local 10 µF bulk capacitor at pin 9: the nearest bulk capacitance is C6, upstream of R7 near the charger. This is part of the deviation; revisit at layout and bring-up. Placement rule at pin 9. |
| R5-R7 | 0 ohm measurement links | issue #13 | Matches. |

## Size review

The board must be as small as possible to mount on a tooth.

Done in this change:

- **TP9 (VIN test point) removed.** It duplicated the VIN charging contact
  J1, a larger pad on the same net. The I2C test points are renumbered TP9 and
  TP10.

Considered and not done for revision A:

- **0201 passives** would roughly halve the passive area, but 0201 capacitors
  lose even more capacitance under DC bias, and a first prototype needs hand
  rework. Revisit for revision B.
- **Leaving C8 off** is allowed by the module manual but would make current
  measurement through R5 unreliable.
- **Dropping the I2C test points** (TP9, TP10) would save about 6 mm², at
  the cost of probing the charger's I2C at bring-up on 0402 resistor pads.
- **Removing the measurement links R5-R7 and the antenna footprints C9/C10**
  is a revision B decision once power and tuning are measured.

The outline and part placement, which set the actual size, are #12 and #14.

## Still open

These criteria are recorded with their sources but need a built board:

- the charging contacts carry no voltage, and no current flows out of the
  cell through them, when the device is off the stand;
- the voltage on the contacts after lifting the device off the stand decays
  below 0.1 V, with the decay time recorded;
- firmware never sets the LDO above 3.1 V, the rail limit recorded for VRAIL,
  nor above 3.6 V, the speech sensor's absolute maximum (two criteria);
- the charger's programmed and power-on charge voltage and current are within
  the fitted cell's limits;
- charging stops outside about 0-45 °C, measured by cooling and heating the
  thermistor;
- the antenna is tuned with a NanoVNA in a mouth-like medium.

Follow-ups on the programming-jig pads, a time limit for the contact decay, and
the thermistor's position relative to the cell are in #60.

Also for layout and the enclosure (#12, #14): the module's antenna at a board
edge or corner with no copper or parts near or under it (HJSIP manual 5.2);
keep-out areas, which need board coordinates; and the speech sensor's vent
hole, which must stay open during reflow and be sealed afterwards (SDV01-003
datasheet, section 7).
