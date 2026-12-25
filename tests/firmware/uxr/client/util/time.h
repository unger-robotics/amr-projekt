#pragma once
#include "Wire.h"

// Zweite Uhr, mit der der XRCE-Client Wartezeiten abrechnet (clock_gettime). Gleiche Zeit wie
// millis(), aber der Millisekundenwechsel liegt um phase_us spaeter. Jeder Aufruf dauert 1 us.
inline uint32_t phase_us = 0;

inline void spend_us() {
    if (++clock_us == 1000) {
        clock_us = 0;
        ++clock_ms;
    }
}
inline int64_t uxr_millis() {
    const int64_t now = int64_t{clock_ms} + (clock_us >= phase_us);
    spend_us();
    return now;
}
