/**
 * @file usb_transport.hpp
 * @brief Gemeinsam fuer Drive- und Sensor-Node: micro-ROS-Sendeweg ueber USB, der eine
 *        Verklemmung des Treibers HWCDC erkennt und selbst loest.
 *
 * Anlass: Dauerlauf 24.12.2026 (planung/testanleitung_pr1_100hz.md, Schritt 3). /odom blieb nach
 * 485 s aus, waehrend Regelung und CAN weiterliefen. Der Sendepuffer war mit 218 von 256 Byte
 * belegt, die USB-FIFO frei, der Sende-Interrupt aber abgeschaltet. HWCDC::write() im Arduino-Core
 * 2.0.17 schaltet ihn nach einem gescheiterten Schreibversuch nicht wieder ein: Ohne Interrupt wird
 * kein Platz frei, ohne Platz scheitert jeder weitere Versuch.
 */
#pragma once

#include <Arduino.h>
#include <cstddef>
#include <cstdint>
#include <hal/usb_serial_jtag_ll.h>
#include <micro_ros_platformio.h>

namespace amr::usb {

inline constexpr int write_attempts = 3;
inline constexpr uint32_t retry_pause_ms = 2; // mindestens ein voller Tick fuer das USB-Paket

/** Geloeste Verklemmungen seit dem Start. Nur im RAM, per JTAG lesbar. */
inline volatile uint32_t jams_cleared = 0;

/**
 * Ersetzt platformio_transport_write. Rueckgabe: angenommene Bytes.
 *
 * Verklemmt heisst: Die FIFO ist frei, der Treiber nimmt trotzdem nicht alles an. Liest nur der
 * Host nicht (Agent beendet), ist die FIFO belegt. Dann wird nicht wiederholt, sonst wartete jede
 * Sendung ein Mehrfaches der eingestellten Zeitgrenze.
 */
inline size_t write(uxrCustomTransport *transport, const uint8_t *buf, size_t len, uint8_t *) {
    auto *port = static_cast<Stream *>(transport->args);
    size_t sent = port->write(buf, len);
    const bool complete = sent >= len;
    for (int n = 1; n < write_attempts && sent < len && usb_serial_jtag_ll_txfifo_writable(); ++n) {
        // Das leere Paket loest das Ereignis auch dann neu aus, wenn es schon quittiert war.
        usb_serial_jtag_ll_txfifo_flush();
        usb_serial_jtag_ll_ena_intr_mask(USB_SERIAL_JTAG_INTR_SERIAL_IN_EMPTY);
        delay(retry_pause_ms);
        sent += port->write(buf + sent, len - sent);
    }
    if (!complete && sent >= len)
        jams_cleared = jams_cleared + 1;
    // Nach jeder Sendung, auch nach einer gescheiterten: Ohne Daten schaltet die ISR selbst ab.
    usb_serial_jtag_ll_ena_intr_mask(USB_SERIAL_JTAG_INTR_SERIAL_IN_EMPTY);
    return sent;
}

/** Statt set_microros_serial_transports(). Der Typ HWCDC sichert, dass die Register passen. */
inline void begin(HWCDC &port) {
    rmw_uros_set_custom_transport(true, static_cast<Stream *>(&port), platformio_transport_open,
                                  platformio_transport_close, write, platformio_transport_read);
}

} // namespace amr::usb
