# AMR — Autonomes Fahrzeug im Kleinformat

[![Release](https://img.shields.io/github/v/release/unger-robotics/amr-projekt)](https://github.com/unger-robotics/amr-projekt/releases/latest)
[![Docs](https://img.shields.io/badge/docs-online-00E5FF)](https://unger-robotics.github.io/amr-projekt/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](amr/LICENSE)
[![ROS 2](https://img.shields.io/badge/ROS_2-Jazzy-blue)](https://docs.ros.org/en/jazzy/)
[![Platform](https://img.shields.io/badge/platform-Raspberry_Pi_5-c51a4a)](https://www.raspberrypi.com/products/raspberry-pi-5/)

Projektarbeit nach VDI 2206: Ein Autonomer Mobiler Roboter (AMR / Autonomous Mobile Robot) mit Differentialantrieb als skaliertes Modell eines autonomen Fahrzeugs (Kfz). Zwei ESP32-S3 Mikrocontroller steuern unter FreeRTOS die Echtzeit-Regelung und kommunizieren via micro-ROS mit einem Raspberry Pi 5, der ROS 2 Jazzy fuer Navigation, SLAM und Sensorfusion ausfuehrt. Die Dreischicht-Architektur bildet die Subsysteme eines modernen Kfz nach — vom Motorsteuergeraet ueber Sensorfusion bis zur ADAS-Objekterkennung.

![AMR Draufsicht](hardware/media/amr-draufsicht_web.png)

## Kfz-Analogie

Das AMR operiert in einer strukturierten Indoor-Umgebung (Operational Design Domain, ODD). Die SAE-Level gelten nur fuer einzelne Fahrfunktionen und hier als Analogie: Die Fahrt mit Nav2 ist fuer Level 4 ausgelegt, aber nicht nachgewiesen; die Fernsteuerung entspricht Level 0 (Einordnung in `docs/anforderungsliste-L1.md`, Einsatzszenario). Die Dreischicht-Architektur bildet die Steuergeraete-Topologie eines modernen Kfz ab: Fahrkern (Antriebsstrang), Bedien- und Leitstandsebene (Kombiinstrument) und intelligente Interaktion (ADAS). Jede Anforderung benennt eine Funktion, einen messbaren Schwellwert und einen Nachweis — wie ein Kfz-Sicherheitsziel mit Fehlertoleranzzeit und Pruefvorschrift nach ISO 26262.

## Systemarchitektur

```
Ebene C – Intelligente Interaktion              Kfz: ADAS Level 3+ / HMI
  Hailo-8L Vision (34 ms Inferenz)               → ADAS-Frontkamera + Edge-KI
  Gemini Cloud-Semantik + Sensorfusion             → Cloud-basierte Szenenanalyse + Umfelddaten
  Sprachschnittstelle (Gemini Audio-STT / Whisper)  → Sprachsteuerung (Cloud + Offline-Fallback, HMI)
  ArUco-Docking (0,73 cm Versatz)                 → Automatisches Einparken (APA)

Ebene B – Bedien- und Leitstandsebene           Kfz: Kombiinstrument + Infotainment
  Dashboard (React/Vite/TypeScript)               → Head-Up-Display / Zentraldisplay
  WebSocket/MJPEG Telemetrie                      → Kameramonitoring (Rueckfahrkamera)
  Joystick-Fernsteuerung (0,40 m/s)              → Manueller Fahrmodus (SAE Level 0)

Ebene A – Fahrkern                               Kfz: Antriebsstrang + Fahrwerk + Bremse
  Pi 5: Nav2, SLAM, Odometrie-TF                  → ADAS-Zentralrechner
  Drive-Knoten (ESP32-S3, Core 1: PID 50 Hz)     → Motorsteuergeraet (ECM)
  Sensor-Knoten (ESP32-S3, IMU/Cliff/Batterie)   → Sensorsteuergeraet (ESC/ABS-ECU)
  Cliff-Safety-Knoten + CAN-Kantenstopp          → Notbremssystem (AEB)
```

```
                        ┌─────────────────────────────────────────────────┐
                        │       Raspberry Pi 5 — ADAS-Zentralrechner     │
                        │   ROS 2 Jazzy · Nav2 · SLAM Toolbox            │
                        │   micro-ROS Agents · Dashboard Bridge          │
                        │   Vision · Audio · CAN Bridge                  │
                        └────────┬──────────────────┬────────────────────┘
                     UART 921600 │                  │ UART 921600
                   /dev/amr_drive│                  │/dev/amr_sensor
                        ┌────────┴────────┐  ┌─────┴──────────────┐
                        │  Drive-Knoten   │  │  Sensor-Knoten     │
                        │  ESP32-S3       │  │  ESP32-S3          │
                        │  (ECM)          │  │  (ESC/ABS-ECU)     │
                        │                 │  │                    │
                        │  PID 50 Hz      │  │  IMU (MPU6050)     │
                        │  Odometrie      │  │  Batterie (INA260) │
                        │  LED-Steuerung  │  │  Ultraschall (PDC) │
                        │                 │  │  Cliff (AEB)       │
                        │                 │  │  Servo (PCA9685)   │
                        └────────┬────────┘  └─────┬──────────────┘
                                 │  CAN-Bus 1 Mbit/s (parallel)   │
                                 └────────────────────────────────┘
```

## Stopp-Pfade und CAN-Bus (Kfz: Redundante Bussysteme)

Fahrbefehle erreichen den Fahrkern ausschliesslich ueber micro-ROS. Gestoppt wird er ueber drei voneinander unabhaengige Pfade, von denen zwei ohne den Pi 5 auskommen:

```
Pfad 1: Sicherheitslogik auf dem Pi 5 (micro-ROS / UART 921600 Baud)
  cliff_safety_node sperrt bei Kante oder Ultraschall < 100 mm
  oder Sensorwerten aelter als 0,5 s (die letzten beiden nur Vorwaertsfahrt)
  und gibt einen Null-Sollwert auf /cmd_vel aus

Pfad 2: CAN-Direktpfad Sensor-Knoten → Drive-Knoten (ohne Pi 5)
  0x120 Kante, 0x141 Batterieabschaltung → tv=0, tw=0
  0x120 bleibt laenger als 200 ms aus → tv=0, tw=0

Pfad 3: Sollwert-Timeout in der Firmware (ohne Pi 5)
  laenger als 500 ms kein /cmd_vel → tv=0, tw=0
```

Die uebrigen CAN-Frames (Odometrie, Encoder, Motor-PWM, IMU, Batterie, Heartbeats) sind Telemetrie. `can_bridge_node` stellt sie bei `use_can:=True` parallel zu micro-ROS als ROS-2-Topics bereit und leitet `/servo_cmd` als CAN 0x150 an den Sensor-Knoten weiter.

## Dual-Core-Architektur (Kfz: ECU-Partitionierung)

Beide ESP32-S3 verwenden auf Core 1 einen **Grundtakt von 100 Hz (10 ms)**.
Auf Core 0 laeuft micro-ROS unabhaengig davon. Die Angaben sind Sollwerte.

| Aufgabe | Drive-Knoten | Sensor-Knoten |
|---|---|---|
| 100 Hz | CAN-Empfang, Fahrfreigabe, Stopp | Kante, CAN, MPU6050 |
| 50 Hz | Encoderfenster, PID, Rampe, Odometrie-Berechnung | Servo-Rampe und PCA9685 mit Ruecklesen, IMU-Ausgabe |
| 20 Hz | Odometrie-Ausgabe | INA260, Kantenausgabe |
| 10 Hz | Encoder- und Motor-Telemetrie | Ultraschall |
| 2 Hz | Empfang des Batteriestatus ueber ROS | Batterieausgabe |
| 1 Hz | Heartbeat | Heartbeat und CAN 0x141 |

Aenderungen an Kante und Batteriesperre gehen zusaetzlich sofort auf den CAN-Bus.
Die [FreeRTOS-Dokumentation](docs/firmware/freertos.md) beschreibt den einzelnen
I²C-Task, die Start- und Abschaltbedingungen und die Pruefungen ohne Hardware.

## Hardware

| Komponente       | Typ                      | Kfz-Pendant                    |
|------------------|--------------------------|--------------------------------|
| Recheneinheit    | Raspberry Pi 5, 8 GB     | ADAS-Zentralrechner            |
| MCU Drive        | XIAO ESP32-S3            | Motorsteuergeraet (ECM)        |
| MCU Sensor       | XIAO ESP32-S3            | Sensorsteuergeraet (ESC)       |
| Motoren          | JGA25-370 (1:34)         | Elektroantrieb + Drehzahlgeber |
| Motortreiber     | Cytron MDD3A             | Leistungselektronik (Inverter) |
| LiDAR            | RPLIDAR A1 (12 m)        | Lidar-Umfeldmodell             |
| IMU              | MPU6050 (ca. 49 Hz)      | Beschleunigungssensor ESP      |
| Batterie         | Samsung 3S 11,1 V        | HV-Batterie (skaliert)         |
| Batteriemonitor  | INA260                   | BMS (Batterie-Management)      |
| KI-Beschleuniger | Hailo-8L (13 TOPS)       | Edge-KI-Chip (Mobileye)        |
| Kamera           | IMX296 Global Shutter    | ADAS-Frontkamera               |
| Servos           | MG996R via PCA9685       | Lenkstellmotor                 |
| Audio            | MAX98357A + Lautsprecher | Lautsprecher (HMI)             |
| Mikrofon         | ReSpeaker Mic Array v2.0 | Mikrofon (Sprachsteuerung)     |
| CAN-Bus          | MCP2515, SN65HVD230      | Kfz-CAN-Bus (ISO 11898)        |

Raddurchmesser: 65,67 mm · Spurbreite: 178,0 mm · PID: Kp=0,4 Ki=0,1 Kd=0,0

## Validierungsergebnisse (Kfz: Pruefstandergebnisse)

Fahrversuche und Phasentests vom Maerz 2026, CAN-Baseline vom 02.09.2026, jeweils mit ROS 2 Humble und Firmware 4.0.0/3.0.0. Mit dem aktuellen Stand (Jazzy, Firmware 4.2.0/3.2.0) sind sie nicht wiederholt:

| Messung                  | Ergebnis                                 | Kfz-Pendant            | Status |
|--------------------------|------------------------------------------|------------------------|--------|
| PID-Regelfrequenz        | 50 Hz, Jitter < 2 ms                     | ECU-Zykluszeit         | PASS   |
| Geradeausfahrt mit IMU   | 2,1 cm Drift, 0,06° Heading              | Spurhaltung (LKA)      | PASS   |
| Rotation 360°            | 1,88° Fehler                             | Lenkwinkelkalibrierung | PASS   |
| Cliff-Bremsweg           | 1,0 cm                                   | Bremsweg bei v_max     | PASS   |
| LiDAR-Scanrate           | 7,7 Hz                                   | Lidar-Scanrate         | PASS   |
| Datenverlust micro-ROS   | < 0,1 %                                  | Botschaftsverlust      | PASS   |
| Hailo-8L Inferenz        | 34 ms                                    | ADAS-Latenz            | PASS   |
| ArUco-Docking            | 100 %, 0,73 cm Versatz                   | Einparkquote (APA)     | PASS   |
| Pfadfolgefehler (ATE)    | MAE 0,16 m / RMSE 0,19 m (T3.1)          | Fahrdynamik-Pruefstand | PASS   |
| CAN-Bus (K0-Baseline)    | 193 Frames/s, 11/12 IDs, 0,46 % Verlust  | CAN-Frameverlust       | PASS   |

Messprotokolle: `planung/messprotokoll_phase*.md`, Regressionsschwellen: `planung/baseline_k0_referenzwerte.md`.

Stoppfaelle mit dem aktuellen Stand (ROS 2 Jazzy, Firmware 4.2.0/3.2.0, 25.12.2026, aufgebockt mit drehenden Raedern, Zeit bis Motor-PWM 0):

| Ausloeser                               | Gemessen (hoechster Wert) | Grenze im Test | Status |
|-----------------------------------------|---------------------------|----------------|--------|
| Kante ueber CAN                         | 48 ms                     | 130 ms         | PASS   |
| Sensor-Knoten faellt aus                | 278 ms                    | 330 ms         | PASS   |
| Batteriesperre unter 9,5 V              | 98 ms                     | 130 ms         | PASS   |
| Fahrbefehl endet (Firmware-Stopp)       | 521 ms                    | 700 ms         | PASS   |
| `docker stop` waehrend der Fahrt        | 80 ms                     | 150 ms         | PASS   |

Ablauf und Protokoll: `planung/testanleitung_pr1_100hz.md`.

- Cliff-Latenz des Sicherheitsknotens (26.12.2026, aufgebockt, 3 Laeufe): hoechstens 1,9 ms, Grenze 50 ms. Gemessen auf dem Pi 5 vom Empfang von `/cliff` bis zum Null-Sollwert auf `/cmd_vel`, nicht bis zum Motorstillstand (`planung/messprotokoll_phase1_phase2.md`).
- Die Stoppzeiten sind obere Schranken, weil der Fahrkern die Motor-PWM nur alle 100 ms meldet. Der Wert fuer das Ende des Fahrbefehls entstand mit der direkten Vorversion der Firmware (`6b39d14`). Fahrversuche auf dem Boden stehen mit dieser Firmware aus.
- Offener Befund: Der CAN-Controller MCP2515 am Pi 5 verliert Frames im Burst (Empfangsueberlauf, bis 27 % auf 0x200 in `validation/P-CAN2/`).

## Architekturvergleich AMR vs. Kfz

| Architekturprinzip        | AMR (Option C)                             | Kfz mit Funktionen ab SAE Level 3    |
|---------------------------|--------------------------------------------|--------------------------------------|
| Redundante Kommunikation  | UART (micro-ROS) + CAN (Telemetrie, Stopp) | CAN + CAN FD + Ethernet + FlexRay    |
| Gestaffelte Sicherheit    | 6 Ebenen, CAN-Notstopp ohne Pi 5           | ASIL A–D (ISO 26262), Safety-MCU     |
| Compute-Schichttrennung   | MCU (Echtzeit) + Pi 5 (KI/Nav)             | Zone-ECU + Central Compute + GPU/NPU |
| Deterministische Regelung | FreeRTOS Dual-Core, 50 Hz PID              | AUTOSAR Classic (OSEK/VDX), 1–10 ms  |

**Systematische Luecken zum Kfz:** Kein ASIL-Nachweis (ISO 26262), kein Fail-operational (nur Fail-safe), kein CAN-Fahrbefehlspfad, keine Zugangskontrolle fuer Benutzeroberflaeche und ROS-2-Kommunikation, keine Radar-Fusion (nur Ultraschall+LiDAR+Kamera), kein AUTOSAR-konformes BSW, keine HW-Diversitaet (2x gleiche MCU), keine V2X-Kommunikation.

## Projektstand

Stand 25.12.2026. Versionen und Testnachweise im Einzelnen: `docs/reference/hardware-software.md`.

- **Hardware:** verbaut wie in der Tabelle oben, ohne BMS.
- **ROS 2:** Jazzy im Container seit 20.12.2026 (Nav2 1.3.14, SLAM Toolbox 2.8.5).
- **Firmware:** Drive-Knoten 4.2.0 und Sensor-Knoten 3.2.0, geflasht am 25.12.2026: 100-Hz-Grundtakt, gepruefte I2C-Zugriffe, Unterspannungssperre (`docs/firmware/freertos.md`). Aufgebockt abgenommen.
- **CAN:** Telemetrie und Stopp ueber CAN laufen. Die Signaldatenbank `hardware/can-bus/amr_vehicle.dbc` wird per CI geprueft.
- **Referenzaufnahmen:** Entwicklungsumgebung ohne Roboter und `bag_check` liegen vor (`docs/ros2/referenz-bags.md`).
- **Nicht wiederholt mit dem aktuellen Stand:** Fahrversuche auf dem Boden, Navigation, Docking.

## Sicherheitshinweise

Der AMR ist eine Lernplattform und kein sicherheitsbewertetes Produkt.

- **Aktorik-Tests:** `motor_test`, `pid_tuning` und `encoder_test` nur aufgebockt mit freien Raedern ausfuehren. Fahrversuche nur auf einer definierten Flaeche mit Auffangsicherung an Kanten.
- **Netz:** Benutzeroberflaeche (WebSocket, MJPEG) und ROS-2-Kommunikation (DDS) haben keine Anmeldung. Jeder Teilnehmer im selben Netz kann Fahrbefehle senden. Den Roboter nur in einem vertrauenswuerdigen, abgeschotteten Netz betreiben.
- **Sicherheitslogik:** `use_cliff_safety:=False` schaltet sie ab. Nav2 und Benutzeroberflaeche publizieren dann direkt auf `/cmd_vel`.
- **Referenzaufnahmen:** Bags enthalten Fahrbefehle. Abspielen nur im isolierten dev-Container (siehe [Entwicklung ohne Roboter](#entwicklung-ohne-roboter)).
- **API-Schluessel:** Nur in `amr/docker/.env` (per `.gitignore` ausgeschlossen) oder in der Shell-Umgebung ablegen, nie im Repository.

## Schnellstart

### Voraussetzungen

- Raspberry Pi 5 (Debian Trixie) mit Docker und docker-compose
- PlatformIO CLI (MCU-Firmware)
- Node.js 20+ (Dashboard)
- mkcert (HTTPS-Zertifikate fuer Dashboard)
- Optional `GEMINI_API_KEY`: fuer die Gemini-Szenenanalyse (`use_vision`) und Gemini Audio-STT (`use_voice`). Hailo-Runner, Sprachausgabe (gTTS) und Whisper-Fallback kommen ohne Schluessel aus.

Alle Befehle gelten relativ zum Wurzelverzeichnis des Repositorys.

### 1. MCU-Firmware flashen

```bash
# Drive-Knoten (Kfz: Motorsteuergeraet)
(cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor)

# Sensor-Knoten (Kfz: Sensorsteuergeraet)
(cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor)
```

> **Wichtig:** Immer `-e <environment>` angeben! Ohne `-e` werden alle Environments geflasht.
> Erster Build: ~15 Min (micro-ROS aus Source). Folgebuilds gecached.

### 2. ROS 2-Container bauen und starten

```bash
cd amr/docker/
sudo bash host_setup.sh          # Einmalig: udev, Gruppen, Kamera
docker compose build              # Image bauen (~15-20 Min)
./run.sh colcon build --packages-select my_bot --symlink-install
./run.sh ros2 launch my_bot full_stack.launch.py
```

`run.sh` startet den Container bei Bedarf, aktualisiert die seriellen Symlinks `/dev/amr_drive` und `/dev/amr_sensor` und gibt belegte Ports frei. SLAM, Nav2, Sensor-Knoten und Cliff-Safety sind per Default aktiv. Der Start aktiviert den LiDAR-Motor und die micro-ROS-Agents; ab dann nimmt der Fahrkern Fahrbefehle an.

### 3. Vollstart mit allen Teilsystemen (vier Terminals)

```bash
# T1: Beide ESP32-S3 per DTR/RTS zuruecksetzen (vor dem Stackstart)
ls /dev/amr_*
python3 -c "import serial,time; [exec('s=serial.Serial(p,921600);s.dtr=False;s.rts=True;time.sleep(0.1);s.dtr=True;s.rts=False;time.sleep(0.05);s.dtr=False;s.close()') for p in ['/dev/amr_drive','/dev/amr_sensor']]"

# T2: Gesamtstack im Container
cd amr/docker
./run.sh ros2 launch my_bot full_stack.launch.py \
    use_dashboard:=True use_camera:=True use_vision:=True \
    use_audio:=True use_respeaker:=True use_tts:=True use_voice:=True

# T3: Hailo-8L Vision auf dem Host (Python 3.13, nicht im Container)
python3 amr/scripts/host_hailo_runner.py

# T4: Dashboard (Vite-Dev-Server, https://amr.local:5173)
cd dashboard
npm install && npm run dev
```

- **T1** ist noetig, weil die ESP32-S3 nach Verlust der Agent-Verbindung nicht selbst neu verbinden. Bleibt ein Knoten nach dem Start stumm, den Reset wiederholen.
- **T3:** Ohne diesen Prozess wartet `hailo_udp_receiver_node` dauerhaft.
- **T4:** Ohne mkcert-Zertifikate (`dashboard/amr.local+5*.pem`) bricht Vite ab.

Nur Dashboard ohne Vision und Sprache: T2 mit `use_dashboard:=True`, dazu T4.

Nuetzliche Varianten (in `amr/docker/`):

```bash
# Nur SLAM, ohne Navigation
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=false

# Sprachsteuerung offline (faster-whisper statt Gemini Audio-STT)
./run.sh ros2 run my_bot voice_command_node --ros-args -p use_gemini_stt:=false

# Zweites Terminal im laufenden Container
./run.sh exec bash
```

`use_gemini_stt` ist ein Knotenparameter (Default `True`), kein Launch-Argument. Im Gesamtstack laeuft die Sprachsteuerung also mit Gemini Audio-STT und faellt ohne API-Schluessel automatisch auf Whisper zurueck.

### 4. System verifizieren

```bash
cd amr/docker/
./verify.sh
```

### Entwicklung ohne Roboter

`amr/docker/docker-compose.dev.yml` startet dasselbe Image ohne Geraete und ohne API-Schluessel, im Bridge-Netz mit `ROS_DOMAIN_ID=42` und `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`. Der Container dient dem Paketbau und der Wiedergabe von Referenzaufnahmen auf einem Entwicklungsrechner (arm64 oder x86_64). Auf dem Pi wird er nur mit `up -d --no-build` gestartet. Bedienung: `amr/docker/README.md`, Abschnitt "Entwicklung ohne Roboter".

## Launch-Argumente

```bash
./run.sh ros2 launch my_bot full_stack.launch.py [use_<name>:=True/False]
```

| Argument           | Default | Kfz-Pendant                          |
|--------------------|---------|--------------------------------------|
| `use_slam`         | True    | HD-Karte (Kartierung)                |
| `use_nav`          | True    | Routenplanung (Navigation)           |
| `use_rviz`         | False   | Diagnose-Display                     |
| `use_sensors`      | True    | Sensorsteuergeraet                   |
| `use_cliff_safety` | True    | Notbremssystem (AEB)                 |
| `use_camera`       | False   | Frontkamera                          |
| `use_dashboard`    | False   | Kombiinstrument                      |
| `use_vision`       | False   | ADAS-Objekterkennung                 |
| `use_audio`        | False   | Audio-Feedback (HMI)                 |
| `use_can`          | False   | CAN-Telemetrie (parallel)            |
| `use_tts`          | False   | Sprachausgabe (TTS)                  |
| `use_respeaker`    | False   | Richtungsmikrofon (DoA)              |
| `use_voice`        | False   | Sprachsteuerung (Gemini/Whisper STT) |

## Projektstruktur

```
amr-projekt/
├── amr/                            Fahrkern (Kfz: Antriebsstrang + ECUs)
│   ├── mcu_firmware/
│   │   ├── drive_node/             ECM: Antrieb, PID, Odometrie, LED
│   │   └── sensor_node/            ESC: IMU, Batterie, Cliff, Servo
│   ├── pi5/ros2_ws/src/my_bot/     ADAS-Zentralrechner (Launch, Config)
│   ├── docker/                     Dockerfile, Compose (Pi und dev), run.sh, verify.sh
│   └── scripts/                    Validierung, Runtime-Knoten, Host-Werkzeuge
├── dashboard/                      Kombiinstrument (React/Vite/TypeScript)
├── docs/                           MkDocs-Quellen, Architektur, Anforderungen
│   └── plan/                       Planungsunterlagen und Berichte (nicht auf der Website)
├── hardware/                       Spezifikationen, Akku, CAN-Bus mit DBC
├── planung/                        Roadmap, Testanleitungen, Messprotokolle
├── projektarbeit/                  Projektarbeit (Markdown + LaTeX)
├── validation/                     Messdaten und Auswertungen (P-CAN2, P-AD1, PR1)
├── tests/                          pytest und GoogleTest auf dem Host (CAN, bag_check, Sicherheitslogik, Firmware)
├── scripts/                        Wartung, CAN-Codegenerator, Sync
├── sources/                        Literatur-Kernaussagen
├── suche/                          Literaturrecherche
└── transfer/                       Eingangsordner fuer Arbeitsauftraege
```

Detaillierte Entwicklerdokumentation in `CLAUDE.md` (Root), `amr/CLAUDE.md`, `amr/mcu_firmware/CLAUDE.md` und `dashboard/CLAUDE.md`.

## Linting, Tests und CI

```bash
# Python, C und C++ lokal pruefen und testen (Uebersicht: make)
make all

# Python
ruff check amr/                    # Lint (Zeilenlaenge 100, Python 3.12)
ruff format --check amr/           # Format
mypy --config-file mypy.ini        # Type-Check

# C++ (Firmware)
clang-format --dry-run --Werror amr/mcu_firmware/common/*.hpp \
  amr/mcu_firmware/drive_node/src/*.cpp \
  amr/mcu_firmware/drive_node/include/*.hpp \
  amr/mcu_firmware/sensor_node/src/*.cpp \
  amr/mcu_firmware/sensor_node/include/*.hpp

# Dashboard
(cd dashboard && npm run lint)

# Host-Tests ohne Hardware (CAN-DBC, bag_check, Sicherheitslogik, Firmware)
.venv/bin/python -m pytest tests/

# Alles
pre-commit run --all-files
```

Einmalig: `python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/pre-commit install`

GitHub Actions: `can-dbc-check.yml` fuehrt alle Host-Tests bei Aenderungen an DBC, Generator, Tests, Anforderungsliste L1, Phasenplan, Verzahnungsdokument oder den Zeitkonstanten der Firmware (`config_drive.h`, `ros_topics.hpp`) aus; `deploy-docs.yml` baut die Online-Dokumentation bei Aenderungen in `docs/` oder `mkdocs.yml`.

Die uebrige Validierung erfolgt experimentell ueber ROS-2-Testknoten auf dem Pi 5 (`planung/testanleitung_phase*.md`).

## Dokumentation

| Dokument                                | Inhalt                                          |
|-----------------------------------------|-------------------------------------------------|
| `docs/architecture.md`                  | Systemarchitektur, Dreischicht-Modell           |
| `docs/reference/hardware-software.md`   | Ist-Stand: Hardware, Versionen, Testnachweise   |
| `docs/anforderungsliste-L1.md`          | Anforderungen nach VDI 2206 mit Kfz-Analogie    |
| `docs/ros2_system.md`                   | Topics, TF-Baum, QoS-Konfiguration              |
| `docs/ros2/referenz-bags.md`            | Referenzaufnahmen (rosbag2) und `bag_check`     |
| `docs/firmware.md`                      | MCU-Firmware, Dual-Core, micro-ROS              |
| `docs/robot_parameters.md`              | Kinematik, PID, PWM, Timing                     |
| `docs/dashboard.md`                     | WebSocket-Protokoll, MJPEG-Server               |
| `docs/vision_pipeline.md`               | Hailo/Gemini Vision-Pipeline                    |
| `docs/serial_port_management.md`        | udev-Regeln fuer die ESP32-S3-Zuordnung         |
| `docs/build_and_deploy.md`              | Build- und Deployment-Prozesse                  |
| `docs/validation.md`                    | Validierungskonzept (V-Modell)                  |
| `hardware/can-bus/amr_vehicle.dbc`      | CAN-Signaldatenbank                             |
| `planung/baseline_k0_referenzwerte.md`  | Referenzwerte und Regressionsschwellen (K0)     |
| `planung/testanleitung_pr1_100hz.md`    | Abnahme der 100-Hz-Firmware, Stoppzeiten        |
| `planung/benutzerhandbuch.md`           | Einrichtung und Betrieb                         |

## Entwicklungs-Workflow

```
Pi5 (Entwicklung)              GitHub                    Mac/MacBook
─────────────────              ──────                    ───────────
Code editieren
  ↓
push-to-github.sh ──────────▶ main aktuell
                                                        git pull
Medien aufnehmen
  ↓
sync_to_mac.sh all ────────────────────────────────────▶ Medien-Archiv
```

```bash
./scripts/sync/push-to-github.sh "feat: Beschreibung"   # Code → GitHub
./scripts/sync/sync_to_mac.sh all                        # Medien → Mac(s)
./scripts/sync/sync_from_mac.sh mac                      # Medien ← Mac
```

`push-to-github.sh` nimmt mit `git add -A` alle Aenderungen auf. Weil das Repository oeffentlich ist, vorher `git status` pruefen: Schluessel, Zugangsdaten und lokale Berichte duerfen nicht in den Commit.

## Online-Dokumentation

Die vollstaendige Projektdokumentation ist unter
**[unger-robotics.github.io/amr-projekt](https://unger-robotics.github.io/amr-projekt/)**
verfuegbar.

## Lizenz

MIT — siehe [LICENSE](amr/LICENSE)

Copyright (c) 2025–2026 unger-robotics
