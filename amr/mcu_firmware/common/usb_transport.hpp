/**
 * @file usb_transport.hpp
 * @brief Gemeinsam fuer Drive- und Sensor-Node: micro-ROS ueber USB. Senden erkennt und loest eine
 *        Verklemmung des Treibers HWCDC, Lesen endet sicher und gibt Kern 0 frei.
 *
 * Anlass fuer write(): Dauerlauf 24.12.2026 (planung/testanleitung_pr1_100hz.md, Schritt 3). /odom
 * blieb nach 485 s aus, waehrend Regelung und CAN weiterliefen. Der Sendepuffer war mit 218 von 256
 * Byte belegt, die USB-FIFO frei, der Sende-Interrupt aber abgeschaltet. HWCDC::write() im
 * Arduino-Core 2.0.17 schaltet ihn nach einem gescheiterten Schreibversuch nicht wieder ein: Ohne
 * Interrupt wird kein Platz frei, ohne Platz scheitert jeder weitere Versuch.
 *
 * Anlass fuer read(): Watchdog-Neustarts beider Knoten am 25.12.2026 (Schritt 5, s5c_2).
 * platformio_transport_read wartet mit Stream::timedRead nach millis(), der XRCE-Client rechnet die
 * Wartezeit mit clock_gettime ab. Liegt dessen Millisekundenwechsel in der Luecke zwischen zwei
 * Leseversuchen, zaehlt jeder Versuch 0 ms: Die Restzeit von 1 ms lief im Suchruf nie ab.
 */
#pragma once

#include <Arduino.h>
#include <cstddef>
#include <cstdint>
#include <hal/usb_serial_jtag_ll.h>
#include <micro_ros_platformio.h>
#include <uxr/client/util/time.h>

namespace amr::usb {

inline constexpr int write_attempts = 3;
inline constexpr uint32_t retry_pause_ms = 2; // mindestens ein voller Tick fuer das USB-Paket

/** So lange liest read() ohne Pause. Antworten im Normalbetrieb kommen frueher. */
inline constexpr int64_t busy_read_ms = 10;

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

/**
 * Ersetzt platformio_transport_read. Rueckgabe: gelesene Bytes, weniger als len erst nach Ablauf
 * der Zeitgrenze.
 *
 * Gewartet wird mit der Uhr, mit der der Client abrechnet. Er zieht deshalb immer mindestens
 * die ganze Zeitgrenze ab. Die Pause laesst IDLE0 laufen: Beim Verbindungsaufbau wartet der Client
 * bis zu 10 x 1 s, der Task-Watchdog greift nach 5 s.
 */
inline size_t read(uxrCustomTransport *transport, uint8_t *buf, size_t len, int timeout,
                   uint8_t *) {
    auto *port = static_cast<Stream *>(transport->args);
    const int64_t start = uxr_millis();
    size_t count = 0;
    while (true) {
        for (int c; count < len && (c = port->read()) >= 0;)
            buf[count++] = static_cast<uint8_t>(c);
        const int64_t waited = uxr_millis() - start;
        if (count == len || waited >= timeout)
            return count;
        if (waited >= busy_read_ms)
            delay(1);
    }
}

/** Statt set_microros_serial_transports(). Der Typ HWCDC sichert, dass die Register passen. */
inline void begin(HWCDC &port) {
    rmw_uros_set_custom_transport(true, static_cast<Stream *>(&port), platformio_transport_open,
                                  platformio_transport_close, write, read);
}

} // namespace amr::usb
