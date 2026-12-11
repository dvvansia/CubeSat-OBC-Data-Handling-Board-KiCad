# Design decisions: Project 06, CubeSat OBC

Each entry gives the decision, who made it, and where it is implemented. "Approved" means approved by Dhruv in the
project thread.

| # | Date | Decision | Status | Implemented in |
|---|---|---|---|---|
| D1 | 2026-12-11 | 3.3 V regulator: TPS62162 buck, not an LDO (an LDO would exceed the PDU's 400 mA limit) | engineering choice, documented | calculations §1.2, sheet 01 |
| D2 | 2026-12-11 | HSE 16 MHz ABM8 (CL 10 pF) instead of 8 MHz (gm_crit too high) | engineering choice | calculations §7 |
| D3 | 2026-12-11 | RTC backup option A: 0.1 F supercap from +3V3_MAIN through BAT54 + 1 k, no battery | approved | sheet 05, calculations §8 |
| D4 | 2026-12-11 | Autorouting with the Freerouting v2.6.0 Windows x64 CLI from the official GitHub release, SHA-256 verified; unrouted board preserved; DRC after import; manual review of critical nets | approved, done | `PCB_Stackup_and_Rules.md` |
| D5 | 2026-12-11 | microSD SPI held at 10 MHz until signal integrity is measured (50–70 mm traces) | engineering choice | `04_Firmware/inc/obc.h`, calculations §4 |
| D6 | 2026-12-11 | **Firmware toolchain: STM32CubeIDE from the official ST website, using its bundled GNU Arm compiler.** No separate arm-none-eabi-gcc unless a later need justifies it. STM32CubeIDE is used for the Project 06 STM32L476 OBC firmware. Radio-specific firmware (future Project 07) is kept separate from the OBC firmware. | approved; done: STM32CubeIDE 2.3.0 installed, firmware builds 0 errors / 0 warnings (D12) | `04_Firmware/` |
| D7 | 2026-12-11 | **RTC backup requirement: ≥ 15 min required, 24 h preferred target.** Keep the 0.1 F supercap if leakage and voltage calculations support the target. No separate RTC on Project 07. No primary coin cell and no charging path for one. | approved. Result: 0.1 F meets 15 min (worst case 15 min with documented leakage) but **cannot** meet 24 h worst case with any 0.1 F part. Abracon ADCH-S05R5SA105R 1 F (≈ 42 h worst case) was proposed; **Dhruv decided 15 min is acceptable, so the 0.1 F part stays** (D10) | calculations §8.1 |
| D8 | 2026-12-11 | **Mechanical: match the actual avionics stack and existing board conventions; no universal CubeSat pattern assumed; provisional holes until the stack envelope is confirmed; document all assumptions.** | approved. Finding: no earlier project has a PCB outline or holes; the outline and holes stay provisional | `05_Documentation/Mechanical_Assumptions.md` |
| D9 | 2026-12-11 | **GitHub: public repository under dvvansia; hardware CERN-OHL-P-2.0, firmware MIT, documentation CC BY 4.0; licence files and notices; remove secrets and non-redistributable files; do not publish until the schematic, PCB, BOM and documentation have been reviewed.** | approved; release folder prepared, licences added; publishing approved by Dhruv (D11) | `07_GitHub_Release/`, `05_Documentation/licenses/` |
| D10 | 2026-12-11 | **RTC backup: 15 min accepted; keep the 0.1 F KEMET FT0H104ZF; no 1 F change.** | approved | calculations §8.1 |
| D11 | 2026-12-11 | **Push the release to a public GitHub repository under dvvansia now** (Dhruv's instruction after the release folder was prepared) | approved | `07_GitHub_Release/` |
| D12 | 2026-12-11 | Firmware project set-up: STM32CubeIDE managed-build project (`CubeSat_OBC_FW`) in `04_Firmware`, with the ST HAL, CMSIS device and CMSIS core sources copied unmodified from ST's and Arm's official GitHub repositories into `Drivers/` (licences kept, versions in `Drivers/VERSIONS.md`). Port layer hand-written on the HAL instead of CubeMX-generated init, so the existing driver/port split stays; CubeMX is used only to cross-check the clock tree and I²C timing at bring-up | engineering choice, under D6 | `04_Firmware/` |

## Notes

- D7: the 72-hour leakage figures of the ADCH series apply only after 72 h on charge and at 25 °C; the series is rated
  −25…+70 °C (narrower than the KEMET FT's −40…+85 °C). A 1 F part also needs a new footprint (20 mm pitch).
- D9: build scripts are treated as software (MIT). Datasheet PDFs and datasheet text extracts are not in the release.
