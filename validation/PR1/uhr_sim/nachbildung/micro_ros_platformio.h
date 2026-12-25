#pragma once
extern "C" {
#include <uxr/client/profile/transport/custom/custom_transport.h>
}
inline bool platformio_transport_open(uxrCustomTransport *) { return true; }
inline bool platformio_transport_close(uxrCustomTransport *) { return true; }
inline void rmw_uros_set_custom_transport(bool, void *, open_custom_func, close_custom_func,
                                          write_custom_func, read_custom_func) {}
