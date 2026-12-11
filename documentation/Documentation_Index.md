# Documentation index

Where each item of the brief's documentation list (section 18) is. Paths are relative to the project folder
`<workspace>/CubeSat_OBC_Data_Handling_Board\`; in the GitHub release folder the same files are under
`documentation/`, `images/` and the repository root.

| # | Item | File |
|---|---|---|
| 1 | System architecture diagram | `05_Documentation/System_Architecture.svg` (also on the ROOT schematic sheet) |
| 2 | Component comparison table | `05_Documentation/Component_Selection.md` |
| 3 | Complete BOM | `06_Exports/CubeSat_OBC_BOM.csv` |
| 4 | Datasheet reference document | `05_Documentation/Datasheet_References.md` (PDFs in `02_Datasheets/`, local only) |
| 5 | MCU pin allocation table | `03_Engineering_Calculations/MCU_Pin_Allocation.md` |
| 6 | Power budget calculation | `03_Engineering_Calculations/Engineering_Calculations.md` §1 |
| 7 | Communication interface explanation | `05_Documentation/Interfaces_and_Communication.md` §1, §6, §7 |
| 8 | SPI communication explanation | `Interfaces_and_Communication.md` §2, calculations §4 |
| 9 | I²C communication explanation | `Interfaces_and_Communication.md` §3, calculations §3 |
| 10 | CAN communication explanation | `Interfaces_and_Communication.md` §4, calculations §5 |
| 11 | USB interface explanation | `Interfaces_and_Communication.md` §5, calculations §6 |
| 12 | PCB stack-up document | `05_Documentation/PCB_Stackup_and_Rules.md` (with routing method and critical-net review) |
| 13 | Thermal analysis | calculations §9 (and §1.2 regulator dissipation) |
| 14 | Test plan | `05_Documentation/Test_Plan.md` |
| 15 | Schematic PDF | `06_Exports/CubeSat_OBC_Schematic.pdf` |
| 16 | PCB layout PDF | `06_Exports/CubeSat_OBC_PCB.pdf` (L1, L2, L3, L4, assembly; also one PDF per layer) |
| 17 | ERC report | `05_Documentation/ERC_DRC/ERC_report.rpt` |
| 18 | DRC report | `05_Documentation/ERC_DRC/DRC_report.rpt` (+ `.json`) |
| 19 | 3D PCB render | `06_Exports/Renders/CubeSat_OBC_3D_iso.png`, `_top.png`, `_bottom.png` |
| 20 | Design limitations | `05_Documentation/Design_Limitations.md` (mechanical assumptions: `Mechanical_Assumptions.md`) |

Connection to the PDU and sensor boards: `Interfaces_and_Communication.md` §7.
RTC backup decision and hold-time calculation: calculations §8.

Manufacturing outputs: `01_KiCad_Project/Manufacturing/` (Gerbers, Excellon drill + maps, pick-and-place CSV,
`CubeSat_OBC_Gerbers_Drill.zip`). STEP: `06_Exports/CubeSat_OBC.step`.

Regenerate everything (Git Bash, KiCad 9): `05_Documentation/scripts/build_sch.sh` (schematic, ERC, net checks),
`build_pcb.py ../.. --no-route` then `--freeroute` (placement and routing), `export_all.sh` (all exports),
`python make_release.py` (GitHub folder).
