"""Altersueberwachung in cliff_safety_node.py, ohne ROS 2: rclpy ist durch Attrappen ersetzt."""

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

SCRIPT = Path(__file__).parents[1] / "amr" / "scripts" / "cliff_safety_node.py"


@dataclass
class Vector3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


@dataclass
class Twist:
    linear: Vector3 = field(default_factory=Vector3)
    angular: Vector3 = field(default_factory=Vector3)


@dataclass
class Bool:
    data: bool = False


@dataclass
class String:
    data: str = ""


@dataclass
class Range:
    range: float = 0.0


class FakeNode:
    """Merkt sich Callbacks und gesendete Nachrichten je Topic."""

    def __init__(self, _name):
        self.callbacks, self.sent, self.timers, self.logs = {}, {}, [], []

    def create_subscription(self, _type, topic, callback, _qos):
        self.callbacks[topic] = callback

    def create_publisher(self, _type, topic, _qos):
        messages = self.sent.setdefault(topic, [])
        return SimpleNamespace(publish=messages.append)

    def create_timer(self, period, callback):
        self.timers.append((period, callback))

    def get_logger(self):
        return SimpleNamespace(info=self.logs.append, warn=self.logs.append)


def twist(v=0.0, w=0.0):
    return Twist(Vector3(x=v), Vector3(z=w))


FORWARD, REVERSE, TURN, STOP = twist(0.1), twist(-0.1), twist(0.0, 0.5), twist()


class Robot:
    """Knoten mit virtueller Uhr. Der Timer laeuft mit 20 Hz wie im Betrieb."""

    def __init__(self, node):
        self.node, self.now = node, 1000.0
        self.cliff, self.sonar = None, None  # None: Topic kommt nicht
        ((period, self.tick),) = node.timers
        assert period == 0.05

    @property
    def cmd_vel(self):
        return self.node.sent["/cmd_vel"]

    def run(self, seconds):
        for step in range(round(seconds / 0.05)):
            self.now += 0.05
            if self.cliff is not None:
                self.node.callbacks["/cliff"](Bool(self.cliff))
            if self.sonar is not None and step % 2 == 0:
                self.node.callbacks["/range/front"](Range(self.sonar))
            self.tick()

    def drive(self, command, topic="/nav_cmd_vel"):
        """Sendet einen Fahrbefehl und liefert, was davon auf /cmd_vel ankommt."""
        self.cmd_vel.clear()
        self.node.callbacks[topic](command)
        return list(self.cmd_vel)


@pytest.fixture
def robot(monkeypatch):
    def module(name, **members):
        fake = ModuleType(name)
        fake.__dict__.update(members)
        monkeypatch.setitem(sys.modules, name, fake)

    module("rclpy")
    module("rclpy.duration", Duration=object)
    module("rclpy.executors", ExternalShutdownException=type("Shutdown", (Exception,), {}))
    module("rclpy.node", Node=FakeNode)
    module(
        "rclpy.qos",
        QoSProfile=lambda **kwargs: kwargs,
        ReliabilityPolicy=SimpleNamespace(BEST_EFFORT=1, RELIABLE=2),
    )
    module("rclpy.signals", SignalHandlerOptions=object)
    for package, members in (
        ("geometry_msgs", {"Twist": Twist}),
        ("sensor_msgs", {"Range": Range}),
        ("std_msgs", {"Bool": Bool, "String": String}),
    ):
        module(package)
        module(package + ".msg", **members)

    spec = importlib.util.spec_from_file_location("cliff_safety_node_under_test", SCRIPT)
    assert spec and spec.loader
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    result = Robot(script.CliffSafetyNode())
    monkeypatch.setattr(script, "time", SimpleNamespace(monotonic=lambda: result.now))
    return result


def ready(robot):
    robot.cliff, robot.sonar = False, 1.0
    robot.run(0.2)
    assert robot.drive(FORWARD) == [FORWARD]


@pytest.mark.parametrize("topic", ["/nav_cmd_vel", "/dashboard_cmd_vel"])
def test_vorwaerts_erst_mit_beiden_sensorwerten(robot, topic):
    robot.run(2)
    assert robot.drive(FORWARD, topic) == []
    for command in (REVERSE, TURN, STOP):
        assert robot.drive(command, topic) == [command]
    robot.cliff = False
    robot.run(2)
    assert robot.drive(FORWARD, topic) == []
    robot.cliff, robot.sonar = None, 1.0
    robot.run(2)
    assert robot.drive(FORWARD, topic) == []
    robot.cliff = False
    robot.run(0.1)
    assert robot.drive(FORWARD, topic) == [FORWARD]


@pytest.mark.parametrize("ausfall", ["cliff", "sonar"])
@pytest.mark.parametrize("topic", ["/nav_cmd_vel", "/dashboard_cmd_vel"])
def test_ausfall_eines_topics_stoppt_vorwaertsfahrt(robot, ausfall, topic):
    ready(robot)
    robot.drive(FORWARD, topic)
    setattr(robot, ausfall, None)
    robot.cmd_vel.clear()
    robot.run(0.4)
    assert robot.cmd_vel == [] and robot.drive(FORWARD, topic) == [FORWARD]
    robot.cmd_vel.clear()
    robot.run(0.25)
    assert robot.cmd_vel == [STOP]  # genau ein Stopp, ohne neuen Fahrbefehl
    assert robot.drive(FORWARD, topic) == []
    assert robot.drive(twist(0.1, 0.5), topic) == []  # Kurve vorwaerts
    for command in (REVERSE, TURN, STOP):
        assert robot.drive(command, topic) == [command]
    name = {"cliff": "/cliff", "sonar": "/range/front"}[ausfall]
    assert [line for line in robot.node.logs if f"Wert von {name} seit" in line]


@pytest.mark.parametrize("command", [REVERSE, TURN, STOP])
def test_ausfall_unterbricht_rueckwaerts_und_drehen_nicht(robot, command):
    ready(robot)
    robot.drive(command)
    robot.cliff = robot.sonar = None
    robot.cmd_vel.clear()
    robot.run(2)
    assert robot.cmd_vel == [] and robot.drive(command) == [command]


def test_freigabe_ohne_wiederanlauf(robot):
    ready(robot)
    robot.sonar = None
    robot.run(1)
    robot.cmd_vel.clear()
    robot.sonar = 1.0
    robot.run(1)
    assert robot.cmd_vel == []  # faehrt erst mit neuem Fahrbefehl weiter
    assert robot.drive(FORWARD) == [FORWARD]
    robot.sonar = None
    robot.run(1)
    assert robot.cmd_vel[-1] == STOP  # auch der zweite Ausfall stoppt


def test_gleichmaessige_sensorwerte_sperren_nie(robot):
    ready(robot)
    for _ in range(1200):  # 60 s
        robot.run(0.05)
        assert robot.drive(FORWARD) == [FORWARD]


def test_kante_und_hindernis_gelten_weiter(robot):
    ready(robot)
    robot.sonar = 0.05
    robot.run(0.1)
    assert robot.drive(FORWARD) == [] and robot.drive(REVERSE) == [REVERSE]
    robot.sonar = 1.0
    robot.run(0.1)
    robot.cliff = True
    robot.run(0.1)
    for command in (FORWARD, REVERSE, TURN):
        assert robot.drive(command) == []
    robot.cliff = None  # letzter Wert war Kante: Sperre in alle Richtungen bleibt
    robot.run(2)
    assert robot.drive(REVERSE) == [] and robot.node.sent["/audio/play"] == [String("cliff_alarm")]
