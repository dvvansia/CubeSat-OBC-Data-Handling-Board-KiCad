# MCU Pin Allocation - STM32L476RGT6 (LQFP-64)

Project 06 CubeSat OBC & Data Handling Board. Written **before** the MCU sheet was drawn; the schematic generator (`05_Documentation/scripts/gen_obc.py`) takes its MCU nets from the same table (`pinmap.py`), and `verify_nets.py` checks the exported netlist against it.

Sources: ST DS10198 Rev 11 (`02_Datasheets/ST_STM32L476xx_DS10198.pdf`) - Figure 16 LQFP64 pinout, Table 16 pin definitions, Table 17 AF0-AF7, Table 18 AF8-AF15; ST AN4555 (hardware getting started). Tables 16-18 were extracted from the PDF by `extract_stm32_pins.py` / `extract_stm32_af.py` (JSON in `05_Documentation/scripts/datasheet_extract/`), and every row below is checked against them by `gen_pinmap_doc.py`.

**Automatic check result:** PASS - 64/64 pins checked, no conflicts

## Important datasheet facts used

- **No VCAP pins.** The STM32L476 has no VCAP_1/VCAP_2 pins (the internal regulator needs no external capacitor, unlike STM32F4/F7). LQFP-64 power pins are VBAT (1), VSSA/VREF- (12), VDDA/VREF+ (13), VSS (18, 31, 47, 63), VDD (19, 32, 64) and VDDUSB (48). The brief's 'VCAP' requirement is therefore satisfied by documenting that there is nothing to connect.
- **CAN is bxCAN (CAN1), classical CAN 2.0A/B only - no FDCAN.** CAN1_RX/CAN1_TX are AF9 on PB8/PB9 (also PA11/PA12, which are taken by USB). Nets are CAN_RX / CAN_TX.
- **USB OTG FS:** OTG_FS_DM = PA11 AF10, OTG_FS_DP = PA12 AF10, OTG_FS_VBUS = PA9 (additional function). Device-only, so OTG_FS_ID (PA10) is not used. The L476 has **no HSI48**: the 48 MHz USB clock comes from PLLSAI1 fed by the 16 MHz HSE (or from MSI trimmed by the LSE in PLL mode).
- **BOOT0** is a dedicated pin (60): 10 k pull-down = boot from main Flash; JP701 to +3V3 = system bootloader (USART/USB DFU). nBOOT1 option bit left at default.
- **SWD** uses PA13 (SWDIO) and PA14 (SWCLK), AF0 after reset; SWO on PB3. JTAG-only pins PA15 (JTDI) and PB4 (NJTRST) are released for GPIO because only SWD is used.
- PA4 / PA5 / PA3 / PB0 are 'TT' (3.6 V tolerant) pins - all signals here are 3.3 V, so this is fine.
- PC13-PC15 are in the backup domain: low drive (3 mA, 2 MHz). PC13 is used only as an input (CARD_DETECT), PC14/PC15 for the LSE crystal.

## Pin table

| MCU physical pin | GPIO / pin name | Type | I/O structure | Alternate function | Signal | Connected component | Datasheet check | Note |
|---|---|---|---|---|---|---|---|---|
| 1 | VBAT | S | - | SYS | `+3V3_MAIN` | C206 100 nF | Table 16 name OK | No backup battery on the MCU; VBAT tied to VDD (AN4555 sec. 2.1). External RTC U501 keeps time. |
| 2 | PC13 | I/O | FT | GPIO / EXTI13 / WKUP2 | `CARD_DETECT` | J401 detect switch, R411 pull-up, D401 | Table 16 name OK | Input only; PC13 is in the backup domain (low drive, max 2 MHz) - fine for a slow input. |
| 3 | PC14-OSC32_IN | I/O | FT | ADD: OSC32_IN | `LSE_IN` | Y302 32.768 kHz, C303 | Additional function OSC32_IN (Table 16) | LSE crystal |
| 4 | PC15-OSC32_OUT | I/O | FT | ADD: OSC32_OUT | `LSE_OUT` | Y302 32.768 kHz, C304 | Additional function OSC32_OUT (Table 16) | LSE crystal |
| 5 | PH0-OSC_IN | I/O | FT | ADD: OSC_IN | `OSC_IN` | Y301 16 MHz, C301 | Additional function OSC_IN (Table 16) | HSE crystal |
| 6 | PH1-OSC_OUT | I/O | FT | ADD: OSC_OUT | `OSC_OUT` | Y301 16 MHz, C302 | Additional function OSC_OUT (Table 16) | HSE crystal |
| 7 | NRST | I/O | RST | SYS | `NRST` | SW301, C305, J701 pin 10, TP301 | Table 16 name OK | Internal pull-up (R_PU ~40 kOhm); 100 nF to GND per AN4555. |
| 8 | PC0 | I/O | FT_fla | LPUART1_RX | `EXP_UART_RX` | J901 pin 6 via R906 | AF8 = LPUART1RX (Table 18) | Expansion UART (future comms board) |
| 9 | PC1 | I/O | FT_fla | LPUART1_TX | `EXP_UART_TX` | J901 pin 5 via R905 | AF8 = LPUART1_TX (Table 18) | Expansion UART |
| 10 | PC2 | I/O | FT_la | ADD: ADC123_IN3 | `VIN_SENSE` | R105/R106 divider of +5V_IN, C110 | Additional function ADC123_IN3 (Table 16) | 5 V input monitor (ratio 0.4) |
| 11 | PC3 | I/O | FT_a | GPIO | `EXP_GPIO1` | J901 pin 11 via R901 | Table 16 name OK | Spare GPIO (also ADC123_IN4) |
| 12 | VSSA/VREF- | S | - | SYS | `GND` | - | Table 16 name OK | Analog ground |
| 13 | VDDA/VREF+ | S | - | SYS | `VDDA` | FB201 from +3V3_MAIN, C207 1 uF, C208 10 nF | Table 16 name OK | Analog supply, ferrite-isolated |
| 14 | PA0 | I/O | FT_a | GPIO / EXTI0 / WKUP1 | `RTC_INT` | U501 MFP (open drain), R504 pull-up | Table 16 name OK | RTC alarm interrupt, can wake the MCU from Standby |
| 15 | PA1 | I/O | FT_la | TIM2_CH2 | `RTC_SQW` | JP501 (open) to RTC_INT | AF1 = TIM2_CH2 (Table 17) | Timer input capture of the RTC square-wave output when JP501 is closed |
| 16 | PA2 | I/O | FT_la | USART2_TX | `UART_TX` | J604 pin 5 via R607 | AF7 = USART2_TX (Table 17) | Debug / telemetry UART |
| 17 | PA3 | I/O | TT_la | USART2_RX | `UART_RX` | J604 pin 4 via R608 | AF7 = USART2_RX (Table 17) | Debug / telemetry UART |
| 18 | VSS | S | - | SYS | `GND` | - | Table 16 name OK |  |
| 19 | VDD | S | - | SYS | `+3V3_MAIN` | C201 100 nF | Table 16 name OK |  |
| 20 | PA4 | I/O | TT_a | GPIO (output) | `SD_CS` | J401 pin 2 (DAT3/CS), R404 pull-up | Table 16 name OK | SPI1 software chip select (TT_a pin: 3.6 V tolerant only) |
| 21 | PA5 | I/O | TT_a | SPI1_SCK | `SD_SCK` | J401 pin 5 (CLK) | AF5 = SPI1_SCK (Table 17) | microSD SPI clock |
| 22 | PA6 | I/O | FT_la | SPI1_MISO | `SD_MISO` | J401 pin 7 (DAT0), R406 pull-up | AF5 = SPI1_MISO (Table 17) |  |
| 23 | PA7 | I/O | FT_la | SPI1_MOSI | `SD_MOSI` | J401 pin 3 (CMD), R405 pull-up | AF5 = SPI1_MOSI (Table 17) |  |
| 24 | PC4 | I/O | FT_la | USART3_TX | `DBG_UART_TX` | J702 pin 2 | AF7 = USART3_TX (Table 17) | Second (debug-only) UART on the programming header |
| 25 | PC5 | I/O | FT_la | USART3_RX | `DBG_UART_RX` | J702 pin 3 | AF7 = USART3_RX (Table 17) |  |
| 26 | PB0 | I/O | TT_la | GPIO (output) | `SENSOR_CS_ACC` | J802 pin 10 | Table 16 name OK | BMI088 accelerometer CS (multi-sensor board) |
| 27 | PB1 | I/O | FT_la | GPIO (output) | `SENSOR_CS_GYRO` | J802 pin 11 | Table 16 name OK | BMI088 gyroscope CS |
| 28 | PB2 | I/O | FT_a | GPIO (output) | `FRAM_WP` | U401 pin 3 (/WP), R403 pull-up | Table 16 name OK |  |
| 29 | PB10 | I/O | FT_fl | I2C2_SCL | `SENSOR_SCL` | J801 pin 2, J802 pin 3, J901 pin 7 | AF4 = I2C2_SCL (Table 17) | External sensor I2C bus |
| 30 | PB11 | I/O | FT_fl | I2C2_SDA | `SENSOR_SDA` | J801 pin 4, J802 pin 4, J901 pin 8 | AF4 = I2C2_SDA (Table 17) |  |
| 31 | VSS | S | - | SYS | `GND` | - | Table 16 name OK |  |
| 32 | VDD | S | - | SYS | `+3V3_MAIN` | C202 100 nF | Table 16 name OK |  |
| 33 | PB12 | I/O | FT_l | GPIO (output) | `FRAM_CS` | U401 pin 1 (/CS), R401 pull-up | Table 16 name OK | SPI2 software chip select |
| 34 | PB13 | I/O | FT_fl | SPI2_SCK | `FRAM_SCK` | U401 pin 6 | AF5 = SPI2_SCK (Table 17) | F-RAM SPI clock |
| 35 | PB14 | I/O | FT_fl | SPI2_MISO | `FRAM_MISO` | U401 pin 2 (SO) | AF5 = SPI2_MISO (Table 17) |  |
| 36 | PB15 | I/O | FT_l | SPI2_MOSI | `FRAM_MOSI` | U401 pin 5 (SI) | AF5 = SPI2_MOSI (Table 17) |  |
| 37 | PC6 | I/O | FT_l | GPIO / EXTI6 | `SENSOR_INT_MAG` | J801 pin 5 | Table 16 name OK | MMC5983MA INT (magnetometer board) |
| 38 | PC7 | I/O | FT_l | GPIO / EXTI7 | `SENSOR_INT_IMU1` | J802 pin 12 | Table 16 name OK | BMI088 INT1 |
| 39 | PC8 | I/O | FT_l | GPIO / EXTI8 | `SENSOR_INT_IMU2` | J802 pin 13 | Table 16 name OK | BMI088 INT3 |
| 40 | PC9 | I/O | FT_l | GPIO / EXTI9 | `SENSOR_INT_TEMP` | J802 pin 14 | Table 16 name OK | TMP117 ALERT |
| 41 | PA8 | I/O | FT_l | GPIO (MCO capable, AF0) | `EXP_GPIO2` | J901 pin 12 via R902 | Table 16 name OK | Spare GPIO |
| 42 | PA9 | I/O | FT_lu | ADD: OTG_FS_VBUS | `USB_VBUS_SENSE` | R604/R605 divider of USB_VBUS | Additional function OTG_FS_VBUS (Table 16) | VBUS detection (USART1_TX not used) |
| 43 | PA10 | I/O | FT_lu | GPIO | `EXP_GPIO3` | J901 pin 13 via R903 | Table 16 name OK | Spare GPIO (OTG_FS_ID not needed: device-only USB) |
| 44 | PA11 | I/O | FT_u | OTG_FS_DM | `USB_DM` | J603 A7/B7, U603 | AF10 = OTG_FS_DM (Table 18) |  |
| 45 | PA12 | I/O | FT_u | OTG_FS_DP | `USB_DP` | J603 A6/B6, U603 | AF10 = OTG_FS_DP (Table 18) |  |
| 46 | PA13 | I/O | FT | JTMS-SWDIO | `SWDIO` | J701 pin 2, TP701 | AF0 = JTMS-SWDIO (Table 17) | Reserved for SWD |
| 47 | VSS | S | - | SYS | `GND` | - | Table 16 name OK |  |
| 48 | VDDUSB | S | - | SYS | `+3V3_MAIN` | C205 100 nF | Table 16 name OK | USB transceiver supply (3.0-3.6 V) |
| 49 | PA14 | I/O | FT | JTCK-SWCLK | `SWCLK` | J701 pin 4, TP702 | AF0 = JTCK-SWCLK (Table 17) | Reserved for SWD |
| 50 | PA15 | I/O | FT_l | GPIO (output) | `FRAM_HOLD` | U401 pin 7 (/HOLD), R402 pull-up | Table 16 name OK | JTDI not used (SWD only) |
| 51 | PC10 | I/O | FT_l | SPI3_SCK | `SENSOR_SPI_SCK` | J802 pin 6 | AF6 = SPI3_SCK (Table 17) | External sensor SPI (BMI088) |
| 52 | PC11 | I/O | FT_l | SPI3_MISO | `SENSOR_SPI_MISO` | J802 pin 8 | AF6 = SPI3_MISO (Table 17) |  |
| 53 | PC12 | I/O | FT_l | SPI3_MOSI | `SENSOR_SPI_MOSI` | J802 pin 7 | AF6 = SPI3_MOSI (Table 17) |  |
| 54 | PD2 | I/O | FT_l | GPIO (input) | `PGOOD_3V3` | U101 PG (open drain), R104 pull-up | Table 16 name OK | Regulator power-good monitor |
| 55 | PB3 | I/O | FT_la | JTDO-TRACESWO | `SWO` | J701 pin 6 | AF0 = JTDO-TRACESWO (Table 17) | SWO trace output |
| 56 | PB4 | I/O | FT_la | GPIO (output) | `LED_STATUS` | D201 via R209 | Table 16 name OK | NJTRST not used (SWD only) |
| 57 | PB5 | I/O | FT_la | GPIO (output) | `LED_FAULT` | D202 via R210 | Table 16 name OK |  |
| 58 | PB6 | I/O | FT_fa | I2C1_SCL | `RTC_SCL` | U501 pin 6, R502 pull-up | AF4 = I2C1_SCL (Table 17) | Internal I2C bus (RTC only) |
| 59 | PB7 | I/O | FT_fla | I2C1_SDA | `RTC_SDA` | U501 pin 5, R503 pull-up | AF4 = I2C1_SDA (Table 17) |  |
| 60 | BOOT0 | I | - | SYS | `BOOT0` | R201 10k pull-down, JP701 | Table 16 name OK | Low = boot from Flash; JP701 fitted = system bootloader |
| 61 | PB8 | I/O | FT_fl | CAN1_RX | `CAN_RX` | U601 pin 4 (RXD) | AF9 = CAN1_RX (Table 18) | bxCAN (classical CAN 2.0A/B) |
| 62 | PB9 | I/O | FT_fl | CAN1_TX | `CAN_TX` | U601 pin 1 (TXD) | AF9 = CAN1_TX (Table 18) |  |
| 63 | VSS | S | - | SYS | `GND` | - | Table 16 name OK |  |
| 64 | VDD | S | - | SYS | `+3V3_MAIN` | C203 100 nF, C204 4.7 uF | Table 16 name OK |  |

## Peripheral summary and conflict check

| Peripheral | Pins | Use | Conflict check |
|---|---|---|---|
| SPI1 (AF5) | PA5 SCK, PA6 MISO, PA7 MOSI, PA4 GPIO CS | microSD (SPI mode) | SPI1 used only here |
| SPI2 (AF5) | PB13 SCK, PB14 MISO, PB15 MOSI, PB12 GPIO CS | F-RAM CY15B104Q | PB13/PB14 also offer I2C2 (AF4) - I2C2 is on PB10/PB11 instead |
| SPI3 (AF6) | PC10 SCK, PC11 MISO, PC12 MOSI; PB0/PB1 GPIO CS | external sensor SPI (BMI088) | UART4/USART3 alternatives on PC10/PC11 not used |
| I2C1 (AF4) | PB6 SCL, PB7 SDA | RTC MCP7940N (internal bus) | separate from sensor bus |
| I2C2 (AF4) | PB10 SCL, PB11 SDA | external sensor boards + expansion | LPUART1 (AF8) alternative on PB10/PB11 not used |
| CAN1 (AF9) | PB8 RX, PB9 TX | TCAN332 transceiver | PA11/PA12 CAN option not used (USB) |
| USB OTG FS (AF10) | PA11 DM, PA12 DP, PA9 VBUS sense | USB-C device | USART1 on PA9/PA10 not used |
| USART2 (AF7) | PA2 TX, PA3 RX | UART connector J604 (debug / telemetry) | - |
| USART3 (AF7) | PC4 TX, PC5 RX | debug UART J702 on the programming area | - |
| LPUART1 (AF8) | PC1 TX, PC0 RX | expansion connector UART (future comms board) | I2C3 on PC0/PC1 not used |
| TIM2_CH2 (AF1) | PA1 | RTC square-wave capture (RTC_SQW) | - |
| ADC123_IN3 | PC2 | 5 V input monitor (VIN_SENSE) | - |
| EXTI | 0 PA0 RTC_INT, 6 PC6, 7 PC7, 8 PC8, 9 PC9 sensor interrupts, 13 PC13 CARD_DETECT | interrupts | every EXTI line used once |
| SWD | PA13, PA14, PB3 SWO, NRST | J701 ARM 10-pin | reserved, never reassigned |
| Oscillators | PH0/PH1 HSE 16 MHz, PC14/PC15 LSE 32.768 kHz | clocks | reserved |

## Spare GPIO

All 51 I/O pins are assigned. Pins with no fixed function are routed to the expansion connector J901 through 100 Ohm series resistors: EXP_GPIO1 (PC3, also ADC123_IN4), EXP_GPIO2 (PA8, MCO), EXP_GPIO3 (PA10). LED_STATUS (PB4) and LED_FAULT (PB5) drive the two status LEDs.

## Clock plan (firmware)

- HSE 16 MHz crystal -> PLL (M=2, N=20, R=2) -> SYSCLK 80 MHz (Range 1, 4 Flash wait states).
- PLLSAI1 (shared M=2 -> 8 MHz input, N=12 -> VCO 96 MHz, Q=2) -> 48 MHz for USB OTG FS.
- LSE 32.768 kHz -> internal RTC, and optionally MSI PLL-mode trimming. LSEDRV must be set to 'medium high' (see Engineering_Calculations.md, crystal section).
- CAN1 from PCLK1 = 80 MHz: prescaler 10, 1 + 13 + 2 TQ = 16 TQ -> 500 kbit/s, sample point 87.5 %.
