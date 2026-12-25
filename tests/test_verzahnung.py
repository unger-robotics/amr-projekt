"""Pruefung der Verzahnung von Leitbuch, Anforderungsliste L1 und Phasenplan.

Testtyp R1 (Pruefstandtest ohne Hardware), Testfall-ID offen. Prueft, ob
docs/plan/verzahnung-leitbuch-winner.md noch zu L1, Phasenplan, Repository und
Leitbuch passt:

  a  Jede L1-Kennung in den Tabellen der Abschnitte 4 und 5 ist in L1 definiert.
  b  Jeder Repository-Pfad in Backticks existiert.
  c  Der Commit im Feld "Projektstand" ist ein Vorfahr von HEAD.
  d  Die Versionen im Feld "Bezug" stimmen mit L1 und Phasenplan ueberein.
  e  Jede Seitenangabe liegt im Seitenbereich ihres Kapitels.
  f  Das Dokument enthaelt keine UTF-8-Umlaute.

Regel c entfaellt in einem flachen Klon. Regel e braucht die Umgebungsvariable
AMR_FACHBIBLIOTHEK (Ordner mit INDEX.md der Fachbibliothek) und entfaellt ohne
sie. Zu jeder Regel gibt es eine Negativprobe: eine Kopie des Dokuments mit
genau einer eingebauten Abweichung, die die Regel melden muss.

Auftrag: transfer/auftrag-verzahnung.md, Abschnitt 4.
Aufruf: .venv/bin/python -m pytest tests/test_verzahnung.py -v -rs
"""

from __future__ import annotations

import os
import re
import subprocess
import unicodedata
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
DOKUMENT = REPO_ROOT / "docs/plan/verzahnung-leitbuch-winner.md"
L1 = REPO_ROOT / "docs/anforderungsliste-L1.md"
PHASENPLAN = REPO_ROOT / "docs/plan/phasenplan-v2.md"

KENNUNG = re.compile(r"\b(NFA|SIA|FA|SA)-(\d+)(?: bis \1-(\d+))?\b")
PFAD = re.compile(r"`((?:docs|planung|transfer|tests|amr|hardware|validation)/[^`\s]*)`")
UMLAUT = re.compile("[äöüÄÖÜß]")

#: Kapitelbezug ("Kap. 48 bis 50", "Kapitel 4", "Abb. 20.1", "46.3.7.2") oder
#: Seitenangabe ("S. 56-57"). Datum und Versionsnummer sind kein Kapitelbezug.
BUCHSTELLE = re.compile(
    r"\bS\. (?P<von>\d+)(?:[–-](?P<bis>\d+))?"
    r"|\bKap(?:\.|iteln?) (?P<kapitel>\d+(?:\.\d+)*(?:(?:, | und | bis )\d+(?:\.\d+)*)*)"
    r"|(?<![\w.,])(?!\d{1,2}\.\d{1,2}\.\d{4})(?P<abschnitt>\d{1,2})(?:\.\d+)+\b"
)
INDEXZEILE = re.compile(r"\| (\d+)[a-z]? \|[^|]*\| (\d+)–(\d+) \|")

#: Verkleinerte INDEX.md fuer die Negativprobe zu Regel e.
INDEX_PROBE = "## winner-handbuch\n\n| 04 | Kapitel 4 | 55–69 |\n"


def _zeilen(pfad, abschnitte=None):
    """Zeilen (Nummer, Text), wahlweise nur aus den genannten Hauptabschnitten."""
    aktuell = None
    for nummer, text in enumerate(pfad.read_text(encoding="utf-8").splitlines(), start=1):
        if text.startswith("## "):
            treffer = re.match(r"## (\d+)\b", text)
            aktuell = int(treffer[1]) if treffer else None
        if abschnitte is None or aktuell in abschnitte:
            yield nummer, text


def _feld(pfad, name):
    """Zeilennummer und Inhalt eines Feldes der Kopftabelle."""
    for nummer, text in _zeilen(pfad):
        treffer = re.match(rf"\|\s*{name}\s*\|(.*)\|\s*$", text)
        if treffer:
            return nummer, treffer[1].strip()
    pytest.fail(f"{pfad.name}: Feld '{name}' fehlt in der Kopftabelle", pytrace=False)


def _git(*argumente):
    return subprocess.run(
        ["git", *argumente], cwd=REPO_ROOT, capture_output=True, text=True, check=False
    )


def _flacher_klon():
    return _git("rev-parse", "--is-shallow-repository").stdout.strip() == "true"


# --- Regeln: jede liefert die Liste ihrer Befunde ---------------------------


def regel_a(dokument):
    """Kennungen in den Tabellen der Abschnitte 4 und 5 sind in L1 definiert."""
    definiert = set()
    for _, text in _zeilen(L1, abschnitte={4, 5, 6, 7}):
        treffer = re.match(r"\|\s*((?:NFA|SIA|FA|SA)-\d+)\s*\|", text)
        if treffer:
            definiert.add(treffer[1])
    assert definiert, "keine Anforderung in L1, Abschnitte 4 bis 7, gefunden"
    befunde = []
    for nummer, text in _zeilen(dokument, abschnitte={4, 5}):
        if not text.startswith("|"):
            continue
        for art, erste, letzte in KENNUNG.findall(text):
            for zahl in range(int(erste), int(letzte or erste) + 1):
                kennung = f"{art}-{zahl:02d}"
                if kennung not in definiert:
                    befunde.append(f"{dokument.name}:{nummer}: {kennung} fehlt in {L1.name}")
    return befunde


def regel_b(dokument):
    """Repository-Pfade in Backticks existieren."""
    return [
        f"{dokument.name}:{nummer}: Pfad {pfad} fehlt im Repository"
        for nummer, text in _zeilen(dokument)
        for pfad in PFAD.findall(text)
        if not (REPO_ROOT / pfad).exists()
    ]


def regel_c(dokument):
    """Der Commit im Feld Projektstand ist ein Vorfahr von HEAD."""
    nummer, inhalt = _feld(dokument, "Projektstand")
    commits = re.findall(r"`([0-9a-f]{7,40})`", inhalt)
    if not commits:
        return [f"{dokument.name}:{nummer}: kein Commit im Feld Projektstand"]
    return [
        f"{dokument.name}:{nummer}: Commit {commit} ist kein Vorfahr von HEAD"
        for commit in commits
        if _git("merge-base", "--is-ancestor", commit, "HEAD").returncode != 0
    ]


def regel_d(dokument):
    """Die Versionen im Feld Bezug stimmen mit den Koepfen der Quellen ueberein."""
    nummer, inhalt = _feld(dokument, "Bezug")
    befunde = []
    for quelle in (L1, PHASENPLAN):
        pfad = quelle.relative_to(REPO_ROOT).as_posix()
        genannt = re.search(rf"`{re.escape(pfad)}` \(v(\d+\.\d+)\)", inhalt)
        quellzeile, version = _feld(quelle, "Version")
        ist = version.split()[0]
        if genannt is None or genannt[1] != ist:
            soll = f"v{genannt[1]}" if genannt else "keine Version"
            befunde.append(
                f"{dokument.name}:{nummer}: Bezug nennt {soll} fuer {pfad}, "
                f"dort steht {ist} (Zeile {quellzeile})"
            )
    return befunde


def _kapitelseiten(index_text):
    """Seitenbereiche je Kapitel des Leitbuchs; 36 und 36b zaehlen zusammen."""
    seiten: dict[int, set[int]] = {}
    im_buch = False
    for text in index_text.splitlines():
        if text.startswith("## "):
            im_buch = text.startswith("## winner-handbuch")
        treffer = INDEXZEILE.match(text) if im_buch else None
        if treffer:
            kapitel, von, bis = (int(wert) for wert in treffer.groups())
            seiten.setdefault(kapitel, set()).update(range(von, bis + 1))
    return seiten


def _kapitelliste(angabe):
    """Kapitelnummern aus "46.3", "42 und 43" oder "48 bis 50"."""
    kapitel = {int(teil.split(".")[0]) for teil in re.split(r", | und | bis ", angabe)}
    return set(range(min(kapitel), max(kapitel) + 1)) if " bis " in angabe else kapitel


def regel_e(dokument, index_text):
    """Seitenangaben liegen im Seitenbereich des zuletzt genannten Kapitels.

    Liefert Befunde, Zahl der geprueften Angaben und Angaben ohne Kapitelbezug.
    Der Bezug gilt innerhalb einer Tabellenzelle oder eines Absatzes.
    """
    seiten = _kapitelseiten(index_text)
    befunde, geprueft, ohne_bezug = [], 0, []
    for nummer, text in _zeilen(dokument):
        for zelle in text.split(" | "):
            kapitel: set[int] = set()
            for stelle in BUCHSTELLE.finditer(zelle):
                if stelle["kapitel"]:
                    kapitel = _kapitelliste(stelle["kapitel"])
                    continue
                if stelle["abschnitt"]:
                    kapitel = {int(stelle["abschnitt"])}
                    continue
                ort = f"{dokument.name}:{nummer}: {stelle[0]}"
                if not kapitel:
                    ohne_bezug.append(ort)
                    continue
                geprueft += 1
                erlaubt = set().union(*(seiten.get(k, set()) for k in kapitel))
                grenzen = {int(stelle["von"]), int(stelle["bis"] or stelle["von"])}
                if not grenzen <= erlaubt:
                    befunde.append(f"{ort} liegt nicht in Kapitel {sorted(kapitel)}")
    return befunde, geprueft, ohne_bezug


def regel_f(dokument):
    """Keine UTF-8-Umlaute, auch nicht in zerlegter Form."""
    return [
        f"{dokument.name}:{nummer}: Umlaut '{zeichen}'"
        for nummer, text in _zeilen(dokument)
        for zeichen in UMLAUT.findall(unicodedata.normalize("NFC", text))
    ]


# --- Pruefung des Dokuments --------------------------------------------------


def _pruefe(befunde):
    if befunde:
        pytest.fail("\n".join(befunde), pytrace=False)


def test_regel_a_kennungen_in_l1():
    _pruefe(regel_a(DOKUMENT))


def test_regel_b_pfade_vorhanden():
    _pruefe(regel_b(DOKUMENT))


def test_regel_c_projektstand_ist_vorfahr():
    if _flacher_klon():
        pytest.skip("flacher Klon: Abstammung des Commits nicht pruefbar")
    _pruefe(regel_c(DOKUMENT))


def test_regel_d_versionen_im_bezug():
    _pruefe(regel_d(DOKUMENT))


def test_regel_e_seiten_im_kapitel():
    ordner = os.environ.get("AMR_FACHBIBLIOTHEK", "")
    if not ordner:
        pytest.skip("AMR_FACHBIBLIOTHEK nicht gesetzt: Buchseiten nicht geprueft")
    index = Path(ordner) / "INDEX.md"
    if not index.is_file():
        pytest.fail("AMR_FACHBIBLIOTHEK gesetzt, dort liegt keine INDEX.md", pytrace=False)
    befunde, geprueft, ohne_bezug = regel_e(DOKUMENT, index.read_text(encoding="utf-8"))
    print(f"\n{geprueft} Seitenangaben geprueft, {len(ohne_bezug)} ohne Kapitelbezug:")
    print("\n".join(ohne_bezug))
    assert geprueft > 0, "keine Seitenangabe mit Kapitelbezug gefunden"
    _pruefe(befunde)


def test_regel_f_keine_umlaute():
    _pruefe(regel_f(DOKUMENT))


# --- Negativproben: genau eine eingebaute Abweichung je Regel ----------------


def _neue_befunde(tmp_path, regel, muster, ersatz):
    """Befunde, die erst durch die Abweichung in der Kopie entstehen."""
    text = DOKUMENT.read_text(encoding="utf-8")
    kopie = tmp_path / DOKUMENT.name
    kopie.write_text(text, encoding="utf-8")
    vorher = regel(kopie)
    veraendert, anzahl = re.subn(muster, ersatz, text, count=1, flags=re.MULTILINE)
    assert anzahl == 1, f"Stelle fuer die Negativprobe fehlt: {muster}"
    kopie.write_text(veraendert, encoding="utf-8")
    neu = [befund for befund in regel(kopie) if befund not in vorher]
    print("\n" + "\n".join(neu))
    return neu


def test_negativprobe_a_unbekannte_kennung(tmp_path):
    neu = _neue_befunde(tmp_path, regel_a, r"^(\| Prediction \|.*)FA-20", r"\1FA-99")
    assert len(neu) == 1 and "FA-99" in neu[0]


def test_negativprobe_b_fehlender_pfad(tmp_path):
    neu = _neue_befunde(tmp_path, regel_b, r"`docs/reference/[^`]+`", "`docs/fehlt.md`")
    assert len(neu) == 1 and "docs/fehlt.md" in neu[0]


def test_negativprobe_c_fremder_commit(tmp_path):
    if _flacher_klon():
        pytest.skip("flacher Klon: Abstammung des Commits nicht pruefbar")
    muster = r"^(\| Projektstand \|.*?)`[0-9a-f]{7,40}`"
    neu = _neue_befunde(tmp_path, regel_c, muster, r"\1`0123abc`")
    assert len(neu) == 1 and "0123abc" in neu[0]


def test_negativprobe_d_falsche_version(tmp_path):
    muster = r"^(\| Bezug \| `docs/anforderungsliste-L1\.md` )\(v\d+\.\d+\)"
    neu = _neue_befunde(tmp_path, regel_d, muster, r"\1(v0.9)")
    assert len(neu) == 1 and "v0.9" in neu[0]


def test_negativprobe_e_seite_ausserhalb(tmp_path):
    neu = _neue_befunde(
        tmp_path,
        lambda kopie: regel_e(kopie, INDEX_PROBE)[0],
        r"(in Kapitel 4 \([^)]*)S\. 56–57",
        r"\1S. 56–70",
    )
    assert len(neu) == 1 and "S. 56–70" in neu[0]


def test_negativprobe_f_umlaut(tmp_path):
    neu = _neue_befunde(tmp_path, regel_f, "^## 1 Ergebnis in Kuerze", "## 1 Ergebnis in Kürze")
    assert len(neu) == 1 and "'ü'" in neu[0]
