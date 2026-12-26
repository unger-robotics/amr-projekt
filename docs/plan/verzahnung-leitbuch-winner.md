# Verzahnung Leitbuch Winner – AMR: Anforderungen, Ausbaupakete und Lernweg

## Kopfbereich

| Feld | Inhalt |
| --- | --- |
| Projekt | Autonomer Mobiler Roboter (AMR) – Lernplattform fuer autonomes Fahren (Kfz) |
| Dokumenttyp | Verzahnungsdokument (Planung): ordnet Leitbuch, Anforderungsliste, Phasenplan, Entwicklungsumgebung und Weiterbildungsplan einander zu |
| Version | 1.17 (Entwurf) |
| Datum | 2026-12-26 |
| Autor | Jan (Entwurf erstellt mit KI-Assistent; Abschnitt 3 freigegeben am 2026-12-25, Freigabe des uebrigen Dokuments offen) |
| Projektstand | `main` = `f67ccd8` (2026-12-25): ROS 2 Jazzy, Firmware 4.2.0 (Fahrkern) und 3.2.0 (Sensor- und Sicherheitsbasis) |
| Bezug | `docs/anforderungsliste-L1.md` (v1.12), `docs/plan/phasenplan-v2.md` (v2.7), `docs/reference/hardware-software.md`, `planung/testanleitung_pr1_100hz.md`, `transfer/auftrag-k7v.md`. Ausserhalb des Repositorys: Weiterbildungsplan Ausgabe 6, ARM64-Dokument (Stand 25.12.2026), To-do-Liste Lyrical und ARM64 (Version 1.7), Orientierung zum Winner-Handbuch in der Fachbibliothek |
| Abgrenzung | Neues Dokument. Der Lernplan `Verzahnung-Winner-AMR.md` mit den Transferpaketen, den `transfer/auftrag-k7v.md` und `docs/plan/bericht-k7v-phase0.md` zitieren, liegt nicht im Repository und lag bei der Erstellung nicht vor. Seine Kennungen (O6, A1/A3/A4, T1) werden hier weder verwendet noch neu vergeben |
| Zweck | Eine Stelle, an der steht, welche Unterlage wofuer gilt, welches Winner-Kapitel zu welcher Stufe der Funktionskette, welchem Ausbaupaket und welcher Anforderung gehoert und in welcher Reihenfolge gelesen wird. Liefert die Kapitelzuordnung, auf die Annahme A4 des Phasenplans verweist |

## 1 Ergebnis in Kuerze

- **Rahmen.** Das V-Modell aus Winner, Kapitel 4, ordnet die Unterlagen: Die Anforderungsliste L1 steht oben, Zielarchitektur und CAN-Signaldatenbank in der Mitte, der Quelltext unten. Auf gleicher Hoehe steht rechts der Test. Der Phasenplan legt die Reihenfolge fest und gehoert zu keiner Ebene (Abschnitt 3).
- **Funktionskette.** Neun der zwoelf Stufen aus Ziel Z2 des Phasenplans sind im Handbuch durch Abb. 20.1 belegt. Environment, Trajectory Control und Vehicle sind ueber andere Kapitel zugeordnet. Jede Stufe hat jetzt Kapitel, Seiten, Paket und Anforderungen (Abschnitt 4).
- **Lernweg.** Gelesen wird in der Reihenfolge der naechsten Projektschritte, nicht in Buchreihenfolge (Abschnitt 5).
- **Offen.** Einundzwanzig Abweichungen zwischen den Unterlagen sind in Abschnitt 6 gesammelt, vierzehn davon sind erledigt, darunter seit dem 2026-12-26 die doppelt belegten Kennungen (VZ-2) und der ausbleibende Fahrbefehl am CAN-Gateway (VZ-18). Der `velocity_smoother` wiederholt den letzten Fahrbefehl jetzt hoechstens 0,4 s lang, unter voller Last und bei ausgefallenem Regler bestaetigt (VZ-19). Dabei fiel auf, dass der Regler nach einer Stoerung ohne gueltiges Ziel weiterfahren kann. Das ist behoben und am aufgebockten Roboter nachgewiesen (VZ-20). Den Absturz des Navigators selbst erkennt der Sicherheitsknoten jetzt an der ausbleibenden Rueckmeldung, ebenfalls am aufgebockten Roboter nachgewiesen (VZ-21). Die Radaranbindung (VZ-3) ist seit dem 2026-12-25 zurueckgestellt, weil keine Radar-Hardware vorhanden ist.

## 2 Unterlagen und ihre Aufgabe

Jede Unterlage hat genau eine Aufgabe:

| Unterlage | Ort | Aufgabe | Stand |
| --- | --- | --- | --- |
| Anforderungsliste L1 | `docs/anforderungsliste-L1.md` | Was das System koennen muss, mit Schwellwert, Testfall und Status | v1.12 vom 2026-12-26: 91 Anforderungen, davon 39 "Erfuellt" und 29 "Nicht umgesetzt" |
| Phasenplan v2 | `docs/plan/phasenplan-v2.md` | Reihenfolge der Ausbaupakete K0–K10 in zwei Makrozyklen, Gates G0–G4 | v2.7 vom 2026-12-26: Kennungen an L1 angeglichen, Fahrbefehl am Gateway ueberwacht (SIA-21); K0 und K1 abgeschlossen; zu K2 liegen DBC, T-09 und der Tag `k2-dbc-v1` vor; Vorarbeiten K7-V umgesetzt, Referenzaufnahmen und Tag `k7v-refbags-v1` offen; K3 bis K10 seit dem 21.12.2026 zurueckgestellt (To-do-Liste 1.6) |
| Hardware, Software und Nachweise | `docs/reference/hardware-software.md` | Verbauter Stand, Versionen, aktuelle und fruehere Messwerte | 2026-12-25 |
| ARM64-Dokument | `AMR-Mac-Lyrical-Start/`, von Git ignoriert | Entwicklungsumgebung, Umstieg auf Lyrical, Wartungsfristen bis 2031 | Stand 25.12.2026 |
| Lyrical-Mac-Arbeitsplan | ebenda | Aufbau des Mac-Labors | 20.12.2026; laut To-do-Liste 1.6 abgeschlossen, gilt damit als Nachweis und nicht mehr als Anleitung |
| To-do-Liste Lyrical und ARM64 | ebenda | Laufende Aufgaben und Freigaben | Version 1.6 vom 25.12.2026 |
| Weiterbildungsplan Systementwicklung | ausserhalb des Repositorys | Lernweg in zehn Etappen und Abschlussprojekt | Ausgabe 6 vom 25.12.2026 |
| Winner-Handbuch mit Orientierung | Fachbibliothek, ausserhalb des Repositorys | Leitbuch: Begriffe, Verfahren, Lernplan mit 46 Lernbloecken | Orientierung liegt vor, Kapitel 14 ist bearbeitet |

So greifen die Unterlagen ineinander:

```mermaid
flowchart TD
    WIN["Winner-Handbuch<br>Begriffe und Verfahren"]
    L1["Anforderungsliste L1<br>Was und wie gut?"]
    PLAN["Phasenplan v2<br>In welcher Reihenfolge?"]
    CODE["Firmware, ROS 2, Mac-Labor<br>Umsetzung"]
    TEST["Testfaelle und Messprotokolle<br>Nachweis"]
    ENV["ARM64-Dokument, To-do-Liste<br>Umgebung und Wartung"]
    WBP["Weiterbildungsplan<br>Lernweg und Abschlussprojekt"]
    WIN -->|"Kapitel je Stufe"| PLAN
    WIN -->|"Lernbloecke"| WBP
    L1 -->|"Kennungen"| PLAN
    PLAN -->|"Pakete K0 bis K10"| CODE
    ENV -->|"Werkzeuge"| CODE
    CODE --> TEST
    WBP -->|"Messreihe zu FA-06 und FA-07"| TEST
    TEST -->|"Status"| L1
```

Regeln bei Widerspruch:

1. **Kennungen.** L1 geht vor Phasenplan. Das legt Annahme A3 des Phasenplans fest.
2. **Zahlen.** Quelltext und Konfiguration gehen vor Dokumentation. Ein Messwert gilt nur zusammen mit Datum, Softwarestand und Aufbau.
3. **Staende.** Jede Unterlage nennt den Commit, auf den sie sich bezieht. Am 25.12.2026 bezogen sich die Unterlagen auf vier verschiedene Staende (`d517b36`, `7071035`, `f67ccd8` und den Laborzweig).

Die Regeln 2 und 3 sind ein Vorschlag dieses Dokuments.

## 3 Rahmen: V-Modell nach Winner, Kapitel 4

Winner et al. 2024 ordnen in Kapitel 4 (Seiniger, Seeck und Wiggerich, S. 56–57, Abb. 4.1) Anforderungen und Testverfahren in ein V-Modell ein. Links werden die Anforderungen von oben nach unten spezifischer. Rechts steht auf gleicher Hoehe der Test, der sie prueft. Ueber dem V liegt eine Ebene, die nicht zum V-Modell gehoert: vor der Entwicklung die Abwaegung von Nutzen und Risiko, nach dem Serieneinsatz der Nutzen im Feld.

Zuordnung der AMR-Unterlagen zu den Ebenen aus Abb. 4.1:

| Ebene in Abb. 4.1 | Links: Entwicklung und Auslegung | Rechts: Verifikation und Validierung |
| --- | --- | --- |
| Ueber dem V: Nutzen und Risiko, Nutzen im Feld | Ziele Z1 und Z2 im Phasenplan (Nutzen als Lernplattform); eine Abwaegung von Nutzen und Risiko liegt nicht vor | Kein Serieneinsatz, deshalb kein Nutzen im Feld; am naechsten kommt der Lernertrag in der Projektmappe des Weiterbildungsplans |
| Anforderungsanalyse ↔ Abnahmetest | L1: Einsatzszenario sowie FA, NFA, SA, SIA mit Schwellwert | Testfaelle der Ebene R3 (SV-01 bis SV-05) |
| Systementwurf ↔ Systemtest | `docs/architecture/zielarchitektur.md`, Betriebsmodi (L1 Abschnitt 13), DBC | Testfaelle der Ebene R2 (IT-01 bis IT-15, T-07, T-08), darunter IT-03 und IT-02 und damit das Abschlussprojekt des Weiterbildungsplans zu FA-06 und FA-07 |
| Komponentenentwurf ↔ Komponententest | Auslegungswerte in `config_drive.h` und `config_sensors.h`, Schnittstellen je Knoten | Testfaelle der Ebene R1 (T-01 bis T-13 ohne T-07 und T-08); Host-Tests der Firmware, der Sicherheitslogik und des Deadman (29 der 145 Host-Tests) |
| Komponentenentwicklung | Firmware, ROS-2-Knoten, Benutzeroberflaeche | — |

Die Ebenen R1 bis R3 stammen aus dem Testfall-Verzeichnis in L1, Abschnitt 8.1. Die Namen sind gegen das Buch verschoben: R3 heisst "System" und entspricht dem Abnahmetest, R2 heisst "Integration" und entspricht dem Systemtest. Eine eigene Ebene fuer den Integrationstest hat Abb. 4.1 nicht. Die Zuordnung der Unterlagen zu den Ebenen stammt aus diesem Dokument, nicht aus dem Buch. Sie ist in v1.4 gegen die Abschnitte 4.1 und 4.3 geprueft und am 2026-12-25 von Jan freigegeben; v1.5 zieht nur die Testebene von T-07 und T-08 (VZ-16) und die Zahlen nach.

Keiner Ebene zugeordnet sind:

- **Phasenplan mit den Gates G0 bis G4.** Er legt die Reihenfolge der Pakete fest, nicht den Aufbau des Systems. Jeder Makrozyklus durchlaeuft ein eigenes V. Die Gates sind Freigaben und stuetzen sich auf Testfaelle verschiedener Ebenen, zum Beispiel G0 auf T-09 (R1) und G3 auf IT-02, IT-03 und IT-06 (R2).
- **Projektfragen PF1 bis PF3 und Abschlussbericht.** Sie fragen und antworten zu diesem einen System. Ueber dem V steht nach Abb. 4.1 nur, was von der Systemauspraegung unabhaengig ist. Beide bilden den Rahmen der Projektarbeit; die Messwerte im Bericht sind Nachweise der rechten Seite.
- **Mac-Labor.** Es ist ein Werkzeug fuer Bau und Test, kein Teil des Roboters.
- **Uebrige Host-Tests.** 65 pruefen die CAN-Signaldatenbank, 20 die Dokumente der linken Seite (`tests/test_verzahnung.py`, `tests/test_zeitkette.py`), 18 das Werkzeug `bag_check`, 6 das Messprogramm zu IT-09, 7 das Messprogramm zu T-07.

Was daraus folgt:

- Die Paarung links und rechts gilt je Anforderung, nicht je Liste. L1 enthaelt Anforderungen aller Ebenen: Von 78 haben 12 einen Testfall auf R3, 45 hoechstens auf R2, 19 nur auf R1 und 2 keinen (Kreuztabelle in L1, Abschnitt 8.2). NFA-01 (Regelfrequenz) ist zum Beispiel eine Komponentenanforderung und wird zu Recht mit T-01 geprueft.
- Abschnitt 4.3 (S. 60–63) unterscheidet explizite Anforderungen, die allgemein gelten, von impliziten, die nur fuer den beschriebenen Test gelten. NFA-18 ist explizit formuliert, ihr Zahlenwert gilt aber nur fuer die Pruefgeschwindigkeit 0,2 m/s (VZ-14).
- Jede neue Funktion beginnt links mit einer Zeile in L1 und endet rechts auf gleicher Hoehe mit einem Testfall. K7 wiederholt diesen Schritt fuer die Funktionskette (Phasenplan Abschnitt 5: K7 ist die linke Seite des V fuer den zweiten Makrozyklus).
- VDI 2206 bleibt das Vorgehensmodell des Projekts. Winner, Kapitel 4, liefert dazu die Einordnung der Testebenen aus der Fahrzeugentwicklung. Dem Titel nach fuehren die Abschnitte 7.3 (S. 136), 7.4 (S. 141) und 45.4 (S. 1237) das V-Modell weiter.

## 4 Funktionskette: Herkunft und Kapitelzuordnung

### 4.1 Befund zur Herkunft

Ziel Z2 des Phasenplans nennt eine "Winner-Funktionskette" mit zwoelf englischen Stufen von Environment bis Vehicle. Annahme A4 vermerkte dazu bis v2.3: Kapitelzuordnung nicht verifiziert. Die Pruefung an der Fachbibliothek ergibt:

- **Wortlaut.** Als Kette mit diesen zwoelf Namen steht sie im Text keiner der beiden Ausgaben, die in der Fachbibliothek liegen. "Sensor Preprocessing" und "Trajectory Control" kommen im Volltext nicht vor. "Trajectory Planning" steht in der deutschen 4. Auflage nur in den Literaturverzeichnissen der Kapitel 42, 43 und 44.
- **Inhalt.** Abb. 20.1 (Kap. 20, Dietmayer et al., S. 478) zeigt die Verarbeitungskette in vier Schichten: Sensorschicht, Sensorvorverarbeitung, Perzeptionsschicht mit dem Fahrumgebungsmodell als Ergebnis und Applikationsschicht mit Situationspraediktion, Handlungsplanung, Verhaltensentscheidung, Trajektorienplanung und Aktoren.
- **Testsicht.** Abb. 46.16 (Kap. 46, Eckstein und Winner, S. 1283, nach Amersbach 2020) teilt dieselbe Kette fuer den Test in sechs Ebenen von Information Access bis Action. Abschnitt 46.3.7.2 begruendet damit Tests je Teilsystem statt nur am Gesamtsystem.
- **Offen.** Woher die zwoelfstufige englische Fassung stammt, ist nicht belegt. `transfer/auftrag-k7v.md` nennt als Bezug neben Winner den Kurs ACDC.

Die deutschen Begriffe aus Abb. 20.1 entsprechen weitgehend denen in L1, Abschnitt 4.4 (Sensorvorverarbeitung, Umfeldmodell, Praediktion, Verhaltensentscheidung, Trajektorienplanung).

### 4.2 Zuordnung Stufe → Kapitel → Plattform → Paket → Anforderung

Kennungen nach L1 v1.12. Der Phasenplan verwendet seit v2.6 dieselben (Abschnitt 6, VZ-2). SA-22 und FA-31 gelten fuer die ganze Kette und stehen deshalb bei keiner einzelnen Stufe. Die Pakete K8a bis K9c nennt der Phasenplan, L1 nennt nur K8 und K9.

| Stufe (Phasenplan Z2) | In Abb. 20.1 | Winner: Kapitel und Seiten | AMR: Ort und Bestand | Paket | L1 |
| --- | --- | --- | --- | --- | --- |
| Environment | — | Kap. 48 bis 50, Einsatzgebiete (S. 1309–1379) | Einsatzszenario in L1: Innenraum, ebener Boden | — | Einsatzszenario |
| Sensors | Sensorschicht: Radare, Lidare, Kameras, IMU, DGPS, digitale Karte | Kap. 14 Ultraschall (S. 269–286), Kap. 15 Radar (S. 287–355), Kap. 16 LiDAR (S. 357–377), Kap. 17 Kamera (S. 379–409) | HC-SR04, Kantensensor und MPU6050 an der Sensor- und Sicherheitsbasis; RPLIDAR A1 und IMX296 am Pi 5; Radar BGT60TR13C geplant | Bestand; Radar K7 (simuliert) und K10 | SIA-02, NFA-02, NFA-04, SA-13, SA-17, SA-18 |
| Sensor Preprocessing | Sensorvorverarbeitung: Objektdetektion und Klassifikation, semantische Pixelklassifikation und weitere | Kap. 15.1 bis 15.4 (S. 289–317), Kap. 18 Maschinelles Sehen (S. 411–444), Kap. 19 Stereosehen (S. 445–474), Kap. 44.3.1 Semantische Segmentierung (S. 1214), Kap. 44.3.2 Objektdetektion (S. 1216) | Hailo-8L mit YOLOv8 am Pi 5 (Bestand); Radarkette nach Phasenplan D-02 auf der Radar-ECU | K8; Radar S-B und K10 | FA-18, FA-15 |
| Perception | Perzeptionsschicht: gridbasierte und objektbasierte Repraesentation | Kap. 20.2 objektbasiert (S. 480), Kap. 20.3 rasterbasiert (S. 493) | Occupancy Grid und Costmap (Bestand); Objektliste neu | K8a | FA-18, FA-19, FA-32 |
| Localization | Eigenbewegung und Lokalisierung | Kap. 21 SLAM und kartenbasierte Lokalisierung (S. 511–566), Kap. 20.2.4 (S. 492) | SLAM Toolbox, Odometrie, IMU-Fusion am Pi 5 | Bestand | FA-01, FA-02, FA-03, NFA-03, NFA-04, NFA-11 |
| Environment Model | Fahrumgebungsmodell | Kap. 20.1 (S. 478), Kap. 20.4 Fusionierte Umgebungsmodellierung (S. 504), Kap. 20.2.5 Zeitliche Aspekte (S. 492) | Neu: versionierte ROS-2-Nachricht, Objektliste mit stabiler Kennung | K7 (Schnittstelle), K8b | FA-19, SA-14 |
| Prediction | Situationspraediktion | Kein eigenes Kapitel. Kap. 29.4.2 Praediktion von Trajektorien (S. 743–745), Kap. 44.3.3 (S. 1218), Kap. 32.6.2 Kurspraediktion (S. 840) | Neu | K9a | FA-20 |
| Behavior | Handlungsplanung, Verhaltensentscheidung | Kap. 42 (S. 1145–1182): 42.2 Verfahren (S. 1146), 42.3 Architekturen (S. 1168), 42.4 Arbitratorkonzept (S. 1170) | Nav2 Behavior Tree als Ausgangspunkt; nach SIA-15 publiziert nur die Sicherheitslogik auf dem Fahrbefehls-Topic (teilweise umgesetzt) | K9b | FA-21, SIA-15 |
| Trajectory Planning | Trajektorienplanung | Kap. 43 Optimale Trajektorien (S. 1183–1204), Kap. 34.4.1 Trajektorienplanung (S. 896) | Nav2 Planner (Bestand) | K9c | FA-22, NFA-17 |
| Trajectory Control | — | Kap. 34.4.2 Trajektorienfolgeregelung (S. 897), Kap. 34.5 Fahrzeugfuehrungsebene (S. 900), Kap. 32.7 Folgeregelung (S. 844) | RPP-Regler in Nav2 mit 0,15 m/s; Drehzahlregelung mit 50 Hz im Fahrkern | Bestand | NFA-01, NFA-05, NFA-12, FA-06, FA-07 |
| Actuators, Vehicle | Aktoren | Kap. 24 Lenksysteme (S. 611–641), Kap. 25 Bremssysteme (S. 643–668); nur als Vergleich, der AMR lenkt ueber die Raddrehzahlen | Cytron MDD3A und zwei Motoren JGA25-370 | Bestand | SIA-07, SIA-17 |
| Rueckkopplung | — | wie Localization | Odometrie und IMU; ueber CAN 0x200, 0x201 und 0x130 | K3 | NFA-03, NFA-04, NFA-16 |

### 4.3 Querschnittskapitel

| Thema | Winner: Kapitel und Seiten | Bezug im AMR |
| --- | --- | --- |
| Stufen der Automatisierung | Kap. 2 (S. 25–35) | Geprueft: Die Level gelten fuer einzelne Fahrfunktionen, nicht fuer den Roboter oder sein Einsatzgebiet. Das Einsatzszenario in L1 ordnet seit v1.5 je Funktion ein (VZ-13) |
| Anforderungen und V-Modell | Kap. 4 (S. 55–69): 4.1 (S. 56), 4.3 Formulierung von Anforderungen (S. 60) | Aufbau von L1: Schwellwert, Testfall, Status; Geltungsbereich von NFA-18 (VZ-14) |
| Sicherheit | Kap. 6 (S. 91–127): 6.2 Funktionale Sicherheit (S. 95), 6.3 SOTIF (S. 113) | SIA-01 bis SIA-21; eine ASIL-Einstufung liegt nicht vor |
| Architektur und Entwurf | Kap. 39 (S. 1035–1076), Kap. 45.4 Referenzentwicklungsprozess (S. 1237) | Zielarchitektur, Betriebsmodi (L1 Abschnitt 13) |
| Testen | Kap. 7.3 (S. 136), Kap. 46.3 (S. 1262), Kap. 46.3.7.2 Funktionale Dekomposition (S. 1283) | Testfall-Verzeichnis L1 8.1, Mac-Labor, Tests je Stufe in K7 |
| Daten, Zeit und Update | Kap. 20.2.5 Zeitliche Aspekte (S. 492), Kap. 47.3.1 Entkopplung von Daten und Zeit (S. 1297), Kap. 47.3.2 Runtime-Monitoring (S. 1304) | Zeitstempel und Referenzaufnahmen (K7-V), Umstieg von Jazzy auf Lyrical. Die Abschnitte 20.2.5 und 47.3.1 nennt bereits `transfer/auftrag-k7v.md` |
| Niedrige Geschwindigkeit | Kap. 31 (S. 793–820): 31.4 Technische Realisierung (S. 797) | Ultraschall-Naeherungsstopp (SIA-02), Fahrt mit 0,15 m/s (NFA-05) |

**Pruefstand dieser Zuordnung:** Kapitel, Seiten und Abschnittstitel sind am 25.12.2026 gegen `INDEX.md` und die Textfassung der Fachbibliothek geprueft, Abb. 4.1, 20.1 und 46.16 am Seitenbild. Fuer die Zuordnung ausgewertet sind Kapitel 2 und die Abschnitte 4.1, 4.3, 20.1 und 46.3.7.2. Alle uebrigen Kapitel sind nach Titel und Abschnittsueberschriften zugeordnet, nicht nach ihrem Inhalt. Die Zuordnung ist ein Vorschlag dieses Dokuments.

## 5 Lernreihenfolge am Projekt

Die Orientierung zum Winner-Handbuch ordnet ihre 46 Lernbloecke (LB) nach der Wirkkette des Buchs. Fuer das Projekt gilt die Reihenfolge der naechsten Schritte. Je Lernblock entstehen nach dem Lernweg der Fachbibliothek Stichworte, Erklaerung, Lernnotiz und Exzerpt.

| Nr. | Anlass im Projekt | Winner: Lernblock, Kapitel, Seiten | Weiterbildungsplan | Ergebnis im Projekt |
| --- | --- | --- | --- | --- |
| 1 | Rahmen festlegen; geht sofort und ohne Roboter | LB 3: Kap. 04, Abschnitte 4.1 (S. 56–57) und 4.3 (S. 60–64); LB 1: Kap. 02 (S. 25–35) | — | Abschnitt 3 geprueft und freigegeben (v1.4, 2026-12-25); Einordnung des Einsatzszenarios in L1 v1.5 (VZ-13) |
| 2 | Fahrgenauigkeit mit dem aktuellen Stand nachweisen (VZ-4); braucht die Freigabe der Fahrversuche J5 | LB 24: Kap. 34, Abschnitte 34.2 bis 34.5 (S. 889–907); LB 13 und 14: Kap. 21 (S. 511–566) | Etappen 06 und 10, Abschlussprojekt | Messprotokoll zu IT-03 und IT-02 mit Firmware 4.2.0 und 3.2.0 |
| 3 | Stoppfunktionen: Nachweis offen bei SIA-03, SIA-12 und SIA-17 | LB 29: Kap. 06, Abschnitt 6.2 (S. 95–113); LB 5: Kap. 14 (liegt vor) | Etappen 05 und 09 | Stoppzeit je Pfad mit eigener Messstelle statt oberer Schranke |
| 4 | Umstieg von Jazzy auf Lyrical, Referenz sichern | LB 35: Kap. 47 (S. 1289–1308), besonders 47.3.1 (S. 1297); LB 39: Kap. 07 (S. 131–152) | Etappe 10, Datenwege unter ROS 2 | Abnahmeschritte 1 und 3 des ARM64-Dokuments |
| 5 | K3 bis K6: CAN wird Betriebspfad | LB 33: Kap. 39 (S. 1035–1076); LB 34: Kap. 45 (S. 1229–1251) | Etappe 09 | Kennungen bereinigt (VZ-2, 2026-12-26), Fahrbefehl am Gateway ueberwacht (SIA-21, VZ-18), Betriebsmodi nach L1 Abschnitt 13, Gates G1 bis G3 |
| 6 | K7: Kettenskelett und Schnittstellen | LB 12: Kap. 20 (S. 477–510); LB 44: Kap. 46, Abschnitt 46.3.7.2 (S. 1283) | — | Schnittstellenliste je Stufe, Latenzbudget |
| 7 | K7 und K10: Radar | LB 6 und 7: Kap. 15 (S. 287–355) | Vertiefung zu Kap. 15 | K7: Radar-Simulator nach SA-13, ohne Entscheidung zu VZ-3. Vor der Beschaffung des Radars, spaetestens vor S-B und K10: Entscheidung zu VZ-3, danach Spike S-B |
| 8 | K8: Wahrnehmung und Umfeldmodell | LB 8: Kap. 16 (S. 357–377); LB 9 und 10: Kap. 17 und 18 (S. 379–444); LB 38: Kap. 44 (S. 1205–1228), besonders 44.3.1 und 44.3.2 (S. 1214–1218) | Etappe 08 liest Abschnitt 17.5 | Objektliste und Umfeldmodell (FA-18, FA-19, SA-14) |
| 9 | K9: Praediktion, Verhalten, Trajektorie | LB 17: Kap. 29, Abschnitt 29.4.2 (S. 743–745); LB 36 und 37: Kap. 42 und 43 (S. 1145–1204) | — | FA-20, FA-21, FA-22, NFA-17, SIA-15 |

Die Zeilen 5 bis 9 gelten erst, wenn die zurueckgestellten Pakete wieder aufgenommen werden. Die Reihenfolge ist ein Vorschlag dieses Dokuments.

## 6 Abweichungen und offene Punkte

Die Kennung VZ gilt nur in diesem Dokument. Stand der Befunde: 2026-12-26.

| Nr. | Befund | Betroffene Unterlage | Vorschlag | Stand |
| --- | --- | --- | --- | --- |
| VZ-1 | Annahme A4: Kapitelzuordnung der Funktionskette "nicht verifiziert" | Phasenplan, Abschnitte 2.2 und 9 | A4 mit Verweis auf Abschnitt 4 schliessen; die Zeile WINNER in Abschnitt 9 um Abb. 20.1 und Abb. 46.16 ergaenzen | erledigt 2026-12-25 (Phasenplan v2.4) |
| VZ-2 | Kennungen sind doppelt belegt: Der Phasenplan vergibt in den Abschnitten 4 und 5 Kennungen als "(neu)", die L1 mit anderer Bedeutung fuehrt. Makrozyklus 1: FA-18 bis FA-21, SA-11 bis SA-13, SA-15, SIA-11 bis SIA-15, NFA-13 bis NFA-15, T-10, T-11, IT-11 und IT-12. Makrozyklus 2: FA-22, FA-23, SA-14, T-12, IT-13 und IT-14. Befund B-V8 nennt davon nur SA-14, FA-22 und T-12. FA-24 bis FA-29, IT-16 und IT-17 gibt es in L1 nicht. Betroffen ist damit schon K3 (FA-18, FA-19, SIA-11, NFA-15). Der Abgleich D-06 ist offen | Phasenplan, Abschnitte 4, 5, 6 und 8.2 | Vor K3 umbenennen. Bis dahin jede Kennung mit Quelle nennen | erledigt 2026-12-26 (Phasenplan v2.6, L1 v1.10): 10 Kennungen auf vorhandene L1-Kennungen zusammengelegt, 16 neu nummeriert, Zuordnung alt nach neu im Phasenplan, Abschnitt 1.7. L1 bleibt bei <= 1 % Frameverlust (NFA-19), G1 verlangt < 0,1 %; einziger Publisher vor dem Fahrkern bleibt die Sicherheitslogik (SIA-15). Neue Kennungen vergibt nur noch L1 |
| VZ-3 | Radaranbindung widerspruechlich: L1 (SA-17, SA-18) und die Zielarchitektur binden den BGT60TR13C ueber SPI3 an den Pi 5, ebenso `planung/roadmap.md` und `planung/DoD-checkliste-phasen.md`. Der Phasenplan (D-02, entschieden am 2026-09-03) setzt eine Radar-ECU als dritten CAN-Knoten ein, die eine Objektliste sendet. Die CAN-Signaldatenbank enthaelt dafuer den Knoten RADAR_ECU mit 0x300 bis 0x308 und 0x3F0 | L1, `docs/architecture/zielarchitektur.md`, `planung/roadmap.md`, `planung/DoD-checkliste-phasen.md`, Phasenplan, `hardware/can-bus/amr_vehicle.dbc` | Vor der Beschaffung des Radars entscheiden, spaetestens vor S-B und K10. Bis dahin gilt nur der Simulationsmodus nach SA-13 (L1, OP-09); fuer K7 ist die Entscheidung keine Voraussetzung. Die unterlegene Fassung nach dem Verfahren in L1 Abschnitt 11 aendern | zurueckgestellt 2026-12-25, keine Radar-Hardware vorhanden; im Phasenplan 8.2 aufgenommen (ID offen) |
| VZ-4 | FA-06 und FA-07 stehen auf "Erfuellt". Die Istwerte stammen vom 09.03.2026 (ROS 2 Humble, Firmware 4.0.0 und 3.0.0) und sind mit dem aktuellen Stand nicht wiederholt | L1; `docs/reference/hardware-software.md`, Abschnitt 3.2 | Das Abschlussprojekt des Weiterbildungsplans als Wiederholungsmessung fuehren (IT-03, IT-02) | offen, braucht die Freigabe der Fahrversuche |
| VZ-5 | OP-06 nennt F07 "bleibt erfuellt". FA-17 steht seit v1.2 auf "Umgesetzt, Nachweis offen" | L1, Abschnitt 9 | OP-06 an den Status angleichen | erledigt 2026-12-25 (L1 v1.3) |
| VZ-6 | Die Kreuztabelle nennt fuer NFA-03 und NFA-04 die Protokolle P3 und P2. Die Anforderungszeilen nennen den Dauerlauf vom 25.12.2026 | L1, Abschnitt 8.2 | Protokollspalte angleichen | erledigt 2026-12-25 (L1 v1.3) |
| VZ-7 | Der Lernplan `Verzahnung-Winner-AMR.md` mit den Transferpaketen fehlt im Repository und in der Fachbibliothek. Fundort: ausserhalb des Repositorys, im ACDC-Projekt. Der Inhalt ist nicht gesichtet und nicht uebernommen | `transfer/auftrag-k7v.md`, `docs/plan/bericht-k7v-phase0.md` | Datei sichten und die Transferpakete in Abschnitt 5 einordnen | offen, Fundort bekannt |
| VZ-8 | Die Herkunft der zwoelfstufigen englischen Kette ist nicht belegt | Phasenplan, Abschnitt 1 (Z2) | Quelle nachtragen oder die Stufen nach Abb. 20.1 benennen | offen |
| VZ-9 | Im Lernplan der Orientierung fehlt der Haken am Exzerpt zu Kapitel 14. Das Exzerpt liegt vor | Fachbibliothek, Orientierung zum Winner-Handbuch | Haken setzen | offen |
| VZ-10 | Sieben zitierte Commits gibt es seit der Bereinigung der Historie im Repository nicht mehr: `dad529a`, `7dd12bf`, `1c8feb5`, `a247c7b`, `3b0de35`, `73b0198` und `18cc7bb` | `dad529a`: `planung/baseline_k0.md`, `planung/baseline_k0_a.md`, `planung/baseline_k0_b.md`, `planung/baseline_k0_referenzwerte.md`, `planung/baseline_k0.json`, `planung/baseline_k0_a.json`, `planung/baseline_k0_b.json`. `7dd12bf`: `docs/plan/bericht-k7v-phase0.md`, `transfer/auftrag-k7v.md`. `1c8feb5`, `a247c7b`, `3b0de35`: `docs/plan/bericht-k7v-phase1-4.md`. `73b0198`: `docs/plan/bericht-k7v-phase1-4.md` und die beiden Aufnahmen unter `validation/P-AD1/`. `18cc7bb`: `validation/P-CAN2/P-CAN2-A.md` und die beiden `meta.txt` unter `validation/P-CAN2/` | Zuordnung alt nach neu ueber Commit-Titel und Datum als Tabelle nachtragen. Fuer `dad529a` gilt der Tag `baseline-k0` (`343de9c`), fuer `7dd12bf` der Tag `k2-dbc-v1` (`bd65350`). Berichte, JSON- und meta-Dateien bleiben unveraendert | offen |
| VZ-11 | D-05 (Timeout des CAN-Kommandos) ist seit dem 2026-09-03 mit 300 ms entschieden: Arbeitsplan K0–K2 (K1.4 in Anhang A.5, Anhang A.8), L1 Abschnitt 13.3, Signalkatalog und CAN-Signaldatenbank. Der Phasenplan fuehrt D-05 in Abschnitt 8.2 weiter als offen und rechnet in Abschnitt 4 bei SIA-13 (neu) mit 60 ms | Phasenplan, Abschnitte 4 und 8.2 | Zusammen mit D-06 (VZ-2) nachziehen | erledigt 2026-12-25 (Phasenplan v2.5) |
| VZ-12 | L1 widerspricht sich bei der Zeit bis zum Stillstand. Abschnitt 13.3 setzt den Timeout in `CAN_PRIMARY` auf 300 ms, NFA-18 verlangt den Stillstand hoechstens 300 ms nach dem Ausbleiben der Quelle. Fuer das Anhalten bleibt keine Zeit. Dasselbe Muster zeigt SIA-17: Timeout 500 ms, gefordert hoechstens 500 ms bis zum Stillstand, gemessen hoechstens 521 ms (25.12.2026, obere Schranke) | L1, Abschnitt 13.3, NFA-18 und SIA-17 | Vor K5 den Timeout oder den Schwellwert nach dem Verfahren in L1 Abschnitt 11 aendern; Messwerte aus K4 abwarten | erledigt 2026-12-25 (L1 v1.4, Abschnitt 13.5) |
| VZ-13 | Das Einsatzszenario setzte die ODD mit einem "Level-4-Fahrzeug" gleich. Nach Winner, Abschnitt 2.2.3 (S. 28), werden nur einzelne Funktionen eingeordnet, keine Fahrzeuge. Zuordnung: Fahrt mit Nav2 Wirkweise B, ausgelegt fuer Level 4, nicht nachgewiesen (FA-05 und FA-11 nur "Teilweise erfuellt"); Stopp an Kante und Hindernis Wirkweise C, ohne Level; Fernsteuerung Level 0 | L1, Einsatzszenario | Absatz durch die Einordnung je Funktion ersetzen und die Level als Analogie kennzeichnen. Keine Anforderung und kein Schwellwert aendert sich | erledigt 2026-12-25 (L1 v1.5) |
| VZ-14 | NFA-18 gilt nur fuer Geradeausfahrt mit 0,2 m/s. NFA-06 erlaubt 0,40 m/s, dafuer gibt es keinen Schwellwert. Winner, Abschnitt 4.3.2 (S. 62–63), beschreibt explizite Anforderungen als umfassend gueltig; die dort zitierte UN-Regelung Nr. 152 legt dafuer Werte ueber den Geschwindigkeitsbereich fest | L1, NFA-18 und Abschnitt 13.5 | Auslauf als Funktion der Geschwindigkeit angeben. Aus den Annahmen in 13.5 (0,2 m/s, 2 cm) folgt 1 m/s^2, also Auslauf = v / (1 m/s^2): 200 ms bei 0,2 m/s, 400 ms bei 0,40 m/s. Der Wert bei 0,40 m/s ist gerechnet, nicht gemessen | zurueckgestellt 2026-12-25 bis zur ersten Messung am Boden |
| VZ-15 | FA-13 nannte fuer den Deadman weder Startpunkt noch ueberwachte Groesse. Ueberwacht wird die Verbindung: Die Benutzeroberflaeche sendet den Heartbeat selbsttaetig, solange sie verbunden ist. Die Pruefung lief alle 300 ms mit 300 ms Timeout, der Stopp folgte rechnerisch 300 bis 600 ms nach dem letzten Lebenszeichen; gefordert sind weniger als 500 ms. Der Istwert 251,6 ms ist eine Einzelmessung und zaehlt erst bis zu 100 ms nach dem letzten Senden | L1, FA-13; `amr/scripts/dashboard_bridge.py`, `amr/scripts/dashboard_latency_test.py` | Startpunkt "letztes Lebenszeichen" festlegen, Pruefraster verkuerzen und mit mehreren Laeufen messen. Begriff klaeren: Verbindungsueberwachung statt Totmannschalter | erledigt 2026-12-26: L1 v1.6 nennt Startpunkt und ueberwachte Groesse. Pruefraster 50 ms, damit rechnerisch 300 bis 350 ms zuzueglich Uebertragung. Test 5.3 misst zehnmal ab dem letzten Lebenszeichen: hoechstens 348,2 ms (IT-09, 26.12.2026, aufgebockt, Client auf dem Pi 5, ohne WLAN). FA-13 steht seit L1 v1.8 auf "Erfuellt" |
| VZ-16 | T-07 (cliff_latency_test) und T-08 (serial_latency_logger) standen auf R1 (Komponente). T-07 braucht den gestarteten Stack und den fahrenden Roboter; T-08 misst den Weg vom ESP32 zum Pi 5. Die Latenz in T-07 zaehlt vom Empfang von `/cliff` bis zum Nullbefehl auf `/cmd_vel`, also nur im Pi 5; SIA-01 nannte den Wert "End-to-End-Latenz" | L1, Abschnitt 8.1 und SIA-01 | Beide als R2 (Integration) fuehren; Start- und Endpunkt der Latenz in SIA-01 nennen | erledigt 2026-12-25 (L1 v1.6) |
| VZ-17 | T-07 kann einen Ausfall des Kantenstopps im Sicherheitsknoten nicht erkennen. Das Messprogramm sendet beim Empfang von `/cliff` selbst einen Nullbefehl auf `/nav_cmd_vel`. Reagiert der Sicherheitsknoten nicht auf die Kante, reicht er diesen Nullbefehl an `/cmd_vel` durch, und die Messung gilt als bestanden. Nach dem Quelltext sendet der Sicherheitsknoten den Stopp bei der Kante sofort selbst; der Istwert 2,0 ms ist damit plausibel, aber nicht eindeutig zugeordnet | L1, SIA-01; `amr/scripts/cliff_latency_test.py` | Nach der Kantenmeldung den Fahrbefehl weitersenden und den Nullbefehl allein dem Sicherheitsknoten ueberlassen; eigener Stopp erst, wenn 100 ms lang keiner kommt, und dann "nicht bestanden". Danach T-07 wiederholen | erledigt 2026-12-26: Das Messprogramm arbeitet wie vorgeschlagen und faehrt erst los, wenn `/cliff` keine Kante meldet. Der eigene Stopp geht auch direkt auf `/cmd_vel`. Host-Tests belegen "nicht bestanden" bei ausgefallenem und bei haengendem Sicherheitsknoten; das fruehere Programm meldete bei ausgefallenem Kantenstopp "bestanden". T-07 am 26.12.2026, aufgebockt: 1,9 / 1,8 / 1,1 ms. SIA-01 steht seit L1 v1.9 auf "Erfuellt". Der Bremsweg am Boden ist mit dem aktuellen Stand nicht gemessen; er setzt OP-13 und die Freigabe J5 voraus |
| VZ-18 | Nach SA-11 und L1 Abschnitt 13.3 wiederholt das CAN-Gateway den letzten Fahrbefehl mit 50 Hz, auch wenn aus ROS 2 nichts mehr kommt. Faellt die Quelle waehrend der Fahrt aus, zum Beispiel weil die Dashboard-Bridge haengt, bekommt der Fahrkern weiter gueltige Nachrichten: Der Timeout von 300 ms (SIA-17) loest nicht aus, und der Deadman (FA-13) laeuft in derselben Bridge. Der Roboter faehrt mit dem letzten Sollwert weiter. Eine Ueberwachung des Eingangs fordern weder L1 noch Zielarchitektur, Signalbedarf oder Phasenplan. Heute besteht die Luecke nicht: Der Sicherheitsknoten reicht Fahrbefehle nur bei Eingang weiter, bleiben sie aus, stoppt die Firmware nach 500 ms (SIA-04). Einen Fahrbefehl ueber CAN gibt es noch nicht | L1, SA-11, SIA-20 und Abschnitt 13.3; Phasenplan, K4 | Das Gateway ueberwacht das Alter des letzten Fahrbefehls aus ROS 2 und sendet nach Ablauf einen Nullbefehl. Zeitwert und Kennung vor K4 nach dem Verfahren in L1 Abschnitt 11 festlegen und die Zeitkette in Abschnitt 13.5 ergaenzen | erledigt 2026-12-26 (L1 v1.11, Phasenplan v2.7): neue Anforderung SIA-21, Nullbefehl nach 300 ms ohne neuen Fahrbefehl, Motor-PWM 0 nach hoechstens 400 ms. Umgesetzt wird sie mit dem Gateway in K4; dort bestaetigen die gemessenen Luecken die Frist |
| VZ-19 | Faellt in Nav2 der Regler (`controller_server`) waehrend der Fahrt aus, wiederholt der `velocity_smoother` den letzten Fahrbefehl und bremst erst danach. Die Voreinstellung in Nav2 1.3.14 ist 1,0 s (`velocity_timeout`), `nav2_params.yaml` setzt keinen eigenen Wert. In dieser Zeit sieht der Fahrkern gueltige Fahrbefehle: SIA-04 und SIA-17 zaehlen erst ab dem letzten Befehl des `velocity_smoother`, und auch SIA-21 greift nicht. Das gilt schon heute. Bei der eingestellten Geschwindigkeit von 0,15 m/s sind das rechnerisch bis zu 15 cm. Kantenstopp, Ultraschall-Stopp und Not-Stopp wirken weiter. Bricht der Regler geordnet ab, sendet er selbst einen Nullbefehl | `amr/pi5/ros2_ws/src/my_bot/config/nav2_params.yaml`; L1, SIA-17 | `velocity_timeout` ausdruecklich setzen, zum Beispiel auf 0,3 s; das sind sechs Takte des Reglers (20 Hz). Vorher die Luecken auf `/cmd_vel_nav` messen, damit der Roboter nicht unnoetig bremst | erledigt 2026-12-26: `velocity_timeout` 0,4 s. Groesste gemessene Luecke 101,7 ms in 57 s Fahrzeit (aufgebockt, ohne Kamera, Objekterkennung und Benutzeroberflaeche). 0,3 s waeren zu knapp, weil der Regler selbst so lange auf eine aktuelle Costmap wartet. Im Container kam der Nullbefehl hoechstens 499 ms nach dem letzten Befehl des Reglers, vorher 1101 ms (`validation/VZ-19/README.md`). Unter voller Last betrug die groesste Luecke 67,7 ms. Bei angehaltenem oder beendetem Regler kam der Nullbefehl am aufgebockten Roboter in sechs Versuchen nach hoechstens 491 ms, jeweils bei Geradeausfahrt |
| VZ-20 | Bestaetigt der Regler (`controller_server`) einen Fahrauftrag nicht innerhalb von `default_server_timeout` (20 ms), verwirft ihn der `bt_navigator`, ohne ihn abzubrechen (Quelltext Nav2 1.3.14). Holt der Regler den Auftrag nach, faehrt der Roboter ohne gueltiges Navigationsziel. So beobachtet am 2026-12-26, nachdem der Regler mehrmals 1,5 s lang angehalten war; bis zum Stackstopp fuhr er 1,5 s mit 0,15 m/s. Die Ursache ist aus Protokoll und Quelltext erschlossen, nicht einzeln nachgestellt. SIA-04, SIA-17, SIA-21 und die Haltezeit aus VZ-19 greifen nicht, weil gueltige Fahrbefehle kommen. Kantenstopp, Ultraschall-Stopp und Not-Stopp wirken weiter | `amr/pi5/ros2_ws/src/my_bot/config/nav2_params.yaml`; L1, Sicherheitsanforderungen | Zuerst ohne Roboter im Container nachstellen. Dann pruefen, ob ein hoeherer `default_server_timeout` genuegt; er macht den Fall seltener, schliesst ihn aber nicht aus. Sicherer waere, Fahrbefehle aus Nav2 nur bei aktivem Navigationsziel durchzulassen | erledigt 2026-12-26: Im Container mit allen Nav2-Knoten nachgestellt, eine Pause des Reglers von 60 ms genuegt. Der `cliff_safety_node` laesst Fahrbefehle aus Nav2 nur noch bei aktivem Navigationsziel durch, `default_server_timeout` steht auf 1000 ms. Danach kam in keinem Lauf mehr ein Fahrbefehl ohne Ziel an. Am aufgebockten Roboter in drei von drei Versuchen bestaetigt: Der Regler sendete ohne Ziel weiter, auf `/cmd_vel` kam nichts an, die Motor-PWM blieb 0 (`validation/VZ-20/README.md`) |
| VZ-21 | Stuerzt der `bt_navigator` waehrend der Fahrt ab, faehrt der Regler das zuletzt gesetzte Ziel zu Ende (im Container zwei Laeufe, je 1,3 m). Der `lifecycle_manager` meldet den Ausfall nach 4 s, haelt den Regler aber nicht an. Ein Abbruch des Ziels ueber die Benutzeroberflaeche ist dann nicht mehr moeglich. Die Sperre aus VZ-20 greift nicht, weil der letzte gemeldete Stand "aktiv" bleibt. Kantenstopp, Ultraschall-Stopp und Not-Stopp wirken weiter | `amr/scripts/cliff_safety_node.py`; L1, Sicherheitsanforderungen | Ein Lebenszeichen des Navigators auswerten, zum Beispiel die laufende Rueckmeldung der Aktion `navigate_to_pose` | erledigt 2026-12-26: Der `cliff_safety_node` sperrt Fahrbefehle aus Nav2, wenn die Rueckmeldung (100 Hz) laenger als 0,5 s ausbleibt, und sendet einen Nullbefehl. Im Container kam er in drei Laeufen hoechstens 531 ms nach dem Absturz, der Weg betrug hoechstens 0,075 m; ohne die Sperre fuhr der Regler 1,87 m weiter. Am aufgebockten Roboter kam der Nullbefehl in vier von vier Versuchen nach hoechstens 545 ms, die groesste Luecke der Rueckmeldung betrug unter voller Last 17,8 ms. Die Bedienung ueber den Joystick bleibt frei (`validation/VZ-21/README.md`) |

## 7 Naechste Schritte

1. Die Messreihe zu FA-06 und FA-07 vorbereiten (VZ-4), dazu den Bremsweg zu SIA-01 an der Kante (T-07). Beides braucht die Freigabe der Fahrversuche J5. OP-13 steht dem am Labornetzteil nicht entgegen, am Akku bleibt der fehlende Tiefentladeschutz offen (L1 v1.12).

Zurueckgestellt am 2026-12-25: die Radaranbindung (VZ-3), bis das Radar beschafft wird, spaetestens bis vor S-B und K10; der Geltungsbereich von NFA-18 (VZ-14) bis zur ersten Messung am Boden.

Erledigt am 2026-12-25: Dokument nach `docs/plan/` uebernommen, A4 im Phasenplan geschlossen (VZ-1), L1 an zwei Stellen angeglichen (VZ-5, VZ-6). Die Uebereinstimmung mit L1, Phasenplan und Repository prueft `tests/test_verzahnung.py`.

Version 1.4 (2026-12-25): Zuordnung in Abschnitt 3 gegen Winner, Abschnitte 4.1 und 4.3, geprueft und geaendert; VZ-13 bis VZ-16 aufgenommen, VZ-13 mit L1 v1.5 erledigt. Die Zuordnung in Abschnitt 3 ist freigegeben.

Version 1.5 (2026-12-25): VZ-15 umgesetzt (Messung offen), VZ-16 mit L1 v1.6 erledigt, VZ-14 zurueckgestellt, VZ-17 aufgenommen.

Version 1.6 (2026-12-26): VZ-17 umgesetzt (Messung offen), SIA-01 mit L1 v1.7 auf "Umgesetzt, Nachweis offen".

Version 1.7 (2026-12-26): VZ-15 mit der Messung IT-09 und L1 v1.8 erledigt.

Version 1.8 (2026-12-26): VZ-17 mit der Messung T-07 und L1 v1.9 erledigt.

Version 1.9 (2026-12-26): VZ-2 mit Phasenplan v2.6 und L1 v1.10 erledigt, VZ-18 aufgenommen.

Version 1.10 (2026-12-26): VZ-18 mit L1 v1.11 und Phasenplan v2.7 erledigt, VZ-19 aufgenommen.

Version 1.11 (2026-12-26): VZ-19 umgesetzt, Messung unter voller Last offen.

Version 1.12 (2026-12-26): VZ-19 mit der Messung unter voller Last und bei Reglerausfall erledigt, VZ-20 aufgenommen.

Version 1.13 (2026-12-26): VZ-20 umgesetzt (Nachweis am Roboter offen), VZ-21 aufgenommen.

Version 1.14 (2026-12-26): VZ-20 am aufgebockten Roboter nachgewiesen und erledigt.

Version 1.15 (2026-12-26): VZ-21 umgesetzt (Nachweis am Roboter offen).

Version 1.16 (2026-12-26): VZ-21 am aufgebockten Roboter nachgewiesen und erledigt.

Version 1.17 (2026-12-26): Bezug auf L1 v1.12, Abschnitt 7 an die Festlegung zu OP-13 angeglichen.

## 8 Bezugsdokumente und Quellen

| Kuerzel | Quelle | Verwendung |
| --- | --- | --- |
| L1 | Anforderungsliste L1 v1.12, 2026-12-26 (`docs/anforderungsliste-L1.md`) | Kennungen, Status, Schwellwerte, Testebenen R1 bis R3 |
| PLAN | Phasenplan v2.7, 2026-12-26 (`docs/plan/phasenplan-v2.md`) | Ziele Z1 und Z2, Pakete, Annahmen A3 und A4, Entscheidungen D-02 und D-06 |
| IST | `docs/reference/hardware-software.md`, 2026-12-25 | Aktueller und frueherer Nachweisstand, 145 Host-Tests (26.12.2026) |
| PR1 | `planung/testanleitung_pr1_100hz.md` | Messwerte vom 24. und 25.12.2026 |
| K7-V | `transfer/auftrag-k7v.md`, `docs/plan/bericht-k7v-phase0.md` | Bezug auf den Lernplan, Befund B-V8, Winner 20.2.5 und 47.3.1 |
| ZIEL | `docs/architecture/zielarchitektur.md`, `planung/roadmap.md`, `planung/DoD-checkliste-phasen.md` | Radaranbindung ueber SPI3 |
| DBC | CAN-Signaldatenbank (`hardware/can-bus/amr_vehicle.dbc`) | Knoten RADAR_ECU, Kennungen 0x300 bis 0x308 und 0x3F0 |
| TODO | To-do-Liste Lyrical und ARM64, Version 1.7, 2026-12-26 (ausserhalb des Repositorys) | Zurueckstellung K3 bis K10, Stand des Mac-Labors, OP-13 im Akku- und Netzteilbetrieb |
| WBP | Weiterbildungsplan Systementwicklung, Ausgabe 6, 2026-12-25 (ausserhalb des Repositorys) | Etappen 05, 06, 08, 09 und 10, Abschlussprojekt |
| ORIENT | Orientierung zum Winner-Handbuch (Fachbibliothek, ausserhalb des Repositorys) | Lernbloecke LB 1 bis LB 46 |
| WINNER | Winner, H.; Dietmayer, K. C. J.; Eckstein, L.; Jipp, M.; Maurer, M.; Stiller, C. (Hrsg.): Handbuch Assistiertes und Automatisiertes Fahren. 4. Aufl. Wiesbaden: Springer Vieweg, 2024. DOI 10.1007/978-3-658-38486-9 | Leitbuch. Kapitel und Seiten nach `INDEX.md` der Fachbibliothek (Stand 2026-12-24) |
| WINNER-02 | Shi, E.; Gasser, T. M.: Klassifizierung automatisierter Fahrfunktionen. In: WINNER, S. 25–35 | Wirkweisen A bis C, Level 0 bis 5, Geltungsbereich |
| WINNER-04 | Seiniger, P.; Seeck, A.; Wiggerich, A.: Rahmenbedingungen fuer Fahrerassistenz aus Typgenehmigung und Verbraucherschutz. In: WINNER, S. 55–69 | V-Modell, Abb. 4.1 (S. 57); explizite und implizite Anforderungen, Abschnitt 4.3 (S. 60–64) |
| WINNER-20 | Dietmayer, K.; Gies, F.; Nuss, D.; Reuter, S.; Schreiber, M.: Repraesentation fusionierter Umfelddaten. In: WINNER, S. 477–510 | Verarbeitungskette, Abb. 20.1 (S. 478) |
| WINNER-46 | Eckstein, L.; Winner, H.: Testkonzepte fuer die Absicherung von automatisiertem Fahren. In: WINNER, S. 1253–1287 | Funktionale Dekomposition, Abb. 46.16 (S. 1283) |

Nicht aus Quellen, sondern Vorschlag dieses Dokuments: die Regeln 2 und 3 in Abschnitt 2, die Zuordnung der Unterlagen zu den Ebenen des V-Modells (Abschnitt 3, freigegeben am 2026-12-25), die Kapitelzuordnung je Stufe (Abschnitt 4.2 und 4.3), die Lernreihenfolge (Abschnitt 5) und die Vorschlaege in Abschnitt 6.
