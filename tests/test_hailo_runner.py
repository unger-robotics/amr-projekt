"""Bildabruf des host_hailo_runner, ohne Kamera, OpenCV und Hailo-Hardware.

Die nachgebildete Kamera puffert wie der MJPEG-Strom: read() liefert das aelteste Bild.
"""

import importlib.util
import json
import queue
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from test_dashboard_deadman import SCRIPTS

FRIST_S = 3.0


class Kamera:
    """Ersatz fuer cv2.VideoCapture; None im Puffer bedeutet Stream-Abbruch."""

    def __init__(self):
        self.puffer: queue.Queue = queue.Queue()
        self.freigegeben = False

    def isOpened(self):  # noqa: N802 (Name aus OpenCV)
        return True

    def read(self):
        try:
            bild = self.puffer.get(timeout=0.1)
        except queue.Empty:
            bild = None
        return bild is not None, bild

    def release(self):
        self.freigegeben = True


@pytest.fixture
def runner(monkeypatch):
    for name in ("cv2", "numpy"):
        monkeypatch.setitem(sys.modules, name, MagicMock())
    spec = importlib.util.spec_from_file_location("runner_probe", SCRIPTS / "host_hailo_runner.py")
    assert spec and spec.loader
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    monkeypatch.setattr(modul, "RECONNECT_S", 0.05)
    return modul


def warte(bedingung):
    ende = time.monotonic() + FRIST_S
    while not bedingung():
        assert time.monotonic() < ende, "Frist abgelaufen"
        time.sleep(0.005)


def test_nur_das_neueste_bild_zaehlt(runner):
    kamera = Kamera()
    for nummer in range(20):
        kamera.puffer.put(nummer)
    with runner.LatestFrame(kamera) as frames:
        warte(lambda: frames._latest is not None and frames._latest[0] == 19)
        bild, erfasst = frames.take()
        assert bild == 19
        assert 0 <= time.time() - erfasst < FRIST_S


def test_jedes_bild_wird_hoechstens_einmal_entnommen(runner):
    kamera = Kamera()
    kamera.puffer.put("a")
    with runner.LatestFrame(kamera) as frames:
        assert frames.take()[0] == "a"
        threading.Timer(0.05, kamera.puffer.put, ["b"]).start()
        # Der Strom ist zwischendurch leer; take() wartet statt "a" zu wiederholen
        runner.cv2.VideoCapture.return_value = kamera
        assert frames.take()[0] == "b"


def test_neuverbindung_nach_abbruch(runner):
    alt, neu = Kamera(), Kamera()
    runner.cv2.VideoCapture.return_value = neu
    neu.puffer.put("nach dem Abbruch")
    alt.puffer.put(None)
    with runner.LatestFrame(alt) as frames:
        assert frames.take()[0] == "nach dem Abbruch"
        assert alt.freigegeben
        runner.cv2.VideoCapture.assert_called_with(runner.MJPEG_URL, runner.cv2.CAP_FFMPEG)
    assert neu.freigegeben


def test_ausgefallener_lese_thread_beendet_den_runner(runner, monkeypatch):
    """Ohne Lese-Thread darf der Runner nicht stumm weiterwarten."""
    monkeypatch.setattr(threading, "excepthook", lambda _: None)
    kamera = MagicMock()
    kamera.read.side_effect = ValueError
    with runner.LatestFrame(kamera) as frames, pytest.raises(RuntimeError, match="Lese-Thread"):
        frames.take()


def test_runner_wertet_aktuelle_bilder_aus(runner, monkeypatch):
    """run_hailo mit 5 Hz an einer Kamera mit 15 Bildern/s; Strg+C nach zwoelf Bildern."""
    kamera, ende = Kamera(), threading.Event()
    threads_vorher = threading.active_count()

    def filmen():
        while not ende.wait(1 / 15):
            kamera.puffer.put(SimpleNamespace(shape=(480, 640, 3), zeit=time.time()))

    alter, pakete = [], []

    def infer(eingabe):
        (bild,) = eingabe.values()
        alter.append(time.time() - bild.zeit)
        if len(alter) > 12:
            raise KeyboardInterrupt
        time.sleep(0.03)
        return {}

    hailo = MagicMock()
    hailo.InferVStreams.return_value.__enter__.return_value.infer = infer
    hailo.InferVStreams.return_value.__exit__.return_value = False
    hailo.VDevice.return_value.configure.return_value[0].activate.return_value.__exit__ = (
        lambda *_: False
    )
    monkeypatch.setitem(sys.modules, "hailo_platform", hailo)
    monkeypatch.setattr(runner, "preprocess", lambda bild: bild)
    runner.cv2.VideoCapture.return_value = kamera
    runner.cv2.rotate = lambda bild, _: bild
    runner.np.expand_dims = lambda bild, axis: bild
    udp = SimpleNamespace(sendto=lambda daten, _: pakete.append(json.loads(daten)))

    filmer = threading.Thread(target=filmen, daemon=True)
    filmer.start()
    try:
        with pytest.raises(KeyboardInterrupt):
            runner.run_hailo("modell.hef", 0.35, udp)
    finally:
        ende.set()
        filmer.join()

    assert max(alter[-5:]) < 0.5, alter  # ohne laufendes Lesen waeren es rund 1,5 s
    assert [p["seq"] for p in pakete] == list(range(12))
    assert all(p["capture_time"] <= p["timestamp"] for p in pakete)
    assert kamera.freigegeben and threading.active_count() == threads_vorher
