// ble_bridge.cpp — Nordic UART Service (NUS) cho Nova S3 Pro
// Dùng BLEDevice (built-in Arduino-ESP32, không cần lib_deps thêm).
// Giao thức: UUID trùng Nordic NUS để Web Bluetooth + app nRF Connect đều dùng được.
// RX char (phone → ESP32): WRITE / WRITE_NR
// TX char (ESP32 → phone): NOTIFY
//
// An toàn: mọi truy cập rxQueue đều qua mutex để tránh race giữa BLE callback (Core 0)
// và main loop() (Core 1).

#include "ble_bridge.h"
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include <freertos/semphr.h>
#include <vector>

namespace {
    constexpr const char* NUS_SERVICE_UUID = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E";
    constexpr const char* NUS_RX_UUID      = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"; // phone → ESP32
    constexpr const char* NUS_TX_UUID      = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"; // ESP32 → phone

    BLEServer*          g_server  = nullptr;
    BLECharacteristic*  g_txChar  = nullptr;
    BLECharacteristic*  g_rxChar  = nullptr;
    volatile bool       g_connected = false;
    volatile bool       g_needRestartAdv = false;

    SemaphoreHandle_t   g_rxMutex = nullptr;
    String              g_rxBuffer;                 // tích lũy đến khi gặp '\n'
    std::vector<String> g_rxQueue;                  // dòng đã hoàn chỉnh
    volatile BleBridge::ByteSink g_byteSink = nullptr;

    class ServerCb : public BLEServerCallbacks {
        void onConnect(BLEServer*) override { g_connected = true; }
        void onDisconnect(BLEServer*) override {
            g_connected = false;
            g_needRestartAdv = true;   // advertise lại để khách kết nối tiếp
        }
    };

    class RxCb : public BLECharacteristicCallbacks {
        void onWrite(BLECharacteristic* ch) override {
            const uint8_t* data = ch->getData();
            size_t len = ch->getLength();
            if (!data || len == 0) return;

            // ── Byte sink ưu tiên (OTA binary) ──
            // Sink có thể ăn một phần hoặc toàn bộ packet; phần dư rơi vào line buffer.
            size_t consumed = 0;
            BleBridge::ByteSink sink = g_byteSink;
            if (sink) {
                consumed = sink(data, len);
                if (consumed > len) consumed = len;
                if (consumed == len) return;  // packet đã tiêu thụ hết
            }

            if (!g_rxMutex) return;
            if (xSemaphoreTake(g_rxMutex, pdMS_TO_TICKS(50)) != pdTRUE) return;
            for (size_t i = consumed; i < len; ++i) {
                char c = (char)data[i];
                if (c == '\r') continue;
                if (c == '\n') {
                    if (g_rxBuffer.length() > 0) {
                        g_rxQueue.push_back(g_rxBuffer);
                        g_rxBuffer = "";
                    }
                } else {
                    if (g_rxBuffer.length() < 128) g_rxBuffer += c;
                }
            }
            xSemaphoreGive(g_rxMutex);
        }
    };

    // Gửi chunk 20 byte (MTU mặc định NUS). Nếu negotiate được MTU lớn hơn có thể tăng.
    void sendChunks(const uint8_t* data, size_t len) {
        if (!g_txChar || !g_connected) return;
        constexpr size_t CHUNK = 20;
        for (size_t i = 0; i < len; i += CHUNK) {
            size_t n = (len - i < CHUNK) ? (len - i) : CHUNK;
            g_txChar->setValue((uint8_t*)(data + i), n);
            g_txChar->notify();
            // Tránh congest notification queue khi gửi log dài
            delay(4);
        }
    }
}

void BleBridge::begin(const char* deviceName) {
    g_rxMutex = xSemaphoreCreateMutex();

    BLEDevice::init(deviceName ? deviceName : "Nova-S3");
    BLEDevice::setPower(ESP_PWR_LVL_P9);  // +9dBm — phủ 5-10m (ESP_PWR_LVL_P7 không tồn tại trong core 2.0.14)

    g_server = BLEDevice::createServer();
    g_server->setCallbacks(new ServerCb());

    BLEService* svc = g_server->createService(NUS_SERVICE_UUID);

    g_txChar = svc->createCharacteristic(NUS_TX_UUID, BLECharacteristic::PROPERTY_NOTIFY);
    g_txChar->addDescriptor(new BLE2902());

    g_rxChar = svc->createCharacteristic(
        NUS_RX_UUID,
        BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
    g_rxChar->setCallbacks(new RxCb());

    svc->start();

    BLEAdvertising* adv = BLEDevice::getAdvertising();
    adv->addServiceUUID(NUS_SERVICE_UUID);
    adv->setScanResponse(true);
    adv->setMinPreferred(0x06);  // iOS-friendly interval
    adv->setMinPreferred(0x12);
    BLEDevice::startAdvertising();

    Serial.printf("[BLE] NUS advertising as '%s' — UUID %s\n",
                  deviceName ? deviceName : "Nova-S3", NUS_SERVICE_UUID);
}

void BleBridge::loop() {
    if (g_needRestartAdv) {
        g_needRestartAdv = false;
        delay(100);                       // iOS cần khoảng trễ mới re-advertise được
        BLEDevice::startAdvertising();
        Serial.println("[BLE] re-advertising after disconnect");
    }
}

bool BleBridge::isConnected() { return g_connected; }

void BleBridge::println(const char* msg) {
    if (!g_connected || !msg) return;
    size_t mlen = strlen(msg);
    // Gửi kèm '\n' cuối để client parse theo dòng
    // Dùng stack buffer nhỏ khi có thể, fallback heap khi lớn
    if (mlen < 200) {
        char buf[202];
        memcpy(buf, msg, mlen);
        buf[mlen] = '\n';
        buf[mlen + 1] = '\0';
        sendChunks((uint8_t*)buf, mlen + 1);
    } else {
        char* buf = (char*)malloc(mlen + 2);
        if (!buf) return;
        memcpy(buf, msg, mlen);
        buf[mlen] = '\n';
        buf[mlen + 1] = '\0';
        sendChunks((uint8_t*)buf, mlen + 1);
        free(buf);
    }
}

void BleBridge::printf(const char* fmt, ...) {
    if (!g_connected || !fmt) return;
    char buf[256];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    if (n <= 0) return;
    // Ép kết thúc bằng \n nếu chưa có
    if ((size_t)n >= sizeof(buf)) n = sizeof(buf) - 1;
    if (buf[n - 1] != '\n') {
        if ((size_t)n < sizeof(buf) - 1) { buf[n++] = '\n'; buf[n] = '\0'; }
    }
    sendChunks((uint8_t*)buf, n);
}

void BleBridge::setByteSink(BleBridge::ByteSink fn) {
    g_byteSink = fn;
}

bool BleBridge::readLine(String& cmd) {
    if (!g_rxMutex) return false;
    if (xSemaphoreTake(g_rxMutex, pdMS_TO_TICKS(5)) != pdTRUE) return false;
    bool has = !g_rxQueue.empty();
    if (has) {
        cmd = g_rxQueue.front();
        g_rxQueue.erase(g_rxQueue.begin());
    }
    xSemaphoreGive(g_rxMutex);
    return has;
}
