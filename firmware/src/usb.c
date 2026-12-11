/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file usb.c
 * @brief USB FS device: VBUS sensing and stack hook.
 *
 * Hardware: USB-C (J603) UFP with 5.1 k Rd on CC1/CC2; USB_VBUS only feeds the R604/R605
 * divider (22 k / 33 k -> 3.0 V at 5 V) on PA9, so the board never back-powers VBUS and USB
 * does not power the board. 48 MHz from PLLSAI1 (HSE 16 MHz / M 2 x N 12 / Q 2); the L476 has
 * no HSI48.
 *
 * The USB device class (CDC-ACM for a console, or MSC for the microSD) is not written yet:
 * plan is TinyUSB or the ST USB Device library on top of the OTG_FS peripheral.
 *
 * STATUS: skeleton. Not run on hardware.
 */
#include "obc.h"

bool usb_vbus_present(void) { return port_gpio_read(PIN_USB_VBUS_SENSE); }

port_status_t usb_init(void)
{
    port_gpio_input(PIN_USB_VBUS_SENSE, false);   /* external divider, no pull */
    port_gpio_alt(PIN_USB_DM, false);
    port_gpio_alt(PIN_USB_DP, false);
    /* TODO: enable PLLSAI1 48 MHz, VDDUSB valid (PWR_CR2.USV), start the device stack. */
    return PORT_OK;
}

void usb_task(void)
{
    /* TODO: call the USB stack's task function (e.g. tud_task()). */
}
