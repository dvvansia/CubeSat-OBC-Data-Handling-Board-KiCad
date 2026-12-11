# Interfaces and communication

This document explains each interface of the OBC and how the board connects to the other project boards.
Pin numbers come from the KiCad netlist (`06_Exports/CubeSat_OBC.net`). MCU pins and alternate functions are
in `03_Engineering_Calculations/MCU_Pin_Allocation.md`, and the numbers behind each choice (pull-ups, clock rates,
termination, rise times) are in `03_Engineering_Calculations/Engineering_Calculations.md`.
Nothing here has been tested on hardware.

## 1. Overview

| Interface | MCU peripheral and pins | Connector | Rate (firmware default) | Protection |
|---|---|---|---|---|
| F-RAM | SPI2: PB13 SCK, PB14 MISO, PB15 MOSI, PB12 /CS | on board (U401) | 20 MHz, mode 0 | — |
| microSD | SPI1: PA5 SCK, PA6 MISO, PA7 MOSI, PA4 /CS | J401 Molex 104031-0811 | 400 kHz init, then 10 MHz | U402 TPD4E05U06, D401 TPD1E05U06 |
| Sensor SPI | SPI3: PC10 SCK, PC11 MISO, PC12 MOSI; PB0/PB1 CS | J802 | ≤ 10 MHz | U801–U803 TPD4E05U06 |
| RTC I²C | I2C1: PB6 SCL, PB7 SDA | on board (U501) | 400 kHz | — |
| Sensor I²C | I2C2: PB10 SCL, PB11 SDA | J801, J802, J901 | 400 kHz | U801–U803 |
| CAN | CAN1 (bxCAN, classical CAN 2.0A/B): PB8 RX, PB9 TX | J601, J602 (JST GH 3-pin), J901 | 500 kbit/s | D601 ESD2CAN24 |
| USB | OTG_FS device: PA11 DM, PA12 DP, PA9 VBUS sense | J603 USB-C (GCT USB4105) | 12 Mbit/s full speed | U603 USBLC6-2SC6 |
| UART (telemetry/debug) | USART2: PA2 TX, PA3 RX | J604 1×6 2.54 mm | 115200 8N1 | 100 Ω series R607/R608 |
| UART (debug 2) | USART3: PC4 TX, PC5 RX | J702 1×3 2.54 mm | 115200 8N1 | — |
| UART (expansion) | LPUART1: PC1 TX, PC0 RX | J901 pins 5/6 | — | 100 Ω series R905/R906 |
| SWD | PA13 SWDIO, PA14 SWCLK, PB3 SWO, NRST | J701 10-pin 1.27 mm Cortex | — | — |

The MCU pin and connector cross-check was done in software (340 pin-to-net checks, all OK; ERC 0 errors, 0 warnings).

## 2. SPI

All three buses use SPI mode 0 (CPOL = 0, CPHA = 0), MSB first, 3.3 V logic on both ends.

- **SPI2, F-RAM (CY15B104Q):** a single device, so the bus is not shared. /CS has a 10 k pull-up so the F-RAM stays
  deselected while the MCU is in reset. /WP and /HOLD have 10 k pull-ups and go to GPIOs, so firmware can
  write-protect the status register. The F-RAM is rated to 40 MHz; the STM32L476 SPI master is limited to 24 MHz,
  so 20 MHz (80 MHz / 4) is used. The F-RAM has no write delay: data is non-volatile at the end of the write cycle.
- **SPI1, microSD:** used in SPI mode. The card must be identified at ≤ 400 kHz, then the clock is raised. The card
  allows 25 MHz, but the routed SPI1 traces are 50–70 mm with up to 5 vias, so the firmware is held at 10 MHz until
  the signals have been measured on a real board. DAT1/DAT2 (unused in SPI mode) and the data lines have 47 k
  pull-ups so nothing floats. CARD_DETECT is a mechanical switch to GND with a 10 k pull-up (low = card present).
- **SPI3, sensors:** goes off board to the multi-sensor board (BMI088). Separate chip selects for accelerometer and
  gyroscope (PB0, PB1), so no chip select is shared. The BMI088 is limited to 10 MHz, and over a GH cable a lower
  clock is safer.

## 3. I²C

- **I2C1 (on board):** MCU and MCP7940N RTC (address 0x6F) only. 4.7 k pull-ups R502/R503 on the OBC.
  Bus capacitance is small (≈ 20–30 pF estimate), well inside the 75 pF that 4.7 k allows for a 300 ns rise time.
- **I2C2 (sensors):** shared by the magnetometer board (MMC5983MA at 0x30), the multi-sensor board (BME280 0x76,
  TMP117 0x48) and the expansion header. The sensor boards already carry pull-ups (2.7 k and 2.2 k), so together
  they give 1.21 k: 2.7 mA sink current, below the 3 mA fast-mode limit. The OBC's own pull-ups R801/R802 are
  fitted as DNP; they are only fitted when no sensor board is connected, otherwise the total pull-up would be too strong.
  No address conflicts.

## 4. CAN

- The STM32L476 has the **classical bxCAN** peripheral (CAN 2.0A/B). It does **not** support CAN FD, and the
  signals are named CAN_TX/CAN_RX accordingly.
- Transceiver: TI TCAN332 (3.3 V supply, 3.3 V logic, classical CAN up to 1 Mbit/s). Default 500 kbit/s:
  80 MHz / 10 = 8 MHz quantum clock, 16 quanta per bit, sample point 87.5 %.
- Topology: a linear bus. J601 and J602 are the same pins in parallel, so the OBC can sit in the middle of a
  daisy chain (cable in, cable out). The bus also reaches J901 pins 9/10 for a stacked board; that branch is a short stub.
- Termination: R601 120 Ω is only in circuit when the JP601 shunt is fitted. Fit it only if the OBC is at a
  physical end of the bus. A correctly terminated bus measures about 60 Ω between CAN_H and CAN_L with power off.
- Protection: D601 ESD2CAN24 next to the connectors. The TCAN332 bus pins tolerate ±14 V.

## 5. USB

- USB 2.0 full-speed device only, through a USB-C receptacle. CC1/CC2 each have 5.1 k to GND (Rd), which is how a
  USB-C sink identifies itself. USB_ID is not used (no OTG host mode).
- **No back-powering:** USB_VBUS only reaches the ESD device U603, C603 and the R604/R605 divider to PA9 (VBUS sense).
  It never connects to +5V_IN or +3V3_MAIN, so a USB cable cannot power the board or feed the PDU rail.
  The board must be powered from J101 for USB to work.
- The 48 MHz USB clock comes from PLLSAI1 locked to the 16 MHz HSE crystal (the L476 has no HSI48), which meets
  the USB clock-accuracy requirement.
- D+ has the MCU's internal 1.5 k pull-up; no series resistors. The pair is about 5 cm long over the unbroken GND plane.
  No controlled impedance is claimed (see `PCB_Stackup_and_Rules.md`).
- Shield: connected to GND through R606 1 M ∥ C605 4.7 nF, which drains ESD without making a DC ground loop through the cable.

## 6. UART and SWD

- **J604 (USART2):** main debug/telemetry console, 3.3 V TTL, in the FTDI TTL-232R-3V3 cable pin order
  (pin 1 GND, pin 4 OBC RX, pin 5 OBC TX). Do not connect a 5 V TTL cable or an RS-232 level cable.
- **J702 (USART3):** second debug console next to the SWD header.
- **J701 SWD:** standard ARM 10-pin 1.27 mm Cortex debug connector (pin 1 VTref = +3V3_MAIN, 2 SWDIO, 4 SWCLK,
  6 SWO, 10 NRST), for an ST-LINK V3 or similar. The board must be powered from J101; the probe does not power it.
- **BOOT0:** 10 k pull-down boots from Flash. Fitting JP701 boots the ST system bootloader (UART or USB DFU).

## 7. How the OBC connects to the other project boards

The connector pin orders below were taken from the actual KiCad netlists of the earlier projects, not assumed.

### PDU (Project 03)

| PDU | OBC | Signal |
|---|---|---|
| J3 PAYLOAD_5V pin 1 | J101 pin 1 | +5 V (4.75–5.25 V, PDU limit 400 mA) |
| J3 PAYLOAD_5V pin 2 | J101 pin 2 | GND |

- 2-pin JST XH cable, same pin order at both ends.
- The PDU has no data or enable lines; the OBC monitors the 5 V input through VIN_SENSE (PC2 ADC, divider 0.4).
- The PDU's J4 OBC_3V3 output is not used: the brief asks for a 5 V input with local regulation.
- Budget: the OBC's worst case is 0.33 A from 5 V, under the PDU's 400 mA limit, but it leaves only about 70 mA
  for anything else on the same PDU output.

### Magnetometer interface board (Project 04)

| Pin | Signal (OBC J801 = Project 04 J2) |
|---|---|
| 1 | SENS_3V3 (only used if JP1 on the magnetometer board is closed) |
| 2 | SENSOR_SCL (I2C2) |
| 3 | GND |
| 4 | SENSOR_SDA (I2C2) |
| 5 | SENSOR_INT_MAG (magnetometer interrupt, to an EXTI pin) |
| 6 | GND |

- 6-pin JST GH, straight-through cable.

### Multi-sensor board (Project 05)

| Pin | Signal (OBC J802 = Project 05 J2) |
|---|---|
| 1 | SENS_3V3 |
| 2, 5, 9, 15 | GND |
| 3 / 4 | SENSOR_SCL / SENSOR_SDA (I2C2: BME280, TMP117) |
| 6 / 7 / 8 | SENSOR_SPI_SCK / MOSI / MISO (SPI3: BMI088) |
| 10 / 11 | SENSOR_CS_ACC / SENSOR_CS_GYRO |
| 12 / 13 | SENSOR_INT_IMU1 / SENSOR_INT_IMU2 |
| 14 | SENSOR_INT_TEMP (TMP117 ALERT) |

- 15-pin JST GH, straight-through cable.
- SENS_3V3 is +3V3_MAIN through solder jumper JP801 (bridged by default), with its own 10 µF + 100 nF.
  Cutting JP801 lets a sensor board be powered from elsewhere.

### Future telemetry and communication board (J901, 2×10 2.54 mm)

| Pins | Signal |
|---|---|
| 1, 2 | +3V3_MAIN (within the 100 mA expansion allowance) |
| 3, 4, 14, 15, 16, 19, 20 | GND |
| 5 / 6 | EXP_UART_TX / EXP_UART_RX (LPUART1, 100 Ω series) |
| 7 / 8 | SENSOR_SCL / SENSOR_SDA (I2C2) |
| 9 / 10 | CAN_H / CAN_L |
| 11 / 12 / 13 | EXP_GPIO1–3 (100 Ω series) |
| 17, 18 | +5V_EXP: only connected to +5V_IN when solder jumper JP901 is closed (open by default) |

## 8. Firmware mapping

Each interface has its own module in `04_Firmware/src/` (spi.c, i2c.c, fram.c, sdcard.c, rtc.c, can.c, usb.c,
uart.c, gpio.c). Pin definitions are in `04_Firmware/inc/board_pins.h` and the clock rates above in
`04_Firmware/inc/obc.h`. The firmware has not been compiled or run (see `04_Firmware/README.md`).
