---
title: "Hardware Setup - AMR Platform"
file: "hardware/docs/hardware-setup.md"
status: "active"
updated: "2026-02-15"
scope: "Projekt-Nachschlagewerk (Master-grade Design)"
---

# Hardware Setup - AMR Platform

Dieses Dokument beschreibt den **physischen Aufbau** (Stromversorgung, Verkabelung, Pin-Mapping, Inbetriebnahme-Messpunkte) fuer den AMR-Stack mit:

- **Raspberry Pi 5** (Host: ROS 2 in Docker)
- **Seeed XIAO ESP32-S3** (Motor/Encoder/Realtime, micro-ROS Client)
- **Cytron MDD3A** (Dual-Motor-Treiber, Dual-PWM)
- **JGA25-370 12 V + Hall-Encoder** (2x)
- **RPLIDAR A1** (USB CP210x, `/dev/ttyUSB0`, `/scan`)
- **IMX296 Global Shutter Camera** (CSI, v4l2loopback-Bridge nach `/dev/video10`)
- **Hailo-8L AI Kit** (PCIe, HailoRT 4.23.0)
- ~~Pan/Tilt (2x Servo)~~: D8/D9 durch Encoder Phase B belegt

> Schaltplaene: `hardware/schaltplan.pdf` (Power-Topologie + XIAO/MDD3A Pinout + MOSFET Low-Side).

---

## 1) Systemuebersicht (Daten- & Leistungsfluss)

### 1.1 Blockdiagramm (logisch)

```mermaid
flowchart LR
  BAT[3S Li-Ion Pack\n11.1-12.6 V] --> BMS[BMS 3S 25 A\nBalancer]
  BMS --> FUSE[Hauptsicherung\n15 A]
  FUSE --> RAIL12[12 V Rail]

  RAIL12 --> MDD3A[Cytron MDD3A\nMotor Driver]
  MDD3A --> M1[JGA25-370 Motor L]
  MDD3A --> M2[JGA25-370 Motor R]

  RAIL12 --> BUCKPI[DC/DC USB-C\n5 V / 5 A (25 W)]
  BUCKPI --> PI[Raspberry Pi 5]

  RAIL12 --> BUCKSERVO[DC/DC LM2596\n5 V Peripherie]
  BUCKSERVO --> SERVO[Servos (nicht aktiv)]

  PI -->|USB| ESP[XIAO ESP32-S3]
  PI -->|USB| LIDAR[RPLIDAR A1]
  PI -->|CSI| CAM[IMX296 Global Shutter\nCamera]
  PI -->|PCIe| HAILO[Hailo-8L AI Kit]
```

### 1.2 Design-Regel (robust)

- **12 V Rail** fuer Motoren + ggf. LED/Lasten.
- **5 V Rail** **separat** (Pi via USB-C buck), damit Motorstromspitzen nicht den Pi zuruecksetzen.
- **Sternpunkt-Masse**: ein definierter Rueckstrompunkt fuer "Power-GND", von dort sternfoermig zu Pi-Buck, Servo-Buck, Motortreiber und ESP32.

---

## 2) Stromversorgung & Schutz

### 2.1 Spannungsbereiche (3S Li-Ion)

- Voll: ca. $12{,}6\,\mathrm{V}$` (3 x 4.2 V)
- Nenn: ca. $11{,}1\,\mathrm{V}$` (3 x 3.7 V)
- Unter Last: abhaengig von Innenwiderstand; BMS-Low-Voltage-Cutoff je nach Board.

### 2.2 Sicherung & Hauptschalter

- **Hauptsicherung** nahe Akku: **`15\,\mathrm{A}`** (aus Schaltplan)
- Hauptschalter in Serie zur 12-V-Rail (Mechanik/Bedienbarkeit: gut erreichbar).

### 2.3 DC/DC-Auslegung

**Pi 5:**

- Ziel: **`5\,\mathrm{V}`**, stabil, ausreichend fuer Pi 5 + USB-Peripherie.
- Richtwert: **`5\,\mathrm{A}`** (USB-C Buck 25 W).

**Servos (optional):**

- Eigener 5-V-Regler (LM2596 o.ae.), nicht aus dem Pi ziehen.
- Peakstroeme bei kleinen Servos sind kurzzeitig hoch; plane konservativ:

  - 2x MG90S: **`2\,\mathrm{A}`** Reserve sinnvoll (kurze Peaks).

### 2.4 Leitungsquerschnitte (aus Schaltplan als Richtwert)

- Akku -> 12-V-Verteiler/Motortreiber: **`1{,}5\,\mathrm{mm^2}`**
- 5-V-Servo-Zuleitung: **`0{,}75\,\mathrm{mm^2}`**
- Signalleitungen (PWM/Encoder/I2C): duenn, aber sauber gefuehrt (Twisted Pair bei Encoder hilfreich).

---

## 3) Verkabelung: "Single Source of Truth" = `config_drive.h` / `config_sensors.h`

**Regel:** Hardwareverdrahtung und Firmware muessen 1:1 zusammenpassen.
Wenn du Pins aenderst: **erst config_drive.h bzw. config_sensors.h anpassen**, dann Kabel.

### 3.1 Pin-Mapping (XIAO ESP32-S3)

Aus `config_drive.h`:

| Funktion        | XIAO Pin | Hinweis                             |
| --------------- | -------: | ----------------------------------- |
| Motor Left A    |       D0 | MDD3A M1A (Vorwaerts-PWM)           |
| Motor Left B    |       D1 | MDD3A M1B (Rueckwaerts-PWM)         |
| Motor Right A   |       D2 | MDD3A M2A (Vorwaerts-PWM)           |
| Motor Right B   |       D3 | MDD3A M2B (Rueckwaerts-PWM)         |
| I2C SDA         |       D4 | IMU optional (3.3 V)                |
| I2C SCL         |       D5 | IMU optional (3.3 V)                |
| Encoder Left A  |       D6 | Interrupt (CHANGE)                  |
| Encoder Right A |       D7 | Interrupt (CHANGE)                  |
| Encoder Left B  |       D8 | Quadratur-Richtung                  |
| Encoder Right B |       D9 | Quadratur-Richtung                  |
| LED/MOSFET Gate |      D10 | IRLZ24N Low-Side Switch             |

---

## 4) Motoren & Treiber (Cytron MDD3A, Dual-PWM)

### 4.1 Dual-PWM Prinzip (konsequent verdrahten)

**Regel pro Motor:**

- Vorwaerts: `PWM_A > 0`, `PWM_B = 0`
- Rueckwaerts: `PWM_A = 0`, `PWM_B > 0`

Damit brauchst du **keine DIR-Pins**, aber **2x PWM pro Motor** (D0-D3).

### 4.2 Kabelfarben (aus Schaltplan, empfehlenswerte Konvention)

| Signal                | XIAO Pin | Kabelfarbe (Signal) | Ziel am Treiber |
| --------------------- | -------: | ------------------- | --------------- |
| Motor Links Signal A  |       D0 | Rot                 | M1A             |
| Motor Links Signal B  |       D1 | Weiss               | M1B             |
| Motor Rechts Signal A |       D2 | Rot                 | M2A             |
| Motor Rechts Signal B |       D3 | Weiss               | M2B             |

> Praxis: Beschrifte beide Enden (Heatshrink-Label), nicht nur "Farben merken".

---

## 5) Encoder (Quadratur A+B) - Richtungserkennung aus Phasenversatz

### 5.1 Encoder-Wiring (6-adrig Motor+Encoder typisch)

Bei JGA25-370 mit Hall-Encoder sind typischerweise:

- 2 Leitungen Motor
- 4 Leitungen Encoder (VCC, GND, A, B)

**Quadratur-Konzept (A+B, 2x-Zaehlung):**

- Verbinde **Phase A** (Interrupt, CHANGE) und **Phase B** (Richtungserkennung) zu den jeweiligen Pins.
- Die Richtung wird aus dem Phasenversatz zwischen A und B bestimmt (nicht aus der PWM-Ansteuerung).

Aus Schaltplan-Tabelle:

- Encoder Phase A (Links): **D6**, **Gelb**
- Encoder Phase B (Links): **D8**, **Gruen**
- Encoder Phase A (Rechts): **D7**, **Gelb**
- Encoder Phase B (Rechts): **D9**, **Gruen**
- Hinweis: "Beide Phasen (Gelb=A, Gruen=B) anschliessen."

### 5.2 Encoder-Versorgung (entscheidend)

- Encoder braucht **VCC + GND** zusaetzlich zur Signalleitung.
- Ziel ist **sauberer Logikpegel** am ESP32 (3.3 V).

**Empfehlung:**

- Wenn Encoder mit **3.3 V** stabil funktioniert: VCC = 3.3 V (aktueller Betriebsmodus).
- Falls Encoder **5 V** benoetigt: VCC = 5 V, dann **Pegelanpassung** fuer A- und B-Signal (Level Shifter oder Spannungsteiler), um ESP32-Pins zu schuetzen.
- Bei Quadratur muessen **beide Phasen** saubere Pegel liefern — Twisted-Pair-Fuehrung fuer Encoder-Leitungen empfohlen.

---

## 6) I2C / IMU (optional in Phase 1, wichtig ab Phase 4)

- I2C liegt auf **D4 (SDA)** und **D5 (SCL)**.
- I2C-Versorgung **3.3 V** (Schaltplan-Hinweis).
- Leitungslaengen kurz halten; bei Stoerungen: 100 nF nahe IMU, ggf. 2.2-4.7 kOhm Pullups (nur einmal im Bus).

---

## 7) Servos (Pan/Tilt) — nicht aktiv

> **Status:** D8/D9 werden fuer Encoder Phase B (Quadratur) genutzt. Servos sind nicht anschliessbar, solange Quadratur-Encoder aktiv sind. Fuer Servo-Betrieb muessten die Encoder auf A-only zurueckgestellt und die Firmware angepasst werden.

---

## 8) LEDs / Zusatzlasten ueber MOSFET (Low-Side)

### 8.1 Schaltung (IRLZ24N, Low-Side)

- Last an **+12 V**, MOSFET schaltet **Masse** (Low-Side).
- Gate vom ESP32 (D10), **Pulldown** `100\,\mathrm{k\Omega}` auf GND (damit beim Boot aus).

### 8.2 Freilaufdiode (nur fuer induktive Lasten)

- Fuer DC-Motor / Relais / Spule: **Diode parallel zur Last** (z.B. 1N4007 im Schaltplan-Hinweis).
- Fuer reine LED-Last (ohne Induktivitaet): keine Freilaufdiode noetig.

---

## 9) Raspberry Pi 5: Peripherie & USB-Topologie

### 9.1 Pi-5-Spezifikation (verifiziert 2026-02-15)

| Parameter | Wert |
|---|---|
| Modell | Raspberry Pi 5 Model B Rev 1.1 |
| CPU | 4 Kerne @ 2400 MHz (BCM2712) |
| RAM | 8 GB |
| OS | Debian GNU/Linux 13 (Trixie), Kernel 6.18 LTS (6.18.65+rpt-rpi-2712, seit 19.12.2026; vorher 6.12 LTS) |
| Disk | 128 GB microSD |

### 9.2 USB-Geraete (verifiziert)

| Geraet | VID:PID | Device-Node | Hinweis |
|---|---|---|---|
| XIAO ESP32-S3 | `303a:1001` | `/dev/ttyACM0` | USB-CDC JTAG/Serial |
| RPLIDAR A1 (CP210x) | `10c4:ea60` | `/dev/ttyUSB0` | USB-Serial Adapter |

**Regel:** Fuer Stabilitaet ueber Reboots:

- udev-Regeln verwenden (serielle Geraete per VID/PID/Serial auf Alias verlinken), z.B. `/dev/amr_esp32`, `/dev/amr_lidar`.
- Stabiler Pfad fuer ESP32: `/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_...-if00`

**Achtung Serial-Port-Konflikt:** `embedded-bridge.service` (Port 8081) belegt `/dev/ttyACM0`. Vor micro-ROS-Agent-Start stoppen: `sudo systemctl stop embedded-bridge.service`.

### 9.3 Kamera (IMX296 Global Shutter, CSI)

- Erkannt via `rpicam-hello` (Debian Trixie: `rpicam-hello`, nicht `libcamera-hello`)
- v4l2loopback-Bridge: `camera-v4l2-bridge.service` (systemd, active) → `/dev/video10`
- Aufloesung: 1456x1088 @ 15fps (MJPEG → YUYV)
- CSI-Anschluss: 22-pin Mini-CSI (Pi 5), ggf. 22-auf-15-pin Adapter fuer aeltere Kameras
- `dtoverlay=imx296` in `/boot/firmware/config.txt` erforderlich (`camera_auto_detect=1` erkennt IMX296 nicht)

### 9.4 Hailo-8L (PCIe AI Accelerator)

- Erkannt via PCIe
- HailoRT: v4.23.0
- Aktuell nicht in der AMR-Pipeline genutzt (Potenzial fuer Objekterkennung/Hindernisvermeidung)

---

## 10) Inbetriebnahme: Messpunkte & Checkliste

### 10.1 Power-Checks (vor erstem Boot)

- [ ] Akku: $11{,}1\text{-}12{,}6\,\mathrm{V}$ am 12-V-Rail
- [ ] Sicherung sitzt nahe Akku, korrekt dimensioniert (15 A)
- [ ] Buck Pi: $5{,}1\pm 0{,}1\,\mathrm{V}$ **unter Last** (Pi bootet, USB steckt)
- [ ] Servo-Buck (optional): $5{,}0\pm 0{,}2\,\mathrm{V}$
- [ ] Gemeinsame Masse: Pi-GND, Buck-GND, Motortreiber-GND, ESP32-GND verbunden

### 10.2 Motor-Checks (ohne ROS)

- [ ] Motortreiber bekommt 12 V
- [ ] PWM-Pins korrekt (D0-D3)
- [ ] Drehrichtung plausibel (Vorwaerts = beide Raeder vorwaerts)

### 10.3 Encoder-Checks

- [ ] Encoder-VCC/GND vorhanden
- [ ] Phase A am richtigen Pin (D6/D7)
- [ ] Phase B am richtigen Pin (D8/D9)
- [ ] Richtungserkennung korrekt (Vorwaerts = positive Ticks bei beiden Raedern)
- [ ] Zaehlen stabil bei langsamer Drehung (keine "Spikes" bei Stillstand)

### 10.4 Lidar-Checks

- [ ] Geraet enumeriert am Pi (`lsusb`)
- [ ] `/scan` laesst sich erzeugen (Phase 3 Doku)
- [ ] Mechanische Lage: LiDAR hoch genug, keine Kabel im Scanbereich

---

## 11) Firmware-relevante Hardware-Parameter (aus `config_drive.h` und `main.cpp`)

Diese Werte definieren indirekt Hardware-Annahmen (Tuning/Mechanik).

### 11.1 Kinematik & Odometrie

- Wheel Diameter: `WHEEL_DIAMETER = 0.06567` [m] (kalibriert)
- Wheel Base: `WHEEL_BASE = 0.178` [m]
- Ticks/Rev (kalibriert, 10-Umdrehungen-Test, 2x Quadratur-Zaehlung):

  - `TICKS_PER_REV_LEFT = 748.6`
  - `TICKS_PER_REV_RIGHT = 747.2`

### 11.2 PWM-Konfiguration (Motor)

- Frequenz: `MOTOR_PWM_FREQ = 20000` (20 kHz, unhoerbar)
- Aufloesung: `MOTOR_PWM_BITS = 8` (8-bit, 0-255)
- Maximum: `MOTOR_PWM_MAX = 255`
- Deadzone: `PWM_DEADZONE = 35` (PWM unter dem Motor nicht anlaeuft)

### 11.3 PWM-Kanal-Zuordnung (ESP32 LEDC)

Die A/B-Kanaele sind bewusst getauscht, damit die Drehrichtung korrekt ist:

- Motor Links A: Kanal 1 (`PWM_CH_LEFT_A = 1`)
- Motor Links B: Kanal 0 (`PWM_CH_LEFT_B = 0`)
- Motor Rechts A: Kanal 3 (`PWM_CH_RIGHT_A = 3`)
- Motor Rechts B: Kanal 2 (`PWM_CH_RIGHT_B = 2`)

### 11.4 LED/MOSFET-PWM

- Kanal: `LED_PWM_CHANNEL = 4`
- Frequenz: `LED_PWM_FREQ = 5000` (5 kHz)
- Aufloesung: `LED_PWM_BITS = 8`

### 11.5 PID-Gains (in `main.cpp` hardcoded)

- Kp = 0.4
- Ki = 0.1
- Kd = 0.0
- Ausgang begrenzt auf [-1.0, 1.0]

### 11.6 Signalverarbeitung (in `main.cpp` hardcoded)

- EMA-Filter (alpha=0.3) auf Encoder-Geschwindigkeit fuer PID-Eingang
- Dead-Band (0.08) in `driveMotor()` unterdrueckt PID-Rauschen nahe Null
- Stillstand-Bypass mit PID-Reset wenn beide Sollwerte < 0.01

### 11.7 Beschleunigungsrampe (in `main.cpp` hardcoded)

- `MAX_ACCEL = 5.0` [rad/s^2]
- Maximale Aenderung pro Regelzyklus: `MAX_ACCEL * 0.02 = 0.1` rad/s

### 11.8 Timing & Safety

- Failsafe Timeout: `FAILSAFE_TIMEOUT_MS = 500` (Motoren stoppen nach 500 ms ohne `cmd_vel`)
- Control Loop: `CONTROL_LOOP_HZ = 50` (20 ms Takt, Core 1)
- Odom Publish: `ODOM_PUBLISH_HZ = 20` (50 ms Takt, Core 0)

### 11.9 I2C / IMU

- I2C-Adresse: `IMU_I2C_ADDR = 0x68` (MPU6050, optional)

### 11.10 Firmware-Kommunikation (aus `platformio.ini`)

- Serial (Monitor): 115200 Baud
- Upload: 921600 Baud
- Upload-Port: `/dev/ttyACM0` (USB-CDC)
- micro-ROS Transport: `serial`
- ROS-Distribution: `jazzy` (bis 20.12.2026 `humble`)

**Regel:** Wenn du Raeder, Getriebe oder Encoder-Setup aenderst -> diese Parameter neu kalibrieren. PID-Gains und Beschleunigungsrampe erfordern nach Hardware-Aenderungen ebenfalls eine Neuabstimmung.

---

## 12) Software-Stack (verifiziert 2026-12-19, ROS-Container und Firmware 2026-12-20)

Quelle: Abfrage auf dem Pi 5 und dem Entwicklungsrechner am 19.12.2026 (`dpkg-query`, `docker image inspect`, Abfrage im Container, `pio --version`, `package.json`), nach dem Kernel-Update auf 6.18, dem PlatformIO-Abgleich und dem Neubau des ROS-Images (`docs/update_strategy.md`, Schicht 1, 3 und 4). Image-Daten in 12.2 am 20.12.2026 aus dem neuen Image abgefragt; Entwicklungswerkzeuge in 12.1 und 12.4 sowie Hook-Versionen am 20.12.2026 nachgetragen. Vorheriger Stand: `hardware_info_20260215_180556.md`.

### 12.1 Raspberry Pi 5 (Host)

| Komponente | Version | Hinweis |
|---|---|---|
| Betriebssystem | Debian 13.8 (Trixie), aarch64 | Raspberry Pi OS |
| Kernel | 6.18.65+rpt-rpi-2712 | Reihe 6.18 LTS; per `apt-mark hold` gesperrt |
| Bootloader (EEPROM) | 02.12.2026 | `rpi-eeprom` 28.41 |
| Firmware-Pakete | `raspi-firmware` 1:1.20260915, `raspberrypi-sys-mods` 1:20260914 | |
| Docker | 29.10.2 | `docker compose` 5.8.1, containerd 2.4.3 |
| Python (Host) | 3.13.5 | nur `host_hailo_runner.py` und Host-Werkzeuge |
| HailoRT | 4.23.0 | `hailort`, `hailort-pcie-driver`, `python3-hailort`; gesperrt |
| Hailo-Treiber `hailo_pci` | 4.23.0 | ausserhalb von DKMS gebaut, nach Kernel-Updates neu bauen |
| `hailo-all` / TAPPAS | 5.1.1 / 5.1.0 | |
| v4l2loopback-dkms | 0.15.3 | Kamera-Bridge (`/dev/video10`); gesperrt |
| libcamera / rpicam-apps | 0.8.0 / 1.15.0 | `rpicam-vid` fuer die Kamera-Bridge |
| python3-opencv / python3-numpy / python3-serial | 4.10.0 / 2.2.4 / 3.5 | Host-Pakete |
| can-utils | 2023.03 | `candump` fuer passive Diagnose |
| Node.js / npm | 20.19.2 / 9.2.0 | Vite-Entwicklungsserver der Benutzeroberflaeche |
| PlatformIO Core | 6.2.0 | im penv (`~/.platformio/penv`), `~/.local/bin/pio` verweist dorthin; Platform `espressif32` 6.13.0 |
| Entwicklungswerkzeuge | pre-commit 4.5.1 (Benutzerinstallation `~/.local`), pytest 9.1.1 (`.venv`), clang-format 19.1.7 (Debian), git 2.47.3, tmux 3.5a, mkcert 1.4.4 | Commits auf dem Pi laufen durch denselben Hook wie auf dem Mac; ruff, mypy und clang-format kommen dabei aus den Hook-Umgebungen in den Versionen von `.pre-commit-config.yaml`, nicht aus dem System |

### 12.2 ROS-2-Container (`amr-ros2-jazzy:latest`)

Seit 20.12.2026 nur noch Jazzy (Arbeitspaket WP-J, Abschnitt 4.2). Das Humble-Image `amr-ros2-humble:latest` (`0cac5ef5bf59`, Ubuntu 22.04, Python 3.10, Nav2 1.1.20) und die Humble-Volumes (`docker_ros2_*`, `amr-dev_dev_*`) sind seit dem Abend des 20.12.2026 geloescht; ein Rueckweg auf Humble braucht einen Neubau ab Commit `b45ada5`.

| Komponente | Version | Hinweis |
|---|---|---|
| Image | gebaut am 20.12.2026, 6,0 GB, Id `4d362f8bcb0a` | Basis `ros:jazzy-ros-base@sha256:72ddfbf0…`; Paketliste `~/wartung-2026-12/jazzy-image-dpkg.txt` und `-pip.txt` auf dem Pi |
| Betriebssystem / Python | Ubuntu 24.04.5 / 3.12.3 | pip-Pakete in der venv `/opt/amr_venv` (`--system-site-packages`) |
| ROS 2 | Jazzy (`ros-base` 0.11.0) | Supportende Mai 2029 |
| Nav2 / SLAM Toolbox | 1.3.14 / 2.8.5 | Nav2 ueber `nav2_navigation.launch.py` ohne `collision_monitor`, `docking_server`, `route_server`; SLAM Toolbox ist ein Lifecycle-Knoten (Konfigurieren und Aktivieren im Launch) |
| rplidar_ros / v4l2_camera / cv_bridge | 2.1.0 / 0.7.3 / 4.1.0 | rplidar nur als `rplidar_composition`, ohne `scan_frequency` |
| Middleware | Fast DDS (`rmw_fastrtps_cpp` 8.4.5) | |
| micro-ROS Agent | aus Source, Zweig `jazzy` (Agent `81c801d`, micro_ros_msgs `b1ef852`) | `/opt/microros_ws` |
| NumPy / OpenCV | 1.26.4 / 4.6.0 | NumPy < 2 wegen cv_bridge (pip-Constraint); OpenCV ohne `ArucoDetector`, `aruco_docking` nutzt die Funktions-API |
| Sprachschnittstelle und Vision | google-genai 3.12.0, faster-whisper 1.2.1, openwakeword 0.6.0, onnxruntime 1.32.0, gTTS 2.5.4 | openwakeword mit `--no-deps` (ohne `tflite-runtime`, `pip check` meldet das erwartungsgemaess); Wake-Word-Modell `hey_jarvis_v0.1` laedt mit ONNX |
| CAN / WebSocket | python-can 4.7.0 / websockets 17.4 | |

### 12.3 Firmware und Benutzeroberflaeche

| Komponente | Version | Hinweis |
|---|---|---|
| Drive-Node (`config_drive.h`) | 4.0.0 | Arduino-Core 2.0.17 (GCC 8.4.0) auf `espressif32@6.13.0`, Board `seeed_xiao_esp32s3`, micro-ROS ueber UART mit `micro_ros_platformio#cfee17f`; seit 20.12.2026 ist der Jazzy-Build geflasht (`board_microros_distro = jazzy`, gebaut auf dem Pi, Arbeitspaket WP-J, Abschnitt 4.3), seit dem Abend desselben Tages mit periodischem Zeitabgleich (12.5) |
| Sensor-Node (`config_sensors.h`) | 3.0.0 | wie Drive-Node |
| React / Vite | 19.3.1 / 7.3.8 | installierter Stand auf dem Pi (Minor-Updates vom 20.12.2026, `npm audit` ohne Befund) |
| TypeScript / Tailwind CSS / ESLint | 5.9.3 / 4.3.5 / 9.39.5 | installierter Stand auf dem Pi; Hauptversionen (Vite 8, ESLint 10, TypeScript 7) bewusst nicht eingespielt |

### 12.4 Entwicklungsrechner (Mac)

| Komponente | Version | Hinweis |
|---|---|---|
| macOS | 27.3 (arm64) | |
| Python (`.venv`) | 3.14.11 | mypy 2.4.1, pre-commit 4.7.0, mkdocs 1.6.1 (aus `requirements-dev.txt`); mypy-Hook seit 20.12.2026 ebenfalls 2.4.1 |
| ruff | 0.9.10 | in `requirements-dev.txt` und `.pre-commit-config.yaml` festgelegt |
| PlatformIO Core | 6.2.0 | wie Pi; Firmware-Builds aus dem penv (`~/.platformio/penv/bin/pio`), nicht aus der pipx-Installation |
| clang-format | 23.1.8 (Homebrew) | gleich dem Hook (`mirrors-clang-format` v23.1.8, seit 20.12.2026); die Firmware-Quellen sind unter 19.1.7 und 23.1.8 formatgleich |
| Node.js / Docker | 24.24.0 / 29.10.1 | |

### 12.5 Relevante Abweichungen

- PlatformIO, Plattform und micro-ROS-Werkzeug sind seit 19.12.2026 auf Mac und Pi gleich und in `platformio.ini` festgelegt (Schicht 4). Am 20.12.2026 wurde zunaechst der Humble-Build vom 19.12.2026 geflasht (Stackpruefung F2 ohne Nav2), am Abend desselben Tages der Jazzy-Build (J2/J4, Versionen in 12.3 unveraendert). Der Jazzy-Build vom Pi weicht vom Mac-Build nur durch die eingebetteten Quellpfade ab (sha256 verschieden, 192 B bzw. 256 B kleiner).
- Stackpruefung J4 (20.12.2026, aufgebockt, Jazzy-Image und Jazzy-Firmware, SLAM, Nav2 und Benutzeroberflaeche, ohne Fahrbefehl, `baseline_snapshot --mode ros`, 120 s): beide micro-ROS-Sitzungen nach ca. 12 s, Nav2 aktiv, dieselben 4 TF-Kanten wie K0; `/odom` 19,9 Hz, `/imu` 37,0 Hz, `/scan` 7,4 Hz, `/range/front` 8,9 Hz (mit Feld `variance` lesbar), `/cliff` 15,5 Hz. Ohne Roboter geprueft: Nav2 mit einer Referenzaufnahme im dev-Container, ArUco-Erkennung mit einem synthetischen Marker, Build der Benutzeroberflaeche, Aufrufsignaturen von google-genai. Zurueckgestellt (Entscheidung 20.12.2026, Vorrang hat das Update von Pi 5 und AMR): Fahrversuche gegen Kapitel 6 (J5), Brueckenmessung A1-B2 und ein echter Aufruf der Gemini-API (Schicht 3).
- Zeitabgleich und Abschaltung (20.12.2026 abends, aufgebockt): Beide Knoten gleichen ihre Uhr jetzt alle 10 s mit dem Agenten ab (`docs/firmware.md`, Abschnitt Zeitstempel und Zeitabgleich); auf dem Pi gebaut und geflasht (Hash-Pruefung bestanden). Anlass: In J4 drifteten die ESP32-Uhren gegen die Pi-Uhr, die Nav2-Range-Layer staute sich auf, und `controller_server` liess sich nur per SIGKILL beenden. Danach blieb der Versatz ueber 24 min zwischen -4 und -7 ms, der Stack endet nach Strg+C in etwa 2 s ohne Eskalation. Die Python-Knoten beenden sich ohne `RCLError` (`rclpy.try_shutdown()`); Fahrtests und `cliff_safety_node` senden ihren Stopp nach Strg+C wieder tatsaechlich. Kurzpruefung der Motorsteuerung ueber den Pfad der Benutzeroberflaeche (`/dashboard_cmd_vel` -> `cliff_safety_node` -> `/cmd_vel`, 0,05 m/s fuer 2 s, Cliff-Sensor mit Karton abgedeckt): Fahrkern folgt, Stopp wirkt. Servos: Befehle erreichen den Sensor-Knoten, der PCA9685 meldet sich und wird laut Heartbeat ohne Mutex-Konflikt beschrieben, eine Bewegung war im Kamerabild trotzdem nicht zu sehen. Die Hardware ist in Ordnung (Servoversorgung und Stecker geprueft, mit `pio run -e servo_test` bewegen sich die Servos); der Fehler tritt nur mit der Firmware `sensor_node` auf und bestand schon vor dem Update auf Jazzy. Ursache offen.
- Werkzeugversionen: Der pre-commit-Hook legt ruff 0.9.10, mypy 2.4.1 und clang-format 23.1.8 fest und gilt auf Mac und Pi gleich. Ein direkter Aufruf ausserhalb des Hooks nutzt die lokale Installation (Pi: clang-format 19.1.7, ruff 0.15.6 im Benutzer-Python); massgeblich ist der Hook. pre-commit selbst: Pi 4.5.1, Mac 4.7.0.
- Seit 20.12.2026 ist das Repository nur noch auf Jazzy ausgelegt (WP-J), seit demselben Abend tragen beide Knoten die Jazzy-Firmware. Humble-Firmware und Jazzy-Container passen nicht zusammen: `sensor_msgs/Range` hat unter Jazzy das zusaetzliche Feld `variance`, `/range/front` einer Humble-Firmware ist fuer den Jazzy-Agenten nicht lesbar (Ultraschall-Stopp der Sicherheitslogik faellt aus). Der Rueckweg auf Humble braucht deshalb Image und Firmware zusammen (WP-J, Abschnitt 4.2).
- Benutzeroberflaeche: Das Zertifikat `dashboard/amr.local+5.pem` (gitignored, auf Pi und Entwicklungsrechner) stammt seit 20.12.2026 von der mkcert-CA des MacBook (mkcert 1.4.4, gueltig bis 03/2029, Namen und Adressen wie zuvor); vorher von der CA des iMac (Sicherung auf dem Pi unter `~/wartung-2026-12/zertifikat-imac-ca/`). WebSocket (9090) und MJPEG (8082) nutzen dasselbe Zertifikat. Ein Rechner ohne diese CA erhaelt eine Zertifikatswarnung fuer `https://amr.local:5173`; Abhilfe: das oeffentliche CA-Zertifikat (`rootCA.pem` aus `mkcert -CAROOT`, nie `rootCA-key.pem`) dort als vertrauenswuerdig eintragen. Fuer den iMac steht das noch aus.

---

## 13) Ablage im Repo (PR-freundlich)

Empfohlen:

- `hardware/docs/hardware-setup.md` (dieses Dokument)
- `hardware/schaltplan.pdf` (Schaltplan)
- `mcu_firmware/drive_node/include/config_drive.h` (Pin-Mapping + Parameter)
- `hardware/docs/kosten.md` (Kosten/Teileliste)

---

## Anhang A: Entscheidungen (fuer Zukunftssicherheit)

- **12 V Motor-Rail** (3S) beibehalten -> kompatibel zu vielen DC-Motoren/Peripherie.
- **Pi separat** ueber eigenen 5-V-Regler (USB-C, 5 A) -> stabiler ROS-Host.
- **Quadratur-Encoder (A+B)** aktiv: Phase B wurde nachgezogen, Richtungserkennung erfolgt aus Phasenversatz statt PWM-Ansteuerung. 2x-Zaehlung (~748 Ticks/Rev) verdoppelt die Aufloesung gegenueber dem urspruenglichen A-only-Design.
