#include "config.h"

// ✅ SUM8 TWO'S COMPLEMENT — CHUẨN HONDA KEIHIN
uint8_t calc_checksum_sum8(const uint8_t* data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) sum += data[i];
    return (0x100 - (sum & 0xFF)) & 0xFF;
}

// Yêu cầu: checksum đã được bake sẵn vào bin (tổng toàn bộ byte ≡ 0 mod 256).
// Nếu bin chưa có checksum, gọi patch_checksum() trước để bake vào trước khi validate.
bool validate_bin_checksum(const uint8_t* bin, size_t len) {
    uint32_t total = 0;
    for (size_t i = 0; i < len; i++) total += bin[i];
    return (total & 0xFF) == 0x00;
}

// ✅ PATCH CHECKSUM TRƯỚC KHI FLASH
bool patch_checksum(uint8_t* bin, size_t len, size_t offset) {
    if (offset >= len) return false;
    uint8_t old = bin[offset];
    bin[offset] = 0; // Tạm thời set 0 để tính tổng chính xác
    bin[offset] = calc_checksum_sum8(bin, len);
    Serial.printf("[CS] Patched 0x%04X: 0x%02X→0x%02X\n", offset, old, bin[offset]);
    return true;
}