#pragma once
#include "node_health.hpp"
#include "twai_can.hpp"
#include <cassert>

// Gilt fuer beide Knoten: echter TwaiCan-Treiber, nachgebildeter Controller.
inline void check_bus_recovery() {
    amr::drivers::TwaiCan can;
    assert(!can.recover(0) && Twai.starts == 0); // ohne Treiber wirkungslos
    assert(can.init() && Twai.state == TWAI_STATE_RUNNING && Twai.starts == 1);
    for (uint32_t t = 0; t < 1000; t += 10)
        assert(!can.recover(t));
    assert(Twai.recoveries == 0 && Twai.starts == 1); // im Normalbetrieb kein Eingriff

    Twai.state = TWAI_STATE_BUS_OFF;
    assert(!can.recover(1000) && Twai.state == TWAI_STATE_RECOVERING);
    assert(!can.recover(1010) && Twai.starts == 1); // Busruhe abwarten
    Twai.state = TWAI_STATE_STOPPED;
    assert(can.recover(1020) && Twai.state == TWAI_STATE_RUNNING);
    assert(!can.recover(1030) && Twai.starts == 2); // Neustart nur einmal melden

    // Dauerstoerung: jeder Start endet sofort wieder in bus-off, hoechstens 10 Versuche/s.
    int before = Twai.recoveries;
    for (uint32_t t = 2000; t < 3000; t += 10) {
        if (Twai.state != TWAI_STATE_BUS_OFF)
            Twai.state =
                Twai.state == TWAI_STATE_RECOVERING ? TWAI_STATE_STOPPED : TWAI_STATE_BUS_OFF;
        can.recover(t);
    }
    assert(Twai.recoveries - before >= 8 && Twai.recoveries - before <= 10);

    // Ueberlauf von millis() zwischen zwei Versuchen
    Twai.state = TWAI_STATE_BUS_OFF;
    can.recover(UINT32_MAX - 20);
    before = Twai.recoveries;
    Twai.state = TWAI_STATE_BUS_OFF;
    can.recover(50);
    assert(Twai.recoveries == before);
    can.recover(100);
    assert(Twai.recoveries == before + 1);
}

// Fuenf unbeantwortete Sendungen zu je 1 s: IDLE0 muss vor Ablauf von 5 s laufen.
inline void check_yield() {
    uint32_t idle = clock_ms, longest = 0;
    for (int n = 0; n < 5; ++n) {
        uint32_t end = 0;
        assert(amr::health::yieldIfBlocked([&] {
                   clock_ms += 1000;
                   end = clock_ms;
                   return n;
               }) == n);
        if (clock_ms - end >= 2) { // Pause von mindestens einem vollen Tick
            longest = end - idle > longest ? end - idle : longest;
            idle = clock_ms;
        }
    }
    assert(longest > 0 && longest <= 1000 && clock_ms == idle);
    uint32_t start = clock_ms;
    assert(amr::health::yieldIfBlocked([] { return 7; }) == 7 && clock_ms == start);
}

// Scheitert der Verbindungsaufbau, blinkt der Knoten 4 s und startet neu.
inline void check_restart() {
    pin_writes.clear();
    const uint32_t start = clock_ms;
    amr::health::restartUnless(true, 21);
    assert(pin_writes.empty() && clock_ms == start);

    bool restarted = false;
    try {
        amr::health::restartUnless(false, 21);
    } catch (Restart &) {
        restarted = true;
    }
    assert(restarted && clock_ms - start == 4000 && pin_writes.size() == 20);
    for (size_t n = 0; n < pin_writes.size(); ++n) // Active Low, am Ende aus
        assert(pin_writes[n].pin == 21 && pin_writes[n].level == (n % 2 ? HIGH : LOW) &&
               pin_writes[n].ms - start == 200 * n);
}

inline void check_reset_cause() {
    using amr::health::resetCauseBits;
    for (auto reason : {ESP_RST_UNKNOWN, ESP_RST_POWERON, ESP_RST_EXT, ESP_RST_SW,
                        ESP_RST_DEEPSLEEP, ESP_RST_SDIO})
        assert(resetCauseBits(reason) == 0x00);
    assert(resetCauseBits(ESP_RST_PANIC) == 0x40);
    for (auto reason : {ESP_RST_INT_WDT, ESP_RST_TASK_WDT, ESP_RST_WDT})
        assert(resetCauseBits(reason) == 0x80);
    assert(resetCauseBits(ESP_RST_BROWNOUT) == 0xC0);
}
