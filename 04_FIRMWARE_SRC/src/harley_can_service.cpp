#include "config.h"
#include <driver/twai.h>

#define HARLEY_REQ_ID    0x7DF
#define HARLEY_RESP_ID   0x7E8
#define HARLEY_TIMEOUT_MS 200   // Giảm từ 1500ms — ECU OBD-II phải trả response trong <200ms; 1500ms chặn task quá lâu

// Gửi request OBD2 chuẩn (Mode 01/09)
// ISO 15765-2: Single Frame phải đủ 8 byte, padding 0xCC (hoặc 0xAA/0x55 tùy OEM).
// DLC < 8 sẽ bị nhiều ECU Harley/GM drop → luôn timeout.
bool harley_send_obd2(uint8_t mode, uint8_t pid) {
    twai_message_t msg = {};
    msg.identifier = HARLEY_REQ_ID;
    msg.data_length_code = 8;        // Bắt buộc 8 byte cho OBD-II single frame
    msg.extd = 0;
    msg.rtr  = 0;
    // PCI=0x02 (single frame, 2 byte payload), mode, pid, + padding 0xCC
    uint8_t _d[8] = {0x02, mode, pid, 0xCC, 0xCC, 0xCC, 0xCC, 0xCC};
    memcpy(msg.data, _d, 8);
    return twai_transmit(&msg, pdMS_TO_TICKS(HARLEY_TIMEOUT_MS)) == ESP_OK;
}

// Nhận response, trả về số byte payload thực
int harley_read_payload(uint8_t* out_buf, size_t max_len) {
    twai_message_t rx;
    if (twai_receive(&rx, pdMS_TO_TICKS(HARLEY_TIMEOUT_MS)) != ESP_OK) return 0;
    if (rx.identifier != HARLEY_RESP_ID) return 0;

    int payload = rx.data[0] - 2; // Bỏ length + 0x41/0x49
    if (payload <= 0 || payload > (int)max_len) return 0;
    memcpy(out_buf, &rx.data[2], payload);
    return payload;
}

// ⛔ AN TOÀN: Chặn mọi lệnh flash qua CAN
bool harley_flash_check() {
    Serial.println("[SAFETY] Harley flash DISABLED. Chỉ hỗ trợ Read DTC/PID.");
    return false;
}