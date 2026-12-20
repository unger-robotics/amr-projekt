#pragma once
#include "config_drive.h"

namespace amr::control {
struct Channel {
    bool seen = false, stop = false;
    uint32_t stamp = 0, trips = 0;
    void receive(bool value, uint32_t now) {
        if (value && !stop)
            ++trips;
        seen = true;
        stop = value;
        stamp = now;
    }
    bool fresh(uint32_t now, uint32_t timeout) const { return seen && now - stamp < timeout; }
};

struct DriveInput {
    Channel ros;
    uint32_t stamp = 0, sequence = 0;
    float tv = 0, tw = 0, limit = 100;
};

class DriveSafety {
    Channel battery, cliff;
    uint32_t blocked_sequence = 0, ros_trips = 0;
    bool stop_seen = false;
    uint32_t phase = 0;

  public:
    void receive(uint32_t id, uint8_t dlc, uint8_t code, uint32_t now) {
        if (id != can::id_battery_shutdown_rx && id != can::id_cliff_rx)
            return;
        // Nur ein gueltiger Ein-Byte-Frame mit Null darf freigeben.
        bool inhibit = dlc != 1 || code != 0;
        stop_seen |= inhibit;
        (id == can::id_battery_shutdown_rx ? battery : cliff).receive(inhibit, now);
    }

    bool batteryStop(const Channel &ros, uint32_t now) const {
        // Ein aktiver Stopp bleibt auf seinem eigenen Pfad verriegelt.
        return ros.stop || battery.stop ||
               !(ros.fresh(now, timing::battery_status_timeout_ms) ||
                 battery.fresh(now, timing::battery_status_timeout_ms));
    }
    bool inhibit(const DriveInput &cmd, uint32_t now) {
        // Auch kurz gesetzte ROS-Stopps zwischen zwei 10-ms-Zyklen erfassen.
        bool ros_trip = cmd.ros.trips != ros_trips;
        ros_trips = cmd.ros.trips;
        bool blocked = stop_seen || ros_trip || batteryStop(cmd.ros, now) || cliff.stop ||
                       (cliff.seen && !cliff.fresh(now, timing::cliff_timeout_ms)) ||
                       now - cmd.stamp > timing::failsafe_timeout_ms;
        stop_seen = false;
        if (blocked)
            blocked_sequence = cmd.sequence;
        return blocked || cmd.sequence == blocked_sequence;
    }
    bool pidDue() {
        phase = (phase + 1) % timing::pid_divider;
        return phase == 0;
    }
};
} // namespace amr::control
