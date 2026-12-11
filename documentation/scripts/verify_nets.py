"""Independent connectivity check of the OBC schematic.

Reads the netlist exported by kicad-cli (06_Exports/CubeSat_OBC.net) and compares it with
  * the MCU pin allocation (pinmap.PINS, itself checked against the ST datasheet tables), and
  * the pin map below, written by hand from the manufacturers' datasheets (not from gen_obc.py).
Also checks that every symbol pin exists as a pad of the assigned footprint and vice versa,
and that each footprint matches the symbol's footprint filter.
Usage: python verify_nets.py <project_root>
"""
import fnmatch
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexpr as K  # noqa: E402
from pinmap import PINS  # noqa: E402

NC = None
EXPECT = {
    # TPS62162DSG (TI SLVSAM3, pin functions): 1 PGND 2 VIN 3 EN 4 AGND 5 FB 6 VOS 7 SW 8 PG 9 PAD
    "U101.1": "GND", "U101.2": "VIN_BUCK", "U101.3": "BUCK_EN", "U101.4": "GND", "U101.5": "GND",
    "U101.6": "+3V3_MAIN", "U101.7": "SW_NODE", "U101.8": "PGOOD_3V3", "U101.9": "GND",
    "L101.1": "SW_NODE", "L101.2": "+3V3_MAIN", "R102.1": "VIN_BUCK", "R102.2": "BUCK_EN",
    "R104.1": "+3V3_MAIN", "R104.2": "PGOOD_3V3",
    # input protection: J101 (JST XH, PDU J3 order), F101, D101 (SMA: pad 1 cathode), Q101 DMP3099L (1 G 2 S 3 D)
    "J101.1": "VIN_CONN", "J101.2": "GND", "F101.1": "VIN_CONN", "F101.2": "VIN_FUSED",
    "D101.1": "VIN_FUSED", "D101.2": "GND", "Q101.1": "Q101_GATE", "Q101.2": "+5V_IN", "Q101.3": "VIN_FUSED",
    "R101.1": "Q101_GATE", "R101.2": "GND", "FB101.1": "+5V_IN", "FB101.2": "VIN_BUCK",
    "R105.1": "+5V_IN", "R105.2": "VIN_SENSE", "R106.1": "VIN_SENSE", "R106.2": "GND",
    # CY15B104Q (Infineon 001-94240 Table 1): 1 /CS 2 SO 3 /WP 4 VSS 5 SI 6 SCK 7 /HOLD 8 VDD
    "U401.1": "FRAM_CS", "U401.2": "FRAM_MISO", "U401.3": "FRAM_WP", "U401.4": "GND", "U401.5": "FRAM_MOSI",
    "U401.6": "FRAM_SCK", "U401.7": "FRAM_HOLD", "U401.8": "+3V3_MAIN",
    "R401.2": "FRAM_CS", "R402.2": "FRAM_HOLD", "R403.2": "FRAM_WP",
    # microSD SPI mode (SD Physical Layer spec / Molex pin map: 1 DAT2 2 CD/DAT3 3 CMD 4 VDD 5 CLK 6 VSS 7 DAT0 8 DAT1)
    "J401.1": "SD_DAT1_2", "J401.2": "SD_CS", "J401.3": "SD_MOSI", "J401.4": "+3V3_MAIN", "J401.5": "SD_SCK",
    "J401.6": "GND", "J401.7": "SD_MISO", "J401.8": "SD_DAT1", "J401.9": "CARD_DETECT", "J401.10": "GND", "J401.11": "GND",
    "R404.2": "SD_CS", "R405.2": "SD_MOSI", "R406.2": "SD_MISO", "R407.2": "SD_DAT1_2", "R408.2": "SD_DAT1", "R411.2": "CARD_DETECT",
    # TPD4E05U06 DQA: IO 1, 2, 4, 5; GND 3, 8; NC 6, 7, 9, 10
    "U402.1": "SD_SCK", "U402.2": "SD_MOSI", "U402.3": "GND", "U402.4": "SD_MISO", "U402.5": "SD_CS",
    "U402.6": NC, "U402.7": NC, "U402.8": "GND", "U402.9": NC, "U402.10": NC,
    "D401.1": "CARD_DETECT", "D401.2": "GND",
    # MCP7940N SOIC-8 (DS20005010 Table 2-1): 1 X1 2 X2 3 VBAT 4 VSS 5 SDA 6 SCL 7 MFP 8 VCC
    "U501.1": "RTC_X1", "U501.2": "RTC_X2", "U501.3": "RTC_VBAT", "U501.4": "GND", "U501.5": "RTC_SDA",
    "U501.6": "RTC_SCL", "U501.7": "RTC_INT", "U501.8": "+3V3_MAIN",
    "Y501.1": "RTC_X2", "Y501.2": "RTC_X1", "R502.2": "RTC_SCL", "R503.2": "RTC_SDA", "R504.2": "RTC_INT",
    "JP501.1": "RTC_INT", "JP501.2": "RTC_SQW", "R501.1": "+3V3_MAIN", "R501.2": "VBAT_CHG",
    # BAT54 SOT-23 (Diodes DS11005): 1 anode 2 NC 3 cathode
    "D501.1": "VBAT_CHG", "D501.2": NC, "D501.3": "RTC_VBAT", "C504.1": "RTC_VBAT", "C504.2": "GND",
    # crystals
    "Y301.1": "OSC_IN", "Y301.2": "GND", "Y301.3": "OSC_OUT", "Y301.4": "GND", "Y302.1": "LSE_IN", "Y302.2": "LSE_OUT",
    "C301.1": "OSC_IN", "C302.1": "OSC_OUT", "C303.1": "LSE_IN", "C304.1": "LSE_OUT", "C501.1": "RTC_X1", "C502.1": "RTC_X2",
    "SW301.1": "NRST", "SW301.2": "GND", "C305.1": "NRST",
    # TCAN332 (TI SLLSEQ7 Figure 4-2): 1 TXD 2 GND 3 VCC 4 RXD 5 NC 6 CANL 7 CANH 8 NC
    "U601.1": "CAN_TX", "U601.2": "GND", "U601.3": "+3V3_MAIN", "U601.4": "CAN_RX", "U601.5": NC,
    "U601.6": "CAN_L", "U601.7": "CAN_H", "U601.8": NC,
    # ESD2CAN24 SOT-23: 1 IO1 2 IO2 3 GND
    "D601.1": "CAN_H", "D601.2": "CAN_L", "D601.3": "GND",
    "R601.1": "CAN_H", "R601.2": "CAN_TERM", "JP601.1": "CAN_TERM", "JP601.2": "CAN_L",
    "J601.1": "CAN_H", "J601.2": "CAN_L", "J601.3": "GND", "J601.MP": NC,
    "J602.1": "CAN_H", "J602.2": "CAN_L", "J602.3": "GND", "J602.MP": NC,
    # USB-C GCT USB4105 / USB Type-C spec receptacle pin map
    "J603.A4": "USB_VBUS", "J603.A9": "USB_VBUS", "J603.B4": "USB_VBUS", "J603.B9": "USB_VBUS",
    "J603.A5": "USB_CC1", "J603.B5": "USB_CC2", "J603.A6": "USB_DP", "J603.B6": "USB_DP",
    "J603.A7": "USB_DM", "J603.B7": "USB_DM", "J603.A8": NC, "J603.B8": NC, "J603.A1": "GND", "J603.A12": "GND",
    "J603.B1": "GND", "J603.B12": "GND", "J603.S1": "USB_SHIELD",
    "R602.1": "USB_CC1", "R602.2": "GND", "R603.1": "USB_CC2", "R603.2": "GND",
    # USBLC6-2SC6 (ST DS): 1 I/O1 2 GND 3 I/O2 4 I/O2 5 VBUS 6 I/O1
    "U603.1": "USB_DP", "U603.6": "USB_DP", "U603.3": "USB_DM", "U603.4": "USB_DM", "U603.2": "GND", "U603.5": "USB_VBUS",
    "R604.1": "USB_VBUS", "R604.2": "USB_VBUS_SENSE", "R605.1": "USB_VBUS_SENSE", "R605.2": "GND",
    # UART J604, FTDI TTL-232R-3V3 order: 1 GND 2 CTS# 3 VCC 4 TXD 5 RXD 6 RTS#
    "J604.1": "GND", "J604.2": NC, "J604.3": NC, "J604.4": "UART_RX_C", "J604.5": "UART_TX_C", "J604.6": NC,
    "R607.1": "UART_TX", "R607.2": "UART_TX_C", "R608.1": "UART_RX_C", "R608.2": "UART_RX",
    # ARM Cortex 10-pin debug (ARM DUI / Samtec FTSH): 1 VTref 2 SWDIO 3 GND 4 SWCLK 5 GND 6 SWO 7 key 8 NC 9 GNDdet 10 nRESET
    "J701.1": "+3V3_MAIN", "J701.2": "SWDIO", "J701.3": "GND", "J701.4": "SWCLK", "J701.5": "GND", "J701.6": "SWO",
    "J701.7": NC, "J701.8": NC, "J701.9": "GND", "J701.10": "NRST",
    "J702.1": "GND", "J702.2": "DBG_UART_TX", "J702.3": "DBG_UART_RX", "JP701.1": "+3V3_MAIN", "JP701.2": "BOOT0",
    "R201.1": "BOOT0", "R201.2": "GND",
    # sensor connectors = Project 04 / 05 netlists (pin n -> same function)
    "J801.1": "SENS_3V3", "J801.2": "SENSOR_SCL", "J801.3": "GND", "J801.4": "SENSOR_SDA", "J801.5": "SENSOR_INT_MAG",
    "J801.6": "GND", "J801.MP": NC,
    "J802.1": "SENS_3V3", "J802.2": "GND", "J802.3": "SENSOR_SCL", "J802.4": "SENSOR_SDA", "J802.5": "GND",
    "J802.6": "SENSOR_SPI_SCK", "J802.7": "SENSOR_SPI_MOSI", "J802.8": "SENSOR_SPI_MISO", "J802.9": "GND",
    "J802.10": "SENSOR_CS_ACC", "J802.11": "SENSOR_CS_GYRO", "J802.12": "SENSOR_INT_IMU1", "J802.13": "SENSOR_INT_IMU2",
    "J802.14": "SENSOR_INT_TEMP", "J802.15": "GND", "J802.MP": NC,
    "JP801.1": "+3V3_MAIN", "JP801.2": "SENS_3V3", "R801.2": "SENSOR_SCL", "R802.2": "SENSOR_SDA",
    # expansion J901
    "J901.1": "+3V3_MAIN", "J901.2": "+3V3_MAIN", "J901.3": "GND", "J901.4": "GND", "J901.5": "EXP_UART_TX_C",
    "J901.6": "EXP_UART_RX_C", "J901.7": "SENSOR_SCL", "J901.8": "SENSOR_SDA", "J901.9": "CAN_H", "J901.10": "CAN_L",
    "J901.11": "EXP_GPIO1_C", "J901.12": "EXP_GPIO2_C", "J901.13": "EXP_GPIO3_C", "J901.14": "GND", "J901.15": "GND",
    "J901.16": "GND", "J901.17": "+5V_EXP", "J901.18": "+5V_EXP", "J901.19": "GND", "J901.20": "GND",
    "R901.1": "EXP_GPIO1", "R902.1": "EXP_GPIO2", "R903.1": "EXP_GPIO3", "R905.1": "EXP_UART_TX", "R906.2": "EXP_UART_RX",
    "JP901.1": "+5V_IN", "JP901.2": "+5V_EXP",
    "FB201.1": "+3V3_MAIN", "FB201.2": "VDDA",
}
for p, (port, afn, func, net, conn, note) in PINS.items():
    EXPECT["U201.%d" % p] = net
for ref in ("U801", "U802", "U803"):
    for pn in (3, 8):
        EXPECT["%s.%d" % (ref, pn)] = "GND"
    for pn in (6, 7, 9, 10):
        EXPECT["%s.%d" % (ref, pn)] = NC
EXPECT.update({"U801.1": "SENSOR_SCL", "U801.2": "SENSOR_SDA", "U801.4": "SENSOR_INT_MAG", "U801.5": "SENSOR_SPI_SCK",
               "U802.1": "SENSOR_SPI_MOSI", "U802.2": "SENSOR_SPI_MISO", "U802.4": "SENSOR_CS_ACC", "U802.5": "SENSOR_CS_GYRO",
               "U803.1": "SENSOR_INT_IMU1", "U803.2": "SENSOR_INT_IMU2", "U803.4": "SENSOR_INT_TEMP", "U803.5": NC})

FPDIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"


def main(root):
    kp = os.path.join(root, "01_KiCad_Project")
    t = K.parse(open(os.path.join(root, "06_Exports", "CubeSat_OBC.net"), encoding="utf-8").read())
    got = {}
    for n in K.find(K.find1(t, "nets"), "net"):
        name = K.find1(n, "name")[1]
        short = name.rsplit("/", 1)[-1]
        for x in K.find(n, "node"):
            got[K.find1(x, "ref")[1] + "." + K.find1(x, "pin")[1]] = None if name.startswith("unconnected-") else short
    ok = True
    lines = ["PIN-TO-NET CHECK (expected from datasheets / MCU pin allocation vs kicad-cli netlist)"]
    key = lambda s: (re.sub(r"\d", "", s.split(".")[0]), int(re.sub(r"\D", "", s.split(".")[0]) or 0), s)
    for k in sorted(EXPECT, key=key):
        e, g = EXPECT[k], got.get(k, "MISSING")
        res = "OK" if e == g else "FAIL"
        ok &= res == "OK"
        lines.append("  %-8s expected %-16s netlist %-16s %s" % (k, e or "(no connect)", g or "(no connect)", res))
    lines.append("pins checked: %d -> %s" % (len(EXPECT), "ALL OK" if ok else "FAILURES"))
    # every net must have >= 2 pins
    nets = {}
    for k, v in got.items():
        if v:
            nets.setdefault(v, []).append(k)
    singles = [n for n, v in nets.items() if len(v) < 2]
    lines.append("nets: %d, single-pin nets: %s" % (len(nets), singles or "none"))
    ok &= not singles

    lines.append("\nSYMBOL-PIN vs FOOTPRINT-PAD and FOOTPRINT-FILTER CHECK")
    libs = {"CubeSat_OBC": os.path.join(kp, "Libraries", "Footprints", "CubeSat_OBC.pretty")}
    pins = {}
    for k in got:
        r, p = k.split(".", 1)
        pins.setdefault(r, set()).add(p)
    ok2 = True
    comps = K.find(K.find1(t, "components"), "comp")
    for c in comps:
        ref, fp = K.find1(c, "ref")[1], K.find1(c, "footprint")[1]
        lib, name = fp.split(":")
        path = os.path.join(libs.get(lib, os.path.join(FPDIR, lib + ".pretty")), name + ".kicad_mod")
        pads = set(re.findall(r'\(pad "([^"]+)"', open(path, encoding="utf-8").read())) - {""}
        mine = pins.get(ref, set())
        res = "OK" if pads == mine else "MISMATCH"
        lp = K.find1(c, "libsource")
        flt = ""
        for prop in K.find(c, "property"):
            if prop[1] == "ki_fp_filters":
                flt = prop[2]
        if flt and not any(fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(fp, pat) for pat in flt.split()):
            res += " FILTER(%s)" % flt
        ok2 &= res == "OK"
        srt = lambda s: sorted(s, key=lambda v: (len(v), v))
        lines.append("  %-6s %-70s pins %-3d pads %-3d %s" % (ref, fp, len(mine), len(pads), res))
        del lp
    lines.append("components checked: %d -> %s" % (len(comps), "ALL OK" if ok2 else "PROBLEMS"))
    print("\n".join(lines))
    return 0 if ok and ok2 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
