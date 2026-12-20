---
title: Hardware und Software
description: >-
  Ueberblick ueber Hardware, Software, Versionsstaende, Entwicklungsvorgehen
  und Normen des AMR.
---

# AMR – Hardware, Software, Versionen, Entwicklung und Normen

Stand 20.12.2026

## 1 Hardware

| Baugruppe | Komponente | Daten / Rolle |
|---|---|---|
| Zentralrechner | Raspberry Pi 5 Model B Rev 1.1, 8 GB | BCM2712 mit 4 × 2,4 GHz, 128 GB microSD, Active Cooler |
| Fahrkern (Ebene A) | Seeed XIAO ESP32-S3 #1, Drive-Knoten | PID mit 50 Hz, Encoder, Odometrie mit 20 Hz, LED, CAN (TWAI) |
| Sensor- und Sicherheitsbasis | Seeed XIAO ESP32-S3 #2, Sensor-Knoten | IMU 50 Hz, Cliff 20 Hz, Ultraschall 10 Hz, Batterie 2 Hz, Servo |
| Antrieb | 2 × JGA25-370 mit Quadratur-Encoder, Cytron MDD3A (Dual-PWM) | Differentialantrieb |
| Sensorik | HC-SR04 (Ultraschall), MH-B/YL-63 (Cliff), MPU6050/GY-521 (IMU), INA260 (Leistung) | I2C nur am Sensor-Knoten |
| Aktorik | PCA9685 mit 2 × MG996R (Pan/Tilt), LED-Streifen 12 V ueber IRLZ24N | Servo an eigener 6-V-Schiene |
| Umfeld | RPLIDAR A1 (360°, 12 m, Laserklasse 1) | Grundlage fuer SLAM und Nav2 |
| Vision | Raspberry Pi Global Shutter Camera IMX296 mit 6-mm-CS-Objektiv, Hailo-8L (AI Kit, PCIe) | YOLOv8 mit 5 Hz auf dem Host |
| Audio | ReSpeaker Mic Array v2 (DoA, VAD), MAX98357A (I2S-Verstaerker) | Sprachsteuerung und TTS |
| CAN | SBC-CAN01 (MCP2515) am Pi 5, 1 Mbit/s | Tausch auf MCP2518FD in K3 geplant |
| Energie | Samsung INR18650-35E 3S1P, 11,1 V Nennspannung, 3,35 Ah | Hauptsicherung 10 A, Hauptschalter, **kein BMS** (OP-13) |
| DC/DC-Wandler | F23J5V5A1S-C (5 V/5 A fuer den Pi), Pololu D36V50F6 (6 V/5,5 A fuer die Servos) | |

Der Akku hat diese Schwellen: Motorabschaltung bei 9,5 V (Rueckkehr ab 9,8 V), Entladeschluss bei 7,95 V. Das Material kostet insgesamt rund 694 EUR.

## 2 Software und Versionen

| Ebene | Stand |
|---|---|
| Host-Betriebssystem | Debian 13 Trixie, Kernel 6.18.65 LTS (seit 19.12.2026), Python 3.13 auf dem Host (nur fuer den Hailo-Runner) |
| ROS 2 | **Jazzy Jalisco** (Support bis Mai 2029), Image `ros:jazzy-ros-base` per Digest festgelegt, Ubuntu 24.04, Python 3.12, Fast DDS |
| ROS-Pakete | Nav2 1.3.14, SLAM Toolbox 2.8.5 (Lifecycle-Knoten), rplidar_ros 2.1.0, v4l2_camera 0.7.3, cv_bridge 4.1.0, RViz2 14.1.24 |
| micro-ROS | Agent aus dem Zweig `jazzy` (aus dem Quellcode gebaut), `micro_ros_platformio` auf Commit `cfee17f`, Transport seriell mit 921600 Baud |
| Firmware | PlatformIO `espressif32@6.13.0`, Arduino-Framework, C++17; `config_drive.h` v4.0.0, `config_sensors.h` v3.0.0 |
| Python im Container | venv `/opt/amr_venv` mit `numpy<2` (NumPy 1.26.4), OpenCV 4.6.0, openwakeword 0.6.0, faster-whisper, google-genai, python-can, gTTS |
| KI-Dienste | Hailo-8L mit HailoRT, Gemini `gemini-2.5-flash` (Standard), gTTS |
| Benutzeroberflaeche | React 19.2, TypeScript 5.9, Vite 7.3, Tailwind CSS 4.2, Zustand 5, ESLint 9 |
| Pruefwerkzeuge (Host) | ruff 0.9.10, mypy 2.4.1, clang-format 23.1.8, pytest 9.1.1, pre-commit 4.7.0, cantools 43.0.2, mkdocs-material 9.8.1 |

## 3 Entwicklungsvorgehen

- **Methodik:** VDI 2206:2021-11 mit V-Modell, Makrozyklen und Eigenschaftsabsicherung. Die Anforderungsliste L1 entspricht dem Lastenheft; jede Anforderung hat einen Schwellwert und einen Nachweis, die Rueckverfolgbarkeitsmatrix ordnet sie den Stufen Pruefstand, Fahrversuch und Typgenehmigung zu.
- **Phasenplan v2:**
  - **Makrozyklus 1 (E/E-Architektur):** K0 Baseline ✔, K1 Anforderungen und Architektur ✔, K2 DBC mit E2E, K3 Sensor-ECU ueber CAN, K4 Shadow Mode, K5 CAN als Primaerpfad, K6 CAN als Laufzeit- und USB als Servicepfad.
  - **Makrozyklus 2 (Funktionskette nach Winner):** K7 Ketten-Skelett (Bericht K7-V Phase 0–4 liegt vor), K8 Perception und Environment Model, K9 Prediction, Behavior und Trajectory, K10 Radar-ECU.
  - **Gates G0–G4** sichern die Zwischenstaende.
- **Qualitaetssicherung:** pre-commit-Hooks; die DBC-Pruefung T-09 laeuft in GitHub Actions; die Validierung laeuft als Hardware-in-the-Loop ueber ROS-2-Testknoten; fuer Hardwaretests gelten Freigaberegeln.

## 4 Normen und Standards im Projekt

| Norm | Verwendung | Verbindlichkeit |
|---|---|---|
| VDI 2206:2021 | Entwicklungsmethodik | angewendet |
| ISO 11898-1/-2 | CAN-Rahmenformat, 1 Mbit/s | angewendet |
| AUTOSAR E2E, Profil 1 | CRC-8, Alive Counter, Data-ID fuer CAN-Kommandos | geplant ab K2 |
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

`hardware/docs/hardware-setup.md`, `amr/docker/Dockerfile`, `amr/mcu_firmware/*/platformio.ini`, `dashboard/package.json`, `requirements-dev.txt`, `.pre-commit-config.yaml`, `docs/plan/phasenplan-v2.md`, `docs/plan/arbeitspaket-jazzy-migration.md`, `docs/anforderungsliste-L1.md` und `planung/kosten.md`.
