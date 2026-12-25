#pragma once
#include <cstdint>

namespace amr::sensors {
// Sofort bei Aenderung, sonst zyklisch. Eine volle TX-Queue darf keinen
// Stopp verschlucken: bis zur Aufnahme in die Queue erneut versuchen.
struct Event {
    uint32_t last = 0;
    bool sent = false, value = false, pending_stop = false;
    template <class Send> void publish(uint32_t now, bool requested, uint32_t period, Send send) {
        pending_stop |= requested && (!sent || !value);
        bool desired = requested || pending_stop;
        if ((!sent || desired != value || now - last >= period) && send(desired)) {
            last = now;
            sent = true;
            value = desired;
            pending_stop = false;
        }
    }
    // Der CAN-Neustart verwirft die TX-Queue: letzten Zustand sofort neu senden,
    // einen vielleicht verlorenen Stopp mindestens einmal wiederholen.
    void lost() {
        pending_stop |= sent && value;
        sent = false;
    }
};
} // namespace amr::sensors
