#pragma once
#include "HWCDC.h"

enum { USB_SERIAL_JTAG_INTR_SERIAL_IN_EMPTY = 1 << 3 };
inline int usb_serial_jtag_ll_txfifo_writable() {
    Usb.sync();
    return !Usb.busy;
}
inline void usb_serial_jtag_ll_txfifo_flush() {
    Usb.flush();
}
inline void usb_serial_jtag_ll_ena_intr_mask(uint32_t mask) {
    assert(mask == USB_SERIAL_JTAG_INTR_SERIAL_IN_EMPTY);
    Usb.enable();
}
