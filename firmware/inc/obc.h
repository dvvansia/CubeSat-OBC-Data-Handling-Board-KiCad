/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file obc.h
 * @brief Public interface of the OBC firmware skeleton modules.
 *
 * STATUS: skeleton. Host-side logic tests only (tests/). Not run on hardware.
 */
#ifndef OBC_H
#define OBC_H

#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include "port.h"

/* ------------------------------------------------------------------ gpio.c */
void     board_gpio_init(void);
void     led_status(bool on);
void     led_fault(bool on);
bool     power_good(void);
bool     card_present(void);
uint32_t vin_millivolts(void);

/* ------------------------------------------------------------------ spi.c */
#define SPI_HZ_SD_INIT   400000u      /* SD card identification mode, <= 400 kHz */
#define SPI_HZ_SD        10000000u    /* card allows 25 MHz; 10 MHz (80/8) until SPI1 signal integrity is measured: ~50-70 mm traces, see PCB_Stackup_and_Rules.md */
#define SPI_HZ_FRAM      20000000u    /* STM32L476 SPI master limit 24 MHz (DS10198); F-RAM allows 40 MHz */
#define SPI_HZ_SENSOR    10000000u    /* BMI088 limit 10 MHz */
port_status_t spi_buses_init(void);

/* ------------------------------------------------------------------ i2c.c */
#define I2C_HZ_RTC       400000u      /* MCP7940N fast mode */
#define I2C_HZ_SENSOR    400000u
port_status_t i2c_buses_init(void);
port_status_t i2c_read_reg(i2c_bus_t bus, uint8_t addr, uint8_t reg, uint8_t *d, size_t n);
port_status_t i2c_write_reg(i2c_bus_t bus, uint8_t addr, uint8_t reg, const uint8_t *d, size_t n);

/* ------------------------------------------------------------------ fram.c */
#define FRAM_SIZE_BYTES  (512u * 1024u)   /* CY15B104Q: 4 Mbit, 19-bit address */
port_status_t fram_init(void);                       /* reads and checks the device ID */
port_status_t fram_read_id(uint8_t id[9]);
port_status_t fram_read(uint32_t addr, uint8_t *d, size_t n);
port_status_t fram_write(uint32_t addr, const uint8_t *d, size_t n);
port_status_t fram_sleep(void);

/* ------------------------------------------------------------------ sdcard.c */
typedef enum { SD_NONE = 0, SD_V1, SD_V2_SC, SD_V2_HC } sd_type_t;
port_status_t sd_init(sd_type_t *type);
port_status_t sd_read_block(uint32_t lba, uint8_t buf[512]);
port_status_t sd_write_block(uint32_t lba, const uint8_t buf[512]);

/* ------------------------------------------------------------------ rtc.c */
#define RTC_I2C_ADDR     0x6Fu        /* MCP7940N RTCC, 7-bit (1101111b) */
typedef struct { uint8_t sec, min, hour, wkday, date, month; uint16_t year; } rtc_time_t;
port_status_t rtc_init(void);                        /* starts the oscillator, enables VBAT switchover */
port_status_t rtc_get(rtc_time_t *t);
port_status_t rtc_set(const rtc_time_t *t);
port_status_t rtc_power_fail(bool *failed);          /* PWRFAIL flag: main supply was lost */
port_status_t rtc_set_alarm0_seconds_match(uint8_t sec);
uint8_t bcd_to_bin(uint8_t b);
uint8_t bin_to_bcd(uint8_t v);

/* ------------------------------------------------------------------ can.c */
#define CAN_BITRATE      500000u
port_status_t can_init(bool loopback);
port_status_t can_send(uint32_t id, const uint8_t *d, uint8_t len);
bool          can_poll(can_frame_t *f);
extern const can_timing_t CAN_TIMING_500K;

/* ------------------------------------------------------------------ uart.c */
port_status_t uart_init_all(void);
void          uart_printf(uart_id_t u, const char *fmt, ...);

/* ------------------------------------------------------------------ usb.c */
bool          usb_vbus_present(void);
port_status_t usb_init(void);
void          usb_task(void);

#endif /* OBC_H */
