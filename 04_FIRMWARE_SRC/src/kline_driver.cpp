#include "config.h"
#include <HardwareSerial.h>

// [F1 FIX] Share UART1 HardwareSerial instance with FINAL_AUTOSCAN.
// Trước đây kline_driver tạo `static HardwareSerial KLineSerial(1)` riêng,
// AutoScan tạo `HardwareSerial kline(1)` — hai instance cùng peripheral UART1
// gây undefined behavior. Nay dùng extern để cả hai module chia sẻ 1 object.
extern HardwareSerial kline;

static uint8_t rx_echo_buffer[32];  // Tăng từ 8 → 32: tránh mất byte khi ECU phản hồi sớm
static volatile size_t rx_echo_idx = 0;

void kline_begin() {
    // PIN_KLINE_EN là hằng số có thể != 0 ngay cả khi không dùng EN → dùng compile guard
    #if defined(PIN_KLINE_EN) && (PIN_KLINE_EN > 0)
        pinMode(PIN_KLINE_EN, OUTPUT);
        digitalWrite(PIN_KLINE_EN, LOW);  // L9637D: LOW=ACTIVE, HIGH=INHIBIT
    #endif
    // [F1 FIX] End trước khi begin — clean driver release nếu AutoScan đã install trước.
    kline.end();
    kline.begin(KLINE_BAUD, SERIAL_8N1, PIN_KLINE_RX, PIN_KLINE_TX);
    kline.setRxBufferSize(512);
    rx_echo_idx = 0;
}

// ✅ 5-BAUD INIT (Bit-bang chính xác 200ms/bit)
bool kline_5baud_init(uint8_t init_byte) {
    pinMode(PIN_KLINE_TX, OUTPUT);
    digitalWrite(PIN_KLINE_TX, LOW); delay(200); // Start bit

    for (int i = 0; i < 8; i++) {
        digitalWrite(PIN_KLINE_TX, (init_byte >> i) & 1 ? HIGH : LOW);
        delay(200); // 5 baud = 200ms/bit
    }
    digitalWrite(PIN_KLINE_TX, HIGH); delay(200); // Stop bit
    // [BUG#5 FIX] Re-attach UART1 TX sau bit-bang để kline_send_frame hoạt động lại
    kline.begin(KLINE_BAUD, SERIAL_8N1, PIN_KLINE_RX, PIN_KLINE_TX);
    kline.setRxBufferSize(512);
    delay(100); // Chờ ECU trả keywords
    return true;
}

// ✅ GỬI FRAME CÓ XỬ LÝ ECHO + TIMING P1
bool kline_send_frame(const uint8_t* tx, size_t len, uint32_t p1_us) {
    for (size_t i = 0; i < len; i++) {
        kline.write(tx[i]);
        kline.flush();

        // ✅ "Nuốt" echo byte với timeout ngắn
        uint32_t start = micros();
        while ((micros() - start) < 2000) {
            if (kline.available()) {
                uint8_t echo = kline.read();
                if (echo == tx[i]) break; // Echo khớp → OK
                // Echo lạ → lưu vào buffer tạm (có thể là phản hồi sớm)
                if (rx_echo_idx < sizeof(rx_echo_buffer)) {
                    rx_echo_buffer[rx_echo_idx++] = echo;
                }
                break;
            }
        }
        delayMicroseconds(p1_us); // Wait P1 inter-byte delay
    }
    return true;
}

// ✅ NHẬN FRAME VỚI TIMEOUT P2 + XỬ LÝ ECHO BUFFER
size_t kline_receive_frame(uint8_t* rx_buf, size_t max_len, uint32_t p2_timeout_ms) {
    // Flush echo buffer vào đầu rx_buf — KHÔNG return ngay; phải đọc tiếp UART
    // Lỗi cũ: return ngay sau copy echo → cụt toàn bộ response thật từ ECU
    size_t idx = 0;
    if (rx_echo_idx > 0) {
        idx = (rx_echo_idx < max_len) ? rx_echo_idx : max_len;
        memcpy(rx_buf, rx_echo_buffer, idx);
        rx_echo_idx = 0;
    }

    // Tiếp tục đọc dữ liệu thật từ ECU cho đến max_len hoặc timeout
    uint32_t start = millis();
    while ((millis() - start) < p2_timeout_ms && idx < max_len) {
        if (kline.available()) {
            rx_buf[idx++] = kline.read();
            start = millis(); // Reset timeout khi có byte mới
        }
    }
    return idx;
}

// ✅ CHECKSUM KWP FRAME: (0x100 - sum) & 0xFF
uint8_t calc_checksum_kwp(const uint8_t* data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) sum += data[i];
    return (0x100 - (sum & 0xFF)) & 0xFF;
}