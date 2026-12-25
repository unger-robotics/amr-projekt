#pragma once
#include "Wire.h" // virtuelle Uhr: millis(), delay()
#include <algorithm>
#include <cstddef>
#include <deque>
#include <vector>

// Nachbildung von HWCDC (Arduino-Core 2.0.17), FreeRTOS-Ringpuffer und USB-Baustein. Verzweigungen
// und Reihenfolge wie im Original, damit eine Verklemmung aus demselben Grund entsteht und bleibt.
struct MockUsb {
    static constexpr size_t ring_size = 256, packet = 64;
    std::deque<uint8_t> ring;
    std::vector<uint8_t> fifo, host;
    bool tx_sem = true;               // Semaphore "Platz frei" des Ringpuffers
    bool pending = false, ena = true; // Ereignis IN_EMPTY und seine Freigabe
    bool busy = false;                // FIFO an den Host uebergeben, noch nicht abgeholt
    bool host_reads = true;           // Agent hat den Port geoeffnet
    bool isr_dead = false;            // Ausfall, den kein Schreibversuch behebt
    bool connected = true, running = false;
    uint32_t timeout_ms = 50, clock = 0; // Serial.setTxTimeoutMs(50) in beiden Knoten

    void isr() {
        connected = true;
        if (busy) {
            pending = false;
            return;
        }
        ena = false;
        if (ring.empty())
            return; // Ereignis bleibt stehen
        pending = false;
        const size_t n = std::min(packet, ring.size());
        fifo.assign(ring.begin(), ring.begin() + n);
        ring.erase(ring.begin(), ring.begin() + n);
        busy = tx_sem = ena = true;
    }
    void interrupts() {
        while (pending && ena && !isr_dead)
            isr();
    }
    // Der Host holt je Millisekunde bis zu 16 Pakete ab, erst dabei entsteht das Ereignis.
    void sync() {
        interrupts();
        for (; clock != clock_ms; ++clock) {
            for (int n = 0; n < 16 && busy && host_reads; ++n) {
                host.insert(host.end(), fifo.begin(), fifo.end());
                fifo.clear();
                busy = false;
                pending = true;
                interrupts();
            }
        }
    }
    void flush() {
        sync();
        busy = true;
    }
    void enable() {
        sync();
        ena = true;
        interrupts();
    }
    // xRingbufferSend: Passt es nicht, bleibt die Semaphore genommen, bis die ISR Platz schafft.
    bool send(const uint8_t *data, size_t size, uint32_t ticks) {
        for (;; --ticks, ++clock_ms) {
            sync();
            if (tx_sem) {
                const size_t space = ring_size - ring.size();
                tx_sem = space > 0 && size <= space;
                if (tx_sem) {
                    ring.insert(ring.end(), data, data + size);
                    return true;
                }
            }
            if (ticks == 0)
                return false;
        }
    }
    bool isConnected() {
        if (connected) {
            running = false;
            return true;
        }
        if (!running)
            enable();
        flush();
        running = true;
        return false;
    }
    // Ohne Verbindung: aeltestes verwerfen, neues behalten
    void overwrite(const uint8_t *data, size_t size) {
        sync();
        while (ring_size - ring.size() < size) {
            ring.pop_front();
            tx_sem = true;
        }
        if (send(data, size, 0))
            flush();
    }
    size_t write(const uint8_t *data, size_t size) {
        if (!isConnected()) {
            overwrite(data, size);
            return size;
        }
        size_t space = std::min(ring_size - ring.size(), size), left = size, done = 0;
        if (space > 0 && !send(data, space, 0))
            return 0; // Interrupt bleibt, wie er ist: Hier entsteht die Verklemmung.
        left -= space;
        done += space;
        flush();
        enable();
        while (connected && left) {
            space = std::min(ring_size - ring.size(), left);
            if (!send(data + done, space, timeout_ms)) {
                size = done;
                break;
            }
            done += space;
            left -= space;
            flush();
            enable();
            if (space == 0)
                ++clock_ms;
        }
        if (left && busy) {
            connected = false;
            overwrite(data + done, left);
        }
        return size;
    }
};
inline MockUsb Usb;

struct Stream {
    virtual ~Stream() = default;
    virtual size_t write(const uint8_t *data, size_t size) = 0;
    virtual int read() { return -1; }
};
struct HWCDC : Stream {
    struct Arrival {
        uint32_t ms;
        uint8_t byte;
    };
    std::deque<Arrival> rx; // vom Agenten, nach Ankunft geordnet
    int calls = 0;
    int read() override {
        if (rx.empty() || rx.front().ms > clock_ms)
            return -1;
        const uint8_t byte = rx.front().byte;
        rx.pop_front();
        return byte;
    }
    size_t write(const uint8_t *data, size_t size) override {
        ++calls;
        return Usb.write(data, size);
    }
};
inline HWCDC Serial;
