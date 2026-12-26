#!/usr/bin/env python3
"""Misst die Luecken zwischen den Fahrbefehlen, die Nav2 an den velocity_smoother gibt.

Messprogramm zu VZ-19 (docs/plan/verzahnung-leitbuch-winner.md), kein Testfall aus L1.
Bleibt der Fahrbefehl auf /cmd_vel_nav aus, wiederholt der velocity_smoother den letzten
Befehl bis zum Ablauf seines Parameters velocity_timeout. Die Messung zeigt, wie kurz
diese Haltezeit sein darf, ohne dass der Roboter im normalen Betrieb unnoetig bremst.

Das Programm liest nur mit. Es sendet keinen Fahrbefehl und setzt kein Ziel.

Gezaehlt wird die Zeit von einem Fahrbefehl ungleich null bis zum naechsten Befehl. Nach
einem Nullbefehl steht der Roboter, eine Pause ist dann kein Fehler. Je Luecke gilt der
groessere Wert aus zwei Uhren: Sendezeit (Systemuhr, vom DDS-Stempel) und Empfangszeit
(monotone Uhr). Ein Uhrensprung kann eine Luecke so nicht verdecken; eine Verzoegerung im
Messprogramm verlaengert sie hoechstens.

Voraussetzung: Stack mit Nav2 laeuft, ein Ziel wird getrennt gesetzt (Benutzeroberflaeche
oder nav_test). Das bewegt die Raeder und braucht die Freigabe nach CLAUDE.md.

Verwendung:
    ros2 run my_bot nav_cmd_gap_test [--dauer 60] [--warten 120]

Strg+C beendet die Messung vorzeitig und wertet aus.
Exit-Code: 0 = auswertbar, 1 = nicht auswertbar (zu wenig Fahrzeit), 2 = Bedienfehler.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from typing import Any

try:
    from amr_utils import save_json
except ImportError:
    from my_bot.amr_utils import save_json

TOPIC = "/cmd_vel_nav"
# Haltezeiten, fuer die ausgezaehlt wird, wie oft der Roboter unnoetig gebremst haette
HALTEZEITEN_S = (0.2, 0.3, 0.4, 0.5, 1.0)
MIN_FAHRZEIT_S = 30.0
ANZAHL_GROESSTE = 10


# ---------------------------------------------------------------------------
# Auswertung (ohne ROS)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Befehl:
    """Ein Fahrbefehl auf /cmd_vel_nav, Zeiten in Sekunden."""

    gesendet: float  # Systemuhr
    empfangen: float  # monotone Uhr
    faehrt: bool  # ungleich null, der velocity_smoother wuerde ihn wiederholen


@dataclass(frozen=True)
class Luecke:
    """Zeit nach einem Fahrbefehl ungleich null bis zum naechsten Befehl."""

    beginn: float  # Systemuhr
    sendezeit: float
    empfangszeit: float
    offen: bool = False  # bis zum Ende der Messung kam kein Befehl mehr

    @property
    def dauer(self) -> float:
        return max(self.sendezeit, self.empfangszeit)


def bilde_luecken(befehle: list[Befehl], ende: Befehl) -> list[Luecke]:
    """Luecken nach jedem Fahrbefehl ungleich null; die letzte reicht bis zum Messende."""
    return [
        Luecke(
            beginn=a.gesendet,
            sendezeit=b.gesendet - a.gesendet,
            empfangszeit=b.empfangen - a.empfangen,
            offen=b is ende,
        )
        for a, b in pairwise([*befehle, ende])
        if a.faehrt
    ]


def percentile(sorted_vals: list[float], p: float) -> float:
    """Perzentil nach naechstem Rang, wie in bag_check; Liste aufsteigend sortiert."""
    if not sorted_vals:
        return math.nan
    return sorted_vals[min(len(sorted_vals) - 1, max(0, round(p * (len(sorted_vals) - 1))))]


def werte_aus(befehle: list[Befehl], ende: Befehl) -> dict[str, Any]:
    """Kennwerte der Messung, Zeiten in Millisekunden."""
    luecken = bilde_luecken(befehle, ende)
    dauern = sorted(luecke.dauer for luecke in luecken)
    # Die offene Luecke am Ende zaehlt nicht als Fahrzeit: Sonst wuerde ein
    # ausgefallener Regler die Messung auswertbar machen.
    fahrzeit = sum(luecke.dauer for luecke in luecken if not luecke.offen)
    groesste = sorted(luecken, key=lambda luecke: luecke.dauer, reverse=True)[:ANZAHL_GROESSTE]
    return {
        "auswertbar": fahrzeit >= MIN_FAHRZEIT_S,
        "befehle": len(befehle),
        "fahrbefehle_ungleich_null": sum(befehl.faehrt for befehl in befehle),
        "fahrzeit_s": round(fahrzeit, 1),
        "median_ms": _ms(percentile(dauern, 0.5)),
        "p99_ms": _ms(percentile(dauern, 0.99)),
        "groesste_ms": _ms(dauern[-1]) if dauern else None,
        "ueberschreitungen": {
            f"{haltezeit:.1f}": sum(dauer > haltezeit for dauer in dauern)
            for haltezeit in HALTEZEITEN_S
        },
        "groesste_luecken": [
            {
                "uhrzeit": datetime.fromtimestamp(luecke.beginn).strftime("%H:%M:%S.%f")[:-3],
                "sendezeit_ms": _ms(luecke.sendezeit),
                "empfangszeit_ms": _ms(luecke.empfangszeit),
                "offen": luecke.offen,
            }
            for luecke in groesste
        ],
    }


def _ms(sekunden: float) -> float | None:
    return None if math.isnan(sekunden) else round(sekunden * 1000.0, 1)


def bericht(ergebnis: dict[str, Any]) -> str:
    """Ergebnis als Text fuer das Terminal."""
    zeilen = [
        "=" * 66,
        f"  Luecken zwischen Fahrbefehlen auf {TOPIC} (VZ-19)",
        "=" * 66,
        f"  Befehle:           {ergebnis['befehle']}, davon ungleich null: "
        f"{ergebnis['fahrbefehle_ungleich_null']}",
        f"  Fahrzeit:          {ergebnis['fahrzeit_s']} s (mindestens {MIN_FAHRZEIT_S:.0f} s)",
        f"  Median / P99:      {ergebnis['median_ms']} / {ergebnis['p99_ms']} ms",
        f"  Groesste Luecke:   {ergebnis['groesste_ms']} ms",
        "",
        "  Haltezeit   Luecken darueber (Roboter haette gebremst)",
    ]
    zeilen += [
        f"  {haltezeit} s       {anzahl}"
        for haltezeit, anzahl in ergebnis["ueberschreitungen"].items()
    ]
    zeilen += ["", "  Groesste Luecken   Sendezeit   Empfangszeit"]
    zeilen += [
        f"  {luecke['uhrzeit']}   {luecke['sendezeit_ms']:9.1f}   {luecke['empfangszeit_ms']:12.1f}"
        + ("   offen bis Messende" if luecke["offen"] else "")
        for luecke in ergebnis["groesste_luecken"]
    ]
    zeilen += ["=" * 66]
    if not ergebnis["auswertbar"]:
        zeilen += ["  NICHT AUSWERTBAR: zu wenig Fahrzeit", "=" * 66]
    return "\n".join(zeilen)


# ---------------------------------------------------------------------------
# Messung (mit ROS)
# ---------------------------------------------------------------------------


def _jetzt() -> Befehl:
    """Messende als Pseudobefehl mit beiden Uhren."""
    return Befehl(gesendet=time.time(), empfangen=time.monotonic(), faehrt=False)


def messe(dauer: float, warten: float) -> tuple[list[Befehl], Befehl, list[str]]:
    """Zeichnet /cmd_vel_nav auf; die Dauer zaehlt ab dem ersten Befehl ungleich null."""
    import rclpy
    from geometry_msgs.msg import Twist
    from rclpy.executors import ExternalShutdownException
    from rclpy.qos import QoSProfile, ReliabilityPolicy

    befehle: list[Befehl] = []

    def empfange(msg, info):
        empfangen = time.monotonic()
        # Ohne DDS-Stempel zaehlt nur die Empfangszeit
        gesendet = info["source_timestamp"] / 1e9 or time.time()
        faehrt = any((msg.linear.x, msg.linear.y, msg.angular.z))
        befehle.append(Befehl(gesendet, empfangen, faehrt))

    rclpy.init()
    node = rclpy.create_node("nav_cmd_gap_test")
    qos = QoSProfile(depth=100, reliability=ReliabilityPolicy.RELIABLE)
    node.create_subscription(Twist, TOPIC, empfange, qos)

    quellen: set[str] = set()
    beginn = time.monotonic()
    start = None  # erster Befehl ungleich null
    geprueft = 0
    try:
        print(f"Warte hoechstens {warten:.0f} s auf einen Fahrbefehl auf {TOPIC} ...")
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.1)
            jetzt = time.monotonic()
            if start is None:
                start = next((b.empfangen for b in befehle[geprueft:] if b.faehrt), None)
                geprueft = len(befehle)
                if start is not None:
                    quellen = {p.node_name for p in node.get_publishers_info_by_topic(TOPIC)}
                    print(f"Messung laeuft {dauer:.0f} s. Quellen: {', '.join(sorted(quellen))}")
                elif jetzt - beginn > warten:
                    break
            elif jetzt - start >= dauer:
                break
    except (KeyboardInterrupt, ExternalShutdownException):
        print("\nMessung vorzeitig beendet.")
    ende = _jetzt()
    node.destroy_node()
    rclpy.try_shutdown()
    return befehle, ende, sorted(quellen)


def _speichere(ergebnis: dict[str, Any]) -> None:
    try:
        print(f"Ergebnisse: {save_json(ergebnis, 'nav_cmd_gap_results.json')}")
    except OSError as fehler:
        # /scripts ist im dev-Container nur lesbar
        print(f"Datei nicht geschrieben ({fehler}). Ergebnis als JSON:")
        print(json.dumps(ergebnis, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Luecken auf {TOPIC} messen (VZ-19)")
    parser.add_argument("--dauer", type=float, default=60.0, help="Messdauer in s")
    parser.add_argument("--warten", type=float, default=120.0, help="Wartezeit auf Nav2 in s")
    # ros2 run und launch haengen eigene Argumente an (--ros-args ...)
    args, _ = parser.parse_known_args()
    if args.dauer <= 0 or args.warten <= 0:
        parser.error("--dauer und --warten muessen groesser als null sein")

    befehle, ende, quellen = messe(args.dauer, args.warten)
    ergebnis = {
        "messung": "nav_cmd_gap",
        "topic": TOPIC,
        "quellen": quellen,
        **werte_aus(befehle, ende),
        "timestamp": datetime.now().isoformat(),
    }
    print(bericht(ergebnis))
    _speichere(ergebnis)
    sys.exit(0 if ergebnis["auswertbar"] else 1)


if __name__ == "__main__":
    main()
