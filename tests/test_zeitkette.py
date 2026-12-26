"""Pruefung der Zeitkette vom letzten Fahrbefehl bis zum Stillstand.

Testtyp R1 (Pruefstandtest ohne Hardware), Testfall-ID offen. Rechnet die
Zeitanforderungen in docs/anforderungsliste-L1.md aus den Zeitkonstanten der
Firmware nach:

  z1  Die Timeouts in Abschnitt 13.3 und im Anhang A.1 stimmen mit
      config_drive.h ueberein, die Verarbeitung ueber micro-ROS in Abschnitt
      13.5 mit confirm_timeout_ms in ros_topics.hpp.
  z2  In Abschnitt 13.5 gilt je Quelle: Timeout wie in 13.3,
      Abschaltzeit = Verarbeitung + Timeout + 50 ms,
      Stillstandszeit = Abschaltzeit + 200 ms, soweit angegeben.
  z3  NFA-18, SIA-12, SIA-17 und SIA-21 nennen je Quelle genau die Werte aus
      13.5.

Aendert sich ein Timeout, schlaegt der Test fehl, bis die Schwellwerte
nachgezogen sind. Den Timeout in CAN_PRIMARY (D-05) und die Frist am Eingang
des Gateways (D-11) gibt es im Code noch nicht, z1 prueft sie deshalb nicht. Zu jeder Regel gibt es eine
Negativprobe mit genau einer eingebauten Abweichung.

Auftrag: transfer/auftrag-zeitkette.md, Abschnitt 3.
Aufruf: .venv/bin/python -m pytest tests/test_zeitkette.py -v
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
L1 = REPO_ROOT / "docs/anforderungsliste-L1.md"
CONFIG = REPO_ROOT / "amr/mcu_firmware/drive_node/include/config_drive.h"
TOPICS = REPO_ROOT / "amr/mcu_firmware/common/ros_topics.hpp"

ZUSCHLAG_ABSCHALTUNG_MS = 50
ZUSCHLAG_AUSLAUF_MS = 200

MICRO_ROS = ("SERIAL_REFERENCE", "CAN_SHADOW")
FAHRBEFEHL = (*MICRO_ROS, "CAN_PRIMARY")
KANTE = "Kantensignal"
GATEWAY = "Eingang des Gateways"
QUELLEN = (*FAHRBEFEHL, KANTE, GATEWAY)

#: Anforderung -> ueberwachte Quellen und Spalte in der Schwellwerttabelle von 13.5
ANFORDERUNGEN = {
    "NFA-18": (FAHRBEFEHL, "Stillstandszeit"),
    "SIA-12": ((KANTE,), "Abschaltzeit"),
    "SIA-17": (FAHRBEFEHL, "Abschaltzeit"),
    "SIA-21": ((GATEWAY,), "Abschaltzeit"),
}


# --- Lesen --------------------------------------------------------------------


def _konstante(pfad, name):
    """Wert einer Zeitkonstante in Millisekunden aus einem C++-Header."""
    werte = re.findall(rf"\b{name} = (\d+);", pfad.read_text(encoding="utf-8"))
    assert len(werte) == 1, f"{pfad.name}: {name} {len(werte)}-mal gefunden, erwartet einmal"
    return int(werte[0])


def _tabellen(l1, abschnitt):
    """Tabellen eines Unterabschnitts, je Zeile ein Dict Spaltenname -> Zelle."""
    tabellen: list[list[dict[str, str]]] = []
    kopf, aktiv = None, False
    for text in l1.read_text(encoding="utf-8").splitlines():
        if text.startswith("#"):
            aktiv = text.startswith(f"### {abschnitt} ")
        if not aktiv or not text.startswith("|"):
            kopf = None
            continue
        zellen = [zelle.strip() for zelle in text.strip().strip("|").split("|")]
        if kopf is None:
            kopf = zellen
            tabellen.append([])
        elif not re.fullmatch(r"\|[-| ]+", text):
            tabellen[-1].append(dict(zip(kopf, zellen, strict=True)))
    assert tabellen, f"{l1.name}: keine Tabelle in Abschnitt {abschnitt}"
    return tabellen


def _ms(zelle):
    """Erste Zeitangabe einer Zelle in Millisekunden, None ohne Zeitangabe."""
    treffer = re.search(r"(\d+) ms\b", zelle)
    return int(treffer[1]) if treffer else None


def _je_quelle(zeilen, spalten):
    """Tabellenzeilen nach Quelle; gesucht wird sie in den genannten Spalten."""
    ergebnis = {}
    for zeile in zeilen:
        ort = " ".join(zeile[spalte] for spalte in spalten)
        gefunden = [quelle for quelle in QUELLEN if quelle in ort]
        assert len(gefunden) == 1, f"Quelle nicht eindeutig: {ort}"
        ergebnis[gefunden[0]] = zeile
    assert set(ergebnis) == set(QUELLEN), f"Quellen fehlen: {set(QUELLEN) - set(ergebnis)}"
    return ergebnis


def _timeouts(l1):
    """Timeout je Quelle aus Abschnitt 13.3."""
    (tabelle,) = _tabellen(l1, "13.3")
    zeilen = _je_quelle(tabelle, ("Modus", "Ueberwachte Quelle"))
    return {quelle: _ms(zeile["Timeout"]) for quelle, zeile in zeilen.items()}


def _kette(l1):
    """Schwellwerttabelle (zweite Tabelle) aus Abschnitt 13.5, Werte in ms."""
    zeilen = _je_quelle(_tabellen(l1, "13.5")[1], ("Ueberwachte Quelle",))
    spalten = ("Verarbeitung", "Timeout", "Abschaltzeit", "Stillstandszeit")
    return {
        quelle: {spalte: _ms(zeile[spalte]) for spalte in spalten}
        for quelle, zeile in zeilen.items()
    }


# --- Regeln: jede liefert die Liste ihrer Befunde ---------------------------


def _abweichung(ort, ist, soll, grund):
    return [] if ist == soll else [f"{ort}: {ist} ms, erwartet {soll} ms ({grund})"]


def regel_z1(l1, config=CONFIG, topics=TOPICS):
    """Zeiten in L1 stimmen mit den Konstanten der Firmware ueberein."""
    failsafe = _konstante(config, "failsafe_timeout_ms")
    cliff = _konstante(config, "cliff_timeout_ms")
    confirm = _konstante(topics, "confirm_timeout_ms")
    timeouts, kette = _timeouts(l1), _kette(l1)
    (anhang,) = _tabellen(l1, "A.1")
    parameter = {
        zeile["Parameter"]: int(zeile["Wert"]) for zeile in anhang if "ms" in zeile.values()
    }

    befunde = []
    for quelle in MICRO_ROS:
        befunde += _abweichung(f"13.3 {quelle}", timeouts[quelle], failsafe, "failsafe_timeout_ms")
        befunde += _abweichung(
            f"13.5 {quelle} Verarbeitung",
            kette[quelle]["Verarbeitung"],
            confirm,
            "confirm_timeout_ms",
        )
    befunde += _abweichung(f"13.3 {KANTE}", timeouts[KANTE], cliff, "cliff_timeout_ms")
    for name, soll in (("failsafe_timeout_ms", failsafe), ("cliff_timeout_ms", cliff)):
        befunde += _abweichung(f"A.1 {name}", parameter.get(name), soll, name)
    return befunde


def regel_z2(l1):
    """Die Schwellwerte in 13.5 folgen der Rechenregel."""
    timeouts = _timeouts(l1)
    befunde = []
    for quelle, zeit in _kette(l1).items():
        ort = f"13.5 {quelle}"
        befunde += _abweichung(f"{ort} Timeout", zeit["Timeout"], timeouts[quelle], "13.3")
        befunde += _abweichung(
            f"{ort} Abschaltzeit",
            zeit["Abschaltzeit"],
            zeit["Verarbeitung"] + zeit["Timeout"] + ZUSCHLAG_ABSCHALTUNG_MS,
            f"Verarbeitung + Timeout + {ZUSCHLAG_ABSCHALTUNG_MS} ms",
        )
        if zeit["Stillstandszeit"] is not None:
            befunde += _abweichung(
                f"{ort} Stillstandszeit",
                zeit["Stillstandszeit"],
                zeit["Abschaltzeit"] + ZUSCHLAG_AUSLAUF_MS,
                f"Abschaltzeit + {ZUSCHLAG_AUSLAUF_MS} ms",
            )
    return befunde


def _schwellwerte(zelle):
    """Zuordnung Quelle -> Zeit aus "SERIAL_REFERENCE und CAN_SHADOW <= 700 ms, ..."."""
    werte = {}
    for davor, zeit in re.findall(r"([^<,:;]*)<= (\d+) ms\b", zelle):
        genannt = [quelle for quelle in QUELLEN if quelle in davor] or ["ohne Quelle"]
        werte.update(dict.fromkeys(genannt, int(zeit)))
    return werte


def regel_z3(l1):
    """NFA-18, SIA-12, SIA-17 und SIA-21 nennen je Quelle genau die Werte aus 13.5."""
    kette = _kette(l1)
    zeilen = {
        zeile["ID"]: zeile
        for abschnitt in ("5.1", "7.1", "7.3")
        for tabelle in _tabellen(l1, abschnitt)
        for zeile in tabelle
        if "ID" in zeile
    }
    befunde = []
    for kennung, (quellen, spalte) in ANFORDERUNGEN.items():
        ist = _schwellwerte(zeilen[kennung]["Schwellwert"])
        soll = {quelle: kette[quelle][spalte] for quelle in quellen}
        befunde += [
            f"{kennung} {quelle}: {ist.get(quelle)} ms, 13.5 nennt {soll.get(quelle)} ms"
            for quelle in sorted(ist.keys() | soll.keys())
            if ist.get(quelle) != soll.get(quelle)
        ]
    return befunde


# --- Pruefung der Anforderungsliste -------------------------------------------


def _pruefe(befunde):
    if befunde:
        pytest.fail("\n".join(befunde), pytrace=False)


def test_regel_z1_zeiten_wie_firmware():
    _pruefe(regel_z1(L1))


def test_regel_z2_rechenregel():
    _pruefe(regel_z2(L1))


def test_regel_z3_anforderungen_wie_zeitkette():
    _pruefe(regel_z3(L1))


# --- Negativproben: genau eine eingebaute Abweichung --------------------------


def _kopie(tmp_path, quelle, muster, ersatz):
    """Kopie einer Datei, in der genau eine Stelle geaendert ist."""
    text = quelle.read_text(encoding="utf-8")
    veraendert, anzahl = re.subn(muster, ersatz, text, flags=re.MULTILINE)
    assert anzahl == 1, f"Stelle fuer die Negativprobe {anzahl}-mal gefunden: {muster}"
    kopie = tmp_path / quelle.name
    kopie.write_text(veraendert, encoding="utf-8")
    return kopie


@pytest.mark.parametrize(
    ("argument", "quelle", "name", "stellen"),
    [
        ("config", CONFIG, "failsafe_timeout_ms", 3),
        ("config", CONFIG, "cliff_timeout_ms", 2),
        ("topics", TOPICS, "confirm_timeout_ms", 2),
    ],
)
def test_negativprobe_z1_geaenderte_konstante(tmp_path, argument, quelle, name, stellen):
    kopie = _kopie(tmp_path, quelle, rf"\b{name} = \d+;", f"{name} = 123;")
    befunde = regel_z1(L1, **{argument: kopie})
    print("\n" + "\n".join(befunde))
    assert len(befunde) == stellen
    assert all(name in befund and "erwartet 123 ms" in befund for befund in befunde)


def test_negativprobe_z2_abschaltzeit_gleich_timeout(tmp_path):
    muster = r"^(\| Fahrbefehl in `CAN_PRIMARY` \| 0 ms \| 300 ms \| <= )350 ms"
    befunde = regel_z2(_kopie(tmp_path, L1, muster, r"\g<1>300 ms"))
    print("\n" + "\n".join(befunde))
    # Die Stillstandszeit baut auf der Abschaltzeit auf und weicht deshalb mit ab.
    assert len(befunde) == 2
    assert "CAN_PRIMARY Abschaltzeit: 300 ms, erwartet 350 ms" in befunde[0]


def test_negativprobe_z3_alter_schwellwert(tmp_path):
    muster = r"^(\| NFA-18 \| PF1 \| MUSS \|.*CAN_PRIMARY <= )550 ms"
    befunde = regel_z3(_kopie(tmp_path, L1, muster, r"\g<1>300 ms"))
    print("\n" + "\n".join(befunde))
    assert befunde == ["NFA-18 CAN_PRIMARY: 300 ms, 13.5 nennt 550 ms"]


def test_negativprobe_z2_frist_am_gateway(tmp_path):
    """Eine laengere Frist in 13.3 faellt auf, wenn 13.5 nicht nachgezogen ist."""
    muster = r"^(\| alle Modi, .*Eingang des Gateways: Fahrbefehl aus ROS 2 \| )300 ms"
    befunde = regel_z2(_kopie(tmp_path, L1, muster, r"\g<1>1000 ms"))
    print("\n" + "\n".join(befunde))
    assert befunde == ["13.5 Eingang des Gateways Timeout: 300 ms, erwartet 1000 ms (13.3)"]


def test_negativprobe_z3_abschaltzeit_am_gateway(tmp_path):
    muster = r"^(\| SIA-21 \| PF1 \| MUSS \|.*Eingang des Gateways <= )400 ms"
    befunde = regel_z3(_kopie(tmp_path, L1, muster, r"\g<1>650 ms"))
    print("\n" + "\n".join(befunde))
    assert befunde == ["SIA-21 Eingang des Gateways: 650 ms, 13.5 nennt 400 ms"]
