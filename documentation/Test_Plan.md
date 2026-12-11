# CubeSat OBC – Test Plan

Project 06, CubeSat On-Board Computer & Data Handling Board, revision A (unbuilt).

**No board has been built, so no hardware test in this plan has been run.** Every hardware test is marked *Not run*. A test may only be marked *Passed* with evidence attached: measured values, a scope or logic-analyser capture, or a UART log, plus the date and the board serial number. This is a lab bring-up plan for an engineering model. It is not a space-qualification plan: thermal-vacuum, vibration, radiation and outgassing tests are listed under section 9 only as gaps.

## 0. Design checks already done (software, no hardware)

| ID | Check | Result | Evidence |
|---|---|---|---|
| D-01 | Schematic ERC, all severities, no exclusions | 0 errors, 0 warnings | `05_Documentation/ERC_DRC/ERC_report.rpt` |
| D-02 | Netlist against the MCU pin allocation table (340 pin-net pairs, 139 parts) | All OK | `verify_nets.py` output, `build_sch.sh` |
| D-03 | PCB DRC with schematic parity, all severities, no exclusions (after Freerouting import and post-processing, 2026-12-11) | 0 violations, 0 unconnected items, 0 parity issues | `05_Documentation/ERC_DRC/DRC_report.rpt` |
| D-04 | Firmware host unit tests (F-RAM / RTC / CAN timing / GPIO logic on a mock) | **Not run**: no host C compiler with runtime headers on this PC | `04_Firmware/tests` |
| D-05 | Firmware target build in STM32CubeIDE 2.3.0 (GCC 14.3.1), Debug and Release, `-Wall -Wextra` (2026-12-11) | **Pass**: 0 errors, 0 warnings; Release 22 504 B text, 92 B data, 6 508 B bss | headless build log; `04_Firmware/README.md` |

## 1. Equipment

Bench supply 0–6 V with current limit, DMM, oscilloscope (≥ 100 MHz, 2 channels), logic analyser with SPI/I2C/CAN decoding, ST-LINK V3 (or V2) with the 10-pin 1.27 mm Cortex debug cable, USB-to-UART 3.3 V adapter, CAN adapter (e.g. PCAN-USB) with a 120 Ω terminated cable, microSD cards (SDSC ≤ 2 GB and SDHC), ESD-safe workstation.

## 2. Bare board and assembly

| ID | Test | Method | Pass criterion | Status |
|---|---|---|---|---|
| A-01 | Visual inspection | Microscope: solder joints, orientation of U101, U201, U401, U501, U601, D101, D102, D201, D202, polarity of C504 | No bridges, all orientations match the assembly drawing | Not run |
| A-02 | Rail shorts | Ohmmeter +5V_IN, VIN_BUCK, +3V3_MAIN, VDDA to GND, unpowered | > 1 kΩ (record value) | Not run |
| A-03 | DNP check | R801, R802 not fitted; JP501, JP601, JP801, JP901 in their default state | As BOM | Not run |

## 3. Power (sheet 01)

| ID | Test | Method | Pass criterion | Status |
|---|---|---|---|---|
| P-01 | First power-up | 5.0 V, current limit 100 mA, no MCU firmware | Current < 50 mA, no heating | Not run |
| P-02 | 3.3 V rail | DMM at TP102 | 3.3 V ± 3 % (TPS62162 fixed output, check the datasheet tolerance) | Not run |
| P-03 | Ripple | Scope at C105–C107, 20 MHz BW, short ground spring | Record peak-to-peak; target < 30 mV | Not run |
| P-04 | PGOOD | PGOOD_3V3 level | High when 3.3 V is in regulation | Not run |
| P-05 | Reverse polarity | −5 V on J101 through current limit 0.5 A | Q101 blocks, no current to the load, board survives | Not run |
| P-06 | Input current at full load | Firmware with all peripherals active, CAN driving | Record; compare with 0.31–0.33 A at 5 V from the calculation | Not run |
| P-07 | Thermal | IR camera or thermocouple on U101 and U201 at P-06 load, 25 °C ambient | Record rise; calculation predicts about +12 °C (U101) and +4 °C (U201) | Not run |
| P-08 | VIN monitor | Compare `vin_millivolts()` with DMM at 4.5 / 5.0 / 5.5 V | Within ± 2 % | Not run |

## 4. MCU, clocks, debug (sheets 02, 03, 07)

| ID | Test | Method | Pass criterion | Status |
|---|---|---|---|---|
| M-01 | SWD connect | ST-LINK, STM32CubeProgrammer, read the device ID | Connects, DBGMCU_IDCODE reads the L476 ID | Not run |
| M-02 | Flash + run | Load the bring-up firmware | Status LED blinks at 1 Hz | Not run |
| M-03 | HSE | MCO on PA8 (EXP_GPIO2, J901 pin 12) = HSE / 4, frequency counter | 4 MHz ± 50 ppm | Not run |
| M-04 | LSE | LSCO / RTC calibration output | 32.768 kHz, record ppm | Not run |
| M-05 | Reset | SW301 and NRST from the debugger | MCU restarts | Not run |
| M-06 | BOOT0 | JP701 fitted, power cycle | System bootloader answers on USART / USB DFU | Not run |

## 5. Memory and storage (sheet 04)

| ID | Test | Method | Pass criterion | Status |
|---|---|---|---|---|
| F-01 | F-RAM ID | `fram_init()` | 9-byte ID `7F×6 C2 26 08` | Not run |
| F-02 | F-RAM data | Walking-ones and address-in-address test over all 512 KiB at 20 MHz | No errors | Not run |
| F-03 | F-RAM retention | Write pattern, remove power 1 h, read back | No errors | Not run |
| F-04 | SPI2 signal quality | Scope SCK / MISO at U401 at 20 MHz | Clean edges, set-up/hold met (logic analyser) | Not run |
| S-01 | Card detect | Insert / remove card | CARD_DETECT low with card, high without | Not run |
| S-02 | SD init | `sd_init()` with an SDSC and an SDHC card | Type detected, CMD58 OCR logged | Not run |
| S-03 | SD read/write | 1000 random blocks write–read–compare at 20 MHz | No errors | Not run |
| S-04 | FAT file system | FatFs: create, write, read a file; read the card on a PC | File readable on the PC | Not run |

## 6. RTC (sheet 05)

| ID | Test | Method | Pass criterion | Status |
|---|---|---|---|---|
| R-01 | I2C presence | Scan I2C1 | ACK at 0x6F | Not run |
| R-02 | Oscillator | `rtc_init()` | OSCRUN = 1 within 1 s | Not run |
| R-03 | Accuracy | Compare with a GPS / NTP reference over 24 h at 25 °C | Record ppm; trim with OSCTRIM if needed | Not run |
| R-04 | Supercap charge and polarity | Check C504 "−" stripe on pad 2 before power; measure RTC_VBAT after 10 min and 1 h powered | 2.9–3.2 V; record charge curve | Not run |
| R-05 | Backup hold | Remove main power, wait 15 min, power up | Time still running, PWRFAIL set, power-down timestamp recorded. The datasheet leakage figure only guarantees about 15 min worst case, so also measure 1 h and 4 h and record the result | Not run |
| R-06 | Alarm interrupt | `rtc_set_alarm0_seconds_match()` | RTC_INT goes low on match, EXTI0 fires | Not run |

## 7. Communication (sheet 06)

| ID | Test | Method | Pass criterion | Status |
|---|---|---|---|---|
| C-01 | CAN loopback | `can_init(true)`, send / receive | Frames received internally | Not run |
| C-02 | CAN bus | Normal mode to a PC adapter at 500 kbit/s, 120 Ω at both ends (JP601) | No error frames over 10 000 frames | Not run |
| C-03 | CAN waveform | Scope CANH/CANL | Dominant differential 1.5–3 V (TCAN332 datasheet), record | Not run |
| C-04 | CAN termination | JP601 open / closed, ohmmeter CANH–CANL unpowered | ≈ 120 Ω closed, open otherwise | Not run |
| U-01 | USB enumeration | Plug into a PC (USB 2.0 port) | Enumerates as the chosen class (needs the USB stack) | Not run |
| U-02 | VBUS sense | USB plugged / unplugged | PA9 high / low; divider voltage ≈ 3.0 V at 5 V | Not run |
| U-03 | No back-powering | Board powered, USB host off; measure VBUS pin | < 0.2 V (no path from +3V3 / +5V to VBUS) | Not run |
| U-04 | USB not powering the board | Only USB plugged | +3V3_MAIN stays off | Not run |
| T-01 | UART J604 | Loopback / PC terminal at 115 200 Bd | Echo OK | Not run |
| T-02 | Debug UART J702 | Self-test log readable | Log lines present | Not run |

## 8. Sensor and expansion interfaces (sheets 08, 09)

| ID | Test | Method | Pass criterion | Status |
|---|---|---|---|---|
| X-01 | Magnetometer board J801 | Connect the Project 05 board, read the MMC5983MA product ID | Correct ID | Not run |
| X-02 | Multi-sensor board J802 | Read BMI088, BME280, TMP117 IDs | Correct IDs | Not run |
| X-03 | Sensor supply jumper | Measure SENS_3V3 at TP804 with JP801 bridged (default), then with JP801 cut | 3.3 V bridged; floating when cut. Note: SENS_3V3 has no current limiting, a sensor-board short loads +3V3_MAIN directly | Not run |
| X-04 | Expansion header J901 | LPUART1 loopback, GPIO toggle on pins 11–13 | Works | Not run |
| X-05 | ESD | IEC 61000-4-2 contact ±4 kV on J401 shell, J603 shell, J601/J602 | No damage, MCU recovers (lab ESD gun needed) | Not run |

## 9. Not covered (would be needed before any flight use)

Thermal cycling and thermal-vacuum, random vibration and shock to the launch provider's levels, radiation (TID / SEE) assessment of every part, outgassing (ASTM E595) of materials, conformal coating, worst-case and long-term (100 % duty) burn-in, software qualification. This board is **not** space-qualified and **not** flight-ready.

## 10. Evidence log

| Test ID | Date | Board S/N | Result | Measured values | Evidence file | Tester |
|---|---|---|---|---|---|---|
| | | | | | | |
