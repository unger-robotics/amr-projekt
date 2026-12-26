---
title: Hardware und Software
description: >-
  Verbaute Hardware, umgesetzte Software mit Versionen, Testnachweise
  und Normen des AMR.
---

# AMR – Hardware, Software, Versionen, Tests und Normen

Stand 26.12.2026

Diese Seite nennt nur verbaute Hardware und umgesetzte Software mit ihrer Version. Was geprueft ist und mit welchem Stand, zeigt Abschnitt 3.

## 1 Verbaute Hardware

| Baugruppe | Komponente | Daten / Rolle |
|---|---|---|
| Zentralrechner | Raspberry Pi 5 Model B Rev 1.1, 8 GB | BCM2712 mit 4 × 2,4 GHz, 128 GB microSD, Active Cooler |
| Fahrkern (Ebene A) | Seeed XIAO ESP32-S3 #1, Drive-Knoten | Grundtakt 100 Hz, PID mit 50 Hz, Encoder, Odometrie mit 20 Hz, LED, CAN (TWAI) |
| Sensor- und Sicherheitsbasis | Seeed XIAO ESP32-S3 #2, Sensor-Knoten | IMU 50 Hz, Cliff 20 Hz, Ultraschall 10 Hz, Batterie 2 Hz, Servo |
| Antrieb | 2 × JGA25-370 mit Quadratur-Encoder, Cytron MDD3A (Dual-PWM) | Differentialantrieb |
| Sensorik | HC-SR04 (Ultraschall), MH-B/YL-63 (Cliff), MPU6050/GY-521 (IMU), INA260 (Leistung) | I2C nur am Sensor-Knoten |
| Aktorik | PCA9685 mit 2 × MG996R (Pan/Tilt), LED-Streifen 12 V ueber IRLZ24N | Servo an eigener 6-V-Schiene |
| Umfeld | RPLIDAR A1 (360°, 12 m, Laserklasse 1) | Grundlage fuer SLAM und Nav2 |
| Vision | Raspberry Pi Global Shutter Camera IMX296 mit 6-mm-CS-Objektiv, Hailo-8L (AI Kit, PCIe) | YOLOv8 mit 5 Hz auf dem Host |
| Audio | ReSpeaker Mic Array v2 (DoA, VAD), MAX98357A (I2S-Verstaerker) | Sprachsteuerung und TTS |
| CAN | SBC-CAN01 (MCP2515) am Pi 5, je ein SN65HVD230 an beiden ESP32-S3 | 1 Mbit/s |
| Energie | Samsung INR18650-35E 3S1P, 11,1 V Nennspannung, 3,35 Ah | Hauptsicherung 10 A, Hauptschalter, **kein BMS** |
| DC/DC-Wandler | F23J5V5A1S-C (5 V/5 A fuer den Pi), Pololu D36V50F6 (6 V/5,5 A fuer die Servos) | |

Der Akku hat diese Schwellen: Motorabschaltung bei 9,5 V (Rueckkehr ab 9,8 V), Entladeschluss bei 7,95 V. Das Material kostet insgesamt rund 694 EUR.

## 2 Software und Versionen

Umgesetzter Stand auf dem Roboter, am 25.12.2026 auf dem Pi 5 ausgelesen.

| Ebene | Stand |
|---|---|
| Host | Debian 13.8 Trixie, Kernel 6.18.65, Python 3.13.5, Docker 29.10.2, Compose 5.8.1, Node.js 20.19.2 |
| ROS 2 | Jazzy Jalisco im Image `amr-ros2-jazzy` (gebaut 20.12.2026, Basis `ros:jazzy-ros-base` per Digest festgelegt), Ubuntu 24.04, Python 3.12.3, rclpy 7.1.13, Fast DDS (rmw_fastrtps 8.4.5) |
| ROS-Pakete | Nav2 1.3.14, SLAM Toolbox 2.8.5, rplidar_ros 2.1.0, v4l2_camera 0.7.3, cv_bridge 4.1.0, RViz2 14.1.24 |
| Eigenes ROS-Paket | `my_bot` 0.1.0 mit 31 Programmen |
| Firmware | Drive-Knoten 4.2.0, Sensor-Knoten 3.2.0 (Commit `d8dfd09`, geflasht am 25.12.2026) |
| Firmware-Werkzeuge | PlatformIO Core 6.2.0, `espressif32@6.13.0`, Arduino-Core 2.0.17, C++17, `micro_ros_platformio` Commit `cfee17f` |
| micro-ROS | Agent und Firmware aus dem Zweig `jazzy`, seriell mit 921600 Baud |
| Python im Container | NumPy 1.26.4, OpenCV 4.6.0, python-can 4.7.0, websockets 17.4, pyusb 1.3.1, google-genai 3.12.0, gTTS 2.5.4, faster-whisper 1.2.1, openwakeword 0.6.0 |
| Objekterkennung (Host) | HailoRT 4.23.0, YOLOv8 |
| Szenenanalyse (Cloud) | Gemini `gemini-2.5-flash` (Standard) |
| Benutzeroberflaeche | React 19.3.1, TypeScript 5.9.3, Vite 7.3.8, Tailwind CSS 4.3.5, Zustand 5.1.0, ESLint 9.39.5 |
| Pruefwerkzeuge (Entwicklungsrechner) | ruff 0.9.10, mypy 2.4.1, clang-format 23.1.8, pytest 9.1.1, pre-commit 4.7.0, cantools 43.0.2, mkdocs-material 9.8.1 |

## 3 Tests und Nachweise

### 3.1 Aktueller Stand

ROS 2 Jazzy, Firmware 4.2.0 und 3.2.0, 25.12.2026, Roboter aufgebockt am Labornetzteil. Protokoll: `planung/testanleitung_pr1_100hz.md`. Die Zeilen zur Benutzeroberflaeche und zur Audio-Ausgabe stammen vom 26.12.2026 (Protokoll: `planung/messprotokoll_phase5.md`), die Zeile zum Sicherheitsknoten vom selben Tag (Protokoll: `planung/messprotokoll_phase1_phase2.md`); diese Zeiten zaehlen bis zum Fahr- oder Nullbefehl auf `/cmd_vel`. Die uebrigen Stoppzeiten zaehlen bis Motor-PWM 0 und sind obere Schranken, weil der Drive-Knoten die PWM nur alle 100 ms meldet.

| Pruefung | Ergebnis |
|---|---|
| Dauerlauf 600 s mit SLAM und Nav2, ohne Fahrbefehl | `/imu` 48,9 Hz, `/odom` 19,7 Hz, `/cliff` 20,0 Hz, `/range/front` 10,0 Hz; kein Neustart, kein I2C-Fehler |
| Stopp bei Kante ueber CAN | 48 / 48 / 38 ms |
| Sicherheitsknoten: `/cliff` bis Nullbefehl auf `/cmd_vel` | 1,9 / 1,8 / 1,1 ms auf dem Pi 5 |
| Stopp bei Ausfall des Sensor-Knotens | 275 / 278 / 278 ms |
| Stopp bei Batteriesperre | hoechstens 98 ms (3 Laeufe); Sperre bei 9,5 V, Freigabe ueber 9,8 V |
| Stopp nach dem letzten Fahrbefehl | 521 ms |
| Stopp bei `docker stop` | 80 ms |
| Benutzeroberflaeche: Deadman | hoechstens 348,2 ms ab dem letzten Lebenszeichen (10 Laeufe, Client auf dem Pi 5, ohne WLAN) |
| Benutzeroberflaeche: Fahrbefehl, Not-Halt | Fahrbefehl im Mittel 7,0 ms, hoechstens 251,6 ms; Not-Halt 1,5 ms |
| Audio-Ausgabe | 4 von 4 Kennungen auf `/audio/play` empfangen, Ton nicht protokolliert |
| Servos Pan/Tilt | 9 von 9 Stellungen erreicht |
| micro-ROS-Agent endet beim Verbindungsaufbau | 10 von 10 Faellen ohne Watchdog-Neustart, danach wieder verbunden |
| Host-Tests ohne Hardware (`tests/`) | 145 bestanden am 26.12.2026; ohne Fachbibliothek 144, die Pruefung der Buchseiten entfaellt dann |

Der Stopp nach dem letzten Fahrbefehl und der Lauf mit 275 ms entstanden mit der Vorversion `6b39d14`.

### 3.2 Frueherer Stand

Diese Pruefungen liefen mit ROS 2 Humble, Firmware 4.0.0 und 3.0.0. Mit dem aktuellen Stand sind sie nicht wiederholt, das gilt fuer alle Fahrten auf dem Boden.

| Pruefung | Datum | Ergebnis | Nachweis |
|---|---|---|---|
| Geradeausfahrt 1 m mit IMU-Korrektur | 09.03.2026 | 2,1 cm Drift, 0,06° Richtungsfehler | `planung/messprotokoll_phase1_phase2.md` |
| Drehung 360° | 09.03.2026 | 1,88° Fehler | ebenda |
| Bremsweg an der Tischkante aus 0,2 m/s | 09.03.2026 | 1,0 cm ab der Kantenmeldung, aus `/odom` | ebenda |
| SLAM, Pfadfehler (ATE, RMSE) | 10.03.2026 | 0,19 m | `planung/messprotokoll_phase3.md` |
| Navigation, 4 Wegpunkte im Quadrat 1 m x 1 m | 15.03.2026 | 4 von 4 erreicht, hoechstens 2,2 cm Fehler | `planung/messprotokoll_phase4.md` |
| ArUco-Docking | 15.03.2026 | 10 von 10, im Mittel 0,73 cm Versatz | ebenda |
| CAN-Bridge | 31.03.2026 | alle periodischen Nachrichten empfangen | `planung/messprotokoll_can.md` |
| Objekterkennung mit Hailo-8L | 08.10.2026 | 5 Hz, Inferenz etwa 35 ms | `docs/plan/bericht-k7v-phase1-4.md` |

### 3.3 Umgesetzt, ohne Testprotokoll

Fuer Sprachsteuerung (`voice_command_node`), Sprachausgabe (`tts_speak_node`) und Richtungserkennung (`respeaker_doa_node`) liegt im Repository kein Testprotokoll. Die Szenenanalyse mit Gemini ist unter Jazzy nicht geprueft.

## 4 Normen und Standards im Projekt

Entwickelt wird nach VDI 2206 mit V-Modell. Jede Anforderung in `docs/anforderungsliste-L1.md` hat einen Schwellwert und einen Nachweis.

| Norm | Verwendung | Verbindlichkeit |
|---|---|---|
| VDI 2206:2021 | Entwicklungsmethodik | angewendet |
| ISO 11898-1/-2 | CAN-Rahmenformat, 1 Mbit/s | angewendet |
| ISO 26262 | Struktur der Anforderungen (Gefaehrdung, Schwellwert, Nachweis) | nur Analogie, **keine ASIL-Einstufung** |
| ISO 3691-4 | Abgrenzung im Abschlussbericht | **nicht erfuellt** (keine redundante Sicherheitssensorik) |
| REP 103, REP 105 | Einheiten und Koordinatenrahmen (`map → odom → base_link`) | angewendet |
| REP 2000 | Zielplattformen von Jazzy | Grundlage der Migration |
| IEC 60825-1 | Laserklasse 1 des RPLIDAR | Herstellerangabe |
| IEC 62133 | Sicherheit der Li-Ion-Zellen | Herstellerangabe |
| IPC-2221, DIN VDE 0298-4, IEC 60228 | Leiterbahnen und Leitungsquerschnitte | Richtwerte |
| EN 61558 | SELV-Netzteil fuer den LED-Streifen | Hinweis |
| IEEE 754 | Gleitkommadarstellung | implizit |

## Quellen im Repository

Die Angaben stammen aus diesen Dateien; bei Abweichungen gelten sie.

`hardware/docs/hardware-setup.md`, `amr/docker/Dockerfile`, `amr/mcu_firmware/*/platformio.ini`, `dashboard/package.json`, `requirements-dev.txt`, `.pre-commit-config.yaml`, `planung/testanleitung_pr1_100hz.md`, `planung/messprotokoll_*.md`, `docs/anforderungsliste-L1.md` und `planung/kosten.md`.
