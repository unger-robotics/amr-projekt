# Verzahnung Leitbuch Winner – AMR: Anforderungen, Ausbaupakete und Lernweg

## Kopfbereich

| Feld | Inhalt |
| --- | --- |
| Projekt | Autonomer Mobiler Roboter (AMR) – Lernplattform fuer autonomes Fahren (Kfz) |
| Dokumenttyp | Verzahnungsdokument (Planung): ordnet Leitbuch, Anforderungsliste, Phasenplan, Entwicklungsumgebung und Weiterbildungsplan einander zu |
| Version | 1.3 (Entwurf) |
| Datum | 2026-12-25 |
| Autor | Jan (Entwurf erstellt mit KI-Assistent, Freigabe offen) |
| Projektstand | `main` = `f67ccd8` (2026-12-25): ROS 2 Jazzy, Firmware 4.2.0 (Fahrkern) und 3.2.0 (Sensor- und Sicherheitsbasis) |
| Bezug | `docs/anforderungsliste-L1.md` (v1.4), `docs/plan/phasenplan-v2.md` (v2.5), `docs/reference/hardware-software.md`, `planung/testanleitung_pr1_100hz.md`, `transfer/auftrag-k7v.md`. Ausserhalb des Repositorys: Weiterbildungsplan Ausgabe 6, ARM64-Dokument (Stand 25.12.2026), To-do-Liste Lyrical und ARM64 (Version 1.6), Orientierung zum Winner-Handbuch in der Fachbibliothek |
| Abgrenzung | Neues Dokument. Der Lernplan `Verzahnung-Winner-AMR.md` mit den Transferpaketen, den `transfer/auftrag-k7v.md` und `docs/plan/bericht-k7v-phase0.md` zitieren, liegt nicht im Repository und lag bei der Erstellung nicht vor. Seine Kennungen (O6, A1/A3/A4, T1) werden hier weder verwendet noch neu vergeben |
| Zweck | Eine Stelle, an der steht, welche Unterlage wofuer gilt, welches Winner-Kapitel zu welcher Stufe der Funktionskette, welchem Ausbaupaket und welcher Anforderung gehoert und in welcher Reihenfolge gelesen wird. Liefert die Kapitelzuordnung, auf die Annahme A4 des Phasenplans verweist |

## 1 Ergebnis in Kuerze

- **Rahmen.** Das V-Modell aus Winner, Kapitel 4, ordnet die Unterlagen: Die Anforderungsliste L1 steht oben, der Phasenplan in der Mitte, Quelltext und Mac-Labor unten. Auf gleicher Hoehe steht rechts der Test (Abschnitt 3).
- **Funktionskette.** Neun der zwoelf Stufen aus Ziel Z2 des Phasenplans sind im Handbuch durch Abb. 20.1 belegt. Environment, Trajectory Control und Vehicle sind ueber andere Kapitel zugeordnet. Jede Stufe hat jetzt Kapitel, Seiten, Paket und Anforderungen (Abschnitt 4).
- **Lernweg.** Gelesen wird in der Reihenfolge der naechsten Projektschritte, nicht in Buchreihenfolge (Abschnitt 5).
- **Offen.** Zwoelf Abweichungen zwischen den Unterlagen sind in Abschnitt 6 gesammelt, fuenf davon sind erledigt. Vor K3 zu entscheiden sind die doppelt belegten Kennungen (VZ-2). Die Radaranbindung (VZ-3) ist seit dem 2026-12-25 zurueckgestellt, weil keine Radar-Hardware vorhanden ist.

## 2 Unterlagen und ihre Aufgabe

Jede Unterlage hat genau eine Aufgabe:

| Unterlage | Ort | Aufgabe | Stand |
| --- | --- | --- | --- |
| Anforderungsliste L1 | `docs/anforderungsliste-L1.md` | Was das System koennen muss, mit Schwellwert, Testfall und Status | v1.4 vom 2026-12-25: 78 Anforderungen, davon 39 "Erfuellt" und 21 "Nicht umgesetzt" |
| Phasenplan v2 | `docs/plan/phasenplan-v2.md` | Reihenfolge der Ausbaupakete K0–K10 in zwei Makrozyklen, Gates G0–G4 | v2.5 vom 2026-12-25: K0 und K1 abgeschlossen; zu K2 liegen DBC, T-09 und der Tag `k2-dbc-v1` vor; Vorarbeiten K7-V umgesetzt, Referenzaufnahmen und Tag `k7v-refbags-v1` offen; K3 bis K10 seit dem 21.12.2026 zurueckgestellt (To-do-Liste 1.6) |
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
| Ueber dem V: Nutzen und Risiko, Nutzen im Feld | Projektfragen PF1 bis PF3 und Einsatzszenario in L1; Ziele Z1 und Z2 im Phasenplan | Abschlussbericht (`planung/abschlussbericht.md`), Projektmappe des Weiterbildungsplans |
| Anforderungsanalyse ↔ Abnahmetest | L1: FA, NFA, SA, SIA mit Schwellwert | Testfaelle der Ebene R3 (System), Fahrversuche; Abschlussprojekt des Weiterbildungsplans zu FA-06 und FA-07 |
| Systementwurf ↔ Systemtest | Phasenplan v2, `docs/architecture/zielarchitektur.md`, Betriebsmodi (L1 Abschnitt 13), DBC | Testfaelle der Ebene R2 (Integration), Gates G0 bis G4 |
| Komponentenentwurf ↔ Komponententest | `config_drive.h`, `config_sensors.h`, Schnittstellen je Knoten | Testfaelle der Ebene R1 (Komponente), Host-Tests unter `tests/` (121 bestanden am 25.12.2026) |
| Komponentenentwicklung | Firmware, ROS-2-Knoten, Mac-Labor | — |

Die Ebenen R1 bis R3 stammen aus dem Testfall-Verzeichnis in L1, Abschnitt 8.1. Die Zuordnung der Unterlagen zu den Ebenen ist ein Vorschlag dieses Dokuments.

Was daraus folgt:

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

Kennungen nach L1 v1.4. Der Phasenplan vergibt in den Abschnitten 4 und 5 Kennungen als "(neu)", die in L1 zum Teil anders belegt sind. Hier gilt immer die Bedeutung aus L1 (Abschnitt 6, VZ-2). Die Pakete K8a bis K9c nennt der Phasenplan, L1 nennt nur K8 und K9.

| Stufe (Phasenplan Z2) | In Abb. 20.1 | Winner: Kapitel und Seiten | AMR: Ort und Bestand | Paket | L1 |
| --- | --- | --- | --- | --- | --- |
| Environment | — | Kap. 48 bis 50, Einsatzgebiete (S. 1309–1379) | Einsatzszenario in L1: Innenraum, ebener Boden | — | Einsatzszenario |
| Sensors | Sensorschicht: Radare, Lidare, Kameras, IMU, DGPS, digitale Karte | Kap. 14 Ultraschall (S. 269–286), Kap. 15 Radar (S. 287–355), Kap. 16 LiDAR (S. 357–377), Kap. 17 Kamera (S. 379–409) | HC-SR04, Kantensensor und MPU6050 an der Sensor- und Sicherheitsbasis; RPLIDAR A1 und IMX296 am Pi 5; Radar BGT60TR13C geplant | Bestand; Radar K7 (simuliert) und K10 | SIA-02, NFA-02, NFA-04, SA-13, SA-17, SA-18 |
| Sensor Preprocessing | Sensorvorverarbeitung: Objektdetektion und Klassifikation, semantische Pixelklassifikation und weitere | Kap. 15.1 bis 15.4 (S. 289–317), Kap. 18 Maschinelles Sehen (S. 411–444), Kap. 19 Stereosehen (S. 445–474), Kap. 44.3.1 Semantische Segmentierung (S. 1214), Kap. 44.3.2 Objektdetektion (S. 1216) | Hailo-8L mit YOLOv8 am Pi 5 (Bestand); Radarkette nach Phasenplan D-02 auf der Radar-ECU | K8; Radar S-B und K10 | FA-18, FA-15 |
| Perception | Perzeptionsschicht: gridbasierte und objektbasierte Repraesentation | Kap. 20.2 objektbasiert (S. 480), Kap. 20.3 rasterbasiert (S. 493) | Occupancy Grid und Costmap (Bestand); Objektliste neu | K8a | FA-18, FA-19 |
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
| Stufen der Automatisierung | Kap. 2 (S. 25–35) | Einsatzszenario in L1 nennt den Vergleich mit Level 4 auf abgesperrtem Gelaende; dort pruefen |
| Anforderungen und V-Modell | Kap. 4 (S. 55–69): 4.1 (S. 56), 4.3 Formulierung von Anforderungen (S. 60) | Aufbau von L1: Schwellwert, Testfall, Status |
| Sicherheit | Kap. 6 (S. 91–127): 6.2 Funktionale Sicherheit (S. 95), 6.3 SOTIF (S. 113) | SIA-01 bis SIA-17; eine ASIL-Einstufung liegt nicht vor |
| Architektur und Entwurf | Kap. 39 (S. 1035–1076), Kap. 45.4 Referenzentwicklungsprozess (S. 1237) | Zielarchitektur, Betriebsmodi (L1 Abschnitt 13) |
| Testen | Kap. 7.3 (S. 136), Kap. 46.3 (S. 1262), Kap. 46.3.7.2 Funktionale Dekomposition (S. 1283) | Testfall-Verzeichnis L1 8.1, Mac-Labor, Tests je Stufe in K7 |
| Daten, Zeit und Update | Kap. 20.2.5 Zeitliche Aspekte (S. 492), Kap. 47.3.1 Entkopplung von Daten und Zeit (S. 1297), Kap. 47.3.2 Runtime-Monitoring (S. 1304) | Zeitstempel und Referenzaufnahmen (K7-V), Umstieg von Jazzy auf Lyrical. Die Abschnitte 20.2.5 und 47.3.1 nennt bereits `transfer/auftrag-k7v.md` |
| Niedrige Geschwindigkeit | Kap. 31 (S. 793–820): 31.4 Technische Realisierung (S. 797) | Ultraschall-Naeherungsstopp (SIA-02), Fahrt mit 0,15 m/s (NFA-05) |

**Pruefstand dieser Zuordnung:** Kapitel, Seiten und Abschnittstitel sind am 25.12.2026 gegen `INDEX.md` und die Textfassung der Fachbibliothek geprueft, Abb. 4.1, 20.1 und 46.16 am Seitenbild. Gelesen sind Abschnitt 4.1, Abschnitt 20.1 und Abschnitt 46.3.7.2. Alle uebrigen Kapitel sind nach Titel und Abschnittsueberschriften zugeordnet, nicht nach ihrem Inhalt. Die Zuordnung ist ein Vorschlag dieses Dokuments.

## 5 Lernreihenfolge am Projekt

Die Orientierung zum Winner-Handbuch ordnet ihre 46 Lernbloecke (LB) nach der Wirkkette des Buchs. Fuer das Projekt gilt die Reihenfolge der naechsten Schritte. Je Lernblock entstehen nach dem Lernweg der Fachbibliothek Stichworte, Erklaerung, Lernnotiz und Exzerpt.

| Nr. | Anlass im Projekt | Winner: Lernblock, Kapitel, Seiten | Weiterbildungsplan | Ergebnis im Projekt |
| --- | --- | --- | --- | --- |
| 1 | Rahmen festlegen; geht sofort und ohne Roboter | LB 3: Kap. 04, Abschnitte 4.1 (S. 56–57) und 4.3 (S. 60–64); LB 1: Kap. 02 (S. 25–35) | — | Abschnitt 3 geprueft; Einordnung des Einsatzszenarios in L1 |
| 2 | Fahrgenauigkeit mit dem aktuellen Stand nachweisen (VZ-4); braucht die Freigabe der Fahrversuche J5 | LB 24: Kap. 34, Abschnitte 34.2 bis 34.5 (S. 889–907); LB 13 und 14: Kap. 21 (S. 511–566) | Etappen 06 und 10, Abschlussprojekt | Messprotokoll zu IT-03 und IT-02 mit Firmware 4.2.0 und 3.2.0 |
| 3 | Stoppfunktionen: Nachweis offen bei SIA-03, SIA-12 und SIA-17 | LB 29: Kap. 06, Abschnitt 6.2 (S. 95–113); LB 5: Kap. 14 (liegt vor) | Etappen 05 und 09 | Stoppzeit je Pfad mit eigener Messstelle statt oberer Schranke |
| 4 | Umstieg von Jazzy auf Lyrical, Referenz sichern | LB 35: Kap. 47 (S. 1289–1308), besonders 47.3.1 (S. 1297); LB 39: Kap. 07 (S. 131–152) | Etappe 10, Datenwege unter ROS 2 | Abnahmeschritte 1 und 3 des ARM64-Dokuments |
| 5 | K3 bis K6: CAN wird Betriebspfad | LB 33: Kap. 39 (S. 1035–1076); LB 34: Kap. 45 (S. 1229–1251) | Etappe 09 | Bereinigte Kennungen (VZ-2, vor K3), Betriebsmodi nach L1 Abschnitt 13, Gates G1 bis G3 |
| 6 | K7: Kettenskelett und Schnittstellen | LB 12: Kap. 20 (S. 477–510); LB 44: Kap. 46, Abschnitt 46.3.7.2 (S. 1283) | — | Schnittstellenliste je Stufe, Latenzbudget |
| 7 | K7 und K10: Radar | LB 6 und 7: Kap. 15 (S. 287–355) | Vertiefung zu Kap. 15 | K7: Radar-Simulator nach SA-13, ohne Entscheidung zu VZ-3. Vor der Beschaffung des Radars, spaetestens vor S-B und K10: Entscheidung zu VZ-3, danach Spike S-B |
| 8 | K8: Wahrnehmung und Umfeldmodell | LB 8: Kap. 16 (S. 357–377); LB 9 und 10: Kap. 17 und 18 (S. 379–444); LB 38: Kap. 44 (S. 1205–1228), besonders 44.3.1 und 44.3.2 (S. 1214–1218) | Etappe 08 liest Abschnitt 17.5 | Objektliste und Umfeldmodell (FA-18, FA-19, SA-14) |
| 9 | K9: Praediktion, Verhalten, Trajektorie | LB 17: Kap. 29, Abschnitt 29.4.2 (S. 743–745); LB 36 und 37: Kap. 42 und 43 (S. 1145–1204) | — | FA-20, FA-21, FA-22, NFA-17, SIA-15 |

Die Zeilen 5 bis 9 gelten erst, wenn die zurueckgestellten Pakete wieder aufgenommen werden. Die Reihenfolge ist ein Vorschlag dieses Dokuments.

## 6 Abweichungen und offene Punkte

Die Kennung VZ gilt nur in diesem Dokument. Stand der Befunde: 2026-12-25.

| Nr. | Befund | Betroffene Unterlage | Vorschlag | Stand |
| --- | --- | --- | --- | --- |
| VZ-1 | Annahme A4: Kapitelzuordnung der Funktionskette "nicht verifiziert" | Phasenplan, Abschnitte 2.2 und 9 | A4 mit Verweis auf Abschnitt 4 schliessen; die Zeile WINNER in Abschnitt 9 um Abb. 20.1 und Abb. 46.16 ergaenzen | erledigt 2026-12-25 (Phasenplan v2.4) |
| VZ-2 | Kennungen sind doppelt belegt: Der Phasenplan vergibt in den Abschnitten 4 und 5 Kennungen als "(neu)", die L1 mit anderer Bedeutung fuehrt. Makrozyklus 1: FA-18 bis FA-21, SA-11 bis SA-13, SA-15, SIA-11 bis SIA-15, NFA-13 bis NFA-15, T-10, T-11, IT-11 und IT-12. Makrozyklus 2: FA-22, FA-23, SA-14, T-12, IT-13 und IT-14. Befund B-V8 nennt davon nur SA-14, FA-22 und T-12. FA-24 bis FA-29, IT-16 und IT-17 gibt es in L1 nicht. Betroffen ist damit schon K3 (FA-18, FA-19, SIA-11, NFA-15). Der Abgleich D-06 ist offen | Phasenplan, Abschnitte 4, 5, 6 und 8.2 | Vor K3 umbenennen. Bis dahin jede Kennung mit Quelle nennen | offen, vor K3 zu entscheiden |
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

## 7 Naechste Schritte

1. Die doppelt belegten Kennungen (VZ-2, D-06) vor K3 bereinigen.
2. Winner LB 3 und LB 1 lesen (Abschnitt 5, Zeile 1). Das geht ohne Roboter.
3. Die Messreihe zu FA-06 und FA-07 vorbereiten (VZ-4). Sie braucht die Freigabe der Fahrversuche J5. Davor steht laut To-do-Liste die Entscheidung zum Akkuschutz OP-13.

Zurueckgestellt am 2026-12-25: die Radaranbindung (VZ-3), bis das Radar beschafft wird, spaetestens bis vor S-B und K10.

Erledigt am 2026-12-25: Dokument nach `docs/plan/` uebernommen, A4 im Phasenplan geschlossen (VZ-1), L1 an zwei Stellen angeglichen (VZ-5, VZ-6). Die Uebereinstimmung mit L1, Phasenplan und Repository prueft `tests/test_verzahnung.py`.

## 8 Bezugsdokumente und Quellen

| Kuerzel | Quelle | Verwendung |
| --- | --- | --- |
| L1 | Anforderungsliste L1 v1.4, 2026-12-25 (`docs/anforderungsliste-L1.md`) | Kennungen, Status, Schwellwerte, Testebenen R1 bis R3 |
| PLAN | Phasenplan v2.5, 2026-12-25 (`docs/plan/phasenplan-v2.md`) | Ziele Z1 und Z2, Pakete, Annahmen A3 und A4, Entscheidungen D-02 und D-06 |
| IST | `docs/reference/hardware-software.md`, 2026-12-25 | Aktueller und frueherer Nachweisstand, 121 Host-Tests (25.12.2026) |
| PR1 | `planung/testanleitung_pr1_100hz.md` | Messwerte vom 24. und 25.12.2026 |
| K7-V | `transfer/auftrag-k7v.md`, `docs/plan/bericht-k7v-phase0.md` | Bezug auf den Lernplan, Befund B-V8, Winner 20.2.5 und 47.3.1 |
| ZIEL | `docs/architecture/zielarchitektur.md`, `planung/roadmap.md`, `planung/DoD-checkliste-phasen.md` | Radaranbindung ueber SPI3 |
| DBC | CAN-Signaldatenbank (`hardware/can-bus/amr_vehicle.dbc`) | Knoten RADAR_ECU, Kennungen 0x300 bis 0x308 und 0x3F0 |
| TODO | To-do-Liste Lyrical und ARM64, Version 1.6, 2026-12-25 (ausserhalb des Repositorys) | Zurueckstellung K3 bis K10, Stand des Mac-Labors, OP-13 vor den Fahrversuchen |
| WBP | Weiterbildungsplan Systementwicklung, Ausgabe 6, 2026-12-25 (ausserhalb des Repositorys) | Etappen 05, 06, 08, 09 und 10, Abschlussprojekt |
| ORIENT | Orientierung zum Winner-Handbuch (Fachbibliothek, ausserhalb des Repositorys) | Lernbloecke LB 1 bis LB 46 |
| WINNER | Winner, H.; Dietmayer, K. C. J.; Eckstein, L.; Jipp, M.; Maurer, M.; Stiller, C. (Hrsg.): Handbuch Assistiertes und Automatisiertes Fahren. 4. Aufl. Wiesbaden: Springer Vieweg, 2024. DOI 10.1007/978-3-658-38486-9 | Leitbuch. Kapitel und Seiten nach `INDEX.md` der Fachbibliothek (Stand 2026-12-24) |
| WINNER-04 | Seiniger, P.; Seeck, A.; Wiggerich, A.: Rahmenbedingungen fuer Fahrerassistenz aus Typgenehmigung und Verbraucherschutz. In: WINNER, S. 55–69 | V-Modell, Abb. 4.1 (S. 57) |
| WINNER-20 | Dietmayer, K.; Gies, F.; Nuss, D.; Reuter, S.; Schreiber, M.: Repraesentation fusionierter Umfelddaten. In: WINNER, S. 477–510 | Verarbeitungskette, Abb. 20.1 (S. 478) |
| WINNER-46 | Eckstein, L.; Winner, H.: Testkonzepte fuer die Absicherung von automatisiertem Fahren. In: WINNER, S. 1253–1287 | Funktionale Dekomposition, Abb. 46.16 (S. 1283) |

Nicht aus Quellen, sondern Vorschlag dieses Dokuments: die Regeln 2 und 3 in Abschnitt 2, die Zuordnung der Unterlagen zu den Ebenen des V-Modells (Abschnitt 3), die Kapitelzuordnung je Stufe (Abschnitt 4.2 und 4.3), die Lernreihenfolge (Abschnitt 5) und die Vorschlaege in Abschnitt 6.
