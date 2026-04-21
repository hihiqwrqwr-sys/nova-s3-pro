#pragma once
#include <Arduino.h>
#include <esp_heap_caps.h>
#include <driver/twai.h>
#include <freertos/semphr.h>
#include <LittleFS.h>

// === FIRMWARE VERSION ===
// Webapp đọc qua lệnh 'version' để so sánh với /firmware/latest trên Firebase.
// Khi bump phiên bản: đổi ở đây + upload .bin mới lên Firebase Storage + update /firmware/latest.
#ifndef FW_VERSION
#define FW_VERSION "6.3.0"
#endif

// === PINOUT NOVA S3 V2.4 ===
#define PIN_KLINE_TX        17
#define PIN_KLINE_RX        16
#define PIN_KLINE_EN        13      // Nếu L9637D có EN, else bỏ qua
#define PIN_CAN_TX          12
#define PIN_CAN_RX          11
#define PIN_VBAT_ADC        10      // ADC1_CH9 = GPIO10 (tránh xung đột LED)

// === LED HEARTBEAT ===
// Theo BOM V2.4: LED trên board Nova S3 đấu vào GPIO2 (và GPIO38 dự phòng).
// KHÔNG dùng GPIO48 — đó là LED RGB của DevKitC, không có trên board tùy chỉnh này.
#undef  LED_BUILTIN
#define LED_BUILTIN 2       // GPIO2 = LED Status (qua trở 220Ω — xem BOM_List.md)
#define LED_BUILTIN_2 38    // GPIO38 = LED Status thứ 2 (tùy chọn)

// === K-LINE TIMING (ISO 14230) ===
#define KLINE_BAUD          10400
#define P1_INTERBYTE_US     300     // Microseconds, KHÔNG phải ms!
#define P2_MIN_MS           25
#define P2_MAX_MS           50
#define P3_MIN_MS           55

// === FLASH & AN TOÀN ===
#define FLASH_BLOCK_SIZE    128
#define FLASH_TIMEOUT_MS    15000
#define STRICT_VERIFICATION 1       // 1: Chặn flash nếu verified=false
#define MIN_VOLTAGE_MV      11500   // 11.5V — dưới mức này KHÔNG flash
#define MIN_VBAT_MV         MIN_VOLTAGE_MV   // Alias dùng trong FINAL_AUTOSCAN — single source of truth
#define VOLTAGE_HYSTERESIS_MV 100   // Tránh dao động quanh ngưỡng

// Flash KWP2000 response timeout — ECU cần >= 200ms khi chuyển mode, P2_MAX_MS (50ms) quá ngắn
#define P2_FLASH_TIMEOUT_MS 2000

// === TRẠNG THÁI HỆ THỐNG ===
enum DeviceState { 
    IDLE, 
    KLINE_INIT, 
    SECURITY_OK, 
    FLASHING, 
    BUS_ERROR, 
    VOLTAGE_LOW,
    ERROR_STATE 
};
extern volatile DeviceState g_sysState;

// === DATABASE ===
extern SemaphoreHandle_t g_db_mutex;
extern void* g_ecu_db_ptr;  // Pointer tới JsonDocument trong PSRAM

// === PROTOTYPE HÀM TOÀN CỤC ===
// kline_driver.cpp
void kline_begin(void);
bool kline_5baud_init(uint8_t init_byte);
bool kline_send_frame(const uint8_t* tx, size_t len, uint32_t p1_us);
size_t kline_receive_frame(uint8_t* rx_buf, size_t max_len, uint32_t p2_timeout_ms);
uint8_t calc_checksum_kwp(const uint8_t* data, size_t len);
// can_driver.cpp
bool can_init(void);
bool can_handle_errors_safe(uint32_t timeout_ms);
// power_service.cpp — REMOVED (F3 fix): chức năng ADC + voltage check đã chuyển
// sang FINAL_AUTOSCAN (AutoScan::readVbat_mV) để tránh conflict ADC global state.
// flash_manager.cpp dùng flash_voltage_ok() nội bộ.
// database_manager.cpp
bool load_database_safe(const char* path);
void free_database(void);
void dtc_bytes_to_str(const uint8_t bytes[3], char out[8]);
bool lookup_dtc(const char* code, char* desc_out, size_t desc_max, uint8_t* severity_out);
// checksum_utils.cpp
bool validate_bin_checksum(const uint8_t* bin, size_t len);
// flash_manager.cpp
bool flash_rom_with_retry(const char* bin_path, uint32_t start_addr);