#include "drive_safety.hpp"
#include "health_checks.hpp"
#include "ros_checks.hpp"
#include "usb_checks.hpp"
#include <cassert>

using namespace amr;

// Fall vom 24.12.2026: bus-off waehrend der Fahrt. Sperren, wieder anlaufen, aber erst mit
// einem neuen Fahrbefehl weiterfahren.
static void bus_off_while_driving() {
    drivers::TwaiCan can;
    control::DriveSafety guard;
    control::DriveInput cmd;
    assert(can.init());
    uint32_t restarted = 0;
    auto cycle = [&](uint32_t now, bool new_command) {
        if (can.recover(now))
            restarted = now;
        if (Twai.state == TWAI_STATE_RUNNING && now % 50 == 0) {
            guard.receive(can::id_cliff_rx, 1, 0, now);
            guard.receive(can::id_battery_shutdown_rx, 1, 0, now);
        }
        cmd.stamp = now;
        cmd.sequence += new_command;
        return guard.inhibit(cmd, now);
    };
    for (uint32_t t = 0; t <= 1000; t += 10)
        cycle(t, true);
    assert(!cycle(1010, true));
    Twai.state = TWAI_STATE_BUS_OFF;
    for (uint32_t t = 1020; t < 1500; t += 10) // Stoerung haelt den Wiederanlauf auf
        assert(cycle(t, true) == (t >= 1000 + timing::cliff_timeout_ms));
    Twai.state = TWAI_STATE_STOPPED;
    assert(cycle(1500, false) && restarted == 1500);
    for (uint32_t t = 1510; t < 1700; t += 10)
        assert(cycle(t, false)); // alter Befehl bleibt gesperrt
    assert(!cycle(1700, true));
}

static void heartbeat() {
    drivers::TwaiCan can;
    assert(can.init());
    mock_reset_reason = ESP_RST_BROWNOUT;
    can.sendHeartbeat(true, true, false, false, true, true);
    const auto &msg = Twai.queue.back();
    assert(msg.identifier == 0x2F0 && msg.data_length_code == 2 && msg.data[0] == (0x33 | 0xC0));
}

int main() {
    check_bus_recovery();
    check_yield();
    check_restart();
    check_reset_cause();
    check_usb();
    check_ros();
    bus_off_while_driving();
    heartbeat();
    static_assert(timing::base_period_ms == 10 && timing::control_loop_period_ms == 20);
    control::DriveInput cmd;
    control::DriveSafety guard;
    cmd.sequence = 1;
    assert(guard.inhibit(cmd, 0)); // Keine Batterie-Freigabe
    cmd.ros.receive(false, 0);
    assert(guard.inhibit(cmd, 0)); // Kein Wiederanlauf mit altem Befehl
    ++cmd.sequence;
    assert(!guard.inhibit(cmd, 0));
    int pid = 0;
    for (int tick = 0; tick < 100; ++tick) {
        if (tick == 2)
            guard.receive(0x141, 1, 1, 20);
        if (tick == 3)
            guard.receive(0x141, 1, 0, 30);
        cmd.stamp = 10 * tick;
        ++cmd.sequence;
        bool inhibit = guard.inhibit(cmd, 10 * tick);
        bool due = guard.pidDue();
        assert(inhibit == (tick == 2));
        if (tick == 2)
            assert(!due); // Stopp auch zwischen Regelzyklen
        pid += due;
    }
    assert(pid == 50);
    cmd.stamp = 1000;
    guard.receive(0x120, 1, 0, 1000);
    assert(!guard.inhibit(cmd, 1199));
    assert(guard.inhibit(cmd, 1200)); // Ausfall nach erstem Kantenframe
    guard.receive(0x120, 1, 0, 1201);
    ++cmd.sequence;
    assert(!guard.inhibit(cmd, 1201));
    guard.receive(0x120, 1, 1, 1210);
    guard.receive(0x120, 1, 0, 1210);
    assert(guard.inhibit(cmd, 1210)); // beide im selben Empfangszyklus
    guard.receive(0x141, 0, 0, 1220);
    ++cmd.sequence;
    assert(guard.inhibit(cmd, 1220));
    guard.receive(0x141, 1, 2, 1230);
    assert(guard.inhibit(cmd, 1230));
    guard.receive(0x141, 1, 0, 1240);
    cmd.ros.receive(true, 1240);
    ++cmd.sequence;
    assert(guard.inhibit(cmd, 1240)); // CAN kann ROS-Stopp nicht loeschen
    cmd.ros.receive(false, 1241);
    ++cmd.sequence;
    assert(!guard.inhibit(cmd, 1242));
    cmd.ros.receive(true, 1243);
    cmd.ros.receive(false, 1244);
    assert(guard.inhibit(cmd, 1250));
    assert(guard.inhibit(cmd, 1260));
    ++cmd.sequence;
    assert(!guard.inhibit(cmd, 1270));
    control::DriveSafety direct;
    cmd = {};
    cmd.sequence = 1;
    direct.receive(0x141, 1, 0, 0);
    assert(!direct.inhibit(cmd, 500));
    assert(direct.inhibit(cmd, 501));
    ++cmd.sequence;
    cmd.stamp = 1499;
    assert(!direct.inhibit(cmd, 1499));
    assert(direct.inhibit(cmd, 1500));
    cmd.stamp = UINT32_MAX - 10;
    ++cmd.sequence;
    direct.receive(0x141, 1, 0, cmd.stamp);
    assert(!direct.inhibit(cmd, 5));
}
