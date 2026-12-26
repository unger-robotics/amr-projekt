# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Kontext

`amr/` ist das technische Kernverzeichnis des amr-projekt-Projekts (Autonomer Mobiler Roboter mit Differentialantrieb als skaliertes Modell eines autonomen Fahrzeugs, Lernplattform fuer autonomes Fahren). Uebergeordnete Projektdokumentation, Troubleshooting und Projektarbeit-Konventionen: `../CLAUDE.md`.

**Sprache:** Deutsch, wissenschaftlicher Stil. Keine UTF-8-Umlaute in Markdown — ae/oe/ue/ss verwenden.

## Verzeichnisstruktur

```
amr/
  mcu_firmware/            # Zwei-Node MCU-Firmware (eigene CLAUDE.md)
    drive_node/            # PlatformIO: Antrieb, PID, Odometrie, LED (kein I2C)
    sensor_node/           # PlatformIO: Ultraschall, Cliff, IMU (MPU6050), Batterie (INA260), Servo (PCA9685)
  pi5/ros2_ws/src/my_bot/  # ROS 2 Jazzy ament_python-Paket (Nav2, SLAM, Validierung)
  docker/               # Docker-Setup fuer ROS2 auf Pi 5 (Debian Trixie)
  scripts/              # Validierungsskripte, Runtime-Knoten, Host-Only-Tools
```

## Build-Befehle

**Hinweis:** Alle Pfade relativ zu `amr/`.

### MCU Firmware (Zwei-Node-Architektur)

```bash
# Drive-Node (Antrieb, PID, Odometrie, LED):
cd mcu_firmware/drive_node && pio run -e drive_node                      # Kompilieren
cd mcu_firmware/drive_node && pio run -e drive_node -t upload -t monitor # Upload + Monitor
cd mcu_firmware/drive_node && pio run -e led_test -t upload -t monitor   # LED/MOSFET-Diagnose (~5s)

# Sensor-Node (Ultraschall, Cliff, IMU, Batterie, Servo):
cd mcu_firmware/sensor_node && pio run -e sensor_node                      # Kompilieren
cd mcu_firmware/sensor_node && pio run -e sensor_node -t upload -t monitor # Upload + Monitor
cd mcu_firmware/sensor_node && pio run -e servo_test -t upload -t monitor  # Servo-Kalibrierung
```

Erster Build pro Node: ~15 Min (micro-ROS aus Source). Folgebuilds gecached.

### ROS2 (Docker auf Pi 5)

```bash
cd docker/
sudo bash host_setup.sh                    # Einmalig: udev, Gruppen, Kamera-Bridge
docker compose build                        # Image bauen (~15-20 Min)
./run.sh colcon build --packages-select my_bot --symlink-install
./run.sh ros2 launch my_bot full_stack.launch.py                    # Full-Stack
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=false     # Nur SLAM
./run.sh ros2 launch my_bot full_stack.launch.py use_camera:=True use_vision:=True use_dashboard:=True use_rviz:=False
./run.sh exec bash                          # Zweites Terminal im Container
./verify.sh                                 # Gesamttest
```

### Dashboard (React + Vite + TypeScript + Tailwind)

```bash
cd ../dashboard/
npm install && npm run dev                      # Entwicklung (https://amr.local:5173)
npm run build                                   # Produktion (tsc + vite build)
npm run lint                                    # ESLint
npx tsc --noEmit                                # TypeScript Type-Check
```

Dashboard-Entwicklung erfordert zwei Prozesse: `use_dashboard:=True` im Launch UND `cd dashboard && npm run dev`. HTTPS via mkcert-Zertifikate in `dashboard/`.

### Linting (aus amr/ ausfuehren)

```bash
cd .. && ruff check amr/                    # Python-Lint (muss aus Projekt-Root laufen)
cd .. && ruff format --check amr/           # Python-Format
cd .. && mypy --config-file mypy.ini        # Type-Check
clang-format --dry-run --Werror mcu_firmware/drive_node/src/*.cpp mcu_firmware/drive_node/include/*.hpp mcu_firmware/sensor_node/src/*.cpp mcu_firmware/sensor_node/include/*.hpp  # C++ Format
cd .. && pre-commit run --all-files         # Alle Hooks (ruff, mypy, clang-format, eslint, trailing-whitespace)
```

## Code-Style-Kurzreferenz

- **Python**: Zeilenlaenge 100, Python 3.12, Double Quotes, isort-Import-Sortierung (`../ruff.toml`)
- **C++**: Zeilenlaenge 100, 4 Spaces, LLVM-basiert, Braces Attach, C++17 (`../.clang-format`)
- **C++ Benennung** (`../.clang-tidy`): `CamelCase` Klassen, `camelBack` Methoden/Funktionen, `lower_case` Variablen/Parameter
- **TypeScript**: ESLint Flat Config, React Hooks Plugin (`../dashboard/eslint.config.js`)

## Neues ROS2-Skript hinzufuegen

Das Symlink-Pattern erfordert vier Schritte:

1. Skript anlegen: `scripts/<name>.py`
2. Symlink erzeugen: `cd pi5/ros2_ws/src/my_bot/my_bot && ln -s ../../../../../scripts/<name>.py`
3. Entry-Point in `pi5/ros2_ws/src/my_bot/setup.py` ergaenzen: `'<name> = my_bot.<name>:main'`
4. Rebuild: `cd docker && ./run.sh colcon build --packages-select my_bot --symlink-install`

## Architektur (Big Picture)

### Systemarchitektur

```
[Drive-Node ESP32-S3]  <-- micro-ROS/UART 921600 (/dev/amr_drive) -->  [Raspberry Pi 5 (Docker)]
  100-Hz-Takt, PID 50 Hz, LED                                           Navigation, SLAM, Vision
  Kein I2C                                                              Nav2, SLAM Toolbox

[Sensor-Node ESP32-S3] <-- micro-ROS/UART 921600 (/dev/amr_sensor) --> Benutzeroberflaeche, Hailo-8L AI
  IMU (50 Hz), Batterie (2 Hz), Servos                                  /battery_shutdown → Drive-Node
  Ultraschall (10 Hz ISR), Cliff (20 Hz)

[Beide ESP32-S3]       <-- CAN-Bus 1 Mbit/s (can0) -->  can_bridge_node (optional, use_can:=True)
  Dual-Path: Sensor-Daten via CAN parallel zu micro-ROS   Publiziert /imu, /cliff, /range, /battery
```

### MCU Dual-Core (mcu_firmware/)

Beide Nodes (Drive + Sensor) nutzen dasselbe Dual-Core-Pattern:

- **Core 0** (`loop()`): micro-ROS Executor (Publisher/Subscriber), LED-Anzeige
- **Core 1** (FreeRTOS-Tasks, Grundtakt 100 Hz): Drive `controlTask` (CAN und Freigabe 100 Hz, Encoder und PID 50 Hz), Sensor `sensorTask` (Kante, Ultraschall, CAN) und `busTask` (I2C). Raten und Sperren: `docs/firmware/freertos.md`
- CAN-Sends laufen in Core 1, damit sie unabhaengig vom micro-ROS Agent funktionieren (`setup()` blockiert bis Agent verbunden)
- I2C im Sensor-Node: Nach dem Start greift nur `busTask` auf den Bus zu, lesend und schreibend; Zeitgrenze 3 ms je Transfer, kein Mutex
- Austausch zwischen den Kernen: Kopien unter dem Spinlock `mux`, keine I/O im Lock
- **Kritisch:** Kein I2C in Subscriber-Callbacks! Deferred-Pattern verwenden (Callback → RAM-Struct → `busTask` → I2C)

### ROS2 Stack (pi5/ros2_ws/src/my_bot/)

Launch-File `full_stack.launch.py` orchestriert: micro_ros_agent → odom_to_tf → rplidar_node → slam_toolbox → Nav2 → RViz2. Optional: v4l2_camera_node, dashboard_bridge, hailo_udp_receiver_node, gemini_semantic_node, can_bridge_node, respeaker_doa_node, voice_command_node. Cliff-Safety-Multiplexer (`cliff_safety_node`, default an) blockiert alle Fahrbefehle bei Cliff oder E-Stop, nur die Vorwaertsfahrt bei Ultraschall < 100 mm oder wenn `/cliff` bzw. `/range/front` aelter als 0,5 s ist. Fahrbefehle aus Nav2 (`/nav_cmd_vel`) gelten nur bei aktivem Navigationsziel (VZ-20) und laufender Rueckmeldung des Navigators (VZ-21). CAN-Bridge (`can_bridge_node`, `use_can:=True`) ist bidirektional: RX publiziert Sensor-Topics via SocketCAN (select-basiert), TX leitet `/servo_cmd` als CAN 0x150 an den Sensor-Node weiter (Servo-Redundanzpfad). Audio-Feedback-Knoten (`audio_feedback_node`, optional) spielt WAV-Dateien via aplay/MAX98357A I2S-Verstaerker. TTS-Speak-Knoten (`tts_speak_node`, `use_tts:=True`) spricht Gemini-Semantik via gTTS Cloud-Synthese ueber den Lautsprecher (Deutsch, Rate-Limiting 10 s). ReSpeaker-DoA-Knoten (`respeaker_doa_node`, `use_respeaker:=True`) publiziert Sprachrichtung und VAD auf `/sound_direction`, `/doa/filtered`, `/doa/quadrant` und `/is_voice`. Voice-Command-Knoten (`voice_command_node`, `use_voice:=True`) implementiert Stufe 2 Sprachsteuerung mit Dual-STT: Gemini Audio-STT (Cloud, primaer, `use_gemini_stt:=True`) liefert Transkript + Intent in einem API-Call; faster-whisper (lokal, Offline-Fallback) mit Regex-Intent-Parser. Einheitlicher Audio-Loop: ein `arecord`-Prozess bedient Wake-Word-Modus (stumm, openwakeword) und VAD-Modus (Mikrofon an, RMS-Energie). Publiziert `/voice/command` + `/voice/text`.

TF-Baum: `map → odom` (slam_toolbox, `use_slam`) `→ base_link` (odom_to_tf) `→ laser (180° Yaw) / camera_link (optional) / ultrasonic_link (optional)`

### Symlink-Pattern (scripts/)

Skripte leben in `scripts/`, werden als Symlinks in `my_bot/my_bot/` referenziert und via `setup.py` entry_points als `ros2 run my_bot <name>` ausfuehrbar. Docker `docker-compose.yml` mountet `scripts/` doppelt (`/amr_scripts` + `/scripts`) damit Symlinks in beiden Kontexten aufloesen.

### Vision-Pipeline (Hybrid)

```
Host: host_hailo_runner.py (Python 3.13, Hailo-8L YOLOv8 @ 5 Hz)
  → UDP 127.0.0.1:5005 →
Docker: hailo_udp_receiver_node → /vision/detections
        gemini_semantic_node (Gemini Cloud) → /vision/semantics
```

UDP-Bruecke noetig weil hailort nur mit Host-Python 3.13 kompatibel, ROS2-Container Python 3.12.

## Konfiguration

Jeder Node hat seine eigene Config im lokalen `include/`-Ordner (eingebunden via `-I include`):

- `mcu_firmware/drive_node/include/config_drive.h` (v4.2.0): Antrieb, PID, Kinematik, LED — Namespaces `amr::pid::`, `amr::pwm::`, `amr::kinematics::`, `amr::timing::` (kein I2C, keine Batterie/Servo/IMU)
- `mcu_firmware/sensor_node/include/config_sensors.h` (v3.2.0): Ultraschall-Timing, Cliff, Sensorphysik, IMU, Batterie, Servo, I2C — Namespaces `amr::sensor::`, `amr::imu::`, `amr::battery::`, `amr::servo::`, `amr::i2c::`, `amr::ina260::`

Beide Configs verwenden `inline constexpr` in `amr::`-Namespaces mit `static_assert` Compile-Time-Validierung.

## Tests

Automatisiert sind nur die Host-Tests ohne Hardware (`tests/` im Projektstamm: CAN-DBC, `bag_check`, Sicherheitslogik, Firmware-Module). Die uebrige Validierung erfolgt experimentell ueber ROS2-Nodes auf dem Pi 5 (V-Modell-Phasenplan). Ergebnisse als JSON, aggregiert mit `scripts/validation_report.py`.

## micro-ROS Constraints

- Zwei separate micro-ROS Agents: `/dev/amr_drive` (Drive-Node) und `/dev/amr_sensor` (Sensor-Node), 921600 Baud
- XRCE-DDS MTU = 512 Bytes. Best-Effort hat KEINE Fragmentierung
- Odometrie (~725 Bytes, Drive-Node) MUSS mit Reliable QoS publiziert werden (`amr::ros::advertise()`)
- Alle Sensor-Node Publisher (`Range`, `Bool`, `Imu`, `BatteryState`) nutzen `amr::ros::advertise()` = Reliable QoS, Wartezeit hoechstens 150 ms
- Nachrichten > 2048 Bytes (MTU * STREAM_HISTORY) sind nicht moeglich
