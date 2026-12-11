/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file sdcard.c
 * @brief microSD in SPI mode (SPI1, software CS on PA4, card detect on PC13).
 *
 * Command flow from the SD Association "Physical Layer Simplified Specification" (SPI mode):
 *   >= 74 clocks with CS high at <= 400 kHz, CMD0 (R1 = 0x01), CMD8 0x1AA (v2 cards echo 0x1AA),
 *   ACMD41 (HCS for v2) until R1 = 0x00, CMD58 reads OCR (CCS bit 30 = block addressing),
 *   then raise the clock. Single-block CMD17 read (token FEh), CMD24 write (data response xxx0 0101).
 * CRC is only required for CMD0 and CMD8 in SPI mode.
 *
 * STATUS: skeleton. Host logic test only. A FAT layer (e.g. FatFs) would sit on top of the
 * block functions. Not run with a card.
 */
#include "obc.h"

static sd_type_t s_type = SD_NONE;

static void cs(bool active) { port_gpio_write(PIN_SD_CS, !active); }

static uint8_t xchg(uint8_t b)
{
    uint8_t r = 0xFF;
    port_spi_xfer(SPI_BUS_SD, &b, &r, 1);
    return r;
}

static bool wait_ready(uint32_t ms)
{
    uint32_t t0 = port_millis();
    do {
        if (xchg(0xFF) == 0xFF) return true;
    } while (port_millis() - t0 < ms);
    return false;
}

static uint8_t send_cmd(uint8_t cmd, uint32_t arg)
{
    if (cmd & 0x80u) {                         /* ACMD: CMD55 first */
        cmd &= 0x7Fu;
        uint8_t r = send_cmd(55, 0);
        if (r > 1) return r;
    }
    cs(false); xchg(0xFF); cs(true); xchg(0xFF);
    if (cmd != 0 && !wait_ready(500)) return 0xFF;
    uint8_t crc = 0x01u;
    if (cmd == 0) crc = 0x95u;                 /* CMD0 arg 0 */
    if (cmd == 8) crc = 0x87u;                 /* CMD8 arg 0x1AA */
    uint8_t f[6] = { (uint8_t)(0x40u | cmd), (uint8_t)(arg >> 24), (uint8_t)(arg >> 16),
                     (uint8_t)(arg >> 8), (uint8_t)arg, crc };
    port_spi_xfer(SPI_BUS_SD, f, NULL, sizeof f);
    uint8_t r;
    for (int i = 0; i < 10; i++) {             /* response within 8 bytes (NCR) */
        r = xchg(0xFF);
        if (!(r & 0x80u)) break;
    }
    return r;
}

port_status_t sd_init(sd_type_t *type)
{
    s_type = SD_NONE;
    if (type) *type = SD_NONE;
    if (!card_present()) return PORT_ERR;
    port_spi_init(SPI_BUS_SD, SPI_HZ_SD_INIT);
    cs(false);
    for (int i = 0; i < 10; i++) xchg(0xFF);   /* 80 clocks */
    if (send_cmd(0, 0) != 0x01) { cs(false); return PORT_ERR; }
    uint32_t t0 = port_millis();
    sd_type_t t = SD_NONE;
    if (send_cmd(8, 0x1AAu) == 0x01) {
        uint8_t r7[4];
        for (int i = 0; i < 4; i++) r7[i] = xchg(0xFF);
        if (r7[2] == 0x01 && r7[3] == 0xAA) {
            while (port_millis() - t0 < 1000u && send_cmd(0x80u | 41, 1u << 30) != 0) { }
            if (port_millis() - t0 < 1000u && send_cmd(58, 0) == 0) {
                uint8_t ocr[4];
                for (int i = 0; i < 4; i++) ocr[i] = xchg(0xFF);
                t = (ocr[0] & 0x40u) ? SD_V2_HC : SD_V2_SC;
            }
        }
    } else {
        while (port_millis() - t0 < 1000u && send_cmd(0x80u | 41, 0) != 0) { }
        if (port_millis() - t0 < 1000u && send_cmd(16, 512) == 0) t = SD_V1;
    }
    cs(false);
    xchg(0xFF);
    if (t == SD_NONE) return PORT_TIMEOUT;
    port_spi_init(SPI_BUS_SD, SPI_HZ_SD);
    s_type = t;
    if (type) *type = t;
    return PORT_OK;
}

static uint32_t addr_of(uint32_t lba) { return s_type == SD_V2_HC ? lba : lba * 512u; }

port_status_t sd_read_block(uint32_t lba, uint8_t buf[512])
{
    if (s_type == SD_NONE) return PORT_ERR;
    port_status_t s = PORT_ERR;
    if (send_cmd(17, addr_of(lba)) == 0) {
        uint32_t t0 = port_millis();
        uint8_t tok;
        do { tok = xchg(0xFF); } while (tok == 0xFF && port_millis() - t0 < 200u);
        if (tok == 0xFE) {
            port_spi_xfer(SPI_BUS_SD, NULL, buf, 512);
            xchg(0xFF); xchg(0xFF);            /* CRC16, ignored */
            s = PORT_OK;
        }
    }
    cs(false); xchg(0xFF);
    return s;
}

port_status_t sd_write_block(uint32_t lba, const uint8_t buf[512])
{
    if (s_type == SD_NONE) return PORT_ERR;
    port_status_t s = PORT_ERR;
    if (send_cmd(24, addr_of(lba)) == 0) {
        xchg(0xFF);
        xchg(0xFE);                            /* start block token */
        port_spi_xfer(SPI_BUS_SD, buf, NULL, 512);
        xchg(0xFF); xchg(0xFF);                /* dummy CRC */
        uint8_t resp = xchg(0xFF);
        if ((resp & 0x1Fu) == 0x05u && wait_ready(500)) s = PORT_OK;
    }
    cs(false); xchg(0xFF);
    return s;
}
