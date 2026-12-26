// C-Code aus der DBC (amr_vehicle.c) gegen von Hand berechnete Rahmen.
#include "amr_vehicle.h"
#include <array>
#include <gtest/gtest.h>

template <size_t N> using Bytes = std::array<uint8_t, N>;

TEST(CanCode, Battery) {
    const amr_vehicle_sensor_battery_t msg = {
        amr_vehicle_sensor_battery_battery_voltage_encode(11.1),
        amr_vehicle_sensor_battery_battery_current_encode(-1.5),
        amr_vehicle_sensor_battery_battery_power_encode(16.65),
    };
    Bytes<6> raw{};
    ASSERT_EQ(amr_vehicle_sensor_battery_pack(raw.data(), &msg, raw.size()), 6);
    EXPECT_EQ(raw, (Bytes<6>{0x5C, 0x2B, 0x24, 0xFA, 0x0A, 0x41})); // 11100, -1500, 16650
}

TEST(CanCode, Range) {
    const Bytes<4> raw{0x00, 0x00, 0x00, 0x3F}; // 0,5 als float32, niederwertiges Byte zuerst
    amr_vehicle_sensor_range_t msg{};
    ASSERT_EQ(amr_vehicle_sensor_range_unpack(&msg, raw.data(), raw.size()), 0);
    EXPECT_FLOAT_EQ(msg.range_front, 0.5F);
}

TEST(CanCode, ImuAccel) {
    const Bytes<8> raw{0xFA, 0x00, 0x06, 0xFF, 0x52, 0x26, 0x63, 0xFF}; // 250, -250, 9810, -157
    amr_vehicle_sensor_imu_acc_t msg{};
    ASSERT_EQ(amr_vehicle_sensor_imu_acc_unpack(&msg, raw.data(), raw.size()), 0);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_x_decode(msg.accel_x), 0.25, 1e-9);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_y_decode(msg.accel_y), -0.25, 1e-9);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_z_decode(msg.accel_z), 9.81, 1e-9);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_gyro_z_decode(msg.gyro_z), -1.57, 1e-9);
}

TEST(CanCode, MotorPwm) {
    const Bytes<4> raw{0x01, 0xFF, 0xFF, 0x00};
    amr_vehicle_drive_motor_pwm_t msg{};
    ASSERT_EQ(amr_vehicle_drive_motor_pwm_unpack(&msg, raw.data(), raw.size()), 0);
    EXPECT_EQ(msg.motor_pwm_left, -255);
    EXPECT_EQ(msg.motor_pwm_right, 255);
}

// Signale ueber Bytegrenzen: Freigabe Bit 32, Betriebsart 33 bis 36, Begrenzung 37 bis 43.
TEST(CanCode, DriveCommandBits) {
    amr_vehicle_vcu_drive_command_t msg{};
    msg.target_velocity = amr_vehicle_vcu_drive_command_target_velocity_encode(0.2);
    msg.target_yaw_rate = amr_vehicle_vcu_drive_command_target_yaw_rate_encode(-0.5);
    msg.drive_cmd_enable = 1;
    msg.operating_mode = 3;
    msg.motor_limit_percent = 100;
    msg.drive_cmd_alive_counter = 5;
    msg.drive_cmd_crc8 = 0xAB;
    Bytes<8> raw{};
    ASSERT_EQ(amr_vehicle_vcu_drive_command_pack(raw.data(), &msg, raw.size()), 8);
    EXPECT_EQ(raw, (Bytes<8>{0xC8, 0x00, 0x0C, 0xFE, 0x87, 0x0C, 0x50, 0xAB}));
}

TEST(CanCode, ShortBufferIsRejected) {
    Bytes<8> raw{};
    amr_vehicle_sensor_battery_t battery{};
    EXPECT_EQ(amr_vehicle_sensor_battery_pack(raw.data(), &battery, 5), -EINVAL);
    EXPECT_EQ(amr_vehicle_sensor_battery_unpack(&battery, raw.data(), 5), -EINVAL);
    amr_vehicle_sensor_cliff_t cliff{};
    EXPECT_EQ(amr_vehicle_sensor_cliff_unpack(&cliff, raw.data(), 0), -EINVAL);
}
