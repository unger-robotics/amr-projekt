#pragma once
// Nur so viel Arduino, wie amr/mcu_firmware/common/usb_transport.hpp braucht.
#include <cstddef>
#include <cstdint>
struct Stream {
    virtual ~Stream() = default;
    virtual size_t write(const uint8_t *, size_t n) { return n; }
    virtual int read() { return -1; } // Agent antwortet nicht
};
struct HWCDC : Stream {};
void delay(uint32_t ms);
