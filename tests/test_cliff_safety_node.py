"""Sperren in cliff_safety_node.py und Messprogramm zu T-07, ohne ROS 2.

rclpy ist durch Attrappen ersetzt. T-07 (cliff_latency_test.py) laeuft gegen den echten
Sicherheitsknoten und gegen gestoerte Fassungen davon. Der Nachweis zu SIA-01 entsteht
erst mit T-07 am Roboter.
"""

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

SCRIPTS = Path(__file__).parents[1] / "amr" / "scripts"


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


@dataclass
class GoalStatusArray:
    status_list: list = field(default_factory=list)


# Zahlenwerte aus action_msgs/msg/GoalStatus
ACCEPTED, EXECUTING, CANCELING, SUCCEEDED, CANCELED, ABORTED = range(1, 7)
GoalStatus = SimpleNamespace(
    STATUS_ACCEPTED=ACCEPTED, STATUS_EXECUTING=EXECUTING, STATUS_CANCELING=CANCELING
)


class FakeNode:
    """Merkt sich Callbacks und gesendete Nachrichten je Topic."""

    def __init__(self, _name):
        self.callbacks, self.sent, self.timers, self.logs = {}, {}, [], []

    def create_subscription(self, _type, topic, callback, _qos, raw=False):
        self.callbacks[topic] = callback

    def create_publisher(self, _type, topic, _qos):
        messages = self.sent.setdefault(topic, [])
        return SimpleNamespace(publish=messages.append)

    def create_timer(self, period, callback):
        self.timers.append((period, callback))

    def get_logger(self):
        log = self.logs.append
        return SimpleNamespace(info=log, warn=log, error=log)


def load(name):
    """Laedt ein Skript aus amr/scripts gegen die Attrappen."""
    spec = importlib.util.spec_from_file_location(f"{name}_under_test", SCRIPTS / f"{name}.py")
    assert spec and spec.loader
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def twist(v=0.0, w=0.0):
    return Twist(Vector3(x=v), Vector3(z=w))


FORWARD, REVERSE, TURN, STOP = twist(0.1), twist(-0.1), twist(0.0, 0.5), twist()


class Robot:
    """Knoten mit virtueller Uhr. Der Timer laeuft mit 20 Hz wie im Betrieb."""

    def __init__(self, node):
        self.node, self.now = node, 1000.0
        self.cliff, self.sonar = None, None  # None: Topic kommt nicht
        self.navigator, self.ziele = True, set()  # False: bt_navigator ausgefallen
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
            self.rueckmeldung()
            self.tick()

    def rueckmeldung(self):
        """Laufende Rueckmeldung des bt_navigator zu jedem aktiven Ziel."""
        for action in self.ziele if self.navigator else ():
            self.node.callbacks[f"/{action}/_action/feedback"](b"")

    def nav_goals(self, *status, action="navigate_to_pose"):
        """Meldet den Stand der Nav2-Ziele, wie ihn der Aktionsserver veroeffentlicht."""
        goals = GoalStatusArray([SimpleNamespace(status=s) for s in status])
        self.node.callbacks[f"/{action}/_action/status"](goals)
        aktiv = {ACCEPTED, EXECUTING, CANCELING} & set(status)
        (self.ziele.add if aktiv else self.ziele.discard)(action)
        self.rueckmeldung()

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
        DurabilityPolicy=SimpleNamespace(TRANSIENT_LOCAL=1),
    )
    module("rclpy.signals", SignalHandlerOptions=object)
    for package, members in (
        ("action_msgs", {"GoalStatus": GoalStatus, "GoalStatusArray": GoalStatusArray}),
        ("geometry_msgs", {"Twist": Twist}),
        ("nav_msgs", {"Odometry": object}),
        ("nav2_msgs", {}),
        ("sensor_msgs", {"Range": Range}),
        ("std_msgs", {"Bool": Bool, "String": String}),
    ):
        module(package)
        module(package + ".msg", **members)

    action = SimpleNamespace(Impl=SimpleNamespace(FeedbackMessage=object))
    module("nav2_msgs.action", NavigateToPose=action, NavigateThroughPoses=action)

    script = load("cliff_safety_node")
    result = Robot(script.CliffSafetyNode())
    monkeypatch.setattr(script, "time", SimpleNamespace(monotonic=lambda: result.now))
    result.nav_goals(EXECUTING)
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


@pytest.mark.parametrize("ende", [SUCCEEDED, CANCELED, ABORTED])
def test_nav2_faehrt_nur_mit_aktivem_ziel(robot, ende):
    """VZ-20: Der Regler sendet nach dem Ende des Ziels weiter."""
    ready(robot)
    robot.cmd_vel.clear()
    robot.nav_goals(ende)
    assert robot.cmd_vel == [STOP]  # sofort, ohne Nullbefehl aus Nav2
    for command in (FORWARD, REVERSE, TURN):
        assert robot.drive(command) == []
    assert robot.drive(STOP) == [STOP]
    assert len([line for line in robot.node.logs if "ohne aktives Navigationsziel" in line]) == 1
    robot.nav_goals(ende, ACCEPTED)  # aeltere Ziele bleiben in der Liste
    assert robot.drive(FORWARD) == [FORWARD]


@pytest.mark.parametrize("status", [ACCEPTED, EXECUTING, CANCELING])
def test_aktive_ziele_geben_nav2_frei(robot, status):
    ready(robot)
    robot.nav_goals(ABORTED)
    robot.nav_goals(ABORTED, status)
    assert robot.drive(FORWARD) == [FORWARD]


def test_nav2_gesperrt_bis_zum_ersten_ziel(robot):
    ready(robot)
    robot.nav_goals()
    assert robot.drive(FORWARD) == []


def test_zweite_nav2_aktion_zaehlt_eigenstaendig(robot):
    ready(robot)
    robot.nav_goals(EXECUTING, action="navigate_through_poses")
    robot.cmd_vel.clear()
    robot.nav_goals(SUCCEEDED)
    assert robot.cmd_vel == [] and robot.drive(FORWARD) == [FORWARD]
    robot.cmd_vel.clear()
    robot.nav_goals(SUCCEEDED, action="navigate_through_poses")
    assert robot.cmd_vel == [STOP] and robot.drive(FORWARD) == []


def test_ende_des_ziels_stoert_die_bedienung_nicht(robot):
    ready(robot)
    assert robot.drive(FORWARD, "/dashboard_cmd_vel") == [FORWARD]
    robot.cmd_vel.clear()
    robot.nav_goals(ABORTED)
    assert robot.cmd_vel == []  # kein Stopp mitten in der Fahrt mit dem Dashboard
    assert robot.drive(FORWARD) == []  # verwaister Regler bleibt gesperrt
    assert robot.drive(FORWARD, "/dashboard_cmd_vel") == [FORWARD]


def test_aktives_ziel_hebt_andere_sperren_nicht_auf(robot):
    ready(robot)
    robot.cliff = True
    robot.run(0.1)
    robot.nav_goals(EXECUTING)
    assert robot.drive(FORWARD) == [] and robot.drive(TURN) == []


def test_ausfall_des_navigators_stoppt_die_fahrt(robot):
    """VZ-21: Der bt_navigator stuerzt ab, sein letzter Stand bleibt "aktiv"."""
    ready(robot)
    robot.navigator = False
    robot.cmd_vel.clear()
    robot.run(0.45)
    assert robot.cmd_vel == [] and robot.drive(FORWARD) == [FORWARD]
    robot.cmd_vel.clear()
    robot.run(0.1)
    assert robot.cmd_vel == [STOP]  # ohne neuen Fahrbefehl, hoechstens 0,55 s nach dem Ausfall
    for command in (FORWARD, REVERSE, TURN):
        assert robot.drive(command) == []
    assert robot.drive(STOP) == [STOP]
    assert (
        len([line for line in robot.node.logs if "ohne Rueckmeldung des Navigators" in line]) == 1
    )
    robot.cmd_vel.clear()
    robot.run(5)
    assert robot.cmd_vel == []  # genau ein Stopp
    assert robot.drive(FORWARD, "/dashboard_cmd_vel") == [FORWARD]


def test_navigator_kehrt_zurueck_ohne_wiederanlauf(robot):
    ready(robot)
    for ausfall in (1, 2):  # auch der zweite Ausfall stoppt und wird gemeldet
        robot.navigator = False
        robot.run(1)
        assert robot.cmd_vel[-1] == STOP and robot.drive(FORWARD) == []
        assert len([z for z in robot.node.logs if "ohne Rueckmeldung" in z]) == ausfall
        robot.navigator = True
        robot.cmd_vel.clear()
        robot.run(1)
        assert robot.cmd_vel == []  # faehrt erst mit neuem Fahrbefehl weiter
        assert robot.drive(FORWARD) == [FORWARD]


def test_ausfall_des_navigators_stoert_die_bedienung_nicht(robot):
    ready(robot)
    robot.drive(FORWARD, "/dashboard_cmd_vel")
    robot.navigator = False
    robot.cmd_vel.clear()
    robot.run(2)
    assert robot.cmd_vel == [] and robot.drive(FORWARD) == []
    assert robot.drive(FORWARD, "/dashboard_cmd_vel") == [FORWARD]


def test_rueckmeldung_ohne_aktives_ziel_gibt_nicht_frei(robot):
    ready(robot)
    robot.nav_goals(ABORTED)
    robot.node.callbacks["/navigate_to_pose/_action/feedback"](b"")
    assert robot.drive(FORWARD) == []


def test_ziel_ohne_rueckmeldung_gibt_nicht_frei(robot):
    """Die Rueckmeldung zu einer Aktion belegt nichts ueber das Ziel der anderen."""
    ready(robot)
    robot.navigator = False
    robot.nav_goals(SUCCEEDED)
    robot.nav_goals(EXECUTING, action="navigate_through_poses")
    assert robot.drive(FORWARD) == []


class Messfahrt:
    """T-07 und Sicherheitsknoten an gemeinsamen Topics, 10-ms-Schritte, einfaches Fahrzeug."""

    def __init__(self, robot, monkeypatch):
        self.robot, self.x, self.v = robot, 0.0, 0.0
        script = load("cliff_latency_test")
        uhr = SimpleNamespace(
            time=lambda: robot.now, monotonic=lambda: robot.now, sleep=self._schlafen
        )
        monkeypatch.setattr(script, "time", uhr)
        self.test = script.CliffLatencyTest()
        self.sicherheit = dict(robot.node.callbacks)  # fuer Stoerungen austauschbar
        self.gelesen = {}
        self.x_kante = None  # Ort bei der ersten Kantenmeldung

    def _schlafen(self, sekunden):
        self.robot.now += sekunden

    def _zustellen(self):
        """Verteilt gesendete Nachrichten, bis keine neuen mehr entstehen."""
        offen = True
        while offen:
            offen = False
            for knoten in (self.robot.node, self.test):
                for topic, gesendet in knoten.sent.items():
                    ab = self.gelesen.get((id(knoten), topic), 0)
                    self.gelesen[id(knoten), topic] = len(gesendet)
                    for msg in gesendet[ab:]:
                        offen = True
                        if topic == "/cmd_vel":
                            self.v = msg.linear.x
                        for callbacks in (self.sicherheit, self.test.callbacks):
                            callbacks.get(topic, lambda _msg: None)(msg)

    def fahren(self, kante_bei_s, dauer_s=3.0):
        """Faehrt los und meldet ab kante_bei_s eine Kante; liefert das Ergebnis von T-07."""
        ((_, watchdog),) = self.test.timers
        for schritt in range(round(dauer_s * 100)):
            self.robot.now += 0.01
            self.x += self.v * 0.01
            if schritt % 5 == 0:
                kante = Bool(schritt >= kante_bei_s * 100)
                if kante.data and self.x_kante is None:
                    self.x_kante = self.x
                self.test.callbacks["/cliff"](kante)
                self.sicherheit["/cliff"](kante)
                self.sicherheit["/range/front"](Range(1.0))
                pose = SimpleNamespace(position=Vector3(self.x))
                self.test.callbacks["/odom"](SimpleNamespace(pose=SimpleNamespace(pose=pose)))
                self.sicherheit.get("timer", self.robot.tick)()
            self._zustellen()
            watchdog()
            self._zustellen()
            if self.test.done:
                break
        return self.test.result


@pytest.fixture
def messfahrt(robot, monkeypatch):
    return Messfahrt(robot, monkeypatch)


def test_t07_besteht_mit_kantenstopp_des_sicherheitsknotens(messfahrt):
    ergebnis = messfahrt.fahren(kante_bei_s=1.0)
    assert ergebnis["result"] == "PASS" and ergebnis["metrics"]["latenz_ms"] == 0.0
    assert messfahrt.x > 0.15 and messfahrt.v == 0.0
    # Der Stopp stammt vom Sicherheitsknoten, T-07 hat selbst nichts auf /cmd_vel gesendet
    assert messfahrt.test.sent["/cmd_vel"] == []
    assert messfahrt.test.sent["/dashboard_cmd_vel"][-1] == STOP


def test_t07_erkennt_ausfall_des_kantenstopps(messfahrt):
    """Der Knoten leitet weiter, reagiert aber nicht auf die Kante (VZ-17)."""
    kante = messfahrt.sicherheit["/cliff"]
    messfahrt.sicherheit["/cliff"] = lambda _msg: kante(Bool(False))
    _nicht_bestanden(messfahrt)


def test_t07_erkennt_haengenden_sicherheitsknoten(messfahrt):
    """Der Knoten haengt ab der Kante: Ein Nullbefehl auf /dashboard_cmd_vel kaeme nicht durch."""
    original = dict(messfahrt.sicherheit)

    def haengt(topic):
        def callback(msg):
            if messfahrt.test.phase in ("wait_odom", "driving"):
                original[topic](msg)

        return callback

    messfahrt.sicherheit = {topic: haengt(topic) for topic in original}
    messfahrt.sicherheit["timer"] = lambda: None
    _nicht_bestanden(messfahrt)


def _nicht_bestanden(messfahrt):
    ergebnis = messfahrt.fahren(kante_bei_s=1.0)
    assert ergebnis["result"] == "FAIL" and ergebnis["metrics"]["latenz_ms"] is None
    assert "kein Nullbefehl des cliff_safety_node" in ergebnis["metrics"]["fehler"]
    # Eigener Stopp nach 100 ms: bei 0,2 m/s 2 cm hinter der Kantenmeldung
    assert messfahrt.v == 0.0 and messfahrt.test.sent["/cmd_vel"][0] == STOP
    assert messfahrt.x - messfahrt.x_kante == pytest.approx(0.02, abs=0.0021)


@pytest.mark.parametrize(("verzug_s", "urteil"), [(0.03, "PASS"), (0.07, "FAIL")])
def test_t07_wertet_spaeten_stopp_nach_der_grenze(messfahrt, verzug_s, urteil):
    """Der Knoten verarbeitet die Kante erst nach verzug_s und leitet bis dahin weiter."""
    kante, takt, faellig = messfahrt.sicherheit["/cliff"], messfahrt.test.timers, []

    def verspaetet(msg):
        if msg.data:
            faellig.append(messfahrt.robot.now + verzug_s)
        else:
            kante(msg)

    ((periode, watchdog),) = takt

    def schritt():
        if faellig and messfahrt.robot.now >= faellig[0] - 1e-6:
            faellig.clear()
            kante(Bool(True))
        else:
            watchdog()

    messfahrt.sicherheit["/cliff"], takt[:] = verspaetet, [(periode, schritt)]
    ergebnis = messfahrt.fahren(kante_bei_s=1.0)
    assert ergebnis["result"] == urteil
    assert ergebnis["metrics"]["latenz_ms"] == pytest.approx(verzug_s * 1000, abs=0.1)


@pytest.mark.parametrize("vorher", [None, False])
def test_t07_faehrt_nicht_los_wenn_kante_anliegt(messfahrt, vorher):
    if vorher is not None:
        messfahrt.test.callbacks["/cliff"](Bool(vorher))
    assert messfahrt.fahren(kante_bei_s=0.0) is None
    assert messfahrt.x == 0.0 and messfahrt.test.phase == "wait_odom"
    assert messfahrt.test.sent["/dashboard_cmd_vel"] == []
