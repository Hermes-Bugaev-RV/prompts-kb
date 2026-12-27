# ADS1220: производные тайминги и пороги (для тест-планов и TB)

Источник — `rtl/src/drivers/ads1220/ads1220_defs.vh` и `rtl/src/common/defs/common_defs.vh`. Все числа пересчитаны для сборки MPT (`SYS_CLK_FREQ = 50 МГц`); при другой частоте считать по формулам, а не брать готовые значения.

| Макрос | Формула | Значение при 50 МГц | Что означает |
| :--- | :--- | :--- | :--- |
| `ADS1220_SPI_TICK_DIVIDER` | `SYS_CLK_FREQ / 2_000_000` | 25 → `spi_tick` 2 МГц | один байт = 16 переключений `sck` = 16 `spi_tick` = 8 мкс |
| `ADS1220_SPI_MAX_BYTE_CNT` | — | 5 | `byte_cnt` вне [1, 5] не запускает обмен |
| `ADS1220_CS_WAIT_CNT` | `(SYS_CLK_FREQ + 19_999_999) / 20_000_000` | 3 такта (60 нс) | пауза `cs_n = 1` перед каждым кадром |
| `ADS1220_RESET_DELAY_CYCLES` | `SYS_CLK_FREQ / 2500` | 20 000 (400 мкс) | пауза после команды RESET `06h` |
| `ADS1220_IDAC_SETTLE_CYCLES` | `SYS_CLK_FREQ / 5000` | 10 000 (200 мкс) | пауза перед отдельной записью маршрутизации IDAC (`WREG3_1` = `4Ch`) |
| `ADS1220_DRDY_TIMEOUT_TICKS` | — | 20 000 тиков | `timeout_tick` = 100 кГц (`TICK_100KHZ_DIVIDER`, `mpt_channel.sv`) → 200 мс |
| `ADS1220_MEDIAN_WINDOW_SIZE` | — | 121 | медиана публикуется только после заполнения окна |
| `ADS1220_DIAGNOSTIC_WINDOW_LOG2` | — | 4 | окно = 16 пар AIN0/AIN1 = 32 отсчёта |
| `ADS1220_DIAGNOSTIC_CONFIRM_WINDOWS` / `CLEAR_WINDOWS` | — | 2 / 4 | гистерезис подтверждения ошибок |

## Длительность полной конфигурации (`ads1220_write_config`)

Число SPI-байт: RESET 1 + WREG0_4 5 + WREG3_1 2 (только при `adc_config[10:8] != 0`) + RREG0_4 5 + START 1.

| Случай | Байты | Такты пауз | Итого при 50 МГц |
| :--- | ---: | ---: | ---: |
| IDAC включён (RTD) | 14 | 20 000 + 10 000 | 14·8 мкс + 300 мкс + пауза CS 3 такта ≈ 0,71 мс |
| IDAC выключен (TC) | 12 | 20 000 | 12·8 мкс + 400 мкс + пауза CS 3 такта ≈ 0,50 мс |

Чтение результата с записью следующего профиля (`ads1220_sample_transfer`) — 4 + 5 = 9 байт ≈ 72 мкс.

Структурные константы для golden-модели scoreboard: команды `RESET 06h`, `START 08h`, `WREG0_3 42h`, `WREG0_4 43h`, `WREG3_1 4Ch`, `RREG0_4 23h`; SPI режим CPOL = 0, CPHA = 1; код 24 бит, сравнения в диагностике — signed.

Темп измерений: 1000 SPS, цикл `MEASUREMENT → DIAGNOSTIC_AIN0 → MEASUREMENT → DIAGNOSTIC_AIN1` (4 шага = 4 мс): MEASUREMENT приходит раз в 2 мс, AIN0/AIN1 — раз в 4 мс.

Оценка загрузки общего тракта (проверять прогоном, не считать истиной): `ads1220_diagnostic_window` — 11 тактов `sys_clk` на выборку (IDLE + READ_WAIT + 6× READ + UPDATE + 3× WRITE) + 1 такт RESULT; `ads1220_median_filter` — от 5 тактов (значение совпало со старым) до ~730 тактов (линейный поиск и сдвиг по 121 элементу, ~2 такта на элемент).
