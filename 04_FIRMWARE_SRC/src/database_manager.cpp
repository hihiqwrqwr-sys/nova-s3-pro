#include "config.h"
#include <ArduinoJson.h>

// ✅ Custom Allocator cho PSRAM — ĐẦY ĐỦ 3 HÀM
struct SpiramAllocator {
    void* allocate(size_t size) {
        return heap_caps_malloc(size, MALLOC_CAP_SPIRAM);
    }
    void deallocate(void* ptr) {
        if (ptr) heap_caps_free(ptr);
    }
    void* reallocate(void* ptr, size_t new_size) {
        void* new_ptr = heap_caps_malloc(new_size, MALLOC_CAP_SPIRAM);
        if (ptr && new_ptr) memcpy(new_ptr, ptr, new_size);
        if (ptr) heap_caps_free(ptr);
        return new_ptr;
    }
};
using SpiRamJsonDocument = BasicJsonDocument<SpiramAllocator>;

// ✅ Biến toàn cục + Mutex
SemaphoreHandle_t g_db_mutex = nullptr;
void* g_ecu_db_ptr = nullptr;  // Pointer tới SpiRamJsonDocument

// ✅ ENUM TRẢ VỀ LỖI RÕ RÀNG
enum DbAccessResult { DB_OK, DB_NOT_LOADED, DB_TIMEOUT, DB_INVALID };

// ✅ HÀM TRUY CẬP AN TOÀN VỚI MUTEX + TIMEOUT
DbAccessResult safe_access_db(std::function<void(SpiRamJsonDocument&)> access_func, uint32_t timeout_ms) {
    if (g_db_mutex == nullptr) return DB_NOT_LOADED;
    if (g_ecu_db_ptr == nullptr) return DB_NOT_LOADED;
    
    if (xSemaphoreTake(g_db_mutex, pdMS_TO_TICKS(timeout_ms)) != pdTRUE) {
        return DB_TIMEOUT;
    }
    
    access_func(*static_cast<SpiRamJsonDocument*>(g_ecu_db_ptr));
    xSemaphoreGive(g_db_mutex);
    return DB_OK;
}

// ✅ LOAD DATABASE VỚI FALLBACK
bool load_database_safe(const char* path) {
    if (g_db_mutex == nullptr) {
        g_db_mutex = xSemaphoreCreateMutex();
        if (g_db_mutex == nullptr) {
            Serial.println("[ERR] Failed to create DB mutex!");
            return false;
        }
    }
    
    // ✅ Xóa database cũ nếu có
    if (g_ecu_db_ptr != nullptr) {
        delete static_cast<SpiRamJsonDocument*>(g_ecu_db_ptr);
        g_ecu_db_ptr = nullptr;
    }
    
    if (!LittleFS.begin(true)) {
        Serial.println("[ERR] LittleFS mount failed");
        return false;
    }
    
    File file = LittleFS.open(path, "r");
    if (!file) {
        Serial.printf("[ERR] Cannot open %s\n", path);
        return false;
    }
    
    // ✅ Thử cấp phát PSRAM trước
    // [BUG#7 FIX 2026-04-18] Bỏ fallback StaticJsonDocument<4096> — DB thực tế ~917KB
    // nên fallback 4KB chắc chắn fail deserializeJson với NoMemory. Thay vì giả vờ
    // fallback, fail-fast để caller biết rõ PSRAM hỏng → chạy limited mode (no DTC names).
    auto* doc = new (std::nothrow) SpiRamJsonDocument(1024 * 1024);
    if (doc == nullptr || doc->capacity() == 0) {
        Serial.println("[ERR] PSRAM alloc failed! DB không load được — limited mode (no DTC names)");
        Serial.printf("[DIAG] Free PSRAM = %u B (cần ≥1MB)\n", ESP.getFreePsram());
        if (doc) delete doc;
        file.close();
        return false;
    }
    
    // ✅ Parse JSON vào PSRAM
    DeserializationError err = deserializeJson(*doc, file);
    file.close();
    
    if (err) {
        Serial.printf("[ERR] JSON parse: %s\n", err.c_str());
        delete doc;
        return false;
    }
    
    g_ecu_db_ptr = doc;
    Serial.printf("✅ Loaded %u bytes JSON into PSRAM\n", doc->memoryUsage());
    return true;
}

// ✅ GIẢI PHÓNG DATABASE
void free_database(void) {
    if (g_db_mutex && g_ecu_db_ptr) {
        xSemaphoreTake(g_db_mutex, portMAX_DELAY);
        // [BUG#7 FIX] Không còn fallback static — chỉ cần delete heap PSRAM
        delete static_cast<SpiRamJsonDocument*>(g_ecu_db_ptr);
        g_ecu_db_ptr = nullptr;
        xSemaphoreGive(g_db_mutex);
    }
}

// ✅ CHUYỂN 3 BYTE DTC (KWP2000) → CHUỖI CHUẨN SAE J2012 ("P0100")
// Byte[0..1] = 16-bit code: bit15-14=system(P/C/B/U), bit13-12=generic/mfr, bit11-0=number
// Byte[2] = status byte — không dùng để lookup
void dtc_bytes_to_str(const uint8_t bytes[3], char out[8]) {
    static const char SYS[] = "PCBU";
    uint16_t code = ((uint16_t)bytes[0] << 8) | bytes[1];
    char prefix = SYS[(code >> 14) & 0x03];
    snprintf(out, 8, "%c%d%03X", prefix, (code >> 12) & 0x01, code & 0x0FFF);
}

// ✅ LOOKUP MÃ DTC TRONG DATABASE
// Trả về true nếu tìm thấy, false nếu DB chưa load hoặc không có mã.
// desc_out: buffer nhận mô tả tiếng Việt (có thể NULL nếu không cần)
// severity_out: 0=Thấp, 1=Trung Bình, 2=Cao (có thể NULL nếu không cần)
bool lookup_dtc(const char* code, char* desc_out, size_t desc_max, uint8_t* severity_out) {
    bool found = false;
    DbAccessResult res = safe_access_db([&](SpiRamJsonDocument& doc) {
        JsonVariantConst entry = doc["dtc"][code];
        if (entry.isNull()) return;
        if (desc_out) {
            const char* d = entry["d"];
            if (d) { strncpy(desc_out, d, desc_max - 1); desc_out[desc_max - 1] = '\0'; }
        }
        if (severity_out) *severity_out = entry["s"] | 0;
        found = true;
    }, 500);
    return (res == DB_OK) && found;
}