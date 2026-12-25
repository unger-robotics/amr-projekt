#pragma once
#include <cstddef>
#include <cstdint>
#include <optional>
#include <vector>

// Nachgebildete micro-ROS-Bibliothek: ein Vorrat an Empfangspuffern fuer alle Abos. Regeln wie in
// rmw_microxrcedds: rmw_uxrce_get_static_input_buffer_for_entity() (types.c), on_topic()
// (callbacks.c), rmw_take().
#define RMW_UXRCE_MAX_HISTORY 4
#define UXR_CONFIG_MIN_HEARTBEAT_TIME_INTERVAL 100

using rcl_ret_t = int32_t;
using rmw_ret_t = int32_t;
inline constexpr rcl_ret_t RCL_RET_OK = 0, RCL_RET_ERROR = 1;

struct rcl_node_t {};
struct rosidl_message_type_support_t {};
struct rmw_publisher_t {
    int session_timeout = 1000;
};
struct rcl_publisher_t {
    rmw_publisher_t rmw;
};
struct rmw_qos_profile_t {
    size_t depth;
    bool reliable;
};
inline constexpr rmw_qos_profile_t rmw_qos_profile_default{10, true};
struct rcl_subscription_t {
    rmw_qos_profile_t qos{};
};

inline struct {
    struct Sample {
        const rcl_subscription_t *owner;
        int value;
    };
    std::vector<Sample> buffers; // aelteste zuerst
    rcl_ret_t result = RCL_RET_OK;

    void receive(const rcl_subscription_t &sub, int value) {
        size_t count = 0;
        auto oldest = buffers.end();
        for (auto it = buffers.begin(); it != buffers.end(); ++it)
            if (it->owner == &sub && count++ == 0)
                oldest = it;
        if (count >= sub.qos.depth)
            buffers.erase(oldest);
        else if (buffers.size() == RMW_UXRCE_MAX_HISTORY)
            return; // verworfen, ohne Meldung
        buffers.push_back({&sub, value});
    }
    std::optional<int> take(const rcl_subscription_t &sub) {
        for (auto it = buffers.begin(); it != buffers.end(); ++it)
            if (it->owner == &sub) {
                const int value = it->value;
                buffers.erase(it);
                return value;
            }
        return {};
    }
} Rclc;

inline rcl_ret_t rclc_publisher_init_default(rcl_publisher_t *pub, const rcl_node_t *,
                                             const rosidl_message_type_support_t *, const char *) {
    *pub = {};
    return Rclc.result;
}
inline rcl_ret_t rclc_subscription_init(rcl_subscription_t *sub, rcl_node_t *,
                                        const rosidl_message_type_support_t *, const char *,
                                        const rmw_qos_profile_t *qos) {
    sub->qos = *qos;
    return Rclc.result;
}
inline rmw_publisher_t *rcl_publisher_get_rmw_handle(rcl_publisher_t *pub) {
    return &pub->rmw;
}
inline rmw_ret_t rmw_uros_set_publisher_session_timeout(rmw_publisher_t *pub, int timeout) {
    pub->session_timeout = timeout;
    return RCL_RET_OK;
}
