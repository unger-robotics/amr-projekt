#pragma once
#define USB_SERIAL_JTAG_INTR_SERIAL_IN_EMPTY 8
inline bool usb_serial_jtag_ll_txfifo_writable() { return true; }
inline void usb_serial_jtag_ll_txfifo_flush() {}
inline void usb_serial_jtag_ll_ena_intr_mask(int) {}
