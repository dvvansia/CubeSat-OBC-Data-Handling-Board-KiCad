/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file can.c
 * @brief bxCAN (CAN1) at 500 kbit/s through the TCAN332 transceiver.
 *
 * Bit timing (Engineering_Calculations.md section 5): PCLK1 = 80 MHz, prescaler 10 -> 8 MHz,
 * 16 time quanta = 1 sync + 13 (TS1) + 2 (TS2) -> 500 kbit/s, sample point 14/16 = 87.5 %, SJW 1.
 * The bxCAN register fields hold value - 1 (BRP = 9, TS1 = 12, TS2 = 1); the port layer does that.
 * The TCAN332 has no standby pin: the transceiver is always active when powered.
 *
 * STATUS: skeleton. Loopback self-test planned (Test plan T-CAN-01). Not run on hardware.
 */
#include "obc.h"
#include <string.h>

const can_timing_t CAN_TIMING_500K = { .prescaler = 10, .ts1 = 13, .ts2 = 2, .sjw = 1 };

port_status_t can_init(bool loopback)
{
    port_gpio_alt(PIN_CAN_RX, false);
    port_gpio_alt(PIN_CAN_TX, false);
    return port_can_init(&CAN_TIMING_500K, loopback);
}

port_status_t can_send(uint32_t id, const uint8_t *d, uint8_t len)
{
    if (len > 8) return PORT_ERR;
    can_frame_t f = { .id = id, .ext = id > 0x7FFu, .dlc = len };
    memcpy(f.data, d, len);
    return port_can_send(&f);
}

bool can_poll(can_frame_t *f) { return port_can_receive(f); }
