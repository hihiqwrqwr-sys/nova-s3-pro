# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Nova S3 Pro v6.1 — ESP32-S3 firmware for motorcycle ECU diagnostics and reflashing. Supports K-Line (ISO 14230 / KWP2000) and CAN (OBD-II / Harley) buses.

## Build & Flash

PlatformIO project (`platformio.ini`). Target board: `esp32-s3-devkitc-1`, framework: Arduino.

```bash
pio run                       # compile
pio run -t upload             # flash firmware over USB
pio run -t uploadfs           # upload LittleFS image (include /ecu_data.json here)
pio device monitor            # serial console @ 115200 with esp32_exception_decoder
pio run -t clean
```

There is no test suite. Runtime validation is done through the serial command interface (`scan`, `clear`, `stop`, `monitor`, `mstop`, `status`, `flash`, `help`) — see `main.cpp`.

The LittleFS partition (1 MB at `0x210000`, see `partitions.csv`) must contain `ecu_data.json` (loaded into PSRAM at boot) and — if flashing ECUs — the target ROM as `/test.bin`.

## Architecture

The project is split into two independent layers that share `include/config.h`:

1. **AutoScan engine** (`src/FINAL_AUTOSCAN.cpp` + `include/FINAL_AUTOSCAN.h`) — self-contained namespace `AutoScan` that owns K-Line UART1, TWAI (CAN), and the VBAT ADC. It performs the full detect sequence (fast-init → 5-baud fallback → CAN probe), populates a `ScanResult`, and runs an optional live-data monitor task pinned to Core 1 (guarded by `xKLineMutex`). This is the primary engine — treat its header as the public API.

2. **Legacy driver shims** (`src/kline_driver.cpp`, `can_driver.cpp`, `power_service.cpp`, `flash_manager.cpp`, `checksum_utils.cpp`, `database_manager.cpp`, `harley_can_service.cpp`) — older per-file drivers kept for the flash-ROM pipeline. `config.h` declares their prototypes. `main.cpp` deliberately **does not** call `kline_begin()`, `can_init()`, or `adc_init_calibration()` because AutoScan owns those peripherals; calling them in parallel causes ADC/UART conflicts. If you add new code, go through `AutoScan::*` rather than reviving these init calls.

`main.cpp` is thin: it wires a 10 s task watchdog, creates `g_db_mutex`, loads the JSON DB, calls `AutoScan::begin(true)`, and dispatches serial commands. `AutoScan::keepAlive()` runs every loop to send periodic TesterPresent while a session is open.

### Concurrency

- Core 0 runs the Arduino loop (serial CLI, keep-alive). Core 1 runs the AutoScan monitor task when `startMonitor()` is active. `xKLineMutex` serializes K-Line access between them — any new code that talks K-Line must take it.
- `g_db_mutex` protects `g_ecu_db_ptr` (PSRAM-backed `BasicJsonDocument`). Use `safe_access_db()` in `database_manager.cpp` rather than dereferencing the pointer directly. **[BUG#7 FIX 2026-04-18]** Fallback `StaticJsonDocument<4096>` đã bị xóa — DB ~917KB nên 4KB fallback chắc chắn fail. Nếu PSRAM alloc fail → `load_database_safe()` return false, main chạy limited mode (no DTC names). `free_database()` chỉ cần delete heap PSRAM.

### Safety invariants

- `STRICT_VERIFICATION` in `config.h` (default `1`) hard-blocks the `flash` command. Only set to `0` with a verified ROM in hand; `flash_manager.cpp` runs `validate_bin_checksum()` (sum-to-0 across the entire image) before writing anything.
- `MIN_VOLTAGE_MV = 11500` is the global flashing floor. `voltage_guard_check()` is called before each block and applies `VOLTAGE_HYSTERESIS_MV` (100 mV) while `g_sysState == FLASHING` to avoid chatter.
- `BOARD_HAS_PSRAM` + `board_build.arduino.memory_type = qio_opi` are set in `platformio.ini` (PSRAM cache-issue flag đã XÓA — không đúng cho ESP32-S3 LX7). DB loader và flash buffer đều cấp phát từ `MALLOC_CAP_SPIRAM`. Nếu PSRAM fail, DB load fail hoàn toàn (không còn fallback) — thiết bị chạy limited mode.
- K-Line 5-baud init bit-bangs `PIN_KLINE_TX` (200 ms/bit), so `KLineSerial.begin()` must be re-attached afterwards (see `kline_5baud_init` in `src/kline_driver.cpp`). Do the same in any new 5-baud path.

### Pinout (Nova S3 v2.4 board — xác nhận từ BOM_List.md + Wiring_Schematic.md)

| GPIO | Chức năng | Ghi chú |
|------|-----------|---------|
| 17 | K-Line TX (UART1) | → Trở 1kΩ → Chân 4 (K_IN) L9637D |
| 16 | K-Line RX (UART1) | ← Trở 470Ω/1kΩ + Zener 3.6V từ Chân 1 (K_OUT) L9637D |
| 13 | K-Line EN | → Chân 3 (LO) L9637D — **luôn kết nối**, LOW=ACTIVE |
| 12 | CAN TX | → Chân 1 (D) SN65HVD230 module |
| 11 | CAN RX | ← Chân 4 (R) SN65HVD230 module |
| 10 | VBAT ADC | ADC1_CH9, cầu chia áp 10kΩ/2.2kΩ → hệ số 5.545 |
| **2** | **LED Status 1** | **Qua trở 220Ω — đây là LED_BUILTIN trên board này** |
| **38** | **LED Status 2** | Qua trở 220Ω (dự phòng) |

**Lưu ý quan trọng**: GPIO48 là LED RGB của DevKitC — **KHÔNG có** trên board Nova S3. `LED_BUILTIN` đã được `#define` lại thành GPIO2 trong `config.h`. GPIO 26–32 (PSRAM nội bộ), GPIO 45, 46 cấm dùng.

Voltage divider: `(mV × 5545) / 1000` — hard-coded trong `power_service.cpp` và `FINAL_AUTOSCAN.cpp`.

### Flash protocol note

`flash_transfer_block()` dùng `frame[3] = len + 4` (ISO 14230 thuần là `len + 3`). Byte extra chưa được xác nhận bằng Honda Keihin flash spec. **Không thay đổi** giá trị này cho đến khi có tài liệu Honda ECU flash protocol.

## Code conventions

- Comments and log strings are in Vietnamese; preserve that language when editing. Log tags follow `[OK]`, `[ERR]`, `[WARN]`, `[CMD]`, `[FLASH]`, `[SAFETY]`, etc.
- Negative-response codes from ECUs are modeled as `DiagResult` enum values that mirror the raw NRC byte — keep new entries byte-accurate to ISO 14230-3.

## Bugs fixed (patch 2026-04-18)

Các lỗi sau đã được sửa — **không mở lại** trừ khi có lý do cụ thể:

| # | File | Lỗi | Cách đã sửa |
|---|------|-----|------------|
| 1 | `can_driver.cpp` | `twai_read_alerts` không nhận được event vì alert chưa được bật → recovery là dead code | Thêm `twai_reconfigure_alerts(BUS_OFF\|ERR_PASS\|RX_QUEUE_FULL)` sau `twai_start()` |
| 2 | `kline_driver.cpp` | `kline_receive_frame` return ngay khi có echo buffer → cụt response ECU | Dùng echo buffer làm prefix rồi tiếp tục đọc UART cho đến timeout |
| 3 | `harley_can_service.cpp` | OBD-II frame `data_length_code=3` vi phạm ISO 15765-2 → ECU drop frame | Đổi thành 8 byte, padding `0xCC` |
| 4 | `flash_manager.cpp` | `LittleFS.open()` không check mount → crash nếu DB load bị skip | Thêm `LittleFS.begin(true)` đầu `flash_rom_with_retry()` |
| 5 | `main.cpp` | `LED_BUILTIN` chưa `pinMode` + có thể undefined trên S3 | Thêm `#ifndef LED_BUILTIN / #define LED_BUILTIN 48` vào config.h; thêm `pinMode` trong setup |
| 6 | `main.cpp` | WDT 10s có thể trip khi scan 8s + overhead | Nâng WDT lên 15s |
| 7 | `kline_driver.cpp` | `if (PIN_KLINE_EN)` luôn true (hằng số 13) → không thể disable EN | Đổi thành `#if defined(PIN_KLINE_EN) && (PIN_KLINE_EN > 0)` |
| 8 | `power_service.cpp` | `adc_init_calibration()` dùng API deprecated + set global ADC attenuation → conflict với AutoScan | Thêm `@deprecated` warning; `main.cpp` đã không gọi, giữ nguyên để compile |
| 9 | `flash_manager.cpp` | Exit frame 0x37 không verify ACK 0x77 → không biết ECU có nhận lệnh reset không | Thêm đọc ACK, log WARN nếu không nhận (không abort vì một số ECU reset ngay) |
| 10 | `harley_can_service.cpp` | `twai_receive` blocking 1500ms → chặn task loop quá lâu | Giảm timeout xuống 200ms |
| 11 | `database_manager.cpp` | Static `fallback_doc` không clear khi reload → merge data cũ và mới | Thêm `fallback_doc.clear()` trước `deserializeJson` |
| 12 | `kline_driver.cpp` | Echo buffer chỉ 8 byte → tràn silently nếu ECU phản hồi sớm nhiều byte | Tăng lên 32 byte |
| 13 | `checksum_utils.cpp` | `validate_bin_checksum` yêu cầu checksum đã bake nhưng không document | Thêm comment giải thích điều kiện |

**Đã giải quyết thêm (hardware verification 2026-04-18):**
- Root-level `FINAL_AUTOSCAN.cpp/.h` → đã chuyển sang `99_ARCHIVE/`.
- LED GPIO2/38 → đã cập nhật `config.h` (`LED_BUILTIN=2`).
- `platformio.ini` → thêm `board_build.arduino.memory_type = qio_opi` (N8R16 OPI PSRAM), xóa flag sai `-mfix-esp32-psram-cache-issue`.
- `main.cpp flash command` → thêm `stopMonitor() + stopSession() + kline_begin()` trước flash để tránh conflict UART1/K-Line.
- `Wiring_Schematic.md` → sửa "L9637D x2" thành "L9637D x1".

**Còn tồn đọng:**
- `src/FINAL_AUTOSCAN.cpp` và `include/FINAL_AUTOSCAN.h` có comment tiếng Việt bị garbled encoding (`???`). Code đúng, chỉ comment xấu. Sửa bằng cách save lại file encoding UTF-8 không BOM trong editor.
- `flash_transfer_block` `len+4` → chưa thay đổi vì chưa có Honda Keihin flash spec.

## Trạng thái file AutoScan

Root-level `FINAL_AUTOSCAN.*` đã được chuyển sang `99_ARCHIVE/`. Chỉ còn 1 bộ duy nhất trong `src/` + `include/` — đây là nguồn chính xác để biên dịch.
