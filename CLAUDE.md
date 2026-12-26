# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projektziel

Projektarbeit nach VDI 2206: Autonomer Mobiler Roboter (AMR / Autonomous Mobile Robot) als skaliertes Modell eines autonomen Fahrzeugs (Kfz). Lernplattform fuer autonomes Fahren.

Kurzarchitektur:
- Raspberry Pi 5 als ROS2-, SLAM-, Navigation- und Integrationsrechner
- XIAO ESP32-S3 Drive-Node fuer Antrieb, PID, Odometrie und LED
- XIAO ESP32-S3 Sensor-Node fuer Ultraschall, Cliff, IMU, Batterie und Servo
- Verbindung zwischen Pi 5 und MCU-Knoten ueber micro-ROS/UART; CAN-Bus parallel fuer Telemetrie und Notstopp-Direktpfad (kein CAN-Fahrbefehlspfad, siehe Architektur)

## Arbeitsregeln

- Sprache: Deutsch im wissenschaftlich-technischen Stil
- In Markdown-Dateien keine UTF-8-Umlaute, sondern ae, oe, ue, ss (gilt fuer Git-Markdown; in LaTeX-/Pandoc-Quelltexten der Projektarbeit sind UTF-8-Umlaute zulaessig)
- ESP32-S3-Zuordnung per udev: Ablauf in docs/serial_port_management.md; die Seriennummern liest `amr/scripts/udev_setup.sh` selbst aus (lokal in `/etc/udev/rules.d/99-amr-mcu.rules`, nicht im Repository)
- Terminologie konsistent beibehalten
- Keine Annahmen ueber ungelesene Dateien, Messwerte oder Hardware-Zustaende treffen
- Kleine, pruefbare Aenderungen bevorzugen
- Folgen fuer Architektur, Schnittstellen und Sicherheit explizit beachten

## Oeffentliches Repository

Das Repository ist auf GitHub oeffentlich, `docs/` erscheint zusaetzlich auf GitHub Pages. Was einmal gepusht ist, bleibt ueber Historie, Forks und Caches abrufbar, auch nach dem Loeschen.

- Nie committen: API-Schluessel, Tokens, Passwoerter, private IP-Adressen, WLAN-SSIDs, Host- und Benutzernamen der Arbeitsrechner, Geraeteseriennummern und MAC-Adressen, Standort- und Personendaten, Beleg- und Zahlungsnummern
- Schluessel nur in `amr/docker/.env` (per `.gitignore` ausgeschlossen) oder in der Shell-Umgebung ablegen; im Code nur ueber Umgebungsvariablen lesen; in Ausgaben hoechstens die letzten vier Zeichen zeigen
- In Doku und Beispielen Platzhalter verwenden (`<pi-ip>`, `<ssid>`, `<user>`), Hostname `amr.local` ist zulaessig
- Lokale vertrauliche Dokumente (Sicherheits- und Auditberichte, Rechnungen und Belege) ueber `.gitignore` oder `.git/info/exclude` ausschliessen; offene Schwachstellen nicht im Detail in oeffentliche Dokumente schreiben, dort genuegen Betriebshinweise
- Die Kostenuebersicht `planung/kosten.md` ist oeffentlich: nur Bauteile, Mengen und Preise, keine Bestell-, Liefer- und Zahlungsdaten und keine Haendleranschriften
- Vor jedem Commit `git status` und `git diff --cached` pruefen; `scripts/sync/push-to-github.sh` nimmt mit `git add -A` alles auf

## Freigaberegeln fuer Hardwaretests

Diese Regeln gelten fuer alle Arbeiten am Projekt. Sie verhindern nicht nur
Software-Regressionen, sondern auch unbeabsichtigte reale Fahrzeugbewegung.

### Ohne Rueckfrage erlaubt (statisch oder passiv)

| Kategorie | Beispiele |
|---|---|
| Versionsstand | `git status`, `git diff`, `git log`, `git tag` |
| Software-Build | `colcon build`, `docker compose build`, `npm run build` |
| Firmware-Build **ohne** Upload | `pio run -e drive_node`, `pio run -e sensor_node` |
| Lint und Typpruefung | `ruff check`, `ruff format --check`, `mypy`, `clang-format --dry-run`, `npm run lint`, `npx tsc --noEmit`, `pre-commit run` |
| Statische Tests | `can_dbc_check` und andere Konsistenzpruefungen ohne Hardwarezugriff |
| Systempruefung | `./verify.sh`, `pre_flight_check.py` |
| Passive CAN-Diagnose | `candump can0`, `ip -details -statistics link show can0`, `can_validation_test`, `can_bus_load_test`, `baseline_snapshot` |
| Passive ROS-2-Diagnose | `ros2 topic list/hz/echo/info`, `ros2 node info`, `tf2_echo` |
| Dokumentation | `mkdocs build --strict`, `mkdocs serve` |

### Nur nach ausdruecklicher Freigabe

| Kategorie | Beispiele |
|---|---|
| Firmware flashen | `pio run -e <env> -t upload`, DTR/RTS-Reset-Skripte |
| Aktorik-Tests (Raeder drehen) | `motor_test`, `pid_tuning`, `encoder_test` |
| Fahrversuche | `straight_drive_test`, `rotation_test`, `kinematic_test`, `nav_test`, `nav_square_test`, `docking_test`, `cliff_latency_test` |
| Aktives CAN-Senden | `cansend`, `can_cmd_latency_test`, `can_failover_test`, jeder TX auf `can0` |
| Start des Gesamtstacks | `ros2 launch my_bot full_stack.launch.py` (aktiviert LiDAR-Motor und micro-ROS-Agents) |
| Jede reale Fahrzeugbewegung | auch manuelles Fahren ueber das Dashboard |

Die Freigabe wird je Testlauf eingeholt, nicht pauschal. Vor jedem Aktorik-Test
wird der Aufbau benannt: aufgebockt mit freien Raedern oder Fahrversuch auf
definierter Flaeche.

## Zentrale Begriffe

- Drive-Node (Fahrkern): ESP32-S3 fuer Motorregelung, Encoder, Odometrie, LED
- Sensor-Node (Sensor- und Sicherheitsbasis): ESP32-S3 fuer Sensorik, Batterie, IMU, Servo und Naeherungssensoren
- Pi 5: zentrale ROS2- und Docker-Laufzeit
- micro-ROS Agent: Serial-Bridge zwischen ROS2 und den ESP32-Knoten
- Dashboard (Bedien- und Leitstandsebene): Weboberflaeche fuer Telemetrie und Fernsteuerung

## Terminologie-Norm (aus planung/roadmap.md)

Normierte Begriffe in allen Dokumenten konsistent verwenden:
- Fahrkern, Sensor- und Sicherheitsbasis, Lokalisierung und Kartierung (nicht Komma!)
- Navigation, Bedien- und Leitstandsebene (nicht "Navigations- und Leitstandsebene")
- Sprachschnittstelle, Sicherheitslogik, Freigabelogik, Missionskommando, Intent
- Benutzeroberflaeche (nicht "Frontend", "UI", "Web-UI")
- Knoten (nicht "Node" im deutschen Fliesstext)
- Projektfrage (nicht "Forschungsfrage"), Kuerzel PF1, PF2, PF3 (nicht FF1-FF3)
- Drei Ebenen: A (Fahrkern), B (Bedien- und Leitstandsebene), C (Intelligente Interaktion)

## Architektur (Big Picture)

```
[Drive-Node ESP32-S3] --micro-ROS/UART 921600--> [Raspberry Pi 5 (Docker: ROS 2 Jazzy)]
  Antrieb, PID, Odometrie, LED                     Nav2, SLAM Toolbox, micro-ROS Agents

[Sensor-Node ESP32-S3] --micro-ROS/UART 921600--> [Pi 5] --WebSocket/MJPEG--> [Dashboard (React)]
  IMU, Ultraschall, Cliff, Batterie, Servo

[Beide ESP32-S3] --CAN-Bus 1 Mbit/s (optional)--> can_bridge_node im Container
[Sensor-Node] --CAN 0x120 Kante, 0x141 Batterieabschaltung--> [Drive-Node] (ohne Pi 5)
```

- MCU Dual-Core: Core 0 = micro-ROS Executor, Core 1 = Echtzeit-Datenerfassung + CAN
- Stopp-Pfade (Ist-Stand): (1) `cliff_safety_node` auf dem Pi 5 ueber micro-ROS, (2) CAN-Direktpfad Sensor-Node → Drive-Node (0x120 Kante, 0x141 Batterieabschaltung), (3) Firmware-Stopp bei > 500 ms ohne `/cmd_vel` (tv=0, tw=0). Pfade 2 und 3 brauchen den Pi 5 nicht
- Fahrbefehle laufen nur ueber micro-ROS. Einen CAN-Fahrbefehlspfad mit Arbitrierung micro-ROS → CAN → Stopp gibt es noch nicht (OP-08 in `docs/anforderungsliste-L1.md`, geplant K5/SIA-11). Doku nicht als umgesetzt darstellen
- `full_stack.launch.py` orchestriert alle ROS2-Nodes (micro-ROS Agents, SLAM, Nav2, Dashboard, Vision)
- Vision-Pipeline: Host-seitiger Hailo-8L Runner (HTTPS MJPEG) → UDP → Docker-Receiver → Gemini Cloud mit Sensorfusion (Ultraschall + LiDAR, optional, Frische-Pruefung 5 s)
- Vision-Toggle: Dashboard AI-Schalter steuert Broadcast-Gate in Bridge + `/vision/enable` Topic fuer TTS
- Skripte in `amr/scripts/` werden als Symlinks in `my_bot/my_bot/` referenziert und via `setup.py` entry_points installiert

## Launch-Argumente (full_stack.launch.py)

Haeufig genutzte Toggles (`use_<name>:=True/False`):

| Argument | Default | Funktion |
|---|---|---|
| `use_slam` | True | SLAM Toolbox (Kartierung) |
| `use_nav` | True | Nav2 (Navigation) |
| `use_rviz` | False | RViz2 (Visualisierung, erfordert X11) |
| `use_sensors` | True | Sensor-Node micro-ROS Agent |
| `use_cliff_safety` | True | Cliff + Ultraschall Sicherheitslogik |
| `use_camera` | False | v4l2 Kamera-Knoten |
| `use_dashboard` | False | WebSocket/MJPEG Bridge |
| `use_vision` | False | Hailo UDP Receiver + Gemini (Sensorfusion) |
| `use_audio` | False | Audio-Feedback-Knoten |
| `use_can` | False | CAN-Bus Bridge |
| `use_tts` | False | TTS-Sprachausgabe (Gemini-Semantik) |
| `use_respeaker` | False | ReSpeaker DoA |
| `use_voice` | False | Sprachsteuerung (Gemini Audio-STT / faster-whisper Fallback) |

Beispiel: `./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=false use_dashboard:=True use_rviz:=False`

## Feste Architekturregeln

- Die MCU-Firmware besteht aus zwei getrennten PlatformIO-Projekten
- Drive-Knoten und Sensor-Knoten werden getrennt gebaut, geflasht und betrieben
- ROS 2 Jazzy laeuft auf dem Pi 5 im Docker-Container (einzige Distribution seit 20.12.2026; Humble entfernt, letzter Humble-Stand Commit `b45ada5`)
- Die serielle Kommunikation erfolgt ueber getrennte Pfade pro Knoten
- Dashboard, Kamera, Vision (AI-Toggle), Audio und ReSpeaker sind optionale Teilsysteme
- Cliff-Safety-Node multiplext /cmd_vel: blockiert bei Cliff (alle Richtungen) ODER Ultraschall < 100 mm ODER `/cliff` bzw. `/range/front` aelter als 0,5 s (beides nur Vorwaertsfahrt; Rueckwaerts und Drehung bleiben erlaubt). Mit `use_sensors:=False` bleibt die Vorwaertsfahrt daher gesperrt. `/nav_cmd_vel` gilt ausserdem nur bei aktivem Navigationsziel (VZ-20) und laufender Rueckmeldung des Navigators (hoechstens 0,5 s alt, VZ-21): Testprogramme ohne Nav2-Ziel senden auf `/dashboard_cmd_vel`
- Dashboard-Entwicklung erfordert zwei Prozesse: `use_dashboard:=True` im Launch UND `cd dashboard && npm run dev` (HTTPS via mkcert)
- Lange Tabellen, Parameterlisten und Betriebsprozeduren nicht in diese Datei duplizieren

## Neues ROS2-Skript hinzufuegen

Das Symlink-Pattern erfordert vier Schritte:

1. Skript anlegen: `amr/scripts/<name>.py`
2. Symlink erzeugen: `cd amr/pi5/ros2_ws/src/my_bot/my_bot && ln -s ../../../../../scripts/<name>.py`
3. Entry-Point in `setup.py` ergaenzen: `'<name> = my_bot.<name>:main'`
4. Rebuild: `cd amr/docker && ./run.sh colcon build --packages-select my_bot --symlink-install`

**Import-Pattern fuer `amr_utils`:** Bei `ros2 run` liegt das Modul unter dem Paket-Namespace. Daher immer den try/except-Fallback verwenden:

```python
try:
    from amr_utils import quaternion_to_yaw
except ImportError:
    from my_bot.amr_utils import quaternion_to_yaw
```

**Beenden:** In `main()` `rclpy.try_shutdown()` statt `rclpy.shutdown()` (der rclpy-Signalhandler hat den Kontext nach Strg+C schon beendet) und `ExternalShutdownException` mit abfangen. Knoten, die beim Beenden einen Stopp auf `/cmd_vel` senden, initialisieren mit `SignalHandlerOptions.NO` und setzen SIGINT/SIGTERM auf `signal.default_int_handler` (Vorbild `dashboard_bridge.py`), sonst scheitert der Stopp am geschlossenen Kontext. Startet `full_stack.launch.py` einen solchen Knoten, behandelt er auch SIGHUP: Faellt launch am Terminal weg, sendet der Kernel es an alle, den Rest beendet `launch_guard`.

## Voraussetzungen

- Raspberry Pi 5 (Debian Trixie) mit Docker und docker-compose
- PlatformIO CLI (MCU-Firmware)
- Node.js 20+ (Dashboard)
- mkcert (HTTPS-Zertifikate fuer Dashboard)
- Optional `GEMINI_API_KEY` (Gemini-Szenenanalyse in `use_vision`, Gemini Audio-STT in `use_voice`); Hailo-Runner und TTS (gTTS) brauchen keinen Schluessel

## Build-Befehle

### MCU Firmware (PlatformIO, zwei getrennte Projekte)

**Wichtig:** Beim Upload immer `-e <environment>` angeben! `pio run -t upload` ohne `-e` flasht ALLE Environments — das letzte ueberschreibt die vorherigen.

```bash
# Drive-Node (Antrieb, PID, Odometrie, LED):
cd amr/mcu_firmware/drive_node && pio run -e drive_node                      # Kompilieren
cd amr/mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor # Upload + Monitor
cd amr/mcu_firmware/drive_node && pio run -e led_test -t upload -t monitor   # LED/MOSFET-Diagnose

# Sensor-Node (Ultraschall, Cliff, IMU, Batterie, Servo):
cd amr/mcu_firmware/sensor_node && pio run -e sensor_node                      # Kompilieren
cd amr/mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor # Upload + Monitor
cd amr/mcu_firmware/sensor_node && pio run -e servo_test -t upload -t monitor  # Servo-Kalibrierung
```

Erster Build pro Knoten: ~15 Min (micro-ROS aus Source). Folgebuilds gecached.

### ROS2 (Docker auf Pi 5)

```bash
cd amr/docker/
sudo bash host_setup.sh                     # Einmalig: udev, Gruppen, Kamera-Bridge
docker compose build                        # Image bauen (~15-20 Min)
./run.sh colcon build --packages-select my_bot --symlink-install
./run.sh ros2 launch my_bot full_stack.launch.py                    # Full-Stack
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=false     # Nur SLAM
./run.sh exec bash                          # Zweites Terminal im Container
./verify.sh                                 # Gesamttest (Packages, Devices, Build)
```

**run.sh-Verhalten:** `run.sh` ist der zentrale Container-Wrapper. Bei jedem Aufruf:
- Startet den Container via `docker compose up -d` falls nicht laufend
- Aktualisiert serielle Symlinks (`/dev/amr_drive`, `/dev/amr_sensor`) im Container (Host-udev greift im Container nicht)
- Gibt Ports 5173, 5174, 8082, 9090 frei falls belegt
- Prueft `camera-v4l2-bridge.service` bei `use_camera:=True`

Nach ESP32-Flash muessen Symlinks aktualisiert werden — naechster `./run.sh`-Aufruf erledigt das automatisch.

**Docker Named Volumes:** Build-Artefakte (`jazzy_build`, `jazzy_install`, `jazzy_log`) sind persistente Docker Volumes. Colcon-Rebuilds sind dadurch ueber Container-Neustarts hinweg gecached.

### Dashboard (React + Vite + TypeScript + Tailwind)

```bash
cd dashboard/
npm install && npm run dev     # Entwicklung (https://amr.local:5173)
npm run build                  # Produktion (tsc + vite build)
npm run lint                   # ESLint
npx tsc --noEmit               # TypeScript Type-Check (ohne Build)
```

HTTPS via mkcert-Zertifikate (`amr.local+5.pem` / `amr.local+5-key.pem` in `dashboard/`).
WebSocket-Server (`wss://`, Port 9090) und MJPEG-Server (`https://`, Port 8082) nutzen
dieselben Zertifikate via Volume-Mount (`/dashboard:ro` im Container). Ohne Zertifikate:
Backend (dashboard_bridge.py) faellt auf HTTP/WS zurueck; Vite-Frontend erfordert Zertifikate (crasht ohne).

### Vollstart (alle Subsysteme, vier Terminals)

```bash
# T1: Reset beider ESP32-S3 via DTR/RTS, dann Geraete pruefen
lsusb
ls /dev/ttyACM* /dev/ttyUSB* /dev/amr_*
cd ~/amr-projekt
python3 -c "import serial,time;[exec('s=serial.Serial(p,921600);s.dtr=False;s.rts=True;time.sleep(0.1);s.dtr=True;s.rts=False;time.sleep(0.05);s.dtr=False;s.close()') for p in ['/dev/amr_drive','/dev/amr_sensor']]"

# T2: Full-Stack Launch mit allen Subsystemen
cd ~/amr-projekt/amr/docker
./run.sh ros2 launch my_bot full_stack.launch.py use_dashboard:=True use_camera:=True use_vision:=True use_audio:=True use_respeaker:=True use_tts:=True use_voice:=True

# T3: Hailo-8L Vision auf dem Host (Python 3.13, ohne API-Schluessel)
cd ~/amr-projekt
python3 amr/scripts/host_hailo_runner.py

# T4: Vite-Dev-Server Dashboard
cd ~/amr-projekt/dashboard
npm run dev
```

T1 ist einmalig (Reset + Pruefung), T2-T4 sind langlebige Prozesse in separaten Terminals.

### LaTeX-Dokumente

```bash
cd projektarbeit/latex/ && make        # Projektarbeit PDF (2x pdflatex)
cd projektarbeit/latex/ && make once   # Schnelldurchlauf (1x)
cd hardware/latex/ && make             # Hardware-Spezifikation PDF (Quellen nur lokal, gitignored)
cd planung/vortrag/ && make            # Beamer-Vortrag PDF
```

### Linting

```bash
ruff check amr/                    # Python-Lint
ruff format --check amr/           # Python-Format
mypy --config-file mypy.ini        # Python Type-Check
clang-format --dry-run --Werror amr/mcu_firmware/drive_node/src/*.cpp amr/mcu_firmware/drive_node/include/*.hpp amr/mcu_firmware/sensor_node/src/*.cpp amr/mcu_firmware/sensor_node/include/*.hpp  # C++ Format
pre-commit run --all-files         # Alle Hooks (ruff, mypy, clang-format, eslint, trailing-whitespace)
```

Einmalig einrichten: `python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/pre-commit install`

### Tests und Validierung

Automatisierte Tests gibt es nur auf dem Host, ohne Hardware: `make all` prueft und testet Python, C und C++ (Uebersicht mit `make`, Einzelheiten in `docs/quality_checks.md`), `.venv/bin/python -m pytest tests/` nur Python. GitHub Actions fuehrt die Host-Tests bei Aenderungen an `hardware/can-bus/`, `scripts/can_*`, `tests/`, `docs/anforderungsliste-L1.md`, `docs/plan/phasenplan-v2.md`, `docs/plan/verzahnung-leitbuch-winner.md` oder an den Zeitkonstanten der Firmware (`config_drive.h`, `ros_topics.hpp`) aus (`.github/workflows/can-dbc-check.yml`); `./scripts/can_generate.sh` erzeugt C-Code und Signalkatalog aus der DBC.

Die uebrige Validierung erfolgt experimentell ueber ROS2-Testknoten auf dem Pi 5 (V-Modell-Phasenplan). Aktorik- und Fahrtests nur nach Freigabe (siehe Freigaberegeln):

```bash
cd amr/docker/
./run.sh ros2 run my_bot baseline_snapshot --mode can --duration 120 --name <name>  # Baseline (passiv)
./run.sh ros2 run my_bot bag_check /amr_bags/<JJJJMMTT_HHMM>_<szene>               # Referenzaufnahme pruefen
./run.sh ros2 run my_bot motor_test          # Motortest
./run.sh ros2 run my_bot encoder_test        # Encoder-Validierung
./run.sh ros2 run my_bot pid_tuning          # PID-Abstimmung
./run.sh ros2 run my_bot kinematic_test      # Kinematik-Validierung
./run.sh ros2 run my_bot imu_test            # IMU-Kalibrierung
./run.sh ros2 run my_bot sensor_test         # Sensor-Gesamttest
./run.sh ros2 run my_bot rotation_test       # Rotationstest (360°)
./run.sh ros2 run my_bot straight_drive_test # Geradeausfahrt-Test
./run.sh ros2 run my_bot rplidar_test        # LiDAR-Validierung
./run.sh ros2 run my_bot slam_validation     # SLAM-Validierung
./run.sh ros2 run my_bot nav_test            # Navigationstest
./run.sh ros2 run my_bot nav_square_test     # Quadratfahrt-Test
./run.sh ros2 run my_bot docking_test        # ArUco-Docking-Test
./run.sh ros2 run my_bot can_validation_test # CAN-Bus-Validierung
./run.sh ros2 run my_bot cliff_latency_test  # Cliff-Latenz-Messung
./run.sh ros2 run my_bot dashboard_latency_test # Dashboard-Latenz-Messung
```

Testprozeduren und erwartete Messwerte: `planung/testanleitung_phase*.md` und `planung/messprotokoll_phase*.md`

### Wartung und Abhaengigkeiten

```bash
# Projekt-Abhaengigkeiten aktualisieren (npm, pip, PlatformIO, Docker, ROS2-Image)
./scripts/update_dependencies.sh
```

Ein Wartungsskript fuer das Host-System gibt es nicht mehr (`rover_wartung.sh` entfernt). Host-Updates per `apt` nur ausserhalb von Messkampagnen einspielen und vorher pruefen, ob Hailo-Treiber und Kamera-Bridge zum neuen Kernel passen.

## Code-Style-Kurzreferenz

- **Python**: Zeilenlaenge 100, Python 3.12, Double Quotes, isort-Import-Sortierung (ruff.toml)
- **C++**: Zeilenlaenge 100, 4 Spaces, LLVM-basiert, Braces Attach, C++17 (.clang-format)
- **C++ Benennung** (.clang-tidy): `CamelCase` Klassen, `camelBack` Methoden/Funktionen, `lower_case` Variablen/Parameter
- **TypeScript**: ESLint Flat Config (neues Format, kein `.eslintrc`), React Hooks Plugin (dashboard/eslint.config.js). React 19, TypeScript 5.9, Vite 7, Tailwind CSS 4

## Relevante Projektpfade

- `amr/mcu_firmware/drive_node/` — ESP32-S3 Firmware Antrieb (eigene CLAUDE.md in `amr/mcu_firmware/`)
- `amr/mcu_firmware/sensor_node/` — ESP32-S3 Firmware Sensorik
- `amr/pi5/ros2_ws/src/my_bot/` — ROS2 ament_python-Paket (Launch, Knoten, Config)
- `amr/docker/` — Dockerfile, docker-compose.yml (Pi), docker-compose.dev.yml (ohne Roboter), run.sh, verify.sh
- `amr/scripts/` — Validierungsskripte, ROS2-Runtime-Knoten, Host-Only-Tools
- `scripts/` — update_dependencies.sh, CAN-Generator (`can_generate.sh`, `can_model.py`, `can_signalkatalog.py`), Sync-Skripte
- `docs/` — MkDocs-Quelldateien (Online-Doku) + Architektur-, Build-, System- und Validierungsdokumentation
- `docs/plan/` — Phasenplan K0–K10, Arbeitsplaene, Berichte (K7-V), Verzahnung mit dem Leitbuch Winner (`verzahnung-leitbuch-winner.md`, geprueft von `tests/test_verzahnung.py`)
- `dashboard/` — React/Vite Benutzeroberflaeche
- `projektarbeit/` — Projektarbeit (Markdown-Kapitel + LaTeX)
- `planung/vortrag/` — Beamer-Praesentationen
- `hardware/` — Hardware-Spezifikationen; `hardware/can-bus/amr_vehicle.dbc` ist die CAN-Signaldatenbank (Single Source of Truth). `hardware/latex/` und `hardware/kosten/` sind nur lokal (gitignored)
- `validation/` — Messdaten und Auswertungen je Pruefung (P-CAN2, P-AD1)
- `tests/` — pytest auf dem Host, C- und C++-Tests mit GoogleTest in `tests/gtest/` (Start ueber das `Makefile` im Projektstamm)
- `transfer/` — Eingangsordner fuer Auftraege; uebernommene Inhalte gehoeren nach `docs/plan/` bzw. `validation/`

Detaillierte CLAUDE.md fuer Teilbereiche: `amr/CLAUDE.md`, `amr/mcu_firmware/CLAUDE.md` und `dashboard/CLAUDE.md`.

## Typische Arbeitsreihenfolge

1. Aufgabenbereich identifizieren
2. Nur fachlich passende Dateien lesen
3. Betroffene Schnittstellen und Abhaengigkeiten bestimmen
4. Aenderung mit minimalem Umfang umsetzen
5. Build-, Start- oder Pruefpfad angeben
6. Auswirkungen auf Architektur, Topics, Parameter und Dokumentation benennen

## Python-Versionen

- **Container (ROS 2 Jazzy, Ubuntu 24.04):** Python 3.12 — alle ROS2-Nodes und Skripte in `amr/scripts/`. Pip-Pakete liegen in der venv `/opt/amr_venv` (`--system-site-packages`, PEP 668); `numpy<2` bleibt als Constraint (cv_bridge)
- **Host (Pi 5):** Python 3.13 — nur `host_hailo_runner.py` (Hailo SDK erfordert Host-Python)
- **Syntax-Einschraenkung:** ROS2-Code muss Python-3.12-kompatibel bleiben (keine Sprachmittel ab 3.13). `ruff.toml` und `mypy.ini` erzwingen `target-version = py312`

## Umgebungsvariablen

Alle Werte kommen aus der Host-Umgebung oder aus `amr/docker/.env` (gitignored) und werden ueber `docker-compose.yml` in den Container durchgereicht. Werte nie in versionierte Dateien schreiben (siehe Abschnitt "Oeffentliches Repository").

- `GEMINI_API_KEY`: Erforderlich fuer `gemini_semantic_node` (Szenenanalyse in `use_vision`); ohne Key bricht dieser Knoten mit Fehler ab, die Hailo-Detektion laeuft weiter. Optional fuer Gemini Audio-STT in `use_voice` (`use_gemini_stt:=True`); ohne Key faellt die Sprachsteuerung auf lokales faster-whisper zurueck. Nicht noetig fuer `host_hailo_runner.py` und `tts_speak_node` (gTTS, braucht Internet); ohne Key spricht TTS nur Kommando-Antworten von `/tts/speak`, keine Szenenanalyse
- `GEMINI_VISION_MODEL`, `GEMINI_VOICE_MODEL`, `GEMINI_MODEL`, `GEMINI_THINKING_BUDGET`, `GEMINI_REQUEST_INTERVAL`: optionale Modell- und Taktvorgaben (Default-Modell `gemini-2.5-flash`)
- `OPENWEATHER_API_KEY`, `AMR_LOCATION`: optional fuer Sprachbefehle zu Wetter und Standort; den Standort nur in `.env` setzen

## Bekannte Fallstricke

- **Cliff-Safety/Dashboard-Remapping**: Bei `use_cliff_safety:=True` UND `use_dashboard:=True` wird `/cmd_vel` der Dashboard-Bridge auf `/dashboard_cmd_vel` remapped — die Cliff-Safety-Node multiplext dann zwischen Dashboard- und Nav2-Befehlen. Bei `use_cliff_safety:=False` entfaellt das Remapping
- **micro-ROS kein Reconnect**: Verlust der Agent-Verbindung erfordert ESP32 Power-Cycle (kein automatisches Wiederverbinden). Serielle Symlinks nach Flash erst beim naechsten `./run.sh`-Aufruf aktualisiert
- **ESP32 Boot-Reihenfolge**: Sensor-Node braucht ggf. DTR/RTS-Reset NACH Container-Start, da `setup()` blockiert bis der micro-ROS Agent den Port geoeffnet hat. Wenn der Agent vor dem ESP32 startet, verbindet sich der ESP32 nicht automatisch. Die Reset-Sequenz muss mit `dtr=False` enden (`docs/serial_port_management.md`); bleibt DTR gesetzt, bootet der ESP32-S3 bei offenem Agent-Port nicht in die Firmware (kein CAN-Heartbeat 0x1F0)
- **MCU-Zeitabgleich**: Beide Knoten gleichen ihre Uhr alle 10 s mit dem Agenten ab (`amr::timing::time_sync_period_ms`, seit 20.12.2026). Vorher nur einmal in `setup()`: Die ESP32-Uhren drifteten gegen die Pi-Uhr (J4: 49 ms nach 17 min), die Nav2-Range-Layer wartete je Ultraschallwert bis zu 0,3 s auf TF, staute sich auf, und `controller_server` liess sich nur per SIGKILL beenden
- **TWAI CAN-Bus Interrupt**: `TWAI_GENERAL_CONFIG_DEFAULT` setzt `intr_flags = ESP_INTR_FLAG_LEVEL1`, der auf ESP32-S3 mit USB-CDC belegt sein kann. Fix: `g_config.intr_flags = 0` (automatische Auswahl). Ohne Fix crasht die Firmware mit `abort()` in `twai_driver_install`
- **Hailo-8L Device-Lock**: `host_hailo_runner.py` haelt `/dev/hailo0` exklusiv. Bei Absturz bleibt das Device gesperrt — vor Neustart `sudo fuser /dev/hailo0` pruefen und ggf. `sudo kill -9 <PID>`
- **run.sh ALSA-Sync**: `run.sh` synchronisiert `/dev/snd/*`-Geraete in den Container, da USB-Audio (ReSpeaker) nach Container-Start enumeriert werden kann. Audio-Device-Name fuer Voice: `plughw:CARD=ArrayUAC10,DEV=0` (hardcoded in Launch)
- **Dashboard-Zertifikate**: Ohne mkcert-Zertifikate (`amr.local+5.pem`) crasht `npm run dev` sofort — `vite.config.ts` liest sie synchron, kein Fallback
- **Vite ohne `--host 0.0.0.0`**: `amr.local` loest per mDNS zuerst auf IPv6 auf. `--host 0.0.0.0` bindet nur IPv4, Browser erreichen `https://amr.local:5173` dann ggf. nicht. `npm run dev` nutzt `host: true` aus `vite.config.ts` und lauscht auf IPv4 und IPv6
- **Mypy Moderate Mode**: `disallow_untyped_defs = false` — bestehender Code hat wenig Type-Hints. ROS2-Pakete sind in `mypy.ini` als `ignore_missing_imports` konfiguriert
- **ruff-Ausschluesse**: `amr/pi5/ros2_ws/src/my_bot/my_bot/` (Symlink-Verzeichnis), `dashboard/`, `build/`, `install/` sind in `ruff.toml` ausgeschlossen. Mehrere Skripte haben Per-File-Ignores
- **Host-Hailo-Runner**: `host_hailo_runner.py` MUSS auf dem Host laufen (nicht im Container) — sendet UDP an `127.0.0.1:5005`. Ohne laufenden Runner haengt `hailo_udp_receiver_node` wartend
- **Docker Micro-ROS aus Source**: Ein apt-Paket `ros-jazzy-micro-ros-agent` gibt es nicht (wie schon unter Humble); das Dockerfile baut den Agenten aus dem Zweig `jazzy` nach `/opt/microros_ws` und legt die Commits in `/opt/microros_ws/*_commit.txt` ab
- **Jazzy-Besonderheiten**: `rplidar_ros` 2.1.0 hat nur das Programm `rplidar_composition` und keinen Parameter `scan_frequency`; Nav2 startet ueber die eigene `launch/nav2_navigation.launch.py` ohne `collision_monitor`, `docking_server` und `route_server` (E-J4), der `velocity_smoother` publiziert direkt auf `/nav_cmd_vel` bzw. `/cmd_vel`. Firmware und Agent muessen dieselbe Distribution haben (`board_microros_distro = jazzy`); ein Mischbetrieb mit Humble-Firmware ist unzulaessig: `sensor_msgs/Range` hat unter Jazzy das Feld `variance`, `/range/front` einer Humble-Firmware ist nicht lesbar und der Ultraschall-Stopp faellt aus. SLAM Toolbox 2.8 ist ein Lifecycle-Knoten, `full_stack.launch.py` konfiguriert und aktiviert ihn. Referenzaufnahmen aus der Humble-Zeit mit `/range/front` kann `bag_check` unter Jazzy nicht lesen
- **Docker numpy<2 Pin**: cv_bridge (apt) ist gegen NumPy 1.x ABI kompiliert. Ohne `numpy<2` (pip-Constraint der venv) crasht cv_bridge mit `_ARRAY_API`-Fehler. `openwakeword==0.6.0` ist fixiert (neuere Versionen aendern Modell-API) und wird mit `--no-deps` installiert, weil `tflite-runtime` kein cp312-aarch64-Wheel hat
- **Gemini-Quota (Free-Tier)**: Die Kontingente (RPM, RPD) haengen vom Modell ab. Standard des `gemini_semantic_node` ist `gemini-2.5-flash`, `GEMINI_VISION_MODEL` (Host-Umgebung oder `amr/docker/.env`) waehlt ein anderes. Bei 8s-Intervall (~450 Req/h) kann das Tageslimit nach wenigen Stunden erreicht sein. Symptom: `429 RESOURCE_EXHAUSTED` in Logs, Dashboard zeigt dauerhaft "Warte auf Vision-Pipeline...". Quota-Status pruefen unter https://aistudio.google.com/
- **Vision-Pipeline stille Fehler**: `gemini_semantic_node` scheitert still wenn `/camera/image_raw` fehlt (v4l2_camera_node abgestuerzt) oder Gemini-Quota erschoepft. Warn-Log fuer fehlendes Kamerabild seit 03.04.2026 eingebaut (gedrosselt 10s)
- **Referenzaufnahmen nur im dev-Container abspielen**: Bags in `~/amr_bags/` enthalten `/cmd_vel`, `/nav_cmd_vel` und `/dashboard_cmd_vel`. Im Pi-Container `amr_ros2` (Host-Netz, Domain 0) erreicht eine Wiedergabe den Fahrkern. Abspielen nur mit `amr/docker/docker-compose.dev.yml` (isoliert, Domain 42, localhost only; auf dem Pi `up -d --no-build`, nie `build`). Aufnahme und Pruefung: `amr/scripts/record_reference_bags.sh`, `bag_check` (`docs/ros2/referenz-bags.md`)
- **CAN-Bridge und micro-ROS publizieren dieselben Topics**: `can_bridge_node` (`use_can:=True`) publiziert `/imu`, `/range/front`, `/cliff`, `/battery` und `/battery_shutdown` parallel zu den micro-ROS-Agents. Bei Messungen nur eine Quelle aktiv lassen, sonst ist die Herkunft der Daten nicht bestimmbar
- **CAN-Empfang am Pi 5 (MCP2515)**: Der Controller verliert Frames im Burst (Empfangsueberlauf, `rx_over_errors`), vor allem 0x200. Befund und Werte in `validation/P-CAN2/P-CAN2-A.md`; Tausch auf MCP2518FD in K3 vorgesehen

## Harte Randbedingungen

- Serielle Geraetepfade und Parallelzugriffe vorsichtig behandeln (Docker-Container benoetigt Symlink-Update via `run.sh` nach ESP32-Flash)
- micro-ROS-Konfigurationen sind node-spezifisch
- Schnittstellen zwischen ESP32, ROS2 und Dashboard nur konsistent aendern
- Hardware-nahe Parameter nicht ohne Begruendung umbenennen oder verschieben
- Bei Launch-, Topic- oder TF-Aenderungen immer Folgeeffekte auf Navigation, Dashboard und Validierung beachten

## Detaildokumente

Technische Referenzen in `docs/`:
- `architecture.md` — Systemarchitektur und Komponentenuebersicht
- `ros2_system.md` — ROS2-Topics, TF-Baum, QoS
- `firmware.md` — MCU-Firmware-Details
- `dashboard.md` — Dashboard-Architektur und WebSocket-Protokoll
- `vision_pipeline.md` — Hailo/Gemini Vision-Pipeline mit Sensorfusion
- `serial_port_management.md` — udev-Regeln, Symlinks, DTR/RTS-Reset
- `robot_parameters.md` — Physikalische Parameter (Raddurchmesser, PID, Batterie)
- `build_and_deploy.md`, `validation.md`, `quality_checks.md` — Build, Validierung, Qualitaet
- `anforderungsliste-L1.md` — Anforderungen (SIA, NFA, SA) und offene Punkte (OP)
- `reference/hardware-software.md` — Ist-Stand: verbaute Hardware, Versionen, Testnachweise
- Planung, nicht auf der Website: `architecture/zielarchitektur.md`, `architecture/signalbedarf.md`, `architecture/can-signalkatalog.md`, `plan/`
- `ros2/referenz-bags.md` — Referenzaufnahmen und `bag_check`

Schreibstil und Literatur: `docs/projektarbeit_style.md`, `docs/literature_workflow.md`

Planung und Betrieb: `planung/` enthaelt Testanleitungen, Messprotokolle, Systemdokumentation und Benutzerhandbuch. `planung/Netzwerkkonfiguration.md` liegt nur lokal (gitignored). Referenzwerte und Regressionsschwellen: `planung/baseline_k0_referenzwerte.md`

## Online-Dokumentation (MkDocs Material + GitHub Pages)

- Live-Site: `https://unger-robotics.github.io/amr-projekt/`
- Konfiguration: `mkdocs.yml` (Material-Theme, deutsche Sprache, Mermaid, Minify)
- Custom Theme: `docs/stylesheets/extra.css` (HUD-Farbdesign: BgBase #0B131E, AccPrim #00E5FF, StatSucc #00FF66, StatCrit #FF2A40)
- Logo/Favicon: `docs/assets/amr_hud_icon.svg`
- Deployment: `.github/workflows/deploy-docs.yml` (GitHub Actions, Trigger bei docs/** oder mkdocs.yml)
- Sitemap: automatisch generiert, in Google Search Console eingereicht
- Mermaid-Diagramme: `<br>` statt `<br/>`, keine Bindestriche in Subgraph-IDs, `<-->` nur im Systemdiagramm (getestet)
- Nav-Struktur (`nav:` in `mkdocs.yml`): Startseite, Erste Schritte, Architektur, Firmware, ROS 2, Benutzeroberflaeche, Betrieb, Validierung, Referenz. Neue Seiten dort eintragen, sonst fehlen sie im Menue
- `exclude_docs` in `mkdocs.yml` haelt nur die Planung von GitHub Pages fern (`docs/plan/`, Zielarchitektur, Signalbedarf, CAN-Signalkatalog). Jede andere Datei unter `docs/` wird ausgeliefert, auch ohne Eintrag in `nav:`

```bash
# Lokal testen (mkdocs-material und mkdocs-minify-plugin stehen in requirements-dev.txt)
.venv/bin/mkdocs serve --dev-addr 0.0.0.0:8000

# Build pruefen
mkdocs build --strict
```

## Sync-Workflow (Dreiecks-Workflow Pi5-GitHub-Mac)

```bash
./scripts/sync/push-to-github.sh "feat: Beschreibung"   # Code → GitHub
./scripts/sync/sync_to_mac.sh all                        # Medien → Mac(s)
./scripts/sync/sync_from_mac.sh mac                      # Medien ← Mac
```

Code wird ueber GitHub synchronisiert, grosse Mediendateien direkt via rsync zwischen Pi 5 und Mac(s). `push-to-github.sh` nimmt mit `git add -A` alle Aenderungen auf; vorher `git status` pruefen (oeffentliches Repository).
