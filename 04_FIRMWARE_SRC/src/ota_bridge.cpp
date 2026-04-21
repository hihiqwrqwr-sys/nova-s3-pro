// ota_bridge.cpp — OTA firmware update qua BLE NUS.
// Xem ota_bridge.h để biết giao thức.
#include "ota_bridge.h"
#include "ble_bridge.h"
#include "config.h"         // FW_VERSION
#include <Update.h>
#include <esp_task_wdt.h>

namespace {
    // Echo response ra cả Serial + BLE — tiện debug qua USB và vẫn gửi client phone.
    static void otaReply(const char* fmt, ...) {
        char buf[128];
        va_list ap; va_start(ap, fmt);
        int n = vsnprintf(buf, sizeof(buf), fmt, ap);
        va_end(ap);
        if (n <= 0) return;
        Serial.print(buf); Serial.print('\n');
        BleBridge::println(buf);
    }
    static void otaReply_s(const char* msg) {
        Serial.print(msg); Serial.print('\n');
        BleBridge::println(msg);
    }

    volatile bool     g_active       = false;
    volatile uint32_t g_expected     = 0;
    volatile uint32_t g_received     = 0;
    volatile uint32_t g_lastAckBytes = 0;
    uint32_t          g_startMs      = 0;

    // Sink đọc tối đa (expected-received) byte binary, phần dư trả về.
    size_t byteSink(const uint8_t* data, size_t len) {
        if (!g_active) return 0;
        uint32_t remain = (g_expected > g_received) ? (g_expected - g_received) : 0;
        size_t take = (len < remain) ? len : remain;
        if (take > 0) {
            size_t w = Update.write((uint8_t*)data, take);
            if (w != take) {
                // Update lỗi — đóng phiên, phần còn lại rơi về line queue
                otaReply("OTA_ERR:write_fail_%u_%u", (unsigned)w, (unsigned)take);
                Update.abort();
                g_active = false;
                BleBridge::setByteSink(nullptr);
                return take;   // coi như đã tiêu thụ để tránh kẹt
            }
            g_received += take;
            // ACK mỗi ~10KB để webapp biết firmware còn sống (không bắt buộc chờ)
            if (g_received - g_lastAckBytes >= 10240) {
                g_lastAckBytes = g_received;
                otaReply("OTA_ACK:%u", (unsigned)g_received);
            }
            // Reset WDT — OTA ghi flash có thể chặn hàng trăm ms
            esp_task_wdt_reset();
        }
        return take;
    }
}

void OtaBridge::begin() {
    g_active = false;
    g_expected = g_received = g_lastAckBytes = 0;
}

bool OtaBridge::isActive() { return g_active; }

bool OtaBridge::handleCommand(const String& cmd) {
    // Không touch tolower ở đây — main.cpp đã làm rồi trước khi vào dispatch.
    if (cmd.startsWith("version")) {
        otaReply("Firmware: v%s", FW_VERSION);
        return true;
    }

    if (cmd.startsWith("ota_begin")) {
        // parse: ota_begin <size> <sha256-hex>
        int sp1 = cmd.indexOf(' ');
        int sp2 = (sp1 > 0) ? cmd.indexOf(' ', sp1 + 1) : -1;
        if (sp1 < 0) {
            otaReply_s("OTA_ERR:bad_format");
            return true;
        }
        uint32_t size = (uint32_t)cmd.substring(sp1 + 1, sp2 > 0 ? sp2 : cmd.length()).toInt();
        if (size < 1024 || size > 4 * 1024 * 1024) {
            otaReply("OTA_ERR:bad_size_%u", (unsigned)size);
            return true;
        }
        if (g_active) {
            otaReply_s("OTA_ERR:already_active");
            return true;
        }
        if (!Update.begin(size, U_FLASH)) {
            otaReply("OTA_ERR:begin_%s", Update.errorString());
            return true;
        }
        g_active = true;
        g_expected = size;
        g_received = 0;
        g_lastAckBytes = 0;
        g_startMs = millis();
        BleBridge::setByteSink(&byteSink);
        otaReply("OTA_ACK:0");
        Serial.printf("[OTA] begin — size=%u\n", (unsigned)size);
        return true;
    }

    if (cmd.startsWith("ota_end")) {
        if (!g_active) {
            otaReply_s("OTA_ERR:not_active");
            return true;
        }
        // Gỡ sink trước — tránh race với packet kế tiếp
        BleBridge::setByteSink(nullptr);
        bool complete = (g_received >= g_expected);
        if (!complete) {
            otaReply("OTA_ERR:short_%u_%u", (unsigned)g_received, (unsigned)g_expected);
            Update.abort();
            g_active = false;
            return true;
        }
        if (!Update.end(true)) {
            otaReply("OTA_ERR:end_%s", Update.errorString());
            g_active = false;
            return true;
        }
        uint32_t dur = millis() - g_startMs;
        otaReply("OTA_DONE:%u_in_%ums", (unsigned)g_received, (unsigned)dur);
        Serial.printf("[OTA] done — %u bytes in %u ms — rebooting\n",
                      (unsigned)g_received, (unsigned)dur);
        delay(400);           // để phone kịp nhận OTA_DONE
        ESP.restart();
        return true;
    }

    // ota_abort (optional): user huỷ giữa chừng
    if (cmd.startsWith("ota_abort")) {
        if (g_active) {
            BleBridge::setByteSink(nullptr);
            Update.abort();
            g_active = false;
            otaReply_s("OTA_ERR:aborted");
        }
        return true;
    }

    return false;
}
