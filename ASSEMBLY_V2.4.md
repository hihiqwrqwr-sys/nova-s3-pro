# Nova S3 Pro — Bản Lắp Ráp V2.5 (DevKit N16R8)
> Cập nhật: 2026-04-19 | Dùng ESP32-S3-DevKitC-1 N16R8 — AMS1117 bỏ (có sẵn trên DevKit)

---

## 1. DANH SÁCH LINH KIỆN (BOM)

| STT | Nhóm | Linh kiện | Thông số | SL | Ghi chú |
|-----|------|-----------|----------|----|---------|
| 1 | MCU | **ESP32-S3-DevKitC-1 N16R8** | Flash 16MB, PSRAM 8MB, có AMS1117+USB-C | 01 | AMS1117 có sẵn trên board |
| 2 | K-Line | L9637D (SO8) + Đế DIP8 | IC giao tiếp K-Line | 01 | CH1 duy nhất (GPIO17/16) |
| 3 | CAN | SN65HVD230 Module | Module 2.54mm | 01 | |
| 4 | Nguồn | Module MP1584EN | 12V → 5V, 3A | 01 | Chỉnh biến trở ra 5.0V TRƯỚC khi lắp |
| 5 | Bảo vệ | Diode 1N5822 (Schottky 3A, DO-201) | Chống ngược cực | 01 | |
| 6 | Bảo vệ | TVS 1.5KE33A | Chống quá áp 33V | 01 | |
| 7 | Bảo vệ | Cầu chì 1A + Đế cầu chì | | 01 | |
| 8 | Bảo vệ RX | Zener BZX55C3V6 (3.6V) | Bảo vệ GPIO16 | 01 | |
| 9 | Tụ hóa | 1000uF/25V | Lọc 12V đầu vào | 01 | |
| 10 | Tụ hóa | 220uF/16V | Lọc 5V vào DevKit | 01 | |
| 11 | Tụ gốm | 104 (100nF) | Lọc cao tần sát VCC mỗi IC | 03 | L9637D + SN65HVD230 + dự phòng |
| 12 | Tụ gốm | 4.7nF | Split Termination CAN (điểm X) | 01 | |
| 13 | Tụ gốm | 100pF | Lọc xung K-Line chân 6 L9637D | 01 | |
| 14 | Trở | 1kΩ 1/4W | TX K-Line + pull-up K-Line 12V + dự phòng | 03 | |
| 15 | Trở | 470Ω 1/4W | Chia áp RX K-Line (K_OUT → GPIO16) | 01 | |
| 16 | Trở | 62Ω 1/4W | Split Termination CAN (×2) | 02 | |
| 17 | Trở | 10kΩ 1/4W | Chia áp VBAT ADC (thượng — nối 12V) | 01 | |
| 18 | Trở | 2.2kΩ 1/4W | Chia áp VBAT ADC (hạ — nối GND) | 01 | |
| 19 | Trở | 220Ω 1/4W | Hạn dòng LED (GPIO2 + GPIO38) | 02 | LED có sẵn trên DevKit, tuỳ chọn |
| 20 | Kết nối | Jack OBD2 Male 16 chân | | 01 | |
| 21 | Dây | 24AWG nhiều màu | Đỏ/Đen/Cam/Tím/Xanh ngọc | 1 bộ | |
| 22 | Board | Board đục lỗ 9×15cm | | 01 | |

> **Đã bỏ:** AMS1117-3.3, tụ 47uF/10V (thay thế bởi mạch nguồn có sẵn trên DevKit)
> **Giá thành dự kiến: ~260.000 VNĐ**

---

## 2. SƠ ĐỒ ĐẤU NỐI

### Thứ tự thi công: Nguồn → K-Line → CAN → VBAT ADC → ESP32

---

### CỤM NGUỒN

```
Dây ĐỎ (12V xe)
   └─→ Cầu chì 1A
        └─→ [Điểm A]
               ├── TVS 1.5KE33A (song song xuống GND — vạch trắng về Điểm A)
               └─→ Diode 1N5822 (vạch trắng vào mạch)
                        └─→ [Điểm B — 12V bảo vệ]
                               ├── Tụ hóa 1000uF/25V (xuống GND)
                               ├── L9637D Vs chân 5 (12V bus K-Line)
                               └─→ Module MP1584EN (IN=12V → OUT=5V)
                                        └─→ [5V — Dây CAM]
                                               ├── Tụ hóa 220uF/16V (xuống GND)
                                               ├── DevKit chân 5V  ← cấp nguồn cho toàn board
                                               │        └─→ [AMS1117 trên DevKit → 3.3V]
                                               │                  └─→ DevKit chân 3V3
                                               │                            └─→ SN65HVD230 VCC
                                               └── L9637D Vcc chân 8 (cần đúng 5V)
```

> **Quan trọng:** Chỉnh biến trở MP1584 ra đúng **5.0V** bằng đồng hồ **trước** khi nối vào DevKit.

---

### CỤM K-LINE — L9637D (CH1 duy nhất)

```
Nguồn chip:
  Chân 5 (Vs)  ─── Điểm B (12V bảo vệ)
  Chân 8 (Vcc) ─── 5V từ MP1584  ← KHÔNG dùng 3.3V, L9637D cần đúng 5V
  Chân 2 (GND) ─── GND

Kích hoạt:
  GPIO 13 ──────── Chân 3 (LO)   ← LOW = ACTIVE, HIGH = TẮT

TX (ESP32 → xe):
  GPIO 17 ──→ Trở 1kΩ ──→ Chân 4 (K_IN)

RX (xe → ESP32):
  Chân 1 (K_OUT) ──→ Trở 470Ω ──→ [Điểm nối GPIO16]
                                       ├── GPIO 16
                                       ├── Zener 3.6V (vạch đen hướng về GPIO16) → GND
                                       └── Trở 1kΩ → GND

Bus K-Line ra xe:
  Chân 6 (K) ──→ Trở 1kΩ → 12V (pull-up) + Tụ 100pF → GND ──→ Dây TÍM → Chân 7 OBD2
```

---

### CỤM CAN BUS — SN65HVD230

```
Nguồn chip:
  Chân 3 (VCC) ─── 3.3V
  Chân 2 (GND) ─── GND
  Chân 8 (RS)  ─── GND  ← BẮT BUỘC, ép chế độ High-speed

Dữ liệu:
  GPIO 12 ─── Chân 1 (D / TX)
  GPIO 11 ─── Chân 4 (R / RX)

Split Termination:
  Chân 7 (CANH) ──→ Trở 62Ω ──→ [Điểm X]
  Chân 6 (CANL) ──→ Trở 62Ω ──→ [Điểm X]
                                      └── Tụ 4.7nF → GND

Ra xe:
  Chân 7 (CANH) ──→ Dây XANH NGỌC → Chân 6 OBD2
  Chân 6 (CANL) ──→ Dây XANH NGỌC → Chân 14 OBD2
```

---

### CỤM ĐO ĐIỆN ẮC QUY (VBAT ADC)

```
Điểm B (12V bảo vệ)
   └─→ Trở 10kΩ ──→ [GPIO 10 — ADC1_CH9]
                         └── Trở 2.2kΩ → GND
```

> Tỉ lệ: V_gpio = V_batt × 2.2/(10+2.2) = V_batt × 0.180
> Tính ngược: V_batt = V_gpio × 5.545
> Tại 12V → GPIO10 = 2.16V (an toàn trong dải 3.3V của ESP32)

---

### JACK OBD2 MALE (nhìn từ mặt hàn)

```
      ┌─────────────────────────────┐
      │  8  7  6  5  4  3  2  1    │
      │ 16 15 14 13 12 11 10  9    │
      └─────────────────────────────┘

  Chân 16 ── ĐỎ        (12V)
  Chân 4,5 ─ ĐEN       (GND — nối chung)
  Chân  7 ── TÍM       (K-Line)
  Chân  6 ── XANH NGỌC (CAN High)
  Chân 14 ── XANH NGỌC (CAN Low)
```

---

## 3. BẢNG CHÂN GPIO (KHÓA — KHÔNG ĐỔI)

| GPIO | Chức năng | Nối tới | Ghi chú |
|------|-----------|---------|---------|
| 17 | UART1-TX K-Line | Chân 4 K_IN L9637D | Qua 1kΩ |
| 16 | UART1-RX K-Line | Chân 1 K_OUT L9637D | Qua 470Ω/1kΩ + Zener 3.6V |
| 13 | K-Line EN | Chân 3 LO L9637D | LOW=active |
| 12 | CAN-TX | Chân 1 D SN65HVD230 | |
| 11 | CAN-RX | Chân 4 R SN65HVD230 | |
| 10 | VBAT ADC | Cầu chia 10kΩ/2.2kΩ | ADC1_CH9 |
| 2 | LED Status 1 | LED qua 220Ω | |
| 38 | LED Status 2 | LED qua 220Ω | |
| 15,14 | Dự phòng CH2 | Không đấu | Để trống |

> **TUYỆT ĐỐI KHÔNG** đấu dây vào GPIO 26–32 (PSRAM nội bộ), GPIO 45, 46.

---

## 4. QUY TẮC VÀNG

| # | Quy tắc |
|---|---------|
| 1 | Hàn thứ tự: Điện trở/Diode → Tụ → Module nguồn → IC → ESP32 |
| 2 | Đo 12V, 5V, 3.3V đạt chuẩn **trước** khi hàn chip |
| 3 | Chân 8 RS của SN65HVD230 phải thông xuống GND |
| 4 | Tại GPIO16 điện áp nghỉ phải đo được ~3.3V (không phải 12V) |
| 5 | Dây tín hiệu (TX/RX/CAN) không đi sát dây nguồn 12V |
| 6 | Test bằng nguồn 12V-2A trên bàn **trước** khi cắm xe |
| 7 | Giữ STRICT_VERIFICATION=1 — không flash ECU thật cho tới khi xác nhận spec Honda Keihin |

---

## 5. KIỂM TRA NHANH SAU LẮP

| Điểm đo | Kết quả đúng |
|---------|--------------|
| Sau cầu chì, trước 1N5822 | 12V |
| Sau 1N5822 (Điểm B) | ~11.5V (Vf ≈ 0.5V) |
| Ra MP1584 | 5.0V ± 0.1V |
| Ra AMS1117 | 3.3V ± 0.1V |
| GPIO16 khi không cắm xe | ~3.3V |
| GPIO13 khi firmware đang scan | LOW (0V) |
| Chân 8 SN65HVD230 → GND | thông mạch |
| GPIO10 khi cắm nguồn 12V | ~2.16V |
