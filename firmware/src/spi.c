/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file spi.c
 * @brief SPI bus set-up. SPI1 microSD, SPI2 F-RAM, SPI3 external sensors (mode 0, MSB first).
 * Clock limits: see Engineering_Calculations.md section 4.
 * STATUS: skeleton. Not run on hardware.
 */
#include "obc.h"

port_status_t spi_buses_init(void)
{
    port_gpio_alt(PIN_SD_SCK, false);   port_gpio_alt(PIN_SD_MISO, false);   port_gpio_alt(PIN_SD_MOSI, false);
    port_gpio_alt(PIN_FRAM_SCK, false); port_gpio_alt(PIN_FRAM_MISO, false); port_gpio_alt(PIN_FRAM_MOSI, false);
    port_gpio_alt(PIN_SENSOR_SPI_SCK, false); port_gpio_alt(PIN_SENSOR_SPI_MISO, false);
    port_gpio_alt(PIN_SENSOR_SPI_MOSI, false);
    port_status_t s = port_spi_init(SPI_BUS_SD, SPI_HZ_SD_INIT);
    if (s == PORT_OK) s = port_spi_init(SPI_BUS_FRAM, SPI_HZ_FRAM);
    if (s == PORT_OK) s = port_spi_init(SPI_BUS_SENSOR, SPI_HZ_SENSOR);
    return s;
}
