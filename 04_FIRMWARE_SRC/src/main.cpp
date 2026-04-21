/**
 * ============================================================
 * FILE    : main.cpp
 * PROJECT : Nova S3 Pro v6.3 — ECU Auto-Scan Tool + BLE OTA
 * UPDATED : 2026-04-20
 *
 * THAY ĐỔI v6.3:
 *  - Thêm OTA firmware qua BLE NUS (dùng Update lib)
 *  - Webapp F1 v7.0 tải .bin từ Firebase qua Wi-Fi/4G rồi đẩy vào NUS
 *  - Dispatch lệnh mới: version / ota_begin / ota_end / ota_abort
 *  - BLE byte-sink cho phép hấp thụ binary stream mà vẫn parse được text
 *
 * v6.2: BLE NUS song song Serial; monitor stream qua BLE
 * ============================================================
 */

#include "config.h"
#include "FINAL_AUTOSCAN.h"
#include "ble_bridge.h"
#include "ota_bridge.h"
#include <esp_task_wdt.h>

volatile DeviceState g_sysState = IDLE;

// ─── Helper: print tới cả Serial VÀ BLE (webapp parse cùng format) ─
static void uout(const char* fmt, ...) {
    char buf[256];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    if (n <= 0) return;
    Serial.print(buf);
    // BleBridge::println tự thêm \n nếu thiếu — ở đây gửi raw để tránh double newline
    if (BleBridge::isConnected()) {
        // strip trailing \n đã có (nếu caller gọi "...\n")
        int m = n;
        if (m > 0 && buf[m-1] == '\n') { buf[m-1] = '\0'; m--; }
        if (m > 0 && buf[m-1] == '\r') { buf[m-1] = '\0'; m--; }
        BleBridge::println(buf);
    }
}

// ─── Monitor callback: stream live data qua BLE với format giống Serial ─
// Format trùng với [P6-H] RPM=X TPS=Y% ECT=ZC VBAT_HW=V.VV ECU=E.EV để webapp tái dùng parser
static void bleMonitorCb(const ScanResult& r) {
    if (!BleBridge::isConnected()) return;
    BleBridge::printf("[P6-M] RPM=%.0f TPS=%.1f%% ECT=%.0fC VBAT_HW=%.2f ECU=%.1f",
                      r.rpm, r.tps_pct, r.coolant_c, r.vbat_hw_mv / 1000.0f, r.vbat_ecu_raw);
}

// ─── Menu lệnh ──────────────────────────────────────
static void printHelp() {
    uout("\n=== Nova S3 Pro v%s — Commands ===\n", FW_VERSION);
    uout("  scan     — Auto-scan ECU (K-Line fast/5baud + CAN)\n");
    uout("  clear    — Clear DTC fault codes\n");
    uout("  stop     — Close diagnostic session\n");
    uout("  monitor  — Live data monitor every 500ms\n");
    uout("  mstop    — Stop live data monitor\n");
    uout("  status   — Vbat, heap, PSRAM, scan state, BLE\n");
    uout("  flash    — Flash ECU rom (STRICT_VERIFICATION=0 required)\n");
    uout("  version  — Show firmware version\n");
    uout("  ota_*    — OTA self-update via BLE (webapp-driven)\n");
    uout("  help     — Show this menu\n");
    uout("====================================\n");
}

// ─── Voltage check dùng AutoScan ADC ─
static bool voltageOk() {
    uint32_t mv = AutoScan::readVbat_mV();
    if (mv < MIN_VOLTAGE_MV) {
        uout("[ERR] Vbat=%u mV < %u mV — abort!\n", mv, MIN_VOLTAGE_MV);
        return false;
    }
    return true;
}

// ─── Dispatch lệnh (dùng chung cho Serial lẫn BLE) ─
static void processCommand(String cmd) {
    cmd.trim();
    cmd.toLowerCase();
    if (cmd.length() == 0) return;

    // ── OTA & version (ưu tiên, OtaBridge tự trả true nếu đã xử lý) ──
    if (OtaBridge::handleCommand(cmd)) return;

    // Trong lúc OTA đang chạy, từ chối mọi lệnh khác để tránh ghi flash song song
    if (OtaBridge::isActive()) {
        uout("[OTA] busy — lệnh '%s' bị bỏ qua\n", cmd.c_str());
        return;
    }

    // ── Mode aliases (webapp gửi từ 3 nút ECO/NORMAL/SPORT) ──
    if (cmd == "mode_eco" || cmd == "mode_normal" || cmd == "mode_sport") {
        // Hiện tại chỉ ack — map thật sự do lệnh 'flash' kế tiếp viết vào ECU.
        uout("[MODE] set %s (pending flash)\n", cmd.c_str() + 5);
        return;
    }

    // ── SCAN ──
    if (cmd == "scan") {
        if (AutoScan::isMonitoring()) {
            uout("[CMD] Stop monitor first: mstop\n");
        } else {
            g_sysState = KLINE_INIT;
            uout("\n[CMD] Scanning ECU...\n");
            ScanResult r = AutoScan::run();
            g_sysState = r.lastError == DiagResult::OK ? SECURITY_OK : IDLE;
            // Stream tóm tắt kết quả qua BLE (Serial đã in qua printResult bên trong run())
            if (BleBridge::isConnected()) {
                BleBridge::printf("[SCAN] Profile: %s conf=%d%%", r.profileName, r.confidence);
                BleBridge::printf("[SCAN] DTCs: %d", r.dtcCount);
                for (int i = 0; i < r.dtcCount && i < 10; ++i) {
                    char code[8]; dtc_bytes_to_str(r.dtcCodes[i], code);
                    char desc[80]={0}; uint8_t sev=0;
                    lookup_dtc(code, desc, sizeof(desc), &sev);
                    BleBridge::printf("DTC %s — %s", code, desc[0]?desc:"(no description)");
                }
                BleBridge::printf("[SCAN] Done lastError=0x%02X", (uint8_t)r.lastError);
            }
        }

    // ── CLEAR DTC ──
    } else if (cmd == "clear") {
        uout("[CMD] Clearing DTC...\n");
        DiagResult res = AutoScan::clearDTC();
        if (res == DiagResult::OK) uout("[CMD] DTC cleared OK\n");
        else uout("[CMD] Clear failed — code 0x%02X\n", (uint8_t)res);

    // ── STOP ──
    } else if (cmd == "stop") {
        if (AutoScan::isMonitoring()) AutoScan::stopMonitor();
        AutoScan::stopSession();
        g_sysState = IDLE;
        uout("[CMD] Session stopped\n");

    // ── MONITOR ──
    } else if (cmd == "monitor") {
        if (AutoScan::isMonitoring()) {
            uout("[CMD] Already monitoring — 'mstop' to stop\n");
        } else if (AutoScan::lastResult().lastError != DiagResult::OK) {
            uout("[CMD] No ECU session — run 'scan' first\n");
        } else {
            uout("[CMD] Live monitor @ 500ms (mstop to stop)\n");
            // Dùng callback BLE khi có phone kết nối; Serial vẫn có log từ AutoScan
            AutoScan::startMonitor(500, bleMonitorCb);
        }

    } else if (cmd == "mstop") {
        AutoScan::stopMonitor();
        uout("[CMD] Monitor stopped\n");

    // ── STATUS ──
    } else if (cmd == "status") {
        uint32_t vbat = AutoScan::readVbat_mV();
        const ScanResult& r = AutoScan::lastResult();
        uout("\n--- System Status ---\n");
        uout("Vbat     : %u mV (%s)\n", vbat, vbat >= MIN_VOLTAGE_MV ? "OK" : "LOW");
        uout("Heap     : %u B free\n", ESP.getFreeHeap());
        uout("PSRAM    : %u B free\n", ESP.getFreePsram());
        uout("State    : %d\n", (int)g_sysState);
        uout("Monitor  : %s\n", AutoScan::isMonitoring() ? "YES" : "NO");
        uout("Last ECU : %s (conf=%d%%)\n", r.profileName, r.confidence);
        uout("Bus Qual : %d%%\n", r.busQuality);
        uout("BLE      : %s\n", BleBridge::isConnected() ? "CONNECTED" : "advertising");
        uout("---------------------\n");

    // ── FLASH ──
    } else if (cmd == "flash") {
#if STRICT_VERIFICATION
        uout("[SAFETY] STRICT_VERIFICATION=1 — flash blocked\n");
#else
        if (voltageOk()) {
            if (AutoScan::isMonitoring()) AutoScan::stopMonitor();
            AutoScan::stopSession();
            kline_begin();
            g_sysState = FLASHING;
            bool ok = flash_rom_with_retry("/test.bin", 0x0000);
            g_sysState = ok ? IDLE : ERROR_STATE;
            uout("[FLASH] result=%s\n", ok ? "OK" : "FAIL");
        }
#endif

    } else if (cmd == "help") {
        printHelp();

    } else {
        uout("[CMD] Unknown: '%s' — type 'help'\n", cmd.c_str());
    }
}

// ════════════════════════════════════════════════════════════
void setup() {
    Serial.begin(115200);
    delay(2000);
    Serial.printf("\n=== Nova S3 Pro v%s FINAL_AUTOSCAN + BLE + OTA ===\n", FW_VERSION);

    // Watchdog: BLE init chậm ~800ms + scan 8s → 20s an toàn
    esp_task_wdt_init(20, true);
    esp_task_wdt_add(NULL);

    pinMode(LED_BUILTIN, OUTPUT);

    g_db_mutex = xSemaphoreCreateMutex();
    if (!load_database_safe("/ecu_data.json")) {
        Serial.println("[WARN] DB not loaded — limited mode (no DTC names)");
    }

    AutoScan::begin(true);

    // BLE init: tên kèm MAC suffix để khách phân biệt nhiều thiết bị
    uint64_t mac = ESP.getEfuseMac();
    char bleName[24];
    snprintf(bleName, sizeof(bleName), "Nova-S3-%04X",
             (uint16_t)(mac & 0xFFFF));
    BleBridge::begin(bleName);
    OtaBridge::begin();

    esp_task_wdt_reset();
    Serial.println("[OK] Setup complete");
    printHelp();
}

// ════════════════════════════════════════════════════════════
void loop() {
    esp_task_wdt_reset();

    // BLE housekeeping (re-advertise sau disconnect)
    BleBridge::loop();

    // Duy trì session K-Line (TesterPresent định kỳ)
    AutoScan::keepAlive();

    // ── Serial input ────────────────────────────────────────
    if (Serial.available()) {
        String cmd = Serial.readStringUntil('\n');
        processCommand(cmd);
    }

    // ── BLE input ───────────────────────────────────────────
    String bleCmd;
    if (BleBridge::readLine(bleCmd)) {
        Serial.printf("[BLE] <- '%s'\n", bleCmd.c_str());
        processCommand(bleCmd);
    }

    // Voltage guard khi đang flash
    if (g_sysState == FLASHING && !voltageOk()) {
        uout("[ERR] Voltage dropped during flash — abort!\n");
        g_sysState = ERROR_STATE;
    }

    // LED heartbeat 500ms (chậm dần khi BLE connect để thấy trạng thái)
    static uint32_t last_led = 0;
    uint32_t hb = BleBridge::isConnected() ? 200 : 500;
    if (millis() - last_led > hb) {
        digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
        last_led = millis();
    }
}
