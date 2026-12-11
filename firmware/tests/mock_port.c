/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file mock_port.c
 * @brief Host mock of port.h: a simulated CY15B104Q on SPI2 and a simulated MCP7940N register
 *        file on I2C1, plus a log of every SPI byte. Used only by test_drivers.c on a PC.
 */
#include "port.h"
#include <string.h>
#include <stdio.h>

/* ---------------- GPIO ---------------- */
static bool gpio_state[5][16];
void port_gpio_output(pin_t p, bool h) { gpio_state[p.port][p.pin] = h; }
void port_gpio_input(pin_t p, bool pu) { (void)p; (void)pu; }
void port_gpio_alt(pin_t p, bool od) { (void)p; (void)od; }
void port_gpio_write(pin_t p, bool h);
bool port_gpio_read(pin_t p) { return gpio_state[p.port][p.pin]; }
void mock_gpio_set(pin_t p, bool h) { gpio_state[p.port][p.pin] = h; }

/* ---------------- F-RAM model ---------------- */
uint8_t  fram_mem[512 * 1024];
static int      fr_state;           /* 0 idle, 1 got opcode */
static uint8_t  fr_op;
static int      fr_addr_bytes;
static uint32_t fr_addr;
static int      fr_id_idx;
bool            fram_wel;
int             fram_writes_without_wel;
static const uint8_t ID[9] = { 0x7F, 0x7F, 0x7F, 0x7F, 0x7F, 0x7F, 0xC2, 0x26, 0x08 };

void port_gpio_write(pin_t p, bool h)
{
    bool was = gpio_state[p.port][p.pin];
    gpio_state[p.port][p.pin] = h;
    if (p.port == PIN_FRAM_CS.port && p.pin == PIN_FRAM_CS.pin) {
        if (!was && h) {            /* CS rising edge ends the command */
            if (fr_state && fr_op == 0x02) fram_wel = false;
            if (fr_state && fr_op == 0x04) fram_wel = false;
            fr_state = 0;
        }
        if (was && !h) { fr_state = 0; fr_addr_bytes = 0; fr_addr = 0; fr_id_idx = 0; }
    }
}

static uint8_t fram_byte(uint8_t in)
{
    if (!fr_state) {
        fr_op = in; fr_state = 1;
        if (in == 0x06) fram_wel = true;
        return 0xFF;
    }
    switch (fr_op) {
    case 0x9F: return fr_id_idx < 9 ? ID[fr_id_idx++] : 0x00;
    case 0x03: case 0x02:
        if (fr_addr_bytes < 3) { fr_addr = (fr_addr << 8) | in; fr_addr_bytes++; return 0xFF; }
        {
            uint32_t a = fr_addr & 0x7FFFFu;    /* 19-bit address, upper bits don't care */
            fr_addr++;
            if (fr_op == 0x03) return fram_mem[a];
            if (!fram_wel) { fram_writes_without_wel++; return 0xFF; }
            fram_mem[a] = in;
            return 0xFF;
        }
    default: return 0xFF;
    }
}

port_status_t port_spi_init(spi_bus_t b, uint32_t hz) { (void)b; (void)hz; return PORT_OK; }
port_status_t port_spi_xfer(spi_bus_t bus, const uint8_t *tx, uint8_t *rx, size_t n)
{
    for (size_t i = 0; i < n; i++) {
        uint8_t o = tx ? tx[i] : 0xFF;
        uint8_t r = 0xFF;
        if (bus == SPI_BUS_FRAM && !port_gpio_read(PIN_FRAM_CS)) r = fram_byte(o);
        if (rx) rx[i] = r;
    }
    return PORT_OK;
}

/* ---------------- MCP7940N model ---------------- */
uint8_t rtc_regs[0x60];
static uint8_t rtc_ptr;
port_status_t port_i2c_init(i2c_bus_t b, uint32_t hz) { (void)b; (void)hz; return PORT_OK; }
static void rtc_update_oscrun(void)
{
    if (rtc_regs[0] & 0x80) rtc_regs[3] |= 0x20; else rtc_regs[3] &= (uint8_t)~0x20;
}
port_status_t port_i2c_write(i2c_bus_t bus, uint8_t addr, const uint8_t *d, size_t n)
{
    if (bus != I2C_BUS_RTC || addr != 0x6F) return PORT_NACK;
    rtc_ptr = d[0];
    for (size_t i = 1; i < n; i++) {
        uint8_t r = rtc_ptr++;
        uint8_t v = d[i];
        if (r == 3) v = (uint8_t)((v & ~0x20) | (rtc_regs[3] & 0x20));  /* OSCRUN read only */
        rtc_regs[r] = v;
    }
    rtc_update_oscrun();
    return PORT_OK;
}
port_status_t port_i2c_write_read(i2c_bus_t bus, uint8_t addr, const uint8_t *w, size_t wn, uint8_t *r, size_t rn)
{
    if (bus != I2C_BUS_RTC || addr != 0x6F || wn != 1) return PORT_NACK;
    rtc_ptr = w[0];
    for (size_t i = 0; i < rn; i++) r[i] = rtc_regs[rtc_ptr++];
    return PORT_OK;
}

/* ---------------- rest ---------------- */
port_status_t port_uart_init(uart_id_t u, uint32_t b) { (void)u; (void)b; return PORT_OK; }
port_status_t port_uart_write(uart_id_t u, const uint8_t *d, size_t n) { (void)u; fwrite(d, 1, n, stdout); return PORT_OK; }
size_t port_uart_read(uart_id_t u, uint8_t *d, size_t m) { (void)u; (void)d; (void)m; return 0; }
can_timing_t last_can_timing;
port_status_t port_can_init(const can_timing_t *t, bool lb) { (void)lb; last_can_timing = *t; return PORT_OK; }
port_status_t port_can_send(const can_frame_t *f) { (void)f; return PORT_OK; }
bool port_can_receive(can_frame_t *f) { (void)f; return false; }
uint16_t mock_adc;
uint16_t port_adc_read(pin_t p) { (void)p; return mock_adc; }
uint32_t port_vdda_mv(void) { return 3300; }
bool port_clock_ok(void) { return true; }
static uint32_t ms;
uint32_t port_millis(void) { return ms++; }
void port_delay_ms(uint32_t d) { ms += d; }
