# PCB stack-up and design rules

## Layer use

| Layer | KiCad name | Type | Use |
|---|---|---|---|
| L1 | F.Cu | signal | All parts (single-sided assembly), short signal routing, preferred horizontal |
| L2 | In1.Cu | power (plane) | Solid **GND** plane, every SMD ground pad has its own via |
| L3 | In2.Cu | power (plane) | **+3V3_MAIN** plane |
| L4 | B.Cu | signal | Signal routing, preferred vertical |

Board: 90.17 × 95.89 mm, 1.6 mm FR-4, 4 × M3 holes (3.2 mm NPTH) inset 4 mm from the corners. The outline follows the common PC/104-style CubeSat card size, but the hole positions are generic: **check them against the chosen CubeSat structure before ordering.**

## Dielectric thicknesses and impedance

The dielectric thicknesses depend on the fabricator's standard 4-layer stack, which has not been chosen. **No controlled impedance is claimed.** USB full speed (12 Mbit/s) does not need controlled impedance at these lengths (USB_DP / USB_DM are about 5 cm long, over the unbroken GND plane on L2). If 90 Ω differential is wanted later, the fabricator's stack-up and their impedance calculator must be used to set the pair width and gap, and the board ordered with impedance control.

## Design rules (Board Setup)

| Rule | Value | Note |
|---|---|---|
| Minimum clearance | 0.15 mm | Default net class and Freerouting use 0.20 mm |
| Minimum track | 0.15 mm | default signal track 0.20 mm |
| Power net class | 0.40 mm track, 0.8/0.4 mm via | +5V_IN, VIN_CONN, VIN_FUSED, VIN_BUCK, SW_NODE, USB_VBUS, +5V_EXP |
| Default via | 0.6 mm pad / 0.3 mm drill | through vias only |
| Minimum through-hole drill | 0.25 mm | needed by the thermal vias inside the U101 (TPS62162 WSON-8) library footprint; all routed vias are 0.3 mm or larger |
| Hole clearance | 0.25 mm | |
| Copper to edge | 0.3 mm | |
| Plane zones | 0.2 mm clearance, thermal reliefs 0.3 mm gap / 0.4 mm spokes | islands removed |

Most low-cost 4-layer services list 0.1–0.127 mm track/space and 0.2–0.3 mm minimum drill. The 0.25 mm thermal vias of U101 must be checked against the chosen fabricator's current capability page before ordering (or the footprint's thermal vias enlarged to 0.3 mm).

## Routing method (approved 2026-12-11)

1. `build_pcb.py --no-route` places all 139 parts from the netlist and saves `01_KiCad_Project/CubeSat_OBC_unrouted.kicad_pcb`. This unrouted copy is kept as the preserved original.
2. `build_pcb.py --freeroute`:
   - pre-routes the critical nets with the project's own grid router (`route_pcb.py`), short and on F.Cu where possible, and **locks** them: HSE crystal (OSC_IN/OSC_OUT), MCU LSE crystal (LSE_IN/LSE_OUT), RTC crystal (RTC_X1/X2), USB_DP/USB_DM and VDDA. The pre-routed board is saved as `05_Documentation/Freerouting/CubeSat_OBC_prerouted.kicad_pcb`;
   - exports Specctra DSN (In1 = GND plane, In2 = +3V3_MAIN plane), runs **Freerouting v2.6.0 Windows x64 CLI** (`<workspace>/_Tools\Freerouting\freerouting-cli.exe`, SHA-256 `2a93b152…fec263`, matches the release checksum file) and imports the SES result;
   - log: `05_Documentation/Freerouting/freerouting.log` (309 nets, 0 unrouted, 0 violations, optimisation pass completed, 929 s).
3. Post-processing (`finish()` in `build_pcb.py`): manual-review fixes (below), widening of power tracks the router had necked down, silkscreen reference placement, zone fill, and a text fix for KiCad's save of the USB4105 NPTH pads (`F&B.Cu`).
4. KiCad DRC with schematic parity and all severities: **0 violations, 0 unconnected items, 0 parity issues, no exclusions** (`ERC_DRC/DRC_report.rpt`).

Freerouting finishing and a clean DRC show the board is connected and meets the rules above. They do not show that it is electrically good or ready to manufacture; see the review below.

## Manual review of critical connections (2026-12-11)

Measured on the final board with pcbnew (track length on copper, via count).

| Net group | Result | Assessment |
|---|---|---|
| HSE 16 MHz, Y301 – U201 pins 5/6 | OSC_IN 12.0 mm, OSC_OUT 11.3 mm, 0 vias | First Freerouting pass gave 17.7/24.5 mm with 2 vias each, so the crystals were moved next to the MCU and pre-routed. Still longer than ideal (AN2867 recommends as short as possible); a hand layout could reach < 6 mm by rotating U201 or putting Y301 under the pins. GND plane is directly under L1. |
| LSE 32.768 kHz, Y302 – U201 pins 3/4 | 7.2 mm / 9.9 mm, 0 vias | Acceptable. |
| RTC crystal, Y501 – U501 | 8.1 mm / 8.2 mm, 0 vias | Acceptable. |
| USB_DP / USB_DM, J603 – U601 – U201 | 49.2 mm / 52.0 mm, 2 vias each | Not length-matched (2.8 mm skew ≈ 17 ps, irrelevant at 12 Mbit/s FS). No impedance control claimed. |
| VDDA (FB201 – C207/C208 – U201) | 12.2 mm, 0 vias | Acceptable. |
| FRAM SPI2 (SCK/MOSI/MISO) | 35.5 / 15.9 / 19.2 mm, 2 vias each | Fine for the planned ≤ 20 MHz clock. |
| microSD SPI1 (SCK/MOSI/MISO) | 67.9 / 52.8 / 48.5 mm, 2–5 vias | Long. Start the card at 400 kHz and the firmware limits SPI1 to 10 MHz (`SPI_HZ_SD`) until signal integrity has been measured; series 22–33 Ω on SD_SCK at the MCU would be a sensible change in a later revision. |
| CAN_H / CAN_L | 121 / 128.5 mm | They run to J601/J602 and also to the stack connector J901 pins 9/10 by design; the J901 branch is a stub. At 500 kbit/s it is harmless; keep J901 off the bus if the stack already carries CAN elsewhere. |
| Buck converter (U101, L101, C103–C107) | SW_NODE was routed by Freerouting as 2 mm at 0.15 mm along U101's pin row; **replaced** by a direct run (1 mm at 0.2 mm out of pin 7, then 0.4 mm to L101), locked. Output caps C105/C106 reach L101 and U101 VOS through the +3V3 plane vias. | Works electrically but the output loop goes through vias and the plane. A hand layout should put C105/C106 next to L101 pin 2 on L1. TI's layout guidance in the TPS6216x datasheet should be followed in the next revision. |
| +5V_IN | 106.6 mm at 0.4 mm | Long diagonal run to JP901/J901. 0.4 mm on 1 oz carries the ≤ 0.5 A fused input with a small temperature rise, but it could be shortened. |
| Power tracks | VIN_CONN, VIN_FUSED, +5V_IN, USB_VBUS, +5V_EXP all 0.4 mm; VIN_BUCK 0.4 mm with a 0.25 mm neck at U101 pin 2 (pad is 0.25 mm wide) | Acceptable. |
| Decoupling | 100 nF caps placed beside each VDD pin, connected through plane vias | Acceptable. |

Conclusion: connected, rule-clean and reviewed, but this is an automated first layout. The buck output loop, the HSE crystal length and the microSD SPI length should be improved in a hand-reviewed revision before any fabrication.
