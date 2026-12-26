#pragma once
#include <cassert>
#include <cstdint>
#include <vector>

// Registermodell: INA260 wortadressiert, PCA9685 und MPU6050 byteadressiert.
// Ein Fehler betrifft immer nur die vorgegebene Adresse/Registernummer.
constexpr float DEG_TO_RAD = 0.01745329252f;
inline uint32_t clock_ms;
inline uint32_t clock_us;    // 0 bis 999, zaehlt nur uxr/client/util/time.h
inline uint32_t delay_calls; // Pausen, in denen IDLE0 laeuft
inline uint32_t millis() {
    return clock_ms;
}
inline uint32_t micros() {
    return 1000 * clock_ms;
}
inline void delay(uint32_t duration) {
    clock_ms += duration;
    clock_us = 0; // vTaskDelay endet mit einem Tick
    ++delay_calls;
}

struct MockWire {
    uint16_t ina[256]{};
    uint8_t pca[256]{}, mpu[256]{};
    int short_reg = -1, nack = -1, missing = -1;
    bool stuck = false, mismatch = false;
    uint8_t address = 0, reg = 0;
    int index = 0, size = 0;
    int pairs = 0, off_attempts = 0, reads = 0, samples = 0, pulses = 0;
    uint32_t sample_ms = 0; // Uhr laeuft waehrend der INA260-Abfrage weiter
    std::vector<uint8_t> tx;
    uint8_t rx[16]{};

    MockWire() {
        ina[0xfe] = 0x5449;
        ina[0xff] = 0x2271;
        ina[0x01] = 0xfff8;
        ina[0x03] = 11;
        mpu[0x75] = 0x68;
    }
    void convert(uint16_t counts = 8800) {
        ina[2] = counts;
        ina[6] |= 8;
    }
    bool off() const { return (pca[9] & 16) && (pca[13] & 16); }
    int key() const { return (address << 8) + reg; }
    void beginTransmission(uint8_t addr) {
        address = addr;
        tx.clear();
    }
    int write(uint8_t value) {
        tx.push_back(value);
        return 1;
    }
    int endTransmission(bool stop = true) {
        reg = tx.at(0);
        if (!stop)
            return 0;
        pulses += 9 * (1 + tx.size());
        if (key() == 0x41fd)
            ++off_attempts;
        if (key() == 0x4106)
            ++pairs;
        if (stuck || key() == nack)
            return 2;
        if (address == 0x40) {
            ina[reg] = (tx.at(1) << 8) | tx.at(2);
        } else {
            auto *data = address == 0x41 ? pca : mpu;
            for (size_t i = 1; i < tx.size(); i++)
                data[reg + i - 1] = tx[i];
            if (key() == 0x41fd)
                for (int ch = 0; ch < 16; ch++)
                    pca[9 + 4 * ch] = tx[1];
        }
        return 0;
    }
    int requestFrom(uint8_t addr, uint8_t count) {
        assert(addr == address && count <= sizeof(rx));
        if (stuck || key() == nack)
            return 0;
        pulses += 9 * (3 + count); // Adresse W, Register, Adresse R, Daten
        if (key() == 0x683b)
            ++reads;
        if (key() == 0x4006) {
            ++samples;
            clock_ms += sample_ms;
        }
        if (address == 0x40) {
            rx[0] = ina[reg] >> 8;
            rx[1] = ina[reg] & 255;
            if (reg == 6)
                ina[6] &= ~8; // CVRF beim Lesen quittieren
        } else {
            for (int i = 0; i < count; ++i)
                rx[i] = (address == 0x41 ? pca : mpu)[reg + i];
        }
        if (key() == 0x4106 && mismatch)
            rx[2] ^= 1;
        index = 0;
        size = count - (key() == short_reg);
        return size;
    }
    int read() {
        if (index == size || key() == missing)
            return -1;
        return rx[index++];
    }
};
inline MockWire Wire;
