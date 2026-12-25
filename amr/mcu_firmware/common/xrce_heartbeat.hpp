/**
 * @file xrce_heartbeat.hpp
 * @brief Gemeinsam fuer Drive- und Sensor-Node: Rueckfrage nach fehlenden Bestaetigungen auch dann
 *        senden, wenn laufend Nachrichten eintreffen.
 *
 * Der Micro-XRCE-DDS-Client 2.4.2 fragt nach 100 ms ohne Bestaetigung beim Agenten nach. Er
 * verschiebt diesen Zeitpunkt aber mit jeder empfangenen Nachricht. Kommt etwas oefter als alle
 * 100 ms (/odom am Sensor-Node, /cmd_vel am Drive-Node), fragt er nie. Eine einzige verlorene
 * Nachricht haelt rcl_publish dann bis zur Zeitgrenze auf. Sind alle vier Sendebloecke
 * unbestaetigt, bleibt der Knoten auf ROS stumm.
 *
 * Der Linker leitet den Aufruf hierher um (platformio.ini: -Wl,--wrap=...).
 */
#pragma once

#include <cstdint>
#include <uxr/client/core/session/stream/output_reliable_stream.h>

extern "C" {
bool __real_uxr_update_output_stream_heartbeat_timestamp(uxrOutputReliableStream *stream,
                                                         int64_t now);

/** Rueckgabe true: Der Client sendet jetzt eine Rueckfrage. */
__attribute__((used)) inline bool
__wrap_uxr_update_output_stream_heartbeat_timestamp(uxrOutputReliableStream *stream, int64_t now) {
    const bool running = stream->next_heartbeat_tries != 0; // 0 nach jeder Bestaetigung
    const int64_t due = stream->next_heartbeat_timestamp;
    const bool ask = __real_uxr_update_output_stream_heartbeat_timestamp(stream, now);
    if (running && !ask)
        stream->next_heartbeat_timestamp = due;
    return ask;
}
}

namespace amr::ros {

/**
 * In setup() aufrufen. Fehlt die Linker-Option oder aendert sich der Name in der Bibliothek, bricht
 * der Build hier ab. Ohne diesen Bezug entfiele die Umleitung ohne Meldung.
 */
inline void linkHeartbeat() {
    bool (*volatile real)(uxrOutputReliableStream *, int64_t) =
        __real_uxr_update_output_stream_heartbeat_timestamp;
    (void)real;
}

} // namespace amr::ros
