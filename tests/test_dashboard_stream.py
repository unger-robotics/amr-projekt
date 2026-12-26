"""Kamerabildstrom der dashboard_bridge (Port 8082), ohne ROS 2 und ohne Kamera.

Der echte MjpegHandler laeuft auf einem freien Port, die Bilder kommen aus dem Test.
"""

import http.client
import importlib.util
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from test_dashboard_deadman import FREMDMODULE, SCRIPTS

REPEAT_S = 0.3


@pytest.fixture
def stream(monkeypatch):
    """Server mit nachgebildeter Kamera; liefert Funktionen zum Senden und Lesen."""
    for name in FREMDMODULE:
        monkeypatch.setitem(sys.modules, name, MagicMock())
    sys.modules["rclpy.node"].Node = type("Node", (), {})
    spec = importlib.util.spec_from_file_location("bridge_stream", SCRIPTS / "dashboard_bridge.py")
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    monkeypatch.setattr(bridge, "MJPEG_REPEAT_S", REPEAT_S)

    node = bridge.DashboardBridge.__new__(bridge.DashboardBridge)
    node.lock = threading.Lock()
    node.jpeg_ready = threading.Condition(node.lock)
    node.latest_jpeg, node.jpeg_seq = None, 0
    encoded = SimpleNamespace(tobytes=lambda: node.image)
    monkeypatch.setattr(bridge.cv2, "imencode", lambda *_: (True, encoded))
    node.cv_bridge = MagicMock()
    node.cv_bridge.imgmsg_to_cv2.return_value.shape = (480, 640, 3)

    def camera(image):
        node.image = image
        node._image_cb(None)

    monkeypatch.setattr(bridge.MjpegHandler, "bridge_node", node)
    server = ThreadingHTTPServer(("127.0.0.1", 0), bridge.MjpegHandler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    clients = []

    def connect():
        client = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
        client.request("GET", "/stream")
        clients.append(client)
        response = client.getresponse()
        assert response.readline() == b"--frame\r\n"
        return response

    yield SimpleNamespace(camera=camera, connect=connect)
    for client in clients:
        client.close()
    server.shutdown()
    server.server_close()


def read_image(response):
    """Liest ein Bild samt folgender Trennzeile; der Browser zeigt es erst mit dieser an."""
    assert response.readline() == b"Content-Type: image/jpeg\r\n"
    length = int(response.readline().split(b":")[1])
    assert response.readline() == b"\r\n"
    image = response.read(length)
    assert response.readline() == b"\r\n" and response.readline() == b"--frame\r\n"
    return image


def test_jedes_bild_kommt_genau_einmal(stream):
    client = stream.connect()
    for number in range(5):
        image = b"bild-%d" % number
        stream.camera(image)
        assert read_image(client) == image


def test_jeder_client_erhaelt_alle_bilder(stream):
    clients = [stream.connect() for _ in range(3)]
    for image in (b"a", b"bb", b"ccc"):
        stream.camera(image)
        assert [read_image(client) for client in clients] == [image] * 3


def test_bild_kommt_sofort_und_wird_erst_nach_der_pause_wiederholt(stream):
    client = stream.connect()
    stream.camera(b"bild")
    start = time.monotonic()
    assert read_image(client) == b"bild"
    assert time.monotonic() - start < REPEAT_S / 2
    assert read_image(client) == b"bild"  # Kamera liefert nichts mehr
    assert time.monotonic() - start >= REPEAT_S * 0.9


def test_langsamer_client_ueberspringt_bilder(stream):
    """Der Strom sendet nach einer Pause das neueste Bild, nicht die verpassten."""
    stream.camera(b"alt")
    stream.camera(b"neu")
    assert read_image(stream.connect()) == b"neu"


def test_getrennter_client_beendet_seinen_thread(stream):
    before = threading.active_count()
    client = stream.connect()
    stream.camera(b"bild")
    read_image(client)
    assert threading.active_count() == before + 1
    client.close()
    deadline = time.monotonic() + 10 * REPEAT_S
    while threading.active_count() > before and time.monotonic() < deadline:
        time.sleep(0.02)
    assert threading.active_count() == before
