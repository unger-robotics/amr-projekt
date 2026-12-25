#pragma once
#include "ros_topics.hpp"
#include "xrce_heartbeat.hpp"
#include <cassert>
#include <vector>

// Gilt fuer beide Knoten: echte Header, nachgebildete Bibliothek.
inline void check_advertise() {
    rcl_node_t node;
    rosidl_message_type_support_t type;
    rcl_publisher_t pub;
    assert(amr::ros::advertise(&pub, &node, &type, "cliff") == RCL_RET_OK);
    assert(pub.rmw.session_timeout == 150);
    Rclc.result = RCL_RET_ERROR; // Fehler muss setup() erreichen
    rcl_subscription_t sub;
    assert(amr::ros::advertise(&pub, &node, &type, "cliff") == RCL_RET_ERROR);
    assert(amr::ros::subscribeLatest(&sub, &node, &type, "odom") == RCL_RET_ERROR);
    Rclc.result = RCL_RET_OK;
}

// Servotest vom 25.12.2026: Der Knoten holt 1 s lang nichts ab, /odom kommt weiter mit 20 Hz,
// /servo_cmd und /hardware_cmd treffen gegen Ende ein.
inline void check_receive_buffers() {
    rcl_node_t node;
    rosidl_message_type_support_t type;
    rcl_subscription_t odom, servo, hardware;
    auto pause = [&] {
        Rclc.buffers.clear();
        for (int n = 0; n < 20; ++n) {
            Rclc.receive(odom, n);
            if (n == 15)
                Rclc.receive(servo, 120);
            if (n == 16)
                Rclc.receive(hardware, 10);
            if (n == 17)
                Rclc.receive(servo, 90);
        }
    };
    // Gegenprobe mit der Vorgabe der Bibliothek: Befehle weg, /odom veraltet.
    for (auto *sub : {&odom, &servo, &hardware})
        rclc_subscription_init(sub, &node, &type, "", &rmw_qos_profile_default);
    pause();
    assert(!Rclc.take(servo) && !Rclc.take(hardware) && Rclc.take(odom) == 0);

    for (auto *sub : {&odom, &servo, &hardware}) {
        assert(amr::ros::subscribeLatest(sub, &node, &type, "") == RCL_RET_OK);
        assert(sub->qos.reliable);
    }
    pause();
    assert(Rclc.take(odom) == 19 && Rclc.take(servo) == 90 && Rclc.take(hardware) == 10);
    assert(!Rclc.take(odom) && !Rclc.take(servo) && !Rclc.take(hardware)); // nichts Altes dahinter
}

// Zeitpunkte der Rueckfragen, wenn alle period ms eine Nachricht eintrifft.
template <class Update>
std::vector<int64_t> asked(uxrOutputReliableStream &stream, int64_t start, int period,
                           Update update) {
    std::vector<int64_t> times;
    for (int64_t t = 0; t <= 1000; t += period)
        if (update(&stream, start + t))
            times.push_back(t);
    return times;
}

inline void check_heartbeat() {
    constexpr auto real = __real_uxr_update_output_stream_heartbeat_timestamp;
    constexpr auto wrap = __wrap_uxr_update_output_stream_heartbeat_timestamp;
    {
        uxrOutputReliableStream stream; // Gegenprobe: /odom mit 20 Hz unterdrueckt jede Rueckfrage
        stream.last_sent = 1;
        assert(asked(stream, 5000, 50, real).empty());
    }
    for (int period : {1, 7, 50, 99}) {
        uxrOutputReliableStream stream;
        assert(!wrap(&stream, 5000) &&
               stream.next_heartbeat_timestamp == INT64_MAX); // nichts offen
        stream.last_sent = 1;
        const auto times = asked(stream, 5000, period, wrap);
        assert(times.size() >= 5 && times.size() <= 10);
        for (size_t n = 0; n < times.size(); ++n) { // alle 100 ms, hoechstens eine Periode spaeter
            const auto gap = times[n] - (n ? times[n - 1] : 0);
            assert(gap >= 100 && gap < 100 + period);
        }
        // Bestaetigt: Ruhe. Die naechste Nachricht bekommt wieder volle 100 ms.
        stream.last_acknown = 1;
        stream.next_heartbeat_tries = 0;
        assert(asked(stream, 7000, period, wrap).empty());
        stream.last_sent = 2;
        assert(!wrap(&stream, 9000) && !wrap(&stream, 9099) && wrap(&stream, 9100));
    }
}

inline void check_ros() {
    amr::ros::linkHeartbeat();
    check_advertise();
    check_receive_buffers();
    check_heartbeat();
}
