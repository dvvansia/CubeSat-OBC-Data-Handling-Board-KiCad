# Design limitations

This is an educational portfolio design. It is **not space qualified, not radiation tolerant and not flight ready**,
and no board has been manufactured or tested. Everything below is known at the end of v1.0 (2026-12-11).

## Verification status

- ERC (0 errors, 0 warnings) and DRC (0 violations, 0 unconnected, 0 schematic-parity issues, no exclusions) only show
  that the design is consistent with itself and with the rules set in KiCad. They do not prove the circuit works.
- The firmware **compiles** (STM32CubeIDE 2.3.0, 0 errors / 0 warnings) but has **never run on hardware**. The host unit tests are not built (no host C runtime headers). The I²C TIMINGR value was worked by hand and the USB device stack is not added.
  Installing a toolchain needs approval. It has never run on hardware.
- All 46 hardware tests in `Test_Plan.md` are "Not run" (only the software design checks D-01 to D-03 have results).
- Datasheet values marked **assumption** or **estimate** in the calculations (microSD write current, stray capacitance,
  supercap leakage below the datasheet figure, bus capacitance) must be measured.

## Electrical

1. **RTC backup time.** Requirement ≥ 15 min, preferred target 24 h (decision 2026-12-11). The fitted 0.1 F KEMET FT meets 15 min worst case with its documented leakage. No 0.1 F part can reach 24 h worst case; a 1 F part (Abracon ADCH-S05R5SA105R, about 42 h worst case) was evaluated, but 15 min was accepted for this revision (calculations §8.1).
2. **PTC derating.** F101 (0.5 A hold at 23 °C) holds only 0.37 A at 60 °C and 0.29 A at 85 °C. At high board
   temperature and full worst-case load it could trip. Typical loads are far below this.
3. **PDU budget.** The worst-case OBC input (0.33 A) is under the PDU's 400 mA payload limit but leaves only ~70 mA for
   other loads on that PDU output.
4. **microSD current** is an assumption (100 mA, SD power-class limit). Real cards differ and some draw short peaks
   above that.
5. **I²C pull-ups** on the sensor bus depend on which sensor boards are connected. With no sensor board, R801/R802 must
   be fitted.
6. **CAN stub to J901:** the CAN bus also runs to the expansion header, a stub. Harmless at 500 kbit/s; do not use 1 Mbit/s
   with a long stub on a stacked board.
7. **No hardware watchdog IC or latch-up protection.** The STM32 has internal watchdogs (IWDG/WWDG), but there is no
   external supervisor, no current-limited latch-up recovery switch and no EDAC on memories. These are standard for
   flight OBCs and are not in this design.
8. **No redundancy:** single MCU, single CAN transceiver, single regulator.

## PCB

1. **Automated layout.** Placement was scripted and routing used Freerouting with locked hand-picked critical nets.
   It is a working first layout, not an optimised hand layout. See the review in `PCB_Stackup_and_Rules.md`.
2. **Buck converter output loop:** C105/C106 connect to L101 through the +3V3 plane and vias, not by a short L1 loop as
   TI's layout guidance recommends. Expect more switching noise than an ideal layout; fix in the next revision.
3. **HSE crystal traces** are 11–12 mm. They meet the rules but are longer than AN2867 recommends.
4. **microSD SPI traces** are 50–70 mm with several vias; the firmware is held at 10 MHz until measured.
5. **No controlled impedance.** The stack-up and dielectric thicknesses depend on a fabricator not yet chosen.
   USB is full speed only, where this does not matter at 5 cm.
6. **U101 thermal vias are 0.25 mm** (KiCad library footprint). Check that the fabricator can drill them, or enlarge them.
7. **Outline and mounting holes are provisional** (PC/104-size outline, symmetric 4 mm corner holes). No earlier project has a PCB, so there is no existing pattern to match, and the avionics stack envelope is not yet confirmed. See `Mechanical_Assumptions.md`.
   CubeSat structure (e.g. a PC/104-style stack); this must be done before any order.
8. **3D models:** four parts have no 3D model in the KiCad library (F101, D401, J401, J802), so they are missing from the
   STEP and the renders. This does not affect the Gerbers.
9. **One silkscreen reference (C206)** did not fit next to its part and is only on the fabrication (F.Fab) layer.

## Space environment (not addressed)

Radiation (total dose, single-event effects), outgassing of materials (connectors, supercap electrolyte, solder mask),
thermal-vacuum cycling, vibration and shock, conformal coating and part screening are all out of scope. The KEMET FT
supercap is an electrolyte part rated −40…+85 °C and would need assessment for vacuum use.
