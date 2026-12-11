/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file i2c.c
 * @brief I2C1 (RTC only, 4.7 k pull-ups R502/R503) and I2C2 (sensor bus, pull-ups on the sensor
 *        boards; R801/R802 footprints DNP). Pins open drain, AF4.
 * STATUS: skeleton. Not run on hardware.
 */
#include "obc.h"
#include <string.h>

port_status_t i2c_buses_init(void)
{
    port_gpio_alt(PIN_RTC_SCL, true);    port_gpio_alt(PIN_RTC_SDA, true);
    port_gpio_alt(PIN_SENSOR_SCL, true); port_gpio_alt(PIN_SENSOR_SDA, true);
    port_status_t s = port_i2c_init(I2C_BUS_RTC, I2C_HZ_RTC);
    if (s == PORT_OK) s = port_i2c_init(I2C_BUS_SENSOR, I2C_HZ_SENSOR);
    return s;
}

port_status_t i2c_read_reg(i2c_bus_t bus, uint8_t addr, uint8_t reg, uint8_t *d, size_t n)
{
    return port_i2c_write_read(bus, addr, &reg, 1, d, n);
}

port_status_t i2c_write_reg(i2c_bus_t bus, uint8_t addr, uint8_t reg, const uint8_t *d, size_t n)
{
    uint8_t buf[1 + 32];
    if (n > 32) return PORT_ERR;
    buf[0] = reg;
    memcpy(&buf[1], d, n);
    return port_i2c_write(bus, addr, buf, n + 1);
}
