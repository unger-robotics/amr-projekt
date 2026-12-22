#!/usr/bin/env python3
"""PID 1 im ROS-2-Container: beendet den Stack bei docker stop wie mit Strg+C.

docker stop sendet SIGTERM nur an PID 1. Eine interaktive bash ignoriert das Signal, und Prozesse
aus docker exec (run.sh) erhalten es nie: Der finale Nullbefehl bliebe aus, der Antrieb fuehre bis
zum harten Containerende weiter. Dieser Waechter startet den uebergebenen Befehl als Kind und
beendet vor dem eigenen Ende alle Prozesse im Container:

  1. SIGINT an alle ausser den micro-ROS-Agenten; die Knoten senden ihren finalen Nullbefehl
  2. SIGTERM an alle, die danach noch laufen, weiter ohne die Agenten
  3. SIGTERM an die Agenten, sie uebertragen den Nullbefehl und enden deshalb zuletzt

Die Fristen liegen zusammen unter stop_grace_period in docker-compose.yml. Danach folgt SIGKILL
durch Docker. Aufruf nur durch entrypoint.sh, Exitcode nach SIGTERM: 0 alles beendet, 1 nicht.
"""

import os
import signal
import sys
import time
from pathlib import Path
from typing import NamedTuple

INT_TIMEOUT_S = 12.0  # launch eskaliert selbst: SIGTERM nach 5 s, SIGKILL nach 10 s
TERM_TIMEOUT_S = 2.0  # je Stufe 2 und 3
POLL_S = 0.02
AGENT = b"micro_ros_agent"
SHELLS = {"bash", "dash", "sh"}  # interaktive Shells enden nicht auf SIGINT oder SIGTERM
WATCHED = {signal.SIGCHLD, signal.SIGINT, signal.SIGTERM}


class Process(NamedTuple):
    pid: int
    name: str
    agent: bool
    ignored: int  # Signalmaske SigIgn

    def ignores(self, signum):
        return bool(self.ignored >> (signum - 1) & 1)


def processes():
    """Alle lebenden Prozesse im Container ausser PID 1."""
    found = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            argv = (entry / "cmdline").read_bytes()
            status = (entry / "status").read_text(errors="replace")
        except OSError:
            continue  # inzwischen beendet
        fields = dict(line.split(":\t", 1) for line in status.splitlines() if ":\t" in line)
        if not argv or fields["State"][0] in "ZX":
            continue
        ignored = int(fields["SigIgn"], 16)
        found.append(Process(int(entry.name), fields["Name"], AGENT in argv, ignored))
    return found


def reap(child):
    """Beendete Prozesse abholen, PID 1 erbt auch Waisen. Exitcode von child oder None."""
    code = None
    while True:
        try:
            pid, status = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            return code
        if pid == 0:
            return code
        if pid == child:
            code = os.waitstatus_to_exitcode(status)


def request_end(signum, agents, timeout, child):
    """Signal einmal an jeden passenden Prozess, dann auf deren Ende warten. Liefert den Rest."""
    asked = set()
    deadline = time.monotonic() + timeout
    while True:
        reap(child)
        running = [p for p in processes() if p.agent == agents]
        for p in running:
            if p.pid in asked or p.ignores(signum):
                continue
            asked.add(p.pid)
            try:
                os.kill(p.pid, signum)
            except ProcessLookupError:
                continue
        # Ein Knoten kann das Signal beim Aufraeumen ignorieren, deshalb zaehlt hier nur asked.
        left = [p for p in running if p.pid in asked and p.name not in SHELLS]
        if not left or time.monotonic() >= deadline:
            return left
        time.sleep(POLL_S)


def stop_all(child):
    """Stack beenden. Meldungen erst danach, die Ausgabe kann auf den Datentraeger warten."""
    start = time.monotonic()
    slow = request_end(signal.SIGINT, False, INT_TIMEOUT_S, child)
    left = request_end(signal.SIGTERM, False, TERM_TIMEOUT_S, child)
    left += request_end(signal.SIGTERM, True, TERM_TIMEOUT_S, child)
    seconds = time.monotonic() - start
    if slow:
        print(f"stop_guard: kein Ende nach SIGINT: {[(p.pid, p.name) for p in slow]}", flush=True)
    if left:
        print(f"stop_guard: hart beendet: {[(p.pid, p.name) for p in left]}", flush=True)
    print(f"stop_guard: Container endet nach {seconds:.1f} s", flush=True)
    return not left


def main():
    # Signale blockieren und mit sigwait abholen: So geht keines verloren, auch nicht vor dem Start
    # des Kindes. Das Kind startet mit leerer Maske und Standardbehandlung.
    signal.pthread_sigmask(signal.SIG_BLOCK, WATCHED)
    try:
        child = os.posix_spawnp(
            sys.argv[1],
            sys.argv[1:],
            os.environ,
            setsigmask=[],
            setsigdef=[signal.SIGINT, signal.SIGPIPE, signal.SIGXFSZ],
        )
    except OSError as e:
        print(f"stop_guard: {sys.argv[1]}: {e.strerror}", file=sys.stderr, flush=True)
        return 127
    # Mit Terminal erreicht Strg+C das Kind direkt; ohne reicht docker run SIGINT nur an PID 1 durch.
    terminal = os.isatty(0)
    while True:
        signum = signal.sigwait(WATCHED)
        if signum == signal.SIGCHLD:
            code = reap(child)
            if code is not None:
                stop_all(child)  # Prozesse aus docker exec enden mit PID 1
                return code if code >= 0 else 128 - code
        elif signum == signal.SIGTERM or not terminal:
            return 0 if stop_all(child) else 1


if __name__ == "__main__":
    sys.exit(main())
