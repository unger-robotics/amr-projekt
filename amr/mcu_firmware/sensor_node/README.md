# ESP32 AMR Sensor-Node

Echtzeit-Firmware fuer die Umgebungssensorik, IMU, Batterieueberwachung und Servo-Steuerung eines autonomen mobilen Roboters (AMR). Publiziert Ultraschall, Cliff, IMU, Batteriestatus und Battery-Shutdown ueber micro-ROS/UART an einen Raspberry Pi 5.

## Hardware-Voraussetzungen

| Komponente | Typ | Anschluss |
|---|---|---|
| Mikrocontroller | Seeed Studio XIAO ESP32-S3 | USB-CDC (micro-ROS) |
| Ultraschall-Sensor | HC-SR04 | Trigger GPIO 1 (D0), Echo GPIO 2 (D1, Spannungsteiler 5 V --> 3.3 V) |
| Cliff-Sensor | MH-B (YL-63) IR-Reflexionssensor | GPIO 3 (D2), HIGH = Abgrund |
| IMU | MPU6050 (GY-521) | I2C 0x68 (AD0=GND) |
| Leistungsmonitor | INA260 | I2C 0x40 (A0=GND, A1=GND) |
| Servo-PWM | PCA9685 (16-Kanal) | I2C 0x41 (A0-Loetbruecke geschlossen) |
| Servos | 2 x MG996R (Pan Kanal 0, Tilt Kanal 1) | PCA9685 PWM-Ausgaenge |
| CAN-Transceiver | SN65HVD230 (3.3 V) | GPIO 43 TX / GPIO 44 RX |
| Akku | Samsung INR18650-35E 3S1P (11.1 V nom., 3.35 Ah) | Ueberwacht via INA260 |

Pin-Belegung und alle Sensorparameter sind in `include/config_sensors.h` definiert.

### I2C-Bus (400 kHz Fast-mode, GPIO 5 SDA / GPIO 6 SCL)

| Adresse | Geraet | Zugriff |
|---|---|---|
| `0x40` | INA260 (Batterie) | 20 Hz, nur neue Messungen |
| `0x41` | PCA9685 (Servo-PWM) | 50 Hz bei Freigabe, Ruecklesen beider Kanaele |
| `0x68` | MPU6050 (IMU) | 100 Hz intern, 50 Hz Ausgabe |

Nach der Initialisierung bedient nur `busTask` den I²C-Bus. Das konfigurierte
Zeitlimit pro Transfer betraegt 3 ms.

## Build & Flash

[PlatformIO](https://platformio.org/) ist erforderlich. **Wichtig:** Immer `-e <environment>` angeben — ohne `-e` flasht PlatformIO ALLE Environments, das letzte ueberschreibt die vorherigen.

```bash
pio run -e sensor_node                       # Kompilieren
pio run -e sensor_node -t upload -t monitor  # Upload + Monitor (921600 Baud, /dev/amr_sensor)
pio run -e servo_test -t upload -t monitor   # Servo-Kalibrierung Pan/Tilt (ohne micro-ROS)
```

Der erste Build laedt und kompiliert die micro-ROS-Libraries (~15 Min). Folgebuilds sind gecached.

### Library-Abhaengigkeiten

| Library | Version | Verwendung |
|---|---|---|
| micro-ROS (GitHub) | Jazzy | Serial Transport, ROS2 Client |
| Adafruit BusIO | ^1.14.1 | I2C-Abstraktion (transitive Abhaengigkeit) |
| Adafruit INA260 | ^1.5.0 | Transitive Abh. — eigener Header-Only-Treiber `ina260.hpp` |
| Adafruit MPU6050 | ^2.2.6 | Transitive Abh. — eigener Header-Only-Treiber `mpu6050.hpp` |
| Adafruit PWM Servo | ^3.0.2 | Transitive Abh. — eigener Header-Only-Treiber `pca9685.hpp` |
| Adafruit Unified Sensor | ^1.1.13 | Transitive Abhaengigkeit |

Die Adafruit-Libraries sind als PlatformIO-Abhaengigkeiten deklariert, die eigentlichen Treiber sind eigene Header-Only-Implementierungen in `include/`.

## Architektur

Auf Core 1 laufen zwei Tasks im 10-ms-Raster. `sensorTask` prueft mit hoeherer
Prioritaet Kante und Messalter, bedient Ultraschall und CAN. `busTask` uebernimmt
I²C und die lokale Abschaltlogik. Core 0 bearbeitet micro-ROS und die LED.
Kurze kritische Abschnitte schuetzen die RAM-Kopien der Daten.

### Initialisierungs-Reihenfolge

1. Nach 2 s USB-Stabilisierung den Bus mit 400 kHz starten.
2. Beim PCA9685 alle Ausgaenge sperren, Konfiguration und Kanaele pruefen.
3. MPU6050 einrichten und 500 Gyroproben im Stillstand erfassen.
4. INA260 initialisieren. Bis zur Freigabe bleiben die Aktoren gesperrt.
5. GPIO, Echo-Interrupt, CAN und die Tasks starten. Erst dann auf den Agenten warten.

### Stellbefehle

`/servo_cmd` und CAN `0x150` aktualisieren die Sollwinkel im RAM.
`/hardware_cmd` setzt die Schrittweite. Die Rampe bewegt sich erst nach
einem bestaetigten Schreibvorgang weiter. [Zeitplanung und Pruefungen](../../../docs/firmware/freertos.md)

### ISR-basierter Ultraschall (HC-SR04)

Nicht-blockierend, ersetzt frueheres `pulseIn()`:

```
sonar.trigger()  -->  10 µs Puls auf Trigger-Pin (kehrt sofort zurueck)
                      Echo-Pin ISR (IRAM_ATTR, GPIO-Register-Zugriff):
                        Rising Edge: us_echo_start = micros()
                        Falling Edge: us_echo_end = micros(), us_meas_ready = true
sonar.tryRead()  -->  Prueft us_meas_ready, berechnet Distanz oder Timeout
```

ISR-Variablen sind volatile Globals in `main.cpp` (nicht im Namespace — IRAM_ATTR Linker-Constraint). GPIO-Zustand via `(GPIO.in >> pin) & 0x1` (kein `digitalRead()` in ISR).

### Module (Header-only, `include/`)

| Datei | Namespace | Aufgabe |
|---|---|---|
| `config_sensors.h` | `amr::*` | Zentrale Konfiguration: HAL-Pins, I2C, Timing, Sensorik, Batterie, Servo, CAN |
| `range_sensor.hpp` | `amr::hardware` | HC-SR04 non-blocking Trigger/Echo mit ISR-Integration, `trigger()` + `tryRead()` |
| `cliff_sensor.hpp` | `amr::hardware` | MH-B IR-Reflexionssensor, `isCliffDetected()` (HIGH = Abgrund) |
| `mpu6050.hpp` | `amr::drivers` | MPU6050 I2C-Treiber: ±2g Accel, ±250 deg/s Gyro, Bias-Kalibrierung, zeitabhaengiger Komplementaerfilter |
| `sensor_bus.hpp` | `amr::sensors` | Batterieueberwachung, Servo-Rampe, IMU, Fehlerbehandlung |
| `i2c_bus.hpp` | `amr::i2c` | Transfer und Laengenpruefung |
| `stop_event.hpp` | `amr::sensors` | Zustandswechsel und erneutes Senden |
| `ina260.hpp` | `amr::drivers` | TI INA260 I2C-Leistungsmonitor: Spannung (1.25 mV LSB), Strom (1.25 mA LSB), Leistung (10 mW LSB), Unterspannungs-Alert |
| `pca9685.hpp` | `amr::drivers` | NXP PCA9685 I2C-Servo-PWM: `writePair()` mit Ruecklesen, `allOff()` mit Kanalpruefung |
| `twai_can.hpp` | `amr::drivers` | TWAI CAN-Bus: TX (Range, Cliff, IMU, Battery, Heartbeat) + RX (Servo 0x150) |

## ROS2-Topics

### Publisher

| Topic | Typ | Rate | QoS | Beschreibung |
|---|---|---|---|---|
| `/range/front` | `sensor_msgs/Range` | 10 Hz | Reliable | Ultraschall-Entfernung (0.02-4.0 m), Frame: `ultrasonic_link` |
| `/cliff` | `std_msgs/Bool` | 20 Hz | Reliable | Cliff-Erkennung (true = Abgrund) |
| `/imu` | `sensor_msgs/Imu` | 50 Hz | Reliable | Accel + Gyro + fusioniertes Heading, Frame: `base_link` |
| `/battery` | `sensor_msgs/BatteryState` | 2 Hz | Reliable | Spannung, Strom, SOC (lineare Schaetzung), Frame: `base_link` |
| `/battery_shutdown` | `std_msgs/Bool` | 2 Hz / Event | Reliable | true bei Sperre, false nach drei Messungen ueber 9,8 V |

### Subscriber

| Topic | Typ | Beschreibung |
|---|---|---|
| `/servo_cmd` | `geometry_msgs/Point` | x=Pan-Winkel (45-135 deg), y=Tilt-Winkel (80-135 deg) |
| `/hardware_cmd` | `geometry_msgs/Point` | y=Servo-Ramp-Speed (1.0-10.0 deg/Step) |
| `/odom` | `nav_msgs/Odometry` | Encoder-Heading fuer IMU-Komplementaerfilter (2% Gewichtung) |

## Konfiguration (`include/config_sensors.h`)

Alle Parameter in C++-Namespaces mit `inline constexpr` und `static_assert` Compile-Time-Validierung.

### Ultraschall (HC-SR04)

| Parameter | Namespace | Wert | Beschreibung |
|---|---|---|---|
| `speed_of_sound_m_s` | `amr::sensor` | 343.2 m/s | Bei 20 Grad C, trockene Luft |
| `us_min_range_m` | `amr::sensor` | 0.02 m | Minimale Messdistanz |
| `us_max_range_m` | `amr::sensor` | 4.0 m | Maximale Messdistanz |
| `us_timeout_us` | `amr::timing` | 20000 µs | Echo-Timeout (~3.4 m Hin+Rueck) |
| `us_publish_hz` | `amr::timing` | 10 Hz | Trigger- und Publish-Rate |

### IMU (MPU6050)

| Parameter | Namespace | Wert | Beschreibung |
|---|---|---|---|
| `complementary_alpha` | `amr::imu` | 0,98995 | Gewicht bei 10 ms |
| `gyro_sensitivity` | `amr::imu` | 131.0 LSB/(deg/s) | ±250 deg/s Bereich |
| `accel_sensitivity` | `amr::imu` | 16384.0 LSB/g | ±2g Bereich |
| `calibration_samples` | `amr::imu` | 500 | Gyro-Bias beim Start |
| `imu_sample_hz` | `amr::timing` | 100 Hz | Abtastrate (Soll) |

### Batterie (INA260 + Samsung INR18650-35E 3S1P)

| Parameter | Namespace | Wert | Beschreibung |
|---|---|---|---|
| `pack_charge_max_v` | `amr::battery` | 12.60 V | 3S Ladeschlussspannung, SOC 100 % |
| `measurement_max_v` | `amr::battery` | 13.0 V | Hoechster gueltiger Messwert, darueber Sperre (kein Ueberladeschutz) |
| `threshold_motor_shutdown_v` | `amr::battery` | 9.5 V | Motoren + Servos aus |
| `soc_empty_v` | `amr::battery` | 7.5 V | SOC 0 % (nur Rechengroesse, keine Abschaltung) |
| `threshold_hysteresis_v` | `amr::battery` | 0.3 V | Wiedereinschalt-Hysterese |
| `capacity_design_ah` | `amr::battery` | 3.35 Ah | Design-Kapazitaet |
| `fuse_rating_a` | `amr::battery` | 10 A | KFZ-Flachsicherung |

SOC-Schaetzung via linearer Interpolation zwischen `soc_empty_v` (0 %) und `pack_charge_max_v` (100 %).

Bei weniger als 9,5 V, Messfehler oder ab 150 ms Messalter sperrt der Knoten
die Servo-PWM und meldet den Stopp ueber CAN 0x141 sowie `/battery_shutdown`.
Drei aufeinanderfolgende Messungen ueber 9,8 V sind zum Start und zur erneuten
Freigabe noetig. Eine elektrische Trennung des Akkus erfolgt dabei nicht.
Bei blockiertem I²C ist die PWM-Abschaltung unbestaetigt.

### Servo (PCA9685 + 2 x MG996R)

| Parameter | Namespace | Wert | Beschreibung |
|---|---|---|---|
| `ch_pan` / `ch_tilt` | `amr::servo` | 0 / 1 | PCA9685-Kanaele |
| `ticks_min` / `ticks_max` | `amr::servo` | 123 / 492 | PWM-Bereich fuer 0-180 deg |
| `pca_prescale` | `amr::servo` | 121 | ~50 Hz PWM-Frequenz |
| `ramp_deg_per_step` | `amr::servo` | 2.0 deg | Standard-Ramp-Geschwindigkeit |
| `pan_offset_deg` | `amr::servo` | +8 deg | Kalibrierung (90 deg = geradeaus) |
| `tilt_offset_deg` | `amr::servo` | +1 deg | Kalibrierung |
| Pan-Bereich | `amr::servo` | 45-135 deg | Logisch, vor Offset |
| Tilt-Bereich | `amr::servo` | 80-135 deg | Logisch, vor Offset |

`/hardware_cmd` skaliert das y-Feld von 1 bis 10 auf 0,5° bis 5° je 20 ms.

## Safety-Mechanismen

| Mechanismus | Beschreibung |
|---|---|
| **Inter-Core Watchdog** | Core 0 ueberwacht `shared.heartbeat` |
| **Batterie** | Start gesperrt, Messfehler und Unterspannung loesen Stopp aus |
| **Servoausgaenge** | `allOff()` bis zur Bestaetigung wiederholen, nach Stellfehler neu initialisieren |
| **Servo-Diagnostik via CAN** | Heartbeat 0x1F0 meldet I2C-Fehler und Servo-Write-Erfolge (8 Bytes) |
| **ISR-Timeout** | Ultraschall-Echo > 20 ms --> max_range + 0.01 m (ungueltig) |

### LED-Status (Interne Onboard-LED, GPIO 21, Active Low)

| Zustand | Pattern | Bedeutung |
|---|---|---|
| Agent-Suche | Langsames Blinken (100/900 ms) | Firmware wartet auf micro-ROS Agent |
| Init-Fehler | 4 s schnelles Blinken (200/200 ms) | micro-ROS Init fehlgeschlagen, danach Neustart |
| Normal | Heartbeat-Toggle (~400 ms) | `loop()` laeuft |
| Watchdog-Alarm | Dauer-An | Core 1 blockiert |
| Publish-Fehler | Dauer-An | `rcl_publish` Rueckgabefehler |

## CAN-Bus (TWAI, parallel zu micro-ROS)

Alle Sensor-Daten werden zusaetzlich via CAN 2.0B (1 Mbit/s, SN65HVD230) gesendet. CAN-Init-Fehler sind nicht fatal — die Firmware laeuft ohne Transceiver weiter. Alle CAN-Sends laufen auf Core 1 (`sensorTask`), damit sie unabhaengig vom micro-ROS-Verbindungsstatus arbeiten.

| CAN-ID | Laenge | Inhalt | Soll-Rate | Messung vor Umbau |
|---|---|---|---|---|
| `0x110` | 4 B | HC-SR04 Distanz [float32 LE, m] | 10 Hz | 10,0 Hz |
| `0x120` | 1 B | Cliff-Status (0x00=OK, 0x01=Cliff) | 20 Hz + Aenderung | 20,0 Hz |
| `0x130` | 8 B | IMU: ax,ay,az [int16 mg] + gz [int16 0.01 rad/s] | 50 Hz | 50,0 Hz |
| `0x131` | 4 B | IMU Heading [float32 LE, rad] | 50 Hz | 50,0 Hz |
| `0x140` | 6 B | Batterie: V [uint16 mV] + I [int16 mA] + P [uint16 mW] | 2 Hz | 2,0 Hz |
| `0x141` | 1 B | Battery Shutdown (0x00=OK, 0x01=Shutdown) | 1 Hz + Aenderung | Event |
| `0x1F0` | 8 B | Heartbeat: Flags + Uptime + I2C/Servo-Diagnostik (s.u.) | 1 Hz | 1,0 Hz |

### Empfangen (Pi 5 --> Sensor-Node, Servo-Steuerung via CAN)

| CAN-ID | Laenge | Inhalt | Beschreibung |
|---|---|---|---|
| `0x150` | 4 B | Pan [int16 LE, 0.1 deg] + Tilt [int16 LE, 0.1 deg] | Redundanzpfad fuer `/servo_cmd` |

CAN-RX laeuft in Core 1 (`sensorTask`), schreibt in `shared.cmd` (identisch zu micro-ROS Callback). `can_bridge_node.py` subscribed `/servo_cmd` und sendet CAN-Frame 0x150.

### Heartbeat-Diagnostik (0x1F0, 8 Bytes)

| Byte | Inhalt | Beschreibung |
|---|---|---|
| 0 | Flags [uint8] | Bit 0: IMU OK, Bit 1: INA260 OK, Bit 2: PCA9685 OK, Bit 3: Bat-Shutdown, Bit 4: Core1 OK, Bit 6-7: Neustartgrund (0 normal, 1 Absturz, 2 Watchdog, 3 Brownout) |
| 1 | Uptime [uint8] | Sekunden mod 256 |
| 2-3 | i2c_errors [uint16 LE] | Sensor-Initialisierungs- und Lesefehler, maximal 65535 |
| 4-5 | servo_contention [uint16 LE] | Fehler bei Initialisierung, Stellauftrag oder Abschaltung |
| 6-7 | servo_ok [uint16 LE] | Durch Ruecklesen bestaetigte Stellauftraege |

Gemessene Raten (CAN-Validierungstest, 31.03.2026, 30 s Aufnahme, 5604 Frames) treffen die Soll-Raten innerhalb 25 % Toleranz. Siehe `planung/messprotokoll_can.md`.

## Diagnose-Environment: `servo_test`

Interaktives Servo-Kalibrierungsprogramm (`src/servo_test.cpp`) ohne micro-ROS:

| Befehl | Aktion |
|---|---|
| `p` / `t` | Achse waehlen (Pan / Tilt) |
| `+` / `-` | ±1 deg |
| `f` / `b` | ±0.5 deg (Feineinstellung) |
| Zahl + Enter | Direkte Winkelposition (z.B. `92`) |
| `c` | Aktuelle Neutralposition ausgeben |

Eigenstaendiger PCA9685-Test ohne Akkuueberwachung und micro-ROS. Nur am separat versorgten Pruefstand verwenden. Rohwinkel ohne Offsets werden erst nach Ruecklesen bestaetigt. Bei Fehler wird die Kalibrierung abgebrochen und die PWM-Abschaltung wiederholt.

## Hinweise

- **C++17**: Kompiliert mit `-std=gnu++17` (GCC 8.4.0). `std::clamp` und `inline constexpr` verfuegbar.
- **Kein Reconnect**: Nach Agent-Verlust muss der ESP32 per Reset neu verbunden werden.
- **USB-CDC**: `-DARDUINO_USB_CDC_ON_BOOT=1` — Serial ist USB, nicht UART0.
- **I2C in Callbacks**: Verboten. Deferred-Pattern (Callback --> RAM-Struct --> busTask --> I2C) ist Pflicht.
- **ISR-Constraint**: `IRAM_ATTR`-Funktionen muessen im globalen Scope liegen (kein Namespace). Volatile ISR-Variablen als Globals in `main.cpp`.

## Lizenz

MIT -- siehe [`amr/LICENSE`](../../LICENSE).
