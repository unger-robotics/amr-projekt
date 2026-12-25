#pragma once
#include "HWCDC.h" // Serial
#include "Wire.h"  // virtuelle Uhr: millis(), delay()
#include <vector>

inline constexpr uint8_t LOW = 0, HIGH = 1;
struct PinWrite {
    uint8_t pin, level;
    uint32_t ms;
};
inline std::vector<PinWrite> pin_writes;
inline void digitalWrite(uint8_t pin, uint8_t level) {
    pin_writes.push_back({pin, level, clock_ms});
}
