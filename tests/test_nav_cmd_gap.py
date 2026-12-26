"""Tests fuer die ROS-freie Auswertung von amr/scripts/nav_cmd_gap_test.py (VZ-19).

Die Aufzeichnung selbst (rclpy) ist hier nicht abgedeckt; sie wird im Container
gegen den velocity_smoother geprueft.
"""

from __future__ import annotations

from pathlib import Path

import nav_cmd_gap_test as gap
import pytest

T0 = 1_798_000_000.0  # Dezember 2026, Systemuhr
TAKT = 0.05  # controller_server, 20 Hz


def _folge(*abschnitte):
    """Befehle aus Abschnitten (Anzahl, Abstand zum Vorgaenger in s, faehrt)."""
    zeit, befehle = 0.0, []
    for anzahl, abstand, faehrt in abschnitte:
        for _ in range(anzahl):
            zeit += abstand
            befehle.append(gap.Befehl(T0 + zeit, zeit, faehrt))
    return befehle


def _ende(befehle, nach=0.0):
    letzter = befehle[-1]
    return gap.Befehl(letzter.gesendet + nach, letzter.empfangen + nach, False)


def test_gleichmaessiger_takt_ohne_ueberschreitung():
    befehle = _folge((700, TAKT, True), (1, TAKT, False))
    e = gap.werte_aus(befehle, _ende(befehle, 5.0))
    assert e["auswertbar"]
    assert e["fahrzeit_s"] == pytest.approx(35.0)
    assert e["median_ms"] == e["groesste_ms"] == pytest.approx(50.0)
    assert set(e["ueberschreitungen"].values()) == {0}


def test_luecken_werden_je_haltezeit_gezaehlt():
    befehle = _folge((400, TAKT, True), (1, 0.25, True), (400, TAKT, True), (1, 0.45, False))
    e = gap.werte_aus(befehle, _ende(befehle))
    assert e["ueberschreitungen"] == {"0.2": 2, "0.3": 1, "0.4": 1, "0.5": 0, "1.0": 0}
    assert [x["sendezeit_ms"] for x in e["groesste_luecken"][:2]] == pytest.approx([450.0, 250.0])


def test_pause_nach_nullbefehl_zaehlt_nicht():
    """Nach dem Nullbefehl am Ziel steht der Roboter; die Pause bis zum naechsten Ziel ist normal."""
    befehle = _folge((400, TAKT, True), (1, TAKT, False), (1, 20.0, True), (400, TAKT, True))
    e = gap.werte_aus(befehle, _ende(befehle))
    assert e["groesste_ms"] == pytest.approx(50.0)
    assert e["fahrzeit_s"] == pytest.approx(40.0)


def test_ausgefallener_regler_ist_offene_luecke_und_keine_fahrzeit():
    """Verstummt der Regler waehrend der Fahrt, zaehlt die Luecke, nicht aber als Fahrzeit."""
    befehle = _folge((100, TAKT, True))
    e = gap.werte_aus(befehle, _ende(befehle, 40.0))
    assert e["ueberschreitungen"]["1.0"] == 1
    assert e["groesste_luecken"][0]["offen"]
    assert not e["auswertbar"]
    assert "NICHT AUSWERTBAR" in gap.bericht(e)


def test_uhrensprung_verdeckt_keine_luecke():
    """Springt die Systemuhr waehrend einer Luecke zurueck, zaehlt die monotone Uhr."""
    a = gap.Befehl(T0, 0.0, True)
    b = gap.Befehl(T0 - 1.6, 0.4, False)
    (luecke,) = gap.bilde_luecken([a, b], _ende([b]))
    assert luecke.sendezeit < 0
    assert luecke.dauer == pytest.approx(0.4)


def test_ohne_befehle_nicht_auswertbar():
    e = gap.werte_aus([], gap.Befehl(T0, 0.0, False))
    assert not e["auswertbar"]
    assert e["groesste_ms"] is None
    assert "NICHT AUSWERTBAR" in gap.bericht(e)


def test_programm_liest_nur_mit():
    """Kein Publisher, kein Dienst, keine Action: Das Programm kann nichts bewegen."""
    quelltext = Path(gap.__file__).read_text(encoding="utf-8")
    for aufruf in ("create_publisher", "create_client", "ActionClient", ".publish("):
        assert aufruf not in quelltext
