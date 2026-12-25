#pragma once
#include <cstddef>
#include <cstdint>

struct uxrCustomTransport {
    void *args;
};
using mock_open = bool (*)(uxrCustomTransport *);
using mock_write = size_t (*)(uxrCustomTransport *, const uint8_t *, size_t, uint8_t *);
using mock_read = size_t (*)(uxrCustomTransport *, uint8_t *, size_t, int, uint8_t *);
inline struct {
    bool framing = false;
    uxrCustomTransport transport{};
    mock_open open = nullptr, close = nullptr;
    mock_write write = nullptr;
    mock_read read = nullptr;
} MicroRos;

inline bool platformio_transport_open(uxrCustomTransport *) {
    return true;
}
inline bool platformio_transport_close(uxrCustomTransport *) {
    return true;
}
inline size_t platformio_transport_read(uxrCustomTransport *, uint8_t *, size_t, int, uint8_t *) {
    return 0;
}
inline int rmw_uros_set_custom_transport(bool framing, void *args, mock_open open, mock_open close,
                                         mock_write write, mock_read read) {
    MicroRos.framing = framing;
    MicroRos.transport.args = args;
    MicroRos.open = open;
    MicroRos.close = close;
    MicroRos.write = write;
    MicroRos.read = read;
    return 0;
}
