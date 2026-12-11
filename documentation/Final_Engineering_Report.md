# Final engineering report: Project 06, CubeSat OBC and Data Handling Board

Date: 2026-12-11. KiCad 9.0.7, Freerouting 2.6.0 CLI. Educational design: not space qualified, not radiation tolerant, not flight ready.

## 1. Project directory

`<workspace>/CubeSat_OBC_Data_Handling_Board\`

| Folder | Contents |
|---|---|
| 00_Project | this report |
| 01_KiCad_Project | `CubeSat_OBC.kicad_pro`, root schematic, `Schematic/` (9 sub-sheets), routed `CubeSat_OBC.kicad_pcb`, preserved unrouted copy `CubeSat_OBC_unrouted.kicad_pcb`, project libraries (`${KIPRJMOD}` paths), `Manufacturing/` |
| 02_Datasheets | 29 PDFs (local only, not in the release) |
| 03_Engineering_Calculations | calculations, MCU pin allocation |
| 04_Firmware | STM32CubeIDE project: C firmware, STM32L4 port layer, ST HAL, host tests |
| 05_Documentation | interfaces, stack-up and routing review, test plan, limitations, component selection, datasheet references, index, ERC/DRC reports, Freerouting log, build scripts |
| 06_Exports | schematic PDF, PCB PDFs, STEP, BOM CSV, netlist, renders, images |
| 07_GitHub_Release | GitHub-ready folder (not published) |

## 2. Components selected

STM32L476RGT6 (LQFP-64); TPS62162 1 A buck; CY15B104Q-LHXI F-RAM (TDFN-8, custom symbol and footprint);
Molex 104031-0811 microSD; MCP7940N-I/SN RTC with ABS07 32.768 kHz crystal and KEMET FT0H104ZF 0.1 F supercap via
BAT54; TCAN332DR; GCT USB4105 USB-C with USBLC6-2SC6; ABM8 16 MHz HSE; JST XH / GH connectors; Samtec FTSH SWD.
BOM: 55 lines, 110 parts fitted, 2 DNP (R801/R802). Reasons and alternatives: `05_Documentation/Component_Selection.md`.

## 3. Datasheets downloaded

29 files in `02_Datasheets/`. Two gaps: `Wurth_693072010801.pdf` is an "Access Denied" page (part not used), and the
Murata BLM18 datasheet was not saved (values from Murata's product page). Details: `Datasheet_References.md`.

## 4. MCU pin allocation

All 64 pins allocated and checked against DS10198 pin and alternate-function tables, no peripheral conflicts.
Netlist check: 340 pin-to-net pairs, all OK.

## 5. Schematic

Root + 9 hierarchical sheets, 139 symbols. ERC: **0 errors, 0 warnings**, all severities, no exclusions.

## 6. PCB

4 layers (L1 signal, L2 GND plane, L3 +3V3 plane, L4 signal), 90.17 × 95.89 mm, four M3 holes.
Fully routed: 1017 tracks, 259 vias. Critical nets pre-routed short and locked, rest by Freerouting, then reviewed by hand
and corrected (SW node rerouted, power tracks widened). Review: `05_Documentation/PCB_Stackup_and_Rules.md`.

## 7. ERC

0 errors, 0 warnings (`05_Documentation/ERC_DRC/ERC_report.rpt`).

## 8. DRC

0 violations, 0 unconnected items, 0 schematic-parity issues, all severities, no exclusions
(`05_Documentation/ERC_DRC/DRC_report.rpt`). The copy in `07_GitHub_Release/hardware` gives the same ERC and DRC result,
which shows the project libraries resolve from the project folder.

## 9. Power budget

315 mA worst case on +3V3_MAIN, 410 mA design value (+30 %). TPS62162 draws 0.31 A from 5 V (under the PDU's 400 mA),
dissipates 0.20 W, +12 °C junction rise. Typical load estimated 60–80 mA.
RTC backup: about 15 min guaranteed worst case; 24 h not claimed.

## 10. Firmware

Modules for GPIO, SPI, I²C, F-RAM, microSD, RTC, CAN, USB, UART, a bring-up `main.c` and host tests on a mock.
Target port layer `port_stm32l4.c` on the ST HAL (80 MHz clock tree, USB 48 MHz, all buses, ADC, SysTick).
**Compiles:** Debug and Release build in STM32CubeIDE 2.3.0 (bundled GCC 14.3.1) with 0 errors and 0 warnings; Release uses 22.5 KB flash and 6.6 KB RAM (2026-12-11).
**Never run on hardware.** Host unit tests still not built (no host C compiler with runtime headers). I²C timing value
and clock tree still to be compared with STM32CubeMX and measured (firmware README).

## 11. Exported files

Schematic PDF; PCB PDF (combined and per layer); Gerbers (11 layers + job file) and Excellon drill (PTH, NPTH, maps)
in `01_KiCad_Project/Manufacturing/` plus a zip; pick-and-place CSV; STEP; BOM CSV; netlist; 3D renders (top, bottom, iso);
schematic and PCB images.

## 12. Known limitations

See `05_Documentation/Design_Limitations.md`. Main ones: automated first layout (buck output loop through planes,
HSE traces 11–12 mm, microSD SPI 50–70 mm so firmware held at 10 MHz); RTC backup ~15 min; PTC derating above 60 °C;
mounting holes not matched to a CubeSat structure; 0.25 mm thermal vias in the U101 footprint; four parts without 3D models;
no radiation mitigation, redundancy, external watchdog or latch-up protection.

## 13. Remaining tasks

Hand-improve the buck loop, HSE crystal and SD bus layout; choose a fabricator and stack-up; match the mechanics to a
CubeSat structure; add the USB device stack; build and test a prototype against `Test_Plan.md`.

---

## Completed and verified (in software)

- Project structure, portable project libraries (release copy re-checked).
- MCU pin allocation against the datasheet; 340 netlist pin checks OK; 139 symbol-to-footprint pad checks OK.
- ERC 0/0; DRC 0/0/0 with schematic parity, no exclusions.
- Freerouting 2.6.0 Windows CLI downloaded from the official release, SHA-256 matches the release checksum file.
- Critical-net review with measured lengths and via counts.
- All exports generated and opened/rendered for a visual check (renders, PCB and schematic images).

## Created but not physically tested

- The whole hardware design (no board made).
- The firmware on hardware (it compiles, but nothing has been flashed or run).
- All calculations (datasheet-based; assumptions marked).
- The test plan: 46 hardware tests, all "Not run".

## Not completed

- Hand-optimised layout of the buck converter, HSE crystal and microSD bus.
- Firmware build: done 2026-12-11, 0 errors / 0 warnings. Host unit-test run: not done.
- Fabricator stack-up and any controlled-impedance geometry.
- 3D models for F101, D401, J401, J802.

## Requires your approval

1. A host C toolchain (Windows SDK or host GCC) to run the host unit tests. STM32CubeIDE is installed and builds the target firmware.
2. A larger supercap or a coin cell if more than ~15 minutes of guaranteed RTC backup is needed.
3. The CubeSat structure to match the outline and mounting holes to.
4. Publishing `07_GitHub_Release` to GitHub (and choosing a licence).
5. Ordering PCBs or parts (nothing has been ordered).
