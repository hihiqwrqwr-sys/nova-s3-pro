# TECHNICAL_NOTES.md — Nova S3 Pro
> Ghi chú kỹ thuật đã kiểm tra + đã sửa. ĐỌC FILE NÀY trước khi code để không mất thời gian tìm lại.
> Cập nhật: 2026-04-14

---

## 1. BUG ĐÃ SỬA

### [BUG-CRITICAL] L9637D LO Pin Polarity — ĐÃ SỬA 2026-04-14

**Vị trí lỗi:** `FINAL_AUTOSCAN.cpp`
**Mức độ:** NGHIÊM TRỌNG — K-Line sẽ không bao giờ hoạt động nếu không sửa

**Nguyên nhân:**
L9637D datasheet: chân LO (chân 3):
- `LOW`  = chip ACTIVE (giao tiếp được) ✅
- `HIGH` = chip INHIBIT / ngủ (không giao tiếp)

Firmware ban đầu viết ngược:
```cpp
// begin() — SAI:
digitalWrite(KLINE_EN_PIN, HIGH);  // Chip bị INHIBIT ngay khi khởi động!

// stopSession() — SAI:
digitalWrite(KLINE_EN_PIN, LOW);   // Chip ACTIVE khi đang ngủ!
```

**Đã sửa thành:**
```cpp
// begin() — ĐÚNG:
digitalWrite(KLINE_EN_PIN, LOW);   // Chip ACTIVE → K-Line hoạt động

// stopSession() — ĐÚNG:
digitalWrite(KLINE_EN_PIN, HIGH);  // Chip INHIBIT → tiết kiệm điện ~180mW
```

**File tham chiếu đúng:** `kline_driver.cpp` line 11 — có comment đúng:
```cpp
digitalWrite(PIN_KLINE_EN, LOW);  // L9637D: LO=LOW → chip ACTIVE; HIGH → INHIBIT
```

---

## 2. PHẦN CỨNG — ĐÃ KIỂM TRA OK

### GPIO Assignment — KHÔNG xung đột

| GPIO | Chức năng | IC | Ghi chú |
|------|-----------|-----|---------|
| 17 | UART1-TX | L9637D CH1 (K_IN) | Qua trở 1kΩ |
| 16 | UART1-RX | L9637D CH1 (K_OUT) | Qua 470Ω/1kΩ + Zener 3.6V |
| 13 | K-Line EN | Chân LO cả 2 L9637D | LOW=ACTIVE, HIGH=SLEEP |
| 12 | CAN-TX | SN65HVD230 chân D | |
| 11 | CAN-RX | SN65HVD230 chân R | |
| 10 | VBAT-ADC | Cầu chia áp 10kΩ/2.2kΩ | ADC1_CH9 |
| 2,38 | LED | LED báo trạng thái | Qua 220Ω |
| 15 | UART2-TX | L9637D CH2 (K_IN) | **Chỉ có hardware, firmware chưa dùng** |
| 14 | UART2-RX | L9637D CH2 (K_OUT) | **Chỉ có hardware, firmware chưa dùng** |

**Vùng cấm ESP32-S3:** GPIO 26–32 (PSRAM nội bộ), GPIO 45, 46 — KHÔNG đấu dây

### OBD2 Jack Pinout — ĐÚNG

| Chân OBD2 | Tín hiệu | Dây |
|-----------|---------|-----|
| 16 | 12V | Đỏ |
| 4 + 5 | GND (nối chung) | Đen |
| 7 | K-Line | Tím |
| 6 | CAN High | Xanh ngọc |
| 14 | CAN Low | Xanh ngọc |

### CAN Termination — ĐÚNG
- Split Termination: 2×62Ω + tụ 4.7nF xuống GND
- Chân 8 (RS) SN65HVD230 → GND cứng → High-speed mode ✅

### Power Chain — ĐÚNG
```
12V xe → SS34 → TVS 1.5KE33A → XL1509 → 5V → AMS1117 → 3.3V
```

---

## 3. L9637D — CẦN 1 HAY 2?

**Kết luận: 1 L9637D là đủ để bắt đầu**

| | 1 L9637D | 2 L9637D |
|---|---|---|
| Honda K-Line | ✅ | ✅ |
| Yamaha K-Line | ✅ | ✅ |
| Suzuki K-Line | ✅ | ✅ |
| Scan đồng thời 2 kênh | ❌ | ✅ |
| L-Line + K-Line cùng lúc | ❌ | ✅ |
| Firmware hiện tại | Dùng CH1 (GPIO17/16) | CH2 chưa code |

**Quyết định:** Hàn 1 L9637D (CH1: GPIO17/16) để test trước.
CH2 (GPIO15/14) có đất trên board nhưng chưa cần. Hàn thêm sau nếu cần.

---

## 4. TÍCH HỢP AUTOSCAN — ĐÃ XONG (2026-04-14)

### Các file đã tạo/sửa
| File | Thay đổi |
|------|---------|
| `src/main.cpp` | Viết lại — dùng AutoScan làm engine chính |
| `include/FINAL_AUTOSCAN.h` | Copy từ root, strip comment block, fix non-ASCII |
| `src/FINAL_AUTOSCAN.cpp` | Copy từ root, sửa 3 lỗi compile |
| `platformio.ini` | Giữ nguyên (không cần thay đổi) |

### 3 lỗi đã sửa trong FINAL_AUTOSCAN.cpp
1. **ADC API v5 → v4**: Thay `esp_adc/adc_oneshot.h` bằng `esp_adc_cal.h` + rewrite `initADC()` / `readVbatRaw_mV()`
2. **Voltage divider sai**: `vmv * 133/33` (10k/3.3k) → `vmv * 5545/1000` (10k/2.2k đúng theo BOM)
3. **TWAI ternary**: `twai_timing_config_t tc = (kbps==500) ? TWAI_TIMING_CONFIG_500KBITS() : ...` → không hợp lệ C++ → tách ra 2 biến

### main.cpp mới — Lệnh Serial
| Lệnh | Chức năng |
|------|-----------|
| `scan` | AutoScan::run() — quét ECU toàn bộ |
| `clear` | AutoScan::clearDTC() — xóa DTC |
| `stop` | Đóng session + ngủ K-Line |
| `monitor` | Live data 500ms liên tục |
| `mstop` | Dừng monitor |
| `status` | Vbat, heap, PSRAM, ECU cuối |
| `flash` | Flash ECU rom |
| `help` | Hiện menu |

### Kết quả build: SUCCESS ✅

---

## 5. FIRMWARE — 2 CODE PATH (QUAN TRỌNG)

Hiện tại có 2 luồng code SONG SONG:

### Path A: `main.cpp + kline_driver.cpp + can_driver.cpp`
- Dùng trong `main.cpp` hiện tại
- Điều khiển thủ công: gõ lệnh "init", "status", "flash"
- K-Line BAUD: 10400 ✅
- KLINE_EN: Đúng (LOW = active) ✅

### Path B: `FINAL_AUTOSCAN.cpp` (AutoScan namespace)
- Engine tự động hoàn chỉnh hơn (6 phases)
- **main.cpp CHƯA gọi AutoScan::run()** — chưa tích hợp!
- KLINE_EN bug đã được sửa (2026-04-14) ✅
- Cần tích hợp vào main.cpp để dùng được

**Việc cần làm:** Thêm vào main.cpp:
```cpp
#include "FINAL_AUTOSCAN.h"
// trong setup():
AutoScan::begin(true);
// trong loop() hoặc khi có lệnh "scan":
ScanResult r = AutoScan::run();
AutoScan::printResult(r);
```

---

## 5. SO SÁNH THỊ TRƯỜNG — TOP 3 VN (CẦN TÌM THÊM)

> Cần tìm kỹ top 3 sản phẩm scan ECU xe máy đang bán tại VN để so sánh cụ thể.
> Hiện biết sơ bộ:

| Hạng | Sản phẩm | Giá ước tính | Điểm yếu |
|------|---------|-------------|---------|
| #1 | **Launch X431 Pro** | 5–50 triệu | Không có xe máy VN, không open source |
| #2 | **Motoscan** | Triệu VNĐ | Yếu Honda K-Line, không có Suzuki/Yamaha VN |
| #3 | **iScanner / OBD2 generic** | 300K–1 triệu | Chỉ OBD2 CAN, không có K-Line |

**Nova S3 Pro điểm vượt trội:**
- Duy nhất hỗ trợ Honda + Yamaha + Suzuki xe máy VN chuẩn
- Duy nhất Bus Quality Score real-time
- Duy nhất Adaptive ECU Address Scan
- Giá thành ~500K VNĐ vs 5–50 triệu đối thủ
- Open-source, tự OTA

> **TODO:** Tìm tên cụ thể sản phẩm đang bán ở shop xe máy VN (Saigon, Hà Nội)
>          để có số liệu so sánh chính xác hơn

---

## 6. TÍNH NĂNG — ĐÃ CÓ vs CHƯA CÓ

### ✅ ĐÃ CÓ TRONG FIRMWARE v6.1
- K-Line Fast Init (ISO 14230) — Honda, Suzuki
- K-Line 5-Baud Init — Yamaha, Honda cũ
- CAN 500kbps + 250kbps (dual probe)
- ECU Auto-detect — 16 chữ ký (Honda Keihin/RH850, Yamaha 8 model, Suzuki, 6 Unknown)
- Đọc DTC (tối đa 10 mã)
- Xóa DTC (SID 0x14)
- Live data: RPM, TPS, Coolant, VBAT
- Freeze frame snapshot
- Bus quality score (0–100)
- Protocol hint (decode KB1/KB2)
- Adaptive ECU address scan (0x10–0x17)
- Per-protocol PID map (Honda HDS / Yamaha YDT / Suzuki SDT riêng)
- Live monitor liên tục (FreeRTOS Core 1)
- OTA update qua WiFi

### ❌ CHƯA CÓ — ưu tiên cao
- **main.cpp chưa gọi AutoScan::run()** — cần tích hợp
- **Test thực tế trên xe** — chưa test lần nào
- **DTC lookup table** — có mã hex, chưa có tên lỗi
- **K-Line CH2** (GPIO15/14) — hardware có, firmware chưa code

### ❌ CHƯA CÓ — ưu tiên thấp hơn
- Mobile app / BLE
- Security Access SID 0x27 (cần cho ROM Honda RH850)
- PSRAM database đầy đủ (file có, chưa link)
- SD card logging
- Harley CAN đầy đủ (skeleton chỉ có)
- ECU flashing (write)

---

## 7. THỨ TỰ LÀM TIẾP THEO

```
Bước 1: Tích hợp AutoScan::run() vào main.cpp
Bước 2: Flash lên board ESP32-S3 thực (cắm USB)
Bước 3: Test Honda Winner/Wave/Vario với K-Line
Bước 4: Test Yamaha NVX / Exciter
Bước 5: Test Suzuki Raider FI
Bước 6: Build DTC lookup table (mã hex → tên lỗi)
Bước 7: (Tùy) Harley CAN đầy đủ (sau khi 3 hãng kia ổn)
```
