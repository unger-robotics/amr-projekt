#pragma once
#include "xrce_heartbeat.hpp"
#include <cassert>
#include <vector>

// Gilt fuer beide Knoten: echte Header, nachgebildete Bibliothek.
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
    check_heartbeat();
}
