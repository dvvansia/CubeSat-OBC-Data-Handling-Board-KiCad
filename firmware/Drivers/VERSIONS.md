# Third-party driver sources (unmodified copies)

| Folder | Source | Commit | Licence |
|---|---|---|---|
| STM32L4xx_HAL_Driver | https://github.com/STMicroelectronics/stm32l4xx-hal-driver | a369bff (2026-11-10) | BSD-3-Clause (LICENSE.md) |
| CMSIS/Device/ST/STM32L4xx | https://github.com/STMicroelectronics/cmsis-device-l4 | ca0bfa2 (2026-04-29) | Apache-2.0 (LICENSE.md) |
| CMSIS/Core/Include | https://github.com/ARM-software/CMSIS_5 (CMSIS/Core/Include) | 55b1983 (2024-09-03) | Apache-2.0 (LICENSE.txt) |

Only the files this project needs were copied. They are the same sources STM32CubeIDE / STM32CubeMX place in a generated project's Drivers folder.

The HAL's two template sources (`stm32l4xx_hal_msp_template.c`, `stm32l4xx_hal_timebase_tim_template.c`) were left out, as STM32CubeMX does; the project's own `target/Inc/stm32l4xx_hal_conf.h` replaces `stm32l4xx_hal_conf_template.h`.
