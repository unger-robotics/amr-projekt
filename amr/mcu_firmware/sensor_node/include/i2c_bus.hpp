#pragma once
#include <Wire.h>
#include <cstdint>

namespace amr::i2c {
// Ein einziger Wire-Besitzer. Auch bei kurzem Puffer die Transaktion beenden.
inline bool write(uint8_t addr, uint8_t reg, const uint8_t *data, uint8_t len) {
    Wire.beginTransmission(addr);
    bool ok = Wire.write(reg) == 1;
    for (uint8_t i = 0; i < len && ok; ++i)
        ok = Wire.write(data[i]) == 1;
    return Wire.endTransmission() == 0 && ok;
}

inline bool writeByte(uint8_t addr, uint8_t reg, uint8_t byte) {
    return write(addr, reg, &byte, 1);
}

inline bool read(uint8_t addr, uint8_t reg, uint8_t *data, uint8_t len) {
    Wire.beginTransmission(addr);
    if (Wire.write(reg) != 1) {
        Wire.endTransmission();
        return false;
    }
    // ESP32 fuehrt den kombinierten Transfer erst in requestFrom() aus.
    if (Wire.endTransmission(false) != 0 || Wire.requestFrom(addr, len) != len)
        return false;
    for (uint8_t i = 0; i < len; ++i) {
        int value = Wire.read();
        if (value < 0)
            return false;
        data[i] = static_cast<uint8_t>(value);
    }
    return true;
}
} // namespace amr::i2c
