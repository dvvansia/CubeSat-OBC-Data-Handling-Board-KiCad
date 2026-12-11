# Component selection

The main parts were fixed by the project brief (STM32L476RGT6, CY15B104Q, MCP7940N, TCAN332, Molex microSD). This file records why the remaining choices were made. Numbers come from the datasheets listed in `Datasheet_References.md` and the calculations in `03_Engineering_Calculations/Engineering_Calculations.md`.

| Function | Chosen | Alternative(s) considered | Reason |
|---|---|---|---|
| 3.3 V regulator | TI TPS62162 fixed 3.3 V buck, 1 A, WSON-8 | Linear LDO (e.g. AP2112K, 600 mA) | At the 410 mA design load an LDO draws 0.41 A from 5 V, above the PDU's 400 mA payload limit, and dissipates about 0.7 W. The buck draws 0.31 A and dissipates about 0.2 W (calculations §1.2) |
| Buck inductor | Bourns SRN4018-2R2M, 2.2 µH, Isat 3.0 A | — | Value inside the TPS6216x recommended range; Isat well above the 1 A switch limit |
| Input protection | MF-MSMF050-2 PTC, SMAJ5.0A TVS, DMP3099L P-FET reverse protection | Schottky diode for reverse protection | The P-FET drops ~22 mV instead of ~0.3–0.4 V for a Schottky, keeping more headroom at 4.75 V input. PTC derating above 60 °C is a known risk (calculations §1.3) |
| HSE crystal | 16 MHz ABM8, CL 10 pF | 8 MHz, CL 18 pF | The 8 MHz part gave gm_crit 1.78 mA/V, above the STM32L4 HSE limit of 1.5 mA/V; the 16 MHz part gives 0.48 mA/V (calculations §7) |
| LSE / RTC crystal | 32.768 kHz ABS07, CL 7 pF | 12.5 pF crystals | Low CL keeps gm_crit inside the LSEDRV medium-high limit and suits the MCP7940N's 6–9 pF range |
| RTC backup | 0.1 F 5.5 V supercap (KEMET FT0H104ZF) via BAT54 + resistor | CR1220 coin cell; no backup | Option A from the RTC decision: no lithium cell on the board. Hold time guaranteed only ≈ 15 min worst case (0.15 mA documented leakage, C −20 %); hours are plausible but must be measured. 24 h not claimed. **Approved 2026-12-11** |
| CAN ESD | TI ESD2CAN24 | Generic TVS pair | 24 V stand-off matches the TCAN332 ±14 V bus-fault range without clamping normal signals |
| USB ESD | ST USBLC6-2SC6 | TPD2E2U06 | Common, low capacitance (3.5 pF), both data lines and VBUS in one SOT-23-6 |
| SPI/I²C ESD at connectors | TI TPD4E05U06 (0.5 pF) | — | Low capacitance, so it does not limit 20 MHz SPI |
| Connectors to other boards | JST GH (1.25 mm, locking) | Molex PicoBlade | Same family as Projects 04 and 05, so the cables match |
| Debug | 10-pin 1.27 mm Cortex SWD (Samtec FTSH) | 20-pin JTAG | Small; standard ST-LINK V3 cable |
