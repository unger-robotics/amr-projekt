#pragma once
#include "config_sensors.h"
#include "i2c_bus.hpp"
#include <cmath>

namespace amr::drivers {
class MPU6050 {
    static constexpr uint8_t addr = i2c::addr_mpu6050;
    float bias[3]{};
    float heading = 0;

    static int16_t signedWord(const uint8_t *data) {
        return static_cast<int16_t>((uint16_t(data[0]) << 8) | data[1]);
    }
    static bool configure(uint8_t reg, uint8_t value) {
        uint8_t actual;
        return i2c::writeByte(addr, reg, value) && i2c::read(addr, reg, &actual, 1) &&
               actual == value;
    }

  public:
    bool init() {
        uint8_t who;
        if (!i2c::read(addr, 0x75, &who, 1) || who != 0x68 || !i2c::writeByte(addr, 0x6b, 0x01))
            return false;
        delay(10);
        // DLPF 4: Gyro 20 Hz, Accel 21 Hz. Interner Takt 1 kHz.
        if (!configure(0x1a, 4) || !configure(0x19, 1000 / timing::imu_sample_hz - 1) ||
            !configure(0x1b, 0) || !configure(0x1c, 0))
            return false;
        delay(50);
        return true;
    }

    bool calibrateGyro(uint16_t samples) {
        if (!samples)
            return false;
        int32_t sums[3]{};
        for (uint16_t i = 0; i < samples; i++) {
            uint8_t data[6];
            if (!i2c::read(addr, 0x43, data, sizeof(data)))
                return false;
            for (int j = 0; j < 3; ++j)
                sums[j] += signedWord(data + 2 * j);
            delay(timing::imu_sample_period_ms);
        }
        for (int j = 0; j < 3; ++j)
            bias[j] = float(sums[j]) / samples;
        return true;
    }

    bool read(float &ax, float &ay, float &az, float &gx, float &gy, float &gz) {
        uint8_t data[14];
        if (!i2c::read(addr, 0x3b, data, sizeof(data)))
            return false;
        constexpr float acc = 9.80665f / imu::accel_sensitivity;
        constexpr float gyro = DEG_TO_RAD / imu::gyro_sensitivity;
        ax = signedWord(data) * acc;
        ay = signedWord(data + 2) * acc;
        az = signedWord(data + 4) * acc;
        gx = (signedWord(data + 8) - bias[0]) * gyro;
        gy = (signedWord(data + 10) - bias[1]) * gyro;
        gz = (signedWord(data + 12) - bias[2]) * gyro;
        return true;
    }

    float updateHeading(float encoder, float gz, float dt) {
        if (dt > 0.1f)
            return heading = encoder;
        float alpha = powf(imu::complementary_alpha, dt * timing::imu_sample_hz);
        heading = alpha * (heading + gz * dt) + (1.0f - alpha) * encoder;
        return heading;
    }
};
} // namespace amr::drivers
