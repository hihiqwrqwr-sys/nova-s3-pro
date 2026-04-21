# NOVA_S3_CONTROL.md
# Trung Tâm Điều Khiển Dự Án Nova S3 Pro
# Cập nhật: 2026-04-12 | Phiên bản: 2.0 (Tái cấu trúc Production)

> **Mục đích:** File này là BỘ NHỚ TRUNG TÂM của dự án.
> Mọi AI (Claude, Qwen, Gemini, Aistudio) đều PHẢI đọc file này trước khi làm việc.
> Không cần đọc lại từng file nguồn — tất cả thông tin quan trọng đã được tổng hợp ở đây.

---

## 📂 FILE STRUCTURE & LINKS
> **Hướng dẫn cho AI:** Đọc mục này trước. Đây là bản đồ toàn bộ dự án sau khi tái cấu trúc.
> Khi cần thông tin gì, mở đúng file bên dưới — không cần tìm kiếm thêm.

### Cấu trúc thư mục gốc
```
D:\Smart\Nova-S3-Production\
   ├── 01_MASTER_CORE\
   │    └── NOVA_S3_CONTROL.md          ← FILE NÀY (đọc đầu tiên)
   ├── 02_HARDWARE_V2.3\
   │    ├── BOM_List.md                 ← Danh sách linh kiện V2.3 (chốt 100%)
   │    └── Wiring_Schematic.md         ← Sơ đồ đấu nối chi tiết V2.3
   ├── 03_DOCUMENTATION\
   │    ├── AUDIT_LOG.md                ← Lịch sử sửa lỗi kỹ thuật
   │    └── MARKET_ANALYSIS.md          ← Phân tích thị trường & định vị sản phẩm
   ├── 04_FIRMWARE_SRC\
   │    ├── FINAL_AUTOSCAN.h            ← Header v4.0.0 (pinout, timing, structs)
   │    └── FINAL_AUTOSCAN.cpp          ← Implementation 6-phase scan engine
   ├── 05_AI_ORCHESTRATION\
   │    ├── SESSION_STATE.md        ← BỘ NHỚ PHIÊN LÀM VIỆC (Claude+Qwen đọc)
   │    ├── PROGRESS_LOG.md         ← Lịch sử toàn bộ task đã làm
   │    ├── orchestrator.py         ← Bộ điều phối AI chính
   │    ├── qwen_client.py          ← Giao tiếp Qwen via Ollama
   │    ├── task_runner.py          ← Thực thi lệnh trên PC
   │    └── setup_qwen.bat          ← Cài Qwen model lần đầu
   └── 99_ARCHIVE\
        └── (Tất cả file cũ — KHÔNG XÓA)
```

### Đường dẫn tuyệt đối đến các file quan trọng

| Mục đích | Đường dẫn tuyệt đối |
|----------|---------------------|
| **[Trung tâm điều khiển]** | `D:\Smart\Nova-S3-Production\01_MASTER_CORE\NOVA_S3_CONTROL.md` |
| **[Linh kiện BOM V2.3]** | `D:\Smart\Nova-S3-Production\02_HARDWARE_V2.3\BOM_List.md` |
| **[Sơ đồ đấu nối V2.3]** | `D:\Smart\Nova-S3-Production\02_HARDWARE_V2.3\Wiring_Schematic.md` |
| **[Lịch sử lỗi kỹ thuật]** | `D:\Smart\Nova-S3-Production\03_DOCUMENTATION\AUDIT_LOG.md` |
| **[Phân tích thị trường]** | `D:\Smart\Nova-S3-Production\03_DOCUMENTATION\MARKET_ANALYSIS.md` |
| **[Firmware Header v4.0]** | `D:\Smart\Nova-S3-Production\04_FIRMWARE_SRC\FINAL_AUTOSCAN.h` |
| **[Trạng thái phiên AI]** | `D:\Smart\Nova-S3-Production\05_AI_ORCHESTRATION\SESSION_STATE.md` |
| **[Lịch sử task AI]** | `D:\Smart\Nova-S3-Production\05_AI_ORCHESTRATION\PROGRESS_LOG.md` |
| **[Firmware Source v4.0]** | `D:\Smart\Nova-S3-Production\04_FIRMWARE_SRC\FINAL_AUTOSCAN.cpp` |

### Khi nào đọc file nào?
- **Bắt đầu phiên làm việc mới** → Đọc file này (`NOVA_S3_CONTROL.md`)
- **Hỏi về linh kiện / pinout** → Mở `BOM_List.md`
- **Hỏi về cách đấu dây / hàn mạch** → Mở `Wiring_Schematic.md`
- **Hỏi về lỗi đã từng gặp** → Mở `AUDIT_LOG.md`
- **Hỏi về so sánh thị trường** → Mở `MARKET_ANALYSIS.md`
- **Hỏi về logic firmware / code** → Mở `FINAL_AUTOSCAN.h` và `.cpp`

---

# MỤC LỤC

- [MỤC A — Cache Bộ Nhớ Dự Án](#mục-a--cache-bộ-nhớ-dự-án)
- [MỤC B — Báo Cáo Kiểm Tra Chéo Claude × Qwen](#mục-b--báo-cáo-kiểm-tra-chéo-claude--qwen)
- [MỤC C — Tự Động Đẩy GitHub (CI/CD)](#mục-c--tự-động-đẩy-github-cicd)
- [MỤC D — Dashboard Quản Lý Dự Án](#mục-d--dashboard-quản-lý-dự-án)

---

# MỤC A — Cache Bộ Nhớ Dự Án
> Đọc mục này thay vì mở từng file. Dữ liệu được cập nhật sau mỗi phiên làm việc.

## A1. Thông Tin Dự Án

| Trường | Giá trị |
|--------|---------|
| Tên dự án | Nova S3 Pro |
| Mục tiêu | Thiết bị chẩn đoán ECU xe máy (Honda / Yamaha / Suzuki) |
| Phần cứng | ESP32-S3 WROOM-1 N8R16 (8MB Flash, 16MB PSRAM) |
| Firmware | ESP-IDF v5.x + FreeRTOS |
| Phiên bản firmware | v1.0.0 |
| Phiên bản FINAL_AUTOSCAN | v4.0.0 (2026-04-09) |
| Board phần cứng | v2.3 |
| Cloudflare Worker | nova-s3 |
| Ngày tạo control file | 2026-04-11 |

## A2. Đường Dẫn Thư Mục Quan Trọng

```
D:\Smart\S3Pro_08 quantrong\          ← THƯ MỤC GỐC DỰ ÁN NÀY
  ├── NOVA_S3_CONTROL.md              ← FILE NÀY (trung tâm điều khiển)
  ├── 02_FIRMWARE\
  │   ├── FINAL_AUTOSCAN.h            ← Header v4.0.0 (pinout, timing, structs)
  │   └── FINAL_AUTOSCAN.cpp          ← Implementation 6-phase scan engine
  ├── 05_DOCS\
  │   ├── FINAL_PRODUCT.md            ← Kiến trúc, confidence scoring, bug list
  │   └── GEMINI_REVIEW_PROMPT.md     ← Prompt gửi Gemini review 6 điểm kỹ thuật
  └── AI đã chỉnh sửa\
      ├── Aistudio chỉnh sửa\
      │   └── MÃ NGUỒN FINAL_FLASH v4.0.txt
      └── Qween chỉnh sửa\
          ├── file DTC 6.1\           ← .cpp, .json, .py, .yaml, virtual_ecu.py
          └── file DTC 6.2\           ← .cpp (3), .json (4), .py (2), .yaml

C:\Users\Admin\Desktop\s3\            ← THƯ MỤC TOOLS & DATA
  ├── s3pro_firmware\                 ← Firmware ESP-IDF chính
  │   ├── main\main.c                 ← Entry point FreeRTOS
  │   ├── components\autoscan\        ← ECU DB + lookup (19 signatures)
  │   ├── components\can_bus\         ← TWAI driver
  │   ├── components\kline\           ← K-Line ISO 14230 driver
  │   ├── components\wifi_ota\        ← WiFi + OTA update
  │   └── partitions.csv              ← Flash layout 8MB
  ├── !_ECU_DATABASE.json             ← Master ECU DB (690KB, 19 signatures)
  ├── !_AUTOSCAN_TABLE.csv            ← Bảng tổng hợp auto-scan
  ├── ecu_simulator.py                ← K-Line ECU simulator v2.0.0
  ├── ecu_converter.py                ← .bin/.hex → .txt/.csv
  ├── wrangler.toml                   ← Cloudflare Worker config
  ├── .github\workflows\deploy.yml   ← GitHub Actions CI/CD
  └── README.md                       ← Tài liệu tổng hợp (tạo 2026-04-11)
```

## A3. Phần Cứng — GPIO Map & Linh Kiện Chính

| GPIO | Chức năng | Kết nối |
|------|-----------|---------|
| 16 | UART1-RX | L9637D CH1 (K_OUT) |
| 17 | UART1-TX | L9637D CH1 (K_IN) qua 1kΩ |
| 14 | UART2-RX | L9637D CH2 (K_OUT) |
| 15 | UART2-TX | L9637D CH2 (K_IN) qua 1kΩ |
| 13 | K-Line EN | L9637D Pin 3 (LO) |
| 12 | CAN-TX (TWAI) | SN65HVD230 Pin D |
| 11 | CAN-RX (TWAI) | SN65HVD230 Pin R |
| 1  | ADC VBAT | Bộ chia áp 12V |

**Linh kiện chính:** 2× L9637D (K-Line) · SN65HVD230 (CAN) · XL1509-5V · AMS1117-3.3 · 1N5819 · TVS 1.5KE33A · Fuse 1A

## A4. ECU Database — 16 Signatures Đã Biết

| Signature | Hãng | Model | Protocol | Flash |
|-----------|------|-------|----------|-------|
| 846E757F | Yamaha | NVX BNV variant | YAMAHA_YDT | 26KB |
| 53535353 | Yamaha | NVX 155 / Aerox 155 | YAMAHA_YDT | 128KB |
| 41A93755 | Yamaha | NVX 155 / Aerox 155 | YAMAHA_YDT | 256KB |
| F8CE6366 | Yamaha | YZF-R series | YAMAHA_YDT | 26KB |
| 4D8E6366 | Yamaha | YZF-R series | YAMAHA_YDT | 26KB |
| 33334577 | Yamaha | YZF-R series | YAMAHA_YDT | 8KB |
| 13303171 | Honda | SH/SA series RH850 | HONDA_HDS | 1MB |
| 80070848 | Honda | SH/SA series RH850 | HONDA_HDS | 1MB |
| 08F16366 | Suzuki | Raider 150 | SUZUKI_SDT | 26KB |
| 00000AAF | UNKNOWN | NVX BNV variant | YAMAHA_YDT | 8KB |
| 33333BBA | UNKNOWN | NVX BNV variant | YAMAHA_YDT | 8KB |
| FF906360 | UNKNOWN | — | UNKNOWN | 26KB |
| A27A6363 | UNKNOWN | — | UNKNOWN | 14KB |
| 8C8B6364 | UNKNOWN | — | UNKNOWN | 96KB |
| 9D808167 | UNKNOWN | — | UNKNOWN | 96KB |
| FC733347 | UNKNOWN | — | UNKNOWN | 14KB |

## A5. FINAL_AUTOSCAN — Kiến Trúc 6-Phase

```
run()
 ├─ PRE  : VBAT check ≥ 11.5V
 ├─ Ph.1 : Fast Init (25ms LOW + 25ms HIGH)         → Honda / Suzuki
 ├─ Ph.2 : 5-Baud Init fallback (0x33 / 0x94 @5bps) → Yamaha
 ├─ Ph.3 : SID 0x1A / 0x21  ECU-ID read
 ├─ Ph.4 : 4-byte signature match → EcuProfile
 ├─ Ph.5 : CAN probe 0x7DF OBD2                     → Harley-Davidson
 └─ Ph.6 : Live data sample + DTC read
```

**Confidence:** ≥70 = High · 35–69 = Medium · <35 = Unknown

**ISO 14230 Timing:**
```
T_FAST_INIT_LOW_US  = 25000  (TiniL 25ms)
T_FAST_INIT_HIGH_US = 25000  (TiniH 25ms)
T_P2_RESPONSE_MS    = 150    (timeout chờ ECU)
T_P3_MIN_MS         = 55
T_5BAUD_BIT_MS      = 200    (200ms/bit @ 5bps)
```

---

# MỤC B — Báo Cáo Kiểm Tra Chéo Claude × Qwen
> Ghi lại kết quả mỗi lần hai AI kiểm tra chéo nhau. Thêm dòng mới sau mỗi phiên.

## B1. Lịch Sử Phiên Bản FINAL_AUTOSCAN

| Phiên bản | AI thực hiện | Ngày | Thay đổi chính |
|-----------|-------------|------|----------------|
| v2.0.0 | Claude | 2026-04-07 | Tổng hợp claudescan + Qwen codebase, fix 5 bug gốc |
| v3.0 | Gemini | — | mutex, ADC, int-math, PSRAM, task, DiagResult; fast-init µs, echo-cancel, CS |
| v4.0.0 | Qwen | 2026-04-09 | [Q1] HW Silence UART_MODE_RS485_HALF_DUPLEX; [Q2] Two-tier bsearch O(log N); [Q3] NRC mapping ISO 14230-3 |
| v4.0 Alt | Aistudio | 2026-04-09 | esp_timer busy-wait µs; NRC 0x78 retry ×10; Fast Init GPIO manual pulse |

## B2. Bug Đã Được Phát Hiện & Fix

| # | Mô tả Bug | Phát hiện bởi | Trạng thái |
|---|-----------|--------------|-----------|
| 1 | KB1/KB2 parse tại offset cố định [4] | Claude | ✅ Fixed — scan toàn response |
| 2 | UART re-attach thiếu settle time | Claude | ✅ Fixed — thêm 50ms delay |
| 3 | Echo stash không reset giữa frame | Claude | ✅ Fixed — `_echoStashLen=0` |
| 4 | `0x81` gửi bare không có KWP header | Claude | ✅ Fixed — dùng `buildFrame()` |
| 5 | ECU_DB trong PROGMEM không compare được | Claude | ✅ Fixed — dùng RAM array |
| 6 | Echo vẫn xuất hiện ở phần mềm | Qwen | ✅ Fixed — UART_MODE_RS485_HALF_DUPLEX |
| 7 | Lookup tuyến tính O(N) chậm | Qwen | ✅ Fixed — two-tier bsearch O(log N) |
| 8 | delay() Arduino không đủ µs chính xác | Aistudio | ✅ Fixed — esp_timer_get_time() |
| 9 | ECU NRC 0x78 không được xử lý | Aistudio | ✅ Fixed — retry ×10, delay 200ms |

## B3. Điểm Đang Chờ Xác Nhận (Open Issues)

| # | Vấn đề | Giao cho | Hạn |
|---|--------|---------|-----|
| 1 | Fast Init: `delay()` có đủ µs chính xác? | Gemini review | — |
| 2 | 5-Baud W5: ECU không gửi complement KB1 → abort? | Gemini review | — |
| 3 | Echo stash 8 bytes có đủ không? | Gemini review | — |
| 4 | CAN Harley: probe 250kbps lẫn 500kbps? | Gemini review | — |
| 5 | VBAT threshold: 11.5V hay 12.0V (Honda SM)? | Gemini review | — |
| 6 | Test thực tế Honda Winner/Vario (Fast Init path) | Người dùng | — |
| 7 | Test thực tế Yamaha NVX (5-Baud path) | Người dùng | — |

## B4. Kết Quả Kiểm Tra Chéo (cập nhật thêm sau mỗi phiên)

```
[2026-04-11] Claude đọc lại toàn bộ code Qwen v4.0.0:
  → HW Silence: CONFIRMED OK
  → Two-tier bsearch: CONFIRMED OK (cần kiểm tra sort order array)
  → NRC mapping: CONFIRMED OK
  → KLINE_RX_PIN trong Aistudio = GPIO18 (khác FINAL_AUTOSCAN.h dùng GPIO16) ← CẦN THỐNG NHẤT
```

---

## B5. AUDIT REPORT — Claude Code Review v1.0
> Ngày: 2026-04-11 | Quét file: FINAL_AUTOSCAN.h + FINAL_AUTOSCAN.cpp (v4.0.0)
> Tổng số vấn đề tìm thấy: **8** | Nghiêm trọng: 3 | Trung bình: 3 | Nhỏ: 2

---

### [BUG-01] ❌ NGHIÊM TRỌNG — NRC 0x78 không được xử lý trong `sendRequest()`
```
Vị trí  : FINAL_AUTOSCAN.cpp — hàm sendRequest(), dòng 278–283
Vấn đề  : Khi ECU trả NRC 0x78 (requestCorrectlyReceived-ResponsePending),
           ISO 14230-3 §7.5 yêu cầu tester PHẢI đợi và đọc lại response —
           ECU đang bận xử lý, chưa có dữ liệu. Code hiện tại coi đây là
           lỗi và return -1 ngay, khiến Honda RH850 (SH 150i, PCX) luôn
           thất bại ở bước đọc ECU-ID.
Chuẩn   : ISO 14230-3 §7.5 — NRC 0x78 = pending, không phải lỗi
Fix     :
    int sendRequest(...) {
        for (int retry = 0; retry < 10; retry++) {
            // ... gửi request, nhận response ...
            if (_rxBuf[0] == SID_NEG_RESP) {
                uint8_t nrc = _rxBuf[2];
                _lastNRC = nrcToDiag(nrc);
                if (nrc == 0x78) {          // Response Pending
                    delay(200);             // Đợi ECU xử lý thêm
                    continue;               // Đọc lại, KHÔNG gửi lại request
                }
                return -1;                  // NRC khác → lỗi thật
            }
            break;
        }
    }
```

---

### [BUG-02] ❌ NGHIÊM TRỌNG — CAN chỉ probe 500kbps, bỏ sót Harley Twin Cam
```
Vị trí  : FINAL_AUTOSCAN.cpp — AutoScan::begin(), dòng 494
           twai_timing_config_t tc = TWAI_TIMING_CONFIG_500KBITS();
Vấn đề  : Harley-Davidson dùng 2 tốc độ CAN khác nhau:
           • Milwaukee-Eight (2017+)  → 500 kbps
           • Twin Cam (2008–2016)     → 250 kbps
           Hiện tại chỉ khởi động 500kbps → Twin Cam không nhận dạng được.
Chuẩn   : ISO 15765-4 cho phép cả 250kbps và 500kbps
Fix     :
    DiagResult phase_CANProbe(ScanResult& r) {
        const uint32_t speeds[] = {500, 250};   // Thử 500k trước
        for (auto spd : speeds) {
            twai_stop(); twai_driver_uninstall();
            twai_timing_config_t tc = (spd == 500)
                ? TWAI_TIMING_CONFIG_500KBITS()
                : TWAI_TIMING_CONFIG_250KBITS();
            twai_driver_install(&gc, &tc, &fc);
            twai_start();
            // ... gửi 0x7DF và kiểm tra response ...
            if (response_ok) { r.canBitrate = spd; return DiagResult::OK; }
        }
    }
```

---

### [BUG-03] ❌ NGHIÊM TRỌNG — `dataStart` tính sai với frame Honda HDS dài
```
Vị trí  : FINAL_AUTOSCAN.cpp — sendRequest(), dòng 286
           int dataStart = ((_rxBuf[0] & 0x3F) == 0) ? 5 : 4;
Vấn đề  : Điều kiện chỉ kiểm tra format byte thứ nhất. Honda RH850 dùng
           header 5 byte (FMT + LEN + TGT + SRC + SID), nhưng nếu FMT byte
           có length field = 0 (nghĩa là dùng LEN byte riêng), dataStart=5
           đúng. Nếu FMT byte có length > 0 thì dataStart=4. Tuy nhiên
           positive response SID = SID_req | 0x40, nằm ở byte sau header —
           code không bỏ qua SID byte này trước khi copy data.
Chuẩn   : ISO 14230-3 §6.1 — Frame structure: [FMT][TGT][SRC][LEN?][SID+40][data][CS]
Fix     :
    // Tìm vị trí positive response SID thực tế
    int sidPos = -1;
    uint8_t posSID = (uint8_t)(sid | 0x40);
    for (int i = 1; i < n - 1; i++) {
        if (_rxBuf[i] == posSID) { sidPos = i; break; }
    }
    int dataStart = (sidPos >= 0) ? sidPos + 1 : 4;
```

---

### [WARN-04] ⚠️ TRUNG BÌNH — ADC dùng API deprecated trong ESP-IDF v5.x
```
Vị trí  : FINAL_AUTOSCAN.cpp — initADC(), dòng 173–179
           esp_adc_cal_characterize(...)
           esp_adc_cal_raw_to_voltage(...)
Vấn đề  : Hai hàm này bị deprecated từ ESP-IDF v5.0, sẽ bị xóa trong v5.3+.
           Compiler đã báo warning, sẽ thành error khi upgrade IDF.
Chuẩn   : ESP-IDF v5.x Migration Guide — ADC Calibration API
Fix     :
    // Thay thế bằng API mới:
    adc_cali_handle_t _caliHandle = nullptr;
    adc_oneshot_unit_handle_t _adcHandle = nullptr;

    void initADC() {
        adc_oneshot_unit_init_cfg_t unitCfg = {.unit_id = ADC_UNIT_1};
        adc_oneshot_new_unit(&unitCfg, &_adcHandle);

        adc_cali_line_fitting_config_t caliCfg = {
            .unit_id  = ADC_UNIT_1,
            .atten    = ADC_ATTEN_DB_12,
            .bitwidth = ADC_BITWIDTH_12,
        };
        adc_cali_create_scheme_line_fitting(&caliCfg, &_caliHandle);
    }
```

---

### [WARN-05] ⚠️ TRUNG BÌNH — `recvBytes()` không có giới hạn tổng thời gian
```
Vị trí  : FINAL_AUTOSCAN.cpp — recvBytes(), dòng 245–253
Vấn đề  : Timeout được reset mỗi khi nhận được 1 byte mới:
             if (kline.available()) { buf[idx++] = kline.read(); t0 = millis(); }
           Nếu bus nhiễu (xe máy đang nổ máy, EMI cao) và ECU gửi byte rác
           liên tục, hàm này có thể chạy mãi không dừng, treo cả task.
Fix     :
    int recvBytes(uint8_t* buf, int maxLen, uint32_t timeoutMs) {
        int idx = 0;
        uint32_t tByte = millis();          // timeout từng byte
        uint32_t tTotal = millis();         // timeout tổng cộng
        uint32_t totalLimit = timeoutMs * 3;// tối đa 3× timeout
        while (idx < maxLen) {
            if (millis() - tTotal > totalLimit) break; // Hard cap
            if (millis() - tByte  > timeoutMs)  break; // Per-byte timeout
            if (kline.available()) { buf[idx++] = kline.read(); tByte = millis(); }
        }
        return idx;
    }
```

---

### [WARN-06] ⚠️ TRUNG BÌNH — `KLINE_EN_PIN` không được tắt sau khi scan xong
```
Vị trí  : FINAL_AUTOSCAN.cpp — AutoScan::begin(), dòng 480
           FINAL_AUTOSCAN.cpp — AutoScan::stopSession() (không có code tắt EN)
Vấn đề  : GPIO13 (KLINE_EN_PIN / L9637D LO) được bật HIGH trong begin()
           nhưng không bao giờ kéo xuống LOW sau khi session kết thúc.
           L9637D tiêu thụ ~15mA khi active — trên xe máy 12V = 180mW liên tục.
           Quan trọng hơn: L9637D giữ K-Line ở trạng thái active có thể
           gây nhiễu cho các thiết bị chẩn đoán khác trên xe.
Fix     :
    void AutoScan::stopSession() {
        // ... code hiện tại ...
        if (KLINE_EN_PIN >= 0)
            digitalWrite(KLINE_EN_PIN, LOW);  // Tắt L9637D để tiết kiệm điện
    }
```

---

### [INFO-07] 💡 NHỎ — `matchSignature()` được gọi 2 lần không cần thiết
```
Vị trí  : FINAL_AUTOSCAN.cpp — phase_LiveData(), dòng 440
           const EcuProfile* p = matchSignature(r.rawSig);
Vấn đề  : matchSignature() đã được gọi trong phase_MatchSignature() (Phase 4)
           và kết quả đã lưu vào r.brand + r.profileName. Gọi lại lần nữa
           trong phase_LiveData() là dư thừa, lãng phí ~µs CPU.
Fix     : Truyền EcuProfile* từ Phase 4 xuống Phase 6, hoặc cache trong ScanResult.
    struct ScanResult {
        // ... thêm field:
        const EcuProfile* profile = nullptr;   // cache từ Phase 4
    };
```

---

### [INFO-08] 💡 NHỎ — `5-Baud Init` dùng `delay()` thay vì `esp_timer` busy-wait
```
Vị trí  : FINAL_AUTOSCAN.cpp — phase_5BaudInit(), dòng 336–341
           delay(T_5BAUD_BIT_MS);   // 200ms/bit — dùng FreeRTOS tick
Vấn đề  : Phase 1 (Fast Init) đã dùng esp_timer_get_time() busy-wait chính xác µs.
           Phase 2 vẫn dùng Arduino delay() dựa trên FreeRTOS tick (1ms granularity).
           Với 200ms/bit thì sai số 1ms = 0.5% — nằm trong tolerance của ISO.
           Tuy nhiên nếu tick rate tăng lên 1000Hz hoặc có task preemption,
           delay() có thể bị kéo dài hơn mong muốn.
Fix     : Thống nhất dùng esp_timer_get_time() cho tất cả timing quan trọng:
    void delay_us_precise(uint64_t us) {
        uint64_t t0 = esp_timer_get_time();
        while (esp_timer_get_time() - t0 < us) {}
    }
    // delay(T_5BAUD_BIT_MS) → delay_us_precise(T_5BAUD_BIT_MS * 1000ULL)
```

---

## B6. Tóm Tắt Audit — Ưu Tiên Fix

| Thứ tự | ID | Mức độ | Fix trong file |
|--------|----|--------|---------------|
| 1 | BUG-01 | ❌ Nghiêm trọng | FINAL_AUTOSCAN.cpp — sendRequest() | ✅ Fixed v4.1 |
| 2 | BUG-02 | ❌ Nghiêm trọng | FINAL_AUTOSCAN.cpp — phase_CANProbe() | ✅ Fixed v4.1 |
| 3 | BUG-03 | ❌ Nghiêm trọng | FINAL_AUTOSCAN.cpp — sendRequest() dataStart | ✅ Fixed v4.1 |
| 4 | WARN-04 | ⚠️ Trung bình | FINAL_AUTOSCAN.cpp — initADC() | ✅ Fixed v4.1 |
| 5 | WARN-05 | ⚠️ Trung bình | FINAL_AUTOSCAN.cpp — recvBytes() | ✅ Fixed v4.1 |
| 6 | WARN-06 | ⚠️ Trung bình | FINAL_AUTOSCAN.cpp — stopSession() | ✅ Fixed v4.1 |
| 7 | INFO-07 | 💡 Nhỏ | FINAL_AUTOSCAN.cpp — phase_LiveData() | ✅ Fixed v4.1 |
| 8 | INFO-08 | 💡 Nhỏ | FINAL_AUTOSCAN.cpp — phase_5BaudInit() | ✅ Fixed v4.1 |

> **Trạng thái:** ✅ TẤT CẢ 8 VẤN ĐỀ ĐÃ ĐƯỢC VÁ — FINAL_AUTOSCAN nâng lên v4.1.0 (2026-04-11)

---

# MỤC C — Tự Động Đẩy GitHub (CI/CD)
> Cấu hình GitHub Actions — tự động build & deploy khi push lên nhánh main.

## C1. File CI/CD Đã Tạo

| File | Vị trí | Trạng thái |
|------|--------|-----------|
| `deploy.yml` | `C:\Users\Admin\Desktop\s3\.github\workflows\deploy.yml` | ✅ Đã tạo |
| `wrangler.toml` | `C:\Users\Admin\Desktop\s3\wrangler.toml` | ✅ Đã tạo |

## C2. Nội Dung deploy.yml

```yaml
name: Deploy Nova S3 to Cloudflare
on:
  push:
    branches:
      - main

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Node.js
        uses: actions/setup-node@v4
        with:
          node-version: 20
      - name: Install Dependencies
        run: npm install
      - name: Deploy to Cloudflare Workers
        uses: cloudflare/wrangler-action@v3
        with:
          apiToken: ${{ secrets.CLOUDFLARE_API_TOKEN }}
```

## C3. Nội Dung wrangler.toml

```toml
name = "nova-s3"
main = "src/index.js"
compatibility_date = "2026-04-11"

[vars]
ENVIRONMENT = "production"
```

## C4. Checklist Kích Hoạt CI/CD

```
[ ] 1. Tạo tài khoản Cloudflare (nếu chưa có): dash.cloudflare.com
[ ] 2. Lấy API Token: dash.cloudflare.com/profile/api-tokens → Create Token
[ ] 3. Vào GitHub repo → Settings → Secrets → Actions → New secret
         Name : CLOUDFLARE_API_TOKEN
         Value: <token vừa lấy>
[ ] 4. Chạy trong terminal:
         ! set BROWSER="C:\Program Files\Google\Chrome\Application\chrome.exe"
         ! wrangler login
[ ] 5. git init (nếu chưa có repo)
[ ] 6. git remote add origin <URL repo GitHub>
[ ] 7. git add . && git commit -m "Initial commit Nova S3"
[ ] 8. git push origin main
[ ] 9. Vào tab Actions trên GitHub → xem deploy chạy tự động
```

## C5. Lệnh Git Thường Dùng

```bash
# Đẩy code mới lên (tự động trigger deploy)
git add .
git commit -m "mô tả thay đổi"
git push origin main

# Xem trạng thái
git status
git log --oneline -10

# Rollback nếu lỗi
git revert HEAD
git push origin main
```

---

# MỤC D — Dashboard Quản Lý Dự Án
> Bảng tổng quan trạng thái — cập nhật sau mỗi phiên làm việc.

## D1. Trạng Thái Tổng Quan

| Hạng mục | Trạng thái | Ghi chú |
|----------|-----------|---------|
| Phần cứng v2.3 | ✅ Thiết kế xong | Chờ hàn thực tế |
| Firmware ESP-IDF | ✅ Cơ bản hoàn chỉnh | v1.0.0 |
| FINAL_AUTOSCAN | ✅ v4.0.0 | Chờ test thực tế |
| ECU Database | ✅ 19 signatures | Cần bổ sung thêm |
| GitHub CI/CD | 🔄 Cần cấu hình Secrets | Xem Mục C4 |
| Cloudflare Worker | 🔄 Chưa login | Xem Mục C4 |
| Test Honda thực tế | ❌ Chưa | Xe: Winner/Vario |
| Test Yamaha thực tế | ❌ Chưa | Xe: NVX 155 |

## D2. Phân Công AI

| AI | Vai trò | File phụ trách |
|----|---------|---------------|
| **Claude** | Kiến trúc tổng thể, review, tổng hợp | NOVA_S3_CONTROL.md, README.md, deploy.yml |
| **Qwen** | Tối ưu performance, DTC parsing | FINAL_AUTOSCAN v4.0.0, file DTC 6.1/6.2 |
| **Gemini** | Code review độc lập, timing validation | GEMINI_REVIEW_PROMPT.md |
| **Aistudio** | Hardware-level timing, NRC handling | MÃ NGUỒN FINAL_FLASH v4.0.txt |

## D3. Quy Tắc Làm Việc Giữa Các AI

```
1. ĐỌC TRƯỚC: Mọi AI phải đọc NOVA_S3_CONTROL.md trước khi bắt đầu
2. GHI LẠI: Sau khi làm xong, cập nhật Mục B4 (kết quả kiểm tra chéo)
3. KHÔNG TRÙNG: Kiểm tra Mục B2 trước khi fix bug (tránh fix lại cái đã fix)
4. THỐNG NHẤT PIN: KLINE_RX_PIN phải đồng nhất = GPIO16 (theo schematic v2.3)
5. VERSION: Tăng version number sau mỗi lần thay đổi đáng kể
```

## D4. Nhật Ký Phiên Làm Việc

```
[2026-04-11] Claude:
  ✅ Tạo README.md tổng hợp toàn bộ dự án
  ✅ Tạo .github/workflows/deploy.yml
  ✅ Tạo wrangler.toml (nova-s3 worker)
  ✅ Tạo NOVA_S3_CONTROL.md (file này)
  ✅ Cài Wrangler CLI v4.81.1
  ✅ Lưu toàn bộ cache vào memory hệ thống Claude
  🔄 Wrangler login chưa hoàn thành (cần chạy trong terminal Chrome)

[Thêm nhật ký phiên tiếp theo ở đây]
```

## D5. Danh Sách Việc Cần Làm Tiếp Theo

```
NGAY LẬP TỨC:
  [ ] Chạy: ! wrangler login (dùng Chrome)
  [ ] Thêm CLOUDFLARE_API_TOKEN vào GitHub Secrets
  [ ] Thống nhất KLINE_RX_PIN: GPIO16 hay GPIO18?

NGẮN HẠN:
  [ ] Dán kết quả Gemini review vào Mục B4
  [ ] Test FINAL_AUTOSCAN với ecu_simulator.py
  [ ] Hoàn thiện src/index.js cho Cloudflare Worker

DÀI HẠN:
  [ ] Test thực tế Honda Winner/Vario
  [ ] Test thực tế Yamaha NVX 155
  [ ] Bổ sung thêm ECU signatures vào database
  [ ] Tích hợp srcdatabase_manager.cpp (PSRAM JSON DB)
  [ ] Viết unit test giả lập ECU response Serial2
```

---

*File này được quản lý bởi Claude | Cập nhật lần cuối: 2026-04-11*
*Mọi AI làm việc với dự án Nova S3 đều phải cập nhật file này sau mỗi phiên.*



---

# MỤC E — Báo Cáo Qwen Organizer
> Tạo lúc: 2026-04-12 09:53:19  |  Chế độ: **DRY-RUN (chỉ xem trước)**

## E1. Thống Kê Quét Thư Mục

| Loại       | Số file |
|------------|--------:|
| Code       | 79 |
| Tài liệu   | 14950 |
| Khác       | 4 |
| **Tổng**   | **15033** |

## E2. Sắp Xếp File

| Trường           | Giá trị |
|------------------|---------|
| Chế độ           | dry_run |
| File sẽ di chuyển| 15029 |
| Bỏ qua           | 4 |
| Lỗi              | 0 |

**Thư mục đích:**
- Code → `D:/src/Smart/S3Pro_08 quantrong/…`
- Docs → `D:/docs/Smart/S3Pro_08 quantrong/…`

**Ví dụ 5 file đầu tiên:**

```
  [DOC]  AUDIT_LOG.md
       → D:\docs\S3Pro_08 quantrong\AUDIT_LOG.md
  [DOC]  MARKET_COMPARISON.md
       → D:\docs\S3Pro_08 quantrong\MARKET_COMPARISON.md
  [DOC]  NOVA_S3_CONTROL.md
       → D:\docs\S3Pro_08 quantrong\NOVA_S3_CONTROL.md
  [CODE]  FINAL_AUTOSCAN.cpp
       → D:\src\S3Pro_08 quantrong\02_FIRMWARE\FINAL_AUTOSCAN.cpp
  [CODE]  FINAL_AUTOSCAN.h
       → D:\src\S3Pro_08 quantrong\02_FIRMWARE\FINAL_AUTOSCAN.h
```

## E3. Kiểm Tra GPIO

| Kết quả         | Số lượng |
|-----------------|-------:|
| GPIO đúng       | 1 |
| GPIO cần xem    | 5082 |

### Định nghĩa chuẩn (FINAL_AUTOSCAN.h v2.4)

| GPIO | Tên macro     | Chức năng                  |
|------|---------------|----------------------------|
| 16   | KLINE_RX_PIN  | K-Line nhận (ISO 14230)    |
| 17   | KLINE_TX_PIN  | K-Line gửi                 |
| 13   | KLINE_EN_PIN  | K-Line enable              |
| 12   | CAN_TX_PIN    | CAN bus TX                 |
| 11   | CAN_RX_PIN    | CAN bus RX                 |
| 10   | VBAT_ADC_PIN  | Đo điện áp ắc quy          |

### Cảnh Báo GPIO

- **GPIO 16** `MISMATCH — kiểm tra lại` — `AUDIT_LOG.md`
  ```
  = 16-bit value (data_offset=4, không có PID echo)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  = GPIO16 (theo schematic v2.3)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  : GPIO16 hay GPIO18?
  ```
- **GPIO 18** `WARNING — GPIO 18 chưa được khai báo trong FINAL_AUTOSCAN.h` — `NOVA_S3_CONTROL.md`
  ```
  = GPIO18 (khác FINAL_AUTOSCAN.h dùng GPIO16) ← CẦN THỐNG NHẤT
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `FINAL_AUTOSCAN.cpp`
  ```
  = 16-bit value          │
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `Qwen_python_20260411_o3mrkg26s.py`
  ```
  : 16,
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 160416 (40% file)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 4516 vùng khác
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 4516 vùng khác
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 2016 (3% file)
  ```

### GPIO Hợp Lệ (mẫu)

- GPIO 16 = `KLINE_RX_PIN` ✅ — `FINAL_AUTOSCAN.h`

## E4. Kiểm Tra BOM / Giá Linh Kiện

| Chỉ số            | Giá trị |
|-------------------|---------|
| File đã kiểm tra  | 15027 |
| Số lần nhận giá   | 12 |
| Tổng tiền tìm được| 1,705,340 |
| Dòng tổng BOM     | 10 dòng |

### Các Dòng Tổng BOM

- `Tổng fingerprint: 5`  ← `AUDIT_LOG.md`
- `Tổng số fix đã áp dụng   : 22`  ← `MARKET_COMPARISON.md`
- `total <= 0x3F) ? (uint8_t)(0x80 | total) : 0`  ← `FINAL_AUTOSCAN.cpp`
- `Tổng bytes khác: 3887`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 68700`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 130742`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 3911`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 130624`  ← `!_DIFF_REPORT.txt`

### Mẫu Giá Tìm Được

| File | Giá trị | Ngữ cảnh |
|------|--------:|----------|
| `module tối ưu , thay thế.txt` | 850,000 | `Giá bán đề xuất: 850.000` |
| `nd2f2_deep.txt` | 334 | `$334` |
| `nd2f2_deep.txt` | 534 | `$534` |
| `nd2f2_deep.txt` | 734 | `$734` |
| `nd2f2_deep.txt` | 934 | `$934` |
| `nd2f2_deep.txt` | 134 | `$134` |
| `module tối ưu , thay thế.txt` | 850,000 | `Giá bán đề xuất: 850.000` |
| `nd2f2_deep.txt` | 334 | `$334` |

## E5. Kết Luận

- Dự án Nova S3 Pro có **15033** file liên quan.
- GPIO 16 (KLINE_RX) ⚠️ cần kiểm tra.
- GPIO 18 ⚠️ chưa được khai báo chính thức trong header — nên tránh dùng.
- BOM: tìm thấy **12** mục giá trong dự án.

---
*Báo cáo tự động tạo bởi `qwen_organizer.py` — Qwen-Agent v0.0.34*


---

# MỤC E — Báo Cáo Qwen Organizer
> Tạo lúc: 2026-04-12 09:54:48  |  Chế độ: **DRY-RUN (chỉ xem trước)**

## E1. Thống Kê Quét Thư Mục

| Loại       | Số file |
|------------|--------:|
| Code       | 79 |
| Tài liệu   | 14950 |
| Khác       | 4 |
| **Tổng**   | **15033** |

## E2. Sắp Xếp File

| Trường           | Giá trị |
|------------------|---------|
| Chế độ           | dry_run |
| File sẽ di chuyển| 15029 |
| Bỏ qua           | 4 |
| Lỗi              | 0 |

**Thư mục đích:**
- Code → `D:/src/Smart/S3Pro_08 quantrong/…`
- Docs → `D:/docs/Smart/S3Pro_08 quantrong/…`

**Ví dụ 5 file đầu tiên:**

```
  [DOC]  AUDIT_LOG.md
       → D:\docs\S3Pro_08 quantrong\AUDIT_LOG.md
  [DOC]  MARKET_COMPARISON.md
       → D:\docs\S3Pro_08 quantrong\MARKET_COMPARISON.md
  [DOC]  NOVA_S3_CONTROL.md
       → D:\docs\S3Pro_08 quantrong\NOVA_S3_CONTROL.md
  [CODE]  FINAL_AUTOSCAN.cpp
       → D:\src\S3Pro_08 quantrong\02_FIRMWARE\FINAL_AUTOSCAN.cpp
  [CODE]  FINAL_AUTOSCAN.h
       → D:\src\S3Pro_08 quantrong\02_FIRMWARE\FINAL_AUTOSCAN.h
```

## E3. Kiểm Tra GPIO

| Kết quả         | Số lượng |
|-----------------|-------:|
| GPIO đúng       | 1 |
| GPIO cần xem    | 5082 |

### Định nghĩa chuẩn (FINAL_AUTOSCAN.h v2.4)

| GPIO | Tên macro     | Chức năng                  |
|------|---------------|----------------------------|
| 16   | KLINE_RX_PIN  | K-Line nhận (ISO 14230)    |
| 17   | KLINE_TX_PIN  | K-Line gửi                 |
| 13   | KLINE_EN_PIN  | K-Line enable              |
| 12   | CAN_TX_PIN    | CAN bus TX                 |
| 11   | CAN_RX_PIN    | CAN bus RX                 |
| 10   | VBAT_ADC_PIN  | Đo điện áp ắc quy          |

### Cảnh Báo GPIO

- **GPIO 16** `MISMATCH — kiểm tra lại` — `AUDIT_LOG.md`
  ```
  = 16-bit value (data_offset=4, không có PID echo)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  = GPIO16 (theo schematic v2.3)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  : GPIO16 hay GPIO18?
  ```
- **GPIO 18** `WARNING — GPIO 18 chưa được khai báo trong FINAL_AUTOSCAN.h` — `NOVA_S3_CONTROL.md`
  ```
  = GPIO18 (khác FINAL_AUTOSCAN.h dùng GPIO16) ← CẦN THỐNG NHẤT
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `FINAL_AUTOSCAN.cpp`
  ```
  = 16-bit value          │
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `Qwen_python_20260411_o3mrkg26s.py`
  ```
  : 16,
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 160416 (40% file)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 4516 vùng khác
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 4516 vùng khác
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 2016 (3% file)
  ```

### GPIO Hợp Lệ (mẫu)

- GPIO 16 = `KLINE_RX_PIN` ✅ — `FINAL_AUTOSCAN.h`

## E4. Kiểm Tra BOM / Giá Linh Kiện

| Chỉ số            | Giá trị |
|-------------------|---------|
| File đã kiểm tra  | 15027 |
| Số lần nhận giá   | 12 |
| Tổng tiền tìm được| 1,705,340 |
| Dòng tổng BOM     | 10 dòng |

### Các Dòng Tổng BOM

- `Tổng fingerprint: 5`  ← `AUDIT_LOG.md`
- `Tổng số fix đã áp dụng   : 22`  ← `MARKET_COMPARISON.md`
- `total <= 0x3F) ? (uint8_t)(0x80 | total) : 0`  ← `FINAL_AUTOSCAN.cpp`
- `Tổng bytes khác: 3887`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 68700`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 130742`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 3911`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 130624`  ← `!_DIFF_REPORT.txt`

### Mẫu Giá Tìm Được

| File | Giá trị | Ngữ cảnh |
|------|--------:|----------|
| `module tối ưu , thay thế.txt` | 850,000 | `Giá bán đề xuất: 850.000` |
| `nd2f2_deep.txt` | 334 | `$334` |
| `nd2f2_deep.txt` | 534 | `$534` |
| `nd2f2_deep.txt` | 734 | `$734` |
| `nd2f2_deep.txt` | 934 | `$934` |
| `nd2f2_deep.txt` | 134 | `$134` |
| `module tối ưu , thay thế.txt` | 850,000 | `Giá bán đề xuất: 850.000` |
| `nd2f2_deep.txt` | 334 | `$334` |

## E5. Kết Luận

- Dự án Nova S3 Pro có **15033** file liên quan.
- GPIO 16 (KLINE_RX) ⚠️ cần kiểm tra.
- GPIO 18 ⚠️ chưa được khai báo chính thức trong header — nên tránh dùng.
- BOM: tìm thấy **12** mục giá trong dự án.

---
*Báo cáo tự động tạo bởi `qwen_organizer.py` — Qwen-Agent v0.0.34*


---

# MỤC E — Báo Cáo Qwen Organizer
> Tạo lúc: 2026-04-12 09:57:48  |  Chế độ: **DRY-RUN (chỉ xem trước)**

## E1. Thống Kê Quét Thư Mục

| Loại       | Số file |
|------------|--------:|
| Code       | 79 |
| Tài liệu   | 14950 |
| Khác       | 4 |
| **Tổng**   | **15033** |

## E2. Sắp Xếp File

| Trường           | Giá trị |
|------------------|---------|
| Chế độ           | dry_run |
| File sẽ di chuyển| 15029 |
| Bỏ qua           | 4 |
| Lỗi              | 0 |

**Thư mục đích:**
- Code → `D:/src/Smart/S3Pro_08 quantrong/…`
- Docs → `D:/docs/Smart/S3Pro_08 quantrong/…`

**Ví dụ 5 file đầu tiên:**

```
  [DOC]  AUDIT_LOG.md
       → D:\docs\S3Pro_08 quantrong\AUDIT_LOG.md
  [DOC]  MARKET_COMPARISON.md
       → D:\docs\S3Pro_08 quantrong\MARKET_COMPARISON.md
  [DOC]  NOVA_S3_CONTROL.md
       → D:\docs\S3Pro_08 quantrong\NOVA_S3_CONTROL.md
  [CODE]  FINAL_AUTOSCAN.cpp
       → D:\src\S3Pro_08 quantrong\02_FIRMWARE\FINAL_AUTOSCAN.cpp
  [CODE]  FINAL_AUTOSCAN.h
       → D:\src\S3Pro_08 quantrong\02_FIRMWARE\FINAL_AUTOSCAN.h
```

## E3. Kiểm Tra GPIO

| Kết quả         | Số lượng |
|-----------------|-------:|
| GPIO đúng       | 1 |
| GPIO cần xem    | 5082 |

### Định nghĩa chuẩn (FINAL_AUTOSCAN.h v2.4)

| GPIO | Tên macro     | Chức năng                  |
|------|---------------|----------------------------|
| 16   | KLINE_RX_PIN  | K-Line nhận (ISO 14230)    |
| 17   | KLINE_TX_PIN  | K-Line gửi                 |
| 13   | KLINE_EN_PIN  | K-Line enable              |
| 12   | CAN_TX_PIN    | CAN bus TX                 |
| 11   | CAN_RX_PIN    | CAN bus RX                 |
| 10   | VBAT_ADC_PIN  | Đo điện áp ắc quy          |

### Cảnh Báo GPIO

- **GPIO 16** `MISMATCH — kiểm tra lại` — `AUDIT_LOG.md`
  ```
  = 16-bit value (data_offset=4, không có PID echo)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  = GPIO16 (theo schematic v2.3)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  : GPIO16 hay GPIO18?
  ```
- **GPIO 18** `WARNING — GPIO 18 chưa được khai báo trong FINAL_AUTOSCAN.h` — `NOVA_S3_CONTROL.md`
  ```
  = GPIO18 (khác FINAL_AUTOSCAN.h dùng GPIO16) ← CẦN THỐNG NHẤT
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `FINAL_AUTOSCAN.cpp`
  ```
  = 16-bit value          │
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `Qwen_python_20260411_o3mrkg26s.py`
  ```
  : 16,
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 160416 (40% file)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 4516 vùng khác
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 4516 vùng khác
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `!_DIFF_REPORT.txt`
  ```
  : 2016 (3% file)
  ```

### GPIO Hợp Lệ (mẫu)

- GPIO 16 = `KLINE_RX_PIN` ✅ — `FINAL_AUTOSCAN.h`

## E4. Kiểm Tra BOM / Giá Linh Kiện

| Chỉ số            | Giá trị |
|-------------------|---------|
| File đã kiểm tra  | 15027 |
| Số lần nhận giá   | 12 |
| Tổng tiền tìm được| 1,705,340 |
| Dòng tổng BOM     | 10 dòng |

### Các Dòng Tổng BOM

- `Tổng fingerprint: 5`  ← `AUDIT_LOG.md`
- `Tổng số fix đã áp dụng   : 22`  ← `MARKET_COMPARISON.md`
- `total <= 0x3F) ? (uint8_t)(0x80 | total) : 0`  ← `FINAL_AUTOSCAN.cpp`
- `Tổng bytes khác: 3887`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 68700`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 130742`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 3911`  ← `!_DIFF_REPORT.txt`
- `Tổng bytes khác: 130624`  ← `!_DIFF_REPORT.txt`

### Mẫu Giá Tìm Được

| File | Giá trị | Ngữ cảnh |
|------|--------:|----------|
| `module tối ưu , thay thế.txt` | 850,000 | `Giá bán đề xuất: 850.000` |
| `nd2f2_deep.txt` | 334 | `$334` |
| `nd2f2_deep.txt` | 534 | `$534` |
| `nd2f2_deep.txt` | 734 | `$734` |
| `nd2f2_deep.txt` | 934 | `$934` |
| `nd2f2_deep.txt` | 134 | `$134` |
| `module tối ưu , thay thế.txt` | 850,000 | `Giá bán đề xuất: 850.000` |
| `nd2f2_deep.txt` | 334 | `$334` |

## E5. Kết Luận

- Dự án Nova S3 Pro có **15033** file liên quan.
- GPIO 16 (KLINE_RX) ⚠️ cần kiểm tra.
- GPIO 18 ⚠️ chưa được khai báo chính thức trong header — nên tránh dùng.
- BOM: tìm thấy **12** mục giá trong dự án.

---
*Báo cáo tự động tạo bởi `qwen_organizer.py` — Qwen-Agent v0.0.34*


---

# MỤC E — Báo Cáo Qwen Organizer
> Tạo lúc: 2026-04-12 10:07:20  |  Chế độ: **DRY-RUN (chỉ xem trước)**

## E1. Thống Kê Quét Thư Mục

| Loại       | Số file |
|------------|--------:|
| Code       | 79 |
| Tài liệu   | 14950 |
| Khác       | 4 |
| **Tổng**   | **15033** |

## E2. Sắp Xếp File

| Trường           | Giá trị |
|------------------|---------|
| Chế độ           | dry_run |
| File sẽ di chuyển| 15029 |
| Bỏ qua           | 4 |
| Lỗi              | 0 |

**Thư mục đích:**
- Code → `D:/src/Smart/S3Pro_08 quantrong/…`
- Docs → `D:/docs/Smart/S3Pro_08 quantrong/…`

**Ví dụ 5 file đầu tiên:**

```
  [DOC]  AUDIT_LOG.md
       → D:\docs\S3Pro_08 quantrong\AUDIT_LOG.md
  [DOC]  MARKET_COMPARISON.md
       → D:\docs\S3Pro_08 quantrong\MARKET_COMPARISON.md
  [DOC]  NOVA_S3_CONTROL.md
       → D:\docs\S3Pro_08 quantrong\NOVA_S3_CONTROL.md
  [CODE]  FINAL_AUTOSCAN.cpp
       → D:\src\S3Pro_08 quantrong\02_FIRMWARE\FINAL_AUTOSCAN.cpp
  [CODE]  FINAL_AUTOSCAN.h
       → D:\src\S3Pro_08 quantrong\02_FIRMWARE\FINAL_AUTOSCAN.h
```

## E3. Kiểm Tra GPIO

| Kết quả         | Số lượng |
|-----------------|-------:|
| GPIO đúng       | 1 |
| GPIO cần xem    | 5112 |

### Định nghĩa chuẩn (FINAL_AUTOSCAN.h v2.4)

| GPIO | Tên macro     | Chức năng                  |
|------|---------------|----------------------------|
| 16   | KLINE_RX_PIN  | K-Line nhận (ISO 14230)    |
| 17   | KLINE_TX_PIN  | K-Line gửi                 |
| 13   | KLINE_EN_PIN  | K-Line enable              |
| 12   | CAN_TX_PIN    | CAN bus TX                 |
| 11   | CAN_RX_PIN    | CAN bus RX                 |
| 10   | VBAT_ADC_PIN  | Đo điện áp ắc quy          |

### Cảnh Báo GPIO

- **GPIO 16** `MISMATCH — kiểm tra lại` — `AUDIT_LOG.md`
  ```
  = 16-bit value (data_offset=4, không có PID echo)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  = GPIO16 (theo schematic v2.3)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  : GPIO16 hay GPIO18?
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  = 16-bit value (data_offset=4, không có PID echo)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  = GPIO16 (theo schematic v2.3)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  : GPIO16 hay GPIO18?
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  = 16-bit value          │
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  : 16,
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  : 160416 (40% file)
  ```
- **GPIO 16** `MISMATCH — kiểm tra lại` — `NOVA_S3_CONTROL.md`
  ```
  : 4516 vùng khác
  ```

### GPIO Hợp Lệ (mẫu)

- GPIO 16 = `KLINE_RX_PIN` ✅ — `FINAL_AUTOSCAN.h`

## E4. Kiểm Tra BOM / Giá Linh Kiện

| Chỉ số            | Giá trị |
|-------------------|---------|
| File đã kiểm tra  | 15027 |
| Số lần nhận giá   | 36 |
| Tổng tiền tìm được| 6,814,352 |
| Dòng tổng BOM     | 10 dòng |

### Các Dòng Tổng BOM

- `Tổng fingerprint: 5`  ← `AUDIT_LOG.md`
- `Tổng số fix đã áp dụng   : 22`  ← `MARKET_COMPARISON.md`
- `Tổng fingerprint: 5`  ← `NOVA_S3_CONTROL.md`
- `Tổng số fix đã áp dụng   : 22`  ← `NOVA_S3_CONTROL.md`
- `total <= 0x3F) ? (uint8_t)(0x80 | total) : 0`  ← `NOVA_S3_CONTROL.md`
- `Tổng bytes khác: 3887`  ← `NOVA_S3_CONTROL.md`
- `Tổng bytes khác: 68700`  ← `NOVA_S3_CONTROL.md`
- `Tổng bytes khác: 130742`  ← `NOVA_S3_CONTROL.md`

### Mẫu Giá Tìm Được

| File | Giá trị | Ngữ cảnh |
|------|--------:|----------|
| `NOVA_S3_CONTROL.md` | 850,000 | `Giá bán đề xuất: 850.000` |
| `NOVA_S3_CONTROL.md` | 850,000 | `Giá bán đề xuất: 850.000` |
| `NOVA_S3_CONTROL.md` | 850,000 | `Giá bán đề xuất: 850.000` |
| `NOVA_S3_CONTROL.md` | 850,000 | `Giá bán đề xuất: 850.000` |
| `NOVA_S3_CONTROL.md` | 850,000 | `Giá bán đề xuất: 850.000` |
| `NOVA_S3_CONTROL.md` | 850,000 | `Giá bán đề xuất: 850.000` |
| `NOVA_S3_CONTROL.md` | 334 | `$334` |
| `NOVA_S3_CONTROL.md` | 534 | `$534` |

## E5. Kết Luận

- Dự án Nova S3 Pro có **15033** file liên quan.
- GPIO 16 (KLINE_RX) ⚠️ cần kiểm tra.
- GPIO 18 ✅ không phát hiện xung đột trong các file đã quét.
- BOM: tìm thấy **36** mục giá trong dự án.

---
*Báo cáo tự động tạo bởi `qwen_organizer.py` — Qwen-Agent v0.0.34*