#pragma once
#include "amr_vehicle.h"
#include <driver/twai.h>
#include <gtest/gtest.h>

// Letzten Rahmen der Firmware mit dem C-Code aus der DBC lesen. Kennung und Laenge muessen passen.
template <typename Message>
Message sentFrame(uint32_t id, uint8_t length, int (*unpack)(Message *, const uint8_t *, size_t)) {
    Message message{};
    if (Twai.queue.empty()) {
        ADD_FAILURE() << "kein Rahmen gesendet";
        return message;
    }
    const twai_message_t &frame = Twai.queue.back();
    EXPECT_EQ(frame.identifier, id);
    EXPECT_EQ(frame.data_length_code, length);
    EXPECT_EQ(frame.extd, 0);
    EXPECT_EQ(unpack(&message, frame.data, frame.data_length_code), 0);
    return message;
}

// SENT(sensor_range, SENSOR_RANGE): Name in amr_vehicle.h klein und gross
#define SENT(name, NAME)                                                                           \
    sentFrame<amr_vehicle_##name##_t>(AMR_VEHICLE_##NAME##_FRAME_ID, AMR_VEHICLE_##NAME##_LENGTH,  \
                                      amr_vehicle_##name##_unpack)
