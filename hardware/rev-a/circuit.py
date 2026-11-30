# ToothSayer board revision A: circuit description (SKiDL).
#
# This file is the source of the revision A schematic. The PCB service runs it
# with SKiDL and generates the KiCad schematic, netlist and starting board from
# it. Part choices and the reasons for them are in GitHub issues #11 and #13.
#
# Pin numbers below were checked against each manufacturer's pin table:
#   HJSIP HJ-N54L_SIP hardware design manual v1.1, table 2-2
#   TI BQ25157 datasheet (SLUSEC5A), table 7-1
#   Lowpower LPB1010HQVF datasheet rev 1.2, page 2
#   ST LIS2DUX12 datasheet, table 1 (page 5)
#   Goertek SDV01-003 datasheet v1.2, table 5
# The imported symbols (JLCEDA/EasyEDA Official Library) use the same numbers.

from skidl import *

LCSC_LIB = "lcsc"

# How a part gets onto the board, exported as the BOM's "Assembly" column.
# KiCad's own do-not-populate flag can't be set from this circuit code, so the
# BOM carries the instruction explicitly. Only exceptions carry the field: a
# blank Assembly means JLCPCB places the part from its own stock. (Writing the
# field on every part made schematic generation run past its time limit.)
SUPPLIED_BY_US = "JLCPCB, part supplied by us (buy from DigiKey)"
NOT_FITTED = "Not fitted"
BARE_PAD = "No part (bare pad)"


def lcsc_part(symbol, footprint, lcsc, ref, value=None):
    """A part with its symbol from the project's imported LCSC library and its assembly number.

    A footprint given as "library:name" is used as is (the project's
    "toothsayer" library holds footprints corrected to the manufacturers'
    land patterns); a bare name refers to the imported LCSC library.
    """
    if ":" not in footprint:
        footprint = LCSC_LIB + ":" + footprint
    p = Part(LCSC_LIB, symbol, footprint=footprint, ref=ref)
    if value:
        p.value = value
    p.fields["LCSC"] = lcsc
    return p


def res(value, lcsc, ref):
    p = Part("Device", "R", value=value, footprint="Resistor_SMD:R_0402_1005Metric", ref=ref)
    p.fields["LCSC"] = lcsc
    return p


def cap(value, lcsc, ref, footprint="Capacitor_SMD:C_0402_1005Metric"):
    p = Part("Device", "C", value=value, footprint=footprint, ref=ref)
    if lcsc:
        p.fields["LCSC"] = lcsc
    else:
        p.fields["Assembly"] = NOT_FITTED
    return p


def pad(ref, value, footprint):
    """A bare copper pad: test point, wire pad, cell tab pad or charging contact."""
    p = Part("Connector", "TestPoint", value=value, footprint=footprint, ref=ref)
    p.fields["Assembly"] = BARE_PAD
    return p



# JLCPCB basic parts for passives.
R_10K, R_4K7, R_1K, R_100K, R_0 = "C25744", "C25900", "C11702", "C25741", "C17168"
C_100N, C_1U_25V, C_2U2_6V3, C_10U_25V = "C1525", "C52923", "C12530", "C96446"
C_4U7_10V, C_10U_10V = "C23733", "C19702"

# Each function below draws as its own schematic sheet. The nets passed in
# are the sheet's connections to the rest of the board; nets made inside a
# function stay on that sheet.


# ---------------------------------------------------------------- charging contacts
@subcircuit
def charging_contacts(vin, gnd):
    # Two exposed pads that meet the charging stand. The charger's input has
    # back-to-back blocking transistors, so no battery voltage reaches these
    # pads when the device is off the stand.
    j_vin = pad("J1", "CHG+", "TestPoint:TestPoint_Pad_D2.0mm")
    j_gnd = pad("J2", "CHG-", "TestPoint:TestPoint_Pad_2.0x2.0mm")
    vin += j_vin[1]
    gnd += j_gnd[1]

    # Surge/ESD diode across the exposed input: 7 V working voltage, clamps
    # well below the charger input's 20 V absolute maximum.
    d_tvs = lcsc_part("H7VL10B", "toothsayer:H7VL10B_DFN1006-2L", "C20615787", "D1", "H7VL10B")
    vin += d_tvs[1]
    gnd += d_tvs[2]


# ---------------------------------------------------------------- charger (TI BQ25157)
@subcircuit
def charger(vin, pmid, vbat, vrail, gnd, sda, scl, chg_int_n, chg_lp_n, chg_pg_n):
    u_chg = lcsc_part("BQ25157YFPR", "toothsayer:BQ25157_DSBGA-20_YFP0020", "C3682440", "U2", "BQ25157YFPR")
    vin += u_chg["A1"]                    # IN
    pmid += u_chg["A2"], u_chg["B2"]      # PMID (never tied to IN: that would drain the cell out through IN)
    vbat += u_chg["A3"], u_chg["B3"]      # BAT
    gnd += u_chg["A4"]                    # GND
    chg_pg_n += u_chg["B1"]               # /PG, open drain, low while a valid input is present
    ts = Net("CHG_TS")
    ts += u_chg["B4"]                     # TS, battery thermistor
    u_chg["C1"] += NC                     # /MR: internal pull-up; the sealed device has no button
    u_chg["C2"] += NC                     # /CE: internal pull-down keeps charging enabled; firmware can stop it over I2C
    u_chg["C3"] += NC                     # NC
    gnd += u_chg["C4"]                    # ADCIN unused: datasheet allows ground
    vdd_chg = Net("CHG_VDD")
    vdd_chg += u_chg["D1"]                # VDD, the charger's internal 1.8 V logic supply
    chg_int_n += u_chg["D2"]              # /INT, open drain
    chg_lp_n += u_chg["D3"]               # /LP: firmware holds low except for I2C and ADC reads
    vrail += u_chg["D4"]                  # LS/LDO output: system rail, on by default at 1.8 V
    vrail += u_chg["E1"]                  # VIO: logic levels follow the system rail
    sda += u_chg["E2"]
    scl += u_chg["E3"]
    pmid += u_chg["E4"]                   # VINLS: the LDO runs from PMID

    # Charger capacitors (datasheet pin table). Ceramic capacitors lose much
    # of their capacitance under DC voltage, so each is sized for what it keeps
    # at its working voltage, read from Samsung's DC-bias curves (typical):
    #   C1 IN, 5 V: at least 1 uF. A 1 uF 25 V 0402 keeps about 0.43 uF, so
    #     this is the 25 V 10 uF 0603 already used for C2.
    #   C2 PMID, 5 V from the stand (6.2 V at the input's over-voltage
    #     limit): at least 3 uF after derating. C5 on the same net keeps
    #     about 3.2 uF at 5 V by itself; at 6.2 V it keeps about 2.5 uF and
    #     C2 must supply the rest. No curve was found for C2's part, so
    #     measure PMID's capacitance at bring-up.
    #   C3 BAT, up to 4.35 V: at least 1 uF; a 4.7 uF 10 V 0402 keeps about
    #     1.4 uF at 4.2 V.
    #   C5 VINLS (on PMID): at least 1 uF; a 10 uF 10 V 0603 keeps about
    #     3.2 uF at 5 V.
    #   C6 LS/LDO, 3.0 V rail: 2.2 uF after derating, for the LDO's
    #     stability. A 2.2 uF 0402 keeps about 1.1 uF at 3 V; a 10 uF 10 V
    #     0603 keeps about 4.8 uF.
    c_in = cap("10uF 25V", C_10U_25V, "C1", "Capacitor_SMD:C_0603_1608Metric"); vin += c_in[1]; gnd += c_in[2]
    c_pmid = cap("10uF 25V", C_10U_25V, "C2", "Capacitor_SMD:C_0603_1608Metric"); pmid += c_pmid[1]; gnd += c_pmid[2]
    c_bat = cap("4.7uF", C_4U7_10V, "C3"); vbat += c_bat[1]; gnd += c_bat[2]
    c_vdd = cap("2.2uF", C_2U2_6V3, "C4"); vdd_chg += c_vdd[1]; gnd += c_vdd[2]
    c_vinls = cap("10uF 10V", C_10U_10V, "C5", "Capacitor_SMD:C_0603_1608Metric"); pmid += c_vinls[1]; gnd += c_vinls[2]
    c_ldo = cap("10uF 10V", C_10U_10V, "C6", "Capacitor_SMD:C_0603_1608Metric"); vrail += c_ldo[1]; gnd += c_ldo[2]

    # Battery thermistor on TS: 10 k NTC (B = 3380) in parallel with 10 k,
    # placed next to the cell, so the charger refuses to charge outside 0-45 C.
    th1 = lcsc_part("NCP15XH103F03RC", "toothsayer:NCP15_0402_Murata", "C77131", "TH1", "10k NTC B3380")
    r_ts = res("10k", R_10K, "R1")
    ts += th1[1], r_ts[1]
    gnd += th1[2], r_ts[2]

    # Open-drain status lines: pull-ups to the system rail.
    r_int = res("100k", R_100K, "R2"); vrail += r_int[1]; chg_int_n += r_int[2]
    r_pg = res("100k", R_100K, "R3"); vrail += r_pg[1]; chg_pg_n += r_pg[2]


# ---------------------------------------------------------------- cell and protection (Lowpower LPB1010HQVF)
@subcircuit
def cell_and_protection(vbat, gnd):
    # The protection chip sits in the cell's negative lead: the cell's
    # positive goes straight to the charger's BAT pin, the cell's negative goes
    # to the chip's GND pin, and the chip's switched VM pin is board ground.
    cell_n = Net("CELL_N")                # cell negative, protection chip GND side
    u_prot = lcsc_part("LPB1010HQVF", "toothsayer:LPB1010HQVF_TDFN-4_1x1", "C47345803", "U3", "LPB1010HQVF")
    prot_vdd = Net("PROT_VDD")
    r_prot = res("1k", R_1K, "R4")        # datasheet typical application: 1 k to VDD, 0.1 uF VDD-GND
    vbat += r_prot[1]
    prot_vdd += r_prot[2], u_prot[1]      # VDD
    cell_n += u_prot[2]                   # GND = cell negative
    cell_n += u_prot[3]                   # CTL tied low: storage mode unused (exit condition undocumented)
    gnd += u_prot[4]                      # VM = board ground
    cell_n += u_prot[5]                   # exposed pad to the chip's own GND; tying it to board ground could bypass the switch
    c_prot = cap("100nF", C_100N, "C7"); prot_vdd += c_prot[1]; cell_n += c_prot[2]

    # Hand-solder pads for the cell's tabs or wire leads; round = positive,
    # square = negative. The cell is fitted by hand after assembly.
    bt_p = pad("BT1", "CELL+", "TestPoint:TestPoint_Pad_D1.5mm")
    bt_n = pad("BT2", "CELL-", "TestPoint:TestPoint_Pad_1.5x1.5mm")
    vbat += bt_p[1]
    cell_n += bt_n[1]

    # Wire pads to run the board from a bench supply with no cell fitted
    # (supply to VCELL and board ground, bypassing the protection chip).
    tp_wire_p = pad("TP1", "WIRE_VCELL", "TestPoint:TestPoint_Pad_D1.0mm")
    tp_wire_n = pad("TP2", "WIRE_GND", "TestPoint:TestPoint_Pad_1.0x1.0mm")
    vbat += tp_wire_p[1]
    gnd += tp_wire_n[1]


# ---------------------------------------------------------------- current-measurement links
@subcircuit
def measurement_links(vrail, vdd_nrf, vdd_mic, vdd_acc):
    # One 0 ohm link per load. Lift a link and put a meter across its pads to
    # measure that load alone.
    for ref, out_net in (("R5", vdd_nrf), ("R6", vdd_mic), ("R7", vdd_acc)):
        link = res("0R", R_0, ref)
        vrail += link[1]
        out_net += link[2]


# ---------------------------------------------------------------- Bluetooth module (HJSIP HJ-N54L_SIP, nRF54L15)
@subcircuit
def bluetooth_module(vdd_nrf, vrail, gnd, scl, sda, pdm_clk, pdm_data, acc_int1, acc_int2,
                     chg_int_n, chg_lp_n, chg_pg_n, swdio, swdclk, nreset):
    u_ble = lcsc_part("HJ-N54_SIP-L15", "COMM-SMD_L4.5-W4.5-P0.55-S0.55-TR_HJ-N54_SIP-L15", "C54021748", "U1", "HJ-N54L_SIP")
    vdd_nrf += u_ble[42], u_ble[43], u_ble[44], u_ble[45]   # VDD_NRF
    gnd += u_ble[19], u_ble[22], u_ble[25], u_ble[39]        # GND
    swdio += u_ble[2]
    swdclk += u_ble[28]
    nreset += u_ble[37]
    c_ble = cap("1uF", C_1U_25V, "C8"); vdd_nrf += c_ble[1]; gnd += c_ble[2]

    # Pin assignment. I2C and PDM serve from port 1; SCL and the PDM clock use
    # port-1 clock pins (P1.03, P1.04, P1.08, P1.11, P1.12 on the nRF54L15)
    # with their data lines on neighbouring pins. P1.00/P1.01 carry the
    # module's built-in 32.768 kHz crystal; P1.02/P1.03 start as NFC pins.
    scl += u_ble[15]        # P1.11 (clock pin)
    sda += u_ble[18]        # P1.10
    pdm_clk += u_ble[17]    # P1.12 (clock pin)
    pdm_data += u_ble[14]   # P1.13
    acc_int1 += u_ble[9]    # P1.06
    acc_int2 += u_ble[7]    # P1.07
    chg_int_n += u_ble[11]  # P1.05
    chg_lp_n += u_ble[32]   # P1.14
    chg_pg_n += u_ble[36]   # P1.09
    for pin in (1, 3, 4, 5, 6, 8, 10, 12, 13, 16, 20, 21, 26, 27, 29, 30, 31, 33, 34, 35, 38, 40, 41):
        u_ble[pin] += NC

    # Antenna: built-in antenna, with a pi network between RF (23) and the
    # antenna input (24). The series part is fitted as a 0 ohm link; the two
    # shunt parts are left unfitted until tuning shows a need.
    rf_out, ant_in = Net("RF_OUT"), Net("ANT_IN")
    rf_out += u_ble[23]
    ant_in += u_ble[24]
    c_pi1 = cap("DNP", None, "C9")
    r_pi = res("0R", R_0, "R8")
    c_pi2 = cap("DNP", None, "C10")
    rf_out += c_pi1[1], r_pi[1]
    gnd += c_pi1[2]
    ant_in += r_pi[2], c_pi2[1]
    gnd += c_pi2[2]

    # I2C pull-ups to the system rail.
    r_scl = res("4.7k", R_4K7, "R9"); vrail += r_scl[1]; scl += r_scl[2]
    r_sda = res("4.7k", R_4K7, "R10"); vrail += r_sda[1]; sda += r_sda[2]


# ---------------------------------------------------------------- speech sensor (Goertek SDV01-003), PDM
@subcircuit
def speech_sensor(vdd_mic, gnd, pdm_clk, pdm_data):
    u_mic = lcsc_part("SDV01-003", "toothsayer:SDV01-003_LGA-6", "C7310085", "U4", "SDV01-003")
    u_mic.fields["Assembly"] = SUPPLIED_BY_US  # no JLCPCB stock; buy from DigiKey and consign
    vdd_mic += u_mic[1]
    pdm_clk += u_mic[2]
    pdm_data += u_mic[3]
    gnd += u_mic[4], u_mic[6]
    gnd += u_mic[5]          # L/R to ground: data valid on the falling clock edge
    c_mic = cap("100nF", C_100N, "C11"); vdd_mic += c_mic[1]; gnd += c_mic[2]


# ---------------------------------------------------------------- motion sensor (ST LIS2DUX12), I2C address 0x18
@subcircuit
def motion_sensor(vdd_acc, gnd, scl, sda, acc_int1, acc_int2):
    u_acc = lcsc_part("LIS2DUX12TR", "toothsayer:LIS2DUX12_LGA-12_2x2", "C17548754", "U5", "LIS2DUX12")
    scl += u_acc[1]
    vdd_acc += u_acc[2]      # CS high selects I2C
    gnd += u_acc[3]          # SA0 low: address 0x18
    sda += u_acc[4]
    u_acc[5] += NC           # NC
    gnd += u_acc[6], u_acc[8]
    gnd += u_acc[7]          # RES/EXT_CLK: datasheet says connect to GND when unused
    vdd_acc += u_acc[9], u_acc[10]   # Vdd, Vdd_IO
    acc_int2 += u_acc[11]
    acc_int1 += u_acc[12]    # wake-capable GPIO: a gesture such as a double tooth click wakes the device
    c_acc = cap("100nF", C_100N, "C12"); vdd_acc += c_acc[1]; gnd += c_acc[2]


# ---------------------------------------------------------------- programming and test pads
@subcircuit
def test_pads(swdio, swdclk, nreset, vrail, gnd, pmid, scl, sda):
    for ref, value, net in (
        ("TP3", "SWDIO", swdio),
        ("TP4", "SWDCLK", swdclk),
        ("TP5", "NRESET", nreset),
        ("TP6", "VRAIL", vrail),
        ("TP7", "GND", gnd),
        ("TP8", "PMID", pmid),
        ("TP9", "I2C_SCL", scl),
        ("TP10", "I2C_SDA", sda),
    ):
        tp = pad(ref, value, "TestPoint:TestPoint_Pad_D1.0mm")
        net += tp[1]


# ---------------------------------------------------------------- nets shared between sheets
gnd = Net("GND")            # board ground: the protection chip's switched side (VM)
vin = Net("VIN")            # charging contact, positive
pmid = Net("PMID")          # charger system output; equals VIN while charging (up to 6.2 V)
vbat = Net("VCELL")         # cell positive, charger BAT pin
vrail = Net("VRAIL")        # charger LDO output: the single 1.8-3.0 V system rail
vdd_nrf = Net("VDD_NRF")    # module supply after its current-measurement link
vdd_mic = Net("VDD_MIC")    # speech sensor supply after its link
vdd_acc = Net("VDD_ACC")    # motion sensor supply after its link

scl, sda = Net("I2C_SCL"), Net("I2C_SDA")
pdm_clk, pdm_data = Net("PDM_CLK"), Net("PDM_DATA")
acc_int1, acc_int2 = Net("ACC_INT1"), Net("ACC_INT2")
chg_int_n, chg_lp_n, chg_pg_n = Net("CHG_INT_N"), Net("CHG_LP_N"), Net("CHG_PG_N")
swdio, swdclk, nreset = Net("SWDIO"), Net("SWDCLK"), Net("NRESET")

# ---------------------------------------------------------------- the board
charging_contacts(vin, gnd)
charger(vin, pmid, vbat, vrail, gnd, sda, scl, chg_int_n, chg_lp_n, chg_pg_n)
cell_and_protection(vbat, gnd)
measurement_links(vrail, vdd_nrf, vdd_mic, vdd_acc)
bluetooth_module(vdd_nrf, vrail, gnd, scl, sda, pdm_clk, pdm_data, acc_int1, acc_int2,
                 chg_int_n, chg_lp_n, chg_pg_n, swdio, swdclk, nreset)
speech_sensor(vdd_mic, gnd, pdm_clk, pdm_data)
motion_sensor(vdd_acc, gnd, scl, sda, acc_int1, acc_int2)
test_pads(swdio, swdclk, nreset, vrail, gnd, pmid, scl, sda)

# ---------------------------------------------------------------- ERC power flag
# Board ground is driven through the protection chip's switch (U3 VM), which
# the symbol cannot express; the flag tells the rules check the net is driven.
pwr_flag = Part("power", "PWR_FLAG")
gnd += pwr_flag[1]
