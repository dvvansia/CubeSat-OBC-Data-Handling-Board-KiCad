# Engineering Calculations – CubeSat OBC & Data Handling Board v1.0

Educational design. Not space qualified, not radiation tolerant, not flight ready.
Every number below comes from a datasheet in `02_Datasheets/` (page or table given) or is marked
**assumption** / **estimate**. Nothing here has been measured on hardware.

Arithmetic was done with a script so the numbers agree with each other; the schematic notes use the same values.

---

## 1. Power budget (+3V3_MAIN)

### 1.1 Load table

| Load | Value used | Source / reasoning |
|---|---|---|
| STM32L476RG core, Run 80 MHz, Range 1 | 12.1 mA | DS10198 Table 27, IDD_ALL(Run) max at 85 °C (typ 10.2 mA at 25 °C) |
| STM32 peripherals in use | 8.6 mA | DS10198 Table 51 (µA/MHz, Range 1): OTG_FS 39.6, TIM2 6.8, USART3 6.2, ADC 5.9, USART2 5.5, I2C2 5.1, I2C1 5.0, CAN1 4.6, LPUART1 2.7, SPI3 2.1, SPI1 2.0, SPI2 1.8, DMA1 1.4, GPIO A/B/C/D/H 19.4 → 108 µA/MHz × 80 MHz |
| STM32 HSE, PLLs, LSE, ADC analog | 4.1 mA | **allowance** (rounds MCU total to 25 mA) |
| CY15B104Q F-RAM | 3.0 mA | Infineon CY15B104Q DC table, IDD max at fSCK = 40 MHz (we run 20 MHz) |
| microSD card, write | 100 mA | **assumption**: SD default-speed power class limit; real cards vary, measure the chosen card |
| MCP7940N RTC | 0.4 mA | MCP7940N DC table D9, ICCWRITE max (400 kHz, 5.5 V) |
| TCAN332, CAN dominant | 60 mA | TCAN332 Electrical Characteristics, ICC dominant, RL = 50 Ω (55 mA at 60 Ω) |
| LEDs D102, D201, D202 | 3.3 mA | 3 × (3.3 V − 2.2 V) / 1 kΩ ≈ 1.1 mA each |
| Pull-ups, all lines low | 3.4 mA | 2 × 4.7 k (RTC I²C) 1.4 mA, 3 × 10 k (F-RAM) 1.0 mA, 10 k RTC_INT + 10 k CARD_DETECT 0.66 mA, 5 × 47 k (SD) 0.35 mA |
| Magnetometer board (Project 04) | 10 mA | Project 04 design report, board budget 10 mA |
| Multi-sensor board (Project 05) | 10.2 mA | Project 05 design report, worst case 10.2 mA |
| Expansion header J901 pins 1/2 | 100 mA | **allowance** for a future telemetry board (documented limit) |
| **Sum** | **315 mA** | every load at its worst case at the same time |
| **Design value (+30 % margin)** | **410 mA** | |
| CAN bus-fault case (no margin) | 435 mA | ICC = 180 mA with CANH = −12 V replaces the 60 mA dominant figure |

The worst case is unrealistic as a steady state (SD write + CAN dominant + full expansion load all at once).
Typical running load without the expansion board and with the SD card idle is roughly 60–80 mA (**estimate**).

### 1.2 Regulator choice: TPS62162 buck vs LDO

Input: PDU J3 PAYLOAD_5V, 4.75–5.25 V, **400 mA limit** (Project 03 PDU design).

| | TPS62162 buck (chosen) | Linear LDO |
|---|---|---|
| Efficiency | 88 % used (Fig. 12, VIN 5 V, VOUT 3.3 V reads ~90–92 % at 0.3–0.4 A, ~86 % at 1 A) | 66 % (3.3 / 5) |
| Input current at 410 mA | 0.31 A | 0.41 A — **over the PDU limit** |
| Input current at 435 mA (CAN fault) | 0.33 A | 0.44 A — over the limit |
| Dissipation | 0.18–0.20 W | 0.70–0.74 W |
| Rated output | 1 A | — |

Buck dissipation 0.20 W × RθJA 61.8 °C/W (TPS6216x datasheet §7.4, DSG/WSON, JEDEC board) = **+12 °C** junction rise.

### 1.3 Input path

| Element | Value | Check |
|---|---|---|
| F101 MF-MSMF050-2 | Ihold 0.50 A, Itrip 1.00 A, 15 V, R1max 1.0 Ω (Bourns table) | 0.33 A × 1.0 Ω = 0.33 V worst drop |
| Q101 DMP3099L | RDS(on) 65 mΩ at −4.5 V, VGS ±20 V | 0.33 A → 22 mV; VGS = −5 V on; TVS clamp 9.2 V < 20 V |
| FB101 BLM18PG221SN1D | 0.1 Ω DCR, 1.4 A (Murata spec) | 33 mV |
| Minimum VIN at U101 | 4.75 − 0.33 − 0.02 − 0.03 = **4.37 V** | TPS62162 needs VIN ≥ VOUT + dropout; 3.3 V out is fine |

**PTC derating risk:** the Bourns derating table gives Ihold 0.37 A at 60 °C, 0.33 A at 70 °C, 0.29 A at 85 °C.
At ambient above ~60–70 °C the full worst-case load (0.31–0.33 A input) could trip F101. Typical loads are far below
this. Documented as a known limitation, not changed (a larger PTC would let more than the PDU's 400 mA through a fault).

### 1.4 Output capacitors and inductor

- L101 SRN4018-2R2M: 2.2 µH (TI recommended value for TPS62162), Isat 3.0 A, Irms 2.9 A, DCR 44 mΩ max (Bourns table).
  Peak current at 1 A load is well below 3 A.
- Cout 2 × 22 µF X7R 1206 (TI recommends 22 µF; doubled for DC-bias derating at 3.3 V).
- Cin 10 µF X7R + 100 nF next to VIN/PGND.

## 2. 5 V input monitor (VIN_SENSE → PC2/ADC123_IN3)

- Divider R105 15 k / R106 10 k: VIN_SENSE = 0.4 × +5V_IN. 5.00 V → 2.00 V, ADC full scale 3.3 V ↔ 8.25 V input.
- Divider current 5 V / 25 k = 0.2 mA. C110 100 nF gives a 6 kΩ × 100 nF = 0.6 ms filter (sample time is not critical).

## 3. I²C

Fast-mode (400 kHz) limits: VOL 0.4 V at 3 mA, rise time ≤ 300 ns (I²C specification).
Rp(min) = (3.3 − 0.4) / 3 mA = **967 Ω**. Rise time tr = 0.8473 × Rp × Cb.

| Bus | Pull-up | Cb allowed for tr ≤ 300 ns | Notes |
|---|---|---|---|
| I2C1 RTC (PB6/PB7) | 4.7 k on the OBC | 75 pF | On-board only (MCU + MCP7940N + traces ≈ 20–30 pF **estimate**) |
| I2C2 sensors (PB10/PB11) | 2.7 k (mag board) ∥ 2.2 k (multi-sensor board) = 1.21 k | 293 pF | 3.3 V / 1.21 k = 2.7 mA sink < 3 mA ✓. R801/R802 4.7 k fitted DNP: only fit them when no sensor board is connected |

MCP7940N is at 0x6F (RTCC); on the sensor bus: MMC5983MA 0x30, BME280 0x76, TMP117 0x48 — no conflicts.

## 4. SPI

| Bus | Device | Clock | Limit |
|---|---|---|---|
| SPI2 (PB13–15, CS PB12) | CY15B104Q F-RAM | 80 MHz / 4 = 20 MHz | F-RAM 40 MHz; STM32 master full duplex 24 MHz (DS10198 SPI characteristics, 2.7–3.6 V, Range 1) |
| SPI1 (PA5–7, CS PA4) | microSD | 400 kHz during card init, then 10 MHz (80 / 8) | SD default speed allows 25 MHz; held at 10 MHz because the routed SPI1 traces are 50–70 mm (see PCB_Stackup_and_Rules.md) |
| SPI3 (PC10–12) | BMI088 on the multi-sensor board (CS_ACC PB0, CS_GYRO PB1) | ≤ 10 MHz **recommended** over the GH cable | BMI088 limit 10 MHz |

F-RAM pull-ups: /CS 10 k (deselected during reset), /WP and /HOLD 10 k to keep normal operation unless the MCU drives them.
SD pull-ups 47 k on CMD and DAT0–3 per SD convention (unused DAT1/DAT2 must not float).

## 5. CAN

- bxCAN (CAN 2.0A/B), **not** CAN FD. 500 kbit/s default:
  APB1 80 MHz, prescaler 10 → 8 MHz time quantum clock, 16 TQ per bit (SYNC 1 + BS1 13 + BS2 2) → 500 kbit/s, sample point 87.5 %.
- TCAN332 loop delay max 180 ns (loaded bus). Rough maximum bus length: (0.875 × 2 µs / 2 − 180 ns − 50 ns) / 5 ns/m ≈ **129 m** — far beyond a CubeSat harness.
- Termination R601 120 Ω 1206, fitted into the bus only when the JP601 shunt is installed (one terminator at each physical end).
  Dominant differential ~2 V → 4 / 120 = 33 mW in R601 (1206 rated 0.25 W).
- D601 ESD2CAN24 on CAN_H/CAN_L. TCAN332 bus pins tolerate ±14 V (datasheet abs. max.).

## 6. USB full speed

- Device-only (UFP): CC1/CC2 5.1 k Rd to GND (USB Type-C specification).
- **No back-powering**: USB_VBUS goes only to U603, C603 and the R604/R605 divider. It never reaches +5V_IN or +3V3_MAIN.
- VBUS sense divider 22 k / 33 k: 5.00 V → 3.00 V, 5.25 V → 3.15 V, 5.5 V → 3.30 V at PA9; divider current 91 µA.
  PA9 is 5 V tolerant (FT) anyway; the divider keeps it inside VDD.
- 48 MHz USB clock: PLLSAI1 from HSE (M = 2 → 8 MHz, N = 12 → 96 MHz VCO, Q = 2 → 48 MHz). The L476 has no HSI48.
- D+/D−: on-chip 1.5 k pull-up on D+, no series resistors (AN4879). Route as a short, tightly coupled pair over unbroken GND.
  **The 90 Ω differential impedance needs the fabricator's stack-up data; no impedance value is claimed for this PCB.**

## 7. Crystals

Critical transconductance: gm_crit = 4 × ESR × (2πF)² × (C0 + CL)² (AN2867).

| Crystal | F | ESR max | C0 | CL | C load caps | gm_crit | STM32 limit | Result |
|---|---|---|---|---|---|---|---|---|
| Y301 ABM8-16.000MHZ-10 (HSE) | 16 MHz | 70 Ω | 3.0 pF | 10 pF | 2 × (10 − 2.5) = 15 pF | **0.48 mA/V** | Gmcritmax 1.5 mA/V (DS10198 HSE table) | ✓ |
| rejected: ABM8 8 MHz CL 18 pF | 8 MHz | 400 Ω | 3.0 pF | 18 pF | — | 1.78 mA/V | 1.5 mA/V | ✗ — reason for 16 MHz |
| Y302 ABS07-32.768KHZ-7 (LSE) | 32.768 kHz | 70 kΩ | 1.2 (typ) – 2.0 pF | 7 pF | 2 × (7 − 2.5) = 9 → 8.2 pF | 0.80 – 0.96 µA/V | LSEDRV medium-high 1.7 µA/V | ✓ with LSEDRV = 10 (fails medium-low 0.75) |
| Y501 ABS07 for MCP7940N | 32.768 kHz | 70 kΩ | 1.2 pF | 7 pF | 8.2 pF | — | MCP7940N optimised for CL 6–9 pF | ✓ |

Cstray 2.5 pF is an **assumption** (pins + short traces). Trim with OSCTRIM / LSE calibration in firmware.

## 8. RTC backup supply (option A: 0.1 F supercapacitor) — approved 2026-12-11

**Circuit:** +3V3_MAIN → R501 1 k → D501 BAT54 (Schottky) → RTC_VBAT → C504 0.1 F (+) / GND (−), C505 100 nF.

**Checks against the datasheets**

| Item | Value | Source | Result |
|---|---|---|---|
| MCP7940N VBAT range | 1.3 – 5.5 V | DS20005010G, DC table D13 | Charge voltage ≈ 3.0–3.1 V is inside the range |
| MCP7940N switchover VTRIP | 1.3 / 1.5 / 1.7 V min/typ/max | D12 | Switches to VBAT when VCC falls below VTRIP and below VBAT |
| MCP7940N IBATT (timekeeping on VBAT) | 0.85 µA max at 1.3 V; 0.925 µA typ / 1.2 µA max at 3.0 V; 9 µA max at 5.5 V | D14 (characterised, not tested) | 1.2 µA used as worst case |
| C504 KEMET FT0H104ZF | 0.1 F −20/+80 %, 5.5 V, ESR 16 Ω, −40…+85 °C, **current 30 min after charging 0.15 mA** | KEMET/YAGEO spec sheet | Rated 5.5 V > 3.1 V; the 0.15 mA figure is the only documented leakage value |
| D501 BAT54 pinout | SOT-23: pin 1 anode, pin 3 cathode, pin 2 NC | Diodes DS11005 Rev 35, p. 1 diagram | Schematic: pin 1 = VBAT_CHG (from R501), pin 3 = RTC_VBAT. Correct |
| D501 reverse leakage | IR 2 µA max at 25 V, 25 °C | DS11005 | Upper bound for the cap discharging into an unpowered rail; rises strongly with temperature |
| C504 polarity | C_Polarized pin 1 (+) → RTC_VBAT, pin 2 (−) → GND | schematic, footprint | Footprint pad 1 is square with a "+" on the silkscreen; fit the sleeve's "−" mark on pad 2 |

**Capacitor choice.** The brief asked for the part to be chosen on its documented leakage. Of the 0.1 F parts checked, only the KEMET FT0H104ZF has a leakage figure I could read (0.15 mA after 30 min). The Eaton KR and KEMET FM sheets, both sold as "low leakage", could not be retrieved (HTTP 403 and time-outs), so their figures are not verified and no substitution was made. The 30-minute current is mostly the charging (absorption) current, not the long-term self-discharge, so it is a pessimistic number; the real self-discharge after days on float charge is lower but **not documented**.

**Charging.** Charge voltage ≈ 3.3 V − VF(BAT54) ≈ 3.05 V (3.0 V used). R501 limits the inrush into an empty cap to ~3 mA. τ = R × C = 100 s, about 8 min to 99 %. The 0.15 mA absorption current after 30 min drops 0.15 V across R501 + diode, so full charge takes longer than 5τ in practice (measure).

**Hold time** t = C × (3.0 V − 1.3 V) / (I_leak + I_RTC + I_diode). Worst case uses C = 0.08 F (−20 %), I_RTC = 1.2 µA, I_diode = 2 µA. Nominal uses C = 0.1 F, I_RTC = 0.925 µA, I_diode = 0.1 µA (**assumption**).

| Capacitor leakage | Worst case | Nominal | Basis |
|---|---|---|---|
| 0.15 mA | **15 min** | 19 min | datasheet figure (the only guaranteed case) |
| 25 µA | 1.3 h | 1.8 h | **assumption** |
| 5 µA | 4.6 h | 7.8 h | **assumption** |
| 0 (RTC + diode only) | 11.8 h | 46 h | bound, not achievable |

**Conclusion:** guaranteed backup is about 15 minutes. A 24-hour backup is **not** claimed and cannot be reached in the worst case even with zero capacitor leakage (11.8 h, limited by the RTC and diode currents and the −20 % capacitance). Hours of backup are plausible but must be measured (test plan R-04, R-05). If 24 h is a requirement, the options are a larger capacitor (e.g. 0.47–1 F, check footprint and charge current) or a coin cell (option B); both are design changes that need your approval.

### 8.1 Requirement update 2026-12-11: ≥ 15 min required, 24 h preferred target

Requirement (Dhruv, 2026-12-11): at least 15 min backup; 24 h is the preferred design target; supercapacitor only,
no primary coin cell, no RTC on Project 07.

- **15 min requirement: met** by the fitted 0.1 F KEMET FT0H104ZF with its documented 0.15 mA leakage (15 min worst case, above).
- **24 h target: not met** by any 0.1 F part. Even with zero capacitor leakage the worst case is 11.8 h.

A capacitor with a documented long-term leakage figure was looked for. Abracon **ADCH-S05R5S** (5.5 V coin, horizontal,
datasheet Rev B 11/18/2025, IEC 62391-1) states a maximum leakage current **measured after 72 h at UR (5.5 V), 25 °C**,
operating range −25…+70 °C. Worst case below: C at minimum tolerance, leakage at the datasheet maximum
(conservative, since the cap floats at ≈ 3.0 V not 5.5 V), I_RTC 1.2 µA, BAT54 2 µA, discharge 3.0 → 1.3 V.

| Part | C (min) | Leakage max (72 h) | Worst-case hold | 24 h? | Size D × L × H, pitch |
|---|---|---|---|---|---|
| KEMET FT0H104ZF (fitted) | 0.08 F | 0.15 mA (30 min) | 15 min | no | Ø11.5 × 8.5 mm max, 5.08 mm |
| ADCH-S05R5SA104X 0.1 F | 0.08 F | 3 µA | 6.1 h | no | 11.5 × 5.0 × 6.4 mm, 10.5 mm |
| ADCH-S05R5SA224W 0.22 F | 0.176 F | 4 µA | 11.5 h | no | 11.5 × 5.0 × 6.4 mm, 10.5 mm |
| ADCH-S05R5SA334Z 0.33 F | 0.264 F | 5 µA | 15.2 h | no | 11.5 × 5.0 × 6.4 mm, 10.5 mm |
| ADCH-S05R5SA474Q 0.47 F | 0.423 F | 6 µA | 21.7 h | no (27.7 h with a diode of negligible leakage) | 11.5 × 5.0 × 6.4 mm, 10.5 mm |
| **ADCH-S05R5SA105R 1.0 F** | 1.0 F (0/+30 %) | 8 µA | **42 h** | **yes, 1.75× margin** | 18.7 × 5.3 × 6.0 mm, 20 mm |
| ADCH-S05R5SA155R 1.5 F | 1.5 F | 12 µA | 46.6 h | yes | 18.7 × 5.3 × 6.0 mm, 20 mm |

Caveats for any of these:

- The leakage figure only applies after 72 h on charge. During the first days the leakage is higher and undocumented,
  so 24 h is only expected once the board has been powered for ≥ 72 h (or this has to be measured).
- Leakage is specified at 25 °C; it rises with temperature. The ADCH series is rated −25…+70 °C, narrower than the
  KEMET FT (−40…+85 °C).
- 1 F through R501 1 k: τ = 1000 s, ≈ 83 min to 99 %; inrush ≤ 3.3 mA. A new footprint (20 mm pitch, coin) and
  polarity marking (triangles on the sleeve mark the cathode) would be needed.

**Decision (Dhruv, 2026-12-11):** 15 min backup is accepted. The 0.1 F KEMET FT0H104ZF stays fitted and the 1 F change is **not** made; 24 h is not a requirement of this revision. The table above is kept for reference.

Source: [Abracon ADCH-S05R5S datasheet](https://abracon.com/datasheets/ADCH-S05R5S.pdf) (local copy: `02_Datasheets/Abracon_ADCH-S05R5S_Supercap.pdf`).

## 9. Thermal

| Part | Dissipation | Rise |
|---|---|---|
| U101 TPS62162 | 0.20 W (worst) | 61.8 °C/W → +12 °C |
| U201 STM32L476 | 25 mA × 3.3 V = 83 mW | LQFP64 RθJA 45 °C/W (DS10198 thermal characteristics) → +4 °C |
| U601 TCAN332 | ≈ 60 mA × 3.3 V − bus power ≈ 0.12 W while dominant | duty-cycled, small |
| F101 PTC | 0.33 A² × 1.0 Ω = 0.11 W worst | — |
| R601 120 Ω | 33 mW | 1206, 0.25 W |

Nothing on the board needs a heatsink. In vacuum the only heat path is conduction through the PCB copper and
mounting screws: keep the L2 GND and L3 power planes solid and use thermal vias under U101's pad.

## 10. ESD and protection summary

| Interface | Protection |
|---|---|
| 5 V input | PTC F101, TVS D101 SMAJ5.0A (VBR 6.4 V min, Vc 9.2 V at 43.5 A), reverse-polarity P-FET Q101 |
| microSD | U402 TPD4E05U06 (SCK, MOSI, MISO, CS), D401 TPD1E05U06 (CARD_DETECT) |
| CAN | D601 ESD2CAN24 |
| USB | U603 USBLC6-2SC6 on D+/D−/VBUS; shield via R606 1 M ∥ C605 4.7 nF |
| Sensor cables | U801–U803 TPD4E05U06 (11 lines) |
| Expansion | 100 Ω series resistors on UART and GPIO lines |
