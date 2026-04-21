#include "config.h"

static bool can_initialized = false;

bool can_init(void) {
    twai_general_config_t g_config = TWAI_GENERAL_CONFIG_DEFAULT(
        (gpio_num_t)PIN_CAN_TX, 
        (gpio_num_t)PIN_CAN_RX, 
        TWAI_MODE_NORMAL);
    
    twai_timing_config_t t_config = TWAI_TIMING_CONFIG_500KBITS();
    twai_filter_config_t f_config = TWAI_FILTER_CONFIG_ACCEPT_ALL();
    
    if (twai_driver_install(&g_config, &t_config, &f_config) != ESP_OK) {
        Serial.println("[ERR] CAN install failed");
        return false;
    }
    if (twai_start() != ESP_OK) {
        Serial.println("[ERR] CAN start failed");
        twai_driver_uninstall();
        return false;
    }
    // Bật alert BUS_OFF + ERR_PASS để can_handle_errors_safe() thực sự nhận được sự kiện.
    // Nếu không gọi dòng này, twai_read_alerts() luôn trả alerts=0 → recovery không bao giờ chạy.
    twai_reconfigure_alerts(
        TWAI_ALERT_BUS_OFF | TWAI_ALERT_ERR_PASS | TWAI_ALERT_RX_QUEUE_FULL, NULL);
    can_initialized = true;
    Serial.println("[OK] CAN bus @ 500kbps");
    return true;
}

// ✅ XỬ LÝ ALERT CAN VỚI TIMEOUT + NON-BLOCKING
bool can_handle_errors_safe(uint32_t timeout_ms) {
    if (!can_initialized) return false;
    
    uint32_t alerts;
    esp_err_t ret = twai_read_alerts(&alerts, pdMS_TO_TICKS(timeout_ms));
    if (ret != ESP_OK) return false;
    
    if (alerts & TWAI_ALERT_BUS_OFF) {
        Serial.println("⚠️ CAN Bus-off! Recovering...");
        if (twai_initiate_recovery() != ESP_OK) {
            Serial.println("[ERR] Recovery initiate failed!");
            return false;
        }
        // ✅ Đợi recovery với timeout, KHÔNG blocking vô hạn
        uint32_t start = millis();
        twai_status_info_t status;
        while ((millis() - start) < 5000) { // 5s timeout
            if (twai_get_status_info(&status) != ESP_OK) break;
            if (status.state == TWAI_STATE_RUNNING) {
                Serial.println("✅ CAN recovered!");
                return true;
            }
            if (status.state == TWAI_STATE_BUS_OFF) {
                Serial.println("[ERR] Recovery failed - bus still off");
                return false;
            }
            vTaskDelay(pdMS_TO_TICKS(10)); // Cho phép task khác chạy
        }
        Serial.println("[ERR] CAN recovery timeout!");
        return false;
    }
    return (alerts == 0);
}

