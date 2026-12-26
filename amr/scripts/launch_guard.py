#!/usr/bin/env python3
"""Beendet den Stack geordnet, wenn ros2 launch selbst wegfaellt (SIGTERM, SIGKILL, Absturz).

launch beendet seine Knoten nur nach SIGINT. Faellt es anders weg, liefen alle Knoten verwaist weiter,
der Antrieb fuehre mit dem letzten Sender weiter, und ein neuer Start traefe auf belegte serielle Ports.
full_stack.launch.py startet diesen Waechter als erstes Kind und kennzeichnet alle Prozesse des Starts
mit der Umgebungsvariable AMR_LAUNCH_PID. Aendert sich die Eltern-PID, ist launch beendet. Dann gilt
dieselbe Reihenfolge wie in amr/docker/stop_guard.py:

  1. SIGINT an alle ausser den micro-ROS-Agenten; die Knoten senden ihren finalen Nullbefehl
  2. SIGTERM an alle, die danach noch laufen, weiter ohne die Agenten
  3. SIGTERM an die Agenten, sie uebertragen den Nullbefehl und enden deshalb zuletzt
  4. SIGKILL an den Rest

Strg+C und docker stop beendet launch bzw. stop_guard.py. Der Waechter bleibt dabei bis zuletzt und
greift nur ein, falls launch waehrend des Beendens wegfaellt. Kein ROS-Knoten, sendet selbst nichts.
"""

import contextlib
import os
import signal
import sys
import time
from pathlib import Path
from typing import NamedTuple

MARK = "AMR_LAUNCH_PID"
AGENT = b"micro_ros_agent"
WATCH_S = 0.05
POLL_S = 0.02
INT_TIMEOUT_S = 5.0  # wie sigterm_timeout von launch
TERM_TIMEOUT_S = 2.0  # je Stufe 2 und 3
AGENT_SEND_S = 0.2  # Zeit der Agenten, den Nullbefehl nach dem Ende des Senders zu uebertragen


class Process(NamedTuple):
    pid: int
    name: str
    agent: bool
    ignored: int  # Signalmaske SigIgn

    def ignores(self, signum):
        return bool(self.ignored >> (signum - 1) & 1)


def stack(mark):
    """Alle lebenden Prozesse dieses Starts ausser dem Waechter."""
    found = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            if mark not in (entry / "environ").read_bytes().split(b"\0"):
                continue
            argv = (entry / "cmdline").read_bytes()
            status = (entry / "status").read_text(errors="replace")
        except OSError:
            continue  # inzwischen beendet oder fremder Benutzer
        fields = dict(line.split(":\t", 1) for line in status.splitlines() if ":\t" in line)
        if not argv or fields["State"][0] in "ZX":
            continue
        ignored = int(fields["SigIgn"], 16)
        found.append(Process(int(entry.name), fields["Name"], AGENT in argv, ignored))
    return found


def request_end(mark, signum, agents, timeout):
    """Signal einmal an jeden passenden Prozess, dann auf deren Ende warten. Liefert den Rest."""
    asked = set()
    deadline = time.monotonic() + timeout
    while True:
        running = [p for p in stack(mark) if p.agent == agents]
        for p in running:
            if p.pid not in asked and not p.ignores(signum):
                asked.add(p.pid)
                with contextlib.suppress(ProcessLookupError):
                    os.kill(p.pid, signum)
        # Knoten ignorieren beim Aufraeumen weitere Signale. Hat SIGHUP das Aufraeumen ausgeloest,
        # erreicht sie hier kein Signal mehr: Bei SIGTERM deshalb auf alle warten, sonst enden die
        # Agenten vor dem Nullbefehl. SIGINT kann dauerhaft ignoriert sein (Start mit &).
        left = [p for p in running if p.pid in asked or signum == signal.SIGTERM]
        if not left or time.monotonic() >= deadline:
            return left
        time.sleep(POLL_S)


def report(text):
    """In die Containerausgabe (docker logs): Die eigene Ausgabe liest nach dem Ende von launch niemand."""
    with contextlib.suppress(OSError):
        fd = os.open("/proc/1/fd/1", os.O_WRONLY | os.O_NONBLOCK | os.O_NOCTTY)
        try:
            os.write(fd, f"launch_guard: {text}\n".encode())
        finally:
            os.close(fd)


def end_stack(launch, mark):
    """Stack beenden. Meldung erst danach, die Ausgabe kann auf den Datentraeger warten."""
    start = time.monotonic()
    request_end(mark, signal.SIGINT, False, INT_TIMEOUT_S)
    request_end(mark, signal.SIGTERM, False, TERM_TIMEOUT_S)
    time.sleep(AGENT_SEND_S)
    request_end(mark, signal.SIGTERM, True, TERM_TIMEOUT_S)
    left = stack(mark)
    for p in left:
        with contextlib.suppress(ProcessLookupError):
            os.kill(p.pid, signal.SIGKILL)
    text = (
        f"ros2 launch ({launch}) weggefallen, Stack beendet nach {time.monotonic() - start:.1f} s"
    )
    if left:
        text += f", hart beendet: {[(p.pid, p.name) for p in left]}"
    report(text)


def main():
    launch = int(os.environ[MARK])
    mark = f"{MARK}={launch}".encode()
    ending = False

    def on_end(_signum, _frame):
        nonlocal ending
        ending = True

    signal.signal(signal.SIGINT, on_end)
    signal.signal(signal.SIGTERM, on_end)
    # Stirbt launch als Sitzungsfuehrer am Terminal (run.sh), sendet der Kernel SIGHUP an die Gruppe.
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    while os.getppid() == launch:
        if ending and not stack(mark):
            return 0
        time.sleep(WATCH_S)
    end_stack(launch, mark)
    return 0


if __name__ == "__main__":
    sys.exit(main())
