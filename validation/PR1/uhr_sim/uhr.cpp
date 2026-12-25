// Knoten ohne Agent, zwei Uhren, deren Millisekundenwechsel um die Phase b versetzt sind.
// Originalquelltext von Micro-XRCE-DDS-Client 2.4.2: Suchruf (1 s) und Verbindungsaufbau (10 x 1 s).
// "alt" liest wie platformio_transport_read, "neu" ist amr::usb::read aus der Firmware.
// Zeit in ns, rein rechnerisch. Ein Uhrenaufruf dauert "kosten", abgelesen wird in der Mitte.
#include "usb_transport.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
extern "C" {
#include <uxr/client/client.h>
#include <uxr/client/util/ping.h>
}

static int64_t t, b, kosten, pause, laengste; // laengste Zeit ohne Pause fuer IDLE0
struct Watchdog {};

static void takt() {
    t += kosten / 2;
    laengste = std::max(laengste, t - pause);
    if (t - pause > 5000000000LL) // Task-Watchdog von Kern 0
        throw Watchdog{};
}
static int64_t millis_() { // esp_timer
    takt();
    int64_t v = t / 1000000;
    takt();
    return v;
}
extern "C" int64_t uxr_nanos() { // clock_gettime, Millisekundenwechsel bei Phase b
    takt();
    int64_t v = t + 1000000 - b;
    takt();
    return v;
}
extern "C" int64_t uxr_millis() { return uxr_nanos() / 1000000; }
void delay(uint32_t ms) { // vTaskDelay endet mit einem Tick
    t = (t / 1000000 + ms) * 1000000;
    pause = t;
}
static size_t alt_read(uxrCustomTransport *, uint8_t *, size_t, int timeout, uint8_t *) {
    int64_t s = millis_(); // Stream::timedRead, wenn nichts ankommt
    while (millis_() - s < timeout) {
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 4)
        return 2;
    const bool neu = !strcmp(argv[1], "neu"), ping = !strcmp(argv[2], "suchruf");
    kosten = atoll(argv[3]);
    HWCDC port;
    int n = 0, abbruch = 0;
    int64_t dauer = 0, ohne = 0;
    for (int64_t p : {100000, 500000, 900000}) {
        for (b = 0; b < 1000000; b += ping ? 250 : 20000) {
            t = pause = 5000000000LL + p;
            laengste = 0;
            const int64_t start = t;
            ++n;
            uxrCustomTransport tr{};
            uxr_set_custom_transport_callbacks(&tr, true, platformio_transport_open,
                                               platformio_transport_close, amr::usb::write,
                                               neu ? amr::usb::read : alt_read);
            uxr_init_custom_transport(&tr, static_cast<Stream *>(&port));
            try {
                if (ping) {
                    uxr_ping_agent_attempts(&tr.comm, 1000, 1);
                } else {
                    uxrSession s;
                    uxr_init_session(&s, &tr.comm, 0x12345678);
                    uxr_create_session(&s);
                }
                dauer = std::max(dauer, t - start);
            } catch (Watchdog &) {
                ++abbruch;
            }
            ohne = std::max(ohne, laengste);
        }
    }
    printf("%s, %-17s Uhrenaufruf %.1f us: %5d Faelle, Watchdog in %5d, sonst hoechstens %7.1f ms, "
           "laengste Zeit ohne Pause %6.1f ms\n",
           argv[1], argv[2], kosten / 1e3, n, abbruch, dauer / 1e6, ohne / 1e6);
}
