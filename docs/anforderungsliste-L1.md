---
description: >-
  VDI-2206-Anforderungsliste (L1) mit funktionalen und
  nicht-funktionalen Anforderungen.
---

# Anforderungsliste L1 – Autonomer Mobiler Roboter (AMR)

## Kopfbereich

| Feld               | Inhalt                                                              |
|---------------------|---------------------------------------------------------------------|
| Projekt             | Autonomer Mobiler Roboter (AMR) fuer Intralogistik mit KLT-Transport |
| Dokumenttyp         | Anforderungsliste nach VDI 2206, Stufe L1 (Lastenheft)             |
| Version             | 1.12 (OP-13: Geltung fuer Akku- und Netzteilbetrieb, Abschnitt 9)   |
| Datum               | 2026-12-26 (Erstfassung 2026-03-22)                                 |
| Autor               | Jan                                                                 |
| VDI-2206-Stufe      | L1 – Anforderungen definieren                                      |
| Projektfragen       | PF1 (Echtzeitarchitektur), PF2 (Navigationsgenauigkeit), PF3 (Navigation und Bedien- und Leitstandsebene) |
| Firmware-Versionen  | config_drive.h v4.2.0, config_sensors.h v3.2.0                     |
| Nav2-Konfiguration  | nav2_params.yaml, mapper_params_online_async.yaml                   |

### Stand der Umsetzung

Stand 25.12.2026: ROS 2 Jazzy, Firmware 4.2.0 (Fahrkern) und 3.2.0 (Sensor- und
Sicherheitsbasis). Die Liste enthaelt auch Anforderungen an Funktionen, die es
noch nicht gibt. Massgeblich ist die Spalte Status:

| Status | Bedeutung |
|---|---|
| Erfuellt | umgesetzt, Schwellwert nachgewiesen oder am Bestand geprueft |
| Teilweise erfuellt | umgesetzt, Messwert ohne eigenes Protokoll |
| Umgesetzt, Nachweis offen | im Code vorhanden, Schwellwert nicht oder nicht eindeutig gemessen |
| Teilweise umgesetzt | nur ein Teil der Anforderung ist vorhanden |
| Nicht nachgewiesen | Messung oder Pruefmittel fehlt |
| Nicht erfuellt | gemessen, Schwellwert verfehlt |
| Nicht umgesetzt | Funktion ist nicht vorhanden |

Mit dem aktuellen Stand gemessen sind NFA-03, NFA-04, SIA-04, SIA-08 und SIA-14
(25.12.2026, Roboter aufgebockt, `planung/testanleitung_pr1_100hz.md`), dazu
NFA-02 unter Jazzy (20.12.2026) und FA-13 (26.12.2026, Roboter aufgebockt,
`planung/messprotokoll_phase5.md`), dazu die Latenz zu SIA-01 (26.12.2026,
Roboter aufgebockt, `planung/messprotokoll_phase1_phase2.md`). SIA-04 wurde mit der direkten Vorversion der
Firmware gemessen (`6b39d14`). Die uebrigen Messwerte mit Status "Erfuellt"
stammen aus frueheren Pruefungen mit ROS 2 Humble und Firmware 4.0.0 und 3.0.0;
sie sind mit dem aktuellen Stand nicht wiederholt. Versionen und Nachweise:
[Hardware und Software](reference/hardware-software.md).

---

## Kfz-Analogie (Einordnung)

Die vorliegende Anforderungsliste orientiert sich an der Denkweise einer Kfz-Typgenehmigung (Homologation) nach europaeischem Recht. Im Automobilbereich definiert ISO 26262 die funktionale Sicherheit ueber ASIL-Stufen (Automotive Safety Integrity Level), wobei jedes Sicherheitsziel eine Fehlertoleranzzeit und eine Pruefvorschrift erhaelt. Das AMR-Projekt nutzt keine formale ASIL-Einstufung, uebertraegt jedoch die Struktur: Jede Anforderung benennt eine Funktion oder Gefaehrdung, einen messbaren Schwellwert und einen Nachweis. Die Spalte "Kfz-Pendant" ordnet jede AMR-Anforderung einem bekannten Automobilkonzept zu, damit der Leser die Parallele zwischen Roboter und Fahrzeug nachvollziehen kann. Wie bei einer Kfz-Einzelabnahme (HU/TUeV) erfordert jede Anforderung einen dokumentierten Nachweis — fehlt dieser, entspricht das einer fehlenden Bremswegmessung im Pruefbericht. Die Rueckverfolgbarkeitsmatrix am Ende dieses Dokuments ordnet jede Anforderung einer V-Modell-Pruefebene (Pruefstandtest, Fahrversuch, Typgenehmigung) zu, analog zu den drei Stufen einer Kfz-Zulassung.

---

## Einsatzszenario

Der AMR operiert in einer strukturierten Indoor-Umgebung (Buero, Labor, Lager) auf ebenem Boden mit bekannten, kartierbaren Strukturen. Diese Umgebung ist seine Operational Design Domain (ODD): Der Roboter navigiert autonom nur innerhalb der definierten Umgebung, nicht auf oeffentlichen Strassen und nicht unter Witterungseinfluss.

Eingeordnet wird nicht der Roboter, sondern jede Fahrfunktion einzeln (Winner et al. 2024, S. 28). Die Fahrt mit Nav2 fuehrt den Roboter kontinuierlich laengs und quer (Wirkweise B) und ist fuer Level 4 ausgelegt: Sie ist auf den kartierten Innenraum beschraenkt und erwartet keine Uebernahme durch einen Menschen; nachgewiesen ist dieses Level nicht. Der Stopp an Kante und Hindernis greift nur bei Gefahr ein (Wirkweise C) und traegt deshalb kein Level. Bei der Fernsteuerung faehrt der Mensch selbst (Level 0); der Deadman stoppt bei Verbindungsverlust. Die Level sind fuer Kraftfahrzeuge im Strassenverkehr definiert und gelten hier als Analogie.

Quelle: Shi, E.; Gasser, T. M.: Klassifizierung automatisierter Fahrfunktionen. In: Winner, H. et al. (Hrsg.): Handbuch Assistiertes und Automatisiertes Fahren. 4. Aufl. Wiesbaden: Springer Vieweg, 2024, S. 25–35.

| Merkmal              | Auspraegung                                          | Kfz-Vergleich                        |
|----------------------|------------------------------------------------------|--------------------------------------|
| Antriebskonzept      | Differentialantrieb, zwei Motoren JGA25-370 (1:34)   | Heckantrieb mit Differentialsperre   |
| Rechenarchitektur    | Raspberry Pi 5 (zentral) + 2x ESP32-S3 (dezentral)  | ADAS-Zentralrechner + ECU-Verbund    |
| Kommunikation        | micro-ROS/UART 921600 Baud + CAN-Bus 1 Mbit/s       | CAN-FD + Ethernet (Dual-Path)        |
| Sensorik             | LiDAR, IMU, Ultraschall, Cliff, Kamera + Hailo-8L   | Lidar, ESP, ABS, PDC, Frontkamera    |
| Geschwindigkeit      | 0,15 m/s autonom / 0,40 m/s manuell                 | v_max autonom (L4) / manuell (L0)    |
| Sicherheitskonzept   | Cliff-Safety-Knoten + CAN-Direktpfad + Failsafe     | AEB + redundanter Bremskreis + Watchdog |
| Benutzeroberflaeche  | React-Dashboard (WebSocket + MJPEG)                  | Kombiinstrument + Infotainment       |
| Sprachschnittstelle  | ReSpeaker + Gemini Audio-STT / faster-whisper Fallback → Intent → Missionskommando | Sprachsteuerung im Fahrzeuginnenraum (Cloud + Offline-Fallback) |

---

## 4 Funktionale Anforderungen (FA)

### 4.1 Ebene A – Fahrkern

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| FA-01 | PF2 | MUSS | SLAM Toolbox erzeugt konsistentes Occupancy Grid der Einsatzumgebung | Raumabdeckung, Kartenaufloesung | >= 95 % Abdeckung, 0,05 m Raster | HD-Karte | mapper_params (resolution: 0,05) | IT-04 (slam_validation) | Erfuellt |
| FA-02 | PF2 | MUSS | Lokalisierungsfehler bei Geradeausfahrt mit IMU-Korrektur | Lateralversatz, Heading-Fehler | <= 5 cm lateral, <= 5 Grad Heading (Ist: 2,1 cm / 0,06 Grad) | GPS-Genauigkeit | Messprotokoll P1/P2, config_drive.h | IT-03 (straight_drive_test) | Erfuellt |
| FA-03 | PF2 | MUSS | Zielpunktanfahrt mit definierter Genauigkeit | XY-Abweichung, Gier-Abweichung | <= 0,03 m xy, <= 0,05 rad yaw (Ist: 0,0101 m / 0,0339 rad) | Parkgenauigkeit APA | nav2_params (Goal Checker), Messprotokoll P4 | IT-06 (nav_square_test) | Erfuellt |
| FA-04 | PF2 | MUSS | Statische Hindernisse umfahren ohne Kontakt | Kollisionsereignisse, Inflationsradius | 0 Kollisionen, Inflation >= 0,25 m | Abstandswarnung | nav2_params (inflation_radius: 0,25) | IT-05 (nav_test) | Erfuellt |
| FA-05 | PF2 | SOLL | Dynamischen Hindernissen (Personen) ausweichen | Passierabstand | >= 12 cm (Ist: 12 cm, qualitativ) | AEB-Teilbremsung | Messung Kap. 6 (kein Protokoll, A-F02) | IT-05 (nav_test) | Teilweise erfuellt |
| FA-06 | PF1 | MUSS | Geradeausfahrt 1 m mit reproduzierbarem Ergebnis | Lateralversatz, Heading-Fehler | < 5 cm Drift, < 5 Grad Heading (Ist: 2,1 cm / 0,06 Grad mit IMU) | Spurhaltung LKA | Messprotokoll P1/P2, config_drive.h (wheel_diameter: 65,67 mm) | IT-03 (straight_drive_test) | Erfuellt |
| FA-07 | PF1 | MUSS | Rotation 360 Grad mit definierter Winkeltreue | Winkelfehler | < 5 Grad (Ist: 1,88 Grad) | Lenkwinkelkalibrierung | Messprotokoll P1/P2, config_drive.h (wheel_base: 178,0 mm) | IT-02 (rotation_test) | Erfuellt |
| FA-08 | ueberg. | MUSS | Teleop-Fernsteuerung ueber /cmd_vel im manuellen Modus | Maximalgeschwindigkeit | max 0,40 m/s (Joystick) | Manueller Fahrmodus L0 | Dashboard-Konfiguration | IT-09 (dashboard_latency_test) | Erfuellt |
| FA-09 | PF2 | SOLL | Gespeicherte Karte beim Neustart laden (map_server) | Kartenverfuegbarkeit | Karte nach Neustart nutzbar | Karten-Update Navi | SLAM Toolbox (Serialize/Deserialize) | IT-04 (slam_validation) | Nicht umgesetzt (Launch startet keinen Kartenserver) |
| FA-10 | PF2 | MUSS | 10 Zielanfahrten ohne Kollision absolvieren | Kollisionsfreie Anfahrten | 10/10 kollisionsfrei (Ist: 4/4 WP + 10/10 Docking) | Typ-Fahrversuch | Messprotokoll P4, kapitel_03 (F04) | SV-01 | Erfuellt |
| FA-11 | PF2 | SOLL | Recovery-Verhalten loest Blockaden und Sackgassen | Recovery-Erfolgsquote | >= 80 % (Ist: 80 %, qualitativ) | Ausfallbehandlung | Messung Kap. 6 (kein Protokoll, A-F02) | IT-05 (nav_test) | Teilweise erfuellt |

### 4.2 Ebene B – Bedien- und Leitstandsebene

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| FA-12 | ueberg. | MUSS | Echtzeit-Telemetrie ueber WebSocket und MJPEG-Stream | Telemetrie-Rate, Ports | >= 4 Hz Telemetrie, WS 9090, MJPEG 8082 (Ist: 9,9 Hz) | Kombiinstrument | Messprotokoll P5 (Test 5.2), dashboard_bridge.py | SV-03 | Erfuellt |
| FA-13 | ueberg. | MUSS | Joystick-Fernsteuerung mit Deadman-Sicherung | Befehlslatenz; Deadman: Zeit vom letzten Lebenszeichen der Benutzeroberflaeche (Heartbeat oder Fahrbefehl) bis zum ersten Nullbefehl auf `/cmd_vel` | Latenz < 300 ms (Ist: Mittel 7,0 ms, Maximum 251,6 ms), Deadman < 500 ms (Ist: hoechstens 348,2 ms, 10 Laeufe) | Fernbedienung | Messprotokoll P5 (Test 5.1, 5.3), dashboard_bridge.py | IT-09 (dashboard_latency_test) | Erfuellt (gemessen am 26.12.2026 mit einem Client auf dem Pi 5; die Uebertragung ueber WLAN ist nicht enthalten) |
| FA-14 | ueberg. | SOLL | Validierungstab zeigt Phase-5-Testergebnisse an | Dargestellte Testfaelle | >= 5 Phase-5-Tests sichtbar | Diagnosemodus OBD | Messprotokoll P5, Dashboard TestPanel | SV-03 | Erfuellt |

### 4.3 Ebene C – Intelligente Interaktion

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| FA-15 | PF3 | SOLL | Kameraobjekterkennung ueber Hailo-8L und Gemini-Semantik | Inferenzzeit | < 50 ms (Ist: 34 ms) | ADAS-Objekterkennung | Messung Kap. 6 (kein eigenes Protokoll) | SV-02 | Erfuellt |
| FA-16 | PF3 | MUSS | ArUco-Docking mit reproduzierbarer Genauigkeit | Erfolgsquote, lateraler Versatz | >= 80 % Erfolg, < 2 cm Versatz (Ist: 100 % / 0,73 cm) | Einparken APA | Messprotokoll P4 (Test 4.2) | IT-07 (docking_test) | Erfuellt |
| FA-17 | PF3 | KANN | Sprachschnittstelle wandelt Sprache in Missionskommandos | Befehlsannahme | Intent-Erkennung und Missionsausloesung | Sprachsteuerung HMI | voice_command_node, kapitel_03 (F07) | SV-03 | Umgesetzt, Nachweis offen (kein Testprotokoll) |

### 4.4 Funktionskette automatisiertes Fahren (Erweiterung K1)

Die folgenden Anforderungen bilden die Kette Sensorvorverarbeitung,
Wahrnehmung, Lokalisierung, Umfeldmodell, Praediktion, Verhaltensentscheidung
und Trajektorienplanung ab. Keine davon ist umgesetzt (Stand 25.12.2026); die Spalte
Referenz nennt das vorgesehene Ausbaupaket.

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| FA-18 | PF2 | MUSS | Sensorvorverarbeitung liefert zeitsynchronisierte und plausibilisierte Sensordaten an die Wahrnehmung | Zeitstempelversatz der fusionierten Quellen | <= 50 ms | Sensor-Preprocessing-Steuergeraet | Ausbaupaket K8 | IT-12 | Nicht umgesetzt |
| FA-19 | PF2 | MUSS | Umfeldmodell fuehrt LiDAR-Cluster, Ultraschall und Kameradetektionen zu einer Objektliste mit stabiler Verfolgungskennung zusammen | Konstanz der Verfolgungskennung bei statischem Objekt ueber 5 s | >= 90 % | Umfeldmodell (Sensorfusion) | Ausbaupaket K8 | IT-12 | Nicht umgesetzt |
| FA-20 | PF2 | SOLL | Praediktion schaetzt Objekttrajektorien ueber einen definierten Horizont; der Nachweis erfolgt eigenstaendig gegen eine vermessene Referenztrajektorie | Prognosehorizont, Positionsfehler nach 1 s gegen die Referenztrajektorie, ausgewiesen als Mittelwert und 95-Prozent-Quantil ueber mindestens 30 Vorhersagen | Horizont >= 2 s, Fehler <= 0,25 m | Objektpraediktion ADAS | Ausbaupaket K9 | IT-15 | Nicht umgesetzt |
| FA-21 | PF2 | MUSS | Verhaltensentscheidung waehlt aus Umfeldmodell und Praediktion ein Fahrmanoever | Anzahl Zustaende, Umschaltzeit | >= 5 Zustaende, Umschaltung <= 200 ms | Manoeverentscheidung SAE L3 | Ausbaupaket K9 | IT-13 | Nicht umgesetzt |
| FA-22 | PF2 | MUSS | Trajektorienplanung erzeugt aus der Verhaltensvorgabe eine kollisionsfreie Solltrajektorie fuer die Fahrzeugbewegungsregelung | Kollisionsereignisse, Planungsrate | 0 Kollisionen bei 10 Zielanfahrten, >= 2 Hz | Trajektorienplaner | Ausbaupaket K9 | IT-14 | Nicht umgesetzt |
| FA-23 | PF3 | KANN | Radarziele werden in das Umfeldmodell fusioniert; der Nachweis erfolgt in K7 mit simulierten und in K10 mit realen Zielen | Fusionsnachweis | Radar- und LiDAR-Detektion desselben Objekts ergeben eine gemeinsame Verfolgungskennung | Radarfusion ADAS | Ausbaupakete K7 und K10 | T-12, T-13 | Nicht umgesetzt |

### 4.5 Funktionale Anforderungen aus dem Phasenplan (Version 1.10)

Die Kennungen FA-24 bis FA-27 sind nicht vergeben, FA-28 ist fuer die Radaranbindung
reserviert (Abschnitt 11.4). Schwellwerte mit dem Zusatz *(Vorschlag)* legt K7 fest.

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| FA-29 | PF3 | MUSS | Pan/Tilt-Steuerung ueber CAN erfuellt die Latenzanforderung der Bedien- und Leitstandsebene | Befehlslatenz vom Kommando bis zum Servo | < 300 ms (wie FA-13) | Karosserie-Funktion ueber Fahrzeugbus | Ausbaupaket K6, SA-21, FA-13 | IT-09 | Umgesetzt, Nachweis offen (Servobefehl 0x150 in `can_bridge_node` und Firmware 3.2.0 vorhanden, nur mit `use_can:=True` und ohne Pruefsumme; Latenz ueber CAN nicht gemessen) |
| FA-30 | PF1 | MUSS | Fahrbetrieb ueber CAN erfuellt die Anforderungen an Fahrkern und Navigation unveraendert | Ergebnisse von IT-02, IT-03 und IT-06 ueber CAN | Schwellwerte von FA-03, FA-06 und FA-07 | Regressionsnachweis nach Steuergeraete-Update | Ausbaupaket K5 | IT-02, IT-03, IT-06 | Nicht umgesetzt (kein CAN-Fahrbefehl) |
| FA-31 | PF2 | MUSS | Durchstich der Funktionskette vom Ereignis im Radar-Simulator bis zum Fahrbefehl | Ende-zu-Ende-Latenz | < 100 ms *(Vorschlag)* | Reaktionszeit ADAS-Funktionskette | Ausbaupaket K7, NFA-17 | T-16 | Nicht umgesetzt |
| FA-32 | PF2 | MUSS | Wahrnehmung erzeugt aus LiDAR-Daten eine Objektliste mit Position, Ausdehnung und Klasse (statisch oder dynamisch) | Erkennungsrate, Falschalarme | >= 95 % statischer Hindernisse ab 0,1 m in 2 m Abstand ueber 100 Frames, <= 1 Falschalarm je 100 Frames *(Vorschlag)* | Umfeldsensorik-Objekterkennung | Ausbaupaket K8 | IT-19 | Nicht umgesetzt |

---

## 5 Nicht-funktionale Anforderungen (NFA)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| NFA-01 | PF1 | MUSS | PID-Regelfrequenz im Fahrkern deterministisch | Zyklusrate, Jitter | >= 50 Hz, Jitter < 2 ms (Ist: 50 Hz, < 2 ms) | ECU-Zykluszeit | config_drive.h (control_loop_hz: 50), Messprotokoll P1/P2 | T-01 (motor_test) | Erfuellt |
| NFA-02 | PF2 | MUSS | LiDAR-Scan-Rate genuegt fuer SLAM und Navigation | Scan-Frequenz | >= 5 Hz (Ist: 7,4 bis 7,7 Hz; Datenblatt: 5,5 Hz typ.) | Lidar-Scanrate | Datenblatt RPLIDAR A1, Messprotokoll P3 | T-06 (rplidar_test) | Erfuellt |
| NFA-03 | PF1 | MUSS | Odometrie-Publikationsrate genuegt fuer Regelkreis | Odometrie-Rate | >= 10 Hz (Soll: 20 Hz, Ist: 19,7 Hz) | ABS-Raddrehzahl-Zyklus | config_drive.h (odom_publish_hz: 20), Dauerlauf 25.12.2026 | T-02 (encoder_test) | Erfuellt |
| NFA-04 | PF1 | MUSS | IMU-Abtastrate genuegt fuer Sensorfusion | IMU-Rate | >= 20 Hz (Soll: 50 Hz auf `/imu`, Ist: 48,9 Hz) | ESP-Sensorrate | config_sensors.h (imu_sample_hz: 100, imu_publish_period_ms: 20), Dauerlauf 25.12.2026 | T-04 (imu_test) | Erfuellt |
| NFA-05 | PF2 | MUSS | Autonome Maximalgeschwindigkeit (RPP-Regler) begrenzt | Lineargeschwindigkeit | <= 0,15 m/s | v_max autonom L4 | nav2_params.yaml (desired_linear_vel: 0,15) | IT-05 (nav_test) | Erfuellt |
| NFA-06 | ueberg. | MUSS | Manuelle Maximalgeschwindigkeit (Joystick) begrenzt | Lineargeschwindigkeit | <= 0,40 m/s | v_max manuell L0 | Dashboard-Konfiguration | IT-09 (dashboard_latency_test) | Erfuellt |
| NFA-07 | PF2 | MUSS | Maximale Drehrate begrenzt | Winkelgeschwindigkeit | <= 1,0 rad/s | Lenkgeschwindigkeit | nav2_params.yaml | IT-02 (rotation_test) | Erfuellt |
| NFA-08 | ueberg. | SOLL | Betriebsdauer unter Last genuegt fuer Validierungszyklus | Laufzeit | >= 30 min unter Last | Reichweite WLTP | Berechnung (Samsung INR18650-35E, 3,35 Ah, 3S1P) | — | Nicht nachgewiesen (OP-07) |
| NFA-09 | PF1 | SOLL | CPU-Last des Pi 5 laesst Headroom fuer Erweiterungen | CPU-Auslastung | < 80 % (Ist: < 80 %) | Rechenlast ADAS-ECU | Messung Kap. 6 (kein eigenes Protokoll) | SV-03 | Teilweise erfuellt |
| NFA-10 | PF1 | MUSS | Datenverlust auf micro-ROS-Strecke vernachlaessigbar | Paketverlustrate | < 0,1 % (Ist: < 0,1 %) | CAN-Frameverlust | Messprotokoll P1/P2 | T-08 (serial_latency_logger) | Erfuellt |
| NFA-11 | PF2 | MUSS | Absolute Trajectory Error (ATE) bei Pfadverfolgung | Mittlerer Positionsfehler | < 0,20 m (Ist: MAE 0,161 m / RMSE 0,190 m (T3.1), RMSE 0,030 m (T3.2)) | Pfadfolgefehler | Messprotokoll P3 (Achtung A-F04: ATE ≠ RMSE) | IT-04 (slam_validation) | Erfuellt |
| NFA-12 | PF1 | SOLL | RPP-Controller-Rate bietet genuegend Headroom | Controller-Ausfuehrungsrate | > 1000 Hz (Ist: > 2000 Hz) | Regler-Headroom | Messung Kap. 6 (kein eigenes Protokoll) | IT-05 (nav_test) | Teilweise erfuellt |

### 5.1 Nicht-funktionale Anforderungen der Steuergeraetearchitektur (Erweiterung K1)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| NFA-13 | PF1 | MUSS | CAN-Buslast laesst im Betriebsbus-Modus Reserve fuer Erweiterungen | Buslast bei 1 Mbit/s | <= 30 % | Buslastbudget CAN | Ausbaupakete K3 und K6 | T-10 | Nicht umgesetzt (kein CAN-Betriebsmodus) |
| NFA-14 | PF1 | MUSS | Latenz eines Fahrbefehls vom Pi 5 bis zur Stellgroesse im Fahrkern ueber CAN | Ende-zu-Ende-Latenz, p95 | <= 40 ms | Antriebs-CAN-Latenz | Ausbaupaket K4 | T-11 | Nicht umgesetzt (kein CAN-Fahrbefehl) |
| NFA-15 | PF1 | SOLL | Frame-Jitter periodischer CAN-Nachrichten bleibt begrenzt | Standardabweichung der Zwischenankunftszeit | <= 20 % der Nominalperiode | CAN-Zykluszeittreue | Ausbaupaket K3 | T-10 | Nicht nachgewiesen (T-10 fehlt) |
| NFA-16 | PF1 | MUSS | Transportgleichheit: ein ueber CAN uebertragener Messwert entspricht dem ueber den Referenzpfad uebertragenen Wert desselben Quellzyklus im Rahmen des jeweiligen Encodings | Wertabweichung je Signalklasse (siehe Abschnitt 12) | float32-Signale: 0; quantisierte Signale: <= 1 Quantisierungsstufe | Signalgleichheit redundanter Buspfade | Ausbaupakete K3 und K4, Abschnitt 12 | IT-10 | Nicht nachgewiesen (IT-10 fehlt) |
| NFA-17 | PF2 | SOLL | Ende-zu-Ende-Latenz der Funktionskette von der Sensorzeitmarke bis zur Solltrajektorie | Latenz, p95 | <= 200 ms | ADAS-Verarbeitungskette | Ausbaupaket K9 | IT-14 | Nicht umgesetzt |
| NFA-18 | PF1 | MUSS | Zeit vom Senden des letzten gueltigen Fahrbefehls der aktiven Quelle bis zum sicheren Stillstand; ein selbsttaetiger Quellenwechsel findet dabei nicht statt | Stillstandszeit bis v = 0 und omega = 0 aus Geradeausfahrt mit 0,2 m/s | <= Abschaltzeit nach Abschnitt 13.5 + 200 ms: SERIAL_REFERENCE und CAN_SHADOW <= 900 ms, CAN_PRIMARY <= 550 ms | Anhalteweg aus Reaktionsweg und Bremsweg | Abschnitt 13.5, Ausbaupaket K5, SIA-11 | IT-11 | Nicht umgesetzt (Ist: Firmware-Stopp nach 500 ms ohne Fahrbefehl; Stillstandszeit am Boden nicht gemessen) |
| NFA-19 | PF1 | MUSS | Frameverlust je periodischer CAN-Nachricht bleibt begrenzt | Anteil fehlender Frames je CAN-ID ueber 120 s | <= 1 % je ID | Uebertragungsguete CAN | Ausbaupaket K3, Gate vor K4 | T-10 | Nicht erfuellt (P-CAN2-A, 03.09.2026: 21,5 % und 27,4 % auf 0x200, OP-10) |
| NFA-20 | PF1 | MUSS | Zeitversatz zwischen der CAN-Uebertragung und dem Referenzpfad fuer dasselbe Messsignal | Median und 95-Prozent-Quantil des Zeitversatzes zugeordneter Wertepaare | Median <= 25 ms, 95-Prozent-Quantil <= 60 ms (Herleitung in Abschnitt 12.4) | Signallaufzeitunterschied redundanter Buspfade | Ausbaupakete K3 und K4, Abschnitt 12 | IT-10 | Nicht nachgewiesen (IT-10 fehlt) |

### 5.2 Nicht-funktionale Anforderung aus dem Phasenplan (Version 1.10)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| NFA-21 | PF1 | MUSS | Der Steuerpfad (Joystick, Servo, Deadman) haelt die Schwellwerte von FA-13 auch unter Volllast der Bedien- und Leitstandsebene (Objekterkennung, MJPEG mit Overlay, Gemini) | Befehlslatenz, Deadman-Rate, Ankunftsrate von `/servo_cmd` am Steuergeraet | Latenz < 300 ms; Deadman >= 5 Hz ohne Luecke > 500 ms; `/servo_cmd` 10 Hz ueber 10 min bei aktiver Objekterkennung | Trennung Infotainment und Fahrzeugbus | Ausbaupaket K3, Gate vor K4, FA-13 | IT-09 | Nicht nachgewiesen (Lastprofil in IT-09 fehlt) |

---

## 6 Schnittstellenanforderungen (SA)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| SA-01 | PF1 | MUSS | Fahrkern-Knoten kommuniziert mit Pi 5 ueber micro-ROS/UART | Baudrate, Geraetepfad | 921600 Baud, /dev/amr_drive | CAN-FD ECU-Bus | config_drive.h, full_stack.launch.py | T-08 (serial_latency_logger) | Erfuellt |
| SA-02 | PF1 | MUSS | Sensor- und Sicherheitsbasis kommuniziert mit Pi 5 ueber micro-ROS/UART | Baudrate, Geraetepfad | 921600 Baud, /dev/amr_sensor | CAN-FD Sensor-Bus | config_sensors.h, full_stack.launch.py | T-08 (serial_latency_logger) | Erfuellt |
| SA-03 | PF1 | SOLL | CAN-Bus als redundanter Kommunikationspfad verfuegbar | Bitrate, Norm | 1 Mbit/s, ISO 11898, SN65HVD230 | Redundanter Bremskreis | config_drive.h (can::bitrate: 1000000) | IT-08 (can_validation_test) | Erfuellt |
| SA-04 | ueberg. | MUSS | ROS-2-Topics fuer Sensorik, Aktorik und Navigation definiert | Topic-Liste, QoS | /odom, /scan, /imu, /cmd_vel, /cliff, /battery, /range/front | Signalliste CAN-DB | full_stack.launch.py, nav2_params.yaml | SV-03 | Erfuellt |
| SA-05 | ueberg. | MUSS | TF-Baum bildet Sensorpositionen korrekt ab | TF-Transformationen | base_link→laser (z=0,235 m, yaw=pi), base_link→ultrasonic_link (x=0,15 m, z=0,05 m) | Sensoreinbaulage | full_stack.launch.py (Audit D-F01/D-F02) | IT-04 (slam_validation) | Erfuellt |
| SA-06 | PF1 | MUSS | I2C-Bus bedient IMU, Batteriemonitor und Servotreiber | Taktrate, Adressen | 400 kHz, MPU6050 0x68, INA260 0x40, PCA9685 0x41 | LIN-Bus | config_sensors.h (master_freq_hz: 400000) | T-05 (sensor_test) | Erfuellt |
| SA-07 | ueberg. | SOLL | Benutzeroberflaeche kommuniziert ueber WebSocket und MJPEG | Ports, Protokoll | WS 9090 (wss://), MJPEG 8082 (https://), Vite 5173 | Infotainment-Bus | dashboard_bridge.py, vite.config.ts | IT-09 (dashboard_latency_test) | Erfuellt |
| SA-08 | PF3 | SOLL | Vision-Pipeline verbindet Hailo-Host mit Docker-Container | Transportprotokoll | Hailo Host → UDP 5005 → Docker → Gemini Cloud | ADAS-Ethernet | host_hailo_runner.py, hailo_udp_receiver_node | SV-02 | Erfuellt |
| SA-09 | PF1 | MUSS | XRCE-DDS-Middleware haelt MTU-Grenzen ein | MTU, Nachrichtengroesse | MTU 512 Bytes, Odom-Nachricht 725 Bytes (fragmentiert) | SOME/IP Middleware | micro-ROS-Konfiguration | T-08 (serial_latency_logger) | Erfuellt |

### 6.1 Schnittstellenanforderungen der Steuergeraetearchitektur (Erweiterung K1)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| SA-10 | PF1 | MUSS | Die CAN-Signalmatrix liegt als versionierte Signaldatenbank vor und ist alleinige Quelle fuer Firmware-Konstanten und Pi-seitige Dekodierung | Abweichungen zwischen Signaldatenbank und abgeleiteten Artefakten | 0 Abweichungen | CAN-Datenbank (DBC) | Ausbaupaket K2 | T-09 | Teilweise umgesetzt (DBC und T-09 vorhanden; Firmware und `can_bridge_node` nutzen eigene Definitionen) |
| SA-11 | PF1 | MUSS | Das Fahrzeug-CAN-Gateway sendet den zuletzt gueltigen Fahrbefehl zyklisch mit 50 Hz, unabhaengig von der Aktualisierungsrate des ROS-2-Eingangstopics; ein neuer Sollwert aktualisiert den gehaltenen Wert, nach Ablauf der Frist aus SIA-21 tritt der Nullbefehl an seine Stelle. Zusaetzlich wird der Betriebsmodus uebertragen. | Sendefrequenz auf dem Bus bei beliebiger Eingangsrate, Nutzdatenlaenge | 50 Hz +/- 10 % auch bei ruhendem oder unregelmaessigem Eingangstopic, 8 Byte | Antriebs-CAN Sollwertuebertragung | Ausbaupaket K4, Abschnitt 13 | T-11, IT-11 | Nicht umgesetzt |
| SA-12 | PF1 | MUSS | Genau ein ROS-2-Knoten kapselt den gesamten CAN-Zugriff des Pi 5 in Sende- und Empfangsrichtung | Anzahl Knoten mit SocketCAN-Zugriff | genau 1 | Zentrales Gateway-Steuergeraet | Ausbaupaket K6 | SV-04 | Teilweise umgesetzt (`can_bridge_node` ist der einzige Laufzeitknoten mit SocketCAN; kein Fahrbefehl, SV-04 fehlt) |
| SA-13 | PF3 | SOLL | Radar-Abstraktionsschnittstelle mit Nachrichtendefinition, Koordinatensystem und abschaltbarem Simulationsmodus; die Abstraktion ist von der Datenquelle unabhaengig | Topic, Transformation, Publikationsrate im Simulationsmodus | `/radar/targets`, `base_link` nach `radar_link`, >= 10 Hz | Sensorabstraktion Restbussimulation | Ausbaupaket K7 | T-12 | Nicht umgesetzt |
| SA-14 | PF2 | MUSS | Die Umfeldmodell-Schnittstelle ist als versionierte ROS-2-Nachricht definiert | Topic, Publikationsrate | `/environment/objects`, >= 5 Hz | Objektliste im Umfeldmodell | Ausbaupakete K7 und K8 | IT-12 | Nicht umgesetzt |
| SA-15 | PF1 | SOLL | Der Gesundheitszustand des CAN-Busses wird nach ROS 2 publiziert | Topic, Publikationsrate, Inhalt | `/can/health`, >= 1 Hz, Busfehlerzustand und Frame-Alter je ID | Bus-Diagnose (OBD) | Ausbaupaket K3 | T-10 | Nicht umgesetzt |
| SA-16 | PF1 | MUSS | Der USB-Pfad ist nach der Umstellung als Service-, Flash- und Debugpfad definiert und nicht mehr Betriebspfad | Rolle des USB-Pfads im Betrieb | keine Betriebsdaten ueber USB im CAN-Betriebsmodus | Diagnoseschnittstelle Werkstatt | Ausbaupaket K6 | SV-04 | Nicht umgesetzt (USB ist der Betriebspfad) |
| SA-17 | PF3 | SOLL | Reale Anbindung des Radarsensors BGT60TR13C ueber SPI3 an den Pi 5; die Abstraktionsschnittstelle aus SA-13 bleibt dabei unveraendert | Publikationsrate aus der Hardware, Entfernungsfehler | >= 10 Hz, Entfernungsfehler < 5 cm im Bereich 0,5 bis 2,0 m | Radar-Nahbereichssensor | Ausbaupaket K10 | T-13 | Nicht umgesetzt (kein Radar verbaut) |
| SA-18 | PF1 | MUSS | Rohdatenstroeme der Umfeldsensorik (Radar, Kamera, LiDAR) werden nicht ueber den Classic-CAN-Bus uebertragen; sie sind direkt am Pi 5 angebunden | Anzahl Rohdaten-Nachrichten auf dem CAN-Bus | 0 | Trennung von Sensor- und Steuergeraetebus | Ausbaupakete K7 und K10, `docs/architecture/zielarchitektur.md` | T-12, T-13 | Teilweise umgesetzt (LiDAR und Kamera direkt am Pi 5; kein Radar verbaut) |

### 6.2 Schnittstellenanforderungen aus dem Phasenplan (Version 1.10)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| SA-19 | PF1 | MUSS | Die Nachricht `VCU_DRIVE_COMMAND` traegt Sollgeschwindigkeit, Solldrehrate, Freigabe, Betriebsmodus, Zaehler und Pruefsumme | Signalliste, Wertebereiche | m/s und rad/s mit Skalierung nach Signalbedarf; Zaehler 4 Bit; CRC-8 ueber Nutzdaten und Data-ID | E2E-Protection (AUTOSAR E2E Profil 1) | Ausbaupakete K2 und K4 | T-09, T-14 | Teilweise umgesetzt (in der Signaldatenbank festgelegt, T-09 bestanden; wird nicht gesendet) |
| SA-20 | PF1 | SOLL | Jede zyklische CAN-Nachricht hat Zykluszeit und Sendeoffset in der Signaldatenbank | Frames je Sender und Zeitfenster | hoechstens 2 Frames direkt hintereinander je Sender und Tick *(Vorschlag)* | Netzwerkauslegung (Sendeplan) | Ausbaupakete K2 und K3 | T-09, IT-08 | Teilweise umgesetzt (Zykluszeit und Sendeoffset in der Signaldatenbank, T-09 bestanden; Frames je Tick nicht nachgewiesen) |
| SA-21 | PF1 | MUSS | Die Nachricht `VCU_SENSOR_COMMAND` traegt Schwenk- und Neigewinkel, Servogeschwindigkeit, Zaehler und Pruefsumme | Signalliste, Wertebereiche | 0 bis 180 Grad in Schritten von 0,1 Grad; Zaehler und Pruefsumme wie SA-19 | Karosserie-Steuergeraete-Kommando | Ausbaupakete K2 und K6 | T-09 | Teilweise umgesetzt (in der Signaldatenbank festgelegt, T-09 bestanden; wird nicht gesendet) |
| SA-22 | PF2 | MUSS | Jede Stufe der Funktionskette ist ein Knoten mit festgelegter Eingangs- und Ausgangsnachricht, Zeitstempel und Quellenkennung | Schnittstellenliste | 1 Eingang und 1 Ausgang je Stufe; Zeitstempel = Sensorzeit | Funktionsarchitektur ADAS (Signalschnittstellen) | Ausbaupaket K7 | T-16 | Nicht umgesetzt |

---

## 7 Sicherheitsanforderungen (SIA)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| SIA-01 | PF1 | MUSS | Cliff-Erkennung stoppt Motoren innerhalb definierter Latenz | Latenz auf dem Pi 5 vom Empfang von `/cliff` bis zum ersten Nullbefehl auf `/cmd_vel`; Bremsweg aus `/odom` ab Empfang von `/cliff` | < 50 ms (Ist: hoechstens 1,9 ms, 3 Laeufe), Bremsweg 1,0 cm bei 0,2 m/s | AEB-Ansprechzeit | Messprotokoll P2 (Test 2.1), cliff_safety_node.py | T-07 (cliff_latency_test) | Erfuellt (Latenz gemessen am 26.12.2026, aufgebockt; der Bremsweg stammt vom 09.03.2026 mit ROS 2 Humble und Firmware 4.0.0, die Wiederholung am Boden setzt OP-13 und die Freigabe der Fahrversuche voraus) |
| SIA-02 | PF1 | MUSS | Ultraschall-Naeherungsstopp mit Hysterese gegen Flattern | Stopp-Schwelle, Freigabe-Schwelle | Stopp < 100 mm, Freigabe > 140 mm | AEB-Schwellen | cliff_safety_node.py (_obstacle_stop_m: 0,10) | T-05 (sensor_test) | Erfuellt |
| SIA-03 | PF1 | MUSS | CAN-Direktpfad leitet Cliff-Signal ohne ROS 2 an Fahrkern | CAN-Latenz | < 20 ms (ohne ROS 2) | Redundanter Bremskreis | config_sensors.h (id_cliff: 0x120), config_drive.h (id_cliff_rx: 0x120) | IT-08 (can_validation_test) | Umgesetzt, Nachweis offen (Motor-PWM 0 nach 48 / 48 / 38 ms ab 0x120, obere Schranke, 25.12.2026; < 20 ms nicht einzeln gemessen) |
| SIA-04 | PF1 | MUSS | Failsafe-Timeout stoppt Motoren bei Verbindungsverlust | Timeout-Dauer | 500 ms → Motorenstopp (v=0, omega=0) | Watchdog-Timeout ECU | config_drive.h (failsafe_timeout_ms: 500) | T-01 (motor_test) | Erfuellt |
| SIA-05 | PF1 | MUSS | Watchdog-Alive-Counter erkennt Kommunikationsausfall | Fehlende Zyklen | 50 Zyklen → Verbindungsverlust | Alive-Counter CAN | config_drive.h (watchdog_miss_limit: 50) | T-01 (motor_test) | Umgesetzt, Nachweis offen (Ausloesung nicht gemessen) |
| SIA-06 | PF2 | MUSS | Costmap-Inflation haelt Sicherheitsabstand um Hindernisse | Inflationsradius | >= 0,25 m | Sicherheitsabstand StVO | nav2_params.yaml (inflation_radius: 0,25) | IT-05 (nav_test) | Erfuellt |
| SIA-07 | PF1 | MUSS | Firmware begrenzt Geschwindigkeit auf Hardware-Ebene | Geschwindigkeitslimit | Hardware-Limit im ESP32-Fahrkern | Geschwindigkeitsbegrenzer | config_drive.h (motor_max: 255, deadzone: 35) | T-01 (motor_test) | Erfuellt |
| SIA-08 | ueberg. | MUSS | Motor-Shutdown bei Unterspannung schuetzt Batterie | Abschaltspannung | < 9,5 V → Motorenstopp | Unterspannungsschutz BMS | config_sensors.h (threshold_motor_shutdown_v: 9,5) | T-05 (sensor_test) | Erfuellt |
| SIA-09 | ueberg. | MUSS | System- und BMS-Shutdown bei kritischer Unterspannung | Abschaltspannungen | < 9,0 V → System-Shutdown, < 7,5 V → BMS-Trennung | Tiefentlade-/Trennschutz | nicht umgesetzt: kein System-Shutdown, kein BMS verbaut (OP-13) | T-05 (sensor_test) | Nicht umgesetzt (OP-13) |
| SIA-10 | ueberg. | MUSS | Hauptsicherung begrenzt maximalen Strom | Sicherungswert | 10 A (Audit P-F05: nicht 15 A) | Kfz-Sicherung | config_sensors.h (fuse_rating_a: 10,0) | — | Erfuellt |

### 7.1 Sicherheitsanforderungen der Steuergeraetearchitektur (Erweiterung K1)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| SIA-11 | PF1 | MUSS | Der Fahrkern arbeitet in genau einem explizit gesetzten Betriebsmodus. In jedem Modus ist genau eine Fahrbefehlsquelle aktiv; bei deren Ausbleiben geht der Fahrkern in den sicheren Stillstand und wechselt die Quelle **nicht** selbsttaetig. Ein Quellenwechsel erfolgt ausschliesslich durch expliziten Moduswechsel. | Anzahl gleichzeitig aktiver Quellen, Zustand nach Timeout, Ausloeser eines Quellenwechsels | genau 1 aktive Quelle; Timeout der aktiven Quelle fuehrt zu v = 0 und omega = 0; kein selbsttaetiger Wechsel | Betriebsartensteuerung Steuergeraet | Ausbaupaket K5, Abschnitt 13 | IT-11 | Nicht umgesetzt |
| SIA-12 | PF1 | MUSS | Der Fahrkern erkennt das Ausbleiben des Kantensignals ueber CAN und sperrt die Vorwaertsfahrt; die Ueberwachung wird erst nach dem ersten empfangenen Kantenframe scharf geschaltet | Abschaltzeit vom Senden des letzten Kantenframes bis Motor-PWM = 0, Verhalten ohne CAN-Verkabelung | <= Timeout nach Abschnitt 13.3 + 50 ms: Kantensignal <= 250 ms; ohne CAN-Bus unveraendertes Verhalten | Signal-Timeout-Ueberwachung | Abschnitt 13.5, Ausbaupaket K5 | IT-11 | Umgesetzt, Nachweis offen (Firmware 4.2.0 sperrt nach 200 ms jede Fahrt; Motor-PWM 0 nach 275 / 278 / 278 ms, obere Schranke bei 100-ms-Raster, 25.12.2026; Verhalten ohne CAN-Bus nicht geprueft) |
| SIA-13 | PF1 | MUSS | Ein Notstopp ueber CAN stoppt beide Steuergeraete ohne Mitwirkung von micro-ROS oder der Anwendungsschicht des Pi 5 | Reaktionszeit | <= 50 ms | Redundanter Notabschaltkreis | Ausbaupaket K5 | IT-11 | Nicht umgesetzt |
| SIA-14 | PF1 | MUSS | Der Batterie-Abschaltframe wird unabhaengig vom micro-ROS-Agenten gesendet | Sendefaehigkeit ohne verbundenen Agenten | Frame erscheint auf dem Bus | Fail-safe ohne Zentralrechner | Ausbaupaket K5 | IT-11 | Erfuellt (Firmware 3.2.0, ohne laufenden Stack geprueft, 25.12.2026) |
| SIA-15 | PF2 | MUSS | Auf dem Fahrbefehls-Topic des Fahrkerns publiziert ausschliesslich die Sicherheitslogik; Verhaltensentscheidung und Trajektorienplanung wirken nur ueber deren Eingaenge | Anzahl Publisher auf dem Fahrbefehls-Topic | genau 1 | Sicherheitsgerichtete Priorisierung | Ausbaupakete K3 und K9 | IT-13, IT-18 | Teilweise umgesetzt (seit Jazzy publiziert Nav2 nur auf `/nav_cmd_vel`, Topic-Graph im dev-Container geprueft; Verhaltensentscheidung und Trajektorienplanung fehlen, IT-13 fehlt) |
| SIA-16 | PF1 | SOLL | Der Modus SERIAL_REFERENCE bleibt ohne erneutes Flashen der Firmware erreichbar | Mittel des Moduswechsels | Startparameter, kein Neubau und kein Flashvorgang | Rueckfallbetrieb Werkstattmodus | Ausbaupaket K6, Abschnitt 13 | SV-04 | Nicht umgesetzt |
| SIA-17 | PF1 | MUSS | Die Raddrehzahlregelung haelt einen ausgebliebenen Fahrzeug-Sollwert nur bis zum Ablauf des Timeouts der aktiven Quelle und schaltet danach den Antrieb ab | Abschaltzeit vom Senden des letzten gueltigen Fahrbefehls bis Motor-PWM = 0 | <= Verarbeitung + Timeout + 50 ms nach Abschnitt 13.5: SERIAL_REFERENCE und CAN_SHADOW <= 700 ms, CAN_PRIMARY <= 350 ms | Sollwert-Timeout Antriebssteuergeraet | config_drive.h (failsafe_timeout_ms), ros_topics.hpp (confirm_timeout_ms), Abschnitt 13.5, Ausbaupakete K4 und K5 | T-01, T-15, IT-11 | Umgesetzt, Nachweis offen (SERIAL_REFERENCE: Motor-PWM 0 nach hoechstens 521 ms in einem Lauf mit 100-ms-Raster, 25.12.2026; offen sind der Nachweis mit Messaufloesung von hoechstens 10 ms und der Fall mit ausbleibender Bestaetigung; T-01 misst bis zum Stillstand, nicht bis Motor-PWM 0; CAN_SHADOW und CAN_PRIMARY folgen in K5) |

### 7.2 Sicherheitsanforderungen aus dem Phasenplan (Version 1.10)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| SIA-18 | PF1 | MUSS | Der Pi 5 erkennt den Ausfall des Lebenszeichens eines Steuergeraets | Fehlende Lebenszeichen bis zur Meldung | <= 3 Zyklen *(Vorschlag)* | Steuergeraete-Ausfallerkennung | Ausbaupaket K3 | IT-10 | Nicht umgesetzt (`can_bridge_node` empfaengt 0x1F0 und 0x2F0, meldet einen Ausfall aber nicht) |
| SIA-19 | PF1 | MUSS | Fehler in Pruefsumme und Zaehler der Kommandonachrichten sowie Wiederholungen werden erkannt; im Modus CAN_SHADOW werden sie nur gezaehlt | Erkennungsrate bei eingespeisten Fehlern | 100 von 100 Fehlern erkannt, keine Fahrreaktion in CAN_SHADOW | E2E-Fehlererkennung | Ausbaupaket K4, SA-19 | T-14 | Nicht umgesetzt (Referenzrechnung in `can_e2e.py` vorhanden, Pruefung in der Firmware fehlt) |
| SIA-20 | PF1 | MUSS | Zaehler und Pruefsumme der Kommandonachrichten entstehen ausschliesslich im Fahrzeug-CAN-Gateway; die Bedien- und Leitstandsebene liefert nur Sollwerte | Herkunft des Zaehlers bei blockierter Dashboard-Bridge | Zaehler laeuft bei 5 s blockierter `dashboard_bridge` lueckenlos weiter | Alive-Counter im Gateway statt im Infotainment | Ausbaupaket K4, SA-11, SA-19, SA-21, SIA-21 | T-14, IT-10 | Nicht umgesetzt (kein CAN-Fahrbefehl) |

### 7.3 Sicherheitsanforderung zum Fahrzeug-CAN-Gateway (Version 1.11)

| ID | PF | Prio | Beschreibung | Messgroesse | Schwellwert | Kfz-Pendant | Referenz | Testfall-ID | Status |
|---|---|---|---|---|---|---|---|---|---|
| SIA-21 | PF1 | MUSS | Das Fahrzeug-CAN-Gateway ueberwacht das Alter des letzten Fahrbefehls aus ROS 2. Nach Ablauf der Frist und vor dem ersten Fahrbefehl sendet es den Nullbefehl (v = 0, omega = 0) mit 50 Hz, bis ein neuer Fahrbefehl eintrifft | Abschaltzeit vom letzten Fahrbefehl auf dem Fahrbefehls-Topic bis Motor-PWM = 0; in K4 vom letzten Fahrbefehl bis zum ersten Nullbefehl auf dem Bus; Sendefrequenz waehrend des Ausfalls | Frist 300 ms *(in K4 zu bestaetigen)*; Abschaltzeit nach Abschnitt 13.5: Eingang des Gateways <= 400 ms; Nullbefehl auf dem Bus nach hoechstens 350 ms; Sendefrequenz 50 Hz +/- 10 % | Ersatzwert bei Signalausfall im Gateway | Abschnitte 13.3 und 13.5, Ausbaupakete K4 und K5, SA-11, SIA-17, SIA-20 | T-15, IT-11 | Nicht umgesetzt (kein CAN-Fahrbefehl) |

---

## 8 Rueckverfolgbarkeitsmatrix

### 8.1 Testfall-Verzeichnis

Das Verzeichnis fuehrt **definierte Testfall-IDs**. Eine ID bedeutet nicht, dass
das zugehoerige Pruefmittel bereits vorliegt:

| Zustand | Anzahl | Bedeutung |
|---|---|---|
| implementiert | 21 | Skript vorhanden und als Entry-Point in `setup.py` eingetragen; T-09 als pytest auf dem Host |
| spezifiziert | 12 | in Ausbaupaket K1 definiert, Pruefmittel nicht vorhanden |
| **Summe definierter IDs** | **33** | |

Die folgende Tabelle ordnet jedem Testfall eine V-Modell-Pruefebene und eine Kfz-Testkategorie zu. Die Entry-Points der implementierten Testfaelle stammen aus setup.py (31 Eintraege: 12 Laufzeitknoten und 19 Pruef- und Messprogramme).

| Testfall-ID | Skript (setup.py Entry-Point) | V-Modell | Kfz-Testkategorie |
|---|---|---|---|
| T-01 | motor_test | R1 (Komponente) | Pruefstandtest |
| T-02 | encoder_test | R1 (Komponente) | Pruefstandtest |
| T-03 | pid_tuning | R1 (Komponente) | Pruefstandtest |
| T-04 | imu_test | R1 (Komponente) | Pruefstandtest |
| T-05 | sensor_test | R1 (Komponente) | Pruefstandtest |
| T-06 | rplidar_test | R1 (Komponente) | Pruefstandtest |
| T-07 | cliff_latency_test | R2 (Integration) | Fahrversuch |
| T-08 | serial_latency_logger | R2 (Integration) | Fahrversuch |
| T-09 | `tests/test_can_dbc_check.py` (pytest, kein Entry-Point) | R1 (Komponente) | Pruefstandtest |
| IT-01 | kinematic_test | R2 (Integration) | Fahrversuch |
| IT-02 | rotation_test | R2 (Integration) | Fahrversuch |
| IT-03 | straight_drive_test | R2 (Integration) | Fahrversuch |
| IT-04 | slam_validation | R2 (Integration) | Fahrversuch |
| IT-05 | nav_test | R2 (Integration) | Fahrversuch |
| IT-06 | nav_square_test | R2 (Integration) | Fahrversuch |
| IT-07 | docking_test | R2 (Integration) | Fahrversuch |
| IT-08 | can_validation_test | R2 (Integration) | Fahrversuch |
| IT-09 | dashboard_latency_test | R2 (Integration) | Fahrversuch |
| SV-01 | nav_square_test + Full Stack | R3 (System) | Typgenehmigung |
| SV-02 | docking_test + host_hailo_runner | R3 (System) | Typgenehmigung |
| SV-03 | Gesamtsystem (alle Phasen) | R3 (System) | Typgenehmigung |

T-07 und T-08 behalten ihre Kennung, stehen seit Version 1.6 aber auf R2: Beide
brauchen mehrere Knoten im Zusammenspiel. T-07 faehrt den Roboter mit gestartetem
Stack auf eine Kante zu. T-08 misst den Weg vom ESP32 zum Pi 5 und geht auch im
Stand; die Kategorie Fahrversuch folgt hier nur aus der Pruefebene.

Die folgenden 12 Testfall-IDs sind in Ausbaupaket K1 **spezifiziert, aber nicht
implementiert**. Die Tabelle nennt den vorgesehenen Entry-Point und das
vorgesehene Ausbaupaket.

| Testfall-ID | Skript (vorgesehener Entry-Point) | V-Modell | Kfz-Testkategorie | Vorgesehen in |
|---|---|---|---|---|
| T-10 | can_bus_load_test | R1 (Komponente) | Pruefstandtest | K3 |
| T-11 | can_cmd_latency_test | R1 (Komponente) | Pruefstandtest | K4 |
| T-12 | radar_sim_test | R1 (Komponente) | Pruefstandtest | K7 |
| T-13 | radar_hardware_test | R1 (Komponente) | Pruefstandtest | K10 |
| IT-10 | can_shadow_test | R2 (Integration) | Fahrversuch | K3, K4 |
| IT-11 | can_mode_test | R2 (Integration) | Fahrversuch | K5 |
| IT-12 | environment_model_test | R2 (Integration) | Fahrversuch | K8 |
| IT-13 | behavior_test | R2 (Integration) | Fahrversuch | K9 |
| IT-14 | trajectory_test | R2 (Integration) | Fahrversuch | K9 |
| IT-15 | prediction_test | R2 (Integration) | Fahrversuch | K9 |
| SV-04 | Gesamtsystem im CAN-Betriebsmodus | R3 (System) | Typgenehmigung | K6 |
| SV-05 | Gesamtsystem mit vollstaendiger Funktionskette | R3 (System) | Typgenehmigung | K9, K10 |

Fuenf weitere Testfall-IDs kommen mit Version 1.10 aus dem Phasenplan hinzu. Auch
sie sind nicht implementiert. IT-16 ist nicht vergeben, IT-17 ist fuer die
Radaranbindung reserviert (Abschnitt 11.4).

| Testfall-ID | Skript (vorgesehener Entry-Point) | V-Modell | Kfz-Testkategorie | Vorgesehen in |
|---|---|---|---|---|
| T-14 | can_e2e_test | R1 (Komponente) | Pruefstandtest | K4 |
| T-15 | can_cmd_timeout_test | R1 (Komponente) | Pruefstandtest | K4 |
| T-16 | chain_latency_test | R1 (Komponente) | Pruefstandtest | K7 |
| IT-18 | cmd_source_test | R2 (Integration) | Fahrversuch | K3 |
| IT-19 | perception_test | R2 (Integration) | Fahrversuch | K8 |

IT-18 prueft SIA-15 schon in K3: genau ein Publisher auf dem Fahrbefehls-Topic, und
die Sicherheitslogik setzt sich in 100 von 100 Faellen gegen Joystick und Nav2 durch.

T-15 prueft zwei Ausfaelle: Das Gateway sendet nicht mehr (SIA-17), und aus ROS 2
kommt kein Fahrbefehl mehr, waehrend das Gateway weiter sendet (SIA-21).

Bereits vorhanden und in K0 rein passiv ausgefuehrt: `baseline_snapshot`
(Referenzaufnahme, kein Abnahmetest) und `can_validation_test` (IT-08).

### 8.2 Kreuztabelle Anforderung → Testfall → Projektfrage

| Anforderung | Testfall-IDs | PF | Kfz-Testkategorie | Messprotokoll |
|---|---|---|---|---|
| FA-01 | IT-04 | PF2 | Fahrversuch | P3 |
| FA-02 | IT-03 | PF2 | Fahrversuch | P1/P2 |
| FA-03 | IT-06 | PF2 | Fahrversuch | P4 |
| FA-04 | IT-05 | PF2 | Fahrversuch | P4 |
| FA-05 | IT-05 | PF2 | Fahrversuch | Kap. 6 (A-F02) |
| FA-06 | IT-03, T-01 | PF1 | Fahrversuch | P1/P2 |
| FA-07 | IT-02 | PF1 | Fahrversuch | P1/P2 |
| FA-08 | IT-09 | ueberg. | Fahrversuch | P5 |
| FA-09 | IT-04 | PF2 | Fahrversuch | — |
| FA-10 | IT-06, IT-07, SV-01 | PF2 | Typgenehmigung | P4 |
| FA-11 | IT-05 | PF2 | Fahrversuch | Kap. 6 (A-F02) |
| FA-12 | SV-03 | ueberg. | Typgenehmigung | P5 |
| FA-13 | IT-09 | ueberg. | Fahrversuch | P5 |
| FA-14 | SV-03 | ueberg. | Typgenehmigung | P5 |
| FA-15 | SV-02 | PF3 | Typgenehmigung | Kap. 6 |
| FA-16 | IT-07 | PF3 | Fahrversuch | P4 |
| FA-17 | SV-03 | PF3 | Typgenehmigung | — |
| NFA-01 | T-01, T-08 | PF1 | Fahrversuch | P1/P2 |
| NFA-02 | T-06 | PF2 | Pruefstandtest | P3 |
| NFA-03 | T-02, T-08 | PF1 | Fahrversuch | Dauerlauf 25.12.2026 |
| NFA-04 | T-04 | PF1 | Pruefstandtest | Dauerlauf 25.12.2026 |
| NFA-05 | IT-05 | PF2 | Fahrversuch | nav2_params.yaml |
| NFA-06 | IT-09 | ueberg. | Fahrversuch | Dashboard-Config |
| NFA-07 | IT-02 | PF2 | Fahrversuch | nav2_params.yaml |
| NFA-08 | — | ueberg. | — | Berechnung |
| NFA-09 | SV-03 | PF1 | Typgenehmigung | Kap. 6 |
| NFA-10 | T-08 | PF1 | Fahrversuch | P1/P2 |
| NFA-11 | IT-04 | PF2 | Fahrversuch | P3 (A-F04) |
| NFA-12 | IT-05 | PF1 | Fahrversuch | Kap. 6 |
| SA-01 | T-08 | PF1 | Fahrversuch | config_drive.h |
| SA-02 | T-08 | PF1 | Fahrversuch | config_sensors.h |
| SA-03 | IT-08 | PF1 | Fahrversuch | config_drive.h |
| SA-04 | SV-03 | ueberg. | Typgenehmigung | full_stack.launch.py |
| SA-05 | IT-04 | ueberg. | Fahrversuch | full_stack.launch.py |
| SA-06 | T-05 | PF1 | Pruefstandtest | config_sensors.h |
| SA-07 | IT-09 | ueberg. | Fahrversuch | dashboard_bridge.py |
| SA-08 | SV-02 | PF3 | Typgenehmigung | host_hailo_runner.py |
| SA-09 | T-08 | PF1 | Fahrversuch | micro-ROS-Config |
| SIA-01 | T-07 | PF1 | Fahrversuch | P2 |
| SIA-02 | T-05 | PF1 | Pruefstandtest | cliff_safety_node.py |
| SIA-03 | IT-08 | PF1 | Fahrversuch | config_sensors.h |
| SIA-04 | T-01 | PF1 | Pruefstandtest | config_drive.h |
| SIA-05 | T-01 | PF1 | Pruefstandtest | config_drive.h |
| SIA-06 | IT-05 | PF2 | Fahrversuch | nav2_params.yaml |
| SIA-07 | T-01 | PF1 | Pruefstandtest | config_drive.h |
| SIA-08 | T-05 | ueberg. | Pruefstandtest | config_sensors.h |
| SIA-09 | T-05 | ueberg. | Pruefstandtest | OP-13 |
| SIA-10 | — | ueberg. | — | config_sensors.h |

Erweiterung K1. Messprotokoll und Ausbaupaket sind die vorgesehene Zuordnung; was
umgesetzt ist, steht in der Spalte Status der Abschnitte 4 bis 7:

| Anforderung | Testfall-IDs | PF | Kfz-Testkategorie | Messprotokoll | Ausbaupaket |
|---|---|---|---|---|---|
| FA-18 | IT-12 | PF2 | Fahrversuch | P-AD1 | K8 |
| FA-19 | IT-12 | PF2 | Fahrversuch | P-AD1 | K8 |
| FA-20 | IT-15 | PF2 | Fahrversuch | P-AD2 | K9 |
| FA-21 | IT-13 | PF2 | Fahrversuch | P-AD2 | K9 |
| FA-22 | IT-14, SV-05 | PF2 | Typgenehmigung | P-AD2 | K9 |
| FA-23 | T-12, T-13 | PF3 | Pruefstandtest | P-AD1, P-AD3 | K7, K10 |
| NFA-13 | T-10 | PF1 | Pruefstandtest | P-CAN2 | K3, K6 |
| NFA-14 | T-11 | PF1 | Pruefstandtest | P-CAN3 | K4 |
| NFA-15 | T-10 | PF1 | Pruefstandtest | P-CAN2 | K3 |
| NFA-16 | IT-10 | PF1 | Fahrversuch | P-CAN2, P-CAN3 | K3, K4 |
| NFA-20 | IT-10 | PF1 | Fahrversuch | P-CAN2, P-CAN3 | K3, K4 |
| NFA-17 | IT-14 | PF2 | Fahrversuch | P-AD2 | K9 |
| NFA-18 | IT-11 | PF1 | Fahrversuch | P-CAN3 | K5 |
| NFA-19 | T-10 | PF1 | Pruefstandtest | P-CAN2 | K3 (Gate vor K4) |
| SA-10 | T-09 | PF1 | Pruefstandtest | P-CAN2 | K2 |
| SA-11 | T-11, IT-11 | PF1 | Fahrversuch | P-CAN3 | K4 |
| SA-12 | SV-04 | PF1 | Typgenehmigung | P-CAN3 | K6 |
| SA-13 | T-12 | PF3 | Pruefstandtest | P-AD1 | K7 |
| SA-17 | T-13 | PF3 | Pruefstandtest | P-AD3 | K10 |
| SA-18 | T-12, T-13 | PF1 | Pruefstandtest | P-AD1, P-AD3 | K7, K10 |
| SA-14 | IT-12 | PF2 | Fahrversuch | P-AD1 | K7, K8 |
| SA-15 | T-10 | PF1 | Pruefstandtest | P-CAN2 | K3 |
| SA-16 | SV-04 | PF1 | Typgenehmigung | P-CAN3 | K6 |
| SIA-11 | IT-11 | PF1 | Fahrversuch | P-CAN3 | K5 |
| SIA-12 | IT-11 | PF1 | Fahrversuch | P-CAN3 | K5 |
| SIA-13 | IT-11 | PF1 | Fahrversuch | P-CAN3 | K5 |
| SIA-14 | IT-11 | PF1 | Fahrversuch | P-CAN3 | K5 |
| SIA-15 | IT-13, IT-18 | PF2 | Fahrversuch | P-AD2 | K3, K9 |
| SIA-16 | SV-04 | PF1 | Typgenehmigung | P-CAN3 | K6 |
| SIA-17 | T-01, T-15, IT-11 | PF1 | Pruefstandtest | P1/P2, P-CAN3 | Bestand, K4, K5 |

Aus dem Phasenplan (Version 1.10):

| Anforderung | Testfall-IDs | PF | Kfz-Testkategorie | Messprotokoll | Ausbaupaket |
|---|---|---|---|---|---|
| FA-29 | IT-09 | PF3 | Fahrversuch | P5 (Wiederholung) | K6 |
| FA-30 | IT-02, IT-03, IT-06 | PF1 | Fahrversuch | P1/P2, P4 (Wiederholung) | K5 |
| FA-31 | T-16 | PF2 | Pruefstandtest | — | K7 |
| FA-32 | IT-19 | PF2 | Fahrversuch | — | K8 |
| NFA-21 | IT-09 | PF1 | Fahrversuch | — | K3 (Gate vor K4) |
| SA-19 | T-09, T-14 | PF1 | Pruefstandtest | — | K2, K4 |
| SA-20 | T-09, IT-08 | PF1 | Fahrversuch | P-CAN2 | K2, K3 |
| SA-21 | T-09 | PF1 | Pruefstandtest | — | K2, K6 |
| SA-22 | T-16 | PF2 | Pruefstandtest | — | K7 |
| SIA-18 | IT-10 | PF1 | Fahrversuch | P-CAN2 | K3 |
| SIA-19 | T-14 | PF1 | Pruefstandtest | — | K4 |
| SIA-20 | T-14, IT-10 | PF1 | Fahrversuch | — | K4 |

Mit Version 1.11 hinzugekommen (Abschnitt 11.5):

| Anforderung | Testfall-IDs | PF | Kfz-Testkategorie | Messprotokoll | Ausbaupaket |
|---|---|---|---|---|---|
| SIA-21 | T-15, IT-11 | PF1 | Fahrversuch | P-CAN3 | K4, K5 |

Neue Messprotokolle: P-CAN2 (K2 und K3), P-CAN3 (K4 bis K6), P-AD1 (K7 und
K8), P-AD2 (K9), P-AD3 (K10).

### 8.3 Abdeckung nach Projektfrage

| Projektfrage | Anforderungen | Anzahl | Schwerpunkt |
|---|---|---|---|
| PF1 (Echtzeitarchitektur) | FA-06, FA-07, FA-30, NFA-01, NFA-03, NFA-04, NFA-09, NFA-10, NFA-12 bis NFA-16, NFA-18 bis NFA-21, SA-01 bis SA-03, SA-06, SA-09 bis SA-12, SA-15, SA-16, SA-18 bis SA-21, SIA-01 bis SIA-05, SIA-07, SIA-11 bis SIA-14, SIA-16 bis SIA-21 | 47 | Regelfrequenz, Kommunikation, Steuergeraetearchitektur, Sicherheit |
| PF2 (Navigationsgenauigkeit) | FA-01 bis FA-05, FA-09 bis FA-11, FA-18 bis FA-22, FA-31, FA-32, NFA-02, NFA-05, NFA-07, NFA-11, NFA-17, SA-14, SA-22, SIA-06, SIA-15 | 24 | SLAM, Navigation, Pfadverfolgung, Funktionskette |
| PF3 (Navigation und Bedien- und Leitstandsebene) | FA-15 bis FA-17, FA-23, FA-29, SA-08, SA-13, SA-17 | 8 | Vision, Docking, Sprachschnittstelle, Radar |
| Uebergreifend | FA-08, FA-12 bis FA-14, NFA-06, NFA-08, SA-04, SA-05, SA-07, SIA-08 bis SIA-10 | 12 | Bedienung, Batterie, Infrastruktur |

Gesamtzahl: 91 Anforderungen (27 FA, 21 NFA, 22 SA, 21 SIA). Von der
Erweiterung K1 stammen 30 (FA-18 bis FA-23, NFA-13 bis NFA-20, SA-10 bis SA-18,
SIA-11 bis SIA-17), aus dem Phasenplan 12 (FA-29 bis FA-32, NFA-21, SA-19 bis
SA-22, SIA-18 bis SIA-20). SIA-21 kam mit Version 1.11 hinzu.

Verteilung nach Status, Stand 26.12.2026:

| Status | alle Anforderungen | davon Erweiterung K1 | davon Phasenplan |
|---|---|---|---|
| Erfuellt | 39 | 1 | 0 |
| Teilweise erfuellt | 4 | 0 | 0 |
| Umgesetzt, Nachweis offen | 6 | 2 | 1 |
| Teilweise umgesetzt | 7 | 4 | 3 |
| Nicht nachgewiesen | 5 | 3 | 1 |
| Nicht erfuellt | 1 | 1 | 0 |
| Nicht umgesetzt | 29 | 19 | 7 |
| **Summe** | **91** | **30** | **12** |

---

## 9 Offene Punkte

### OP-01: Navigationsmesswerte ohne separates Messprotokoll (Audit A-F02)

Die Messwerte Positionsabweichung 6,4 cm und Winkelabweichung 4,2 Grad aus Kapitel 6 stammen aus einer Gesamtfahrt, nicht aus einem eigenstaendigen Messprotokoll. Ebenso fehlen separate Protokolle fuer Passierabstand (12 cm) und Recovery-Erfolgsquote (80 %). **Kfz-Analogie:** Eine Bremswegmessung fehlt im TUeV-Bericht — die Typgenehmigung erfordert einen eigenstaendigen Nachweis pro Pruefkriterium. **Massnahme:** Separates Messprotokoll (messprotokoll_phase3_nav.md) mit 10+ Einzelmessungen erstellen.

### OP-02: ATE-Kenngroesse mehrdeutig (Audit A-F04)

Kapitel 6 nennt ATE 0,16 m als mittleren Fehler (Mean Absolute Error) der ersten Fahrt und ATE 0,03 m als RMSE der zweiten Fahrt. Beide Groessen sind mathematisch verschieden und duerfen nicht verglichen werden. **Kfz-Analogie:** Kraftstoffverbrauchsangabe nach NEFZ vs. WLTP — der angewandte Pruefzyklus bestimmt den Referenzwert. **Massnahme:** Einheitlich RMSE als Leitgroesse fuer NFA-11 festlegen und beide Fahrten mit derselben Metrik auswerten.

### OP-03: Costmap-Aufloesung als Tradeoff (Architekturentscheidung)

Die SLAM- und Costmap-Aufloesung betraegt 0,05 m (config: mapper_params, nav2_params). Feinere Aufloesung erhoeht den RAM-Bedarf auf dem Pi 5, groebere Aufloesung verringert die Navigationsgenauigkeit. **Kfz-Analogie:** Die Rasterweite einer HD-Karte bestimmt den Speicherbedarf des Navigationsgeraets — hohe Aufloesung verbraucht mehr Onboard-Speicher. **Massnahme:** RAM-Verbrauch bei 0,05 m und 0,03 m Aufloesung messen und dokumentieren.

### OP-04: Fehlende Einzelprotokolle fuer Systemkenngroessen

Folgende Ist-Werte stammen aus Kapitel 6, besitzen jedoch kein eigenes Messprotokoll: CPU-Last (< 80 %), RPP-Controller-Rate (> 2000 Hz), Hailo-Inferenzzeit (34 ms), Docker-Anteil (~35 %). **Kfz-Analogie:** Die Einzelabnahme (Motorleistung, Bremskraft, Abgaswerte) fehlt im Pruefbericht — nur die Gesamtfahrt wurde dokumentiert. **Massnahme:** Kenngroessen in vorhandene Messprotokolle als Anhang aufnehmen oder separates Systemprotokoll erstellen.

### OP-05: Phase-5-Ergebnisse nicht in Kapitel 6 dokumentiert

Die fuenf Phase-5-Testfaelle (cmd_vel-Latenz, Telemetrie-Vollstaendigkeit, Deadman-Timer, Audio-Feedback, Notaus) wurden erfolgreich durchgefuehrt (Messprotokoll P5: 5/5 PASS), erscheinen jedoch nicht im Ergebniskapitel der Projektarbeit. **Kfz-Analogie:** Die HMI-Abnahme (Kombiinstrument, Warnleuchten, Sprachsteuerung) wurde durchgefuehrt, aber nicht im Pruefbericht erwaehnt. **Massnahme:** Phase-5-Ergebnisse in Kapitel 6 aufnehmen.

### OP-06: Sprachschnittstelle konsolidiert (1 Knoten statt geplante 5)

Die urspruenglich geplanten fuenf Einzelknoten (ReSpeaker DoA, VAD, STT, Intent-Parser, Missionslogik) wurden in einem konsolidierten voice_command_node zusammengefuehrt. Die funktionale Anforderung F07 (KANN, FA-17) ist umgesetzt, der Nachweis ist offen (kein Testprotokoll). Die Definition-of-Done der Roadmap muss angepasst werden. **Kfz-Analogie:** Konsolidierung von fuenf Steuergeraeten (Lenkung, ESP, ABS, ASR, Bremse) zu einem Zentralrechner — die Funktion bleibt identisch, die Komponentenstruktur aendert sich. **Massnahme:** Roadmap-DoD fuer Meilenstein M-08 aktualisieren.

### OP-07: Batterie-Laufzeit unbelegt (NFA-08)

Der Schwellwert >= 30 min unter Last basiert auf einer Berechnung (Samsung INR18650-35E, 3,35 Ah, 3S1P), nicht auf einer Messung unter realistischer Last (SLAM + Navigation + Dashboard + Vision). **Kfz-Analogie:** Die Reichweitenangabe erfolgt ohne WLTP-Messzyklus — nur die theoretische Berechnung aus Kapazitaet und Durchschnittsverbrauch liegt vor. **Massnahme:** Laufzeitmessung unter definierter Last (Full-Stack-Betrieb) durchfuehren und dokumentieren.

### OP-08: Dual-Path-Priorisierung dokumentiert, aber nicht implementiert

`planung/messprotokoll_can.md` und `README.md` beschreiben eine Priorisierung
micro-ROS vor CAN vor Firmware-Stopp. Diese Arbitrierung existiert im
Ausgangszustand nicht: Es gibt keine CAN-Nachricht fuer den Fahrbefehl, keinen
Empfangspfad im Fahrkern und keine Pfadumschaltung. **Kfz-Analogie:** Ein
Pruefbericht beschreibt einen redundanten Bremskreis, der im Fahrzeug nicht
verbaut ist. **Stand 25.12.2026:** weiterhin nicht umgesetzt; `README.md`
beschreibt die Priorisierung nicht mehr. **Massnahme:** SIA-11, vorgesehen in K5.

### OP-09: Radar bis zur Beschaffung nur simuliert nachweisbar

SA-13 und FA-23 lassen sich bis zur Beschaffung des BGT60TR13C ausschliesslich
im Simulationsmodus nachweisen. **Kfz-Analogie:** Ein Sensorsteuergeraet wird
am Restbussimulator geprueft, bevor die Sensorhardware vorliegt.
**Massnahme:** Status bleibt bis K10 offen; T-12 weist den Simulationsmodus
nach, T-13 die Hardware.

### OP-10: CAN-Datenintegritaet offen (Blocker vor K4)

Die Baseline-Aufnahme K0 hat zwei Abweichungen ergeben: BA-01 (Frameverlust
4,58 % auf der Odometrie-Positionsnachricht, uebrige Nachrichten verlustfrei)
und BA-02 (Zaehler fuer Empfangsfehler steigt um 10,0 pro Sekunde, waehrend
saemtliche CAN-Protokollzaehler auf null bleiben). Die Ursachen sind nicht
ermittelt; genannte Erklaerungsansaetze sind ausdruecklich ungeprueft.
**Kfz-Analogie:** Sporadische Uebertragungsfehler auf dem Antriebs-CAN werden
vor der Freigabe des Steuergeraets geklaert, nicht danach. **Massnahme:**
Untersuchung in K3, Nachweis ueber NFA-19 und T-10. Das Freigabe-Gate vor K4
ist in `planung/baseline_k0_referenzwerte.md` Abschnitt 11.2 festgelegt.
**Stand 03.09.2026** (`validation/P-CAN2/P-CAN2-A.md`): Ursache ist ein
Empfangsueberlauf des MCP2515 am Pi 5, ohne Fehler auf dem Bus. Der Verlust auf
0x200 betrug 21,5 % und 27,4 %; NFA-19 ist damit nicht erfuellt. Der MCP2515 ist
weiterhin eingebaut.

### OP-11: Kantensignal waehrend der Baseline-Aufnahme dauerhaft aktiv

Waehrend beider K0-Messlaeufe meldete das Kantensignal durchgehend eine
erkannte Kante (BA-04). Die Sicherheitslogik sendete daraufhin ueber ihren
Sicherheitstimer dauerhaft Nullvektoren; es wurde kein Fahrbefehl erzeugt und
keine Bewegung ausgeloest. Die Ursache ist nicht ermittelt; Aufstellung,
Untergrund, Montage, Sensorik und Auswerteschwelle kommen infrage. Eine
Sensorursache wird ausdruecklich nicht angenommen. **Kfz-Analogie:** Eine
dauerhaft anliegende Warnmeldung wird vor der naechsten Messfahrt geklaert,
nicht wegkonfiguriert. **Massnahme:** Vor der naechsten Vergleichsmessung den
physischen Aufbau protokollieren und den Kantensensor bei definiertem
Untergrund gegen den Bestandswert aus Phase 2 pruefen (dort 0 Fehlalarme in 60
Messwerten).

### OP-12: Schwellwertdivergenz zwischen DoD-Checkliste und Anforderungsliste

`planung/DoD-checkliste-phasen.md` fordert fuer Phase 4 einen Zielradius von
10 cm und einen Gierfehler unter 0,15 rad, waehrend FA-03 hoechstens 0,03 m
und 0,05 rad fordert. Fuer Phase 5 fordert die DoD-Checkliste eine Latenz
unter 100 ms, FA-13 unter 300 ms. **Kfz-Analogie:** Pruefvorschrift und
Lastenheft nennen unterschiedliche Grenzwerte fuer dieselbe Groesse.
**Massnahme:** Bestandsbefund, nicht Teil des Ausbaus. Vor einer
Wiederholungsmessung der Phasen 4 und 5 ist der jeweils bindende Wert
festzulegen.

### OP-13: System-Shutdown und Lasttrennung bei Unterspannung fehlen

SIA-09 fordert unter 9,0 V einen geordneten System-Shutdown und unter 7,5 V
die Trennung der Last; beides ist nicht umgesetzt. Die Firmware des
Sensor-Knotens schaltet bei 9,5 V nur Motoren und Servos ab (SIA-08) und gibt
sie ab 9,8 V wieder frei; einen System-Shutdown loest weder die Firmware noch
ein Knoten auf dem Pi 5 aus. Die Konstanten `threshold_warning_v` (10,0 V) und
`threshold_system_shutdown_v` (9,0 V) waren in `config_sensors.h` definiert,
wurden aber nirgends ausgewertet; sie sind seit dem 20.12.2026 entfernt. Ein
BMS ist nicht verbaut, unterhalb der Motorabschaltung trennt nichts den Akku.
Der 5-V-Wandler des Pi 5 schaltet unter 8 V ab (UVLO), der Pi 5 verliert dann
ohne Herunterfahren die Versorgung; Motortreiber und Servowandler bleiben am
Akku und entladen die Zellen weiter, auch unter die Entladeschlussspannung von
2,65 V je Zelle (7,95 V). Die Firmware misst nur die Packspannung, eine
einzelne schwache Zelle bleibt unerkannt. Samsung schreibt fuer Packs aus den
ungeschuetzten Zellen eine Schutzschaltung vor
(`hardware/docs/samsung-inr18650-35e-3s-dokumentation.md`, Abschnitt 5).
**Kfz-Analogie:** Beim Startvorgang schaltet das Bordnetz weniger wichtige
Verbraucher am X-Kontakt ab, damit dem Anlasser die volle Energie zur
Verfuegung steht; wird die Energie knapp, gilt eine festgelegte
Abschaltreihenfolge. **Massnahme:** Bis zur Umsetzung nach der
Motorabschaltung den Pi 5 von Hand herunterfahren und den Hauptschalter
ausschalten, ebenso nach jedem Betrieb (Benutzerhandbuch). Fuer die Umsetzung
festlegen, ob die Firmware oder ein Knoten auf dem Pi 5 `/battery` auswertet
und den Shutdown ausloest und welche Schaltung (BMS oder
Unterspannungs-Lasttrennung) die Last vor der Tiefentladung trennt.
**Festlegung 2026-12-26:** Ein BMS wird vorerst nicht eingebaut. Zwei
3S-Schutzplatinen (25 A) sind vorhanden, aber nicht verbaut
(`planung/kosten.md`). OP-13 gilt nur fuer den Betrieb am Akku. Am
Labornetzteil mit abgeklemmtem Akku kann nichts tiefentladen; wo Versuche
OP-13 voraussetzen, entfaellt diese Bedingung dort. Die Freigabe der
Fahrversuche bleibt in jedem Fall noetig. Am Akku trennt nur der
Hauptschalter von Hand, SIA-09 bleibt deshalb "Nicht umgesetzt".

---

## 10 Abgrenzung von Anforderung, Baseline und Messergebnis

### 10.1 Grundsatz

Fuer jede quantitative Groesse werden vier Angaben strikt getrennt gefuehrt:

| Spalte | Bedeutung | Wer legt sie fest |
|---|---|---|
| **Anforderung** | Verbindliche Mindestanforderung. Aendert sich nur durch eine dokumentierte Anforderungsaenderung nach Abschnitt 11. | Anforderungsliste L1 |
| **K0-Baseline** | Gemessener Istwert des Ausgangszustands vor dem Ausbau. Beschreibt, nicht fordert. | `planung/baseline_k0_referenzwerte.md` |
| **Spaeteres Messergebnis** | Istwert einer spaeteren Messung, je Ausbaupaket im zugehoerigen Messprotokoll. | Messprotokolle |
| **Regressionstoleranz** | Zulaessige Verschlechterung gegenueber der K0-Baseline, unabhaengig von der Anforderung. | Anforderungsliste L1 |

**Eine Baseline-Messung ersetzt keine Anforderung.** Liegt ein Istwert unter
einer Anforderung, ist das ein Befund, keine Anforderungsaenderung. Liegt ein
Istwert deutlich ueber einer Anforderung, senkt das die Anforderung nicht, und
der hohe Istwert wird nicht stillschweigend zum neuen Sollwert.

Eine Anforderung darf nur aus fachlichen Gruenden geaendert werden, niemals
allein deshalb, weil eine Messung einen abweichenden Wert ergeben hat. Jede
Aenderung ist in Abschnitt 11 mit Begruendung nachzuweisen.

### 10.2 Matrix der laufend gemessenen Groessen

| Groesse | Anforderung | K0-Baseline (02.09.2026) | Spaeteres Messergebnis | Regressionstoleranz |
|---|---|---|---|---|
| Odometrie-Rate `/odom` | NFA-03: >= 10 Hz | 19,85 Hz | je Paket im Messprotokoll | >= 15 Hz und nicht mehr als 25 % unter der Baseline |
| IMU-Rate `/imu` | NFA-04: >= 20 Hz | 38,07 Hz | je Paket im Messprotokoll | >= 20 Hz und nicht mehr als 25 % unter der Baseline |
| LiDAR-Scanrate `/scan` | NFA-02: >= 5 Hz | 7,51 Hz | je Paket im Messprotokoll | >= 5 Hz |
| Kantensignal-Rate `/cliff` | keine eigene Anforderung; Firmware-Sollwert 20 Hz (`config_sensors.h`) | 15,86 Hz, aufgenommen unter dem ungeklaerten Zustand BA-04 | je Paket im Messprotokoll | **kein Abnahmekriterium ableitbar, solange OP-11 offen ist** |
| Ultraschall-Rate `/range/front` | DoD Phase 2: >= 7,0 Hz | 9,06 Hz | je Paket im Messprotokoll | >= 7,0 Hz |
| Batterie-Rate `/battery` | keine eigene Anforderung; Firmware-Sollwert 2 Hz | 2,00 Hz | je Paket im Messprotokoll | >= 1,5 Hz |
| Fahrbefehls-Rate auf dem Fahrkern-Topic | keine eigene Anforderung | 20,0 Hz, ausschliesslich Nullvektoren infolge BA-04 | je Paket im Messprotokoll | **kein Regressionsmassstab, solange OP-11 offen ist** |
| CAN-Buslast | NFA-13: <= 30 % | 193,1 Frames/s (rechnerisch rund 2,5 %) | T-10 je Paket | <= 30 % |
| CAN-Frameverlust je ID | NFA-19: <= 1 % je ID | 0,00 % auf zehn IDs, 4,58 % auf der Odometrie-Positionsnachricht | T-10 je Paket | <= 1 % je ID; die Baseline verletzt die Anforderung bereits (BA-01, OP-10) |
| CAN-Fehlerzustand | keine eigene Anforderung; Betriebszustand ERROR-ACTIVE | ERROR-ACTIVE, alle Protokollzaehler 0 | T-10 je Paket | ERROR-ACTIVE, Protokollzaehler bleiben 0 |
| Cliff-Latenz auf dem Pi 5 (`/cliff` bis Nullbefehl) | SIA-01: < 50 ms | 2,0 ms (Phase 2, nicht in K0 wiederholt; am 26.12.2026 mit geaendertem Messprogramm hoechstens 1,9 ms) | je Paket im Messprotokoll | < 50 ms und nicht mehr als Faktor 2 ueber dem Phase-2-Wert |
| Publisher auf dem Fahrkern-Topic | SIA-15: genau 1 | 2 (BA-03) | IT-18 in K3, IT-13 in K9 | Anforderung im Ausgangszustand nicht erfuellt; Nachweis in K3 und K9 |

### 10.3 Anmerkungen zu einzelnen Zeilen

**IMU-Rate.** Die Baseline liegt mit 38,07 Hz deutlich ueber der Anforderung
NFA-04 von 20 Hz und ueber dem in Phase 2 gemessenen Bereich von 30,4 bis
35,2 Hz. Der hoehere Wert wird als Referenz gefuehrt und **nicht** zur
Anforderung erhoben. Massgeblich fuer die Abnahme bleibt NFA-04.

**Kantensignal-Rate.** Der Wert von 15,86 Hz wurde unter dem ungeklaerten
Zustand BA-04 aufgenommen. Aus ihm wird kein Abnahmekriterium abgeleitet.
Sobald OP-11 geklaert ist, ist die Messung unter definiertem Untergrund zu
wiederholen.

**Verworfene Schaetzwerte.** Im Planungsentwurf zu Ausbaupaket K6 waren
Zielwerte von 45 Hz fuer die IMU-Rate und 18 Hz fuer die Kantensignal-Rate
genannt. Diese Werte waren Schaetzungen ohne Anforderungsstatus, lagen ueber
den spaeter gemessenen Istwerten und werden hiermit verworfen. Fuer die
Abnahme von K6 gelten NFA-02, NFA-03 und NFA-04 sowie die Regressionstoleranzen
dieser Matrix.

---

## 11 Aenderungsverfolgung der Anforderungen

### 11.1 Verfahren

Eine bestehende Anforderung wird nur geaendert, wenn ein fachlicher Grund
vorliegt: eine geaenderte Systemgrenze, eine geaenderte Nutzungsanforderung,
eine widerlegte Annahme oder ein Sicherheitsbefund. Eine abweichende Messung
ist fuer sich genommen **kein** Aenderungsgrund.

Jede Aenderung wird in der Tabelle in Abschnitt 11.2 mit alter Fassung, neuer
Fassung, Begruendung, Datum und ausloesendem Ausbaupaket eingetragen. Die
Versionsnummer im Kopfbereich wird erhoeht.

### 11.2 Aenderungen

| Nr. | Anforderung | Alte Fassung | Neue Fassung | Begruendung | Datum | Paket |
|---|---|---|---|---|---|---|
| — | — | — | — | In der Erweiterung K1 wurde keine bestehende Anforderung geaendert. Es wurden ausschliesslich neue Anforderungen aufgenommen. | 2026-09-02 | K1 |
| — | — | — | — | Version 1.2: keine Anforderung und kein Schwellwert geaendert. Aktualisiert sind Status, Istwerte, Firmware-Versionen und Anhang. FA-17, SIA-03, SIA-05 und SIA-17 standen als erfuellt, ohne dass der Schwellwert nachgewiesen ist; sie fuehren jetzt "Umgesetzt, Nachweis offen". | 2026-12-25 | — |
| — | — | — | — | Version 1.3: keine Anforderung, kein Schwellwert und kein Status geaendert. Redaktionell angeglichen sind OP-06 (F07 umgesetzt, Nachweis offen, wie FA-17) und die Protokollspalte in Abschnitt 8.2 fuer NFA-03 und NFA-04 (Dauerlauf 25.12.2026, wie in Abschnitt 5). | 2026-12-25 | — |
| 1 | SIA-17 | Beschreibung endet mit "nur bis zum Ablauf des Failsafe-Timeouts und geht danach in den Stillstand"; Messgroesse "Haltezeit ohne neuen Sollwert"; Schwellwert "<= 500 ms bis v = 0 und omega = 0"; Referenz ohne ros_topics.hpp und Abschnitt 13.5 | Beschreibung endet mit "nur bis zum Ablauf des Timeouts der aktiven Quelle und schaltet danach den Antrieb ab"; Messgroesse "Abschaltzeit vom Senden des letzten gueltigen Fahrbefehls bis Motor-PWM = 0"; Schwellwert "<= Verarbeitung + Timeout + 50 ms nach Abschnitt 13.5" (700 / 700 / 350 ms); Referenz um ros_topics.hpp (confirm_timeout_ms) und Abschnitt 13.5 ergaenzt | Widerlegte Annahmen: Der Schwellwert war gleich dem Timeout, der Fahrkern stellt den Ausfall aber erst nach Ablauf des Timeouts fest. Er uebernimmt einen Befehl ueber micro-ROS bis zu 150 ms nach dem Senden. Der Beginn der Zeit war nicht festgelegt. Die Anforderung reicht jetzt bis zur Abschaltung und gilt fuer jeden Modus; den Stillstand fordert NFA-18. Herleitung in Abschnitt 13.5 | 2026-12-25 | — |
| 2 | NFA-18 | Beschreibung "Zeit vom Ausbleiben der aktiven Fahrbefehlsquelle bis zum sicheren Stillstand"; Messgroesse "Zeit bis v = 0 und omega = 0"; Schwellwert "<= 300 ms"; Kfz-Pendant "Sollwert-Timeout Antriebssteuergeraet"; Referenz ohne Abschnitt 13.5 | Beschreibung "Zeit vom Senden des letzten gueltigen Fahrbefehls der aktiven Quelle bis zum sicheren Stillstand"; Messgroesse "Stillstandszeit bis v = 0 und omega = 0 aus Geradeausfahrt mit 0,2 m/s"; Schwellwert "<= Abschaltzeit nach Abschnitt 13.5 + 200 ms" (900 / 900 / 550 ms); Kfz-Pendant "Anhalteweg aus Reaktionsweg und Bremsweg"; Referenz um Abschnitt 13.5 ergaenzt | Widerlegte Annahme: Der Schwellwert von 300 ms war gleich dem Timeout im Modus CAN_PRIMARY; fuer Abschaltung und Auslauf blieb keine Zeit. Beginn der Zeit und Pruefgeschwindigkeit waren nicht festgelegt. Der Timeout (D-05, 300 ms) bleibt unveraendert. Herleitung in Abschnitt 13.5 | 2026-12-25 | — |
| 3 | SIA-12 | Messgroesse beginnt mit "Erkennungszeit"; Schwellwert "Erkennung <= 200 ms"; Referenz ohne Abschnitt 13.5 | Messgroesse beginnt mit "Abschaltzeit vom Senden des letzten Kantenframes bis Motor-PWM = 0"; Schwellwert "<= Timeout nach Abschnitt 13.3 + 50 ms" (250 ms); Referenz um Abschnitt 13.5 ergaenzt | Gleiches Muster wie Nr. 1: Der Schwellwert war gleich dem Timeout von 200 ms, der Beginn der Zeit war nicht festgelegt. Herleitung in Abschnitt 13.5 | 2026-12-25 | — |
| — | — | — | — | Version 1.4: drei Anforderungen geaendert (Nr. 1 bis 3), Abschnitt 13.5 neu. Kein Timeout und kein Status geaendert; die Statushinweise von NFA-18, SIA-12 und SIA-17 nennen jetzt das Messraster und was noch zu messen ist. | 2026-12-25 | — |
| — | — | — | — | Version 1.5: keine Anforderung, kein Schwellwert und kein Status geaendert. Das Einsatzszenario setzte die ODD mit einem "Level-4-Fahrzeug" gleich; die Level gelten aber nur fuer einzelne Fahrfunktionen. Der Text ordnet jetzt die Fahrt mit Nav2, den Stopp an Kante und Hindernis und die Fernsteuerung einzeln ein (VZ-13 in `docs/plan/verzahnung-leitbuch-winner.md`). | 2026-12-25 | — |
| 4 | FA-13 | Messgroesse "Befehlslatenz, Deadman-Timeout"; Schwellwert mit "(Ist: 5,9 ms / 251,6 ms)"; Referenz ohne dashboard_bridge.py; Status "Erfuellt" | Messgroesse nennt fuer den Deadman die Zeit vom letzten Lebenszeichen der Benutzeroberflaeche bis zum ersten Nullbefehl auf `/cmd_vel`; Istwert nur noch fuer die Latenz; Referenz um dashboard_bridge.py ergaenzt; Status "Umgesetzt, Nachweis offen". Die Schwellwerte 300 ms und 500 ms bleiben | Widerlegte Annahme: Timeout und Pruefraster lagen beide bei 300 ms, der Stopp konnte damit rechnerisch erst nach 600 ms folgen. Der Istwert zaehlte erst bis zu 100 ms nach dem letzten Senden und stammt aus einer Einzelmessung. Der Beginn der Zeit war nicht festgelegt. Ueberwacht wird die Verbindung: Die Benutzeroberflaeche sendet den Heartbeat selbsttaetig, solange sie verbunden ist (VZ-15) | 2026-12-25 | — |
| 5 | SIA-01 | Messgroesse "End-to-End-Latenz, Bremsweg" | Messgroesse "Latenz auf dem Pi 5 vom Empfang von `/cliff` bis zum ersten Nullbefehl auf `/cmd_vel`; Bremsweg aus `/odom` ab Empfang von `/cliff`" | Beginn und Ende der Zeit waren nicht festgelegt. T-07 misst nur auf dem Pi 5; die Wege vom Sensor zum Pi 5 und vom Pi 5 zum Motor sind nicht enthalten. Schwellwert, Istwert und Status bleiben (VZ-16) | 2026-12-25 | — |
| — | — | — | — | Version 1.6: zwei Anforderungen geaendert (Nr. 4 und 5), kein Schwellwert geaendert. FA-13 fuehrt jetzt "Umgesetzt, Nachweis offen". T-07 und T-08 stehen auf R2 statt R1; die Testkategorie der sieben Anforderungen mit diesen Testfaellen ist in Abschnitt 8.2 angeglichen. | 2026-12-25 | — |
| 6 | SIA-01 | Schwellwert mit "(Ist: 2,0 ms)"; Status "Erfuellt" | Schwellwert ohne Istwert; Status "Umgesetzt, Nachweis offen". Der Schwellwert 50 ms bleibt | Widerlegte Annahme: Der Istwert galt als Latenz des Sicherheitsknotens. Das Messprogramm sendete bei der Kante aber selbst einen Nullbefehl; ein Host-Test zeigt, dass es auch bei ausgefallenem Kantenstopp "bestanden" meldete. Das Programm ist geaendert, T-07 ist zu wiederholen (VZ-17) | 2026-12-26 | — |
| — | — | — | — | Version 1.7: eine Anforderung geaendert (Nr. 6), kein Schwellwert geaendert. SIA-01 fuehrt jetzt "Umgesetzt, Nachweis offen". | 2026-12-26 | — |
| 7 | FA-13 | Schwellwert mit "(Ist: 5,9 ms)" nur fuer die Latenz; Status "Umgesetzt, Nachweis offen" | Istwerte fuer Latenz und Deadman; Status "Erfuellt". Die Schwellwerte 300 ms und 500 ms bleiben | Nachweis mit IT-09 am 26.12.2026: Der Deadman stoppt in zehn Laeufen nach hoechstens 348,2 ms. Der Client lief auf dem Pi 5, die Uebertragung ueber WLAN kommt im Betrieb hinzu. Ein Fahrbefehl brauchte 251,6 ms, der Wert liegt unter dem Schwellwert; die Ursache ist offen (VZ-15) | 2026-12-26 | — |
| — | — | — | — | Version 1.8: eine Anforderung geaendert (Nr. 7), kein Schwellwert geaendert. FA-13 fuehrt jetzt "Erfuellt". | 2026-12-26 | — |
| 8 | SIA-01 | Schwellwert ohne Istwert; Status "Umgesetzt, Nachweis offen" | Istwert fuer die Latenz; Status "Erfuellt" mit Vermerk zum Bremsweg. Der Schwellwert 50 ms bleibt | Nachweis mit dem geaenderten Messprogramm T-07 am 26.12.2026: 1,9 / 1,8 / 1,1 ms, der Nullbefehl stammt vom Sicherheitsknoten. Der Bremsweg ist mit dem aktuellen Stand nicht gemessen, weil die Raeder frei drehten (VZ-17) | 2026-12-26 | — |
| — | — | — | — | Version 1.9: eine Anforderung geaendert (Nr. 8), kein Schwellwert geaendert. SIA-01 fuehrt jetzt "Erfuellt". | 2026-12-26 | — |
| 9 | SIA-15 | Testfall-ID IT-13; Referenz "Ausbaupaket K9" | Testfall-ID IT-13, IT-18; Referenz "Ausbaupakete K3 und K9". Beschreibung und Schwellwert bleiben | Der Phasenplan prueft den Vorrang der Sicherheitslogik schon in K3, bevor in K4 ein Fahrbefehl ueber CAN hinzukommt (VZ-2) | 2026-12-26 | K3 |
| 10 | SIA-17 | Testfall-ID T-01, IT-11; Referenz "Ausbaupaket K5" | Testfall-ID T-01, T-15, IT-11; Referenz "Ausbaupakete K4 und K5". Beschreibung und Schwellwert bleiben | Der Timeout des CAN-Fahrbefehls wird auf dem Pruefstand geprueft, bevor er in K5 wirksam wird (VZ-2) | 2026-12-26 | K4 |
| — | — | — | — | Version 1.10: zwoelf Anforderungen und fuenf Testfaelle aus dem Phasenplan aufgenommen (Abschnitt 11.4), zwei Anforderungen um einen Testfall ergaenzt (Nr. 9 und 10). Kein bestehender Schwellwert und kein bestehender Status geaendert. | 2026-12-26 | — |
| 11 | SA-11 | Das Gateway haelt den letzten gueltigen Fahrbefehl ohne zeitliche Grenze | Das Gateway haelt ihn bis zum Ablauf der Frist aus SIA-21, danach sendet es den Nullbefehl. Schwellwert bleibt | Sonst faehrt der Roboter nach einem Ausfall der Quelle in ROS 2 mit dem letzten Sollwert weiter, weil der Timeout ueber CAN nicht ausloest (VZ-18) | 2026-12-26 | K4 |
| 12 | SIA-20 | Status mit dem Zusatz "Verhalten bei ausbleibendem Sollwert aus ROS 2 noch festzulegen" | Zusatz gestrichen, Referenz um SIA-21 ergaenzt. Beschreibung und Schwellwert bleiben | Das Verhalten legt jetzt SIA-21 fest (VZ-18) | 2026-12-26 | K4 |
| — | — | — | — | Version 1.11: SIA-21 aufgenommen (Abschnitt 11.5), Abschnitte 13.3 und 13.5 um den Eingang des Gateways ergaenzt, zwei Anforderungen angepasst (Nr. 11 und 12). Kein bestehender Schwellwert geaendert. | 2026-12-26 | — |
| — | — | — | — | Version 1.12: keine Anforderung, kein Schwellwert und kein Status geaendert. OP-13 haelt fest, dass vorerst kein BMS eingebaut wird und dass der Befund nur den Betrieb am Akku betrifft, nicht den am Labornetzteil. | 2026-12-26 | — |

### 11.3 Aufnahmen in der Erweiterung K1

| Bereich | Neue IDs | Anzahl | Gegenstand |
|---|---|---|---|
| Funktional | FA-18 bis FA-23 | 6 | Funktionskette automatisiertes Fahren, Radarfusion |
| Nicht-funktional | NFA-13 bis NFA-20 | 8 | Buslast, Latenz, Jitter, Transportgleichheit, Kettenlatenz, Stillstandszeit, Frameverlust, Zeitversatz |
| Schnittstellen | SA-10 bis SA-18 | 9 | Signaldatenbank, CAN-Kommandopfad, Gateway, Radar-Abstraktion, Umfeldmodell, Busdiagnose, Servicepfad, reale Radaranbindung, Rohdatentrennung |
| Sicherheit | SIA-11 bis SIA-17 | 7 | Betriebsmodi, Zeitueberwachung, Notstopp, Abschaltframe, Publisher-Hoheit, Rueckfallbetrieb, Sollwert-Timeout |

Bei der Aufnahme am 02.09.2026 war davon nur der Failsafe-Timeout (SIA-17) in der
Firmware vorhanden. Den heutigen Stand zeigt Abschnitt 8.3.

Zwei Aufnahmen halten Befunde der K0-Baseline als Anforderung fest:

- **NFA-19** (Frameverlust je Signal <= 1 Prozent) macht BA-01 pruefbar und ist
  Bestandteil des Freigabe-Gates vor K4.
- **SIA-15** (genau ein Publisher auf dem Fahrbefehls-Topic) macht BA-03
  pruefbar und ist dem Ausbaupaket K9 zugeordnet.

### 11.4 Aufnahmen aus dem Phasenplan (Version 1.10)

Phasenplan und L1 hatten ab K1 dieselben Nummern verschieden belegt (VZ-2 in
`docs/plan/verzahnung-leitbuch-winner.md`). Seit dem 26.12.2026 vergibt nur noch
diese Liste Kennungen. Was L1 schon forderte, ist im Phasenplan auf die vorhandene
Kennung umgestellt; der Rest ist hier neu aufgenommen:

| Bereich | Neue IDs | Anzahl | Gegenstand |
|---|---|---|---|
| Funktional | FA-29 bis FA-32 | 4 | Servo ueber CAN, Fahrbetrieb ueber CAN, Durchstich der Kette, Objekterkennung |
| Nicht-funktional | NFA-21 | 1 | Steuerpfad unter Volllast |
| Schnittstellen | SA-19 bis SA-22 | 4 | Fahrkommando, Sendeplan, Sensorkommando, Schnittstelle je Stufe |
| Sicherheit | SIA-18 bis SIA-20 | 3 | Ausfall eines Steuergeraets, E2E-Fehler, Zaehler im Gateway |
| Testfaelle | T-14 bis T-16, IT-18, IT-19 | 5 | Abschnitt 8.1 |

FA-24 bis FA-27 und IT-16 standen nur im Phasenplan und werden nicht wieder
vergeben. FA-28 und IT-17 bleiben bis zur Entscheidung ueber die Radaranbindung
reserviert (VZ-3).

### 11.5 Aufnahme zum Fahrzeug-CAN-Gateway (Version 1.11)

| Bereich | Neue IDs | Anzahl | Gegenstand |
|---|---|---|---|
| Sicherheit | SIA-21 | 1 | Ausbleibender Fahrbefehl aus ROS 2 am Gateway |

Entschieden am 26.12.2026 (VZ-18 in `docs/plan/verzahnung-leitbuch-winner.md`),
bevor das Gateway in K4 entsteht. Ein neuer Testfall ist nicht noetig, T-15 und
IT-11 decken die Anforderung mit ab.

---

## 12 Transportgleichheit: Signalklassen und abgeleitete Schwellen

Grundlage von NFA-16 und NFA-20. Die Schwellen sind **nicht** geschaetzt, sondern
aus dem tatsaechlich implementierten Encoding abgeleitet
(`mcu_firmware/*/include/twai_can.hpp`). Die Kodierung dieser Signale ist in
Firmware 4.2.0 und 3.2.0 dieselbe wie in 4.0.0 und 3.0.0. Gemessen ist die
Transportgleichheit nicht, das Pruefmittel IT-10 fehlt.

### 12.1 Klasse A: unveraendert uebertragene Gleitkommazahl

Die Firmware haelt den Messwert als `float` und uebertraegt ihn per `memcpy`
unveraendert als 4 Byte. Derselbe `float` wird ueber den Referenzpfad in einem
`double`-Feld publiziert; die Erweiterung von `float` nach `double` ist exakt
und verlustfrei.

| Signal | CAN-Uebertragung | Referenzpfad | Zulaessige Abweichung |
|---|---|---|---|
| Abstand voraus | float32 | `sensor_msgs/Range.range` (float32) | 0 |
| Gierwinkel aus Komplementaerfilter | float32 | Orientierung in `sensor_msgs/Imu` | 0 |
| Odometrie x und y | float32 | `nav_msgs/Odometry.pose.position` (float64) | 0 |
| Odometrie Gierwinkel und Laengsgeschwindigkeit | float32 | `Odometry.twist.linear.x` (float64) | 0 |
| Raddrehzahl links und rechts | float32 | keine Entsprechung im Referenzpfad | entfaellt |

**Schwelle: exakte Wertgleichheit (Abweichung 0).** Eine von null verschiedene
Abweichung bedeutet, dass die verglichenen Werte aus verschiedenen Quellzyklen
stammen oder dass ein Uebertragungsfehler vorliegt; beides ist ein Befund.

### 12.2 Klasse B: quantisierte Ganzzahl

Die Firmware skaliert den `float` und schneidet auf eine Ganzzahl ab
(Trunkierung, keine Rundung). Die Abweichung liegt damit im Bereich von 0 bis
knapp unter einer Quantisierungsstufe, stets in Richtung Null.

| Signal | Skalierung im Code | Eine Quantisierungsstufe | Zulaessige Abweichung |
|---|---|---|---|
| Beschleunigung x, y, z | `(int16_t)(a * 1000.0f)` | 0,001 m/s^2 | <= 1 Stufe |
| Gierrate | `(int16_t)(gz * 100.0f)` | 0,01 rad/s | <= 1 Stufe |
| Batteriespannung | `(uint16_t)(voltage * 1000.0f)` | 0,001 V | <= 1 Stufe |
| Batteriestrom | `(int16_t)(current * 1000.0f)` | 0,001 A | <= 1 Stufe |
| Batterieleistung | `(uint16_t)(power * 1000.0f)` | 0,001 W | <= 1 Stufe, Saettigung ab 65,535 W beachten |
| Stellgroesse links und rechts | `int16_t` ohne Skalierung | 1 PWM-Schritt | <= 1 Stufe |

**Schwelle: hoechstens eine Quantisierungsstufe.** Groessere Abweichungen sind
nicht durch das Encoding erklaerbar.

### 12.3 Klasse C: Zustandssignal

| Signal | Uebertragung | Zulaessige Abweichung |
|---|---|---|
| Kantenerkennung | 1 Byte, 0x00 oder 0x01 | keine; Wertgleichheit gefordert |
| Batterie-Abschaltanforderung | 1 Byte, 0x00 oder 0x01 | keine; Wertgleichheit gefordert |

### 12.4 Zeitversatz (NFA-20)

Die beiden Pfade senden dasselbe Signal zu unterschiedlichen Zeitpunkten: Die
CAN-Uebertragung erfolgt aus den Echtzeit-Aufgaben auf Kern 1, die
Referenzuebertragung aus der Kommunikationsschleife auf Kern 0. Ein Vergleich
ohne Zeitzuordnung misst daher den Zeitversatz und nicht das Encoding.

Der Nachweis ordnet je Signal die zeitlich naechstgelegenen Wertepaare einander
zu und weist den verbleibenden Zeitversatz getrennt aus.

**Herleitung der Schwellen.** Massgeblich ist die langsamste in den Vergleich
einbezogene Nachricht: der Abstand voraus mit 10 Hz, also einer Nominalperiode
von **100 ms**. Beide Pfade senden unabhaengig voneinander mit dieser Periode.
Wird jedem Wert des einen Pfades der zeitlich naechstgelegene Wert des anderen
Pfades zugeordnet, betraegt der Zeitversatz hoechstens eine **halbe** Periode,
also 50 ms; ein groesserer Versatz bedeutet, dass ein naeher liegender Wert
existiert und stattdessen haette zugeordnet werden muessen.

| Kenngroesse | Wert | Herleitung |
|---|---|---|
| Nominalperiode der langsamsten verglichenen Nachricht | 100 ms | 10 Hz |
| Maximaler Versatz bei Zuordnung zum naechstgelegenen Wert | 50 ms | halbe Nominalperiode |
| Erwartungswert bei gleichverteiltem Versatz zwischen 0 und 50 ms | 25 ms | Mittel der Gleichverteilung; daraus die Medianschwelle |
| Schwelle fuer das 95-Prozent-Quantil | 60 ms | 50 ms zuzueglich 20 Prozent Reserve fuer Sendejitter beider Pfade |

Die Medianschwelle von 25 ms prueft damit, ob sich der Versatz wie erwartet
gleichverteilt verhaelt. Die Quantilschwelle von 60 ms laesst Raum fuer den
Jitter, den NFA-15 mit hoechstens 20 Prozent der Nominalperiode zulaesst,
schliesst aber eine systematische Verschiebung um eine ganze Periode aus.

**Wichtig:** NFA-16 gilt nur fuer Wertepaare, deren Zeitversatz die Schwelle von
NFA-20 einhaelt. Wertepaare mit groesserem Versatz werden aus der
Encoding-Bewertung ausgeschlossen und gesondert gezaehlt.

---

## 13 Betriebsmodi des Fahrbefehlspfads

**Nicht umgesetzt (Stand 25.12.2026).** Dieser Abschnitt ist eine Spezifikation.
Firmware 4.2.0 kennt keine Betriebsmodi und keinen Fahrbefehl ueber CAN;
Fahrbefehle kommen nur ueber micro-ROS. Vorhanden sind der Stopp nach 500 ms ohne
Fahrbefehl und die Sperre nach 200 ms ohne Kantensignal ueber CAN.

Grundlage von SIA-11 und SIA-16. Vorgesehen sind fuenf Betriebsmodi. Zu
jedem Zeitpunkt ist genau einer aktiv, und in jedem Modus ist genau eine
Fahrbefehlsquelle wirksam.

**Es gibt keine selbsttaetige Umschaltung zwischen Quellen.** Bleibt die aktive
Quelle aus, geht der Fahrkern in den sicheren Stillstand. Er sucht sich keine
Ersatzquelle. Ein Quellenwechsel ist ausschliesslich ein expliziter
Moduswechsel, den der Pi 5 anfordert.

### 13.1 Die fuenf Modi

| Modus | Aktive Fahrbefehlsquelle | CAN-Fahrbefehl | Verwendung |
|---|---|---|---|
| `SERIAL_REFERENCE` | Referenzpfad ueber micro-ROS und USB | wird ignoriert | Ausgangszustand und Rueckfallbetrieb; entspricht dem heutigen Verhalten |
| `CAN_SHADOW` | Referenzpfad ueber micro-ROS und USB | wird empfangen, protokolliert und **nicht** auf den Stellpfad gegeben | Nachweis von Uebertragung, Latenz und Transportgleichheit ohne Wirkung (K4) |
| `CAN_PRIMARY` | CAN-Fahrbefehl | wirksam | Regelbetrieb nach der Umstellung (K6) |
| `SERVICE` | keine | wird ignoriert | Flashen, Diagnose, Pruefstand; Antrieb bleibt gesperrt |
| `FAILSAFE` | keine | wird ignoriert | Zustand nach Timeout, Notstopp, Kanten- oder Batterieereignis |

### 13.2 Zulaessige Uebergaenge

```text
SERIAL_REFERENCE  <-->  CAN_SHADOW  <-->  CAN_PRIMARY
        |                   |                  |
        +-------------------+------------------+
                            |
                    (Ereignis, nicht anforderbar)
                            v
                        FAILSAFE
                            |
                 (expliziter Moduswechsel
                  nach Wegfall der Ursache)
                            v
                  SERIAL_REFERENCE / CAN_SHADOW / CAN_PRIMARY

SERVICE  <-->  SERIAL_REFERENCE       (nur im Stillstand)
```

* Wechsel zwischen `SERIAL_REFERENCE`, `CAN_SHADOW` und `CAN_PRIMARY` erfolgen
  ausschliesslich auf ausdrueckliche Anforderung des Pi 5.
* `FAILSAFE` wird **nicht** angefordert, sondern durch ein Ereignis erreicht:
  Timeout der aktiven Quelle, Notstopp, Kantensignal oder Batterieabschaltung.
* Das Verlassen von `FAILSAFE` erfordert einen expliziten Moduswechsel, nachdem
  die Ursache entfallen ist. Ein selbsttaetiges Fortsetzen der Fahrt findet
  nicht statt.
* `SERVICE` ist nur im Stillstand erreichbar und sperrt den Antrieb.

### 13.3 Zeitueberwachung je Modus

| Modus | Ueberwachte Quelle | Timeout | Reaktion |
|---|---|---|---|
| `SERIAL_REFERENCE` | Fahrbefehl ueber micro-ROS | 500 ms (`failsafe_timeout_ms`) | `FAILSAFE`, v = 0 und omega = 0 |
| `CAN_SHADOW` | Fahrbefehl ueber micro-ROS | 500 ms | `FAILSAFE`; der CAN-Fahrbefehl bleibt auch dann wirkungslos |
| `CAN_PRIMARY` | Fahrbefehl ueber CAN | 300 ms | `FAILSAFE`, v = 0 und omega = 0 |
| alle Modi, sobald das Gateway 0x400 sendet | Eingang des Gateways: Fahrbefehl aus ROS 2 | 300 ms | Das Gateway sendet den Nullbefehl weiter, v = 0 und omega = 0; kein `FAILSAFE` (SIA-21) |
| alle Modi | Kantensignal ueber CAN, sofern scharf geschaltet | 200 ms | Sperrung der Vorwaertsfahrt (SIA-12) |

Die Timeouts sind Erkennungszeiten. Abschaltung und Stillstand folgen in
Abschnitt 13.5.

Der Zeitrahmen von 300 ms im Modus `CAN_PRIMARY` ergibt sich aus der
Sendefrequenz des Fahrbefehls von 50 Hz: 15 ausbleibende Nachrichten in Folge
gelten als Ausfall der Quelle.

Voraussetzung dafuer ist, dass das Gateway **zyklisch** sendet und nicht nur
bei Aenderung: Es haelt den zuletzt gueltigen Fahrbefehl und uebertraegt ihn
mit 50 Hz weiter, auch wenn das ROS-2-Eingangstopic langsamer oder
unregelmaessig publiziert (SA-11). Ein ausbleibender Frame ist damit ein
belastbares Ausfallkriterium und nicht nur ein Hinweis darauf, dass sich der
Sollwert nicht geaendert hat. Der Wert liegt unterhalb des bestehenden
Failsafe-Timeouts von 500 ms, damit der schnellere Pfad auch schneller
abgesichert ist.

Gerade weil das Gateway zyklisch sendet, bemerkt der Fahrkern nicht, wenn die
Quelle in ROS 2 ausfaellt. Deshalb ueberwacht das Gateway seinen Eingang selbst
(SIA-21):

* **Frist 300 ms.** Der Joystick sendet alle 100 ms, Nav2 alle 50 ms. Faellt
  ein Joystick-Befehl aus, ist die Luecke 200 ms lang und loest keinen Stopp
  aus. Bei zwei in Folge sind es 300 ms, das liegt an der Grenze. Die Frist
  zaehlt ab dem Empfang im Gateway und laeuft auf einer monotonen Uhr, damit
  ein Uhrensprung auf dem Pi 5 sie nicht verfaelscht.
* **Nullbefehl statt Sendepause.** Stellte das Gateway das Senden ein, liefe
  danach noch der Timeout von `CAN_PRIMARY` ab.
* **Weiterfahrt.** Kommt wieder ein Fahrbefehl, faehrt der Roboter ohne
  Moduswechsel weiter. Das ist gewollt: Im Stand muss keine Quelle senden, eine
  Pause ist also kein Fehler. Setzt eine Quelle waehrend der Fahrt kurz aus,
  haelt der Roboter an und faehrt danach von selbst weiter.

### 13.4 Abgrenzung zum urspruenglichen Entwurf

Ein frueherer Entwurf sah eine selbsttaetige Arbitrierung vor: Bei Ausbleiben
des Referenzpfads sollte der Fahrkern eigenstaendig auf den CAN-Pfad wechseln.
Dieser Ansatz wird **nicht** weiterverfolgt. Begruendung:

1. Eine selbsttaetige Umschaltung macht den wirksamen Fahrbefehlspfad vom
   Zeitverhalten zweier Busse abhaengig und damit im Fehlerfall schwer
   vorhersagbar.
2. Der Zustand nach einer Umschaltung waere von aussen nicht eindeutig
   bestimmbar, was die Nachweisfuehrung erschwert.
3. Ein sicherer Stillstand ist die belastbarere Reaktion auf den Ausfall der
   aktiven Quelle als der Wechsel auf einen Pfad, dessen Zustand im selben
   Moment unbekannt ist.

Der Rueckfallbetrieb bleibt vollstaendig erhalten, ist aber ein bewusster
Moduswechsel und kein Automatismus (SIA-16).

### 13.5 Zeitkette vom letzten Fahrbefehl bis zum Stillstand

Solange ein Timeout laeuft, faehrt der Roboter mit dem letzten Sollwert
weiter. Erst danach schaltet der Fahrkern den Antrieb ab, und erst danach
laufen die Raeder aus. Eine Zeit bis zum Stillstand kann deshalb nie so kurz
sein wie der Timeout selbst. Alle Zeiten zaehlen ab dem Zeitpunkt, zu dem die
Quelle den letzten gueltigen Fahrbefehl oder Kantenframe sendet. Die Kette
hat vier Abschnitte:

| Abschnitt | Beginn | Ende | Zeit | Anforderung |
|---|---|---|---|---|
| Verarbeitung | Quelle sendet den letzten gueltigen Fahrbefehl oder Kantenframe | Fahrkern uebernimmt ihn und startet die Ueberwachung neu | micro-ROS: hoechstens 150 ms; CAN: im Zuschlag der Abschaltung enthalten | SIA-17, SIA-12 |
| Erkennung | Uebernahme im Fahrkern | Fahrkern stellt den Ausfall fest | Timeout nach Abschnitt 13.3 | Abschnitt 13.3 |
| Abschaltung | Ausfall festgestellt | Motor-PWM = 0 | hoechstens 50 ms | SIA-17 (Fahrbefehl), SIA-12 (Kantensignal) |
| Auslauf | Motor-PWM = 0 | v = 0 und omega = 0 | hoechstens 200 ms aus 0,2 m/s | NFA-18 |

Daraus ergeben sich die Schwellwerte:

| Ueberwachte Quelle | Verarbeitung | Timeout | Abschaltzeit | Stillstandszeit |
|---|---|---|---|---|
| Fahrbefehl in `SERIAL_REFERENCE` | 150 ms | 500 ms | <= 700 ms (SIA-17) | <= 900 ms (NFA-18) |
| Fahrbefehl in `CAN_SHADOW` | 150 ms | 500 ms | <= 700 ms (SIA-17) | <= 900 ms (NFA-18) |
| Fahrbefehl in `CAN_PRIMARY` | 0 ms | 300 ms | <= 350 ms (SIA-17) | <= 550 ms (NFA-18) |
| Eingang des Gateways (Fahrbefehl aus ROS 2) | 50 ms | 300 ms | <= 400 ms (SIA-21) | <= 600 ms (Rechenwert) |
| Kantensignal ueber CAN | 0 ms | 200 ms | <= 250 ms (SIA-12) | keine eigene Anforderung |

Rechenregel: Abschaltzeit = Verarbeitung + Timeout + 50 ms. Stillstandszeit =
Abschaltzeit + 200 ms.

**Verarbeitung, 150 ms ueber micro-ROS.** Der Fahrkern stempelt einen
Fahrbefehl erst, wenn er ihn verarbeitet. Wartet er in diesem Moment auf die
Bestaetigung einer `/odom`-Nachricht, dauert das bis zu 150 ms
(`confirm_timeout_ms`). Das tritt ein, wenn eine Bestaetigung ausbleibt, zum
Beispiel weil eine Nachricht verloren geht oder der Agent nicht mehr
antwortet. Ohne diese Wartezeit endet die Abschaltung rund 150 ms frueher.
Ueber CAN gibt es die Wartezeit nicht: Der Fahrkern liest die Frames in jedem
Grundtakt.

**Verarbeitung, 50 ms am Eingang des Gateways.** Sie enthaelt die Uebertragung in
ROS 2, den naechsten Sendetakt des Gateways (20 ms) und den Bus. Mit der Frist
von 300 ms steht der erste Nullbefehl nach hoechstens 350 ms auf dem Bus. Der
Fahrkern setzt die Motor-PWM bei einem Nullbefehl ohne Rampe auf null. Mit einer
Sendepause statt des Nullbefehls waeren es rund 300 + 350 = 650 ms bis zur
Abschaltung.

**Abschaltung, 50 ms.** Das sind fuenf Grundtakte des Fahrkerns von je 10 ms.
Der Fahrkern prueft den Timeout einmal je Grundtakt und setzt die Motor-PWM
im selben Takt auf null, ohne Rampe. Der Rest ist Reserve fuer Uebertragung
und Taktschwankungen.

**Auslauf, 200 ms.** Messprotokoll P2 (Testfall 2.1) nennt 1,0 cm Bremsweg
aus 0,2 m/s. Gemessen wurde ab der Kantenmeldung und aus der Odometrie, die
bei dieser Geschwindigkeit nur etwa jeden Zentimeter einen Punkt liefert. Der
Bremsweg liegt damit bei hoechstens rund 2 cm. Bei gleichmaessiger
Verzoegerung sind das hoechstens 0,2 s (t = 2 s / v). Der Wert stammt aus dem
Stand mit ROS 2 Humble und Firmware 4.0.0 und ist mit dem aktuellen Stand
nicht wiederholt; die erste Messung am Boden muss die Annahme bestaetigen.
Die Stillstandszeit gilt fuer die Pruefgeschwindigkeit 0,2 m/s. Bei hoeherer
Geschwindigkeit ist der Auslauf laenger.

**Weg in dieser Zeit, Rechenbeispiel fuer 0,2 m/s.** Bis zur Abschaltung legt
der Roboter im Modus `CAN_PRIMARY` hoechstens 0,2 m/s x 0,35 s = 7 cm zurueck,
im Modus `SERIAL_REFERENCE` hoechstens 0,2 m/s x 0,70 s = 14 cm. Faellt die
Quelle vor dem Gateway aus, sind es hoechstens 0,2 m/s x 0,40 s = 8 cm. Dazu kommen
hoechstens rund 2 cm Auslauf. Den groessten Teil des Wegs bestimmt der
Timeout.

**Warum der Timeout bleibt.** Ein kuerzerer Timeout verkuerzt den Weg, loest
aber haeufiger unnoetig aus. `FAILSAFE` wird nur durch einen expliziten
Moduswechsel verlassen (Abschnitt 13.2). Im Dauerlauf vom 25.12.2026 trat auf
dem Pi 5 einmal eine Luecke von 0,27 bis 0,33 s in vier Topics zugleich auf;
die Ursache ist nicht bewiesen (`planung/testanleitung_pr1_100hz.md`). Ob
300 ms genug Abstand zu solchen Luecken haben, zeigen die Ankunftsluecken des
Fahrbefehls im Modus `CAN_SHADOW` (Ausbaupaket K4), am Fahrkern fuer `CAN_PRIMARY`
und am Eingang des Gateways fuer SIA-21.

**Nachweis.** Die Abschaltzeit braucht eine Messaufloesung von hoechstens
10 ms, zum Beispiel ein Oszilloskop am PWM-Ausgang des Fahrkerns. Die
Nachricht Motor-PWM (0x220) kommt nur alle 100 ms und liefert deshalb nur
eine obere Schranke. Die Stillstandszeit ist aus `/odom` oder aus der
Nachricht 0x201 zu lesen. Die Raddrehzahlen in 0x210 sind gefiltert und
klingen nach PWM 0 rechnerisch rund 0,3 s nach, auch wenn die Raeder schon
stehen.

---

## Anhang: Zusammenfassung der Firmware-Referenzwerte

Die folgenden kanonischen Parameter stammen aus den Firmware-Konfigurationsdateien und bilden die Grundlage fuer die quantitativen Schwellwerte dieser Anforderungsliste.

### A.1 Fahrkern (config_drive.h v4.2.0)

| Parameter | Wert | Einheit | Kfz-Pendant |
|---|---|---|---|
| wheel_diameter | 65,67 | mm (kalibriert) | Reifenumfang |
| wheel_base | 178,0 | mm (kalibriert) | Radstand |
| ticks_per_rev_left | 748,6 | Ticks/U | Inkrementalgeber-Aufloesung |
| ticks_per_rev_right | 747,2 | Ticks/U | Inkrementalgeber-Aufloesung |
| base_hz | 100 | Hz | Grundtakt Steuergeraet |
| control_loop_hz | 50 | Hz | ECU-Regelfrequenz |
| odom_publish_hz | 20 | Hz | CAN-Zykluszeit Radsensor |
| kp / ki / kd | 0,4 / 0,1 / 0,0 | PID-Koeffizienten | Motorsteller-Regelung |
| ema_alpha | 0,3 | Filterkoeffizient | Signalglaettung |
| max_accel_rad_s2 | 5,0 | rad/s^2 | Beschleunigungsbegrenzung |
| deadzone | 35 | PWM (0–255) | Totbereich Stellglied |
| motor_freq_hz | 20000 | Hz | PWM-Frequenz Inverter |
| failsafe_timeout_ms | 500 | ms | Watchdog-Timeout ECU |
| cliff_timeout_ms | 200 | ms | Signal-Timeout Kante (0x120) |
| battery_status_timeout_ms | 1500 | ms | Signal-Timeout Batteriestatus |
| watchdog_miss_limit | 50 | Zyklen | Alive-Counter CAN |

### A.2 Sensor- und Sicherheitsbasis (config_sensors.h v3.2.0)

| Parameter | Wert | Einheit | Kfz-Pendant |
|---|---|---|---|
| imu_sample_hz | 100 | Hz | Abtastrate Beschleunigungssensor |
| imu_publish_period_ms | 20 (gemessen 48,9 Hz) | ms | Zykluszeit Inertialdaten |
| cliff_publish_hz | 20 | Hz | Zykluszeit Kantenerkennung |
| us_publish_hz | 10 | Hz | PDC-Abtastrate |
| battery_publish_hz | 2 | Hz | Batterie-Telemetrie |
| complementary_alpha | 0,98995 | Gyro-Gewicht je 10-ms-Schritt | Sensorfusionsfilter |
| threshold_motor_shutdown_v | 9,5 | V | Unterspannungs-Abschaltung |
| soc_empty_v | 7,5 | V | Nullpunkt der Ladestandsschaetzung |
| pack_charge_max_v | 12,60 | V | Ladeschlussspannung |
| fuse_rating_a | 10,0 | A | Kfz-Hauptsicherung |

---

*Erstellt nach VDI 2206, Stufe L1 (Lastenheft). Anhang am 25.12.2026 mit config_drive.h v4.2.0 und config_sensors.h v3.2.0 abgeglichen. Kfz-Analogien dienen der didaktischen Einordnung und ersetzen keine formale ASIL-Einstufung nach ISO 26262.*
