#include "health_checks.hpp"
#include "sensor_bus.hpp"
#include "stop_event.hpp"
#include "ros_checks.hpp"
#include "usb_checks.hpp"
#include <cassert>

using namespace amr;
using namespace amr::sensors;

static void protection() {
    Power p;
    assert(p.stop(0));
    auto sample = [&](uint32_t t, float v) {
        p.update(t, true, v, 0, 0);
        return p.stop(t);
    };
    assert(sample(0, 11) && sample(50, 11) && !sample(100, 11));
    assert(!sample(150, 9.5f) && sample(200, 9.49875f));
    assert(sample(250, 10) && sample(300, 9.8f) && sample(350, 10) && sample(400, 10));
    assert(!sample(450, 10));
    assert(!p.stop(599) && p.stop(600));
    assert(sample(601, 11));
    // Voller Akku mit Messabweichung (INA260 bis ca. 20 mV) darf nicht sperren.
    Power full;
    for (uint32_t t : {0, 50, 100})
        full.update(t, true, 12.62f, 0, 0);
    assert(!full.stop(100));
    full.update(150, true, 13.0f, 0, 0);
    assert(!full.stop(150));
    for (auto invalid : {0.0f, NAN, INFINITY, 13.01f, 81.92f})
        assert(sample(650, invalid));
    uint32_t wrap = UINT32_MAX - 75;
    assert(sample(wrap, 11) && sample(wrap + 50, 11) && !sample(wrap + 100, 11));
    assert(p.stop(wrap + 250));
}

static void test_drivers() {
    drivers::INA260 ina;
    Wire.nack = 0x4000;
    assert(!ina.init());
    Wire.nack = -1;
    assert(ina.init());
    float v = 0, i = 0, p = 0;
    Wire.convert();
    assert(ina.read(v, i, p) && v == 11 && i == -0.01f);
    assert(!ina.read(v, i, p)); // keine neue Wandlung
    for (int key : {0x4006, 0x4002, 0x4001, 0x4003}) {
        Wire.convert();
        Wire.short_reg = key;
        assert(!ina.read(v, i, p));
        Wire.short_reg = -1;
        Wire.convert();
        Wire.missing = key;
        assert(!ina.read(v, i, p));
        Wire.missing = -1;
        Wire.convert();
        Wire.nack = key;
        assert(!ina.read(v, i, p));
        Wire.nack = -1;
    }
    for (uint16_t counts : {10401, 65535}) { // 13,00125 V und Vollausschlag
        Wire.convert(counts);
        assert(!ina.read(v, i, p) && v == 11);
    }
    for (uint16_t counts : {10081, 10400}) { // 12,60125 V und genau 13,0 V
        Wire.convert(counts);
        assert(ina.read(v, i, p) && v == counts * 1.25f / 1000);
    }
    drivers::MPU6050 gyro;
    assert(gyro.init() && Wire.mpu[0x19] == 9 && Wire.mpu[0x1a] == 4);
    Wire.short_reg = 0x6843;
    assert(!gyro.calibrateGyro(1));
    Wire.short_reg = 0x683b;
    float a = 0, b = 0, c = 0;
    assert(!gyro.read(v, i, p, a, b, c));
    Wire.short_reg = -1;
    drivers::PCA9685 pwm;
    assert(pwm.init() && Wire.off());
    assert(!pwm.calibrate(NAN, 90) && !pwm.calibrate(90, 136));
    assert(pwm.calibrate(90, 90) && Wire.pca[8] == 51 && Wire.pca[12] == 51);
    assert(pwm.writePair(90, 90));
    assert(Wire.pca[8] == 67 && Wire.pca[9] == 1 && Wire.pca[12] == 53 && Wire.pca[13] == 1);
    Wire.mismatch = true;
    assert(!pwm.writePair(91, 91) && !pwm.calibrate(91, 91));
    Wire.mismatch = false;
}

static void integrated() {
    static_assert(timing::base_period_ms == 10 && timing::imu_sample_hz == 100);
    Wire = MockWire{};
    SensorBus bus;
    Command cmd;
    bus.init();
    auto tick = [&](int n, uint16_t counts = 8800) -> const BusState & {
        clock_ms += 10;
        if (n % 5 == 0)
            Wire.convert(counts);
        return bus.tick(cmd, 0);
    };
    assert(Wire.off() && Wire.pairs == 0);
    for (int n = 1; n < 15; ++n)
        assert(tick(n).power.stop(millis()) && Wire.off());
    const auto &s = tick(15);
    assert(!s.power.stop(millis()) && !Wire.off());
    Wire.samples = Wire.reads = Wire.pairs = Wire.pulses = 0;
    for (int n = 16; n <= 115; ++n)
        tick(n);
    assert(Wire.samples == 20 && Wire.reads == 100 && Wire.pairs == 50);
    assert(Wire.pulses == 100 * 153 + 20 * 180 + 50 * 189);
    int pairs = Wire.pairs;
    Wire.nack = 0x41fd;
    for (int n = 116; n <= 120; ++n)
        tick(n, 7520);
    assert(s.power.stop(millis()) && !s.servo_ok);
    int attempts = Wire.off_attempts;
    tick(121);
    assert(Wire.off_attempts == attempts + 1);
    Wire.nack = -1;
    tick(122);
    assert(Wire.off() && Wire.pairs == pairs + 2);
    Wire.short_reg = 0x4002;
    for (int n = 123; n <= 130; ++n)
        tick(n);
    assert(!s.power.valid && s.power.stop(millis()) && Wire.off() && Wire.pairs == pairs + 2);
    Wire.short_reg = -1;
    for (int n = 131; n <= 215; ++n)
        tick(n);
    assert(!s.power.stop(millis()) && !Wire.off());
    auto good = s.servo_writes;
    Wire.nack = 0x4106;
    tick(216);
    tick(217);
    assert(s.servo_writes == good && Wire.off() && s.servo_errors >= 3);
    assert(!bus.hasServo() && !s.servo_ok);
    Wire.nack = -1;
    Wire.stuck = true;
    for (int n = 218; n <= 230; ++n)
        tick(n);
    assert(s.power.stop(millis()) && !s.power.valid && !s.motion.valid);
    Wire.stuck = false;
    tick(231);
    assert(Wire.off());
    for (int n = 232; n <= 319; ++n)
        tick(n);
    assert(bus.hasServo() && s.servo_ok && !Wire.off() && s.servo_writes > good);
}

// Die Batteriemessung im selben Task darf den 20-ms-Servotakt nicht strecken.
static void servo_rate() {
    Wire = MockWire{};
    SensorBus bus;
    bus.init();
    Wire.sample_ms = 1;
    uint32_t start = clock_ms;
    auto run = [&](int from, int to) {
        for (int n = from; n <= to; ++n) {
            clock_ms = start + 10 * n;
            if (n % 5 == 0)
                Wire.convert();
            bus.tick({}, 0);
        }
    };
    run(1, 100);
    Wire.pairs = 0;
    run(101, 200);
    assert(Wire.pairs == 50);
}

static void missing_monitor() {
    Wire = MockWire{};
    Wire.ina[0xff] = 0xffff;
    SensorBus bus;
    bus.init();
    assert(!bus.hasMonitor());
    for (int n = 0; n < 120; ++n) {
        clock_ms += 10;
        Wire.convert();
        const auto &s = bus.tick({}, 0);
        assert(s.power.stop(millis()) && !s.power.valid && Wire.off() && Wire.pairs == 0);
    }
}

static void events() {
    Event e;
    bool value = false;
    int calls = 0;
    auto send = [&](bool v) {
        ++calls;
        value = v;
        return calls != 2;
    };
    e.publish(0, false, 1000, send);
    e.publish(10, true, 1000, send); // Queue voll
    e.publish(20, false, 1000, send);
    assert(value && calls == 3);
    e.publish(30, false, 1000, send);
    e.publish(1029, false, 1000, send);
    assert(!value && calls == 4);
    e.publish(1030, false, 1000, send);
    assert(calls == 5);
}
// bus-off verwirft die TX-Queue: Ein dort wartender Stopp muss nach dem Neustart erneut raus.
static void stop_survives_bus_off() {
    drivers::TwaiCan can;
    Event edge;
    assert(can.init());
    auto cycle = [&](uint32_t now, bool cliff) {
        if (can.recover(now))
            edge.lost();
        edge.publish(now, cliff, timing::cliff_publish_period_ms,
                     [&](bool flag) { return can.sendCliff(flag); });
    };
    cycle(0, false);
    Twai.queue.clear(); // auf dem Bus uebertragen
    cycle(10, true);
    assert(Twai.queue.size() == 1 && Twai.queue[0].data[0] == 1);
    Twai.state = TWAI_STATE_BUS_OFF; // bevor der Stopp auf den Bus kam
    cycle(20, false);
    assert(Twai.state == TWAI_STATE_RECOVERING && Twai.queue.empty());
    Twai.state = TWAI_STATE_STOPPED;
    cycle(30, false);
    assert(Twai.queue.size() == 1 && Twai.queue[0].data[0] == 1); // Stopp nachgeholt
    cycle(40, false);
    assert(Twai.queue.size() == 2 && Twai.queue[1].data[0] == 0); // danach aktueller Zustand
    // Ohne wartenden Stopp geht nach dem Neustart sofort der aktuelle Zustand hinaus.
    Twai.state = TWAI_STATE_STOPPED;
    cycle(50, false);
    assert(Twai.queue.size() == 1 && Twai.queue[0].data[0] == 0);
}

static void heartbeat() {
    drivers::TwaiCan can;
    assert(can.init());
    mock_reset_reason = ESP_RST_TASK_WDT;
    can.sendHeartbeat(true, true, true, false, true, 1, 2, 3);
    const auto &msg = Twai.queue.back();
    assert(msg.identifier == 0x1F0 && msg.data_length_code == 8 && msg.data[0] == 0x97);
    assert(msg.data[2] == 1 && msg.data[4] == 2 && msg.data[6] == 3);
}

int main() {
    check_bus_recovery();
    check_yield();
    check_restart();
    check_reset_cause();
    check_usb();
    check_ros();
    stop_survives_bus_off();
    heartbeat();
    protection();
    test_drivers();
    integrated();
    servo_rate();
    missing_monitor();
    events();
}
