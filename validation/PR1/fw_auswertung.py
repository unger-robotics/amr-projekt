#!/usr/bin/env python3
"""PR #1 (100-Hz-Firmware): Stoppzeiten, Heartbeats und Raten aus einem candump-Log.

Aufruf:  python3 validation/PR1/fw_auswertung.py <lauf.log> [weitere.log ...]
Eingabe: candump -L can0 > lauf.log   (nur lesend, sendet nichts auf den Bus)

Stoppausloeser: 0x120 Kante 0 -> 1, 0x141 Sperre 0 -> 1 und Ausfall von 0x120 (> 200 ms,
gezaehlt ab dem letzten Frame). Die Stoppzeit reicht bis zum ersten 0x220 mit PWM 0.
0x220 kommt nur alle 100 ms: Die Werte sind obere Schranken, keine Reaktionszeit der Firmware.
Nur Standardbibliothek.
"""

import re
import struct
import sys

LINE = re.compile(r"^\((\d+\.\d+)\)\s+\S+\s+([0-9A-Fa-f]{3})#([0-9A-Fa-f]*)")
CLIFF_TIMEOUT_S = 0.2  # amr::timing::cliff_timeout_ms
RESET_CAUSE = ("normal", "ABSTURZ", "WATCHDOG", "BROWNOUT")  # Flags Bit 6-7, ab 2. Stand PR #1


def read_log(path):
    """Liefert die Standard-Datenframes als Liste (t, id, daten)."""
    with open(path) as f:
        hits = (LINE.match(line) for line in f)
        return [(float(m[1]), int(m[2], 16), bytes.fromhex(m[3])) for m in hits if m]


def triggers(frames):
    """Alle Stoppausloeser als (t, Text), zeitlich sortiert."""
    found, state, last_cliff = [], {}, None
    for t, i, d in frames:
        if i == 0x120:
            if last_cliff is not None and t - last_cliff > CLIFF_TIMEOUT_S:
                gap = (t - last_cliff) * 1e3
                found.append((last_cliff, f"0x120 fehlt {gap:.0f} ms"))
            last_cliff = t
        if i in (0x120, 0x141) and d:
            if d[0] != 0 and state.get(i) == 0:
                found.append((t, "0x120 Kante" if i == 0x120 else "0x141 Sperre"))
            state[i] = d[0]
    if last_cliff is not None and frames[-1][0] - last_cliff > CLIFF_TIMEOUT_S:
        found.append((last_cliff, "0x120 fehlt bis Logende"))
    return sorted(found)


def voltage_around(frames, t0):
    """Letzter Spannungswert vor und erster nach einer Sperre (0x140 kommt nur alle 500 ms)."""
    volts = [(t, struct.unpack("<H", d[:2])[0] / 1000) for t, i, d in frames if i == 0x140]
    before = [f"{v:.2f}" for t, v in volts if t <= t0]
    after = [f"{v:.2f}" for t, v in volts if t > t0]
    return f"{before[-1] if before else '-'} V davor, {after[0] if after else '-'} V danach"


def report_stops(frames):
    pwm = [(t, struct.unpack("<hh", d)) for t, i, d in frames if i == 0x220 and len(d) == 4]
    for t0, text in triggers(frames):
        if text.startswith("0x141"):
            text += f" ({voltage_around(frames, t0)})"
        before = [p for t, p in pwm if t <= t0]
        after = [(t, any(p)) for t, p in pwm if t > t0]
        if not before or not any(before[-1]):
            print(f"  {t0:.3f} {text}: PWM war schon 0")
            continue
        stop = next((t for t, on in after if not on), None)
        if stop is None:
            print(f"  {t0:.3f} {text}: PWM {before[-1]} -> KEIN STOPP im Log")
            continue
        again = next((t for t, on in after if on and t > stop), None)
        rest = "bleibt 0" if again is None else f"laeuft nach {again - stop:.2f} s wieder an"
        print(f"  {t0:.3f} {text}: PWM {before[-1]} -> 0 nach {(stop - t0) * 1e3:.0f} ms, {rest}")


def report_motion(frames):
    """Fahrzeit (Unix-Zeit, vergleichbar mit date +%s.%N) und Raddrehzahl nach dem Anlauf."""
    on = [t for t, i, d in frames if i == 0x220 and any(d)]
    if not any(i == 0x220 for _, i, _ in frames):
        print("  Motor-PWM UNBEKANNT: keine 0x220-Frames, Fahrkern sendet nicht")
        return
    if not on:
        print("  Motor-PWM durchgehend 0")
        return
    print(f"  Motor-PWM ungleich 0 von {on[0]:.3f} bis {on[-1]:.3f} ({on[-1] - on[0]:.1f} s)")
    speed = [
        struct.unpack("<ff", d) for t, i, d in frames if i == 0x210 and on[0] + 2 <= t <= on[-1]
    ]
    if speed:
        left, right = (sum(v) / len(v) for v in zip(*speed, strict=True))
        print(f"  Raddrehzahl ab 2 s nach Anlauf: links {left:.2f}, rechts {right:.2f} rad/s")


def report_heartbeats(frames):
    for name, can_id in (("Sensor 0x1F0", 0x1F0), ("Fahrkern 0x2F0", 0x2F0)):
        hb = [(t, d) for t, i, d in frames if i == can_id]
        if not hb:
            print(f"  {name}: FEHLT")
            continue
        changes = [
            b for a, b in zip([(0, b"\xff")] + hb[:-1], hb, strict=True) if a[1][0] != b[1][0]
        ]
        print(
            f"  {name}: " + ", ".join(f"{t - frames[0][0]:.1f}s=0x{d[0]:02X}" for t, d in changes)
        )
        # Neustart: Der Laufzeitzaehler (modulo 256 s) passt nicht zur vergangenen Zeit.
        starts = [
            n
            for n in range(1, len(hb))
            if (hb[n][1][1] - hb[n - 1][1][1]) % 256 > round(hb[n][0] - hb[n - 1][0]) + 1
        ]
        print(
            f"    Neustarts laut Laufzeitzaehler: {len(starts)}, "
            f"Grund des letzten: {RESET_CAUSE[hb[-1][1][0] >> 6]}"
        )
        if can_id == 0x1F0:
            run = hb[starts[-1] if starts else 0 :]
            a, b = (struct.unpack("<HHH", x[1][2:8]) for x in (run[0], run[-1]))
            rate = (b[2] - a[2]) / (run[-1][0] - run[0][0]) if len(run) > 1 else 0
            print(
                f"    seit letztem Neustart: i2c_err {a[0]} -> {b[0]}, "
                f"servo_err {a[1]} -> {b[1]}, Servo {rate:.1f}/s"
            )


def report(path):
    frames = read_log(path)
    if not frames:
        print(f"{path}: keine Datenframes")
        return
    dt = frames[-1][0] - frames[0][0]
    print(f"\n== {path}: {dt:.1f} s, {len(frames)} Frames")
    ids = sorted({i for _, i, _ in frames})
    rates = {i: sum(j == i for _, j, _ in frames) / dt for i in ids} if dt else {}
    print("  Hz: " + " ".join(f"{i:03X}={r:.1f}" for i, r in rates.items()))
    volts = [struct.unpack("<H", d[:2])[0] / 1000 for _, i, d in frames if i == 0x140]
    if volts:
        print(f"  Packspannung {min(volts):.2f} bis {max(volts):.2f} V")
    report_heartbeats(frames)
    report_motion(frames)
    report_stops(frames)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for log in sys.argv[1:]:
        report(log)
