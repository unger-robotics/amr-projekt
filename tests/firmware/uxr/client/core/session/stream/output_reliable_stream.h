#pragma once
#include <cstdint>

struct uxrOutputReliableStream {
    uint16_t last_sent = 0, last_acknown = 0;
    int64_t next_heartbeat_timestamp = INT64_MAX;
    uint8_t next_heartbeat_tries = 0;
};

// Micro-XRCE-DDS-Client 2.4.2, output_reliable_stream.c, unveraendert bis auf den Namen und den
// Vergleich der Folgenummern.
extern "C" inline bool
__real_uxr_update_output_stream_heartbeat_timestamp(uxrOutputReliableStream *stream,
                                                    int64_t current_timestamp) {
    bool must_confirm = false;
    if (stream->last_acknown != stream->last_sent) {
        if (0 == stream->next_heartbeat_tries) {
            stream->next_heartbeat_tries = 1;
        } else if (current_timestamp >= stream->next_heartbeat_timestamp) {
            stream->next_heartbeat_tries++;
            must_confirm = true;
        }
        stream->next_heartbeat_timestamp = current_timestamp + 100;
    } else {
        stream->next_heartbeat_timestamp = INT64_MAX;
    }
    return must_confirm;
}
