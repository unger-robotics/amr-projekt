// Simulation zum Befund vom 25.12.2026 (1-s-Pausen, verlorener Servobefehl).
// Echter Micro-XRCE-DDS-Client und echtes rmw_microxrcedds, virtuelle Uhr, nachgebildeter Agent.
// Bauen und Aufruf: siehe bauen.sh. Teile: einzel, serie, ausfall, pause, zufall.
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <functional>
#include <map>
#include <memory>
#include <random>
#include <string>
#include <vector>
#include <unistd.h>
extern "C" {
#include <rmw/rmw.h>
#include <rmw_microros/rmw_microros.h>
#include "rmw_microros_internal/types.h"
#include "rmw_microros_internal/utils.h"
#include "rmw_microros_internal/callbacks.h"
void rmw_uxrce_init_session_memory(rmw_uxrce_mempool_t *, rmw_uxrce_session_t *, size_t);
}
#ifdef WRAP
#include "xrce_heartbeat.hpp" // der echte Header aus common/
#endif
static int64_t now_ns = 0;
extern "C" int64_t uxr_nanos(void) { return now_ns; }
extern "C" int64_t uxr_millis(void) { return now_ns / 1000000; }
constexpr int64_t MS = 1000000;

enum Topic : uint8_t { ODOM, IMU, CLIFF, RANGE, BATTERY, SHUTDOWN, TOPICS };
static const char *names[] = {"odom", "imu", "cliff", "range", "battery", "shutdown"};
struct Down { int64_t at; int kind; int sub; double value; std::vector<uint8_t> raw; }; // 0 Topic, 1 Quittung

struct Agent {
    std::multimap<int64_t, Down> queue;
    uint16_t handled = 0xFFFF, announced = 0xFFFF, out_seq = 0;
    std::map<uint16_t, std::vector<uint8_t>> waiting;
    std::vector<std::vector<int64_t>> arrival{TOPICS};
    std::function<bool(bool)> lose_up = [](bool) { return false; }, lose_ack = [](bool) { return false; };
    std::function<int64_t(int64_t)> hold = [](int64_t t) { return t; }; // Agent haelt an
    int heartbeats = 0, nacks = 0;
    static bool before(uint16_t a, uint16_t b) { return int16_t(a - b) < 0; }
    void ack(int64_t t) {
        uint16_t first = handled + 1, bits = 0;
        for (int i = 0; i < 16; ++i) {
            uint16_t s = first + i;
            if (!before(announced, s) && !waiting.count(s)) bits |= 1 << i;
        }
        if (bits) ++nacks;
        if (lose_ack(true)) return;
        std::vector<uint8_t> m{0x81, 0, 0, 0, 10, 1, 5, 0, uint8_t(first), uint8_t(first >> 8),
                               uint8_t(bits >> 8), uint8_t(bits), 0x80};
        queue.emplace(t + MS, Down{t + MS, 1, 0, 0, m});
    }
    void packet(const uint8_t *b, size_t n) {
        int64_t t = hold(now_ns + MS);
        uint8_t stream = b[1];
        uint16_t seq = b[2] | b[3] << 8;
        if (stream >= 128) {
            if (lose_up(true)) return;
            if (before(handled, seq) && before(seq, handled + 17)) {
                waiting.emplace(seq, std::vector<uint8_t>(b, b + n));
                if (before(announced, seq)) announced = seq;
            }
            for (auto it = waiting.find(handled + 1); it != waiting.end(); it = waiting.find(handled + 1)) {
                ++handled;
                auto &m = it->second;
                for (size_t p = 4; p + 4 <= m.size();) {
                    size_t len = m[p + 2] | m[p + 3] << 8;
                    if (m[p] == 7) arrival[m[p + 8]].push_back(t);
                    if (m[p] == 13 && (m[p + 1] & 2)) arrival[ODOM].push_back(t);
                    p += 4 + len;
                    p = (p + 3) & ~size_t(3);
                }
                waiting.erase(it);
            }
            ack(t);
        } else if (b[4] == 11) { // HEARTBEAT
            ++heartbeats;
            if (lose_up(false)) return;
            uint16_t last = b[10] | b[11] << 8;
            if (before(announced, last)) announced = last;
            ack(t);
        }
    }
} *agent;

static bool t_open(uxrCustomTransport *) { return true; }
static size_t t_write(uxrCustomTransport *, const uint8_t *b, size_t n, uint8_t *) {
    now_ns += MS / 5;
    agent->packet(b, n);
    return n;
}
static size_t t_read(uxrCustomTransport *, uint8_t *b, size_t, int timeout, uint8_t *) {
    now_ns += MS / 50; // jeder Lesezugriff kostet Zeit, sonst endet rmw_wait nie
    int64_t end = now_ns + int64_t(timeout) * MS;
    auto it = agent->queue.begin();
    if (it == agent->queue.end() || it->first > end) { now_ns = end; return 0; }
    now_ns = std::max(now_ns, it->first);
    Down d = it->second;
    agent->queue.erase(it);
    if (d.kind == 0) {
        uint16_t s = agent->out_seq++;
        size_t len = d.sub == 0 ? 400 : 24;
        d.raw.assign(12 + len, 0);
        uint8_t h[12] = {0x81, 0x80, uint8_t(s), uint8_t(s >> 8), 9, 1, uint8_t(len + 4), uint8_t((len + 4) >> 8), 0, 0,
                         uint8_t((d.sub + 1) >> 4), uint8_t(((d.sub + 1) << 4) | UXR_DATAREADER_ID)};
        memcpy(d.raw.data(), h, 12);
        memcpy(d.raw.data() + 12, &d.value, 8);
    }
    memcpy(b, d.raw.data(), d.raw.size());
    return d.raw.size();
}

// Typ-Unterstuetzung: Topic-Kennung und Fuellbytes in der Groesse der echten Nachricht
struct Msg { uint8_t topic; uint32_t size; };
static bool ser(const void *p, ucdrBuffer *ub) {
    auto *m = static_cast<const Msg *>(p);
    std::vector<uint8_t> v(m->size, 0);
    v[0] = m->topic;
    return ucdr_serialize_array_uint8_t(ub, v.data(), v.size());
}
static bool deser(ucdrBuffer *ub, void *p) { return ucdr_deserialize_array_uint8_t(ub, static_cast<uint8_t *>(p), 8); }
static uint32_t ser_size(const void *p) { return static_cast<const Msg *>(p)->size; }

struct Node {
    rmw_uxrce_session_t *ctx;
    rmw_uxrce_node_t node{};
    message_type_support_callbacks_t cb{};
    rmw_uxrce_publisher_t pubs[TOPICS]{};
    rmw_uxrce_subscription_t *subs[3];
    double last[3] = {-1, -1, -1};
    int64_t last_at[3] = {0, 0, 0};
    int64_t longest_publish = 0;
    int failed = 0;
    Node(int timeout, int depth) {
        cb.cdr_serialize = ser; cb.cdr_deserialize = deser; cb.get_serialized_size = ser_size;
        session_memory = {}; subscription_memory = {}; static_buffer_memory = {};
        memset(custom_sessions, 0, sizeof custom_sessions);
        memset(custom_subscriptions, 0, sizeof custom_subscriptions);
        memset(custom_static_buffers, 0, sizeof custom_static_buffers);
        rmw_uxrce_init_session_memory(&session_memory, custom_sessions, 1);
        rmw_uxrce_init_subscription_memory(&subscription_memory, custom_subscriptions, RMW_UXRCE_MAX_SUBSCRIPTIONS);
        rmw_uxrce_init_static_input_buffer_memory(&static_buffer_memory, custom_static_buffers, RMW_UXRCE_MAX_HISTORY);
        ctx = static_cast<rmw_uxrce_session_t *>(get_memory(&session_memory)->data);
        uxr_set_custom_transport_callbacks(&ctx->transport, false, t_open, t_open, t_write, t_read);
        assert(uxr_init_custom_transport(&ctx->transport, nullptr));
        uxr_init_session(&ctx->session, &ctx->transport.comm, 0x12345678);
        uxr_set_topic_callback(&ctx->session, on_topic, ctx);
        ctx->reliable_input = uxr_create_input_reliable_stream(&ctx->session, ctx->input_reliable_stream_buffer, ctx->transport.comm.mtu * 4, 4);
        ctx->reliable_output = uxr_create_output_reliable_stream(&ctx->session, ctx->output_reliable_stream_buffer, ctx->transport.comm.mtu * 4, 4);
        node.context = ctx;
        for (int i = 0; i < TOPICS; ++i) {
            auto &p = pubs[i];
            p.type_support_callbacks = &cb; p.stream_id = ctx->reliable_output; p.owner_node = &node;
            p.datawriter_id = uxr_object_id(i + 1, UXR_DATAWRITER_ID);
            p.session_timeout = RMW_UXRCE_PUBLISH_RELIABLE_TIMEOUT;
            p.rmw_publisher.implementation_identifier = rmw_get_implementation_identifier();
            p.rmw_publisher.data = &p;
            assert(rmw_uros_set_publisher_session_timeout(&p.rmw_publisher, timeout) == RMW_RET_OK);
        }
        for (int i = 0; i < 3; ++i) {
            subs[i] = static_cast<rmw_uxrce_subscription_t *>(get_memory(&subscription_memory)->data);
            subs[i]->owner_node = &node; subs[i]->type_support_callbacks = &cb;
            subs[i]->datareader_id = uxr_object_id(i + 1, UXR_DATAREADER_ID);
            subs[i]->qos = rmw_qos_profile_default; subs[i]->qos.depth = depth;
            subs[i]->rmw_subscription.implementation_identifier = rmw_get_implementation_identifier();
            subs[i]->rmw_subscription.data = subs[i];
        }
    }
    bool publish(Topic t, uint32_t size) {
        int64_t start = now_ns;
        Msg m{t, size};
        bool ok = rmw_publish(&pubs[t].rmw_publisher, &m, nullptr) == RMW_RET_OK;
        longest_publish = std::max(longest_publish, now_ns - start);
        failed += !ok;
        return ok;
    }
    void spin(int ms) { // wie rclc_executor_spin_some: warten, dann je Abo eine Nachricht
        void *list[3] = {subs[0], subs[1], subs[2]};
        rmw_subscriptions_t s{3, list};
        rmw_time_t w{0, uint64_t(ms) * MS};
        rmw_wait(&s, nullptr, nullptr, nullptr, nullptr, nullptr, &w);
        for (int i = 0; i < 3; ++i)
            if (list[i]) {
                double v[1]; bool taken = false;
                rmw_take(&subs[i]->rmw_subscription, v, &taken, nullptr);
                if (taken) { last[i] = v[0]; last_at[i] = now_ns; }
            }
    }
};
struct Every { int64_t period, last = 0; bool due() { if (now_ns - last < period) return false; last += period; if (now_ns - last >= period) last = now_ns; return true; } };

struct Run {
    bool sensor; int timeout, depth; double seconds; int stream_hz;
    std::function<void(Agent &)> setup = [](Agent &) {};
    std::vector<std::pair<int64_t, double>> cmds;
};
struct Result { std::map<std::string, double> gap; double publish; int failed, hb; double cmd = -1, cmd_delay = -1; bool alive; double stream_age; };
static Result run(const Run &r) {
    now_ns = 0;
    Agent a; agent = &a;
    r.setup(a);
    if (r.stream_hz)
        for (int64_t t = 7 * MS; t < r.seconds * 1000 * MS; t += 1000 / r.stream_hz * MS)
            a.queue.emplace(t, Down{t, 0, 0, double(t) / MS, {}});
    for (auto &c : r.cmds) a.queue.emplace(c.first, Down{c.first, 0, 1, c.second, {}});
    Node n(r.timeout, r.depth);
    Every odom{50 * MS}, imu{20 * MS}, cliff{50 * MS}, range{100 * MS}, bat{500 * MS}, shut{500 * MS};
    double cmd_seen = -1, stream_age = 0;
    const int64_t end = int64_t(r.seconds * 1000) * MS;
    while (now_ns < end) {
        n.spin(10);
        if (r.stream_hz && n.last_at[0]) stream_age = std::max(stream_age, double(n.last_at[0]) / MS - n.last[0]);
        if (cmd_seen < 0 && !r.cmds.empty() && n.last[1] == r.cmds.back().second) cmd_seen = double(n.last_at[1] - r.cmds.back().first) / MS;
        now_ns += MS;
        if (r.sensor) {
            if (shut.due()) n.publish(SHUTDOWN, 8);
            if (cliff.due()) n.publish(CLIFF, 8);
            if (range.due()) n.publish(RANGE, 56);
            if (imu.due()) n.publish(IMU, 324);
            if (bat.due()) n.publish(BATTERY, 100);
        } else if (odom.due()) { n.publish(ODOM, 724); n.spin(5); }
    }
    Result out{}; out.alive = true;
    for (int i = 0; i < TOPICS; ++i) {
        auto &v = a.arrival[i];
        if (r.sensor == (i == ODOM)) continue;
        double g = 0; int64_t prev = 0;
        for (auto t : v) { g = std::max(g, double(t - prev) / MS); prev = t; }
        g = std::max(g, double(end - prev) / MS);
        out.gap[names[i]] = g;
        if (i != BATTERY && i != SHUTDOWN && end - prev > 1500 * MS) out.alive = false;
    }
    out.publish = double(n.longest_publish) / MS; out.failed = n.failed; out.hb = a.heartbeats;
    out.cmd = n.last[1]; out.cmd_delay = cmd_seen; out.stream_age = stream_age;
    return out;
}
static std::function<void(Agent &)> lose(double at_ms, int count, bool acks = false) {
    return [=](Agent &a) {
        auto left = std::make_shared<int>(count);
        auto f = [=](bool data) { if (data && now_ns >= at_ms * MS && *left > 0) { --*left; return true; } return false; };
        (acks ? a.lose_ack : a.lose_up) = f;
    };
}
static void show(const char *what, const Run &r) {
    auto x = run(r);
    printf("%-34s T=%4d Tiefe=%2d | Luecke", what, r.timeout, r.depth);
    for (auto &g : x.gap) if (g.first != "battery" && g.first != "shutdown") printf(" %s %5.0f", g.first.c_str(), g.second);
    printf(" ms | publish max %4.0f ms, Fehler %2d, Rueckfragen %d%s", x.publish, x.failed, x.hb, x.alive ? "" : " | BLEIBT STUMM");
    if (!r.cmds.empty()) { if (x.cmd_delay >= 0) printf(" | Befehl nach %.0f ms", x.cmd_delay); else printf(" | BEFEHL VERLOREN"); }
    if (r.stream_hz) printf(" | aeltester Eingang %.0f ms", x.stream_age);
    puts("");
}
int main(int argc, char **argv) {
    alarm(50); // nie laenger rechnen
    setvbuf(stdout, nullptr, _IOLBF, 0);
    const std::string part = argc > 1 ? argv[1] : "";
    const int cfg[][2] = {{1000, 10}, {1000, 1}, {150, 10}, {150, 1}, {50, 1}};
    if (part == "einzel") for (auto &c : cfg) {
        puts("");
        show("Sensor, ohne Verlust", {true, c[0], c[1], 20, 20});
        show("Sensor, 1 Verlust, Befehl +0,8 s", {true, c[0], c[1], 20, 20, lose(5000, 1), {{5800 * MS, 90.0}}});
        show("Sensor, 1 Quittung weg", {true, c[0], c[1], 20, 20, lose(5000, 1, true)});
        show("Sensor, 1 Verlust, kein /odom", {true, c[0], c[1], 20, 0, lose(5000, 1)});
        show("Fahrkern steht, 1 Verlust", {false, c[0], c[1], 20, 0, lose(5000, 1)});
        show("Fahrkern faehrt, 1 Verlust", {false, c[0], c[1], 20, 20, lose(5000, 1)});
    }
    if (part == "serie") for (auto &c : cfg) {
        puts("");
        for (int k : {2, 3, 4, 5, 8, 12}) {
            char s[64]; snprintf(s, sizeof s, "Sensor, %d Verluste in Folge", k);
            show(s, {true, c[0], c[1], 40, 20, lose(5000, k)});
        }
        for (int k : {2, 4, 8}) {
            char s[64]; snprintf(s, sizeof s, "Fahrkern faehrt, %d Verluste", k);
            show(s, {false, c[0], c[1], 40, 20, lose(5000, k)});
        }
    }
    if (part == "ausfall") for (auto &c : cfg) {
        puts("");
        for (bool sensor : {true, false}) for (int ms : {100, 300, 700, 1500, 3000, 5000}) {
            char s[64]; snprintf(s, sizeof s, "%s, %d ms alles weg", sensor ? "Sensor" : "Fahrkern faehrt", ms);
            show(s, {sensor, c[0], c[1], 40, 20, [ms](Agent &a) {
                a.lose_up = [ms](bool) { return now_ns >= 5000 * MS && now_ns < (5000 + ms) * MS; }; }});
        }
    }
    if (part == "pause") for (auto &c : cfg) {
        puts("");
        for (int ms : {60, 120, 200, 400, 900}) {
            char s[64]; snprintf(s, sizeof s, "Sensor, Agent haelt %d ms an", ms);
            show(s, {true, c[0], c[1], 20, 20, [ms](Agent &a) {
                a.hold = [ms](int64_t t) { return t >= 5000 * MS && t < (5000 + ms) * MS ? (5000 + ms) * MS : t; }; }});
        }
    }
    if (part == "zufall") for (auto &c : cfg) for (bool sensor : {true, false}) {
        int stumm = 0, ueber = 0, fehler = 0; double worst = 0;
        const int runs = 40;
        for (int seed = 0; seed < runs; ++seed) {
            Run r{sensor, c[0], c[1], 120, 20, [seed](Agent &a) {
                auto rng = std::make_shared<std::mt19937>(seed);
                a.lose_up = [rng](bool) { return (*rng)() % 1000 < 5; };
                a.lose_ack = [rng](bool) { return (*rng)() % 1000 < 5; }; }};
            auto x = run(r);
            double g = 0; for (auto &e : x.gap) if (e.first != "battery" && e.first != "shutdown") g = std::max(g, e.second);
            worst = std::max(worst, g); ueber += g > 500; stumm += !x.alive; fehler += x.failed;
        }
        printf("%-9s T=%4d Tiefe=%2d | %d Laeufe je 120 s, 0,5 %% Verlust je Richtung: groesste Luecke %.0f ms, Laeufe > 500 ms: %d, stumm: %d, Fehler %d\n",
               sensor ? "Sensor" : "Fahrkern", c[0], c[1], runs, worst, ueber, stumm, fehler);
    }
}
