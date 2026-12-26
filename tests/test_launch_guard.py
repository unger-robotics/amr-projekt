"""Waechter launch_guard.py ohne ROS 2, mit nachgestelltem launch und nachgestellten Knoten.

Prueft, dass der Waechter den Stack nach dem Ende von launch geordnet beendet: zuerst die Sender des
Nullbefehls, danach die micro-ROS-Agenten. Er liest /proc, deshalb laufen die Tests nur unter Linux
(GitHub Actions, Container). Den Weg des Nullbefehls bis zum Fahrkern zeigt erst der Lauf am Stack.
"""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="launch_guard liest /proc")

GUARD = Path(__file__).parents[1] / "amr" / "scripts" / "launch_guard.py"
AGENT = "micro_ros_agent"
ROLLE = """import signal, sys, time
def ende(s, _):
    if sys.argv[1] == "sender": time.sleep(0.5)
    print(sys.argv[1], signal.Signals(s).name, time.monotonic(), flush=True)
    raise SystemExit
art = sys.argv[1]
if art == "haenger":
    signal.signal(signal.SIGINT, lambda *_: None)
    signal.signal(signal.SIGTERM, lambda *_: None)
elif art.endswith("_agent"):  # nicht ausschreiben: Der Waechter sucht den Namen in argv
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, ende)
elif art.startswith("aufraeumer"):  # wie cliff_safety_node nach SIGHUP: ignoriert weitere Signale
    def aufraeumen(s, _):
        for x in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(x, signal.SIG_IGN)
        time.sleep(60 if art == "aufraeumer_haengt" else 0.8)
        print(art, signal.Signals(s).name, time.monotonic(), flush=True)
        raise SystemExit
    signal.signal(signal.SIGHUP, aufraeumen)
else:
    if signal.getsignal(signal.SIGINT) != signal.SIG_IGN: signal.signal(signal.SIGINT, ende)
    signal.signal(signal.SIGTERM, ende)
print(art, "bereit", flush=True)
while True: time.sleep(0.05)
"""
# Startet Waechter und Rollen als Kinder, meldet deren PIDs und tut sonst nichts.
LAUNCH = """import os, signal, subprocess as sp, sys, time
if sys.argv[3] == "ja": signal.signal(signal.SIGINT, signal.SIG_IGN)
env = {**os.environ, "AMR_LAUNCH_PID": str(os.getpid())}
kinder = [sp.Popen([sys.executable, sys.argv[1]], env=env)]
kinder += [sp.Popen([sys.executable, "-u", "-c", sys.argv[2], r], env=env) for r in sys.argv[4:]]
print("pids", *[k.pid for k in kinder], flush=True)
signal.signal(signal.SIGINT, signal.SIG_IGN)
while True:
    for k in kinder: k.poll()
    time.sleep(0.02)
"""


def lebt(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] not in "ZX"
    except OSError:
        return False


def ignoriert(pid, signum):
    status = Path(f"/proc/{pid}/status").read_text().splitlines()
    maske = next(z for z in status if z.startswith("SigIgn")).split()[1]
    return bool(int(maske, 16) >> (signum - 1) & 1)


def warte(bedingung, sekunden):
    ende = time.monotonic() + sekunden
    while time.monotonic() < ende and not bedingung():
        time.sleep(0.02)
    return bedingung()


class Start:
    """Ein nachgestellter Stackstart; die Ausgabe der Rollen landet in einer Datei."""

    def __init__(self, protokoll):
        self.protokoll = protokoll
        self.launch = None
        self.pids = []

    def starten(self, *rollen, sigint_ignoriert=False):
        art = "ja" if sigint_ignoriert else "nein"
        with self.protokoll.open("w") as aus:
            self.launch = subprocess.Popen(
                [sys.executable, "-c", LAUNCH, str(GUARD), ROLLE, art, *rollen],
                stdout=aus,
                start_new_session=True,
            )
        assert warte(lambda: "pids" in self.text(), 10), self.text()
        zeile = next(z for z in self.text().splitlines() if z.startswith("pids"))
        self.pids = [int(pid) for pid in zeile.split()[1:]]
        assert warte(lambda: self.text().count("bereit") == len(rollen), 10), self.text()
        assert warte(self.waechter_bereit, 10), "Waechter startet nicht"

    @property
    def waechter(self):
        return self.pids[0]

    @property
    def rollen(self):
        return self.pids[1:]

    def waechter_bereit(self):
        """SIGHUP zu ignorieren ist die letzte Einstellung vor der Schleife."""
        return ignoriert(self.waechter, signal.SIGHUP)

    def text(self):
        return self.protokoll.read_text()

    def enden(self):
        """Rolle -> (Signal, Zeitpunkt)"""
        zeilen = [z.split() for z in self.text().splitlines()]
        return {z[0]: (z[1], float(z[2])) for z in zeilen if len(z) == 3 and z[0] != "pids"}

    def beendet(self, sekunden):
        """Waechter und alle Rollen sind innerhalb der Frist weg."""
        return warte(lambda: not any(map(lebt, self.pids)), sekunden)

    def aufraeumen(self):
        if self.launch is None:
            return
        for pid in (self.launch.pid, *self.pids):
            if lebt(pid):
                os.kill(pid, signal.SIGKILL)
        self.launch.wait()


@pytest.fixture
def start(tmp_path):
    laeufe: list[Start] = []

    def _start(*rollen, **optionen):
        lauf = Start(tmp_path / f"lauf{len(laeufe)}")
        laeufe.append(lauf)
        lauf.starten(*rollen, **optionen)
        return lauf

    yield _start
    for lauf in laeufe:
        lauf.aufraeumen()


@pytest.mark.parametrize("signum", [signal.SIGTERM, signal.SIGKILL])
def test_launch_faellt_weg_agent_endet_zuletzt(start, signum):
    lauf = start("sender", AGENT)
    lauf.launch.send_signal(signum)
    assert lauf.beendet(4)
    enden = lauf.enden()
    assert enden["sender"][0] == "SIGINT"
    assert enden[AGENT][0] == "SIGTERM"
    assert enden[AGENT][1] > enden["sender"][1]


def test_launch_faellt_waehrend_strg_c_weg(start):
    lauf = start("sender", AGENT)
    for pid in lauf.pids[:2]:  # Waechter und Sender
        os.kill(pid, signal.SIGINT)
    time.sleep(0.2)
    lauf.launch.kill()
    assert lauf.beendet(4)
    enden = lauf.enden()
    assert enden["sender"][0] == "SIGINT"
    assert enden[AGENT][0] == "SIGTERM"
    assert enden[AGENT][1] > enden["sender"][1]


def test_haengender_knoten_wird_hart_beendet(start):
    lauf = start("sender", "haenger", AGENT)
    beginn = time.monotonic()
    lauf.launch.kill()
    assert lauf.beendet(14)
    assert time.monotonic() - beginn > 6.5  # beide Fristen vor SIGKILL sind abgelaufen
    enden = lauf.enden()
    assert enden["sender"][0] == "SIGINT"
    assert enden[AGENT][0] == "SIGTERM"
    assert "haenger" not in enden


def test_agent_wartet_auf_aufraeumenden_knoten(start):
    """Start am Terminal: Der Knoten raeumt nach SIGHUP schon auf und ignoriert SIGINT und SIGTERM."""
    lauf = start("aufraeumer", AGENT)
    os.kill(lauf.rollen[0], signal.SIGHUP)
    assert warte(lambda: ignoriert(lauf.rollen[0], signal.SIGHUP), 2)
    lauf.launch.kill()
    assert lauf.beendet(4)
    enden = lauf.enden()
    assert enden["aufraeumer"][0] == "SIGHUP"  # selbst beendet, nicht per SIGKILL
    assert enden[AGENT][0] == "SIGTERM"
    assert enden[AGENT][1] > enden["aufraeumer"][1]


def test_haengendes_aufraeumen_ist_begrenzt(start):
    lauf = start("aufraeumer_haengt", AGENT)
    os.kill(lauf.rollen[0], signal.SIGHUP)
    assert warte(lambda: ignoriert(lauf.rollen[0], signal.SIGHUP), 2)
    beginn = time.monotonic()
    lauf.launch.kill()
    assert lauf.beendet(5)
    assert time.monotonic() - beginn > 2  # die Frist fuer SIGTERM ist abgelaufen
    enden = lauf.enden()
    assert enden[AGENT][0] == "SIGTERM"
    assert "aufraeumer_haengt" not in enden


def test_ignoriertes_sigint_wird_zu_sigterm(start):
    """Start aus einem Skript mit &: Die Knoten erben SIGINT als ignoriert."""
    lauf = start("sender", AGENT, sigint_ignoriert=True)
    lauf.launch.kill()
    assert lauf.beendet(4)
    enden = lauf.enden()
    assert enden["sender"][0] == enden[AGENT][0] == "SIGTERM"
    assert enden[AGENT][1] > enden["sender"][1]


def test_fremder_start_laeuft_weiter(start):
    eigener = start("sender", AGENT)
    fremder = start("sender", AGENT)
    eigener.launch.kill()
    assert eigener.beendet(4)
    time.sleep(0.3)
    assert all(map(lebt, (fremder.launch.pid, *fremder.pids)))
    assert not fremder.enden()


def test_waechter_bleibt_bei_strg_c_bis_zuletzt(start):
    lauf = start("sender", AGENT)
    os.kill(lauf.waechter, signal.SIGINT)
    time.sleep(0.5)
    assert all(map(lebt, lauf.pids))
    assert not lauf.enden()
    for pid in lauf.rollen:
        os.kill(pid, signal.SIGTERM)
    assert warte(lambda: not lebt(lauf.waechter), 2)
    assert lebt(lauf.launch.pid)
