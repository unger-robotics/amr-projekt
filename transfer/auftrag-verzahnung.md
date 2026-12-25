# Auftrag VZ – Verzahnung mit dem Leitbuch Winner im Repository verankern

| Feld | Inhalt |
| --- | --- |
| Dokumenttyp | Claude-Code-Auftrag und Ablauf: Verzahnungsdokument uebernehmen, Phasenplan und Anforderungsliste L1 angleichen, Host-Test fuer die Verzahnung |
| Version | 1.3 (1.2 um die Zurueckstellung von VZ-3 im Nachtrag, Abschnitt 6, ergaenzt; 1.2: Nachtrag nach der Umsetzung, VZ-2 vor K3, Regeln c und e wie umgesetzt. Der Auftragstext in Abschnitt 3 ist unveraendert) |
| Datum | 2026-12-25 |
| Ablageort | transfer/auftrag-verzahnung.md (wie auftrag-k7v.md) |
| Ausfuehrung | Claude Code im Mac-Terminal, im Wurzelverzeichnis des Repositorys. Kein Zugriff auf den Pi, kein Roboter noetig |
| Bezug | `docs/plan/phasenplan-v2.md` (v2.3, Annahme A4), `docs/anforderungsliste-L1.md` (v1.2), Verzahnungsdokument 1.0 vom 2026-12-25 (Eingang unter `transfer/`, noch nicht versioniert) |
| Eingangsbedingung | `main` = `origin/main` = `f67ccd8` oder ein Nachfolger; Arbeitsverzeichnis sauber bis auf die bekannten Ausnahmen (Annahme a); `transfer/verzahnung-leitbuch-winner.md` liegt vor; das ARM64-Dokument mit Stand 25.12.2026 liegt unter `AMR-Mac-Lyrical-Start/` |
| Ausgangsbedingung | Verzahnungsdokument liegt unter `docs/plan/`; A4 im Phasenplan geschlossen; L1 an zwei Stellen angeglichen; Host-Test gruen und Negativproben erkannt; Pruefungen nach CLAUDE.md gruen; nichts gepusht ohne Freigabe |

## 0 Idee: was gebaut wird

**In einem Satz:** Die Zuordnung zwischen Leitbuch (Winner), Anforderungsliste L1, Phasenplan und Nachweisen steht an genau einer Stelle im Repository, und ein Host-Test prueft bei jedem Lauf, ob sie noch stimmt.

### 0.1 Problem

- **Vier Staende.** Am 25.12.2026 bezogen sich die Planungsunterlagen auf vier verschiedene Staende: `d517b36` (ARM64-Dokument), `7071035` (Weiterbildungsplan), `f67ccd8` (L1 v1.2) und den Laborzweig.
- **Neun Abweichungen.** Eine Handpruefung am selben Tag fand neun Abweichungen zwischen den Unterlagen (VZ-1 bis VZ-9 im Verzahnungsdokument). Zwei brauchen eine Entscheidung: doppelt belegte Kennungen (VZ-2, vor K3) und die Radaranbindung (VZ-3, vor K7).
- **Leitbuch ohne Anschluss.** Annahme A4 des Phasenplans ist offen: Die Funktionskette hat keine geprueften Kapitelangaben.
- **Leise Fehler.** Abweichungen fallen erst bei einer Handpruefung auf. Beispiel: Der Weiterbildungsplan nannte den Aenderungsvorschlag 1 noch offen, als er schon in `main` lag.
- **Keine Pruefung.** Fuer die CAN-Signaldatenbank prueft T-09 (`tests/test_can_dbc_check.py`) die Uebereinstimmung automatisch. Fuer die Zuordnung zwischen Buch, Anforderung, Paket und Nachweis gibt es nichts Vergleichbares.

Messgroesse ist die Zahl der Abweichungen, die der Host-Test findet. Ziel ist null bei jedem Lauf.

### 0.2 Was gebaut wird

| Nr. | Ergebnis | Ort | Versioniert |
| --- | --- | --- | --- |
| 1 | Verzahnungsdokument: einzige Stelle der Zuordnung Stufe → Kapitel → Paket → Anforderung | `docs/plan/verzahnung-leitbuch-winner.md` | ja |
| 2 | Phasenplan v2.4: A4 geschlossen, Quelle WINNER ergaenzt, Verweis auf die Zuordnung | `docs/plan/phasenplan-v2.md` | ja |
| 3 | L1: zwei redaktionelle Angleichungen (OP-06, Kreuztabelle 8.2) mit Eintrag in Abschnitt 11.2 | `docs/anforderungsliste-L1.md` | ja |
| 4 | Host-Test der Verzahnung: sechs Pruefregeln, je Regel eine Negativprobe | `tests/test_verzahnung.py` | ja |
| 5 | Lokale Unterlagen: To-do-Liste fortgeschrieben. Das ARM64-Dokument mit Stand 25.12.2026 liegt dort bereits | `AMR-Mac-Lyrical-Start/` | nein, lokal ausgeschlossen |

Nicht gebaut wird: Firmware, ROS-2-Code, ein Messlauf, eine neue Anforderung, eine Entscheidung zu VZ-2 oder VZ-3, eine Aenderung an der Fachbibliothek oder am Weiterbildungsplan.

### 0.3 Systemaufbau

```
Quellen (nur lesen)                Zuordnung                           Pruefung
----------------------------       -------------------------------     ---------------------------
docs/anforderungsliste-L1.md  -->  docs/plan/                     -->  tests/test_verzahnung.py
  Kennungen, Version               verzahnung-leitbuch-winner.md       Regeln a bis f (Abschnitt 4)
docs/plan/phasenplan-v2.md    -->    Abschnitt 4: Stufe, Kapitel,        |
  Pakete, Version, A4                Seiten, Paket, Kennung              +--> lokal: pytest
Dateien des Repositorys       -->    Abschnitt 5: Lernreihenfolge        +--> GitHub Actions
INDEX.md der Fachbibliothek   -->    Abschnitt 6: Abweichungen VZ-n           (ohne Fachbibliothek)
  (nur lokal, nur lesen)
```

Wer fuehrt:

- **Kennungen:** L1 (Annahme A3 des Phasenplans).
- **Zuordnung zum Buch:** das Verzahnungsdokument. Der Phasenplan verweist in Abschnitt 5 dorthin und wiederholt nichts.
- **Seiten und Kapitel:** `INDEX.md` der Fachbibliothek. Sie liegt nur auf dem Mac und wird nur gelesen.

### 0.4 Annahmen und ihre Pruefung

Die Annahmen a bis h prueft Claude Code in Phase 0, bevor eine Datei geaendert wird. Annahme i prueft Phase 3, Annahme k prueft Jan.

| Nr. | Annahme | Pruefung | Wenn sie nicht zutrifft |
| --- | --- | --- | --- |
| a | Der Stand ist `f67ccd8` oder ein Nachfolger, `main` = `origin/main`, das Arbeitsverzeichnis ist sauber bis auf drei bekannte Ausnahmen: den Eingang unter `transfer/` (`verzahnung-leitbuch-winner.md`, `auftrag-verzahnung.md`, beide unversioniert), die am 25.12.2026 absichtlich geloeschte Datei `transfer/Phasen-Checkliste.md` und LaTeX-Hilfsdateien unter `planung/vortrag/` | `git status -sb`, `git merge-base --is-ancestor f67ccd8 HEAD` | STOPP, Abweichung berichten |
| b | Die Eingangsdateien sind unveraendert | SHA-256 gegen Abschnitt 2 | Unterschiede zeigen und nachfragen |
| c | Die neun Befunde VZ-1 bis VZ-9 gelten am aktuellen Stand | je Befund die Fundstelle mit Datei und Zeile | entfallene Befunde streichen, neue melden |
| d | Alle L1-Kennungen in den Tabellen der Abschnitte 4 und 5 des Verzahnungsdokuments sind in L1 definiert | Abgleich gegen die Tabellenzeilen in L1. Vorpruefung beim Erstellen: 31 von 31 | Kennung berichtigen oder streichen |
| e | Alle Seitenangaben liegen im Seitenbereich ihres Kapitels | Abgleich gegen `INDEX.md`. Vorpruefung beim Erstellen: 53 von 53 Angaben mit Kapitelbezug; 16 weitere sind ueber die Abschnittsnummer zuzuordnen | Seite berichtigen |
| f | Das Dokument enthaelt nichts, was nach CLAUDE.md nicht oeffentlich werden darf | Durchsicht nach dem Abschnitt "Oeffentliches Repository" | Stelle entfernen und vor dem Commit melden |
| g | Redaktionelle Angleichungen in L1 sind nach Abschnitt 11.1 zulaessig | L1 Abschnitt 11.1 lesen, Vorschlag zur Versionsfuehrung | L1 nicht aendern, Befund nur im Verzahnungsdokument fuehren |
| h | Der neue Test laeuft in GitHub Actions ohne Fachbibliothek und ohne volle Historie | `.github/workflows/can-dbc-check.yml` lesen: Pfadfilter und Klontiefe | Teilpruefung ueberspringen und benennen; Pfadfilter als Vorschlag |
| i | Der Test erkennt Abweichungen wirklich | je Regel eine absichtlich eingebaute Abweichung in einer Kopie | Regel nachbessern |
| k | Die Zuordnung traegt beim Lesen und Bauen | Praxisprobe: Winner LB 3 und LB 1 lesen, Abschnitt 3 des Verzahnungsdokuments dagegen pruefen | Abschnitte 3 und 4 ueberarbeiten, Version 1.2 |

## 1 Reihenfolge – wer macht was

```
Jan                                      Claude Code
-----------------------------------      -----------------------------------
1  Claude Code im Repository starten     Phase 0  Annahmen a bis h pruefen
                                                  (nur lesen) -> Bericht, STOPP
2  Bericht lesen, Freigabe geben         Phase 1  Verzahnungsdokument von
   oder Punkte streichen                          transfer/ nach docs/plan/
                                         Phase 2  Phasenplan v2.4, L1
                                         Phase 3  tests/test_verzahnung.py
                                                  mit Negativproben
                                         Phase 4  To-do-Liste, CLAUDE.md,
                                                  Pruefungen
3  Aenderungen durchsehen, Commits
   freigeben, pushen
4  VZ-2 (vor K3) und VZ-3 (vor K7)
   entscheiden
5  Praxisprobe: Winner LB 3 und LB 1
```

Der Eingang liegt seit dem 25.12.2026 vor: das Verzahnungsdokument unter `transfer/`, das ARM64-Dokument unter `AMR-Mac-Lyrical-Start/`. Phase 0 kann sofort starten. Die Phasen 1 bis 4 aendern nur Dokumentation und einen Test. Sie brauchen weder den Roboter noch den Pi.

## 2 Jans Schritte im Detail

| Nr. | Schritt | Nachweis |
| --- | --- | --- |
| 1 | Claude Code im Wurzelverzeichnis starten und Abschnitt 3 uebergeben. Fuer Regel e braucht es `AMR_FACHBIBLIOTHEK=<pfad-zur-fachbibliothek>`: selbst mit `export` setzen oder Claude Code den Pfad im Terminal nennen | Phase-0-Bericht erscheint |
| 2 | Phase-0-Bericht lesen. Freigabe fuer Phase 1 bis 4 geben oder Punkte streichen. Dabei entscheiden: Versionsfuehrung L1, Pfadfilter im Workflow, Aufnahme der Radaranbindung als offener Punkt | Freigabe im Chat |
| 3 | Aenderungen je Datei durchsehen, Commits freigeben, danach pushen. Den Pi bei Gelegenheit per Pull angleichen, ohne Stack-Start | `git log origin/main` zeigt die Commits |
| 4 | VZ-2 (Kennungen, D-06) vor K3 und VZ-3 (Radaranbindung) vor K7 entscheiden | Eintrag im Phasenplan, Abschnitt 8.1 |
| 5 | Praxisprobe: Winner LB 3 (Kap. 04, Abschnitte 4.1 und 4.3) und LB 1 (Kap. 02) lesen und Abschnitt 3 des Verzahnungsdokuments dagegen pruefen | Notiz oder Version 1.2 des Dokuments |

Pruefsummen des Eingangs (SHA-256):

| Datei | Ort | SHA-256 |
| --- | --- | --- |
| `verzahnung-leitbuch-winner.md` | `transfer/` | `e1709e9291e28515dfe8105d3efa040aff9ea0070d1976d58f264892d7784c97` |
| `ARM64-Robotik-Embedded-und-Automotive-Entwicklungsumgebung.md` | `AMR-Mac-Lyrical-Start/` | `86fe7d3aa18019efc33a53fa12580620356d3716add13b01e9861ea0cee8a64f` |

Das ARM64-Dokument und der Weiterbildungsplan gehoeren nicht nach `transfer/`: Der Ordner ist versioniert, beide Unterlagen enthalten persoenliche Links.

## 3 Claude-Code-Auftrag VZ

```
Setze ausschliesslich den Auftrag VZ gemaess transfer/auftrag-verzahnung.md um.
Anforderungsliste L1 und CLAUDE.md haben Vorrang; jede Abweichung im Bericht
markieren. Keine Kennungen erfinden (FA, NFA, SA, SIA, T, IT, SV, D, OP); neue
Punkte nur als Vorschlag mit "ID offen" fuehren.

Ziel:
Die Zuordnung zwischen Leitbuch (Winner), Anforderungsliste L1, Phasenplan und
Nachweisen steht an genau einer Stelle im Repository und wird von einem
Host-Test geprueft. An Roboter, Firmware und ROS-2-Code aendert sich nichts.

Arbeite in fuenf Phasen. Phase 0 ist read-only und endet mit einem Bericht
und STOPP - keine Aenderung vor meiner Freigabe.

Phase 0 - Annahmen pruefen (nur lesen, nichts aendern):
 a) Stand: git status -sb, HEAD, origin/main. Ist f67ccd8 Vorfahr von HEAD?
    Welche Dateien sind unversioniert, geaendert oder geloescht? Bekannte
    Ausnahmen nach Abschnitt 0.4, Annahme a: der Eingang unter transfer/,
    die absichtlich geloeschte transfer/Phasen-Checkliste.md und LaTeX-
    Hilfsdateien unter planung/vortrag/. Alles andere: STOPP.
 b) Eingang: Liegt transfer/verzahnung-leitbuch-winner.md vor, liegt das
    ARM64-Dokument mit Stand 25. Dezember 2026 unter AMR-Mac-Lyrical-Start/?
    SHA-256 beider Dateien gegen Abschnitt 2.
 c) Befunde: VZ-1 bis VZ-9 aus Abschnitt 6 des Verzahnungsdokuments einzeln
    am aktuellen Stand pruefen. Je Befund: trifft zu / entfallen, mit Datei
    und Zeile. VZ-7: mdfind -name "Verzahnung-Winner-AMR" (nur Dateiname);
    Fundort nennen, nichts oeffnen und nichts uebernehmen. VZ-9 nur, wenn
    AMR_FACHBIBLIOTHEK gesetzt ist; dort nichts aendern.
 d) Kennungen: Sind alle FA-, NFA-, SA- und SIA-Kennungen in den
    Tabellenzeilen der Abschnitte 4 und 5 des Verzahnungsdokuments in L1 als
    Zeile definiert? Stimmen alle Repository-Pfade in Backticks?
 e) Buchangaben: Nur wenn AMR_FACHBIBLIOTHEK auf einen Ordner mit INDEX.md
    zeigt: Liegt jede Seitenangabe im Seitenbereich ihres Kapitels
    (Abschnitt "winner-handbuch" der INDEX.md)? Sonst als "nicht geprueft"
    berichten. Die Variable darf nur fuer die Pruefbefehle im Terminal
    gesetzt werden. Der Pfad enthaelt einen Benutzernamen: nicht in
    versionierte Dateien, Commit-Nachrichten oder Testausgaben schreiben.
 f) Oeffentlichkeit: Enthaelt das Verzahnungsdokument etwas, das nach
    CLAUDE.md, Abschnitt "Oeffentliches Repository", nicht committet werden
    darf?
 g) L1-Verfahren: Was verlangt L1 Abschnitt 11.1 fuer eine redaktionelle
    Angleichung ohne geaenderte Anforderung? Vorschlag zur Versionsfuehrung.
    Welche Dateien nennen die L1-Version und muessten nachgezogen werden?
 h) CI: Welche Pfade loesen .github/workflows/can-dbc-check.yml aus, mit
    welcher Klontiefe? Was fehlt dem neuen Test dort? Vorschlag zum
    Pfadfilter (Verzahnungsdokument, L1, Phasenplan).
 -> Bericht a-h als Tabelle (Annahme, Ergebnis, Beleg). Dazu die geplanten
    Aenderungen je Datei. Dann STOPP.

Phase 1 - Verzahnungsdokument (Ergebnis 1):
 - Datei von transfer/ nach docs/plan/ verschieben; in transfer/ bleibt
   keine Kopie. Inhalt nur aendern, wo Phase 0 einen Fehler belegt hat.
 - Kopf: Version 1.1. Abschnitt 6: Spalte "Stand" ergaenzen (offen oder
   erledigt mit Datum).
 - Nicht in mkdocs.yml eintragen: docs/plan/ ist von GitHub Pages
   ausgeschlossen.

Phase 2 - Phasenplan und L1 (Ergebnisse 2 und 3):
 Phasenplan auf v2.4:
 - Kopf: Version und Datum; "Ersetzt" um v2.3 ergaenzen.
 - Neuer Abschnitt 1.5 "Aenderungen v2.3 -> v2.4": A4 geschlossen, kein
   Paketinhalt geaendert.
 - Abschnitt 2.2, Zeile A4: Kapitelzuordnung geprueft, Verweis auf
   docs/plan/verzahnung-leitbuch-winner.md, Abschnitt 4. Hinweis, dass die
   zwoelfstufige englische Benennung so nicht im Handbuch steht (VZ-8).
 - Abschnitt 5: unter der Tabelle "Zuordnung Winner-Kette -> Plattform" ein
   Satz mit Verweis auf Abschnitt 4.2 des Verzahnungsdokuments. Die Tabelle
   selbst nicht aendern.
 - Abschnitt 8.2: bei D-06 auf VZ-2 verweisen. Die Radaranbindung (VZ-3)
   als offenen Punkt mit "ID offen" aufnehmen: (a) Radar-ECU am CAN nach
   D-02, (b) SPI3 am Pi 5 nach SA-17. Nicht entscheiden. Nur nach Freigabe.
 - Abschnitt 9, Zeile WINNER: Verwendung auf "Funktionskette;
   Kapitelzuordnung in verzahnung-leitbuch-winner.md (Abb. 20.1,
   Abb. 46.16)" aendern.
 L1:
 - OP-06: Aussage zu F07 an den Status von FA-17 angleichen (umgesetzt,
   Nachweis offen).
 - Abschnitt 8.2, Zeilen NFA-03 und NFA-04: Protokollspalte an die
   Anforderungszeilen angleichen (Dauerlauf 25.12.2026).
 - Abschnitt 11.2: eine Zeile zur Aenderung. Version nach dem freigegebenen
   Vorschlag aus Phase 0.
 - Keine Anforderung, keinen Schwellwert und keinen Status aendern.
 - Aendert sich eine Versionsnummer, den Bezug im Verzahnungsdokument
   nachziehen.

Phase 3 - Host-Test (Ergebnis 4):
 - tests/test_verzahnung.py nach dem Muster von tests/test_can_dbc_check.py:
   Docstring mit Zweck, Testtyp R1 (ohne Hardware), "Testfall-ID offen".
   Nur Standardbibliothek und pytest.
 - Regeln a bis f aus Abschnitt 4 dieses Auftrags, je Regel eine
   Testfunktion. Die Fehlermeldung nennt Datei, Zeile und Fundstelle.
 - Regel e nur, wenn AMR_FACHBIBLIOTHEK gesetzt ist; sonst pytest.skip mit
   Grund. Den Pfad nie in eine versionierte Datei schreiben.
 - Regel c ueberspringen, wenn der Commit im Klon fehlt.
 - Negativproben als eigene Testfunktionen: in einer Kopie des Dokuments
   unter tmp_path je Regel eine Abweichung einbauen (Kennung FA-99,
   fehlender Pfad, fremder Commit, falsche Versionsangabe, Seite ausserhalb
   des Kapitels, Umlaut). Jede muss erkannt werden.
 - Pfadfilter in .github/workflows/can-dbc-check.yml nur nach Freigabe
   ergaenzen.

Phase 4 - To-do-Liste, Doku, Pruefungen (Ergebnis 5):
 - AMR-Mac-Lyrical-Start/todos-liste.md auf Version 1.6: Abschnitt 2 an das
   ARM64-Dokument vom 25. Dezember 2026 angleichen, Erledigtes und neue
   Punkte aus diesem Auftrag eintragen (VZ-2, VZ-3, Praxisprobe). Nichts
   streichen. Das ARM64-Dokument selbst nicht aendern.
 - CLAUDE.md, Zeile zu docs/plan/: Verzahnung ergaenzen.
 - ruff, mypy, pre-commit, pytest und mkdocs build --strict; bei Fehlern
   stoppen.

Wichtig:
 - Nur Dokumentation und ein Host-Test. Keine Firmware, kein Flash, kein
   Stack-Start, keine Verbindung zum Pi, keine Fahrbewegung.
 - VZ-2 und VZ-3 nicht entscheiden, nur darstellen.
 - Fachbibliothek nur lesen. Keine Buchtexte, Abbildungen oder Auszuege ins
   Repository; nur Kapitelnummern, Abschnittstitel und Seiten.
 - Nichts aus AMR-Mac-Lyrical-Start/ committen. Das ARM64-Dokument enthaelt
   persoenliche Links.
 - Kein git add -A, kein Push, scripts/sync/push-to-github.sh nicht
   aufrufen. Vor jedem Commit git status und git diff --cached zeigen.
 - Die Loeschung von transfer/Phasen-Checkliste.md ist gewollt (Aufraeumen
   vom 25.12.2026). Sie gehoert nicht in die Commits der Ergebnisse 1 bis 4.
 - Der Weiterbildungsplan und die Fachbibliothek liegen ausserhalb des
   Auftrags.
 - Stilregeln: keine UTF-8-Umlaute in Markdown, Terminologie-Norm (Knoten,
   Sicherheitslogik, Fahrkern).

Zeige vor jedem Commit:
 1. Phase-0-Bericht a-h (vor allem anderen),
 2. Aenderungen je Datei mit Bezug auf Phase und Befund VZ-1 bis VZ-9,
 3. Ausgabe von pytest mit den Negativproben,
 4. Liste der Abweichungen von diesem Auftrag,
 5. geplante Commits: je Ergebnis ein Commit, Dateien einzeln benannt.
    Dazu je ein eigener Commit fuer diesen Auftrag
    (transfer/auftrag-verzahnung.md) und fuer die geloeschte
    transfer/Phasen-Checkliste.md.
Noch nicht committen.
```

## 4 Pruefregeln des Host-Tests

| Regel | Prueft | Quelle | In GitHub Actions |
| --- | --- | --- | --- |
| a | Jede L1-Kennung (FA, NFA, SA, SIA) in den Tabellenzeilen der Abschnitte 4 und 5 ist in L1 als Zeile definiert | L1 | ja |
| b | Jeder Pfad in Backticks, der mit `docs/`, `planung/`, `transfer/`, `tests/`, `amr/`, `hardware/` oder `validation/` beginnt, existiert | Repository | ja |
| c | Der Commit im Feld "Projektstand" ist ein Vorfahr von HEAD | git | ja, seit der Workflow die volle Historie holt; nur in einem flachen Klon uebersprungen |
| d | Die Versionen von L1 und Phasenplan im Feld "Bezug" stimmen mit den Koepfen beider Dokumente ueberein | L1, Phasenplan | ja |
| e | Jede Seitenangabe liegt im Seitenbereich ihres Kapitels | `INDEX.md` der Fachbibliothek | uebersprungen |
| f | Das Dokument enthaelt keine UTF-8-Umlaute | CLAUDE.md | ja |

Zu Regel e: Eine Seitenangabe gehoert zu dem Kapitel, das ueber "Kap. N", "Kapitel N", eine Abschnittsnummer "N.x" oder "Abb. N.x" davor genannt ist. "Kap. N bis M" und "Kap. N und M" gelten als gemeinsamer Bereich. Die Zeilen 36 und 36b der `INDEX.md` zaehlen als ein Kapitel. Angaben, die sich keinem Kapitel zuordnen lassen, zaehlt der Test und gibt sie aus.

Regel a schliesst Abschnitt 6 aus, weil dort die abweichend belegten Kennungen des Phasenplans genannt sind (VZ-2).

## 5 Abnahme

| Nachweis | Kriterium | Quelle |
| --- | --- | --- |
| Phase-0-Bericht | a bis h beantwortet, Freigabe erteilt | Abschnitt 3 |
| Verzahnungsdokument | liegt unter `docs/plan/` und nicht mehr unter `transfer/`, Version 1.1, Abschnitt 6 mit Stand je Befund | Phase 1 |
| Phasenplan | v2.4, A4 geschlossen, kein Paketinhalt geaendert | Phase 2, VZ-1 |
| L1 | zwei Stellen angeglichen, keine Anforderung geaendert, Eintrag in 11.2 | Phase 2, VZ-5, VZ-6 |
| Host-Test | Regeln a bis f gruen; sechs Negativproben erkannt; ohne `AMR_FACHBIBLIOTHEK` ist nur Regel e uebersprungen | Phase 3 |
| Pruefungen | ruff, mypy, pre-commit, pytest und `mkdocs build --strict` gruen | Phase 4 |
| Oeffentlichkeit | `git diff --cached` zeigt nur die benannten Dateien, nichts aus `AMR-Mac-Lyrical-Start/` und keinen Pfad mit Benutzernamen | CLAUDE.md |
| Offene Punkte | VZ-2, VZ-3, VZ-7 und VZ-8 dargestellt, nicht entschieden | Jan, Schritt 4 |
| Praxisprobe | Abschnitt 3 des Verzahnungsdokuments haelt der Lektuere von LB 3 und LB 1 stand, sonst Version 1.2 | Jan, Schritt 5 |

Auftrag VZ ist abgeschlossen, wenn alle Zeilen erfuellt sind. Die Messreihe zu FA-06 und FA-07 (VZ-4) ist ein eigener Auftrag, weil sie die Freigabe der Fahrversuche braucht.

## 6 Nachtrag nach Umsetzung (2026-12-25)

Der Auftragstext in Abschnitt 3 steht so, wie er ausgefuehrt wurde. Nach dem Phase-0-Bericht wurde abweichend freigegeben und umgesetzt:

| Punkt | Auftragstext | Freigegeben und umgesetzt |
| --- | --- | --- |
| VZ-2 | Entscheidung vor K7 | Entscheidung vor K3: Der Phasenplan belegt auch in Makrozyklus 1 Kennungen anders als L1 |
| VZ-3 | Entscheidung vor K7 | zurueckgestellt am 2026-12-25, keine Radar-Hardware; Entscheidung vor der Beschaffung, spaetestens vor S-B und K10 (d440303) |
| Regel c | ueberspringen, wenn der Commit im Klon fehlt | nur in einem flachen Klon ueberspringen. Sonst gaelte ein erfundener Commit als "fehlt im Klon", und die Negativprobe schluege nie an |
| Regel e | "Kap. N", "N.x", "Abb. N.x" | zusaetzlich "Kapitel N" |
| CI | Pfadfilter nur als Vorschlag | L1, Phasenplan und Verzahnungsdokument in beiden Pfadfiltern, volle Historie (`fetch-depth: 0`) |
| L1 | Version nach Vorschlag | Version 1.3 |
| Radaranbindung | Aufnahme nur nach Freigabe | offener Punkt mit "ID offen" im Phasenplan, Abschnitt 8.2 |
| Weitere Dateien | nicht genannt | `docs/quality_checks.md` und `docs/reference/hardware-software.md` (Testzahl); im Phasenplan der L1-Bezug und der Zeitabgleich der MCU-Uhren |
| Verzahnungsdokument | unveraendert uebernehmen | Zeile zur privaten Notiz gestrichen, Pfade innerhalb der Fachbibliothek entfernt |

Ergebnis der lokalen Pruefung am 2026-12-25: 113 Host-Tests bestanden. Ohne Fachbibliothek sind es 112, Regel e ist dann uebersprungen. In GitHub Actions lief der Test bis zum Abschluss des Auftrags noch nicht.
