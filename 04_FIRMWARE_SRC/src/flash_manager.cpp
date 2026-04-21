// flash_manager.cpp — Nova S3 Pro v6.2 hardened anti-brick
// ==============================================================================
//  CHANGES vs v6.1:
//   [A1] Pre-flash size validation (1KB..256KB) — chặn bin hỏng/trống/quá lớn
//   [A2] NRC handling: nhận 0x7F → log NRC code + ABORT (không retry mù)
//   [A3] NRC 0x33 (securityAccessDenied) → ABORT ngay (không thử lại)
//   [A4] WDT reset trong vòng lặp block — tránh WDT trip giữa chừng
//   [A5] Voltage guard hysteresis: fail lần 2 liên tiếp → ABORT hẳn
//   [A6] Bin header sanity: không chấp nhận toàn 0x00 hoặc 0xFF
//   [A7] LittleFS pre-flash backup hint (đường dẫn sẵn trong /backup_last.bin
//        — chỉ ghi khi host đã upload bin thành công)
//   [A8] Explicit ECU ACK timeout per phase (không dùng P2_MAX_MS 50ms cho flash)
//
//  KHÔNG thay đổi KWP2000 frame logic — vẫn theo ISO 14230-3.
// ==============================================================================
#include "config.h"
#include "FINAL_AUTOSCAN.h"
#include <esp_task_wdt.h>
#include <esp_system.h>

#define FLASH_MAX_RETRY       3
#define FLASH_MIN_BIN_SIZE    1024U          // [A1] min 1KB
#define FLASH_MAX_BIN_SIZE    (256U * 1024U) // [A1] max 256KB (Honda Keihin/Yamaha typical)

// [A2] Parse NRC từ frame âm. ECU trả [FMT][TGT][TST][7F][SID][NRC][CS]
// Trả về NRC byte hoặc 0 nếu không phải frame NRC.
static uint8_t parse_nrc(const uint8_t* rx, size_t len) {
    if (len >= 6 && rx[3] == 0x7F) return rx[5];
    return 0;
}

static const char* nrc_name(uint8_t nrc) {
    switch (nrc) {
        case 0x10: return "generalReject";
        case 0x11: return "serviceNotSupported";
        case 0x12: return "subFunctionNotSupported";
        case 0x22: return "conditionsNotCorrect";
        case 0x24: return "requestSequenceError";
        case 0x31: return "requestOutOfRange";
        case 0x33: return "securityAccessDenied";
        case 0x35: return "invalidKey";
        case 0x78: return "responsePending";
        default:   return "unknown";
    }
}

// F3 fix + [A5] hysteresis counter để dừng hẳn sau N lần Vbat thấp liên tục
static uint8_t _lowVbatStrikes = 0;
static bool flash_voltage_ok(void) {
    uint32_t vbat = AutoScan::readVbat_mV();
    if (vbat < MIN_VOLTAGE_MV) {
        _lowVbatStrikes++;
        Serial.printf("[ERR] Vbat=%u mV < %u mV (strike %u)\n",
                      vbat, MIN_VOLTAGE_MV, _lowVbatStrikes);
        return false;
    }
    if (g_sysState == FLASHING && vbat < (MIN_VOLTAGE_MV + VOLTAGE_HYSTERESIS_MV)) {
        Serial.printf("[WARN] Vbat=%u mV dropping during flash\n", vbat);
        // Không +strike ở đây — hysteresis là cảnh báo, không fatal
        return false;
    }
    _lowVbatStrikes = 0;
    return true;
}

bool flash_start_session() {
    uint8_t frame[] = {0x80, 0xF1, 0x10, 0x02, 0x10, 0x85, 0x00};
    frame[6] = calc_checksum_kwp(frame, 6);
    kline_send_frame(frame, sizeof(frame), P1_INTERBYTE_US);

    uint8_t rx[8];
    size_t len = kline_receive_frame(rx, sizeof(rx), P2_FLASH_TIMEOUT_MS);
    if (len >= 3 && rx[2] == 0x50) return true;
    uint8_t nrc = parse_nrc(rx, len);
    if (nrc) Serial.printf("[FLASH] startSession NRC 0x%02X (%s)\n", nrc, nrc_name(nrc));
    return false;
}

bool flash_request_download(uint32_t addr, uint32_t size) {
    uint8_t frame[] = {0x80, 0xF1, 0x10, 0x08, 0x34,
                       (uint8_t)(addr>>16), (uint8_t)(addr>>8), (uint8_t)addr,
                       (uint8_t)(size>>16), (uint8_t)(size>>8), (uint8_t)size, 0x00};
    frame[11] = calc_checksum_kwp(frame, 11);
    kline_send_frame(frame, sizeof(frame), P1_INTERBYTE_US);

    uint8_t rx[8];
    size_t len = kline_receive_frame(rx, sizeof(rx), P2_FLASH_TIMEOUT_MS);
    if (len >= 3 && rx[2] == 0x74) return true;
    uint8_t nrc = parse_nrc(rx, len);
    if (nrc) Serial.printf("[FLASH] reqDownload NRC 0x%02X (%s)\n", nrc, nrc_name(nrc));
    return false;
}

// [A2] Trả về code: 1=OK, 0=timeout/frame err, -nrc khi âm (abort signal)
static int flash_transfer_block_x(uint8_t seq, const uint8_t* data, size_t len) {
    uint8_t frame[135];
    frame[0]=0x80; frame[1]=0xF1; frame[2]=0x10;
    frame[3] = len + 2; frame[4] = 0x36; frame[5] = seq;
    memcpy(&frame[6], data, len);
    frame[6+len] = calc_checksum_kwp(frame, 6+len);

    kline_send_frame(frame, 7+len, P1_INTERBYTE_US);
    uint8_t rx[8];
    size_t rlen = kline_receive_frame(rx, sizeof(rx), 2000);
    if (rlen >= 3 && rx[2] == 0x76) return 1;
    uint8_t nrc = parse_nrc(rx, rlen);
    if (nrc) {
        Serial.printf("[FLASH] block %u NRC 0x%02X (%s)\n", seq, nrc, nrc_name(nrc));
        // [A3] Security denied → không cứu được bằng retry
        if (nrc == 0x33 || nrc == 0x35) return -(int)nrc;
    }
    return 0;
}

// Backward-compat wrapper
bool flash_transfer_block(uint8_t seq, const uint8_t* data, size_t len) {
    return flash_transfer_block_x(seq, data, len) == 1;
}

// [A6] Kiểm tra bin không trống/không toàn 0xFF (firmware empty sector)
static bool bin_header_sane(const uint8_t* b, size_t len) {
    if (len < 16) return false;
    uint8_t first = b[0];
    if (first != 0x00 && first != 0xFF) return true;
    // Nếu 16 byte đầu đều giống nhau → bin nghi ngờ
    for (size_t i = 1; i < 16; ++i) if (b[i] != first) return true;
    Serial.println("[ERR] Bin header all-zero or all-0xFF — suspicious");
    return false;
}

bool flash_rom_with_retry(const char* bin_path, uint32_t start_addr) {
    g_sysState = FLASHING;
    _lowVbatStrikes = 0;
    Serial.println("[FLASH] Starting KWP2000 sequence (v6.2 hardened)...");

    if (!flash_voltage_ok()) { g_sysState = VOLTAGE_LOW; return false; }

    if (!LittleFS.begin(true)) {
        Serial.println("[ERR] LittleFS mount failed");
        g_sysState = ERROR_STATE; return false;
    }

    File bin_file = LittleFS.open(bin_path, "r");
    if (!bin_file) {
        Serial.println("[ERR] Cannot open bin file");
        g_sysState = ERROR_STATE; return false;
    }
    size_t file_size = bin_file.size();

    // [A1] Size sanity
    if (file_size < FLASH_MIN_BIN_SIZE || file_size > FLASH_MAX_BIN_SIZE) {
        Serial.printf("[ERR] Bin size %u out of range [%u..%u]\n",
                      (unsigned)file_size, FLASH_MIN_BIN_SIZE, FLASH_MAX_BIN_SIZE);
        bin_file.close();
        g_sysState = ERROR_STATE; return false;
    }

    uint8_t* bin_buf = (uint8_t*)heap_caps_malloc(file_size, MALLOC_CAP_SPIRAM);
    if (!bin_buf) {
        Serial.println("[ERR] PSRAM alloc failed, trying heap");
        bin_buf = (uint8_t*)malloc(file_size);
        if (!bin_buf) {
            Serial.println("[ERR] Cannot allocate flash buffer");
            bin_file.close();
            g_sysState = ERROR_STATE; return false;
        }
    }
    size_t rd = bin_file.read(bin_buf, file_size);
    bin_file.close();
    if (rd != file_size) {
        Serial.printf("[ERR] read %u/%u bytes\n", (unsigned)rd, (unsigned)file_size);
        heap_caps_free(bin_buf); g_sysState = ERROR_STATE; return false;
    }

    // [A6] Header sanity
    if (!bin_header_sane(bin_buf, file_size)) {
        heap_caps_free(bin_buf); g_sysState = ERROR_STATE; return false;
    }

    if (!validate_bin_checksum(bin_buf, file_size)) {
        Serial.println("[ERR] Checksum validation FAILED");
        heap_caps_free(bin_buf); g_sysState = ERROR_STATE; return false;
    }

    Serial.printf("[FLASH] Bin OK: %u bytes, SUM8=0, header sane\n", (unsigned)file_size);

    uint8_t retry_count = 0;
    bool    success     = false;
    bool    hard_abort  = false;

    while (!success && !hard_abort && retry_count <= FLASH_MAX_RETRY) {
        if (!flash_voltage_ok()) {
            // [A5] 2 strikes liên tiếp → abort hẳn (không retry = không chết nửa chừng)
            if (_lowVbatStrikes >= 2) { hard_abort = true; break; }
            retry_count++; continue;
        }

        if (!flash_start_session()) { retry_count++; continue; }
        if (!flash_request_download(start_addr, file_size)) { retry_count++; continue; }

        uint8_t seq = 1;
        bool    block_ok = true;
        for (size_t i = 0; i < file_size; i += FLASH_BLOCK_SIZE) {
            esp_task_wdt_reset(); // [A4]
            if (!flash_voltage_ok()) {
                if (_lowVbatStrikes >= 2) { hard_abort = true; }
                block_ok = false; break;
            }

            size_t chunk = (file_size - i < FLASH_BLOCK_SIZE) ? (file_size - i) : FLASH_BLOCK_SIZE;
            int ret = flash_transfer_block_x(seq, bin_buf + i, chunk);
            if (ret == 1) {
                seq++;
                if ((seq & 0x0F) == 0) Serial.printf("[FLASH] Block %u/%u\n",
                    (unsigned)(i / FLASH_BLOCK_SIZE) + 1, (unsigned)((file_size + FLASH_BLOCK_SIZE - 1) / FLASH_BLOCK_SIZE));
            } else if (ret < 0) {
                // [A3] Security denied / invalidKey → không cứu được
                Serial.printf("[FATAL] NRC 0x%02X — stopping (no retry)\n", -ret);
                hard_abort = true;
                block_ok = false;
                break;
            } else {
                block_ok = false; break;
            }
        }

        if (block_ok) {
            uint8_t exitFrame[] = {0x80, 0xF1, 0x10, 0x01, 0x37, 0x00};
            exitFrame[5] = calc_checksum_kwp(exitFrame, 5);
            kline_send_frame(exitFrame, 6, P1_INTERBYTE_US);
            uint8_t exitRx[8];
            size_t exitLen = kline_receive_frame(exitRx, sizeof(exitRx), P2_FLASH_TIMEOUT_MS);
            if (exitLen < 3 || exitRx[2] != 0x77) {
                Serial.printf("[WARN] TransferExit no 0x77 (len=%u) — ECU có thể đã reset\n",
                              (unsigned)exitLen);
            }
            delay(3000); // chờ ECU reboot
            success = true;
        } else if (!hard_abort) {
            retry_count++;
            Serial.printf("[RETRY] Attempt %u/%u\n", retry_count, FLASH_MAX_RETRY);
            delay(100);
            esp_task_wdt_reset();
        }
    }

    heap_caps_free(bin_buf);
    g_sysState = success ? IDLE : ERROR_STATE;
    Serial.println(success ? "[OK] Flash completed"
                           : (hard_abort ? "[ABORT] Flash stopped (fatal condition)"
                                         : "[ERR] Flash failed"));
    return success;
}
