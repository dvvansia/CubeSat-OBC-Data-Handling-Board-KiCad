/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file uart.c
 * @brief USART2 (J604 main/telemetry UART), USART3 (J702 debug), LPUART1 (J901 expansion).
 * STATUS: skeleton. Not run on hardware.
 */
#include "obc.h"
#include <stdarg.h>
#include <stdio.h>

port_status_t uart_init_all(void)
{
    port_gpio_alt(PIN_UART_TX, false);     port_gpio_alt(PIN_UART_RX, false);
    port_gpio_alt(PIN_DBG_UART_TX, false); port_gpio_alt(PIN_DBG_UART_RX, false);
    port_gpio_alt(PIN_EXP_UART_TX, false); port_gpio_alt(PIN_EXP_UART_RX, false);
    port_status_t s = port_uart_init(UART_MAIN, 115200u);
    if (s == PORT_OK) s = port_uart_init(UART_DEBUG, 115200u);
    if (s == PORT_OK) s = port_uart_init(UART_EXP, 115200u);
    return s;
}

void uart_printf(uart_id_t u, const char *fmt, ...)
{
    char buf[128];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    if (n > 0) port_uart_write(u, (const uint8_t *)buf, (size_t)(n < (int)sizeof buf ? n : (int)sizeof buf - 1));
}
