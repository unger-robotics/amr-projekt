"""Deadman der Bedien- und Leitstandsebene (FA-13), ohne ROS 2 und ohne WebSocket.

Prueft mit virtueller Uhr, dass dashboard_bridge.py nach dem letzten Lebenszeichen
rechtzeitig stoppt, und mit einer nachgebildeten Gegenstelle, dass Test 5.3 in
dashboard_latency_test.py ab dem letzten Lebenszeichen misst. Der Nachweis zu FA-13
entsteht erst mit IT-09 am laufenden Stack.
"""

import asyncio
import importlib.util
import json
import queue
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

SCRIPTS = Path(__file__).parents[1] / "amr" / "scripts"
FREMDMODULE = """numpy websockets cv2 cv_bridge rclpy rclpy.action rclpy.duration rclpy.node rclpy.qos
rclpy.signals geometry_msgs geometry_msgs.msg nav2_msgs nav2_msgs.action nav_msgs nav_msgs.msg
sensor_msgs sensor_msgs.msg std_msgs std_msgs.msg tf2_msgs tf2_msgs.msg""".split()


@pytest.fixture
def laden(monkeypatch):
    """Laedt ein Skript, Fremdmodule sind durch Attrappen ersetzt."""
    for name in FREMDMODULE:
        monkeypatch.setitem(sys.modules, name, MagicMock())
    monkeypatch.setattr(sys.modules["rclpy.node"], "Node", type("Node", (), {}))

    def _laden(name):
        spec = importlib.util.spec_from_file_location(f"{name}_probe", SCRIPTS / f"{name}.py")
        assert spec and spec.loader
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        return modul

    return _laden


@pytest.fixture
def bridge(laden, monkeypatch):
    """Bridge ohne __init__, mit virtueller Uhr in ms und Liste der Stoppzeiten."""
    modul = laden("dashboard_bridge")
    uhr = SimpleNamespace(ms=1_000_000)
    monkeypatch.setattr(modul, "time", SimpleNamespace(time=lambda: uhr.ms / 1000.0))
    knoten = modul.DashboardBridge.__new__(modul.DashboardBridge)
    knoten.lock = threading.Lock()
    knoten.last_cmd_time = knoten.last_heartbeat_time = 0.0
    knoten.deadman_stop_time = None
    knoten.dashboard_was_connected = False
    knoten.get_logger = MagicMock()
    stopps = []
    knoten.publish_stop = lambda: stopps.append(uhr.ms)
    return SimpleNamespace(knoten=knoten, uhr=uhr, stopps=stopps, modul=modul)


def _laufen(b, dauer_ms, phase_ms=0):
    """Laesst die Uhr laufen und ruft den Deadman in seinem Pruefraster auf."""
    raster = round(b.modul.DEADMAN_CHECK_S * 1000)
    ende = b.uhr.ms + dauer_ms
    b.uhr.ms += phase_ms
    while b.uhr.ms < ende:
        b.knoten._deadman_cb()
        b.uhr.ms += raster


@pytest.mark.parametrize("phase_ms", range(0, 50, 7))
def test_stopp_spaetestens_nach_timeout_und_raster(bridge, phase_ms):
    bridge.knoten.record_heartbeat()
    letztes = bridge.uhr.ms
    _laufen(bridge, 1000, phase_ms)
    assert 300 <= bridge.stopps[0] - letztes <= 351


def test_stopp_wird_hoechstens_alle_300_ms_wiederholt(bridge):
    bridge.knoten.record_heartbeat()
    _laufen(bridge, 3000)
    abstaende = [b - a for a, b in zip(bridge.stopps, bridge.stopps[1:], strict=False)]
    assert abstaende and min(abstaende) >= 300


def test_kein_stopp_ohne_verbindung_und_bei_laufendem_heartbeat(bridge):
    _laufen(bridge, 1000)
    for _ in range(10):
        bridge.knoten.record_heartbeat()
        _laufen(bridge, 200)
    assert bridge.stopps == []


def test_neue_unterbrechung_stoppt_wieder_sofort(bridge):
    bridge.knoten.record_heartbeat()
    _laufen(bridge, 400)
    bridge.knoten.record_heartbeat()
    letztes = bridge.uhr.ms
    _laufen(bridge, 400)
    assert len(bridge.stopps) == 2 and bridge.stopps[1] - letztes <= 351


def _messen(modul, verzug_s=None, faehrt=True):
    """Test 5.3 gegen eine Gegenstelle, die verzug_s nach dem letzten Heartbeat stoppt."""
    modul.DEADMAN_LAEUFE, modul.DEADMAN_FAHRT_S = 2, 0.2
    knoten = SimpleNamespace(cmd_vel_queue=queue.Queue(), get_logger=MagicMock())

    class Gegenstelle:
        stopp: asyncio.TimerHandle | None = None

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            if self.stopp:
                self.stopp.cancel()

        async def send(self, text):
            if json.loads(text)["op"] == "cmd_vel":
                if faehrt:
                    knoten.cmd_vel_queue.put((time.monotonic(), 0.05, 0.0))
                return
            if verzug_s is None:
                return
            if self.stopp:
                self.stopp.cancel()
            self.stopp = asyncio.get_running_loop().call_later(
                verzug_s, lambda: knoten.cmd_vel_queue.put((time.monotonic(), 0.0, 0.0))
            )

    modul.websockets = SimpleNamespace(connect=lambda _url: Gegenstelle())
    return asyncio.run(modul.test_deadman_timer("ws://probe", knoten))


@pytest.mark.parametrize(("verzug_s", "urteil"), [(0.35, "PASS"), (0.55, "FAIL")])
def test_messprogramm_zaehlt_ab_letztem_lebenszeichen(laden, verzug_s, urteil):
    ergebnis = _messen(laden("dashboard_latency_test"), verzug_s)
    assert ergebnis["result"] == urteil
    assert verzug_s * 1000 - 5 <= ergebnis["metrics"]["stopp_ms"] <= verzug_s * 1000 + 100
    assert len(ergebnis["metrics"]["stopp_ms_laeufe"]) == 2


@pytest.mark.parametrize(
    ("umstand", "grund"),
    [
        ({"verzug_s": None}, "kein Stopp-Twist"),
        ({"verzug_s": 0.02}, "nicht vom Deadman"),
        ({"verzug_s": 0.35, "faehrt": False}, "kein Fahrbefehl"),
    ],
)
def test_messprogramm_verwirft_ungueltige_laeufe(laden, umstand, grund):
    ergebnis = _messen(laden("dashboard_latency_test"), **umstand)
    assert ergebnis["result"] == "FAIL" and grund in ergebnis["metrics"]["fehler"]


def test_messprogramm_kennt_den_timeout_der_bridge(laden):
    timeout_s = laden("dashboard_bridge").DEADMAN_TIMEOUT_S
    assert timeout_s * 1000 == laden("dashboard_latency_test").DEADMAN_TIMEOUT_MS
