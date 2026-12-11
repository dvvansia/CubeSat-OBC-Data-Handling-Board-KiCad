/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file board_pins.h
 * @brief CubeSat OBC (Project 06) - MCU pin map for STM32L476RGT6 (LQFP-64).
 *
 * Generated from 03_Engineering_Calculations/MCU_Pin_Allocation.md (checked against
 * ST DS10198 Tables 16-18). Keep the two in step: the schematic is drawn from the same table.
 *
 * STATUS: compiles for the STM32L476RG (STM32CubeIDE 2.3.0); not run on hardware.
 */
#ifndef BOARD_PINS_H
#define BOARD_PINS_H

#include <stdint.h>

typedef enum { PORT_A = 0, PORT_B, PORT_C, PORT_D, PORT_H } gpio_port_t;

typedef struct {
    gpio_port_t port;
    uint8_t     pin;      /* 0..15 */
    uint8_t     af;       /* alternate function number, 0xFF = GPIO / analog */
} pin_t;

#define PIN(p, n, a) ((pin_t){ (p), (n), (a) })
#define AF_NONE 0xFFu

/* ---- microSD, SPI1 (AF5) ------------------------------------------------ */
#define PIN_SD_CS          PIN(PORT_A, 4,  AF_NONE)   /* pin 20, software CS     */
#define PIN_SD_SCK         PIN(PORT_A, 5,  5)         /* pin 21                  */
#define PIN_SD_MISO        PIN(PORT_A, 6,  5)         /* pin 22                  */
#define PIN_SD_MOSI        PIN(PORT_A, 7,  5)         /* pin 23                  */
#define PIN_CARD_DETECT    PIN(PORT_C, 13, AF_NONE)   /* pin 2, input only (backup domain) */

/* ---- F-RAM CY15B104Q, SPI2 (AF5) ---------------------------------------- */
#define PIN_FRAM_CS        PIN(PORT_B, 12, AF_NONE)   /* pin 33 */
#define PIN_FRAM_SCK       PIN(PORT_B, 13, 5)         /* pin 34 */
#define PIN_FRAM_MISO      PIN(PORT_B, 14, 5)         /* pin 35 */
#define PIN_FRAM_MOSI      PIN(PORT_B, 15, 5)         /* pin 36 */
#define PIN_FRAM_WP        PIN(PORT_B, 2,  AF_NONE)   /* pin 28, low = status register protected */
#define PIN_FRAM_HOLD      PIN(PORT_A, 15, AF_NONE)   /* pin 50 */

/* ---- RTC MCP7940N, I2C1 (AF4) ------------------------------------------- */
#define PIN_RTC_SCL        PIN(PORT_B, 6,  4)         /* pin 58 */
#define PIN_RTC_SDA        PIN(PORT_B, 7,  4)         /* pin 59 */
#define PIN_RTC_INT        PIN(PORT_A, 0,  AF_NONE)   /* pin 14, EXTI0 / WKUP1, open drain from MFP */
#define PIN_RTC_SQW        PIN(PORT_A, 1,  1)         /* pin 15, TIM2_CH2 (only with JP501 closed) */

/* ---- CAN (bxCAN CAN1, AF9) ---------------------------------------------- */
#define PIN_CAN_RX         PIN(PORT_B, 8,  9)         /* pin 61 */
#define PIN_CAN_TX         PIN(PORT_B, 9,  9)         /* pin 62 */

/* ---- USB OTG FS device (AF10) ------------------------------------------- */
#define PIN_USB_VBUS_SENSE PIN(PORT_A, 9,  AF_NONE)   /* pin 42, OTG_FS_VBUS additional function */
#define PIN_USB_DM         PIN(PORT_A, 11, 10)        /* pin 44 */
#define PIN_USB_DP         PIN(PORT_A, 12, 10)        /* pin 45 */

/* ---- UARTs -------------------------------------------------------------- */
#define PIN_UART_TX        PIN(PORT_A, 2,  7)         /* USART2, J604 */
#define PIN_UART_RX        PIN(PORT_A, 3,  7)
#define PIN_DBG_UART_TX    PIN(PORT_C, 4,  7)         /* USART3, J702 */
#define PIN_DBG_UART_RX    PIN(PORT_C, 5,  7)
#define PIN_EXP_UART_TX    PIN(PORT_C, 1,  8)         /* LPUART1, J901 */
#define PIN_EXP_UART_RX    PIN(PORT_C, 0,  8)

/* ---- External sensors --------------------------------------------------- */
#define PIN_SENSOR_SCL     PIN(PORT_B, 10, 4)         /* I2C2 */
#define PIN_SENSOR_SDA     PIN(PORT_B, 11, 4)
#define PIN_SENSOR_SPI_SCK PIN(PORT_C, 10, 6)         /* SPI3 */
#define PIN_SENSOR_SPI_MISO PIN(PORT_C, 11, 6)
#define PIN_SENSOR_SPI_MOSI PIN(PORT_C, 12, 6)
#define PIN_SENSOR_CS_ACC  PIN(PORT_B, 0,  AF_NONE)
#define PIN_SENSOR_CS_GYRO PIN(PORT_B, 1,  AF_NONE)
#define PIN_SENSOR_INT_MAG  PIN(PORT_C, 6, AF_NONE)
#define PIN_SENSOR_INT_IMU1 PIN(PORT_C, 7, AF_NONE)
#define PIN_SENSOR_INT_IMU2 PIN(PORT_C, 8, AF_NONE)
#define PIN_SENSOR_INT_TEMP PIN(PORT_C, 9, AF_NONE)

/* ---- Power, status, expansion ------------------------------------------- */
#define PIN_VIN_SENSE      PIN(PORT_C, 2,  AF_NONE)   /* ADC123_IN3, divider ratio 0.4 */
#define PIN_PGOOD_3V3      PIN(PORT_D, 2,  AF_NONE)   /* TPS62162 PG, open drain */
#define PIN_LED_STATUS     PIN(PORT_B, 4,  AF_NONE)
#define PIN_LED_FAULT      PIN(PORT_B, 5,  AF_NONE)
#define PIN_EXP_GPIO1      PIN(PORT_C, 3,  AF_NONE)
#define PIN_EXP_GPIO2      PIN(PORT_A, 8,  AF_NONE)
#define PIN_EXP_GPIO3      PIN(PORT_A, 10, AF_NONE)

/* ---- Board constants ---------------------------------------------------- */
#define BOARD_HSE_HZ          16000000u   /* Y301 */
#define BOARD_LSE_HZ          32768u      /* Y302 (MCU), Y501 (RTC) */
#define BOARD_VIN_DIVIDER_NUM 2u          /* VIN_SENSE = VIN * 2/5 (R105/R106) */
#define BOARD_VIN_DIVIDER_DEN 5u

#endif /* BOARD_PINS_H */
