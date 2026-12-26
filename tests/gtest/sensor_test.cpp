// Sensor-Knoten: gesendete CAN-Rahmen gegen die DBC.
#include "Arduino.h"
#include "esp_system.h"
#include "sent_frame.hpp"
#include "twai_can.hpp"

using namespace amr;

// Die Firmware schneidet beim Umrechnen in int16 ab: hoechstens eine Stufe Abweichung.
constexpr double milli = 0.0011, centi = 0.011;

class SensorCan : public testing::Test {
  protected:
    drivers::TwaiCan can;
    void SetUp() override { ASSERT_TRUE(can.init()); }
};

TEST_F(SensorCan, Range) {
    can.sendRange(0.35F);
    EXPECT_FLOAT_EQ(SENT(sensor_range, SENSOR_RANGE).range_front, 0.35F);
}

TEST_F(SensorCan, Cliff) {
    for (bool cliff : {true, false}) {
        EXPECT_TRUE(can.sendCliff(cliff));
        EXPECT_EQ(SENT(sensor_cliff, SENSOR_CLIFF).cliff_detected, cliff);
    }
}

TEST_F(SensorCan, ImuAccel) {
    can.sendImuAccel(0.25F, -1.5F, 9.81F, -1.57F);
    const auto msg = SENT(sensor_imu_acc, SENSOR_IMU_ACC);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_x_decode(msg.accel_x), 0.25, milli);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_y_decode(msg.accel_y), -1.5, milli);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_z_decode(msg.accel_z), 9.81, milli);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_gyro_z_decode(msg.gyro_z), -1.57, centi);
}

TEST_F(SensorCan, ImuHeading) {
    can.sendImuHeading(-3.1F);
    EXPECT_FLOAT_EQ(SENT(sensor_imu_heading, SENSOR_IMU_HEADING).heading, -3.1F);
}

TEST_F(SensorCan, Battery) {
    can.sendBattery(12.6F, -1.5F, 18.9F);
    const auto msg = SENT(sensor_battery, SENSOR_BATTERY);
    EXPECT_NEAR(amr_vehicle_sensor_battery_battery_voltage_decode(msg.battery_voltage), 12.6,
                milli);
    EXPECT_NEAR(amr_vehicle_sensor_battery_battery_current_decode(msg.battery_current), -1.5,
                milli);
    EXPECT_NEAR(amr_vehicle_sensor_battery_battery_power_decode(msg.battery_power), 18.9, milli);
}

TEST_F(SensorCan, BatteryShutdown) {
    for (bool shutdown : {true, false}) {
        EXPECT_TRUE(can.sendBatteryShutdown(shutdown));
        const auto msg = SENT(sensor_battery_shutdown, SENSOR_BATTERY_SHUTDOWN);
        EXPECT_EQ(msg.battery_shutdown, shutdown);
    }
}

TEST_F(SensorCan, Heartbeat) {
    mock_reset_reason = ESP_RST_BROWNOUT;
    clock_ms = 258'000;                                              // Laufzeit modulo 256: 2 s
    can.sendHeartbeat(true, false, true, false, true, 7, 70'000, 9); // Zaehler endet bei 65535
    const auto msg = SENT(sensor_heartbeat, SENSOR_HEARTBEAT);
    EXPECT_EQ(msg.sensor_imu_ok, 1);
    EXPECT_EQ(msg.sensor_ina260_ok, 0);
    EXPECT_EQ(msg.sensor_pca9685_ok, 1);
    EXPECT_EQ(msg.sensor_bat_shutdown_flag, 0);
    EXPECT_EQ(msg.sensor_core1_ok, 1);
    EXPECT_EQ(msg.sensor_reset_cause, 3);
    EXPECT_EQ(msg.sensor_uptime_mod256, 2);
    EXPECT_EQ(msg.sensor_i2c_err, 7);
    EXPECT_EQ(msg.sensor_servo_err, 65535);
    EXPECT_EQ(msg.sensor_servo_ok, 9);
}

// Bei bus-off meldet der Treiber den Fehlschlag, damit der Stopp wiederholt wird.
TEST_F(SensorCan, StopReportsFailedTransmit) {
    Twai.state = TWAI_STATE_BUS_OFF;
    EXPECT_FALSE(can.sendCliff(true));
    EXPECT_FALSE(can.sendBatteryShutdown(true));
}
