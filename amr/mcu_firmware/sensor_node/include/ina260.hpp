#pragma once
#include "config_sensors.h"
#include "i2c_bus.hpp"

namespace amr::drivers {
class INA260 {
    static constexpr uint8_t addr = i2c::addr_ina260;
    static constexpr uint8_t config = 0x00, mask = 0x06, limit = 0x07;
    static constexpr uint16_t under_voltage = 0x1000, ready = 0x0008;

    static bool read16(uint8_t reg, uint16_t &out) {
        uint8_t bytes[2];
        if (!i2c::read(addr, reg, bytes, 2))
            return false;
        out = (uint16_t(bytes[0]) << 8) | bytes[1];
        return true;
    }

    static bool write16(uint8_t reg, uint16_t value) {
        uint8_t bytes[] = {uint8_t(value >> 8), uint8_t(value)};
        return i2c::write(addr, reg, bytes, 2);
    }

  public:
    bool init() {
        uint16_t value;
        // 16 Messpaare mit je 2 x 1,1 ms. Initiales CVRF beim Lesen loeschen.
        return read16(0xfe, value) && value == 0x5449 && read16(0xff, value) &&
               (value & 0xfff0) == 0x2270 && write16(config, ina260::config_register) &&
               read16(config, value) && value == ina260::config_register &&
               write16(limit, ina260::alert_voltage_limit) && write16(mask, under_voltage) &&
               read16(mask, value) && (value & under_voltage);
    }

    bool read(float &voltage, float &current, float &power) {
        uint16_t flags, v, i, p;
        // CVRF quittieren. Kein mehrfaches Freigeben anhand derselben Wandlung.
        if (!read16(mask, flags) || !(flags & ready) || !(flags & under_voltage) ||
            !read16(0x02, v) || !read16(0x01, i) || !read16(0x03, p))
            return false;
        float volts = v * ina260::voltage_lsb_mv / 1000.0f;
        if (!(volts > 0 && volts <= battery::measurement_max_v))
            return false;
        voltage = volts;
        current = static_cast<int16_t>(i) * ina260::current_lsb_ma / 1000.0f;
        power = p * ina260::power_lsb_mw / 1000.0f;
        return true;
    }
};
} // namespace amr::drivers
