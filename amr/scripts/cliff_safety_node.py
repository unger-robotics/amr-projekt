#!/usr/bin/env python3
"""
Cliff-Safety-Node fuer den AMR-Roboter.

Ueberwacht das /cliff Topic (Sensor-Node ESP32, 20 Hz) und blockiert
Fahrbefehle bei erkanntem Abgrund. Leitet ansonsten Geschwindigkeitsbefehle
von Nav2 (/nav_cmd_vel) und Dashboard (/dashboard_cmd_vel) an /cmd_vel weiter.

Sicherheitsverhalten:
  - Cliff erkannt (true):  Null-Twist auf /cmd_vel (20 Hz Timer), Audio-Alarm einmalig
  - Cliff frei (false):    Normaler Betrieb, letzter empfangener Twist wird weitergeleitet
  - Sensorwerte veraltet:  Vorwaertsfahrt gesperrt, wenn /cliff oder /range/front laenger als
                           0,5 s oder noch nie eingetroffen ist. Rueckwaerts und Drehung frei
  - Kein Navigationsziel:  Fahrbefehle aus Nav2 gesperrt (VZ-20). Der bt_navigator bricht den
                           Auftrag an den Regler nach einer Zeitueberschreitung nicht ab, der
                           Regler faehrt sonst ohne Ziel weiter. Dashboard-Befehle bleiben frei
  - Navigator ausgefallen: Fahrbefehle aus Nav2 gesperrt, wenn die laufende Rueckmeldung zum Ziel
                           laenger als 0,5 s ausbleibt (VZ-21). Stuerzt der bt_navigator ab,
                           bleibt sein letzter gemeldeter Stand "aktiv"
  - Shutdown:              Finaler Null-Twist auf /cmd_vel (SIGINT, SIGTERM oder SIGHUP)
"""

import math
import signal
import time

import rclpy
from action_msgs.msg import GoalStatus, GoalStatusArray
from geometry_msgs.msg import Twist
from nav2_msgs.action import NavigateThroughPoses, NavigateToPose
from rclpy.duration import Duration
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import Range
from std_msgs.msg import Bool, String

# Hoechste Wartezeit auf die Bestaetigung des finalen Stopps
FINAL_STOP_ACK_S = 0.5
# Aeltere Sensorwerte gelten als ausgefallen (/cliff kommt mit 20 Hz, /range/front mit 10 Hz)
SENSOR_TIMEOUT_S = 0.5
# Fahrbefehle aus Nav2 gelten nur, solange eine dieser Aktionen ein Ziel verfolgt
NAV_ACTIONS = {
    "navigate_to_pose": NavigateToPose,
    "navigate_through_poses": NavigateThroughPoses,
}
# Lebenszeichen des bt_navigator: Rueckmeldung zum laufenden Ziel, 100 Hz (bt_loop_duration 10 ms)
NAV_FEEDBACK_TIMEOUT_S = 0.5
ACTIVE_GOAL = (
    GoalStatus.STATUS_ACCEPTED,
    GoalStatus.STATUS_EXECUTING,
    GoalStatus.STATUS_CANCELING,
)


class CliffSafetyNode(Node):
    """Sicherheitsknoten: blockiert Fahrbefehle bei Cliff-Erkennung."""

    def __init__(self):
        super().__init__("cliff_safety_node")

        # Zustand
        self._cliff_detected = False
        self._obstacle_too_close = False
        self._estop_active = False
        self._alarm_sent = False
        self._last_twist = Twist()
        # Lokale Empfangszeit, unabhaengig von /clock und der Uhr des Sensor-Knotens
        self._received_at: dict[str, float | None] = {"/cliff": None, "/range/front": None}
        self._sensors_stale = True
        self._active_nav_actions: set[str] = set()
        self._nav_drives = False  # Letzter weitergeleiteter Befehl: Fahrt aus Nav2
        self._nav_feedback_at: dict[str, float] = {}
        self._nav_block_logged: str | None = None  # Zuletzt gemeldeter Sperrgrund

        # Ultraschall-Schwellen (Hysterese)
        self._obstacle_stop_m = 0.10  # Stopp bei < 100 mm
        self._obstacle_clear_m = 0.14  # Freigabe bei > 140 mm

        # QoS: Best-Effort fuer Sensor-Daten (Cliff), Reliable fuer cmd_vel
        qos_sensor = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        qos_reliable = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE)
        # Wie der Aktionsserver: Der letzte Stand kommt auch nach einem spaeteren Start an
        qos_status = QoSProfile(
            depth=1,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )

        # Subscriber
        self.create_subscription(Bool, "/cliff", self._cliff_callback, qos_sensor)
        self.create_subscription(Range, "/range/front", self._range_callback, qos_sensor)
        self.create_subscription(Twist, "/nav_cmd_vel", self._nav_cmd_vel_callback, qos_reliable)
        self.create_subscription(
            Twist, "/dashboard_cmd_vel", self._dashboard_cmd_vel_callback, qos_reliable
        )
        self.create_subscription(Bool, "/emergency_stop", self._estop_callback, 10)
        for action, action_type in NAV_ACTIONS.items():
            self.create_subscription(
                GoalStatusArray,
                f"/{action}/_action/status",
                lambda msg, action=action: self._nav_status_callback(action, msg),
                qos_status,
            )
            # Nur die Ankunft zaehlt: raw spart bei 100 Hz das Auspacken der Nachricht
            self.create_subscription(
                action_type.Impl.FeedbackMessage,
                f"/{action}/_action/feedback",
                lambda _msg, action=action: self._nav_feedback_callback(action),
                QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT),
                raw=True,
            )

        # Publisher
        self._cmd_vel_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self._audio_pub = self.create_publisher(String, "/audio/play", 10)

        # 20 Hz Timer fuer Null-Twist bei aktivem Cliff-Stopp
        self._safety_timer = self.create_timer(0.05, self._safety_timer_callback)

        self.get_logger().info(
            "Cliff-Safety-Node gestartet. Ueberwache /cliff und /range/front "
            f"(Stopp < {self._obstacle_stop_m * 1000:.0f} mm, "
            f"Freigabe > {self._obstacle_clear_m * 1000:.0f} mm). "
            "Vorwaertsfahrt gesperrt, bis beide Sensorwerte eintreffen. "
            "Nav2-Fahrbefehle nur bei aktivem Navigationsziel und laufendem Navigator."
        )

    def _cliff_callback(self, msg: Bool):
        """Verarbeitet Cliff-Sensordaten (true = Abgrund erkannt)."""
        self._received_at["/cliff"] = time.monotonic()
        if msg.data and not self._cliff_detected:
            # Cliff neu erkannt
            self._cliff_detected = True
            self.get_logger().warn("CLIFF ERKANNT! Fahrbefehle blockiert.")

            # Sofort Null-Twist senden
            self._cmd_vel_pub.publish(Twist())

            # Einmalig Audio-Alarm ausloesen
            if not self._alarm_sent:
                alarm_msg = String()
                alarm_msg.data = "cliff_alarm"
                self._audio_pub.publish(alarm_msg)
                self._alarm_sent = True
                self.get_logger().info("Audio-Alarm 'cliff_alarm' gesendet.")

        elif not msg.data and self._cliff_detected:
            # Cliff aufgehoben
            self._cliff_detected = False
            self._alarm_sent = False
            self.get_logger().info("Cliff aufgehoben. Fahrbefehle wieder freigegeben.")

    def _range_callback(self, msg: Range):
        """Verarbeitet Ultraschall-Distanz (Hindernis in Fahrtrichtung)."""
        self._received_at["/range/front"] = time.monotonic()
        dist = msg.range
        if dist < self._obstacle_stop_m and not self._obstacle_too_close:
            self._obstacle_too_close = True
            self._cmd_vel_pub.publish(Twist())
            self.get_logger().warn(f"HINDERNIS bei {dist * 100:.1f} cm! Vorwaertsfahrt blockiert.")
        elif dist > self._obstacle_clear_m and self._obstacle_too_close:
            self._obstacle_too_close = False
            self.get_logger().info("Hindernis frei. Vorwaertsfahrt wieder freigegeben.")

    def _estop_callback(self, msg: Bool):
        """Verarbeitet /emergency_stop (Totmannschalter)."""
        if msg.data and not self._estop_active:
            self._estop_active = True
            self._cmd_vel_pub.publish(Twist())
            self.get_logger().warn("E-STOP aktiv! Alle Fahrbefehle blockiert.")
        elif not msg.data and self._estop_active:
            self._estop_active = False
            self.get_logger().info("E-Stop aufgehoben. Fahrbefehle wieder freigegeben.")

    @property
    def _hard_blocked(self) -> bool:
        """True wenn Cliff oder E-Stop aktiv (alle Richtungen blockiert)."""
        return self._cliff_detected or self._estop_active

    def _stale_topics(self) -> list[str]:
        """Sensor-Topics ohne aktuellen Wert."""
        now = time.monotonic()
        return [
            topic
            for topic, at in self._received_at.items()
            if at is None or now - at > SENSOR_TIMEOUT_S
        ]

    def _is_forward_blocked(self, twist: Twist) -> bool:
        """True wenn der Twist blockiert werden soll."""
        if self._hard_blocked:
            return True
        # Hindernis oder veraltete Sensorwerte: nur Vorwaertsfahrt blockieren,
        # Rueckwaerts + Drehung erlaubt
        return twist.linear.x > 0 and (self._obstacle_too_close or bool(self._stale_topics()))

    def _nav_status_callback(self, action: str, msg: GoalStatusArray):
        """Merkt sich, ob eine Nav2-Aktion ein Ziel verfolgt; stoppt am Ende des letzten."""
        if any(goal.status in ACTIVE_GOAL for goal in msg.status_list):
            self._active_nav_actions.add(action)
            return
        self._active_nav_actions.discard(action)
        self._stop_blocked_nav()

    def _nav_feedback_callback(self, action: str):
        """Merkt sich das Lebenszeichen des Navigators."""
        self._nav_feedback_at[action] = time.monotonic()

    def _nav_block_reason(self) -> str | None:
        """Grund, aus dem Fahrbefehle aus Nav2 gesperrt sind; None, wenn sie gelten."""
        if not self._active_nav_actions:
            return "ohne aktives Navigationsziel"
        oldest = time.monotonic() - NAV_FEEDBACK_TIMEOUT_S
        if any(self._nav_feedback_at.get(a, -math.inf) >= oldest for a in self._active_nav_actions):
            return None
        return f"ohne Rueckmeldung des Navigators seit mehr als {NAV_FEEDBACK_TIMEOUT_S:.1f} s"

    def _stop_blocked_nav(self):
        """Beendet eine Fahrt aus Nav2, sobald ihre Befehle nicht mehr gelten."""
        # Sofort stoppen statt auf den Nullbefehl aus Nav2 zu warten, der ausbleiben kann.
        # Faehrt gerade das Dashboard, nicht eingreifen.
        if self._nav_drives and self._nav_block_reason():
            self._nav_drives = False
            self._last_twist = Twist()
            self._cmd_vel_pub.publish(Twist())

    def _nav_cmd_vel_callback(self, msg: Twist):
        """Empfaengt Nav2-Geschwindigkeitsbefehle (remapped)."""
        moves = bool(msg.linear.x or msg.linear.y or msg.angular.z)
        reason = self._nav_block_reason() if moves else None
        if reason:
            if reason != self._nav_block_logged:
                self._nav_block_logged = reason
                self.get_logger().warn(f"Nav2-Fahrbefehl {reason} gesperrt.")
            return
        if moves:
            self._nav_block_logged = None
        self._last_twist = msg
        if not self._is_forward_blocked(msg):
            self._nav_drives = moves
            self._cmd_vel_pub.publish(msg)

    def _dashboard_cmd_vel_callback(self, msg: Twist):
        """Empfaengt Dashboard-Joystick-Befehle (remapped)."""
        self._last_twist = msg
        self._nav_drives = False
        if not self._is_forward_blocked(msg):
            self._cmd_vel_pub.publish(msg)

    def _safety_timer_callback(self):
        """20 Hz Timer: Null-Twist bei Cliff oder E-Stop, Alter der Eingaenge pruefen."""
        if self._hard_blocked:
            self._cmd_vel_pub.publish(Twist())
        self._stop_blocked_nav()

        stale = self._stale_topics()
        if stale and not self._sensors_stale:
            self._sensors_stale = True
            # Laufende Vorwaertsfahrt sofort beenden, Rueckwaerts + Drehung nicht unterbrechen
            if self._last_twist.linear.x > 0:
                self._cmd_vel_pub.publish(Twist())
            self.get_logger().warn(
                f"Kein aktueller Wert von {' und '.join(stale)} seit mehr als "
                f"{SENSOR_TIMEOUT_S:.1f} s! Vorwaertsfahrt blockiert."
            )
        elif not stale and self._sensors_stale:
            self._sensors_stale = False
            self.get_logger().info("Sensorwerte aktuell. Uebrige Sperren bleiben wirksam.")

    def send_final_stop(self):
        """Finaler Null-Twist beim Herunterfahren, solange der Kontext noch gueltig ist."""
        if not self.context.ok():
            return
        # Erst stoppen, dann melden: Die Logausgabe kann auf den Datentraeger warten.
        self._cmd_vel_pub.publish(Twist())
        self.get_logger().info("Shutdown: Finaler Stopp-Befehl gesendet.")
        # Ohne das Warten geht der Nullbefehl vereinzelt verloren, weil der Knoten den Publisher
        # gleich danach abbaut. Fehler beim Warten duerfen das Beenden nicht aufhalten.
        try:
            if not self._cmd_vel_pub.wait_for_all_acked(Duration(seconds=FINAL_STOP_ACK_S)):
                self.get_logger().warning("Finaler Stopp nicht von allen Empfaengern bestaetigt.")
        except Exception as e:
            self.get_logger().warning(f"Bestaetigung des finalen Stopps nicht pruefbar: {e}")


def _raise_keyboard_interrupt(_signum, _frame):
    raise KeyboardInterrupt


def main(args=None):
    # Eigene Signalbehandlung statt der von rclpy: Der rclpy-Handler faehrt den
    # Kontext bei SIGINT sofort herunter, danach laesst sich der finale
    # Null-Twist nicht mehr senden (on_shutdown-Callbacks laufen erst nach
    # rcl_shutdown). SIGTERM (Eskalation von ros2 launch) und SIGHUP (launch am
    # Terminal weggefallen) wie SIGINT behandeln.
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGTERM, _raise_keyboard_interrupt)
    signal.signal(signal.SIGHUP, _raise_keyboard_interrupt)
    node = CliffSafetyNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        # Weitere Signale (Strg+C im Terminal und SIGINT von ros2 launch kommen
        # beide an) duerfen das Aufraeumen nicht unterbrechen.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        node.send_final_stop()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
