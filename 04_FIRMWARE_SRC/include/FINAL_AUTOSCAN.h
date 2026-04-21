// FINAL_AUTOSCAN.h -- Nova S3 Pro v6.1 (ASCII-clean)
#pragma once
#include <Arduino.h>
#include <HardwareSerial.h>
#include <driver/twai.h>
#include <driver/uart.h>           // [Q1] uart_set_mode()
#include <freertos/semphr.h>
#include <esp_timer.h>

// --------- Hardware pinout (Nova S3 v2.4) ---------------------------------------------------------------------------
#ifndef KLINE_TX_PIN
  #define KLINE_TX_PIN      17
#endif
#ifndef KLINE_RX_PIN
  #define KLINE_RX_PIN      16
#endif
#define KLINE_EN_PIN        13
#define KLINE_UART_PORT     1
#define KLINE_BAUD          10400

#define CAN_TX_PIN          12
#define CAN_RX_PIN          11
#define VBAT_ADC_PIN         10     // ADC1_CH9 = GPIO10

// --------- ISO 14230 / KWP2000 timing ------------------------------------------------------------------------------------------
#define T_FAST_INIT_LOW_US  25000U  // TiniL - 25 ms (??s busy-wait)
#define T_FAST_INIT_HIGH_US 25000U  // TiniH - 25 ms (??s busy-wait)
#define T_REATTACH_MS       50
#define T_W4_MS             25
#define T_P1_INTERBYTE_US   300
#define T_P2_RESPONSE_MS    150
#define T_P3_MIN_MS         55
#define T_5BAUD_BIT_MS      200
#define T_IDLE_TIMEOUT_MS   5000

// --------- KWP2000 node addresses ------------------------------------------------------------------------------------------------------
#define ADDR_TESTER         0xF1
#define ADDR_ECU_DEFAULT    0x10
#define ADDR_ECU_SUZUKI     0x11
#define ADDR_FUNCTIONAL     0x33   // [P4] ISO 14230-2 functional broadcast addr

// --------- Service IDs (ISO 14230-3) ---------------------------------------------------------------------------------------------
#define SID_START_COMM      0x81
#define SID_STOP_COMM       0x82
#define SID_READ_LOCAL      0x21
#define SID_READ_ECU_ID     0x1A
#define SID_TESTER_PRESENT  0x3E
#define SID_NEG_RESP        0x7F
// [N4] Named SID constants (no more magic numbers)
#define SID_READ_DTC        0x12   // ISO 14230-3 ??7.3.2
#define SID_CLEAR_DTC       0x14   // ISO 14230-3 ??7.3.4
#define SID_READ_DATA_BY_ID 0x22   // UDS / modern ECU
#define SID_READ_MEM_BY_ADDR 0x23  // Read memory by address
#define SID_SECURITY_ACCESS 0x27   // Security access seed/key
// [X1] Vendor-specific read data SID (Yamaha YDT + Suzuki SDT both use 0x01)
#define SID_READ_DATA_VENDOR 0x01  // Yamaha YDT / Suzuki SDT proprietary read service
// --------- Scan config ---------------------------------------------------------------------------------------------------------------------------------------
#define SCAN_TOTAL_TIMEOUT_MS  8000U  // [N8] 8s hard limit for full scan
#define ECU_ADDR_SCAN_MAX      0x17   // [F1] scan addr 0x10-0x17

// --- Safety thresholds ---
// MIN_VBAT_MV is now defined in config.h as alias of MIN_VOLTAGE_MV (single source of truth).
// [R5] VBAT_HYSTERESIS_MV removed - unused (no hysteresis state machine implemented)

// --------- CAN / Harley ------------------------------------------------------------------------------------------------------------------------------------
#define CAN_HARLEY_REQ_ID   0x7DF
#define CAN_HARLEY_RESP_ID  0x7E8
#define CAN_TIMEOUT_MS      200

// --------- Confidence scoring ------------------------------------------------------------------------------------------------------------------
#define CONF_FAST_INIT_OK   20
#define CONF_5BAUD_SYNC     15
#define CONF_KB_VALID        5
#define CONF_ECUID_READ     20
#define CONF_SIG_MATCH      30
#define CONF_LIVE_DATA       5
#define CONF_CAN_RESP       40

// --------- [Q3] DiagResult - internal codes + ISO 14230-3 NRC codes -
// NRC values mirror the raw byte from [FMT][7F][SID][NRC] frame,
// so they can be logged or forwarded verbatim to the application.
enum class DiagResult : uint8_t {
    // Internal status codes (0x00-0x0F reserved)
    OK                       = 0x00,
    ERR_TIMEOUT              = 0x01,
    ERR_CHECKSUM             = 0x02,
    ERR_FRAME                = 0x03,
    ERR_LOW_VBAT             = 0x04,
    ERR_BUS                  = 0x05,
    ERR_NOT_INIT             = 0x06,

    // ISO 14230-3 / ISO 14229 Negative Response Codes
    NRC_GENERAL_REJECT       = 0x10,  // generalReject
    NRC_SERVICE_NOT_SUP      = 0x11,  // serviceNotSupported
    NRC_SUBFUNC_NOT_SUP      = 0x12,  // subFunctionNotSupported
    NRC_MSG_LEN_INVALID      = 0x13,  // incorrectMessageLength
    NRC_CONDITIONS_NOT_CORRECT = 0x22,// conditionsNotCorrect
    NRC_REQUEST_SEQ_ERROR    = 0x24,  // requestSequenceError
    NRC_REQUEST_OUT_OF_RANGE = 0x31,  // requestOutOfRange
    NRC_ACCESS_DENIED        = 0x33,  // securityAccessDenied
    NRC_INVALID_KEY          = 0x35,  // invalidKey
    NRC_RESPONSE_PENDING     = 0x78,  // requestCorrectlyReceived-ResponsePending
    NRC_SERVICE_NOT_IN_SESSION = 0x7F,// serviceNotSupportedInActiveSession
};

// --------- ECU Brand enum ------------------------------------------------------------------------------------------------------------------------------
enum class EcuBrand : uint8_t {
    UNKNOWN        = 0,
    HONDA_KEIHIN   = 1,
    HONDA_RH850    = 2,
    YAMAHA_YDT     = 3,
    SUZUKI_SDT     = 4,
    HARLEY_CAN     = 5,
    GENERIC_KWP    = 6
};

// --------- Init method used ------------------------------------------------------------------------------------------------------------------------
enum class InitMethod : uint8_t {
    NONE        = 0,
    FAST_INIT   = 1,
    BAUD5       = 2,
    CAN         = 3
};

// --------- ECU Profile ---------------------------------------------------------------------------------------------------------------------------------------
struct EcuProfile {
    uint8_t  signature[4];
    char     name[28];
    EcuBrand brand;
    uint16_t mapBaseAddr;
    uint16_t mapSizeKB;
    float    rpmScale;
    float    tpsScale;
    float    maxHP;
    float    redlineRPM;
};

// --------- [F4] Protocol hint from KB1/KB2 decode ------------------------------------------------------
struct ProtocolHint {
    char     name[24]   = "UNKNOWN";
    uint8_t  kb1        = 0;
    uint8_t  kb2        = 0;
    bool     halfDuplex = false;
    bool     csPresent  = true;
};

// --------- [F3] Freeze Frame snapshot ------------------------------------------------------------------------------------------
struct FreezeFrame {
    bool    valid       = false;
    float   rpm         = 0.0f;
    float   tps_pct     = 0.0f;
    float   coolant_c   = 0.0f;
    uint8_t dtcCode[3]  = {0};   // DTC that triggered the freeze
};

// --------- Scan Result ---------------------------------------------------------------------------------------------------------------------------------------
struct ScanResult {
    // ------ Identity ---------------------------------------------------------------------------------------------------------------------------------------
    EcuBrand    brand           = EcuBrand::UNKNOWN;
    InitMethod  initMethod      = InitMethod::NONE;
    DiagResult  lastError       = DiagResult::OK;
    char        profileName[28] = "UNKNOWN";
    uint8_t     rawSig[4]       = {0};
    uint8_t     activeEcuAddr   = 0x10;   // [N1] actual ECU address used
    uint8_t     kb1             = 0;
    uint8_t     kb2             = 0;
    uint8_t     confidence      = 0;
    bool        sessionOpen     = false;

    // ------ Caches ---------------------------------------------------------------------------------------------------------------------------------------------
    const EcuProfile* profile   = nullptr;  // [A7]

    // ------ CAN ------------------------------------------------------------------------------------------------------------------------------------------------------
    uint32_t    canBitrate_kbps = 0;        // [N2] 0=K-Line, 250/500=CAN

    // ------ Live data ------------------------------------------------------------------------------------------------------------------------------------
    float       rpm             = 0.0f;
    float       tps_pct         = 0.0f;
    float       coolant_c       = 0.0f;
    float       vbat_hw_mv      = 0.0f;     // [N7] hardware ADC millivolts
    float       vbat_ecu_raw    = 0.0f;     // [N7] ECU reported raw value

    // ------ DTC ------------------------------------------------------------------------------------------------------------------------------------------------------
    uint8_t     dtcCount        = 0;
    uint8_t     dtcCodes[10][3] = {};   // [Q2] zero-init - prevents garbage reads when dtcCount=0
    FreezeFrame freezeFrame;                // [F3]

    // ------ Quality & diagnostics ---------------------------------------------------------------------------------------------------
    uint8_t     busQuality      = 100;      // [F2] 0-100, reduced by retries/errors
    uint8_t     nrcRetryCount   = 0;        // [F2] how many NRC-0x78 retries occurred
    ProtocolHint protoHint;                 // [F4]
    uint32_t    scanDurationMs  = 0;
};

// --------- [F2] Bus quality helper macros ------------------------------------------------------------------------------
#define BUS_QUALITY_PENALTY_RETRY   5   // -5 per NRC retry
#define BUS_QUALITY_PENALTY_CS_ERR 10   // -10 per checksum error
// [R5] BUS_QUALITY_PENALTY_TIMEOUT removed - unused (no phase-timeout counter in run())

// --------- K-Line mutex (Core-1 task isolation) ------------------------------------------------------------
extern SemaphoreHandle_t xKLineMutex;

// --------- [F6] Ki-u callback cho monitoring li??n t-c ------------------------------------------
// -------c g-i t- Core 1 sau m-i l-n -----c live data th??nh c??ng.
// KH??NG -------c g-i Serial / delay d??i trong callback n??y.
// /* ch?? th??ch: b- d??ng n??y khi app - c?? handler ri??ng */
typedef void (*MonitorCallback)(const ScanResult& r);

// --------- AutoScan namespace ---------------------------------------------------------------------------------------------------------------------
namespace AutoScan {
    // ------ V??ng -----i session ---------------------------------------------------------------------------------------------------------------
    void              begin(bool enableCAN = true);
    ScanResult        run();
    const ScanResult& lastResult();
    void              keepAlive();
    void              stopSession();

    // ------ Ti-n ??ch ---------------------------------------------------------------------------------------------------------------------------------------
    uint32_t          readVbat_mV();
    void              printResult(const ScanResult& r);
    ProtocolHint      decodeKeyBytes(uint8_t kb1, uint8_t kb2); // [F4]
    uint8_t           lastBusQuality();                          // [F2]
    uint8_t           scanEcuAddress();                          // [F1]

    // ------ [F5] X??a DTC ---------------------------------------------------------------------------------------------------------------------------
    // G-i SID_CLEAR_DTC (0x14) -----n ECU ??ang k-t n-i.
    // Tr- v- OK n-u ECU x??c nh-n, NRC t-ng -ng n-u t- ch-i.
    // G-i sau run() ho-c khi session ??ang m- (_sessionOpen == true).
    // /* ch?? th??ch: c-n session m- - g-i run() tr-----c n-u ch??a c?? */
    DiagResult        clearDTC();

    // ------ [F6] Monitoring li??n t-c (FreeRTOS Core 1) ---------------------------------
    // startMonitor: b-t -----u task -----c live data m-i intervalMs.
    //   intervalMs t-i thi-u 200ms (gi-i h-n b-i timing KWP2000).
    //   cb: callback nh-n ScanResult sau m-i l-n -----c, c?? th- NULL.
    // stopMonitor : d-ng task, ch- t-i ??a intervalMs + 100ms.
    // isMonitoring: true n-u task ??ang ch-y.
    // /* ch?? th??ch: b- 3 h??m n??y n-u d??ng polling thay v?? callback */
    void              startMonitor(uint32_t intervalMs, MonitorCallback cb);
    void              stopMonitor();
    bool              isMonitoring();
} // namespace AutoScan
