"""CAN-Bridge (can_bridge_node.py) gegen die Signaldatenbank, ohne ROS 2 und ohne CAN-Bus.

Die Rahmen kommen aus der DBC. Die Gegenseite, das Senden in der Firmware, prueft
tests/gtest gegen dieselbe DBC. rclpy und der Socket sind durch Attrappen ersetzt.
"""

import importlib.util
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

SCRIPT = Path(__file__).parents[1] / "amr" / "scripts" / "can_bridge_node.py"
FRAME = "=IB3x8s"  # Rahmenformat von SocketCAN


class Message(SimpleNamespace):
    """Nachricht mit beliebigen, auch verschachtelten Feldern."""

    ULTRASOUND = 0
    POWER_SUPPLY_TECHNOLOGY_LION = 2

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value: object = defaultdict(float) if name.endswith("_covariance") else Message()
        setattr(self, name, value)
        return value


class FakeNode:
    def __init__(self, _name):
        self.sent, self.callbacks, self.warnings = {}, {}, []

    def create_publisher(self, _type, topic, _qos):
        messages = self.sent.setdefault(topic, [])
        return SimpleNamespace(publish=messages.append)

    def create_subscription(self, _type, topic, callback, _qos):
        self.callbacks[topic] = callback

    def create_timer(self, _period, _callback):
        pass

    def get_clock(self):
        return SimpleNamespace(now=lambda: SimpleNamespace(to_msg=lambda: 0))

    def get_logger(self):
        return SimpleNamespace(info=lambda _text: None, warn=self.warnings.append)


class FakeSocket:
    def __init__(self, *_args):
        self.frames: list[bytes] = []
        self.send = self.frames.append

    def bind(self, _address):
        pass

    def setblocking(self, _flag):
        pass


@pytest.fixture
def bridge(monkeypatch):
    """Echter Knoten mit Attrappen. Der Lese-Thread startet nicht, receive() ersetzt ihn."""
    contents: dict[str, dict[str, object]] = {
        "rclpy": {},
        "rclpy.executors": {"ExternalShutdownException": Exception},
        "rclpy.node": {"Node": FakeNode},
        "rclpy.qos": {"QoSProfile": Message, "ReliabilityPolicy": Message()},
        "geometry_msgs.msg": {"Point": Message},
        "sensor_msgs.msg": {"BatteryState": Message, "Imu": Message, "Range": Message},
        "std_msgs.msg": {"Bool": Message},
    }
    for name, attributes in contents.items():
        module = ModuleType(name)
        module.__dict__.update(attributes)
        monkeypatch.setitem(sys.modules, name, module)
    spec = importlib.util.spec_from_file_location("can_bridge_under_test", SCRIPT)
    assert spec and spec.loader
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    sockets = SimpleNamespace(socket=FakeSocket, AF_CAN=0, SOCK_RAW=0, CAN_RAW=0)
    threads = SimpleNamespace(Thread=lambda **_kwargs: SimpleNamespace(start=lambda: None))
    monkeypatch.setattr(script, "socket", sockets)
    monkeypatch.setattr(script, "threading", threads)
    return script.CanBridgeNode()


@pytest.fixture
def receive(bridge, db):
    """Kodiert eine Nachricht nach der DBC und gibt sie der Bridge."""

    def send(name, signals, length=None):
        message = db.get_message_by_name(name)
        data = message.encode(signals)
        dlc = len(data) if length is None else length
        bridge._frame_queue.put(struct.pack(FRAME, message.frame_id, dlc, data))
        bridge._dispatch_frames()

    return send


def test_range(bridge, receive):
    receive("SENSOR_RANGE", {"range_front": 0.5})
    (msg,) = bridge.sent["range/front"]
    assert msg.range == 0.5
    assert msg.header.frame_id == "ultrasonic_link"


@pytest.mark.parametrize("value", [1, 0])
def test_cliff(bridge, receive, value):
    receive("SENSOR_CLIFF", {"cliff_detected": value})
    assert [msg.data for msg in bridge.sent["cliff"]] == [bool(value)]


def test_imu_accel_and_heading(bridge, receive):
    receive("SENSOR_IMU_HEADING", {"heading": math.pi / 2})
    assert not bridge.sent["imu"]  # erst mit dem naechsten 0x130
    signals = {"accel_x": 0.25, "accel_y": -1.5, "accel_z": 9.81, "gyro_z": -1.57}
    receive("SENSOR_IMU_ACC", signals)
    (msg,) = bridge.sent["imu"]
    accel = msg.linear_acceleration
    assert (accel.x, accel.y, accel.z) == pytest.approx((0.25, -1.5, 9.81))
    assert msg.angular_velocity.z == pytest.approx(-1.57)
    assert 2 * math.atan2(msg.orientation.z, msg.orientation.w) == pytest.approx(math.pi / 2)


@pytest.mark.parametrize(
    ("voltage", "charge"), [(12.6, 1.0), (13.0, 1.0), (10.05, 0.5), (7.5, 0.0), (6.0, 0.0)]
)
def test_battery(bridge, receive, voltage, charge):
    signals = {"battery_voltage": voltage, "battery_current": -1.5, "battery_power": 18.9}
    receive("SENSOR_BATTERY", signals)
    (msg,) = bridge.sent["battery"]
    assert (msg.voltage, msg.current) == pytest.approx((voltage, -1.5))
    assert msg.percentage == pytest.approx(charge)


@pytest.mark.parametrize("value", [1, 0])
def test_battery_shutdown(bridge, receive, value):
    receive("SENSOR_BATTERY_SHUTDOWN", {"battery_shutdown": value})
    assert [msg.data for msg in bridge.sent["battery_shutdown"]] == [bool(value)]


@pytest.mark.parametrize(("servo_err", "warnings"), [(0, 0), (3, 1)])
def test_sensor_heartbeat(bridge, db, receive, servo_err, warnings):
    message = db.get_message_by_name("SENSOR_HEARTBEAT")
    signals = dict.fromkeys((signal.name for signal in message.signals), 0)
    receive("SENSOR_HEARTBEAT", signals | {"sensor_pca9685_ok": 1, "sensor_servo_err": servo_err})
    assert bridge.sensor_hb_count == 1
    assert len(bridge.warnings) == warnings


def test_short_frame_is_ignored(bridge, receive):
    receive("SENSOR_RANGE", {"range_front": 0.5}, length=3)
    receive("SENSOR_CLIFF", {"cliff_detected": 0}, length=0)
    assert bridge.frame_count == 2
    assert not any(bridge.sent.values())


@pytest.mark.parametrize(
    ("pan", "tilt", "expected"), [(12.5, -30, (12.5, -30)), (999, -999, (180, -180))]
)
def test_servo_command(bridge, db, pan, tilt, expected):
    bridge.callbacks["servo_cmd"](Message(x=pan, y=tilt))
    (frame,) = bridge.sock.frames
    can_id, dlc, data = struct.unpack(FRAME, frame)
    message = db.get_message_by_name("VCU_SERVO_COMMAND_LEGACY")
    assert (can_id, dlc) == (message.frame_id, message.length)
    signals = message.decode(data[:dlc])
    assert (signals["servo_pan_legacy"], signals["servo_tilt_legacy"]) == pytest.approx(expected)
