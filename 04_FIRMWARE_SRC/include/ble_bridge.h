// ble_bridge.h — Nova S3 Pro BLE UART (Nordic UART Service)
// Mục đích: cho phép webapp điện thoại gửi lệnh + nhận log giống cổng USB Serial.
// UUID theo chuẩn Nordic NUS — tương thích mọi BLE terminal app.
#pragma once
#include <Arduino.h>

namespace BleBridge {
    // Khởi tạo BLE server + NUS service. Gọi trong setup() sau Serial.begin().
    // deviceName hiển thị khi khách scan BLE (ví dụ "Nova-S3-7A4F").
    void begin(const char* deviceName);

    // Gọi định kỳ trong loop() để xử lý reconnect + pending RX queue.
    void loop();

    // Kiểm tra có client điện thoại đang kết nối không.
    bool isConnected();

    // Gửi 1 dòng text tới phone (tự thêm '\n'). MTU an toàn 20 byte — tự chunk.
    void println(const char* msg);
    void printf(const char* fmt, ...);

    // Trả về true + điền `cmd` nếu có lệnh đầy đủ (kết thúc bằng '\n') từ phone.
    // Không block. cmd đã trim \r\n.
    bool readLine(String& cmd);

    // Byte sink — khi set, mọi byte RX đi vào sink TRƯỚC line-buffer.
    // Sink trả về số byte đã tiêu thụ; byte dư (nếu có) mới chạy qua line parser.
    // Dùng cho OTA: hấp thụ đúng `size` byte binary rồi tự clear để lệnh text
    // (ví dụ "ota_end\n") đi qua line queue như bình thường.
    //   fn == nullptr → bỏ sink, về chế độ line-only
    using ByteSink = size_t (*)(const uint8_t* data, size_t len);
    void setByteSink(ByteSink fn);
}
