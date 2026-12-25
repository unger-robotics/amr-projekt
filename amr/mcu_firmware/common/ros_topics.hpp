/**
 * @file ros_topics.hpp
 * @brief Gemeinsam fuer Drive- und Sensor-Node: Topics so anlegen, dass eine ausbleibende
 *        Bestaetigung des Agenten weder Befehle verdraengt noch die Sensorwerte lange anhaelt.
 *
 * Anlass: Servotest 25.12.2026 (planung/testanleitung_pr1_100hz.md, Schritt 4). Waehrend
 * rcl_publish 1 s auf eine Bestaetigung wartete, belegte /odom alle Empfangspuffer. /servo_cmd ging
 * verloren.
 */
#pragma once

#include "node_health.hpp"
#include <cstddef>
#include <rcl/rcl.h>
#include <rclc/rclc.h>
#include <rmw_microros/rmw_microros.h>
#include <rmw_microxrcedds_c/config.h>
#include <uxr/client/config.h>

namespace amr::ros {

/** Empfangspuffer der Bibliothek, gemeinsam fuer alle Abos eines Knotens. */
inline constexpr size_t receive_buffers = RMW_UXRCE_MAX_HISTORY;

/**
 * So lange wartet rcl_publish hoechstens auf die Bestaetigung (Vorgabe der Bibliothek: 1000 ms).
 * Laenger als der Abstand der Rueckfragen, damit eine verlorene Nachricht noch im selben Aufruf
 * nachgeholt wird. So kurz, dass zwei Zeitgrenzen und eine Periode von /range/front (100 ms) unter
 * den 500 ms bleiben, ab denen cliff_safety_node die Vorwaertsfahrt sperrt.
 */
inline constexpr int confirm_timeout_ms = 150;
static_assert(confirm_timeout_ms > UXR_CONFIG_MIN_HEARTBEAT_TIME_INTERVAL);
static_assert(2 * confirm_timeout_ms + 100 < 500);
static_assert(confirm_timeout_ms >= static_cast<int>(health::blocked_call_ms),
              "sonst greift yieldIfBlocked nicht");

/** Statt rclc_publisher_init_default: zuverlaessig, aber mit kurzer Wartezeit. */
inline rcl_ret_t advertise(rcl_publisher_t *pub, const rcl_node_t *node,
                           const rosidl_message_type_support_t *type, const char *topic) {
    const rcl_ret_t rc = rclc_publisher_init_default(pub, node, type, topic);
    if (rc != RCL_RET_OK)
        return rc;
    return rmw_uros_set_publisher_session_timeout(rcl_publisher_get_rmw_handle(pub),
                                                  confirm_timeout_ms);
}

/**
 * Statt rclc_subscription_init_default: Nur der neueste Wert wartet auf die Abholung. Mit der
 * Vorgabe von 10 Werten je Topic nimmt sich ein schnelles Topic alle Puffer; was danach eintrifft,
 * verwirft die Bibliothek ohne Meldung.
 */
inline rcl_ret_t subscribeLatest(rcl_subscription_t *sub, rcl_node_t *node,
                                 const rosidl_message_type_support_t *type, const char *topic) {
    rmw_qos_profile_t qos = rmw_qos_profile_default;
    qos.depth = 1;
    return rclc_subscription_init(sub, node, type, topic, &qos);
}

} // namespace amr::ros
