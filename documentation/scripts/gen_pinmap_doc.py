"""Check pinmap.PINS against the STM32L476 datasheet tables and the KiCad symbol, then write
03_Engineering_Calculations/MCU_Pin_Allocation.md.

Checks:
  1. Pin name at every LQFP-64 position = DS10198 Table 16 (extracted by extract_stm32_pins.py).
  2. Every AFn claim = DS10198 Table 17/18 entry for that port (extracted by extract_stm32_af.py).
  3. Every "ADD:" claim appears in the Table 16 additional-functions column.
  4. KiCad symbol MCU_ST_STM32L4:STM32L476RGTx pin names match.
  5. No net is driven by two MCU pins (except power/GND), EXTI lines are unique, SWD pins are reserved.
Usage: python gen_pinmap_doc.py <project_root>
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexpr as K  # noqa: E402
from pinmap import PINS  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
norm = lambda s: re.sub(r"[\s_\-/()]", "", s or "").upper()


def main(root):
    t16 = json.load(open(os.path.join(HERE, "datasheet_extract", "stm32l476_lqfp64_pins.json")))
    af = json.load(open(os.path.join(HERE, "datasheet_extract", "stm32l476_af_table.json")))
    sym = K.pins(K.flat_symbol("MCU_ST_STM32L4", "STM32L476RGTx"))
    errors, rows = [], []
    assert sorted(PINS) == list(range(1, 65)), "pin map must cover pins 1-64"
    for p in range(1, 65):
        port, afn, func, net, conn, note = PINS[p]
        ds_name, ptype, io, notes, addf = t16[str(p)]
        ok_name = norm(ds_name).startswith(norm(port.split("-")[0])) or norm(port) in norm(ds_name)
        if not ok_name:
            errors.append("pin %d: map says %s, datasheet says %s" % (p, port, ds_name))
        kname = sym[str(p)][3]
        if norm(kname) not in norm(port) and norm(port.split("-")[0]) != norm(kname):
            errors.append("pin %d: KiCad symbol pin name %s vs %s" % (p, kname, port))
        check = "Table 16 name OK"
        if afn is not None:
            key = port.split("-")[0].split(" ")[0]
            lo, hi = af[key]["AF0-7"], af[key]["AF8-15"]
            cell = (lo + hi)[afn]
            if norm(func) not in norm(cell):
                errors.append("pin %d %s AF%d: expected %s, table has %s" % (p, key, afn, func, cell))
            check = "AF%d = %s (Table %s)" % (afn, cell.replace("_", "").replace(" ", "_").strip("_"), "17" if afn < 8 else "18")
        elif func.startswith("ADD:"):
            want = func[4:].strip()
            if norm(want) not in norm(addf):
                errors.append("pin %d: additional function %s not in %s" % (p, want, addf))
            check = "Additional function %s (Table 16)" % want
        io_s = (io or "-").replace(" _", "").replace(" ", "_")
        rows.append((p, port, ptype, io_s, func, net, conn, check, note))
    # conflicts
    sig = {}
    for p, (port, afn, func, net, conn, note) in PINS.items():
        if func != "SYS":
            sig.setdefault(net, []).append(p)
    for net, ps in sig.items():
        if len(ps) > 1:
            errors.append("net %s on several MCU pins %s" % (net, ps))
    exti = {}
    for p, (port, afn, func, net, conn, note) in PINS.items():
        if "EXTI" in func:
            line = int(re.search(r"EXTI(\d+)", func).group(1))
            exti.setdefault(line, []).append(p)
    for line, ps in exti.items():
        if len(ps) > 1:
            errors.append("EXTI line %d shared by pins %s" % (line, ps))
    assert PINS[46][3] == "SWDIO" and PINS[49][3] == "SWCLK"
    status = "PASS - 64/64 pins checked, no conflicts" if not errors else "FAIL:\n" + "\n".join(errors)
    print(status)
    write_md(root, rows, status)
    return 0 if not errors else 1


def write_md(root, rows, status):
    out = os.path.join(root, "03_Engineering_Calculations", "MCU_Pin_Allocation.md")
    L = ["# MCU Pin Allocation - STM32L476RGT6 (LQFP-64)", "",
         "Project 06 CubeSat OBC & Data Handling Board. Written **before** the MCU sheet was drawn; the schematic "
         "generator (`05_Documentation/scripts/gen_obc.py`) takes its MCU nets from the same table "
         "(`pinmap.py`), and `verify_nets.py` checks the exported netlist against it.", "",
         "Sources: ST DS10198 Rev 11 (`02_Datasheets/ST_STM32L476xx_DS10198.pdf`) - Figure 16 LQFP64 pinout, "
         "Table 16 pin definitions, Table 17 AF0-AF7, Table 18 AF8-AF15; ST AN4555 (hardware getting started). "
         "Tables 16-18 were extracted from the PDF by `extract_stm32_pins.py` / `extract_stm32_af.py` "
         "(JSON in `05_Documentation/scripts/datasheet_extract/`), and every row below is checked against them by "
         "`gen_pinmap_doc.py`.", "",
         "**Automatic check result:** " + status, "",
         "## Important datasheet facts used", "",
         "- **No VCAP pins.** The STM32L476 has no VCAP_1/VCAP_2 pins (the internal regulator needs no external "
         "capacitor, unlike STM32F4/F7). LQFP-64 power pins are VBAT (1), VSSA/VREF- (12), VDDA/VREF+ (13), "
         "VSS (18, 31, 47, 63), VDD (19, 32, 64) and VDDUSB (48). The brief's 'VCAP' requirement is therefore "
         "satisfied by documenting that there is nothing to connect.",
         "- **CAN is bxCAN (CAN1), classical CAN 2.0A/B only - no FDCAN.** CAN1_RX/CAN1_TX are AF9 on PB8/PB9 "
         "(also PA11/PA12, which are taken by USB). Nets are CAN_RX / CAN_TX.",
         "- **USB OTG FS:** OTG_FS_DM = PA11 AF10, OTG_FS_DP = PA12 AF10, OTG_FS_VBUS = PA9 (additional function). "
         "Device-only, so OTG_FS_ID (PA10) is not used. The L476 has **no HSI48**: the 48 MHz USB clock comes from "
         "PLLSAI1 fed by the 16 MHz HSE (or from MSI trimmed by the LSE in PLL mode).",
         "- **BOOT0** is a dedicated pin (60): 10 k pull-down = boot from main Flash; JP701 to +3V3 = system "
         "bootloader (USART/USB DFU). nBOOT1 option bit left at default.",
         "- **SWD** uses PA13 (SWDIO) and PA14 (SWCLK), AF0 after reset; SWO on PB3. JTAG-only pins PA15 (JTDI) and "
         "PB4 (NJTRST) are released for GPIO because only SWD is used.",
         "- PA4 / PA5 / PA3 / PB0 are 'TT' (3.6 V tolerant) pins - all signals here are 3.3 V, so this is fine.",
         "- PC13-PC15 are in the backup domain: low drive (3 mA, 2 MHz). PC13 is used only as an input "
         "(CARD_DETECT), PC14/PC15 for the LSE crystal.", "",
         "## Pin table", "",
         "| MCU physical pin | GPIO / pin name | Type | I/O structure | Alternate function | Signal | Connected component | Datasheet check | Note |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| %d | %s | %s | %s | %s | `%s` | %s | %s | %s |" % r)
    L += ["", "## Peripheral summary and conflict check", "",
          "| Peripheral | Pins | Use | Conflict check |", "|---|---|---|---|",
          "| SPI1 (AF5) | PA5 SCK, PA6 MISO, PA7 MOSI, PA4 GPIO CS | microSD (SPI mode) | SPI1 used only here |",
          "| SPI2 (AF5) | PB13 SCK, PB14 MISO, PB15 MOSI, PB12 GPIO CS | F-RAM CY15B104Q | PB13/PB14 also offer I2C2 (AF4) - I2C2 is on PB10/PB11 instead |",
          "| SPI3 (AF6) | PC10 SCK, PC11 MISO, PC12 MOSI; PB0/PB1 GPIO CS | external sensor SPI (BMI088) | UART4/USART3 alternatives on PC10/PC11 not used |",
          "| I2C1 (AF4) | PB6 SCL, PB7 SDA | RTC MCP7940N (internal bus) | separate from sensor bus |",
          "| I2C2 (AF4) | PB10 SCL, PB11 SDA | external sensor boards + expansion | LPUART1 (AF8) alternative on PB10/PB11 not used |",
          "| CAN1 (AF9) | PB8 RX, PB9 TX | TCAN332 transceiver | PA11/PA12 CAN option not used (USB) |",
          "| USB OTG FS (AF10) | PA11 DM, PA12 DP, PA9 VBUS sense | USB-C device | USART1 on PA9/PA10 not used |",
          "| USART2 (AF7) | PA2 TX, PA3 RX | UART connector J604 (debug / telemetry) | - |",
          "| USART3 (AF7) | PC4 TX, PC5 RX | debug UART J702 on the programming area | - |",
          "| LPUART1 (AF8) | PC1 TX, PC0 RX | expansion connector UART (future comms board) | I2C3 on PC0/PC1 not used |",
          "| TIM2_CH2 (AF1) | PA1 | RTC square-wave capture (RTC_SQW) | - |",
          "| ADC123_IN3 | PC2 | 5 V input monitor (VIN_SENSE) | - |",
          "| EXTI | 0 PA0 RTC_INT, 6 PC6, 7 PC7, 8 PC8, 9 PC9 sensor interrupts, 13 PC13 CARD_DETECT | interrupts | every EXTI line used once |",
          "| SWD | PA13, PA14, PB3 SWO, NRST | J701 ARM 10-pin | reserved, never reassigned |",
          "| Oscillators | PH0/PH1 HSE 16 MHz, PC14/PC15 LSE 32.768 kHz | clocks | reserved |",
          "", "## Spare GPIO", "",
          "All 51 I/O pins are assigned. Pins with no fixed function are routed to the expansion connector J901 "
          "through 100 Ohm series resistors: EXP_GPIO1 (PC3, also ADC123_IN4), EXP_GPIO2 (PA8, MCO), "
          "EXP_GPIO3 (PA10). LED_STATUS (PB4) and LED_FAULT (PB5) drive the two status LEDs.", "",
          "## Clock plan (firmware)", "",
          "- HSE 16 MHz crystal -> PLL (M=2, N=20, R=2) -> SYSCLK 80 MHz (Range 1, 4 Flash wait states).",
          "- PLLSAI1 (shared M=2 -> 8 MHz input, N=12 -> VCO 96 MHz, Q=2) -> 48 MHz for USB OTG FS.",
          "- LSE 32.768 kHz -> internal RTC, and optionally MSI PLL-mode trimming. LSEDRV must be set to "
          "'medium high' (see Engineering_Calculations.md, crystal section).",
          "- CAN1 from PCLK1 = 80 MHz: prescaler 10, 1 + 13 + 2 TQ = 16 TQ -> 500 kbit/s, sample point 87.5 %."]
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
