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
        Serial.rx.clear();
        phase_us = clock_us = 0;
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
           MicroRos.close == platformio_transport_close && MicroRos.read == amr::usb::read);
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

// Wartet wie Stream::timedRead mit millis(). Gegenprobe zu amr::usb::read.
inline size_t timed_read(uxrCustomTransport *, uint8_t *, size_t, int timeout, uint8_t *) {
    const auto now = [] {
        const uint32_t ms = millis();
        spend_us();
        return ms;
    };
    const uint32_t start = now();
    while (now() - start < static_cast<uint32_t>(timeout)) {
    }
    return 0;
}

// Rechnet wie recv_custom_msg und uxr_framing_read_transport im Client 2.4.2, wenn nichts
// eintrifft. Rueckgabe: Dauer in ms, hoechstens limit_ms.
inline uint32_t wait_for_agent(mock_read read, int timeout, uint32_t limit_ms) {
    const uint32_t start = clock_ms;
    uint8_t buf[5];
    while (timeout > 0 && clock_ms - start < limit_ms) {
        const int64_t before = uxr_millis();
        assert(read(&MicroRos.transport, buf, sizeof(buf), timeout, nullptr) == 0);
        timeout = std::max(0, timeout - static_cast<int>(uxr_millis() - before));
    }
    return clock_ms - start;
}

// Absturz vom 25.12.2026: Der Suchruf endet bei jedem Versatz der beiden Uhren nach seiner Grenze.
inline void check_usb_read_clocks() {
    int stuck = 0;
    for (uint32_t phase = 0; phase < 1000; ++phase) {
        for (uint32_t begin : {0u, 500u, 999u}) {
            UsbCheck usb;
            phase_us = phase;
            clock_us = begin;
            assert(wait_for_agent(MicroRos.read, 1000, 5000) <= 1001);
        }
        UsbCheck usb;
        phase_us = phase;
        clock_us = 500; // Restzeit 1 ms, Wechsel der zweiten Uhr schon vorbei
        stuck += wait_for_agent(timed_read, 1, 200) == 200;
    }
    assert(stuck > 0 && stuck < 10); // Gegenprobe: selten, aber dann ohne Ende
}

// Agent endet beim Verbindungsaufbau: 10 Versuche zu je 1 s, IDLE0 muss laufend drankommen.
inline void check_usb_read_idle() {
    UsbCheck usb;
    uint8_t buf[5];
    for (int attempt = 0; attempt < 10; ++attempt) {
        const uint32_t start = clock_ms, pauses = delay_calls;
        assert(MicroRos.read(&MicroRos.transport, buf, sizeof(buf), 1000, nullptr) == 0);
        assert(clock_ms - start >= 999 && clock_ms - start <= 1001);
        assert(delay_calls - pauses >= 980);
    }
}

inline void check_usb_read_data() {
    UsbCheck usb;
    uint8_t buf[8] = {};
    const auto arrive = [](uint32_t in_ms, std::initializer_list<uint8_t> bytes) {
        for (uint8_t byte : bytes)
            Serial.rx.push_back({clock_ms + in_ms, byte});
    };
    const auto read = [&](size_t len, int timeout) {
        return MicroRos.read(&MicroRos.transport, buf, len, timeout, nullptr);
    };
    uint32_t start = clock_ms;
    const uint32_t pauses = delay_calls;
    arrive(0, {1, 0x7E, 255, 0, 5, 6, 7});
    assert(read(5, 1000) == 5 && buf[0] == 1 && buf[2] == 255 && buf[4] == 5 && buf[5] == 0);
    assert(read(8, 0) == 2 && buf[0] == 6 && buf[1] == 7); // Zeitgrenze 0: nur, was da ist
    assert(read(8, 0) == 0 && clock_ms == start);
    arrive(3, {8}); // Antwort in zwei Teilen, ohne Pause abgewartet
    arrive(6, {9});
    assert(read(2, 150) == 2 && buf[0] == 8 && buf[1] == 9 && clock_ms - start == 6);
    assert(delay_calls == pauses);
    start = clock_ms;
    arrive(700, {10}); // spaete Antwort: hoechstens ein Tick mehr
    assert(read(1, 1000) == 1 && buf[0] == 10 && clock_ms - start <= 701);
    start = clock_ms;
    arrive(1, {11}); // unvollstaendig: Rest bis zur Zeitgrenze abwarten
    assert(read(2, 20) == 1 && buf[0] == 11 && clock_ms - start >= 19 && clock_ms - start <= 21);
}

inline void check_usb() {
    check_usb_read_clocks();
    check_usb_read_idle();
    check_usb_read_data();
    check_usb_normal();
    check_usb_jam();
    check_usb_host_silent();
    check_usb_late_host();
    check_usb_dead();
    check_usb_partial();
}
