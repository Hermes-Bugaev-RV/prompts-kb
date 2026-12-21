# Справочник по режиму SV Scoreboard + C++17 DPI-C (`ref_model/`)

> **Правило прогрессивной загрузки:** читайте этот файл только на **Шаге 3**, когда на Шаге 2 утверждён режим **SV + C++17 DPI-C** (~15% блоков: DSP/FIR/IIR/FFT с насыщением и округлением, криптография, кодеки, сложные полиномиальные CRC/FEC, нестандартная плавающая точка).

---

## 1. Архитектурные ограничения DPI-C модели

1. **Автономный C++17 stdlib:** разрешены только стандартные заголовки C++17 (`<cstdint>`, `<cstddef>`, `<array>`, `<vector>`, `<cmath>`, `<algorithm>`, `<cstring>`, `<limits>`). Полный запрет на `<Python.h>`, `pybind11`, Boost и внешние библиотеки.
2. **Размещение:** строго `ref_model/<dut>_ref_model.h` и `ref_model/<dut>_ref_model.cpp`. Никаких `Makefile` или `CMakeLists.txt` в дереве стенда.
3. **ASCII в строках и комментариях C++ или кириллица только в комментариях:** строковые литералы в `.cpp`/`.h` также проверяются валидатором на отсутствие кириллицы.
4. **Точное совпадение C-ABI символов:** каждая функция, импортированная в SystemVerilog через `import "DPI-C"`, обязана быть объявлена в блоке `extern "C"` с совпадающим именем и совместимыми типами IEEE 1800-2017 Annex H.

---

## 2. Таблица соответствия типов SystemVerilog <-> C++17 (IEEE 1800 DPI-C)

Предпочитайте простые C-совместимые скалярные типы и открытые указатели/структуры без `svLogicVecVal` (чтобы код компилировался `g++ -std=c++17 -Wall -Wextra -Werror -fsyntax-only` без зависимости от `svdpi.h`):

| Тип SystemVerilog (`import "DPI-C"`) | Тип C++17 (`extern "C"`) | Примечание |
|---|---|---|
| `byte` / `byte unsigned` | `std::int8_t` / `std::uint8_t` | 8-битные целые |
| `shortint` / `shortint unsigned` | `std::int16_t` / `std::uint16_t` | 16-битные отсчёты DSP (Q1.15 и т.д.) |
| `int` / `int unsigned` | `std::int32_t` / `std::uint32_t` | 32-битные слова, CRC32, аккумуляторы |
| `longint` / `longint unsigned` | `std::int64_t` / `std::uint64_t` | 64-битные шины данных и счётчики |
| `real` / `shortreal` | `double` / `float` | Плавающая точка IEEE 754 |
| `chandle` | `void*` | Указатель на экземпляр C++-класса состояния (для многоканальных/потоковых моделей с памятью) |
| `output int` / `inout int` | `int32_t*` | Выходные аргументы передаются по указателю (проверяйте `ptr != nullptr`) |

---

## 3. Два канонических паттерна референсной модели

### 3.1. Без сохранения состояния (Stateless — например, пакетный CRC32 / хеш / блок шифрования)

```cpp
// ref_model/crc32_eth_ref_model.h
#ifndef CRC32_ETH_REF_MODEL_H
#define CRC32_ETH_REF_MODEL_H

#include <cstdint>

extern "C" {
std::uint32_t dpi_crc32_step(std::uint32_t crc_prev, std::uint8_t data_byte);
}

#endif  // CRC32_ETH_REF_MODEL_H
```

### 3.2. С внутренним состоянием через `chandle` (Stateful — FIR/IIR-фильтр, кодек, потоковый DSP)

Хранение состояния в объекте за `chandle` (а не в глобальных переменных C++) исключает гонки между экземплярами и позволяет чисто отрабатывать тест `reset_on_the_fly`:

```cpp
// ref_model/fir8_ref_model.h
#ifndef FIR8_REF_MODEL_H
#define FIR8_REF_MODEL_H

#include <cstdint>

extern "C" {
void*         dpi_fir8_create();
void          dpi_fir8_destroy(void* ctx);
void          dpi_fir8_reset(void* ctx);
std::int16_t  dpi_fir8_step(void* ctx, std::int16_t sample_in, int* sat_flag_out);
}

#endif  // FIR8_REF_MODEL_H
```

```cpp
// ref_model/fir8_ref_model.cpp
#include "fir8_ref_model.h"

#include <algorithm>
#include <array>

namespace {
struct Fir8State {
  std::array<std::int16_t, 8> taps{};
  std::array<std::int16_t, 8> coeffs{1024, -2048, 4096, 12288, 12288, 4096, -2048, 1024};
};
}  // namespace

extern "C" void* dpi_fir8_create() {
  return new Fir8State{};
}

extern "C" void dpi_fir8_destroy(void* ctx) {
  delete static_cast<Fir8State*>(ctx);
}

extern "C" void dpi_fir8_reset(void* ctx) {
  if (ctx != nullptr) {
    static_cast<Fir8State*>(ctx)->taps.fill(0);
  }
}

extern "C" std::int16_t dpi_fir8_step(void* ctx, std::int16_t sample_in, int* sat_flag_out) {
  if (ctx == nullptr) {
    if (sat_flag_out != nullptr) {
      *sat_flag_out = 0;
    }
    return 0;
  }
  auto* st = static_cast<Fir8State*>(ctx);
  for (std::size_t i = st->taps.size() - 1; i > 0; --i) {
    st->taps[i] = st->taps[i - 1];
  }
  st->taps[0] = sample_in;

  std::int64_t acc = 0;
  for (std::size_t i = 0; i < st->taps.size(); ++i) {
    acc += static_cast<std::int64_t>(st->taps[i]) * static_cast<std::int64_t>(st->coeffs[i]);
  }
  std::int64_t scaled = acc >> 15;
  int sat = 0;
  if (scaled > 32767) {
    scaled = 32767;
    sat = 1;
  } else if (scaled < -32768) {
    scaled = -32768;
    sat = 1;
  }
  if (sat_flag_out != nullptr) {
    *sat_flag_out = sat;
  }
  return static_cast<std::int16_t>(scaled);
}
```

### 3.3. Подключение в `env/<dut>_predictor.svh` и освобождение памяти

```systemverilog
import "DPI-C" function chandle  dpi_fir8_create();
import "DPI-C" function void     dpi_fir8_destroy(input chandle ctx);
import "DPI-C" function void     dpi_fir8_reset(input chandle ctx);
import "DPI-C" function shortint dpi_fir8_step(
  input  chandle  ctx,
  input  shortint sample_in,
  output int      sat_flag_out
);
```

- Вызывайте `m_ctx = dpi_<dut>_create();` в `build_phase`, `dpi_<dut>_reset(m_ctx);` внутри метода сброса `on_reset()` (синхронно со сбросом очередей Scoreboard в тесте `reset_on_the_fly`), и `dpi_<dut>_destroy(m_ctx);` в `final_phase`.

---

## 4. Компиляция DPI-C в QuestaSim 2021.1+ (шапка `pkg/<dut>_tb_pkg.sv`)

QuestaSim 2021.1+ (Windows MinGW-w64 gcc и Linux gcc) компилирует и линкует `.cpp` напрямую при передаче исходника в `vlog`. Указывайте в комментарии `pkg/<dut>_tb_pkg.sv` точный порядок:

```systemverilog
// =============================================================================
// QuestaSim 2021.1+ vlog + DPI-C compilation order:
//   1. vlog -sv -work work <rtl_sources>
//   2. vlog -sv -work work interfaces/<iface>_if.sv interfaces/<iface>_sva.sv
//   3. vlog -sv -work work -L mtiUvm -ccflags "-std=c++17 -Iref_model" \
//        +incdir+agents/<iface>_agent +incdir+env +incdir+sequences +incdir+tests \
//        pkg/<dut>_tb_pkg.sv ref_model/<dut>_ref_model.cpp
//   4. vlog -sv -work work -L mtiUvm tb_top.sv
//   5. vsim -c -voptargs=+acc -L mtiUvm work.tb_top +UVM_TESTNAME=<dut>_random_test -do "run -all; quit -f"
// =============================================================================
```
