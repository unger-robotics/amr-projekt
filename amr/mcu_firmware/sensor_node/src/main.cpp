/**
 * @file main.cpp
 * @brief Sensor-Knoten 2.4.0, ESP32-S3
 * Core 1: GPIO/CAN vor I2C, zwei getrennte Tasks mit 10 ms Periode.
 * Core 0: micro-ROS. Nur Kopien unter dem Spinlock, keine I/O im Lock.
 */
#include <Arduino.h>
#include <Wire.h>
#include "config_sensors.h"
#include "range_sensor.hpp"
#include "cliff_sensor.hpp"
#include "sensor_bus.hpp"
#include "stop_event.hpp"
#include "twai_can.hpp"
#include "ros_topics.hpp"
#include "usb_transport.hpp"
#include "xrce_heartbeat.hpp"
#include <algorithm>
#include <cmath>
#include <micro_ros_platformio.h>
#include <sensor_msgs/msg/range.h>
#include <sensor_msgs/msg/imu.h>
#include <sensor_msgs/msg/battery_state.h>
#include <std_msgs/msg/bool.h>
#include <geometry_msgs/msg/point.h>
#include <nav_msgs/msg/odometry.h>
#include <rcl/rcl.h>
#include <rclc/executor.h>
#include <rclc/rclc.h>
#include <rmw_microros/rmw_microros.h>

// --- Namespace-Aliase ---
using amr::drivers::TwaiCan;
using amr::hardware::CliffSensor;
using amr::hardware::RangeSensor;

// --- Ultraschall ISR-Variablen (DRAM, nicht IRAM) ---
volatile uint32_t us_echo_start = 0;
volatile uint32_t us_echo_end = 0;
volatile bool us_meas_ready = false;
volatile bool us_echo_active = false;

// ISR: Direkter GPIO-Register-Zugriff (kein digitalRead, flash-sicher)
#include <soc/gpio_struct.h>
void IRAM_ATTR us_echo_isr() {
    // Pin 2 (echo) direkt aus GPIO-Input-Register lesen (pin < 32)
    bool pin_high = (GPIO.in >> amr::hal::pin_us_echo) & 0x1;
    if (pin_high) {
        us_echo_start = micros();
        us_echo_active = true;
    } else {
        us_echo_end = micros();
        us_echo_active = false;
        us_meas_ready = true;
    }
}

// --- Sensor-Objekte instanziieren ---
RangeSensor sonar(amr::hal::pin_us_trig, amr::hal::pin_us_echo);
CliffSensor cliff_sensor(amr::hal::pin_ir_cliff);

using namespace amr::sensors;
SensorBus bus;
TwaiCan can;
bool can_ok = false;
bool imu_ok = false;
portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
struct Shared {
    BusState data;
    Command cmd;
    float encoder_heading = 0, distance_m = 0;
    bool cliff = true;
    uint32_t heartbeat = 0;
};
Shared shared;

Shared snapshot() {
    portENTER_CRITICAL(&mux);
    Shared copy = shared;
    portEXIT_CRITICAL(&mux);
    return copy;
}

void setTarget(float pan, float tilt) {
    if (!std::isfinite(pan) || !std::isfinite(tilt))
        return;
    portENTER_CRITICAL(&mux);
    shared.cmd.pan = std::clamp(pan, amr::servo::pan_limit_min_deg, amr::servo::pan_limit_max_deg);
    shared.cmd.tilt =
        std::clamp(tilt, amr::servo::tilt_limit_min_deg, amr::servo::tilt_limit_max_deg);
    portEXIT_CRITICAL(&mux);
}

// --- micro-ROS Variablen ---
rcl_publisher_t pub_range;
rcl_publisher_t pub_cliff;
rcl_publisher_t pub_imu;
rcl_publisher_t pub_battery;
rcl_publisher_t pub_battery_shutdown;
rcl_subscription_t sub_servo;
rcl_subscription_t sub_hardware;
rcl_subscription_t sub_odom;
sensor_msgs__msg__Range msg_range;
std_msgs__msg__Bool msg_cliff;
sensor_msgs__msg__Imu msg_imu;
sensor_msgs__msg__BatteryState msg_bat;
std_msgs__msg__Bool msg_bat_shutdown;
geometry_msgs__msg__Point msg_servo_in;
geometry_msgs__msg__Point msg_hardware_in;
nav_msgs__msg__Odometry msg_odom_in;

rclc_executor_t executor;
rclc_support_t support;
rcl_allocator_t allocator;
rcl_node_t node;

/**
 * SOC-Schaetzung per linearer Interpolation zwischen soc_empty_v und Ladeschlussspannung.
 * @param voltage Packspannung [V] (3S, 7.5..12.60 V)
 * @return State of Charge [0.0..1.0]
 */
static float estimateSOC(float voltage) {
    if (voltage >= amr::battery::pack_charge_max_v)
        return 1.0f;
    if (voltage <= amr::battery::soc_empty_v)
        return 0.0f;
    return (voltage - amr::battery::soc_empty_v) /
           (amr::battery::pack_charge_max_v - amr::battery::soc_empty_v);
}

// --- Subscriber-Callbacks (Deferred-Pattern: RAM-only, kein I2C) ---
void servo_cmd_callback(const void *m) {
    if (m == nullptr)
        return;
    const geometry_msgs__msg__Point *msg = (const geometry_msgs__msg__Point *)m;

    setTarget(msg->x, msg->y);
}
/** /hardware_cmd Subscriber-Callback: Servo-Speed (RAM, kein I2C). */
void hardware_cmd_callback(const void *m) {
    if (m == nullptr)
        return;
    const geometry_msgs__msg__Point *msg = (const geometry_msgs__msg__Point *)m;

    if (std::isfinite(msg->y)) {
        portENTER_CRITICAL(&mux);
        shared.cmd.step = std::clamp(float(msg->y), 1.0f, 10.0f) * 0.5f;
        portEXIT_CRITICAL(&mux);
    }
}
/** /odom Subscriber-Callback: Extrahiert Encoder-Heading fuer Komplementaerfilter. */
void odom_callback(const void *m) {
    if (m == nullptr)
        return;
    const nav_msgs__msg__Odometry *msg = (const nav_msgs__msg__Odometry *)m;
    float qz = static_cast<float>(msg->pose.pose.orientation.z);
    float qw = static_cast<float>(msg->pose.pose.orientation.w);
    float yaw = 2.0f * atan2f(qz, qw);

    portENTER_CRITICAL(&mux);
    shared.encoder_heading = yaw;
    portEXIT_CRITICAL(&mux);
}

void busTask(void *) {
    TickType_t wake = xTaskGetTickCount();
    for (;;) {
        auto input = snapshot();
        const auto &data = bus.tick(input.cmd, input.encoder_heading);
        portENTER_CRITICAL(&mux);
        shared.data = data;
        portEXIT_CRITICAL(&mux);
        // Bei Ueberlauf keine alten Buszyklen direkt hintereinander nachholen.
        if (xTaskGetTickCount() - wake >= pdMS_TO_TICKS(amr::timing::base_period_ms))
            wake = xTaskGetTickCount();
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(amr::timing::base_period_ms));
    }
}

void sensorTask(void *) {
    TickType_t wake = xTaskGetTickCount();
    Event edge, shutdown;
    uint32_t us = 0, imu = 0, bat = 0, hb = 0;
    for (;;) {
        const bool cliff = cliff_sensor.isCliffDetected();
        portENTER_CRITICAL(&mux);
        shared.cliff = cliff;
        ++shared.heartbeat;
        const BusState data = shared.data;
        portEXIT_CRITICAL(&mux);
        uint32_t now = millis();
        bool stop = data.power.stop(now);
        if (can_ok) {
            if (can.recover(now)) {
                edge.lost();
                shutdown.lost();
            }
            edge.publish(now, cliff, amr::timing::cliff_publish_period_ms,
                         [](bool flag) { return can.sendCliff(flag); });
            shutdown.publish(now, stop, amr::can::heartbeat_period_ms,
                             [](bool flag) { return can.sendBatteryShutdown(flag); });
        }
        if (now - us >= amr::timing::us_publish_period_ms) {
            us = now;
            sonar.trigger();
        }
        float dist;
        if (sonar.tryRead(amr::sensor::us_to_meters_factor, amr::sensor::us_max_range_m,
                          amr::timing::us_timeout_us, dist)) {
            portENTER_CRITICAL(&mux);
            shared.distance_m = dist;
            portEXIT_CRITICAL(&mux);
            if (can_ok)
                can.sendRange(dist);
        }
        if (can_ok) {
            const auto &m = data.motion;
            bool current = m.valid && now - m.stamp < amr::timing::imu_publish_period_ms;
            if (current && now - imu >= amr::timing::imu_publish_period_ms) {
                imu = now;
                can.sendImuAccel(m.ax, m.ay, m.az, m.gz);
                can.sendImuHeading(m.heading);
            }
            if (data.power.fresh(now) && now - bat >= amr::timing::battery_publish_period_ms) {
                bat = now;
                can.sendBattery(data.power.voltage, data.power.current, data.power.watts);
            }
            if (now - hb >= amr::can::heartbeat_period_ms) {
                hb = now;
                can.sendHeartbeat(current, data.power.fresh(now), data.servo_ok, stop, true,
                                  data.read_errors, data.servo_errors, data.servo_writes);
            }
            twai_message_t rx{};
            for (int count = 0; count < 16 && can.receiveMessage(rx); ++count) {
                if (!rx.rtr && !rx.extd && rx.identifier == amr::can::id_servo_cmd_rx &&
                    rx.data_length_code == 4) {
                    int16_t pan, tilt;
                    memcpy(&pan, rx.data, 2);
                    memcpy(&tilt, rx.data + 2, 2);
                    setTarget(pan / 10.0f, tilt / 10.0f);
                }
            }
        }
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(amr::timing::base_period_ms));
    }
}

/**
 * Initialisierung auf Core 0: GPIO-Sensoren (HC-SR04, MH-B), I2C-Geraete
 * (MPU6050, INA260, PCA9685), FreeRTOS-Tasks fuer Core 1, micro-ROS
 * (Agent-Verbindung, Node, 5 Publisher, 3 Subscriber), Zeitsync,
 * Range-Message statische Felder.
 *
 * Blockiert bis micro-ROS Agent erreichbar ist (langsames LED-Blinken).
 * Bei Init-Fehler: Endlosschleife mit schnellem Blinken.
 */
void setup() {
    // USB-Empfangspuffer vor begin() vergroessern (Vorgabe 256 Byte, Ueberlauf verwirft still).
    // /odom (724 Byte) kam sonst nicht an und blockierte den gemeinsamen Empfangsstrom samt
    // /servo_cmd. 2048 Byte = Eingangspuffer von micro-ROS (MTU 512 x 4).
    Serial.setRxBufferSize(2048);
    Serial.begin(921600);
    Serial.setTxTimeoutMs(50);
    // micro-ROS Transport wird NACH I2C-Init gesetzt (Serial-Transport kann I2C stoeren)

    // Interne LED als Statusanzeige
    pinMode(amr::hal::pin_led_internal, OUTPUT);
    digitalWrite(amr::hal::pin_led_internal, HIGH);

    // I2C-Bus VOR GPIO-Sensoren initialisieren (Ultraschall-ISR kann I2C stoeren)
    delay(2000); // Stabilisierung wie servo_test (USB-CDC + I2C-Geraete)

    bool wire_ok =
        Wire.begin(amr::hal::pin_i2c_sda, amr::hal::pin_i2c_scl, amr::i2c::master_freq_hz);
    Wire.setTimeOut(amr::i2c::timeout_ms);
    if (wire_ok)
        bus.init();
    imu_ok = bus.hasImu();
    Serial.printf("[INIT] PCA9685=%s IMU=%s INA260=%s\n", bus.hasServo() ? "OK" : "FAIL",
                  imu_ok ? "OK" : "FAIL", bus.hasMonitor() ? "OK" : "FAIL");
    // GPIO-Sensoren NACH I2C initialisieren (Ultraschall-ISR vor I2C kann Bus stoeren)
    sonar.init(us_echo_isr, &us_echo_start, &us_echo_end, &us_meas_ready, &us_echo_active);
    cliff_sensor.init();

    // CAN-Bus (TWAI) initialisieren — fehlschlag nicht fatal
    can_ok = can.init();
    Serial.printf("[CAN] init %s (TX=%d, RX=%d)\n", can_ok ? "OK" : "FAILED", amr::hal::pin_can_tx,
                  amr::hal::pin_can_rx);
    // LED-Feedback: CAN FAILED = 5x schnelles Blinken, CAN OK = 1x kurz
    if (!can_ok) {
        for (int i = 0; i < 5; i++) {
            digitalWrite(amr::hal::pin_led_internal, LOW);
            delay(80);
            digitalWrite(amr::hal::pin_led_internal, HIGH);
            delay(80);
        }
    } else {
        digitalWrite(amr::hal::pin_led_internal, LOW);
        delay(200);
        digitalWrite(amr::hal::pin_led_internal, HIGH);
    }

    if (xTaskCreatePinnedToCore(sensorTask, "Safety", 6144, nullptr, 3, nullptr, 1) != pdPASS)
        abort();
    // Bei Busausfall bleibt der sichere Default sichtbar, auch ohne ROS-Agent.
    if (wire_ok && xTaskCreatePinnedToCore(busTask, "I2C", 6144, nullptr, 2, nullptr, 1) != pdPASS)
        abort();
    delay(1000);

    memset(&msg_range, 0, sizeof(msg_range));
    memset(&msg_cliff, 0, sizeof(msg_cliff));
    memset(&msg_imu, 0, sizeof(msg_imu));
    memset(&msg_bat, 0, sizeof(msg_bat));
    memset(&msg_bat_shutdown, 0, sizeof(msg_bat_shutdown));
    memset(&msg_servo_in, 0, sizeof(msg_servo_in));
    memset(&msg_hardware_in, 0, sizeof(msg_hardware_in));

    // micro-ROS Transport NACH I2C-Init setzen (verhindert Bus-Stoerung)
    amr::usb::begin(Serial);
    amr::ros::linkHeartbeat();
    allocator = rcl_get_default_allocator();

    // Warten auf Host-Verbindung
    while (rmw_uros_ping_agent(1000, 1) != RMW_RET_OK) {
        digitalWrite(amr::hal::pin_led_internal, LOW);
        delay(100);
        digitalWrite(amr::hal::pin_led_internal, HIGH);
        delay(900);
    }

    rcl_ret_t rc;
    bool init_ok = true;

    rc = rclc_support_init(&support, 0, NULL, &allocator);
    if (rc != RCL_RET_OK)
        init_ok = false;

    rc = rclc_node_init_default(&node, "esp32_sensors", "", &support);
    if (rc != RCL_RET_OK)
        init_ok = false;

    constexpr size_t subscriptions = 3;
    static_assert(subscriptions <= amr::ros::receive_buffers, "je Abo ein Empfangspuffer");
    rc = rclc_executor_init(&executor, &support.context, subscriptions, &allocator);
    if (rc != RCL_RET_OK)
        init_ok = false;

    // --- Publisher einrichten ---
    rc = amr::ros::advertise(&pub_range, &node,
                             ROSIDL_GET_MSG_TYPE_SUPPORT(sensor_msgs, msg, Range), "range/front");
    if (rc != RCL_RET_OK)
        init_ok = false;

    rc = amr::ros::advertise(&pub_cliff, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Bool),
                             "cliff");
    if (rc != RCL_RET_OK)
        init_ok = false;

    if (imu_ok) {
        rc = amr::ros::advertise(&pub_imu, &node,
                                 ROSIDL_GET_MSG_TYPE_SUPPORT(sensor_msgs, msg, Imu), "imu");
        if (rc != RCL_RET_OK)
            init_ok = false;
    }

    {
        rc = amr::ros::advertise(&pub_battery, &node,
                                 ROSIDL_GET_MSG_TYPE_SUPPORT(sensor_msgs, msg, BatteryState),
                                 "battery");
        if (rc != RCL_RET_OK)
            init_ok = false;

        rc = amr::ros::advertise(&pub_battery_shutdown, &node,
                                 ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Bool),
                                 "battery_shutdown");
        if (rc != RCL_RET_OK)
            init_ok = false;
    }

    // --- Subscriber einrichten ---
    rc = amr::ros::subscribeLatest(
        &sub_servo, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(geometry_msgs, msg, Point), "servo_cmd");
    if (rc != RCL_RET_OK)
        init_ok = false;

    rc = rclc_executor_add_subscription(&executor, &sub_servo, &msg_servo_in, &servo_cmd_callback,
                                        ON_NEW_DATA);
    if (rc != RCL_RET_OK)
        init_ok = false;

    rc = amr::ros::subscribeLatest(&sub_hardware, &node,
                                   ROSIDL_GET_MSG_TYPE_SUPPORT(geometry_msgs, msg, Point),
                                   "hardware_cmd");
    if (rc != RCL_RET_OK)
        init_ok = false;

    rc = rclc_executor_add_subscription(&executor, &sub_hardware, &msg_hardware_in,
                                        &hardware_cmd_callback, ON_NEW_DATA);
    if (rc != RCL_RET_OK)
        init_ok = false;

    rc = amr::ros::subscribeLatest(&sub_odom, &node,
                                   ROSIDL_GET_MSG_TYPE_SUPPORT(nav_msgs, msg, Odometry), "odom");
    if (rc != RCL_RET_OK)
        init_ok = false;

    rc = rclc_executor_add_subscription(&executor, &sub_odom, &msg_odom_in, &odom_callback,
                                        ON_NEW_DATA);
    if (rc != RCL_RET_OK)
        init_ok = false;

    if (!init_ok) {
        while (1) {
            digitalWrite(amr::hal::pin_led_internal, LOW);
            delay(200);
            digitalWrite(amr::hal::pin_led_internal, HIGH);
            delay(200);
        }
    }

    rmw_uros_sync_session(1000);

    // Statische Felder der Range-Message initialisieren
    msg_range.header.frame_id.data = (char *)"ultrasonic_link";
    msg_range.header.frame_id.size = 15;
    msg_range.header.frame_id.capacity = 16;
    msg_range.radiation_type = sensor_msgs__msg__Range__ULTRASOUND;
    msg_range.field_of_view = 0.26f;
    msg_range.min_range = amr::sensor::us_min_range_m;
    msg_range.max_range = amr::sensor::us_max_range_m;
}

// Alle Sendungen aus loop() laufen hierueber, sonst greift bei fehlendem Agenten der Watchdog.
template <class Msg> rcl_ret_t publish(rcl_publisher_t &pub, const Msg &msg) {
    return amr::health::yieldIfBlocked([&] { return rcl_publish(&pub, &msg, NULL); });
}

// Core 0 kommuniziert ausschliesslich ueber RAM.
void loop() {
    // Inter-Core Watchdog: Core 1 Heartbeat pruefen
    static uint32_t last_hb = 0;
    static uint32_t hb_miss_count = 0;
    uint32_t hb = snapshot().heartbeat;
    if (hb == last_hb) {
        if (++hb_miss_count > amr::timing::watchdog_miss_limit) {
            // Core 1 blockiert — LED Dauer-An als Warnung
            digitalWrite(amr::hal::pin_led_internal, LOW);
        }
    } else {
        hb_miss_count = 0;
    }
    last_hb = hb;

    rclc_executor_spin_some(&executor, RCL_MS_TO_NS(10));
    delay(1);

    // Zeitabgleich periodisch wiederholen (Begruendung in amr::timing)
    static uint32_t last_time_sync = millis();
    if (millis() - last_time_sync >= amr::timing::time_sync_period_ms) {
        last_time_sync = millis();
        rmw_uros_sync_session(amr::timing::time_sync_timeout_ms);
    }

    // LED-Heartbeat
    static uint32_t hb_counter = 0;
    static bool hb_on = false;
    if (++hb_counter > 20) {
        hb_counter = 0;
        hb_on = !hb_on;
        digitalWrite(amr::hal::pin_led_internal, hb_on ? LOW : HIGH);
    }

    const auto sample = snapshot();
    const auto &power = sample.data.power;
    static Event shutdown;
    const auto now = millis();
    shutdown.publish(now, power.stop(now), amr::timing::battery_publish_period_ms, [](bool active) {
        msg_bat_shutdown.data = active;
        return publish(pub_battery_shutdown, msg_bat_shutdown) == RCL_RET_OK;
    });
    // --- 1. Cliff publizieren (20 Hz) ---
    static unsigned long last_pub_cliff = 0;
    if (millis() - last_pub_cliff >= amr::timing::cliff_publish_period_ms) {
        last_pub_cliff += amr::timing::cliff_publish_period_ms;
        if (millis() - last_pub_cliff >= amr::timing::cliff_publish_period_ms)
            last_pub_cliff = millis();

        msg_cliff.data = sample.cliff;
        rcl_ret_t rc = publish(pub_cliff, msg_cliff);
        if (rc != RCL_RET_OK) {
            digitalWrite(amr::hal::pin_led_internal, LOW);
        }
        // CAN-Send laeuft in sensorTask (Core 1)
    }

    // --- 2. Ultraschall publizieren (10 Hz) ---
    static unsigned long last_pub_us = 0;
    if (millis() - last_pub_us >= amr::timing::us_publish_period_ms) {
        last_pub_us += amr::timing::us_publish_period_ms;
        if (millis() - last_pub_us >= amr::timing::us_publish_period_ms)
            last_pub_us = millis();

        float dist = sample.distance_m;

        int64_t t = rmw_uros_epoch_nanos();
        msg_range.header.stamp.sec = (int32_t)(t / 1000000000LL);
        msg_range.header.stamp.nanosec = (uint32_t)(t % 1000000000LL);
        msg_range.range = dist;

        rcl_ret_t rc = publish(pub_range, msg_range);
        if (rc != RCL_RET_OK) {
            digitalWrite(amr::hal::pin_led_internal, LOW);
        }
        // CAN-Send laeuft in sensorTask (Core 1)
    }

    // --- 3. IMU publizieren (50 Hz) ---
    if (imu_ok && sample.data.motion.valid &&
        now - sample.data.motion.stamp < amr::timing::imu_publish_period_ms) {
        static unsigned long last_imu_pub = 0;
        if (millis() - last_imu_pub >= amr::timing::imu_publish_period_ms) {
            last_imu_pub += amr::timing::imu_publish_period_ms;
            if (millis() - last_imu_pub >= amr::timing::imu_publish_period_ms)
                last_imu_pub = millis();

            const auto &m = sample.data.motion;
            int64_t t_imu = rmw_uros_epoch_nanos();
            msg_imu.header.stamp.sec = (int32_t)(t_imu / 1000000000LL);
            msg_imu.header.stamp.nanosec = (uint32_t)(t_imu % 1000000000LL);
            msg_imu.header.frame_id.data = (char *)"base_link";
            msg_imu.header.frame_id.size = 9;
            msg_imu.header.frame_id.capacity = 10;
            msg_imu.linear_acceleration.x = m.ax;
            msg_imu.linear_acceleration.y = m.ay;
            msg_imu.linear_acceleration.z = m.az;
            msg_imu.angular_velocity.x = m.gx;
            msg_imu.angular_velocity.y = m.gy;
            msg_imu.angular_velocity.z = m.gz;
            msg_imu.orientation.z = sinf(m.heading / 2);
            msg_imu.orientation.w = cosf(m.heading / 2);
            msg_imu.orientation_covariance[0] = 0.01;
            msg_imu.orientation_covariance[4] = 0.01;
            msg_imu.orientation_covariance[8] = 0.01;
            msg_imu.angular_velocity_covariance[0] = 0.001;
            msg_imu.angular_velocity_covariance[4] = 0.001;
            msg_imu.angular_velocity_covariance[8] = 0.001;
            msg_imu.linear_acceleration_covariance[0] = 0.1;
            msg_imu.linear_acceleration_covariance[4] = 0.1;
            msg_imu.linear_acceleration_covariance[8] = 0.1;
            rcl_ret_t imu_rc = publish(pub_imu, msg_imu);
            if (imu_rc != RCL_RET_OK) {
                digitalWrite(amr::hal::pin_led_internal, LOW);
            }
            // CAN-Send laeuft in sensorTask (Core 1)
        }
    }

    static uint32_t last_bat = 0;
    if (power.fresh(millis()) && now - last_bat >= amr::timing::battery_publish_period_ms) {
        last_bat = now;
        const float voltage = power.voltage, current = power.current;
        int64_t t_bat = rmw_uros_epoch_nanos();
        msg_bat.header.stamp.sec = (int32_t)(t_bat / 1000000000LL);
        msg_bat.header.stamp.nanosec = (uint32_t)(t_bat % 1000000000LL);
        msg_bat.header.frame_id.data = (char *)"base_link";
        msg_bat.header.frame_id.size = 9;
        msg_bat.header.frame_id.capacity = 10;
        msg_bat.voltage = voltage;
        msg_bat.current = current;
        msg_bat.percentage = estimateSOC(voltage);
        msg_bat.capacity = amr::battery::capacity_design_ah;
        msg_bat.design_capacity = amr::battery::capacity_design_ah;
        msg_bat.power_supply_technology =
            sensor_msgs__msg__BatteryState__POWER_SUPPLY_TECHNOLOGY_LION;
        msg_bat.present = true;
        rcl_ret_t bat_rc = publish(pub_battery, msg_bat);
        if (bat_rc != RCL_RET_OK) {
            digitalWrite(amr::hal::pin_led_internal, LOW);
        }
        // CAN-Send laeuft in sensorTask (Core 1)
    }
}
