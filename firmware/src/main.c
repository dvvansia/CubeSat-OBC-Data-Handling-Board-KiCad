/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file main.c
 * @brief CubeSat OBC firmware skeleton: bring-up self test and main loop.
 *
 * Clock plan (Engineering_Calculations.md): HSE 16 MHz -> PLL -> SYSCLK 80 MHz, PCLK1/2 80 MHz;
 * PLLSAI1 -> 48 MHz USB; LSE 32.768 kHz (LSEDRV medium-high) for the internal RTC/LPUART.
 * System clock set-up is done by the port layer (target/Src/port_stm32l4.c) on first use.
 *
 * STATUS: skeleton. Compiles and links for the STM32L476RG in STM32CubeIDE 2.3.0; not run on hardware. The self test prints a
 * line per peripheral; those lines are what the bring-up test plan records as evidence.
 */
#include "obc.h"

static void report(const char *what, port_status_t s)
{
    uart_printf(UART_DEBUG, "%-10s %s\r\n", what, s == PORT_OK ? "OK" : "FAIL");
    if (s != PORT_OK) led_fault(true);
}

int main(void)
{
    board_gpio_init();
    uart_init_all();
    uart_printf(UART_DEBUG, "\r\nCubeSat OBC bring-up (skeleton firmware)\r\n");
    report("HSE/PLL", port_clock_ok() ? PORT_OK : PORT_ERR);
    uart_printf(UART_DEBUG, "PGOOD %d  VIN %lu mV\r\n", power_good(), (unsigned long)vin_millivolts());

    report("SPI", spi_buses_init());
    report("I2C", i2c_buses_init());
    report("F-RAM ID", fram_init());
    report("RTC", rtc_init());
    report("CAN lb", can_init(true));          /* loopback first; normal mode after the test */

    if (card_present()) {
        sd_type_t t;
        report("microSD", sd_init(&t));
    } else {
        uart_printf(UART_DEBUG, "microSD    no card\r\n");
    }
    report("USB", usb_init());

    uint32_t last = 0;
    for (;;) {
        usb_task();
        can_frame_t f;
        while (can_poll(&f)) {
            /* TODO: command dispatcher */
        }
        if (port_millis() - last >= 1000u) {
            last = port_millis();
            port_gpio_write(PIN_LED_STATUS, !port_gpio_read(PIN_LED_STATUS));
        }
    }
}
