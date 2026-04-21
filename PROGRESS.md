# PROGRESS.md — Nova S3 Pro Review Progress
> File báo cáo rà soát lỗi theo vòng. Cập nhật tự động sau mỗi phiên.

---

## Vòng 1 — 2026-04-18 — Rà soát Hardware (02_HARDWARE_V2.3)

### Lỗi / mâu thuẫn phát hiện

| # | Mức | Mô tả | File | Đã fix? |
|---|-----|-------|------|---------|
| H1 | 🔴 NGHIÊM TRỌNG | `Wiring_Schematic.md` dòng 124 nói: *"Chân 3 (LO) chưa được kéo lên → phải lên HIGH khi active"*. **SAI!** L9637D datasheet + `SESSION_STATE.md` + firmware `kline_driver.cpp:12` đều xác nhận **LO = LOW khi ACTIVE, HIGH = INHIBIT**. Nếu thợ đọc doc này sẽ đo sai dấu hiệu → nghĩ chip hỏng. | `02_HARDWARE_V2.3/Wiring_Schematic.md:124` | ❌ Chưa |
| H2 | 🟡 CẢNH BÁO | Bảng "Lỗi phổ biến" dòng 125 vẫn ghi *"Tụ 1000uF thiếu hoặc SS34 lỗi"* → đã đổi sang **1N5822** ở BOM V2.4 rồi. Ghi chú lỗi thời. | `Wiring_Schematic.md:125` | ❌ Chưa |
| H3 | 🟡 CẢNH BÁO | `BOM_List.md` dòng 67: *"CAM | Nguồn 5V (Sau hạ áp **XL1509**)"* → đã đổi sang **MP1584** module. Ghi chú lỗi thời. | `BOM_List.md:67` | ❌ Chưa |
| H4 | 🟡 CẢNH BÁO | BOM dòng 31 (Trở 1kΩ) ghi số lượng **5**, BOM dòng 32 (Trở 470Ω) ghi số lượng **3** — kế thừa từ bản 2 kênh cũ. Board V2.4 chỉ còn **CH1 only** → dư linh kiện nhưng không sai chức năng. | `BOM_List.md:31-32` | ❌ Chưa |
| H5 | ✅ OK | GPIO map (BOM dòng 46-56) khớp hoàn toàn với `config.h` + `FINAL_AUTOSCAN.h`. GPIO17/16/13/12/11/10/2/38 nhất quán. | — | ✅ OK |
| H6 | ✅ OK | Cầu chia áp VBAT 10k/2.2kΩ → hệ số 5545/1000. Firmware `power_service.cpp:40` và `FINAL_AUTOSCAN.cpp:258` đều dùng cùng công thức. | — | ✅ OK |
| H7 | ✅ OK | Split CAN 2×62Ω + 4.7nF + RS→GND. Nhất quán giữa BOM, Wiring, firmware `can_driver.cpp` | — | ✅ OK |

---

## Vòng 2 — 2026-04-18 — Rà soát Firmware (04_FIRMWARE_SRC)

### Lỗi / bug phát hiện

| # | Mức | Mô tả | File | Đã fix? |
|---|-----|-------|------|---------|
| F1 | 🔴 NGHIÊM TRỌNG | **Hai instance `HardwareSerial(1)` cùng tồn tại:** `kline_driver.cpp:4` tạo `static HardwareSerial KLineSerial(1)` VÀ `FINAL_AUTOSCAN.cpp:207` tạo `HardwareSerial kline(KLINE_UART_PORT)` (port=1). Arduino HardwareSerial không an toàn với 2 instance cùng peripheral → undefined behavior; instance nào `.begin()` sau sẽ chiếm driver UART, instance kia trở thành zombie object. Hiện tại main.cpp không gọi `kline_begin()` trong normal flow (chỉ gọi trong FLASH cmd) nên **chưa crash**, nhưng khi chạy `flash` sẽ race. | `kline_driver.cpp:4` + `FINAL_AUTOSCAN.cpp:207` | ❌ Chưa |
| F2 | 🔴 NGHIÊM TRỌNG | **Flash payload length sai (chưa xác nhận spec):** `flash_manager.cpp:36` đặt `frame[3] = len + 4` (comment tự thú nhận "CHƯA XÁC NHẬN bằng Honda Keihin flash protocol spec"). Theo ISO 14230 thuần: `LEN = len + 3`. Nếu flash thật mà sai LEN byte → ECU reject hoặc ghi lệch địa chỉ → **brick ECU**. May mắn `STRICT_VERIFICATION=1` trong `config.h:33` đang chặn flash. | `flash_manager.cpp:36` | ❌ Chưa |
| F3 | 🟡 CẢNH BÁO | **Conflict ADC global state:** `power_service.cpp:10` `adc_init_calibration()` gọi `analogSetAttenuation(ADC_11db)` global; `FINAL_AUTOSCAN.cpp:247` `initADC()` cũng gọi cùng API. Hai module cùng cài ADC → lần sau thắng. Chưa crash vì main.cpp không gọi `adc_init_calibration` nữa, nhưng `flash_manager.cpp:51, :96` gọi `voltage_guard_check()` → `get_battery_voltage_mv()` → `adc_init_calibration()` → reconfigure ADC trong lúc AutoScan đang monitor. | `power_service.cpp:10-22` vs `FINAL_AUTOSCAN.cpp:241` | ⚠️ Phần nào (main đã bỏ gọi init, flash flow vẫn gọi) |
| F4 | 🟡 CẢNH BÁO | **`platformio.ini` không pin platform version** — `platform = espressif32` floating, có thể auto-upgrade sang v6+ → ESP-IDF v5 → `esp_adc_cal.h` bị remove → **build fail sau này**. | `platformio.ini:1` | ❌ Chưa |
| F5 | 🟡 CẢNH BÁO | **Flash timeout quá ngắn:** `flash_request_download()` và `flash_start_session()` đọc response với `P2_MAX_MS = 50ms` (`config.h:28`). ECU Honda/Yamaha khi chuyển chế độ flash có thể trả response pending >150ms → timeout sớm. | `flash_manager.cpp:12, :25` + `config.h:28` | ❌ Chưa |
| F6 | 🟡 CẢNH BÁO | **Non-ASCII trong `FINAL_AUTOSCAN.h`**: file claim "ASCII-clean" nhưng vẫn còn nhiều ký tự `?` ở comment (encoding UTF-8 bị thay thế). Hiện compiler không fail (comment), nhưng Git diff/review khó đọc, và nếu chuyển editor có thể sinh BOM → compile warning. | `FINAL_AUTOSCAN.h` toàn file | ⚠️ Claim fixed nhưng vẫn còn |
| F7 | 🟢 NHẸ | `FINAL_AUTOSCAN.h:62 MIN_VBAT_MV 11500` và `config.h:34 MIN_VOLTAGE_MV 11500` — trùng giá trị, khác tên. Redundant macro. | — | ❌ Chưa |
| F8 | 🟢 NHẸ | `main.cpp:61` tạo `g_db_mutex` trước; `database_manager.cpp:45-51` cũng tạo nếu null — đoạn 2 sẽ không chạy vì main đã khởi tạo, nên OK. Nhưng logic "self-create on first use" trong db manager là defensive pattern gây confuse. | `database_manager.cpp:45-51` | N/A (không phải bug) |
| F9 | ✅ OK | Database manager fallback path: `database_manager.cpp:85 g_db_is_fallback` đã được thêm để phân biệt static vs PSRAM buffer trước khi `delete` → **đã fix BUG#4** đúng. | — | ✅ OK |
| F10 | ✅ OK | `kline_driver.cpp:12 digitalWrite(PIN_KLINE_EN, LOW)` — đúng với datasheet L9637D (LOW=ACTIVE). Fix của phiên #4 được giữ. | — | ✅ OK |
| F11 | ✅ OK | `can_driver.cpp:25 twai_reconfigure_alerts(...)` — alerts đã được enable, `can_handle_errors_safe()` sẽ thực sự nhận được sự kiện. | — | ✅ OK |
| F12 | ✅ OK | TWAI recovery timeout 5s non-blocking (`can_driver.cpp:49-63`) — fix tốt, tránh deadlock. | — | ✅ OK |
| F13 | ✅ OK | `kline_driver.cpp:30` re-attach UART sau 5-baud init — fix BUG#5 được giữ. | — | ✅ OK |
| F14 | ✅ OK | Voltage divider hệ số `5545/1000` và ADC oversampling (20 mẫu `power_service`, 8 mẫu `AutoScan`) — công thức đúng. | — | ✅ OK |

---

## Vòng 4 — 2026-04-18 — Sửa lỗi hàng loạt

### Đã sửa

| # | Mức | File | Cách sửa | Build OK? |
|---|-----|------|----------|-----------|
| H1 | 🔴 | `Wiring_Schematic.md:124-125` | Đổi "LO...HIGH khi active" → "LO ở LOW khi active". Đổi SS34 → 1N5822 | N/A (doc) |
| H2 | 🟡 | `Wiring_Schematic.md:125` | Đổi "SS34 lỗi" → "1N5822 lỗi" | N/A |
| H3 | 🟡 | `BOM_List.md:67` | Đổi "XL1509" → "MP1584" | N/A |
| H4 | 🟡 | `BOM_List.md:31-33` | Trở 1kΩ: 5→3. Trở 470Ω: 3→1 (CH1 only) | N/A |
| F1 | 🔴 | `FINAL_AUTOSCAN.cpp:207` + `kline_driver.cpp:4` | Move `HardwareSerial kline(1)` ra khỏi anonymous namespace, dùng chung qua `extern` trong kline_driver. Thêm `kline.end()` trước `kline.begin()` để release driver sạch | ✅ |
| F3 | 🟡 | `flash_manager.cpp` + xoá `power_service.cpp` | Thay `voltage_guard_check()` → `flash_voltage_ok()` dùng `AutoScan::readVbat_mV()`. Xoá hoàn toàn `power_service.cpp` (deprecated, 0 caller). Xoá prototype trong config.h | ✅ |
| F4 | 🟡 | `platformio.ini:2` | Pin `platform = espressif32 @ 6.5.0` | ✅ |
| F5 | 🟡 | `config.h:36` + `flash_manager.cpp` | Thêm `P2_FLASH_TIMEOUT_MS = 2000` (tăng từ 50ms). Thay 3 chỗ dùng `P2_MAX_MS` trong flash_manager | ✅ |
| F6 | 🟡 | `FINAL_AUTOSCAN.h` | Thay 3351 ký tự `?` rác (runs 3+) bằng ASCII `-`. Các separator comment giờ readable | ✅ |
| F7 | 🟢 | `config.h:35` + `FINAL_AUTOSCAN.h` | `MIN_VBAT_MV` giờ là alias của `MIN_VOLTAGE_MV` (định nghĩa ở config.h). FINAL_AUTOSCAN.cpp include config.h | ✅ |

### Không sửa (cần quyết định từ anh)

| # | Mức | Lý do |
|---|-----|-------|
| F2 | 🔴 | `flash_manager.cpp:36 frame[3] = len + 4` — comment trong code ghi rõ "CHƯA XÁC NHẬN bằng Honda Keihin flash protocol spec — KHÔNG đổi nếu chưa có tài liệu". Theo ISO 14230 thuần nên là `len + 2` hoặc `len + 3` (tùy LEN có tính CS hay không). Em KHÔNG tự sửa vì sai sẽ **brick ECU thật** — cần anh tra spec Honda Keihin hoặc test pattern trên ECU đã hỏng. `STRICT_VERIFICATION=1` vẫn đang chặn flash → không gây hại đến khi bật cờ đó. |

### Build verify
```
RAM:   24676 / 327680 bytes (7.5%)
Flash: 355837 / 2097152 bytes (17.0%)
[SUCCESS] Took 9.07 seconds
```

---

## Vòng 3 — 2026-04-18 — Tổng hợp & Ưu tiên

### Liên kết lỗi HW↔FW

| Cặp liên quan | Ảnh hưởng |
|---------------|-----------|
| **H1** (doc LO=HIGH SAI) × **F10** (code LOW=ACTIVE ĐÚNG) | Doc mâu thuẫn code. **Code đúng, sửa doc**. Nếu ai đó tin doc sửa code → phá chức năng K-Line. |
| **H3** (BOM ghi XL1509) × Thực tế dùng MP1584 | Không ảnh hưởng runtime, nhưng khi debug hardware dễ nhầm. |
| **F1** (2 instance UART1) × BOM CH1 only | Chỉ có 1 kênh → đáng lẽ chỉ cần 1 driver. Duplicate là di sản từ kiến trúc cũ 2 kênh. |
| **F2** (flash LEN sai) × **F5** (timeout ngắn) | Cả hai ở flash flow. `STRICT_VERIFICATION=1` đang chặn → không trigger trên xe thực. Rủi ro tích tụ nếu ai disable flag để "test". |

### Danh sách ưu tiên sửa (theo thứ tự)

1. **H1** — Sửa `Wiring_Schematic.md:124` (LO=HIGH → LO=LOW active). 2 phút, chặn đứng rủi ro khi thợ lắp.
2. **F1** — Thống nhất UART1 owner: chọn 1 trong 2 (khuyến nghị bỏ `kline_driver.cpp` vì AutoScan đã là engine chính). Cần update `flash_manager.cpp` để gọi AutoScan API thay vì `kline_send_frame`.
3. **F2** — Verify Honda Keihin flash protocol spec rồi sửa `frame[3] = len + 3` (hoặc giữ nguyên nếu có spec confirm len+4). Trước khi flash xe thật bắt buộc phải resolve.
4. **F4** — Pin `platform = espressif32@6.5.0` trong `platformio.ini` để build reproducible.
5. **F5** — Tăng timeout flash response từ `P2_MAX_MS` → ít nhất `500ms` hoặc thêm `P3_FLASH_MS = 2000`.
6. **F3** — Refactor `voltage_guard_check()` dùng `AutoScan::readVbat_mV()` thay vì `get_battery_voltage_mv()`, xóa luôn `power_service.cpp::adc_init_calibration`.
7. **H2, H3** — Cập nhật text BOM + Wiring về 1N5822 / MP1584 (sửa tên trong comment).
8. **F6** — Normalize encoding `FINAL_AUTOSCAN.h` về ASCII thuần (xóa ký tự `?` rác).
9. **H4** — Giảm số lượng linh kiện trong BOM cho khớp CH1 only (thẩm mỹ, không gấp).
10. **F7** — Gộp `MIN_VBAT_MV` ↔ `MIN_VOLTAGE_MV` thành 1 macro (thẩm mỹ).

---

# 🔵 VÒNG 5 — TRACE TĨNH + TEST ECU ẢO (2026-04-18)

## 1. Build status sau Vòng 4 fixes
- **PlatformIO build**: `[SUCCESS] 9.07s`
- **RAM**: 24676 / 327680 bytes (7.5%)
- **Flash**: 355837 / 2097152 bytes (17.0%)
- **F1** (UART1 dual-owner) ✅ đã fix — `HardwareSerial kline` share extern giữa `FINAL_AUTOSCAN.cpp` và `kline_driver.cpp`
- **F2** (flash LEN) ⚠️ **CHƯA SỬA** — chờ user confirm spec Honda Keihin trước khi đổi `frame[3] = len + 4 → len + 3`. `STRICT_VERIFICATION=1` đang chặn flash → an toàn trong giai đoạn assembly.

## 2. Test ECU ảo (`99_ARCHIVE/S3Pro_08_quantrong_ORIGINAL/s3/ecu_simulator.py`)

| Profile | Noise mode | Pass rate | Retries | Ghi chú |
|--|--|--|--|--|
| Honda (sig `13 30 31 71`, KB1=0xEA KB2=0x8F) | clean | **50/50 (100%)** | 0 | Fast Init + Live Data OK |
| Yamaha (sig `84 6E 75 7F`, KB1=0xD5 KB2=0x7A) | chaos (jitter+bad_cs+partial+no_resp) | **50/50 (100%)** | 29 | Retry logic NRC 0x78 hoạt động tốt |

**Backend**: TCP port 19000 + Serial passthrough. Firmware parse đúng signature → map profile → gọi live PID.

## 3. Static trace — Firmware vs. real protocol

### ✅ Path đã verify đúng
| Path | Bytes | Kết luận |
|--|--|--|
| Honda Fast Init TX | `83 F1 10 C1 EA 8F BE` | ✅ `buildFrame()` + `calcCS()` match spec |
| Honda Fast Init RX | `91 F1 10 5A 13 30 31 71 00…D1` | ✅ sig extract `raw[4..7]` → `0x13303171` → bsearch hit `PROF_HONDA_RH850[0]` "HONDA_SH_150i" |
| Yamaha sig | `0x846E757F` | ✅ tier-1 dispatch (byte[0]==0x84) → `BRAND_GROUPS[2]` → bsearch → `PROF_YAMAHA[6]` "YAMAHA_NVX_BNV" |
| Honda Live Data | `89 F1 10 61 07 80 08 4C 3A 98 00 00 98` | ✅ SID 0x21 + PID 0x07 parse đúng |
| `sendRequest()` retry | NRC 0x78 (ResponsePending) | ✅ retry 10x, reset P2 timeout mỗi lần |
| CS validate | `calcCS(_rxBuf, n-1) != _rxBuf[n-1]` | ✅ reject frame hỏng, tăng `_csErrCount` |
| TWAI cleanup (R2) | `_canProbeAtBitrate()` | ✅ uninstall driver khi start/transmit fail — không leak |

### ⚠️ Path KHÔNG cover bởi simulator (cần bench test hardware)
| Path | Lý do | Risk |
|--|--|--|
| **Yamaha YDT Live Data** | Raw frame `84 40 13 06 01 {PID_H} {PID_L} 00 {CS}` với SID `0x01` + PID 16-bit (`0x2000/0x2002/0x2003/0x2005`) — simulator chỉ hỗ trợ SID 0x21 KWP standard, KHÔNG mô phỏng được Yamaha YDT custom frame | Trung bình — signature match OK, nhưng live data chưa có bằng chứng hoạt động trên ECU thật. Cần test với NVX/YZF thật. |
| **Suzuki SDT** (addr 0x11) | Simulator không có profile Suzuki | Chưa verify — dùng `SID_READ_DATA_VENDOR (0x01)` + 1-byte PID (`0x01/0x03/0x04/0x05`). Code path logic đã đúng KWP, nhưng timing + addr 0x11 cần xe thật. |
| **Harley CAN** (OBD-II ISO 15765) | Simulator là KWP K-Line, không có TWAI mô phỏng | Chưa verify — `phase_CANProbe()` probe 500k/250k + request `02 01 00` → expect `41 00`. Logic match spec OBD-II PID 0x00 supported PIDs. Cần Harley thật hoặc CAN bus analyzer. |
| **5-Baud Init** | Simulator chỉ dùng Fast Init | `kline_5baud_init()` bit-bang 200ms/bit qua GPIO — logic đúng spec ISO 14230, nhưng timing bit-bang cần scope verify trên hardware. |

### 🔍 Các điểm cần user xác nhận
1. **ADDR_FUNCTIONAL (0x33)** — firmware broadcast với 0x33. Simulator không check TGT → accept. ECU thật có thể dùng 0x10/0x11 physical. Kiểm tra Honda/Yamaha/Suzuki spec phần "functional addressing".
2. **`_activeEcuAddr` chuyển context** — sau Fast Init, StopComm dùng active addr (N1 fix). Verify bằng cách trace trong test integration.
3. **CAN bitrate restore** — sau `phase_CANProbe()` fail, re-install @ 500k. Nếu sau đó có phase khác cần CAN → OK. Nếu không → harmless.

## 4. Trạng thái module sẵn sàng lắp ráp

| Hạng mục | Trạng thái |
|--|--|
| Sơ đồ chân + BOM | ✅ Đã fix H1/H2/H3/H4 |
| Firmware build | ✅ PASS (17% flash, 7.5% RAM) |
| UART1 conflict | ✅ Fixed (F1) |
| ADC calibration | ✅ Unified qua `AutoScan::readVbat_mV()` (F3) |
| Voltage guard | ✅ `flash_voltage_ok()` hoạt động với hysteresis |
| Honda path | ✅ Verify qua simulator (100% clean) |
| Yamaha sig match | ✅ Verify qua simulator (100% chaos) |
| Yamaha live PID | ⚠️ **Chưa test** — cần xe thật |
| Suzuki | ⚠️ **Chưa test** — cần xe thật |
| Harley CAN | ⚠️ **Chưa test** — cần xe thật hoặc CAN analyzer |
| Flash protocol (F2) | 🔴 **Chờ Honda Keihin spec** — không flash thật cho tới khi confirm |

## 5. Khuyến nghị trước khi lắp ráp

1. **GO-AHEAD lắp module vật lý**: firmware + schematic + BOM đã pass build và logic trace. Có thể assemble và test với Honda trước (path được verify nhiều nhất).
2. **Không flash ECU thật** cho tới khi F2 được confirm (giữ `STRICT_VERIFICATION=1`).
3. **Bench test sequence đề xuất**:
   - Phase 1: Honda SH-150i → verify Fast Init + Live Data (full path đã verify qua sim).
   - Phase 2: Yamaha NVX → verify YDT raw frame (path chưa verify).
   - Phase 3: Suzuki → verify addr 0x11 + per-PID SID 0x01.
   - Phase 4: Harley → verify CAN 500k/250k dual probe.
4. **Logic analyzer scope trên GPIO17 (TX)** trong phase 1 để confirm 5-baud timing nếu dùng `kline_5baud_init()`.
