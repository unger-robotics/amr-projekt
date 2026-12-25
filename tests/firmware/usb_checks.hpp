#pragma once
#include "usb_transport.hpp"
#include <cassert>
#include <vector>

// Gilt fuer beide Knoten: echter Sendeweg, nachgebildeter Treiber. Aufruf wie durch micro-ROS.
struct UsbCheck {
    std::vector<uint8_t> expected;
    uint8_t next = 0;

    explicit UsbCheck(uint32_t jams = 0) {
        Usb = {};
        Usb.clock = clock_ms;
        Serial.calls = 0;
        amr::usb::jams_cleared = jams;
        amr::usb::begin(Serial);
    }
    std::vector<uint8_t> data(size_t size) {
        std::vector<uint8_t> bytes(size);
        for (auto &b : bytes)
            b = next++;
        expected.insert(expected.end(), bytes.begin(), bytes.end());
        return bytes;
    }
    size_t send(size_t size) {
        const auto bytes = data(size);
        uint8_t error = 0;
        return MicroRos.write(&MicroRos.transport, bytes.data(), size, &error);
    }
    bool arrived() const { return Usb.host == expected; }
    static void wait(uint32_t ms) {
        delay(ms);
        Usb.sync();
    }
    // Speicherabzug vom 24.12.2026: 218 Byte im Puffer, FIFO frei, Semaphore 0, Interrupt aus.
    void jam(bool pending) {
        const auto rest = data(218);
        Usb.ring.assign(rest.begin(), rest.end());
        Usb.tx_sem = Usb.ena = false;
        Usb.pending = pending;
    }
};

inline void check_usb_normal() {
    UsbCheck usb;
    assert(MicroRos.framing && MicroRos.open == platformio_transport_open &&
           MicroRos.close == platformio_transport_close &&
           MicroRos.read == platformio_transport_read);
    for (int message = 0; message < 200; ++message) { // /odom, 724 Byte in 42-Byte-Stuecken
        const uint32_t start = clock_ms;
        for (size_t left = 724; left > 0; left -= std::min<size_t>(left, 42))
            assert(usb.send(std::min<size_t>(left, 42)) == std::min<size_t>(left, 42));
        assert(clock_ms - start <= 5);
        usb.wait(50);
    }
    assert(usb.arrived() && amr::usb::jams_cleared == 0 && Serial.calls == 200 * 18);
}

inline void check_usb_jam() {
    { // Gegenprobe: Ohne die Korrektur bleibt der Treiber fuer immer stumm.
        UsbCheck usb;
        usb.jam(true);
        for (int n = 0; n < 1000; ++n) {
            assert(Serial.write(usb.expected.data(), 42) == 0);
            usb.wait(50);
        }
        assert(Usb.host.empty() && Usb.ring.size() == 218);
    }
    for (bool pending : {true, false}) { // Ereignis steht noch an (Abzug) oder ist quittiert
        UsbCheck usb(7);
        usb.jam(pending);
        const uint32_t start = clock_ms;
        assert(usb.send(42) == 42 && clock_ms - start <= 5);
        assert(amr::usb::jams_cleared == 8);
        for (int n = 0; n < 100; ++n) {
            assert(usb.send(42) == 42);
            usb.wait(5);
        }
        assert(usb.arrived() && amr::usb::jams_cleared == 8); // nichts verloren oder doppelt
    }
}

// Stack beendet: Der Host holt nichts ab. Die Wartezeit bleibt bei der Zeitgrenze des Treibers.
inline void check_usb_host_silent() {
    UsbCheck usb;
    Usb.host_reads = false;
    uint32_t longest = 0;
    for (int n = 0; n < 100; ++n) {
        const uint32_t start = clock_ms;
        usb.send(42);
        longest = std::max(longest, clock_ms - start);
    }
    assert(longest >= 50 && longest <= 51 && Serial.calls == 100);
    assert(amr::usb::jams_cleared == 0);
    Usb.host_reads = true; // Agent wieder da
    usb.wait(50);
    Usb.host.clear();
    usb.expected.clear();
    assert(usb.send(42) == 42);
    usb.wait(50);
    assert(usb.arrived());
}

// Interrupt aus, FIFO noch belegt: Sobald der Host abholt, laeuft der Puffer ohne neue Sendung
// leer.
inline void check_usb_late_host() {
    UsbCheck usb;
    usb.jam(false);
    Usb.busy = true;
    Usb.host_reads = false;
    usb.expected.resize(218);
    const std::vector<uint8_t> bytes(42);
    assert(MicroRos.write(&MicroRos.transport, bytes.data(), bytes.size(), nullptr) == 0);
    assert(Serial.calls == 1);
    Usb.host_reads = true;
    usb.wait(5);
    assert(usb.arrived());
}

// Laesst sich die Verklemmung nicht loesen, endet der Aufruf trotzdem bald.
inline void check_usb_dead() {
    UsbCheck usb;
    usb.jam(true);
    Usb.isr_dead = true;
    const uint32_t start = clock_ms;
    assert(usb.send(42) == 0 && clock_ms - start <= 160);
    assert(Serial.calls <= 3 && amr::usb::jams_cleared == 0);
}

// Nimmt der Treiber nur einen Teil an, folgt genau der Rest.
inline void check_usb_partial() {
    struct : Stream {
        std::vector<uint8_t> bytes;
        size_t write(const uint8_t *data, size_t size) override {
            const size_t taken = bytes.empty() ? 38 : size;
            bytes.insert(bytes.end(), data, data + taken);
            return taken;
        }
    } port;
    UsbCheck usb;
    MicroRos.transport.args = static_cast<Stream *>(&port);
    assert(usb.send(42) == 42 && port.bytes == usb.expected);
    assert(amr::usb::jams_cleared == 1);
}

inline void check_usb() {
    check_usb_normal();
    check_usb_jam();
    check_usb_host_silent();
    check_usb_late_host();
    check_usb_dead();
    check_usb_partial();
}
