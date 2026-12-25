#pragma once
#include <algorithm>
#include <cmath>
#include <cstring>
#include "config_sensors.h"
#include "i2c_bus.hpp"

namespace amr::drivers {
class PCA9685 {
    static constexpr uint8_t addr = i2c::addr_pca9685;
    static constexpr uint8_t mode1 = 0, mode2 = 1, prescale = 0xfe, first = 0x06;
    static constexpr uint8_t sleep_bit = 0x10, increment = 0x20, off = 0x10;

    static uint16_t ticks(float angle) {
        return servo::ticks_min +
               uint16_t(angle / servo::angle_range_deg * (servo::ticks_max - servo::ticks_min));
    }

  public:
    // ALL_LED_OFF_H kopiert in alle Kanaele. Status am jeweiligen Kanal pruefen.
    bool allOff() {
        uint8_t pan, tilt;
        return i2c::writeByte(addr, 0xfd, off) && i2c::read(addr, first + 3, &pan, 1) &&
               (pan & off) && i2c::read(addr, first + 7, &tilt, 1) && (tilt & off);
    }

    bool init() {
        if (!allOff() || !i2c::writeByte(addr, mode1, sleep_bit))
            return false;
        delay(1);
        if (!i2c::writeByte(addr, prescale, servo::pca_prescale) ||
            !i2c::writeByte(addr, mode1, increment))
            return false;
        delay(1);
        uint8_t value;
        return i2c::writeByte(addr, mode2, 0x04) && i2c::read(addr, mode1, &value, 1) &&
               (value & (sleep_bit | increment)) == increment &&
               i2c::read(addr, prescale, &value, 1) && value == servo::pca_prescale && allOff();
    }

    // Beide Kanaele in einer Transaktion. Vollstaendiger Rueckvergleich vor OK.
    bool writePair(float pan, float tilt) {
        static_assert(servo::ch_pan == 0 && servo::ch_tilt == 1);
        if (!std::isfinite(pan) || !std::isfinite(tilt))
            return false;
        uint16_t a = ticks(std::clamp(pan, servo::pan_limit_min_deg, servo::pan_limit_max_deg) +
                           servo::pan_offset_deg);
        uint16_t b = ticks(std::clamp(tilt, servo::tilt_limit_min_deg, servo::tilt_limit_max_deg) +
                           servo::tilt_offset_deg);
        return writeTicks(a, b);
    }

    // Nur fuer das eigenstaendige Kalibrierprogramm, ohne Fahrzeug-Offsets.
    bool calibrate(float pan, float tilt) {
        if (!(pan >= 45 && pan <= 135 && tilt >= 45 && tilt <= 135))
            return false;
        return writeTicks(ticks(pan), ticks(tilt));
    }

  private:
    bool writeTicks(uint16_t a, uint16_t b) {
        const uint8_t pair[] = {0, 0, uint8_t(a), uint8_t(a >> 8),
                                0, 0, uint8_t(b), uint8_t(b >> 8)};
        uint8_t actual[sizeof(pair)];
        return i2c::write(addr, first, pair, sizeof(pair)) &&
               i2c::read(addr, first, actual, sizeof(actual)) &&
               std::memcmp(actual, pair, sizeof(pair)) == 0;
    }
};
} // namespace amr::drivers
