/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file port_stm32l4.c
 * @brief Target implementation of port/port.h for the STM32L476RG, on the STM32L4 HAL.
 *
 * Clock plan (03_Engineering_Calculations, MCU_Pin_Allocation.md "Clock plan"):
 *   HSE 16 MHz -> PLLM 2 -> 8 MHz -> PLLN 20 -> 160 MHz VCO -> PLLR 2 -> SYSCLK 80 MHz
 *   AHB = APB1 = APB2 = 80 MHz, voltage range 1, flash 4 wait states
 *   PLLSAI1 (same 8 MHz input) N 12 -> 96 MHz -> Q 2 -> 48 MHz for USB OTG FS
 *   LSE 32.768 kHz with LSEDRV medium-high (calculations section 7)
 *
 * STATUS: compiles and links with STM32CubeIDE's GNU Arm toolchain. NOT run on hardware.
 * Every peripheral set-up below must be checked during bring-up (05_Documentation/Test_Plan.md).
 */
#include "port.h"
#include "stm32l4xx_hal.h"
#include "stm32l4xx_ll_adc.h"
#include <string.h>

/* ---------------------------------------------------------------- clocks */

static volatile bool s_clock_ok;

/* Called from SystemInit context via main() -> board start-up (see port_board_init). */
static bool clock_init(void)
{
    RCC_OscInitTypeDef osc = {0};
    RCC_ClkInitTypeDef clk = {0};
    RCC_PeriphCLKInitTypeDef per = {0};

    __HAL_RCC_PWR_CLK_ENABLE();                  /* PWR registers: voltage scaling, backup access, VDDUSB */
    if (HAL_PWREx_ControlVoltageScaling(PWR_REGULATOR_VOLTAGE_SCALE1) != HAL_OK) return false;

    /* LSE drive must be set while the LSE is off and the backup domain is writable. */
    HAL_PWR_EnableBkUpAccess();
    __HAL_RCC_LSEDRIVE_CONFIG(RCC_LSEDRIVE_MEDIUMHIGH);

    osc.OscillatorType = RCC_OSCILLATORTYPE_HSE | RCC_OSCILLATORTYPE_LSE;
    osc.HSEState = RCC_HSE_ON;
    osc.LSEState = RCC_LSE_ON;
    osc.PLL.PLLState = RCC_PLL_ON;
    osc.PLL.PLLSource = RCC_PLLSOURCE_HSE;
    osc.PLL.PLLM = 2;
    osc.PLL.PLLN = 20;
    osc.PLL.PLLP = RCC_PLLP_DIV7;
    osc.PLL.PLLQ = RCC_PLLQ_DIV4;
    osc.PLL.PLLR = RCC_PLLR_DIV2;
    if (HAL_RCC_OscConfig(&osc) != HAL_OK) {
        /* LSE may be slow or absent: retry without it so the MCU still runs from the HSE PLL. */
        osc.OscillatorType = RCC_OSCILLATORTYPE_HSE;
        osc.LSEState = RCC_LSE_OFF;
        if (HAL_RCC_OscConfig(&osc) != HAL_OK) return false;
    }

    clk.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    clk.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
    clk.AHBCLKDivider = RCC_SYSCLK_DIV1;
    clk.APB1CLKDivider = RCC_HCLK_DIV1;
    clk.APB2CLKDivider = RCC_HCLK_DIV1;
    if (HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_4) != HAL_OK) return false;

    per.PeriphClockSelection = RCC_PERIPHCLK_USB | RCC_PERIPHCLK_ADC | RCC_PERIPHCLK_I2C1 |
                               RCC_PERIPHCLK_I2C2 | RCC_PERIPHCLK_USART2 | RCC_PERIPHCLK_USART3 |
                               RCC_PERIPHCLK_LPUART1;
    per.UsbClockSelection = RCC_USBCLKSOURCE_PLLSAI1;
    per.AdcClockSelection = RCC_ADCCLKSOURCE_SYSCLK;
    per.I2c1ClockSelection = RCC_I2C1CLKSOURCE_PCLK1;
    per.I2c2ClockSelection = RCC_I2C2CLKSOURCE_PCLK1;
    per.Usart2ClockSelection = RCC_USART2CLKSOURCE_PCLK1;
    per.Usart3ClockSelection = RCC_USART3CLKSOURCE_PCLK1;
    per.Lpuart1ClockSelection = RCC_LPUART1CLKSOURCE_PCLK1;
    per.PLLSAI1.PLLSAI1Source = RCC_PLLSOURCE_HSE;
    per.PLLSAI1.PLLSAI1M = 2;
    per.PLLSAI1.PLLSAI1N = 12;
    per.PLLSAI1.PLLSAI1P = RCC_PLLP_DIV7;
    per.PLLSAI1.PLLSAI1Q = RCC_PLLQ_DIV2;
    per.PLLSAI1.PLLSAI1R = RCC_PLLR_DIV2;
    per.PLLSAI1.PLLSAI1ClockOut = RCC_PLLSAI1_48M2CLK;
    if (HAL_RCCEx_PeriphCLKConfig(&per) != HAL_OK) return false;

    HAL_PWREx_EnableVddUSB();
    return true;
}

/* First call into the port layer from main() (board_gpio_init) brings the clocks up. */
static void ensure_started(void)
{
    static bool started;
    if (started) return;
    started = true;
    HAL_Init();
    s_clock_ok = clock_init();
}

/* ---------------------------------------------------------------- GPIO */

static GPIO_TypeDef *gpio_port(gpio_port_t p)
{
    switch (p) {
    case PORT_A: __HAL_RCC_GPIOA_CLK_ENABLE(); return GPIOA;
    case PORT_B: __HAL_RCC_GPIOB_CLK_ENABLE(); return GPIOB;
    case PORT_C: __HAL_RCC_GPIOC_CLK_ENABLE(); return GPIOC;
    case PORT_D: __HAL_RCC_GPIOD_CLK_ENABLE(); return GPIOD;
    default:     __HAL_RCC_GPIOH_CLK_ENABLE(); return GPIOH;
    }
}

static void gpio_cfg(pin_t p, uint32_t mode, uint32_t pull, uint32_t speed, uint32_t af)
{
    ensure_started();
    GPIO_InitTypeDef g = {0};
    g.Pin = (uint16_t)(1u << p.pin);
    g.Mode = mode;
    g.Pull = pull;
    g.Speed = speed;
    g.Alternate = af;
    HAL_GPIO_Init(gpio_port(p.port), &g);
}

void port_gpio_output(pin_t p, bool initial_high)
{
    ensure_started();
    HAL_GPIO_WritePin(gpio_port(p.port), (uint16_t)(1u << p.pin), initial_high ? GPIO_PIN_SET : GPIO_PIN_RESET);
    gpio_cfg(p, GPIO_MODE_OUTPUT_PP, GPIO_NOPULL, GPIO_SPEED_FREQ_LOW, 0);
}

void port_gpio_input(pin_t p, bool pull_up)
{
    gpio_cfg(p, GPIO_MODE_INPUT, pull_up ? GPIO_PULLUP : GPIO_NOPULL, GPIO_SPEED_FREQ_LOW, 0);
}

void port_gpio_alt(pin_t p, bool open_drain)
{
    if (p.af == AF_NONE) return;
    gpio_cfg(p, open_drain ? GPIO_MODE_AF_OD : GPIO_MODE_AF_PP, GPIO_NOPULL, GPIO_SPEED_FREQ_VERY_HIGH, p.af);
}

void port_gpio_write(pin_t p, bool high)
{
    HAL_GPIO_WritePin(gpio_port(p.port), (uint16_t)(1u << p.pin), high ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

bool port_gpio_read(pin_t p)
{
    return HAL_GPIO_ReadPin(gpio_port(p.port), (uint16_t)(1u << p.pin)) == GPIO_PIN_SET;
}

/* ---------------------------------------------------------------- SPI */

static SPI_HandleTypeDef s_spi[3];

static SPI_HandleTypeDef *spi_handle(spi_bus_t bus)
{
    switch (bus) {
    case SPI_BUS_SD:     return &s_spi[0];
    case SPI_BUS_FRAM:   return &s_spi[1];
    case SPI_BUS_SENSOR: return &s_spi[2];
    default:             return NULL;
    }
}

/* Smallest baud-rate prescaler (2..256) whose clock does not exceed hz. PCLK = 80 MHz. */
static uint32_t spi_prescaler(uint32_t pclk, uint32_t hz)
{
    static const uint32_t presc[8] = {
        SPI_BAUDRATEPRESCALER_2, SPI_BAUDRATEPRESCALER_4, SPI_BAUDRATEPRESCALER_8, SPI_BAUDRATEPRESCALER_16,
        SPI_BAUDRATEPRESCALER_32, SPI_BAUDRATEPRESCALER_64, SPI_BAUDRATEPRESCALER_128, SPI_BAUDRATEPRESCALER_256 };
    for (unsigned i = 0; i < 8; i++) {
        if (pclk >> (i + 1) <= hz) return presc[i];
    }
    return SPI_BAUDRATEPRESCALER_256;
}

port_status_t port_spi_init(spi_bus_t bus, uint32_t hz)
{
    ensure_started();
    SPI_HandleTypeDef *h = spi_handle(bus);
    if (h == NULL) return PORT_ERR;
    uint32_t pclk;
    switch (bus) {
    case SPI_BUS_SD:     __HAL_RCC_SPI1_CLK_ENABLE(); h->Instance = SPI1; pclk = HAL_RCC_GetPCLK2Freq(); break;
    case SPI_BUS_FRAM:   __HAL_RCC_SPI2_CLK_ENABLE(); h->Instance = SPI2; pclk = HAL_RCC_GetPCLK1Freq(); break;
    default:             __HAL_RCC_SPI3_CLK_ENABLE(); h->Instance = SPI3; pclk = HAL_RCC_GetPCLK1Freq(); break;
    }
    h->Init.Mode = SPI_MODE_MASTER;
    h->Init.Direction = SPI_DIRECTION_2LINES;
    h->Init.DataSize = SPI_DATASIZE_8BIT;
    h->Init.CLKPolarity = SPI_POLARITY_LOW;      /* mode 0 */
    h->Init.CLKPhase = SPI_PHASE_1EDGE;
    h->Init.NSS = SPI_NSS_SOFT;                  /* chip selects are GPIOs */
    h->Init.BaudRatePrescaler = spi_prescaler(pclk, hz);
    h->Init.FirstBit = SPI_FIRSTBIT_MSB;
    h->Init.TIMode = SPI_TIMODE_DISABLE;
    h->Init.CRCCalculation = SPI_CRCCALCULATION_DISABLE;
    h->Init.CRCPolynomial = 7;
    h->Init.CRCLength = SPI_CRC_LENGTH_DATASIZE;
    h->Init.NSSPMode = SPI_NSS_PULSE_DISABLE;
    if (h->State != HAL_SPI_STATE_RESET) HAL_SPI_DeInit(h);
    return HAL_SPI_Init(h) == HAL_OK ? PORT_OK : PORT_ERR;
}

port_status_t port_spi_xfer(spi_bus_t bus, const uint8_t *tx, uint8_t *rx, size_t len)
{
    SPI_HandleTypeDef *h = spi_handle(bus);
    if (h == NULL) return PORT_ERR;
    uint8_t txb[32], rxb[32];
    while (len > 0) {
        uint16_t n = (uint16_t)(len > sizeof txb ? sizeof txb : len);
        if (tx) memcpy(txb, tx, n); else memset(txb, 0xFF, n);   /* idle-high filler (SD convention) */
        HAL_StatusTypeDef s = HAL_SPI_TransmitReceive(h, txb, rxb, n, 100);
        if (s != HAL_OK) return s == HAL_TIMEOUT ? PORT_TIMEOUT : PORT_ERR;
        if (rx) { memcpy(rx, rxb, n); rx += n; }
        if (tx) tx += n;
        len -= n;
    }
    return PORT_OK;
}

/* ---------------------------------------------------------------- I2C */

static I2C_HandleTypeDef s_i2c[2];

/* I2C_TIMINGR for I2CCLK = PCLK1 = 80 MHz, fast mode 400 kHz, analog filter on, no digital filter.
 * Worked from the RM0351 "I2C timings" formulas with board assumptions tr <= 150 ns (4.7 k pull-ups,
 * <= ~30 pF on I2C1) and tf <= 100 ns:
 *   PRESC 1    -> tPRESC = 25 ns
 *   SCLL  63   -> tLOW  = 64 x 25 ns = 1.60 us   (spec >= 1.3 us)
 *   SCLH  35   -> tHIGH = 36 x 25 ns = 0.90 us   (spec >= 0.6 us)
 *   SCLDEL 9   -> 250 ns >= tr + tSU;DAT(100 ns)
 *   SDADEL 1   -> 25 ns  >= tf - tAF(min 50 ns) - 3 x tI2CCLK
 *   period >= 2.5 us + sync delays -> <= 400 kHz
 * = 0x1091233F. Not yet compared with STM32CubeMX's timing calculator or measured: check SCL with a
 * scope at bring-up (Test_Plan T-RTC). I2C2 pull-ups are on the sensor boards, so its tr is unknown. */
#define I2C_TIMING_400K_80MHZ 0x1091233Fu

port_status_t port_i2c_init(i2c_bus_t bus, uint32_t hz)
{
    ensure_started();
    if (hz != 400000u) return PORT_ERR;          /* only the checked 400 kHz value is provided */
    I2C_HandleTypeDef *h = &s_i2c[bus == I2C_BUS_RTC ? 0 : 1];
    if (bus == I2C_BUS_RTC) { __HAL_RCC_I2C1_CLK_ENABLE(); h->Instance = I2C1; }
    else                    { __HAL_RCC_I2C2_CLK_ENABLE(); h->Instance = I2C2; }
    h->Init.Timing = I2C_TIMING_400K_80MHZ;
    h->Init.OwnAddress1 = 0;
    h->Init.AddressingMode = I2C_ADDRESSINGMODE_7BIT;
    h->Init.DualAddressMode = I2C_DUALADDRESS_DISABLE;
    h->Init.OwnAddress2 = 0;
    h->Init.OwnAddress2Masks = I2C_OA2_NOMASK;
    h->Init.GeneralCallMode = I2C_GENERALCALL_DISABLE;
    h->Init.NoStretchMode = I2C_NOSTRETCH_DISABLE;
    if (HAL_I2C_Init(h) != HAL_OK) return PORT_ERR;
    if (HAL_I2CEx_ConfigAnalogFilter(h, I2C_ANALOGFILTER_ENABLE) != HAL_OK) return PORT_ERR;
    return PORT_OK;
}

static port_status_t i2c_status(I2C_HandleTypeDef *h, HAL_StatusTypeDef s)
{
    if (s == HAL_OK) return PORT_OK;
    if (HAL_I2C_GetError(h) & HAL_I2C_ERROR_AF) return PORT_NACK;
    return s == HAL_TIMEOUT ? PORT_TIMEOUT : PORT_ERR;
}

port_status_t port_i2c_write(i2c_bus_t bus, uint8_t addr, const uint8_t *d, size_t n)
{
    I2C_HandleTypeDef *h = &s_i2c[bus == I2C_BUS_RTC ? 0 : 1];
    return i2c_status(h, HAL_I2C_Master_Transmit(h, (uint16_t)(addr << 1), (uint8_t *)d, (uint16_t)n, 20));
}

port_status_t port_i2c_write_read(i2c_bus_t bus, uint8_t addr, const uint8_t *w, size_t wn,
                                  uint8_t *r, size_t rn)
{
    I2C_HandleTypeDef *h = &s_i2c[bus == I2C_BUS_RTC ? 0 : 1];
    if (wn == 1) {   /* register read with repeated start */
        return i2c_status(h, HAL_I2C_Mem_Read(h, (uint16_t)(addr << 1), w[0], I2C_MEMADD_SIZE_8BIT, r, (uint16_t)rn, 20));
    }
    port_status_t s = i2c_status(h, HAL_I2C_Master_Transmit(h, (uint16_t)(addr << 1), (uint8_t *)w, (uint16_t)wn, 20));
    if (s != PORT_OK) return s;
    return i2c_status(h, HAL_I2C_Master_Receive(h, (uint16_t)(addr << 1), r, (uint16_t)rn, 20));
}

/* ---------------------------------------------------------------- UART */

static UART_HandleTypeDef s_uart[3];

static UART_HandleTypeDef *uart_handle(uart_id_t u)
{
    switch (u) {
    case UART_MAIN:  return &s_uart[0];
    case UART_DEBUG: return &s_uart[1];
    case UART_EXP:   return &s_uart[2];
    default:         return NULL;
    }
}

port_status_t port_uart_init(uart_id_t u, uint32_t baud)
{
    ensure_started();
    UART_HandleTypeDef *h = uart_handle(u);
    if (h == NULL) return PORT_ERR;
    switch (u) {
    case UART_MAIN:  __HAL_RCC_USART2_CLK_ENABLE();  h->Instance = USART2;  break;
    case UART_DEBUG: __HAL_RCC_USART3_CLK_ENABLE();  h->Instance = USART3;  break;
    default:         __HAL_RCC_LPUART1_CLK_ENABLE(); h->Instance = LPUART1; break;
    }
    h->Init.BaudRate = baud;
    h->Init.WordLength = UART_WORDLENGTH_8B;
    h->Init.StopBits = UART_STOPBITS_1;
    h->Init.Parity = UART_PARITY_NONE;
    h->Init.Mode = UART_MODE_TX_RX;
    h->Init.HwFlowCtl = UART_HWCONTROL_NONE;
    h->Init.OverSampling = UART_OVERSAMPLING_16;
    h->Init.OneBitSampling = UART_ONE_BIT_SAMPLE_DISABLE;
    h->AdvancedInit.AdvFeatureInit = UART_ADVFEATURE_NO_INIT;
    return HAL_UART_Init(h) == HAL_OK ? PORT_OK : PORT_ERR;
}

port_status_t port_uart_write(uart_id_t u, const uint8_t *d, size_t n)
{
    UART_HandleTypeDef *h = uart_handle(u);
    if (h == NULL) return PORT_ERR;
    return HAL_UART_Transmit(h, (uint8_t *)d, (uint16_t)n, 100) == HAL_OK ? PORT_OK : PORT_TIMEOUT;
}

size_t port_uart_read(uart_id_t u, uint8_t *d, size_t max)
{
    UART_HandleTypeDef *h = uart_handle(u);
    size_t n = 0;
    if (h == NULL) return 0;
    while (n < max && HAL_UART_Receive(h, &d[n], 1, 0) == HAL_OK) n++;   /* polled, non-blocking */
    return n;
}

/* ---------------------------------------------------------------- CAN (bxCAN) */

static CAN_HandleTypeDef s_can;

port_status_t port_can_init(const can_timing_t *t, bool loopback)
{
    ensure_started();
    if (t == NULL || t->ts1 < 1 || t->ts1 > 16 || t->ts2 < 1 || t->ts2 > 8 || t->sjw < 1 || t->sjw > 4)
        return PORT_ERR;
    __HAL_RCC_CAN1_CLK_ENABLE();
    s_can.Instance = CAN1;
    s_can.Init.Prescaler = t->prescaler;
    s_can.Init.Mode = loopback ? CAN_MODE_LOOPBACK : CAN_MODE_NORMAL;
    /* bxCAN fields hold value - 1 (CAN_BS1_13TQ == 12 << CAN_BTR_TS1_Pos, etc.) */
    s_can.Init.SyncJumpWidth = (uint32_t)(t->sjw - 1u) << CAN_BTR_SJW_Pos;
    s_can.Init.TimeSeg1 = (uint32_t)(t->ts1 - 1u) << CAN_BTR_TS1_Pos;
    s_can.Init.TimeSeg2 = (uint32_t)(t->ts2 - 1u) << CAN_BTR_TS2_Pos;
    s_can.Init.TimeTriggeredMode = DISABLE;
    s_can.Init.AutoBusOff = ENABLE;
    s_can.Init.AutoWakeUp = DISABLE;
    s_can.Init.AutoRetransmission = ENABLE;
    s_can.Init.ReceiveFifoLocked = DISABLE;
    s_can.Init.TransmitFifoPriority = ENABLE;
    if (s_can.State != HAL_CAN_STATE_RESET) HAL_CAN_DeInit(&s_can);
    if (HAL_CAN_Init(&s_can) != HAL_OK) return PORT_ERR;

    CAN_FilterTypeDef f = {0};                   /* accept everything into FIFO 0 */
    f.FilterBank = 0;
    f.FilterMode = CAN_FILTERMODE_IDMASK;
    f.FilterScale = CAN_FILTERSCALE_32BIT;
    f.FilterFIFOAssignment = CAN_RX_FIFO0;
    f.FilterActivation = ENABLE;
    f.SlaveStartFilterBank = 14;
    if (HAL_CAN_ConfigFilter(&s_can, &f) != HAL_OK) return PORT_ERR;
    return HAL_CAN_Start(&s_can) == HAL_OK ? PORT_OK : PORT_ERR;
}

port_status_t port_can_send(const can_frame_t *f)
{
    CAN_TxHeaderTypeDef h = {0};
    uint32_t mailbox;
    if (f->dlc > 8) return PORT_ERR;
    h.IDE = f->ext ? CAN_ID_EXT : CAN_ID_STD;
    if (f->ext) h.ExtId = f->id; else h.StdId = f->id;
    h.RTR = CAN_RTR_DATA;
    h.DLC = f->dlc;
    h.TransmitGlobalTime = DISABLE;
    uint32_t t0 = HAL_GetTick();
    while (HAL_CAN_GetTxMailboxesFreeLevel(&s_can) == 0) {
        if (HAL_GetTick() - t0 > 10u) return PORT_TIMEOUT;
    }
    return HAL_CAN_AddTxMessage(&s_can, &h, (uint8_t *)f->data, &mailbox) == HAL_OK ? PORT_OK : PORT_ERR;
}

bool port_can_receive(can_frame_t *f)
{
    CAN_RxHeaderTypeDef h;
    if (HAL_CAN_GetRxFifoFillLevel(&s_can, CAN_RX_FIFO0) == 0) return false;
    if (HAL_CAN_GetRxMessage(&s_can, CAN_RX_FIFO0, &h, f->data) != HAL_OK) return false;
    f->ext = (h.IDE == CAN_ID_EXT);
    f->id = f->ext ? h.ExtId : h.StdId;
    f->dlc = (uint8_t)h.DLC;
    return true;
}

/* ---------------------------------------------------------------- ADC */

static ADC_HandleTypeDef s_adc;
static bool s_adc_ready;

static bool adc_start(void)
{
    if (s_adc_ready) return true;
    ensure_started();
    __HAL_RCC_ADC_CLK_ENABLE();
    s_adc.Instance = ADC1;
    s_adc.Init.ClockPrescaler = ADC_CLOCK_ASYNC_DIV4;     /* 80 MHz / 4 = 20 MHz */
    s_adc.Init.Resolution = ADC_RESOLUTION_12B;
    s_adc.Init.DataAlign = ADC_DATAALIGN_RIGHT;
    s_adc.Init.ScanConvMode = ADC_SCAN_DISABLE;
    s_adc.Init.EOCSelection = ADC_EOC_SINGLE_CONV;
    s_adc.Init.LowPowerAutoWait = DISABLE;
    s_adc.Init.ContinuousConvMode = DISABLE;
    s_adc.Init.NbrOfConversion = 1;
    s_adc.Init.DiscontinuousConvMode = DISABLE;
    s_adc.Init.ExternalTrigConv = ADC_SOFTWARE_START;
    s_adc.Init.ExternalTrigConvEdge = ADC_EXTERNALTRIGCONVEDGE_NONE;
    s_adc.Init.DMAContinuousRequests = DISABLE;
    s_adc.Init.Overrun = ADC_OVR_DATA_OVERWRITTEN;
    s_adc.Init.OversamplingMode = DISABLE;
    if (HAL_ADC_Init(&s_adc) != HAL_OK) return false;
    if (HAL_ADCEx_Calibration_Start(&s_adc, ADC_SINGLE_ENDED) != HAL_OK) return false;
    s_adc_ready = true;
    return true;
}

static uint16_t adc_convert(uint32_t channel)
{
    ADC_ChannelConfTypeDef c = {0};
    c.Channel = channel;
    c.Rank = ADC_REGULAR_RANK_1;
    c.SamplingTime = ADC_SAMPLETIME_247CYCLES_5;   /* long sample: VIN divider source is 6 k */
    c.SingleDiff = ADC_SINGLE_ENDED;
    c.OffsetNumber = ADC_OFFSET_NONE;
    c.Offset = 0;
    if (HAL_ADC_ConfigChannel(&s_adc, &c) != HAL_OK) return 0;
    if (HAL_ADC_Start(&s_adc) != HAL_OK) return 0;
    uint16_t v = 0;
    if (HAL_ADC_PollForConversion(&s_adc, 10) == HAL_OK) v = (uint16_t)HAL_ADC_GetValue(&s_adc);
    HAL_ADC_Stop(&s_adc);
    return v;
}

uint16_t port_adc_read(pin_t p)
{
    /* Only VIN_SENSE (PC2 = ADC123_IN3) is wired to the ADC on this board. */
    if (!(p.port == PORT_C && p.pin == 2)) return 0;
    gpio_cfg(p, GPIO_MODE_ANALOG_ADC_CONTROL, GPIO_NOPULL, GPIO_SPEED_FREQ_LOW, 0);
    if (!adc_start()) return 0;
    return adc_convert(ADC_CHANNEL_3);
}

uint32_t port_vdda_mv(void)
{
    if (!adc_start()) return 3300u;
    LL_ADC_SetCommonPathInternalCh(__LL_ADC_COMMON_INSTANCE(ADC1), LL_ADC_PATH_INTERNAL_VREFINT);
    HAL_Delay(1);
    uint16_t raw = adc_convert(ADC_CHANNEL_VREFINT);
    if (raw == 0) return 3300u;
    return __LL_ADC_CALC_VREFANALOG_VOLTAGE(raw, LL_ADC_RESOLUTION_12B);
}

/* ---------------------------------------------------------------- time */

uint32_t port_millis(void)        { ensure_started(); return HAL_GetTick(); }
void     port_delay_ms(uint32_t ms) { ensure_started(); HAL_Delay(ms); }

/* Exposed for the start-up report. */
bool port_clock_ok(void) { ensure_started(); return s_clock_ok; }
