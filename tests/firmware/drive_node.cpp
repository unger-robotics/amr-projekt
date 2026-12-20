#include "drive_safety.hpp"
#include <cassert>

using namespace amr;
int main() {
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
