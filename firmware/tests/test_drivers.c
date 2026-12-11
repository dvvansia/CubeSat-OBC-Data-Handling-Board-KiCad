/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file test_drivers.c
 * @brief Host unit tests for the driver logic against mock_port.c. Proves the code builds and
 *        follows the datasheet command sequences as modelled; it does NOT prove the hardware works.
 */
#include "obc.h"
#include <stdio.h>
#include <string.h>

extern uint8_t fram_mem[];
extern bool fram_wel;
extern int fram_writes_without_wel;
extern uint8_t rtc_regs[];
extern can_timing_t last_can_timing;
extern uint16_t mock_adc;
void mock_gpio_set(pin_t p, bool h);

static int fails, checks;
#define CHECK(c) do { checks++; if (!(c)) { fails++; printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); } } while (0)

static void test_fram(void)
{
    CHECK(fram_init() == PORT_OK);
    uint8_t w[300], r[300];
    for (int i = 0; i < 300; i++) w[i] = (uint8_t)(i * 7 + 3);
    CHECK(fram_write(0x7FF00, w, 256) == PORT_OK);           /* last 256 bytes */
    CHECK(fram_wel == false);                                 /* WEL cleared after WRITE */
    CHECK(fram_read(0x7FF00, r, 256) == PORT_OK);
    CHECK(memcmp(w, r, 256) == 0);
    CHECK(fram_write(0x7FF01, w, 256) == PORT_ERR);           /* past the end */
    CHECK(fram_write(0x00010, w, 300) == PORT_OK);
    CHECK(fram_write(0x00400, w + 1, 5) == PORT_OK);          /* second write needs its own WREN */
    CHECK(fram_read(0x00400, r, 5) == PORT_OK && memcmp(r, w + 1, 5) == 0);
    CHECK(fram_writes_without_wel == 0);
}

static void test_rtc(void)
{
    for (int v = 0; v < 100; v++) CHECK(bcd_to_bin(bin_to_bcd((uint8_t)v)) == v);
    CHECK(bin_to_bcd(59) == 0x59);
    CHECK(rtc_init() == PORT_OK);
    CHECK(rtc_regs[0] & 0x80);                 /* ST set */
    CHECK(rtc_regs[3] & 0x08);                 /* VBATEN set */
    CHECK((rtc_regs[7] & 0x08) == 0);          /* EXTOSC = 0, crystal */
    rtc_time_t t = { 45, 30, 23, 5, 31, 12, 2026 }, g;
    CHECK(rtc_set(&t) == PORT_OK);
    CHECK(rtc_regs[0] == (0x80 | 0x45));
    CHECK(rtc_regs[2] == 0x23 && (rtc_regs[2] & 0x40) == 0);  /* 24 h mode */
    CHECK(rtc_regs[6] == 0x26);
    CHECK(rtc_get(&g) == PORT_OK);
    CHECK(memcmp(&t, &g, sizeof t) == 0);
    bool pf = true;
    CHECK(rtc_power_fail(&pf) == PORT_OK && pf == false);
    rtc_regs[3] |= 0x10;
    CHECK(rtc_power_fail(&pf) == PORT_OK && pf == true);
    CHECK(rtc_set_alarm0_seconds_match(30) == PORT_OK);
    CHECK(rtc_regs[0x0A] == 0x30 && rtc_regs[0x0D] == 0x00 && rtc_regs[7] == 0x10);
}

static void test_can_gpio(void)
{
    CHECK(can_init(true) == PORT_OK);
    uint32_t pclk = 80000000u;
    uint32_t tq = 1u + last_can_timing.ts1 + last_can_timing.ts2;
    CHECK(pclk / last_can_timing.prescaler / tq == 500000u);
    CHECK((1u + last_can_timing.ts1) * 1000u / tq == 875u);  /* 87.5 % sample point */
    mock_gpio_set(PIN_CARD_DETECT, false);
    CHECK(card_present());
    mock_gpio_set(PIN_CARD_DETECT, true);
    CHECK(!card_present());
    mock_adc = 2482;                                          /* 2.0 V at the pin */
    uint32_t mv = vin_millivolts();
    CHECK(mv > 4990 && mv < 5010);
}

int main(void)
{
    test_fram();
    test_rtc();
    test_can_gpio();
    printf("%d checks, %d failed\n", checks, fails);
    return fails ? 1 : 0;
}
