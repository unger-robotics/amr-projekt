#pragma once
#include <cstdint>
#include <vector>

// Zustandsmodell des TWAI-Treibers (ESP-IDF 4.4): Senden nur in RUNNING, Wiederanlauf nur aus
// BUS_OFF, Start nur aus STOPPED. Wiederanlauf und Start leeren die Warteschlangen.
using esp_err_t = int;
constexpr esp_err_t ESP_OK = 0, ESP_ERR_INVALID_STATE = 0x103;
enum gpio_num_t : int {};
enum twai_state_t {
    TWAI_STATE_STOPPED,
    TWAI_STATE_RUNNING,
    TWAI_STATE_BUS_OFF,
    TWAI_STATE_RECOVERING
};
constexpr int TWAI_MODE_NORMAL = 0;
struct twai_general_config_t {
    int tx_queue_len, rx_queue_len, intr_flags;
};
struct twai_timing_config_t {};
struct twai_filter_config_t {};
struct twai_status_info_t {
    twai_state_t state;
};
struct twai_message_t {
    uint32_t identifier;
    uint8_t data_length_code, extd, rtr, data[8];
};
#define TWAI_GENERAL_CONFIG_DEFAULT(tx, rx, mode)                                                  \
    twai_general_config_t{(int)(tx) * 0 + (mode), (int)(rx) * 0, 0}
#define TWAI_TIMING_CONFIG_1MBITS()                                                                \
    twai_timing_config_t {                                                                         \
    }
#define TWAI_FILTER_CONFIG_ACCEPT_ALL()                                                            \
    twai_filter_config_t {                                                                         \
    }
#define pdMS_TO_TICKS(ms) (ms)

struct MockTwai {
    bool installed = false;
    twai_state_t state = TWAI_STATE_STOPPED;
    std::vector<twai_message_t> queue; // eingereiht, noch nicht auf dem Bus
    int recoveries = 0, starts = 0;
};
inline MockTwai Twai;

inline esp_err_t twai_driver_install(const twai_general_config_t *, const twai_timing_config_t *,
                                     const twai_filter_config_t *) {
    Twai = MockTwai{};
    Twai.installed = true;
    return ESP_OK;
}
inline esp_err_t twai_driver_uninstall() {
    Twai.installed = false;
    return ESP_OK;
}
inline esp_err_t twai_start() {
    if (!Twai.installed || Twai.state != TWAI_STATE_STOPPED)
        return ESP_ERR_INVALID_STATE;
    Twai.queue.clear();
    Twai.state = TWAI_STATE_RUNNING;
    ++Twai.starts;
    return ESP_OK;
}
inline esp_err_t twai_stop() {
    Twai.state = TWAI_STATE_STOPPED;
    return ESP_OK;
}
inline esp_err_t twai_initiate_recovery() {
    if (!Twai.installed || Twai.state != TWAI_STATE_BUS_OFF)
        return ESP_ERR_INVALID_STATE;
    Twai.queue.clear();
    Twai.state = TWAI_STATE_RECOVERING;
    ++Twai.recoveries;
    return ESP_OK;
}
inline esp_err_t twai_get_status_info(twai_status_info_t *info) {
    if (!Twai.installed)
        return ESP_ERR_INVALID_STATE;
    info->state = Twai.state;
    return ESP_OK;
}
inline esp_err_t twai_transmit(const twai_message_t *msg, int) {
    if (!Twai.installed || Twai.state != TWAI_STATE_RUNNING)
        return ESP_ERR_INVALID_STATE;
    Twai.queue.push_back(*msg);
    return ESP_OK;
}
inline esp_err_t twai_receive(twai_message_t *, int) {
    return ESP_ERR_INVALID_STATE;
}
