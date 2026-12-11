/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file gpio.c
 * @brief Board GPIO: LEDs, power-good, card detect, VIN monitor.
 *
 * LEDs: GPIO -> 1 k -> LED -> GND, active high (~1.1 mA).
 * PGOOD_3V3: TPS62162 PG open drain, R104 100 k pull-up: high = output in regulation.
 * CARD_DETECT: J401 switch to GND, R411 pull-up: low = card present.
 * VIN_SENSE: VIN x 0.4 (R105 15 k / R106 10 k) on ADC123_IN3.
 *
 * STATUS: skeleton. Not run on hardware.
 */
#include "obc.h"

void board_gpio_init(void)
{
    port_gpio_output(PIN_LED_STATUS, false);
    port_gpio_output(PIN_LED_FAULT, false);
    port_gpio_input(PIN_PGOOD_3V3, false);     /* external pull-up */
    port_gpio_input(PIN_CARD_DETECT, false);   /* external pull-up */
    port_gpio_input(PIN_RTC_INT, false);       /* external pull-up R504 */
    port_gpio_input(PIN_SENSOR_INT_MAG, false);
    port_gpio_input(PIN_SENSOR_INT_IMU1, false);
    port_gpio_input(PIN_SENSOR_INT_IMU2, false);
    port_gpio_input(PIN_SENSOR_INT_TEMP, false);
    port_gpio_output(PIN_SENSOR_CS_ACC, true);
    port_gpio_output(PIN_SENSOR_CS_GYRO, true);
    port_gpio_output(PIN_SD_CS, true);
}

void led_status(bool on) { port_gpio_write(PIN_LED_STATUS, on); }
void led_fault(bool on)  { port_gpio_write(PIN_LED_FAULT, on); }
bool power_good(void)    { return port_gpio_read(PIN_PGOOD_3V3); }
bool card_present(void)  { return !port_gpio_read(PIN_CARD_DETECT); }

uint32_t vin_millivolts(void)
{
    uint32_t code = port_adc_read(PIN_VIN_SENSE);           /* 12-bit */
    uint32_t mv_pin = code * port_vdda_mv() / 4095u;
    return mv_pin * BOARD_VIN_DIVIDER_DEN / BOARD_VIN_DIVIDER_NUM;
}
