# Licensing

This repository holds three kinds of material under three licences.

| Folder | Content | Licence | SPDX | Text |
|---|---|---|---|---|
| `hardware/` | KiCad schematic, PCB, project libraries, Gerbers, drill, STEP, netlist | CERN Open Hardware Licence v2 – Permissive | `CERN-OHL-P-2.0` | [hardware/LICENSE](hardware/LICENSE) |
| `firmware/` | C source, headers, tests | MIT | `MIT` | [firmware/LICENSE](firmware/LICENSE) |
| `documentation/`, `images/`, `README.md`, `BOM.csv`, `datasheets/README.md` | text, calculations, reports, PDFs and images generated from this design | Creative Commons Attribution 4.0 International | `CC-BY-4.0` | [documentation/LICENSE](documentation/LICENSE) |

Build scripts in `documentation/scripts/` are software and are under the MIT licence ([firmware/LICENSE](firmware/LICENSE)).

Copyright (c) 2026 Dhruv (github.com/dvvansia).

## Third-party material

- **Manufacturer datasheets are not included.** `datasheets/README.md` only links to the manufacturers' pages.
- **KiCad standard libraries.** Many symbols, footprints and 3D models come from the KiCad 9 libraries, which are
  licensed CC-BY-SA 4.0 with an exception that lets them be used in designs and their outputs (Gerbers, STEP,
  renders) under any licence. The two project footprints and the project symbols in `hardware/Libraries/` were drawn
  for this project from the manufacturers' package drawings.
- Part names, trademarks and logos belong to their owners; their mention does not imply endorsement.

## Disclaimer

Educational design. Not space qualified, not radiation tolerant, not flight ready, and not built or tested.
