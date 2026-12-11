/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file port.h
 * @brief Thin hardware port layer. The drivers in src/ only call these functions, so they can be
 *        built on a PC against the mock in tests/ and on the target against port_stm32l4.c
 *        (target/Src/port_stm32l4.c, on the STM32L4 HAL).
 *
 * STATUS: target implementation compiles with STM32CubeIDE's GNU Arm toolchain; not run on hardware.
 */
#ifndef PORT_H
#define PORT_H

#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include "board_pins.h"

typedef enum { PORT_OK = 0, PORT_ERR = -1, PORT_TIMEOUT = -2, PORT_NACK = -3 } port_status_t;

typedef enum { SPI_BUS_SD = 1, SPI_BUS_FRAM = 2, SPI_BUS_SENSOR = 3 } spi_bus_t;
typedef enum { I2C_BUS_RTC = 1, I2C_BUS_SENSOR = 2 } i2c_bus_t;
typedef enum { UART_MAIN = 2, UART_DEBUG = 3, UART_EXP = 101 } uart_id_t;

/* GPIO */
void port_gpio_output(pin_t p, bool initial_high);
void port_gpio_input(pin_t p, bool pull_up);
void port_gpio_alt(pin_t p, bool open_drain);
void port_gpio_write(pin_t p, bool high);
bool port_gpio_read(pin_t p);

/* SPI (mode 0, MSB first). hz is the requested maximum clock. */
port_status_t port_spi_init(spi_bus_t bus, uint32_t hz);
port_status_t port_spi_xfer(spi_bus_t bus, const uint8_t *tx, uint8_t *rx, size_t len);

/* I2C, 7-bit address */
port_status_t port_i2c_init(i2c_bus_t bus, uint32_t hz);
port_status_t port_i2c_write(i2c_bus_t bus, uint8_t addr, const uint8_t *d, size_t n);
port_status_t port_i2c_write_read(i2c_bus_t bus, uint8_t addr, const uint8_t *w, size_t wn,
                                  uint8_t *r, size_t rn);

/* UART */
port_status_t port_uart_init(uart_id_t u, uint32_t baud);
port_status_t port_uart_write(uart_id_t u, const uint8_t *d, size_t n);
size_t        port_uart_read(uart_id_t u, uint8_t *d, size_t max);

/* CAN (bxCAN). Bit timing is passed in, see can.c for the 500 kbit/s values. */
typedef struct { uint16_t prescaler; uint8_t ts1; uint8_t ts2; uint8_t sjw; } can_timing_t;
typedef struct { uint32_t id; bool ext; uint8_t dlc; uint8_t data[8]; } can_frame_t;
port_status_t port_can_init(const can_timing_t *t, bool loopback);
port_status_t port_can_send(const can_frame_t *f);
bool          port_can_receive(can_frame_t *f);

/* ADC, returns raw 12-bit code */
uint16_t port_adc_read(pin_t p);
uint32_t port_vdda_mv(void);

/* start-up: true when HSE + PLL came up (false = still on the 4 MHz MSI reset clock) */
bool port_clock_ok(void);

/* time */
uint32_t port_millis(void);
void     port_delay_ms(uint32_t ms);

#endif /* PORT_H */
