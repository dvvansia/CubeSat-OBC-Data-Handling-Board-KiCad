/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file fram.c
 * @brief CY15B104Q 4-Mbit SPI F-RAM driver (SPI2).
 *
 * Opcodes and device ID from Infineon CY15B104Q datasheet 001-94240 Rev *E, Table 1 and Table 6:
 *   WREN 06h, WRDI 04h, RDSR 05h, WRSR 01h, READ 03h, FSTRD 0Bh, WRITE 02h, SLEEP B9h, RDID 9Fh.
 *   Address: 3 bytes, upper 5 bits don't care (19-bit address).
 *   Device ID (9 bytes): 7F 7F 7F 7F 7F 7F C2 26 08.
 * F-RAM writes complete at bus speed: no busy polling. WEL is cleared after every WRITE, so WREN
 * is sent before each write.
 *
 * STATUS: skeleton; logic checked on the host with tests/test_drivers.c. Not run on hardware.
 */
#include "obc.h"
#include <string.h>

#define OP_WREN  0x06u
#define OP_WRDI  0x04u
#define OP_RDSR  0x05u
#define OP_WRSR  0x01u
#define OP_READ  0x03u
#define OP_WRITE 0x02u
#define OP_SLEEP 0xB9u
#define OP_RDID  0x9Fu

static const uint8_t FRAM_ID[9] = { 0x7F, 0x7F, 0x7F, 0x7F, 0x7F, 0x7F, 0xC2, 0x26, 0x08 };

static void cs(bool active) { port_gpio_write(PIN_FRAM_CS, !active); }

static port_status_t cmd(uint8_t op)
{
    cs(true);
    port_status_t s = port_spi_xfer(SPI_BUS_FRAM, &op, NULL, 1);
    cs(false);
    return s;
}

static port_status_t hdr(uint8_t op, uint32_t addr)
{
    uint8_t h[4] = { op, (uint8_t)(addr >> 16), (uint8_t)(addr >> 8), (uint8_t)addr };
    return port_spi_xfer(SPI_BUS_FRAM, h, NULL, sizeof h);
}

port_status_t fram_read_id(uint8_t id[9])
{
    uint8_t op = OP_RDID;
    cs(true);
    port_status_t s = port_spi_xfer(SPI_BUS_FRAM, &op, NULL, 1);
    if (s == PORT_OK) s = port_spi_xfer(SPI_BUS_FRAM, NULL, id, 9);
    cs(false);
    return s;
}

port_status_t fram_init(void)
{
    port_gpio_output(PIN_FRAM_CS, true);     /* deselected */
    port_gpio_output(PIN_FRAM_HOLD, true);   /* HOLD inactive */
    port_gpio_output(PIN_FRAM_WP, true);     /* status register writable; BP bits left at 0 */
    uint8_t id[9];
    port_status_t s = fram_read_id(id);
    if (s != PORT_OK) return s;
    return memcmp(id, FRAM_ID, sizeof id) == 0 ? PORT_OK : PORT_ERR;
}

port_status_t fram_read(uint32_t addr, uint8_t *d, size_t n)
{
    if (addr >= FRAM_SIZE_BYTES || n > FRAM_SIZE_BYTES - addr) return PORT_ERR;
    cs(true);
    port_status_t s = hdr(OP_READ, addr);
    if (s == PORT_OK && n) s = port_spi_xfer(SPI_BUS_FRAM, NULL, d, n);
    cs(false);
    return s;
}

port_status_t fram_write(uint32_t addr, const uint8_t *d, size_t n)
{
    if (addr >= FRAM_SIZE_BYTES || n > FRAM_SIZE_BYTES - addr) return PORT_ERR;
    port_status_t s = cmd(OP_WREN);
    if (s != PORT_OK) return s;
    cs(true);
    s = hdr(OP_WRITE, addr);
    if (s == PORT_OK && n) s = port_spi_xfer(SPI_BUS_FRAM, d, NULL, n);
    cs(false);
    return s;
}

port_status_t fram_sleep(void) { return cmd(OP_SLEEP); }
