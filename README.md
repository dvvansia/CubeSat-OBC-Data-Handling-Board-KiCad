# CubeSat On-Board Computer (OBC) and Data Handling Board

An educational 4-layer KiCad 9 design of an on-board computer for a small Earth-observation CubeSat, built around an
STM32L476RGT6. It is part of a spacecraft-electronics portfolio, together with a power distribution unit (PDU),
a magnetometer interface board and an environmental/inertial multi-sensor board.

> **Status: design only.** ERC and DRC are clean and the firmware compiles, but no board has been manufactured or
> tested and the firmware has never run on hardware. This board is **not space qualified, not radiation tolerant and not flight ready.**

![3D render](images/CubeSat_OBC_3D_iso.png)

## Design objectives

- Take a regulated 5 V input from the PDU and make a local 3.3 V rail within the PDU's 400 mA limit.
- Run the spacecraft software on an STM32L476RG (Cortex-M4F, 80 MHz, 1 MB Flash, 128 KB SRAM).
- Store state and event logs in SPI F-RAM, and telemetry on a removable microSD card.
- Keep time in an external RTC with a backup supply, in addition to the MCU's internal RTC.
- Talk to other subsystems over classical CAN, to the ground over USB and UART, and to the sensor boards over I²C and SPI.
- Be programmable and debuggable over SWD, with test points on every rail and bus.

## System architecture

![System architecture](images/System_Architecture.svg)

| Block | Part | Notes |
|---|---|---|
| Power input | JST XH input, 0.5 A PTC, SMAJ5.0A TVS, P-FET reverse protection, ferrite | 4.75–5.25 V from PDU J3 |
| 3.3 V regulator | TI TPS62162 1 A buck | 88 % efficient at the design load; an LDO would exceed the PDU limit |
| MCU | ST STM32L476RGT6, LQFP-64 | 16 MHz HSE crystal, 32.768 kHz LSE crystal |
| F-RAM | Infineon CY15B104Q-LHXI, 4 Mbit, TDFN-8 | SPI2, 20 MHz; custom symbol and footprint from the package drawing |
| microSD | Molex 104031-0811 | SPI1, card detect, ESD protection |
| RTC | Microchip MCP7940N | I2C1, 32.768 kHz crystal, 0.1 F supercap backup through a BAT54 |
| CAN | TI TCAN332 | bxCAN 500 kbit/s, selectable 120 Ω termination, ESD2CAN24 |
| USB | USB-C (GCT USB4105), USBLC6-2 | full-speed device, VBUS sensed but never powers the board |
| Debug | ARM 10-pin SWD, two 3.3 V UART headers, BOOT0 jumper | |
| Sensor ports | JST GH 6-pin (magnetometer board), JST GH 15-pin (multi-sensor board) | pin order taken from those projects' netlists |
| Expansion | 2×10 header: CAN, I²C, UART, 3 GPIO, 3.3 V, optional 5 V | for a future telemetry/comms board |

The schematic is hierarchical: a root sheet and nine sub-sheets (power input, MCU core, clock/reset, memory,
RTC, communication, debug, sensor interfaces, expansion).

## Component selection

The main ICs were set by the brief. The other choices, and the alternatives considered, are in
[documentation/Component_Selection.md](documentation/Component_Selection.md). Datasheet links are in
[datasheets/README.md](datasheets/README.md) (the PDFs themselves are not redistributed here).

## Schematic

The full schematic is [documentation/CubeSat_OBC_Schematic.pdf](documentation/CubeSat_OBC_Schematic.pdf).

| Root sheet | MCU core |
|---|---|
| ![Root](images/schematic_00.png) | ![MCU](images/schematic_02.png) |

## PCB

- 90.17 × 95.89 mm, 4 layers: L1 components and signals, L2 solid GND, L3 +3V3 plane, L4 signals.
- 139 footprints, 1017 track segments, 259 vias, four M3 mounting holes.
- Routed with Freerouting v2.6.0 after the crystal, USB and VDDA nets were routed short and locked; then reviewed by
  hand (see [documentation/PCB_Stackup_and_Rules.md](documentation/PCB_Stackup_and_Rules.md)).
- No controlled impedance is claimed: the fabricator and stack-up have not been chosen.

| Top copper | Bottom render |
|---|---|
| ![L1](images/pcb_L1_top.png) | ![Bottom](images/CubeSat_OBC_3D_bottom.png) |

Layout PDF: [documentation/CubeSat_OBC_PCB.pdf](documentation/CubeSat_OBC_PCB.pdf).
Gerbers, drill files and the pick-and-place file are in `hardware/Manufacturing/`; the STEP model is `hardware/CubeSat_OBC.step`.

## Engineering calculations

[documentation/Engineering_Calculations.md](documentation/Engineering_Calculations.md) covers:

- Power budget: 315 mA worst case at 3.3 V, 410 mA with 30 % margin, 0.31 A drawn from 5 V.
- Regulator choice, dissipation (0.20 W, +12 °C junction rise) and input-path drops.
- I²C pull-ups and rise time, SPI clock limits, CAN bit timing, USB clock and VBUS sensing.
- Crystal gain margins (AN2867).
- RTC backup hold time: about 15 min guaranteed with the supercap's documented leakage. 24 h is **not** claimed.
- Thermal estimates.

The MCU pin allocation (all 64 pins checked against the datasheet) is in
[documentation/MCU_Pin_Allocation.md](documentation/MCU_Pin_Allocation.md).

## Validation results

| Check | Result | Report |
|---|---|---|
| KiCad ERC, all severities, no exclusions | 0 errors, 0 warnings | [ERC_report.rpt](documentation/ERC_DRC/ERC_report.rpt) |
| Netlist against the pin allocation table | 340 pin-to-net checks, all OK | [net_and_footprint_check.txt](documentation/ERC_DRC/net_and_footprint_check.txt) |
| KiCad DRC with schematic parity, all severities, no exclusions | 0 violations, 0 unconnected, 0 parity issues | [DRC_report.rpt](documentation/ERC_DRC/DRC_report.rpt) |
| Firmware build | STM32CubeIDE 2.3.0, Debug + Release: 0 errors, 0 warnings; 22.5 KB flash (Release). Not run on hardware | [firmware/README.md](firmware/README.md) |
| Hardware tests | none run: no board exists | [Test_Plan.md](documentation/Test_Plan.md) |

## Firmware

`firmware/` is a bare-metal C skeleton with one module per interface (GPIO, SPI, I²C, F-RAM, microSD, RTC, CAN,
USB, UART) behind a small port layer, plus host-side unit tests against a mock. `firmware/` is an STM32CubeIDE project:
the port layer for the STM32L476RG is written on the ST HAL (included under `firmware/Drivers/` with ST's and Arm's
licences). It builds with 0 errors and 0 warnings; it has not been run on a board.

## Known limitations

See [documentation/Design_Limitations.md](documentation/Design_Limitations.md). In short:

- Automated first layout. The buck output loop, the HSE crystal traces (11–12 mm) and the microSD SPI traces should be
  improved by hand.
- RTC backup: about 15 minutes guaranteed worst case, which meets this revision's requirement.
- Outline and mounting holes are provisional until the avionics stack envelope is confirmed ([Mechanical_Assumptions.md](documentation/Mechanical_Assumptions.md)).
- No radiation mitigation, redundancy, external watchdog or latch-up protection.
- Nothing has been built or tested.

## Future improvements

- Hand-optimise the buck converter loop, crystal placement and SD bus, and re-run DRC.
- Choose a fabricator and stack-up, then set any controlled-impedance geometry from their data.
- Match the outline and mounting holes to the chosen CubeSat structure (e.g. PC/104 stack).
- Add the USB device stack and bring up a prototype against the test plan.
- Add an external watchdog, latch-up protected supply switches and memory EDAC for a more flight-like design.
- Decide whether a larger supercap or a coin cell is needed for longer RTC backup.

## Licence

| Part | Licence |
|---|---|
| Hardware (`hardware/`) | [CERN-OHL-P-2.0](hardware/LICENSE) |
| Firmware and build scripts | [MIT](firmware/LICENSE) |
| Documentation and images | [CC BY 4.0](documentation/LICENSE) |

ST HAL and CMSIS sources in `firmware/Drivers/` keep their own licences (BSD-3-Clause, Apache-2.0).
Details and third-party notes (KiCad libraries, ST/Arm drivers, datasheets): [LICENSE.md](LICENSE.md).

## Repository layout

```
hardware/        KiCad 9 project (open CubeSat_OBC.kicad_pro), project libraries, STEP, Manufacturing/
firmware/        STM32CubeIDE firmware project, ST HAL, host tests
documentation/   calculations, pin allocation, interfaces, stack-up, test plan, limitations, PDFs, ERC/DRC reports, build scripts
datasheets/      links to the manufacturer datasheets
images/          renders, schematic and PCB images, architecture diagram
BOM.csv          bill of materials (generated from the schematic)
```
