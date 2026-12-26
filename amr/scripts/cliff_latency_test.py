#!/usr/bin/env python3
"""Cliff-Safety-Latenztest (T-07).

Faehrt den Roboter mit 0.2 m/s vorwaerts und misst auf dem Pi 5 die Zeit vom
Empfang von /cliff bis zum ersten Nullbefehl des cliff_safety_node auf /cmd_vel.

Nach der Kantenmeldung sendet das Programm den Fahrbefehl weiter, damit der
Nullbefehl nur vom cliff_safety_node stammen kann. Bleibt er 100 ms lang aus,
stoppt das Programm selbst und wertet den Lauf als nicht bestanden.

Voraussetzung: Stack mit use_cliff_safety:=True gestartet, ohne Nav2 und ohne
Dashboard (weitere Quellen fuer Fahrbefehle verfaelschen die Zuordnung).
Der Roboter muss auf eine Tischkante zufahren (Auffangsicherung bereithalten!).

Verwendung:
    ros2 run my_bot cliff_latency_test
"""

import math
import signal
import time
from datetime import datetime

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool

try:
    from amr_utils import (
        ANSI_BOLD,
        ANSI_CYAN,
        ANSI_GREEN,
        ANSI_RED,
        ANSI_RESET,
        save_json,
    )
except ImportError:
    try:
        from my_bot.amr_utils import (
            ANSI_BOLD,
            ANSI_CYAN,
            ANSI_GREEN,
            ANSI_RED,
            ANSI_RESET,
            save_json,
        )
    except ImportError:
        ANSI_GREEN = "\033[32m"
        ANSI_RED = "\033[31m"
        ANSI_BOLD = "\033[1m"
        ANSI_RESET = "\033[0m"
        ANSI_CYAN = "\033[36m"
        save_json = None  # type: ignore[assignment]

# Akzeptanzkriterium
AKZEPTANZ_LATENZ_MS = 50.0

# Ohne Nullbefehl des cliff_safety_node stoppt das Programm nach dieser Zeit selbst
EIGENER_STOPP_S = 0.1

# Fahrgeschwindigkeit
DRIVE_SPEED = 0.2  # m/s


class CliffLatencyTest(Node):
    """Misst die Latenz des cliff_safety_node: /cliff bis Nullbefehl auf /cmd_vel."""

    def __init__(self):
        super().__init__("cliff_latency_test")

        # Zustand
        self.phase = "wait_odom"  # wait_odom → driving → cliff_detected → settling → done
        self.done = False
        self.result = None

        # Zeitstempel
        self.drive_start_time = None
        self.cliff_time = None  # ROS-Timestamp des ersten cliff=true
        self.stop_time = None  # ROS-Timestamp des ersten cmd_vel=0 nach cliff
        self.last_cliff_false_time = None  # Letzter cliff=false Timestamp

        # Odometrie
        self.odom_at_cliff = None  # (x, y) bei Cliff-Erkennung
        self.odom_current = (0.0, 0.0)
        self.odom_prev = (0.0, 0.0)
        self.stable_count = 0

        # QoS
        qos_sensor = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)

        # Eingang des cliff_safety_node, der an /cmd_vel weiterleitet. Nicht /nav_cmd_vel:
        # Dort gelten Fahrbefehle nur bei aktivem Navigationsziel (VZ-20)
        self.pub_drive = self.create_publisher(Twist, "/dashboard_cmd_vel", 10)
        # Nur fuer den eigenen Stopp: wirkt auch, wenn der cliff_safety_node haengt
        self.pub_cmd_vel = self.create_publisher(Twist, "/cmd_vel", 10)

        # Subscriber
        self.sub_cliff = self.create_subscription(Bool, "/cliff", self.cliff_callback, qos_sensor)
        self.sub_cmd_vel = self.create_subscription(Twist, "/cmd_vel", self.cmd_vel_callback, 10)
        self.sub_odom = self.create_subscription(Odometry, "/odom", self.odom_callback, 10)

        # Ueberwacht nach der Kantenmeldung, ob der cliff_safety_node stoppt
        self.create_timer(0.01, self.watchdog_callback)

        # Safety-Timeout
        self.timeout = 30.0

        self.get_logger().info("Cliff-Latenz-Test gestartet")
        self.get_logger().info("Warte auf /odom und /cliff...")

    def odom_callback(self, msg):
        x = msg.pose.pose.position.x
        y = msg.pose.pose.position.y
        self.odom_current = (x, y)

        # Erst losfahren, wenn /cliff eintrifft und keine Kante meldet
        if self.phase == "wait_odom" and self.last_cliff_false_time is not None:
            self.phase = "driving"
            self.drive_start_time = time.time()
            self.get_logger().info(
                f"Fahre mit {DRIVE_SPEED} m/s vorwaerts. Roboter auf Tischkante zusteuern lassen!"
            )

        # Nach Cliff: Stillstand erkennen
        if self.phase == "settling":
            dx = abs(x - self.odom_prev[0])
            dy = abs(y - self.odom_prev[1])
            if math.sqrt(dx * dx + dy * dy) < 0.0005:
                self.stable_count += 1
            else:
                self.stable_count = 0
            self.odom_prev = (x, y)

            if self.stable_count >= 5:
                self.phase = "done"
                self.done = True
                self.print_result()

        # Waehrend der Fahrt und bis zum Nullbefehl des cliff_safety_node: Fahrbefehl senden
        if self.phase in ("driving", "cliff_detected"):
            twist = Twist()
            twist.linear.x = DRIVE_SPEED
            self.pub_drive.publish(twist)

        # Timeout
        if (
            self.phase == "driving"
            and self.drive_start_time
            and time.time() - self.drive_start_time > self.timeout
        ):
            self.get_logger().warn("Timeout! Kein Cliff erkannt.")
            self.stop_robot()
            self.done = True

    def cliff_callback(self, msg):
        now = time.monotonic()

        if not msg.data:
            self.last_cliff_false_time = now
            return

        # Kante schon vor dem Start: warten, bis /cliff wieder frei meldet
        if self.phase == "wait_odom":
            self.last_cliff_false_time = None

        # Cliff erkannt!
        if self.phase == "driving" and msg.data:
            self.cliff_time = now
            self.odom_at_cliff = self.odom_current
            self.phase = "cliff_detected"
            self.get_logger().warn("CLIFF ERKANNT! Messe Latenz...")

    def cmd_vel_callback(self, msg):
        if self.phase != "cliff_detected":
            return

        # Warte auf den ersten Null-Twist von cliff_safety_node
        if abs(msg.linear.x) < 0.001 and abs(msg.angular.z) < 0.001:
            self.stop_time = time.monotonic()
            self.phase = "settling"
            self.odom_prev = self.odom_current
            # Fahrbefehl zuruecknehmen, damit eine Freigabe an der Kante nichts ausloest
            self.pub_drive.publish(Twist())

            if self.cliff_time:
                latency_ms = (self.stop_time - self.cliff_time) * 1000.0
                self.get_logger().info(f"Stopp erkannt! Latenz: {latency_ms:.1f} ms")

    def watchdog_callback(self):
        """Stoppt selbst, wenn der cliff_safety_node nach der Kante nicht stoppt."""
        if self.phase != "cliff_detected" or self.cliff_time is None:
            return
        if time.monotonic() - self.cliff_time < EIGENER_STOPP_S:
            return
        self.phase = "settling"
        self.stop_robot()
        self.odom_prev = self.odom_current
        self.get_logger().error(
            f"Kein Nullbefehl des cliff_safety_node in {EIGENER_STOPP_S * 1000:.0f} ms! "
            "Eigener Stopp gesendet."
        )

    def stop_robot(self):
        twist = Twist()
        for _ in range(10):
            self.pub_cmd_vel.publish(twist)
            self.pub_drive.publish(twist)
            time.sleep(0.02)

    def print_result(self):
        if not self.cliff_time:
            self.get_logger().error("Keine vollstaendige Messung moeglich.")
            return

        # None: Der cliff_safety_node hat nicht gestoppt, sondern dieses Programm
        latency_ms = None
        if self.stop_time:
            latency_ms = (self.stop_time - self.cliff_time) * 1000.0

        # Bremsweg berechnen
        braking_distance = 0.0
        if self.odom_at_cliff:
            dx = self.odom_current[0] - self.odom_at_cliff[0]
            dy = self.odom_current[1] - self.odom_at_cliff[1]
            braking_distance = math.sqrt(dx * dx + dy * dy)

        # Sensor-Intervall (letztes false → erstes true)
        sensor_interval_ms = 0.0
        if self.last_cliff_false_time and self.cliff_time:
            sensor_interval_ms = (self.cliff_time - self.last_cliff_false_time) * 1000.0

        passed = latency_ms is not None and latency_ms < AKZEPTANZ_LATENZ_MS
        latency_text = "kein Nullbefehl" if latency_ms is None else f"{latency_ms:.1f} ms"

        print()
        print("=" * 60)
        print(f"  {ANSI_BOLD}Cliff-Safety Latenztest (T-07){ANSI_RESET}")
        print("=" * 60)
        print(f"  Fahrgeschwindigkeit:  {DRIVE_SPEED} m/s")
        print(f"  Latenz (Cliff→Stopp): {latency_text}")
        print(f"  Sensor-Intervall:     {sensor_interval_ms:.1f} ms")
        print(f"  Bremsweg:             {braking_distance * 100:.1f} cm")
        print(f"  Akzeptanz:            < {AKZEPTANZ_LATENZ_MS:.0f} ms")
        print("=" * 60)

        if passed:
            print(f"  {ANSI_GREEN}{ANSI_BOLD}PASS{ANSI_RESET}")
        else:
            print(f"  {ANSI_RED}{ANSI_BOLD}FAIL{ANSI_RESET}")
        print("=" * 60)

        self.result = {
            "test_name": "cliff_latency_end_to_end",
            "result": "PASS" if passed else "FAIL",
            "metrics": {
                "fahrgeschwindigkeit_m_s": DRIVE_SPEED,
                "latenz_ms": None if latency_ms is None else round(latency_ms, 1),
                "sensor_intervall_ms": round(sensor_interval_ms, 1),
                "bremsweg_cm": round(braking_distance * 100, 1),
            },
            "kriterien": {
                "latenz_ms_max": AKZEPTANZ_LATENZ_MS,
            },
            "timestamp": datetime.now().isoformat(),
        }
        if latency_ms is None:
            self.result["metrics"]["fehler"] = (
                f"kein Nullbefehl des cliff_safety_node in {EIGENER_STOPP_S * 1000:.0f} ms, "
                "eigener Stopp"
            )


def main(args=None):
    # Eigene Signalbehandlung (wie dashboard_bridge): Mit den Handlern von rclpy
    # ist der Kontext nach Strg+C schon geschlossen, der Stopp-Befehl auf
    # /cmd_vel scheitert dann. SIGTERM wie SIGINT behandeln.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.default_int_handler)

    print()
    print("*" * 60)
    print(f"  {ANSI_BOLD}AMR Cliff-Safety Latenztest{ANSI_RESET}")
    print("*" * 60)
    print(f"\n{ANSI_CYAN}  Voraussetzung: use_cliff_safety:=True{ANSI_RESET}")
    print(f"{ANSI_CYAN}  Roboter faehrt mit {DRIVE_SPEED} m/s auf Tischkante zu.{ANSI_RESET}")
    print(f"{ANSI_CYAN}  Auffangsicherung bereithalten!{ANSI_RESET}\n")

    input("    Enter druecken wenn bereit...")

    node = CliffLatencyTest()

    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.05)
    except KeyboardInterrupt:
        node.stop_robot()
    finally:
        if node.result and save_json is not None:
            pfad = save_json({"tests": [node.result]}, "cliff_latency_results.json")
            print(f"\n  Ergebnisse: {pfad}")
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
