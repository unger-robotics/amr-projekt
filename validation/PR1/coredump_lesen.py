#!/usr/bin/env python3
"""Absturzbericht eines Knotens aus dem Flash lesen (nur lesen, 64 KB ab 0x7F0000).

Aufruf: coredump_lesen.py --probe | coredump_lesen.py drive|sensor ZIELORDNER
Setzt den Knoten zurueck (Lademodus, danach Neustart). Sendet nichts auf CAN.
"""

import hashlib
import pathlib
import subprocess
import sys
import time

HEIM = pathlib.Path.home()
ESPTOOL = [
    str(HEIM / ".platformio/penv/bin/python"),
    str(HEIM / ".platformio/packages/tool-esptoolpy/esptool.py"),
]
KNOTEN = {"drive": ("/dev/amr_drive", "2F0"), "sensor": ("/dev/amr_sensor", "1F0")}


def lauf(*befehl, **kw):
    return subprocess.run(befehl, capture_output=True, text=True, **kw)


def can(sekunden):
    """Mitschnitt als Liste (Kennung, Datenbytes)."""
    aus = lauf("timeout", str(sekunden), "candump", "-L", "can0").stdout
    paare = [z.split()[2].split("#") for z in aus.splitlines() if len(z.split()) >= 3]
    return [(k, bytes.fromhex(d)) for k, d in paare]


def startbedingungen():
    """Leere Liste: alles in Ordnung."""
    fehler = []
    if "amr_ros2" in lauf("docker", "ps", "--format", "{{.Names}}").stdout:
        fehler.append("Container amr_ros2 laeuft")
    for port, _ in KNOTEN.values():
        if lauf("fuser", port).stdout.strip():
            fehler.append(f"{port} belegt")
    frames = can(3)
    pwm = [d for k, d in frames if k == "220"]
    if not pwm or any(any(d) for d in pwm):
        fehler.append(f"Motor-PWM nicht nachweislich 0 ({len(pwm)} Werte)")
    for name, (_, kennung) in KNOTEN.items():
        hb = [d for k, d in frames if k == kennung]
        print(f"{name}: Heartbeat {hb[-1].hex() if hb else 'fehlt'}")
    return fehler


def reset(port):
    import serial

    s = serial.Serial(port, 921600)
    s.dtr = False
    s.rts = True
    time.sleep(0.1)
    s.dtr = True
    s.rts = False
    time.sleep(0.05)
    s.dtr = False
    s.close()


def main():
    fehler = startbedingungen()
    print("Startbedingungen:", fehler or "erfuellt")
    if sys.argv[1:] == ["--probe"]:
        return bool(fehler)
    name, ziel = sys.argv[1], pathlib.Path(sys.argv[2])
    port, kennung = KNOTEN[name]
    datei = ziel / f"{name}_coredump.bin"
    if fehler or datei.exists():
        print("Abbruch, nichts zurueckgesetzt", "(Datei vorhanden)" if datei.exists() else "")
        return 1
    ziel.mkdir(parents=True, exist_ok=True)
    # candump behaelt seinen Dateizugriff, auch wenn die Datei hier geschlossen wird.
    with open(ziel / f"{name}_auslesen.can", "w") as mitschnitt:
        dump = subprocess.Popen(["candump", "-L", "can0"], stdout=mitschnitt)
    try:
        r = lauf(
            *ESPTOOL,
            "--chip",
            "esp32s3",
            "--port",
            port,
            "--baud",
            "921600",
            "read_flash",
            "0x7F0000",
            "0x10000",
            str(datei),
            timeout=90,
        )
        (ziel / f"{name}_esptool.log").write_text(r.stdout + r.stderr)
        print("esptool Exitcode", r.returncode)
        if datei.exists():
            print(datei, datei.stat().st_size, hashlib.sha256(datei.read_bytes()).hexdigest())
        # Der Knoten bleibt nach esptool teils im Lademodus, dann hilft erst ein weiterer Reset.
        for versuch in range(4):
            hb = [d for k, d in can(12) if k == kennung]
            if hb:
                print(f"{name} laeuft wieder, Heartbeat {hb[-1].hex()}, Zusatz-Resets {versuch}")
                break
            reset(port)
        else:
            print(f"{name} meldet sich NICHT auf CAN")
    finally:
        dump.terminate()
        dump.wait()
    print("Endzustand:", startbedingungen() or "Motor-PWM 0, Ports frei")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
