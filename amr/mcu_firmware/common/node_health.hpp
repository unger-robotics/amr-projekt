/**
 * @file node_health.hpp
 * @brief Gemeinsam fuer Drive- und Sensor-Node: CAN nach bus-off wieder starten,
 *        Kern 0 beim Warten auf den micro-ROS-Agenten freigeben, nach gescheitertem
 *        Verbindungsaufbau neu starten, Grund des Neustarts melden.
 *
 * Anlass: Dauerlauf 24.12.2026 (planung/testanleitung_pr1_100hz.md, Schritt 3).
 */
#pragma once

#include <Arduino.h>
#include <cstdint>
#include <driver/twai.h>
#include <esp_system.h>

namespace amr::health {

inline constexpr uint32_t bus_retry_ms = 100;    // Abstand der Wiederanlaufversuche
inline constexpr uint32_t blocked_call_ms = 100; // ab hier gilt ein Aufruf als blockierend
inline constexpr uint32_t idle_pause_ms = 2;     // mindestens ein voller Tick fuer IDLE0
inline constexpr int error_blinks = 10;          // schnelles Blinken vor dem Neustart, 4 s
inline constexpr uint32_t error_blink_ms = 200;

/**
 * Nach 32 gescheiterten Sendungen schaltet sich der TWAI-Controller ab (bus-off) und bleibt
 * ohne Zutun aus. Ausloeser kann der Reset des anderen Knotens sein: GPIO43 ist CAN-TX und
 * zugleich U0TXD, dort gibt das Boot-ROM seine Startmeldung aus.
 */
class BusRecovery {
    uint32_t last_ = 0;
    bool tried_ = false;

  public:
    /** Je Taskzyklus aufrufen, blockiert nicht. true: Der Controller laeuft gerade wieder an,
     *  alles bis dahin Eingereihte ist verworfen. */
    bool poll(uint32_t now) {
        twai_status_info_t status;
        if (twai_get_status_info(&status) != ESP_OK)
            return false;
        if (status.state == TWAI_STATE_BUS_OFF && (!tried_ || now - last_ >= bus_retry_ms)) {
            tried_ = true;
            last_ = now;
            twai_initiate_recovery(); // endet nach 128 Busruhephasen in STOPPED
        }
        return status.state == TWAI_STATE_STOPPED && twai_start() == ESP_OK;
    }
};

/**
 * Ohne Antwort des Agenten wartet jedes rcl_publish bis zur Zeitgrenze.
 * Mit der Vorgabe der Bibliothek (1 s) erreichten fuenf Sendungen in einem Durchlauf den
 * Task-Watchdog von Kern 0 (5 s).
 * Im Normalbetrieb kostet die Pruefung keine Wartezeit.
 */
template <class Call> auto yieldIfBlocked(Call call) {
    const uint32_t start = millis();
    const auto result = call();
    if (millis() - start >= blocked_call_ms)
        delay(idle_pause_ms);
    return result;
}

/**
 * Nach jedem Schritt des Verbindungsaufbaus in setup() aufrufen. Scheitert er, etwa weil der Agent
 * gerade beendet wurde, blinkt der Knoten schnell und startet neu. Danach sucht er den Agenten
 * wieder; ohne Neustart bliebe er auf ROS stumm.
 */
inline void restartUnless(bool ok, uint8_t led_pin) {
    if (ok)
        return;
    for (int n = 0; n < error_blinks; ++n) {
        digitalWrite(led_pin, LOW); // Ein
        delay(error_blink_ms);
        digitalWrite(led_pin, HIGH);
        delay(error_blink_ms);
    }
    esp_restart();
}

/** Bits 6 und 7 der Heartbeat-Flags (0x1F0, 0x2F0), Werte wie in amr_vehicle.dbc. */
enum class ResetCause : uint8_t { normal = 0, panic = 1, watchdog = 2, brownout = 3 };

/** normal: Einschalten, Reset ueber USB oder Software, unbekannt. */
inline ResetCause resetCause(esp_reset_reason_t reason) {
    switch (reason) {
    case ESP_RST_PANIC:
        return ResetCause::panic;
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT:
        return ResetCause::watchdog;
    case ESP_RST_BROWNOUT:
        return ResetCause::brownout;
    default:
        return ResetCause::normal;
    }
}

inline uint8_t resetCauseBits(esp_reset_reason_t reason) {
    return static_cast<uint8_t>(static_cast<uint8_t>(resetCause(reason)) << 6);
}

} // namespace amr::health
