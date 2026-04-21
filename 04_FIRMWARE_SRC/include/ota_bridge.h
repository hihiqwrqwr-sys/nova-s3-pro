// ota_bridge.h — Nova S3 Pro OTA firmware update qua BLE NUS
// Webapp tải .bin qua Wi-Fi/4G/5G rồi đẩy binary chunks vào NUS RX.
// Giao thức (khớp với 06_WEBAPP/nova_s3_app.html v7.0):
//   phone → ESP:  "ota_begin <size> <sha256-hex>\n"
//   ESP  → phone: "OTA_ACK:0"            (handshake OK)
//   phone → ESP:  [binary chunks — đúng <size> byte, không có terminator]
//   phone → ESP:  "ota_end\n"
//   ESP  → phone: "OTA_DONE" | "OTA_ERR:<msg>"  → reboot khi DONE
//
// Trong lúc OTA, byte sink của BleBridge hấp thụ đúng <size> byte binary;
// mọi byte dư (ví dụ "ota_end\n") rơi về line queue như bình thường.
#pragma once
#include <Arduino.h>

namespace OtaBridge {
    void begin();

    // Trả true nếu lệnh đã được OTA xử lý (không cần dispatch tiếp).
    bool handleCommand(const String& cmd);

    // Có đang trong phiên OTA không (chặn flash ECU / monitor trong lúc này).
    bool isActive();
}
