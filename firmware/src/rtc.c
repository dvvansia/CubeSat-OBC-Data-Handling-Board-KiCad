/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file rtc.c
 * @brief MCP7940N RTCC driver (I2C1, address 0x6F).
 *
 * Register map from Microchip MCP7940N datasheet DS20005010, Table 5-1 (register map):
 *   00h RTCSEC   bit7 ST (oscillator start)
 *   01h RTCMIN, 02h RTCHOUR (bit6 12/24, 0 = 24 h)
 *   03h RTCWKDAY bit5 OSCRUN, bit4 PWRFAIL, bit3 VBATEN, bits2:0 WKDAY (1..7)
 *   04h RTCDATE, 05h RTCMTH (bit5 LPYR, read only), 06h RTCYEAR (00..99)
 *   07h CONTROL  bit7 OUT, bit6 SQWEN, bit5 ALM1EN, bit4 ALM0EN, bit3 EXTOSC, bit2 CRSTRIM, bits1:0 SQWFS
 *   0Ah..0Fh ALM0 registers; 0Dh ALM0WKDAY bit7 ALMPOL, bits6:4 ALM0MSK, bit3 ALM0IF
 * The board uses the crystal Y501 (EXTOSC = 0) and the supercap C504 on VBAT (VBATEN = 1).
 *
 * STATUS: skeleton; BCD logic checked on the host. Not run on hardware.
 */
#include "obc.h"

#define REG_RTCSEC    0x00u
#define REG_RTCWKDAY  0x03u
#define REG_CONTROL   0x07u
#define REG_ALM0SEC   0x0Au
#define REG_ALM0WKDAY 0x0Du

#define BIT_ST        0x80u
#define BIT_OSCRUN    0x20u
#define BIT_PWRFAIL   0x10u
#define BIT_VBATEN    0x08u
#define BIT_ALM0EN    0x10u
#define BIT_ALMPOL    0x80u

uint8_t bcd_to_bin(uint8_t b) { return (uint8_t)((b >> 4) * 10u + (b & 0x0Fu)); }
uint8_t bin_to_bcd(uint8_t v) { return (uint8_t)(((v / 10u) << 4) | (v % 10u)); }

static port_status_t rd(uint8_t reg, uint8_t *d, size_t n) { return i2c_read_reg(I2C_BUS_RTC, RTC_I2C_ADDR, reg, d, n); }
static port_status_t wr(uint8_t reg, const uint8_t *d, size_t n) { return i2c_write_reg(I2C_BUS_RTC, RTC_I2C_ADDR, reg, d, n); }

port_status_t rtc_init(void)
{
    uint8_t sec, wk;
    port_status_t s = rd(REG_RTCSEC, &sec, 1);
    if (s != PORT_OK) return s;
    s = rd(REG_RTCWKDAY, &wk, 1);
    if (s != PORT_OK) return s;
    if (!(wk & BIT_VBATEN)) {                 /* enable battery switchover, keep the weekday */
        wk |= BIT_VBATEN;
        wk &= (uint8_t)~BIT_PWRFAIL;          /* PWRFAIL is cleared by writing 0 */
        if ((s = wr(REG_RTCWKDAY, &wk, 1)) != PORT_OK) return s;
    }
    uint8_t ctrl = 0x00u;                     /* EXTOSC = 0 (crystal), MFP as alarm output */
    if ((s = wr(REG_CONTROL, &ctrl, 1)) != PORT_OK) return s;
    if (!(sec & BIT_ST)) {                    /* start the oscillator */
        sec |= BIT_ST;
        if ((s = wr(REG_RTCSEC, &sec, 1)) != PORT_OK) return s;
    }
    /* OSCRUN should go high once the crystal runs; poll for up to 1 s (start-up time depends on
       the crystal, so the limit is a guess to be checked on the bench). */
    uint32_t t0 = port_millis();
    do {
        if ((s = rd(REG_RTCWKDAY, &wk, 1)) != PORT_OK) return s;
        if (wk & BIT_OSCRUN) return PORT_OK;
        port_delay_ms(10);
    } while (port_millis() - t0 < 1000u);
    return PORT_TIMEOUT;
}

port_status_t rtc_get(rtc_time_t *t)
{
    uint8_t r[7];
    port_status_t s = rd(REG_RTCSEC, r, sizeof r);
    if (s != PORT_OK) return s;
    t->sec   = bcd_to_bin(r[0] & 0x7Fu);
    t->min   = bcd_to_bin(r[1] & 0x7Fu);
    t->hour  = bcd_to_bin(r[2] & 0x3Fu);     /* 24-hour mode */
    t->wkday = r[3] & 0x07u;
    t->date  = bcd_to_bin(r[4] & 0x3Fu);
    t->month = bcd_to_bin(r[5] & 0x1Fu);
    t->year  = (uint16_t)(2000u + bcd_to_bin(r[6]));
    return PORT_OK;
}

port_status_t rtc_set(const rtc_time_t *t)
{
    /* DS20005010G Table 5-3 note 2: clear ST, wait for OSCRUN to clear, load, set ST again. */
    uint8_t zero = 0, wk;
    port_status_t s = wr(REG_RTCSEC, &zero, 1);
    if (s != PORT_OK) return s;
    uint32_t t0 = port_millis();
    do {
        if ((s = rd(REG_RTCWKDAY, &wk, 1)) != PORT_OK) return s;
        if (!(wk & BIT_OSCRUN)) break;
        port_delay_ms(1);
    } while (port_millis() - t0 < 100u);
    if (wk & BIT_OSCRUN) return PORT_TIMEOUT;
    uint8_t r[7] = {
        0,
        bin_to_bcd(t->min),
        bin_to_bcd(t->hour),                         /* bit6 = 0: 24-hour */
        (uint8_t)(BIT_VBATEN | (t->wkday & 0x07u)),
        bin_to_bcd(t->date),
        bin_to_bcd(t->month),
        bin_to_bcd((uint8_t)(t->year % 100u)),
    };
    if ((s = wr(REG_RTCSEC + 1u, &r[1], 6)) != PORT_OK) return s;
    uint8_t sec = (uint8_t)(BIT_ST | bin_to_bcd(t->sec));
    return wr(REG_RTCSEC, &sec, 1);
}

port_status_t rtc_power_fail(bool *failed)
{
    uint8_t wk;
    port_status_t s = rd(REG_RTCWKDAY, &wk, 1);
    if (s == PORT_OK) *failed = (wk & BIT_PWRFAIL) != 0;
    return s;
}

port_status_t rtc_set_alarm0_seconds_match(uint8_t sec)
{
    uint8_t v = bin_to_bcd(sec);
    port_status_t s = wr(REG_ALM0SEC, &v, 1);
    if (s != PORT_OK) return s;
    /* ALMPOL = 0: MFP goes low on match (open-drain, R504 pull-up, active-low RTC_INT).
       ALM0MSK = 000: seconds match. ALM0IF cleared. */
    uint8_t wk = 0x00u;
    if ((s = wr(REG_ALM0WKDAY, &wk, 1)) != PORT_OK) return s;
    uint8_t ctrl = BIT_ALM0EN;
    return wr(REG_CONTROL, &ctrl, 1);
}
