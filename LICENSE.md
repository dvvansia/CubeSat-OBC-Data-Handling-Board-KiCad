# Licensing

This repository holds three kinds of material under three licences.

| Folder | Content | Licence | SPDX | Text |
|---|---|---|---|---|
| `hardware/` | KiCad schematic, PCB, project libraries, Gerbers, drill, STEP, netlist | CERN Open Hardware Licence v2 – Permissive | `CERN-OHL-P-2.0` | [hardware/LICENSE](hardware/LICENSE) |
| `firmware/` (except `firmware/Drivers/`) | C source, headers, tests, linker script, STM32CubeIDE project files | MIT | `MIT` | [firmware/LICENSE](firmware/LICENSE) |
| `documentation/`, `images/`, `README.md`, `BOM.csv`, `datasheets/README.md` | text, calculations, reports, PDFs and images generated from this design | Creative Commons Attribution 4.0 International | `CC-BY-4.0` | [documentation/LICENSE](documentation/LICENSE) |

Build scripts in `documentation/scripts/` are software and are under the MIT licence ([firmware/LICENSE](firmware/LICENSE)).

Copyright (c) 2026 Dhruv (github.com/dvvansia).

## Third-party material

- **ST and Arm driver sources in `firmware/Drivers/`** are unmodified third-party code under their own licences, not
  under MIT: STM32L4 HAL (BSD-3-Clause, STMicroelectronics, `Drivers/STM32L4xx_HAL_Driver/LICENSE.md`), CMSIS device
  files for STM32L4 (Apache-2.0, `Drivers/CMSIS/Device/ST/STM32L4xx/LICENSE.md`) and CMSIS core headers (Apache-2.0, Arm,
  `Drivers/CMSIS/LICENSE.txt`). Versions are listed in `Drivers/VERSIONS.md`. `firmware/target/Inc/stm32l4xx_hal_conf.h`
  is ST's template (BSD-3-Clause) with the modules and HSE value changed.
- **Manufacturer datasheets are not included.** `datasheets/README.md` only links to the manufacturers' pages.
- **KiCad standard libraries.** Many symbols, footprints and 3D models come from the KiCad 9 libraries, which are
  licensed CC-BY-SA 4.0 with an exception that lets them be used in designs and their outputs (Gerbers, STEP,
  renders) under any licence. The two project footprints and the project symbols in `hardware/Libraries/` were drawn
  for this project from the manufacturers' package drawings.
- Part names, trademarks and logos belong to their owners; their mention does not imply endorsement.

## Disclaimer

Educational design. Not space qualified, not radiation tolerant, not flight ready, and not built or tested.
