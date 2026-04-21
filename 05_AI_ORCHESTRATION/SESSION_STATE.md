# Nova S3 Pro — Trạng thái dự án
> Cập nhật: **2026-04-20** · Phiên #9 · Đọc file này trước khi làm bất cứ gì

---

## TIẾN ĐỘ

```
✅ Setup  →  ✅ Code  →  ✅ Build v6.3  →  🔧 Lắp ráp  →  ⏳ Flash v6.3 + FS lại 1 lần  →  ⏳ Test trên xe
```

**Trạng thái hiện tại:** Firmware **v6.3.0+BLE+OTA** đã flash + verified trên COM6.
- RAM 14.0%, Flash 48.1% / 2MB ota_0; LittleFS 18448B JSON loaded vào PSRAM @ offset 0x410000
- BLE advertising OK; handlers `version` / `ota_begin` / `ota_end` / `mode_*` phản hồi đúng trên cả Serial + BLE
- Webapp v7.0 F1-theme BLE-only + Firebase + OTA `06_WEBAPP/nova_s3_app.html`
- SHA256 firmware.bin (985.4 KB): `57d74a4c4e19eda512625e3cb0272d0ffba07178a4693be7271b90c920b20b26`

---

## VIỆC CẦN LÀM (theo thứ tự ưu tiên)

| # | Ưu tiên | Việc | Ai làm | Ghi chú |
|---|---------|------|--------|---------|
| 1 | 🔴 CAO | Lắp ráp phần cứng | Anh | Theo `NOVA_S3_MASTER_BUILD.html` + `ASSEMBLY_V2.4.md` |
| 2 | ✅ XONG | Flash firmware v6.3+OTA | ~~Claude~~ | Phiên #9 — verified qua Serial v6.3.0 |
| 3 | ✅ XONG | Flash LittleFS (0x410000) | ~~Claude~~ | Phiên #9 — DB DTC load 18448B PSRAM |
| 3b| 🟡 TB | Firebase rules + upload .bin + /firmware/latest | Anh | Paste `06_WEBAPP/firebase_rules.json` → RTDB rules; chạy `python tools/publish_firmware.py 6.3.0 <URL>` (cần Database Secret hoặc service account) |
| 4 | 🟡 TB | Test Honda K-Line | Anh (xe) | Winner / Wave / Vario — dùng webapp BLE |
| 4 | 🟡 TB | Test Yamaha K-Line | Anh (xe) | NVX / Exciter |
| 5 | 🟡 TB | Test Suzuki K-Line | Anh (xe) | Raider FI |
| 6 | 🟢 THẤP | K-Line CH2 firmware (GPIO15/14) | Qwen | `src/kline_driver.cpp` — dự phòng tương lai |
| 7 | 🟢 THẤP | Harley VIN Decoder | Claude + Qwen | `D:\Smart\HD\HD_PLAN.md` |

---

## ĐÃ HOÀN THÀNH

| Phiên | Ngày | Nội dung |
|-------|------|----------|
| #1–2 | 12/04 | Tái cấu trúc dự án, viết toàn bộ firmware, BUILD SUCCESS lần đầu |
| #3 | 13/04 | Orchestrator v2 — Smart Routing Claude × Qwen |
| #4 | 14/04 | Sửa 6 bug compile, tích hợp AutoScan engine, BUILD SUCCESS |
| #5 | 16/04 | Xác nhận linh kiện thực tế, cập nhật BOM V2.4-ACTUAL, sơ đồ sửa |
| #6 | 18/04 | Audit source → sửa 4 lỗi (DB fallback, flash LEN, dead code, encoding) |
| #7 | 19/04 | Tích hợp DTC Database từ CSV — lookup tên lỗi tiếng Việt vào firmware |
| #8 | 20/04 | Webapp mobile-first + BLE firmware v6.2 + Anti-brick [A1-A8] + Flash verified |
| #9 | 20/04 | Webapp F1 v7.0 BLE-only + Firebase RTDB/Storage + firmware v6.3 OTA qua BLE |

**Phiên #8 chi tiết (việc lớn nhất đến giờ):**
- **Webapp mobile-first** `06_WEBAPP/nova_s3_app.html` (~48KB, 1 file):
  - 5 screens (home/live/dtc/mode/cfg) + bottom navbar
  - 3 nguồn data: **BLE** (Web Bluetooth, ưu tiên), **USB** (Web Serial), **Demo** (sim)
  - Auto-fallback Demo khi không có BLE/USB
  - Parser P6-[HYSGM] format từ firmware
  - Test suite: `C:\Users\Admin\webapp-test\test_full.js` — 41/41 pass, 0 errors
- **Firmware v6.2+BLE** (Nordic UART Service):
  - File mới: `include/ble_bridge.h` + `src/ble_bridge.cpp`
  - UUID NUS: Service `6E400001-...`, RX `...0002`, TX `...0003`
  - `main.cpp`: shared `processCommand()` cho Serial + BLE; `uout()` echo cả 2
  - Live monitor stream BLE: `[P6-M] RPM=... TPS=... ECT=... VBAT_HW=... ECU=...`
  - Tên device: `Nova-S3-XXXX` (XXXX = 4 ký tự cuối MAC)
  - Heap free: 253744B; PSRAM free: 7337351B
  - Flash 47.8% (1002409/2097152 bytes partition factory)
- **Anti-brick flash_manager [A1-A8]:**
  - [A1] Kích thước bin: 1KB ≤ size ≤ 256KB
  - [A2] `parse_nrc()` + `nrc_name()` — đọc NRC tử tế
  - [A3] NRC 0x33 (securityAccessDenied) / 0x35 (invalidKey) → **hard_abort, KHÔNG retry**
  - [A4] `esp_task_wdt_reset()` trong block loop (WDT 20s)
  - [A5] `_lowVbatStrikes` — 2 lần VBAT thấp = hard_abort
  - [A6] `bin_header_sane()` — reject bin all-0x00 / all-0xFF 16 byte đầu
  - [A8] Verify file read byte count
- **Bug đã fix:** `ESP_PWR_LVL_P7` không tồn tại trong arduino-esp32 core 2.0.14 → đổi `P9`
- Thêm `XE_MAY_FI_DATABASE.db` + `XE_MAY_FI_ERRORS_FULL.csv` (2884 mã, 5 hãng xe)
- Tạo `tools/csv_to_json.py` — script lọc CSV → JSON (chỉ Honda/Yamaha/Suzuki, 93 mã chuẩn P/C/B/U)
- Tạo `04_FIRMWARE_SRC/data/ecu_data.json` — 15.1KB, sẵn flash vào LittleFS
- Thêm `dtc_bytes_to_str()` + `lookup_dtc()` vào `database_manager.cpp`
- Thêm 2 prototype vào `config.h`
- Cập nhật `printResult()` trong `FINAL_AUTOSCAN.cpp` — in tên lỗi thay vì hex thuần
- BUILD SUCCESS: RAM 6.3%, Flash 17.0% (tăng 0.1% so với v6.1.0)

---

## HARDWARE CHỐT (BOM V2.4-ACTUAL)

| Linh kiện | Giá trị xác nhận |
|-----------|-----------------|
| MCU | ESP32-S3 WROOM-1 **N8R16** (8MB Flash + 16MB PSRAM) |
| Buck converter | Module **MP1584EN** (12V→5V, 3A) — chỉnh 5V trước khi nối |
| K-Line IC | **1× L9637D** CH1 only (GPIO17/16/13) — CH2 dự phòng sau |
| CAN IC | **SN65HVD230 Module** — chân RS bắt buộc nối GND |
| Diode nguồn | **1N5822** THT DO-201 (thay SS34) — vạch trắng vào trong |
| Board | **9×15cm** đục lỗ |

**Sơ đồ lắp ráp:** `ASSEMBLY_V2.4.md` + `NOVA_S3_MASTER_BUILD.html` — file chân lý duy nhất.

---

## KỸ THUẬT CẦN BIẾT (quan trọng — không lặp lại lỗi cũ)

| Vấn đề | Đúng |
|--------|------|
| L9637D LO pin | `LOW = ACTIVE`, `HIGH = SLEEP` |
| ADC API | Dùng `esp_adc_cal.h` — KHÔNG dùng `adc_oneshot.h` (ESP-IDF v5) |
| VBAT hệ số | `vmv × 5545 / 1000` (chia áp 10kΩ/2.2kΩ) |
| GPIO10 | Chỉ VBAT ADC — không hàn gì thêm vào chân này |
| PSRAM init | `board_build.arduino.memory_type = qio_opi` — bắt buộc trong platformio.ini |
| ArduinoJson | Dùng **v6.21.x** — v7 không có `BasicJsonDocument` |
| Flash LEN | `len+2` theo ISO 14230 (SID + seq + data, CS không tính vào LEN) |
| GPIO cấm | GPIO 26–32 (PSRAM nội bộ), GPIO 45, 46 |
| Flash filesystem | Phải chạy `pio run --target uploadfs` riêng sau khi upload firmware |
| BLE power level | `ESP_PWR_LVL_P9` (+9dBm) — **P7 KHÔNG tồn tại** trong core 2.0.14 |
| BLE chunk size | 20 byte (MTU mặc định NUS) + delay 4ms giữa chunk — tránh nghẽn notify |
| BLE mutex | RX queue phải dùng `xSemaphoreTake` — callback chạy Core 0, loop Core 1 |
| BLE byte sink | OTA binary đi qua `setByteSink(fn)` trước line-buffer; fn trả số byte đã ăn |
| OTA partition | 2 app slot 2MB (ota_0/ota_1) + otadata — không còn `factory` |
| OTA protocol | `ota_begin <sz> <sha>` → `OTA_ACK:0` → binary chunks → `ota_end` → `OTA_DONE` |
| partitions.csv | CHỈ dùng ASCII, pio parser lỗi UTF-8 (cp1252 decode error) |

---

## LỆNH NHANH

```bash
# Build
cd D:\Smart\Nova-S3-Production\04_FIRMWARE_SRC && pio run

# Flash firmware (cắm USB trước)
cd D:\Smart\Nova-S3-Production\04_FIRMWARE_SRC && pio run --target upload

# Flash database LittleFS (BẮT BUỘC làm 1 lần)
cd D:\Smart\Nova-S3-Production\04_FIRMWARE_SRC && pio run --target uploadfs

# Serial monitor
cd D:\Smart\Nova-S3-Production\04_FIRMWARE_SRC && pio device monitor

# Tái tạo JSON từ CSV (nếu CSV cập nhật)
python D:\Smart\Nova-S3-Production\tools\csv_to_json.py

# Verify firmware đang chạy (BLE advertising) sau flash
python C:\Users\Admin\webapp-test\verify_boot.py COM6

# Test webapp headless (41 assertions)
cd C:\Users\Admin\webapp-test && node test_full.js
```

---

## DÙNG WEBAPP QUA BLE (ngoài xe, không cần laptop)

1. Cắm Nova S3 vào xe (nguồn 12V từ ắc-quy, cáp K-Line vào giắc chẩn đoán)
2. Mở **Chrome Android** hoặc **Edge**, vào file `06_WEBAPP/nova_s3_app.html`
   (có thể host local: `python -m http.server 8765` rồi `http://<IP-PC>:8765/...` hoặc copy file về điện thoại)
3. Bấm chọn nguồn **BLE** trên navbar → bấm **Kết nối** → chọn `Nova-S3-XXXX`
4. Dấu hiệu đã kết nối: chip góc phải hiển thị **BLE** màu xanh, gauge bắt đầu cập nhật
5. Điện thoại phải bật Bluetooth + Location (Android yêu cầu)

---

## CẤU TRÚC FILE QUAN TRỌNG

```
D:\Smart\Nova-S3-Production\
├── ASSEMBLY_V2.4.md             ← BOM + sơ đồ đấu nối (chuẩn chốt)
├── NOVA_S3_MASTER_BUILD.html    ← Sơ đồ lắp ráp visual (dùng khi hàn)
├── XE_MAY_FI_ERRORS_FULL.csv   ← Nguồn dữ liệu DTC gốc (2884 mã, 5 hãng)
├── XE_MAY_FI_DATABASE.db       ← SQLite DB (dùng cho app PC/Android sau)
├── tools\
│   └── csv_to_json.py          ← Script tạo lại ecu_data.json
├── 04_FIRMWARE_SRC\
│   ├── data\ecu_data.json      ← DB DTC 15.1KB — flash vào LittleFS
│   ├── include\config.h        ← GPIO, timing, prototypes
│   ├── include\FINAL_AUTOSCAN.h← Header engine
│   ├── include\ble_bridge.h    ← [MỚI v6.2] Nordic UART API
│   └── src\
│       ├── main.cpp            ← Entry + processCommand() shared Serial/BLE
│       ├── ble_bridge.cpp      ← [MỚI v6.2] NUS service + queue mutex
│       ├── FINAL_AUTOSCAN.cpp  ← Engine chính (6 phase + printResult)
│       ├── kline_driver.cpp    ← K-Line CH1 (GPIO17/16/13)
│       ├── database_manager.cpp← PSRAM JSON DB + lookup_dtc()
│       └── flash_manager.cpp   ← Flash ECU + [A1-A8] anti-brick
├── 06_WEBAPP\
│   └── nova_s3_app.html        ← Webapp mobile-first (BLE/USB/Demo)
└── 05_AI_ORCHESTRATION\
    ├── SESSION_STATE.md        ← File này — đọc đầu tiên mỗi phiên
    └── orchestrator.py         ← Điều phối Claude + Qwen
```
