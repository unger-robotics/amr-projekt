---
description: >-
  Referenzdokumentation fuer die MCU-Firmware auf beiden ESP32-S3-Knoten
  mit Modulen und Konfiguration.
---

# Firmware

## Ueberblick

Die MCU-Firmware laeuft auf zwei Seeed Studio XIAO ESP32-S3 (Dual-Core Xtensa LX7, 240 MHz, 8 MB Flash, 8 MB PSRAM). Jeder Knoten ist ein eigenstaendiges PlatformIO-Projekt mit statisch kompilierter micro-ROS-Library. Kommunikation mit dem Raspberry Pi 5 ueber micro-ROS/UART (921600 Baud).

| Knoten | Verzeichnis | Funktion | Grundtakt |
|--------|-------------|----------|---------------|
| **Drive-Knoten** | `amr/mcu_firmware/drive_node/` | Antrieb, PID, Encoder, Odometrie, LED | 100 Hz (PID 50 Hz) |
| **Sensor-Knoten** | `amr/mcu_firmware/sensor_node/` | IMU, Ultraschall, Cliff, Batterie, Servo | 100 Hz |

## Dual-Core-Pattern (FreeRTOS)

Core 0 fuehrt micro-ROS und die LED-Anzeige aus. Core 1 uebernimmt CAN und die
zeitkritischen Aufgaben im 10-ms-Raster. Auf dem Sensor-Knoten ist `busTask`
nach dem Start allein fuer I²C zustaendig. `sensorTask` prueft mit hoeherer Prioritaet
Kante und Alter der Batteriespannung. Auf dem Drive-Knoten prueft `controlTask`
die Freigabe vor jeder Ausgabe und regelt jeden zweiten Takt.

## Zeitstempel und Zeitabgleich

Die Knoten stempeln `/odom`, `/imu`, `/range/front` und `/battery` beim Publizieren auf Core 0 mit `rmw_uros_epoch_nanos()`, also mit der beim Agenten abgeglichenen Pi-Zeit. Der Abgleich (`rmw_uros_sync_session`) laeuft einmal in `setup()` und seit 20.12.2026 zusaetzlich alle 10 s in `loop()` (`amr::timing::time_sync_period_ms`, Zeitlimit 10 ms). Ohne Neuabgleich driften die ESP32-Uhren gegen die Pi-Uhr (Stackpruefung J4: 49 ms nach 17 min); TF-Abfragen mit gemischten Zeitbasen (`odom -> base_link` aus dem Drive-Knoten, `/range/front` aus dem Sensor-Knoten, `/scan` vom Pi) scheitern dann, und die Range-Layer von Nav2 staut sich auf. Mit Neuabgleich blieb der Versatz ueber 24 min zwischen -4 und -7 ms (Befund B-V5 in `docs/plan/bericht-k7v-phase0.md`).

## Schluesselmodule

**Drive-Knoten** (kein I2C):

- `robot_hal.hpp` — Motorsteuerung (Cytron MDD3A), PWM (LEDC), Encoder-ISR (Quadratur)
- `pid_controller.hpp` — PID-Regler mit Anti-Windup (Kp=0,4, Ki=0,1, Kd=0,0)
- `diff_drive_kinematics.hpp` — Inverskinematik (v, w) → (v_l, v_r), Odometrie-Integration
- `drive_safety.hpp` — Freigabepruefung vor jeder Ausgabe (Kante, Batterie, Zeitgrenzen)

**Sensor-Knoten** (I2C-Bus 400 kHz: MPU6050 0x68, INA260 0x40, PCA9685 0x41 via A0-Loetbruecke):

- `mpu6050.hpp` — 6-Achsen IMU, Komplementaerfilter (alpha ≈ 0,98995 je 10 ms, entspricht 0,98 je 20 ms)
- `range_sensor.hpp` — HC-SR04 Ultraschall, ISR-basiert (nicht-blockierend)
- `cliff_sensor.hpp` — MH-B IR Cliff-Sensor, GPIO-Poll
- `ina260.hpp` — Batterieueberwachung (Spannung, Strom, Leistung)
- `pca9685.hpp` — 16-Kanal PWM Servo-Controller, Pan/Tilt
- `i2c_bus.hpp`, `sensor_bus.hpp` — gepruefte I2C-Transfers, Ablauf im `busTask`, Batteriesperre
- `stop_event.hpp` — Stoppmeldungen, die bis zum Versand erhalten bleiben

Beide Knoten: `twai_can.hpp` — CAN 2.0B senden und empfangen (TWAI, 1 Mbit/s), Wiederanlauf nach bus-off. Der Drive-Knoten sendet 0x200–0x2FF und empfaengt 0x120 und 0x141, der Sensor-Knoten sendet 0x110–0x1F0 und empfaengt 0x150.

Gemeinsame Header in `amr/mcu_firmware/common/`: `node_health.hpp` (Neustartgrund), `ros_topics.hpp` (QoS und Zeitgrenzen), `usb_transport.hpp` (USB-Sendeweg) und `xrce_heartbeat.hpp` (Rueckfrage beim Agenten).

## Build-Einschraenkungen

- **C++17** (`-std=gnu++17`), `inline constexpr` Konfiguration mit `static_assert`
- **Keine dynamische Allokation** zur Laufzeit
- **ISR:** `IRAM_ATTR`, globaler Scope, volatile Globals
- **Kein I2C in Callbacks:** Deferred-Pattern (Callback → RAM-Struct → `busTask` → I2C)
- **micro-ROS QoS:** Reliable fuer Nachrichten > 512 Bytes (XRCE-DDS MTU, keine Best-Effort-Fragmentierung)

---

## Unterseiten

Die Firmware-Dokumentation ist in drei Fachseiten gegliedert:

- [FreeRTOS-Architektur](firmware/freertos.md) — Dual-Core-Pattern, Core-Zuordnung, Synchronisation, Watchdog, I2C-Bus
- [micro-ROS-Integration](firmware/micro-ros.md) — Zwei-Node-Architektur, Serial Transport, Build-Befehle, harte Constraints
- [Sensorik und Aktorik](firmware/sensors-actuators.md) — Module beider Knoten (Drive + Sensor), PID, LED, I2C-Geraete, CAN-Bus-Frames

---

## Code-Stil und Linting

- **Sprache:** C++17 (`-std=gnu++17`, GCC 8.4.0)
- **Zeilenlaenge:** 100 Zeichen
- **Einrueckung:** 4 Spaces
- **Klammern:** Attach (K&R)
- **Benennung:** `CamelCase` Klassen, `camelBack` Methoden, `lower_case` Funktionen/Variablen/Parameter
- **Konfiguration:** `.clang-format` (LLVM-basiert)

```bash
clang-format --dry-run --Werror \
    amr/mcu_firmware/drive_node/src/*.cpp \
    amr/mcu_firmware/drive_node/include/*.hpp \
    amr/mcu_firmware/sensor_node/src/*.cpp \
    amr/mcu_firmware/sensor_node/include/*.hpp \
    amr/mcu_firmware/common/*.hpp
```

---

## Abgrenzung

| Bereich | Dokument |
|---------|----------|
| Topic-Definitionen, QoS, TF-Baum | [Topics und TF-Baum](ros2_system.md) |
| CAN-Notstopp-Architektur | [Kommunikation](architecture/communication.md) |
| Serielle Port-Zuordnung (udev) | [Serielle Schnittstellen](serial_port_management.md) |
| Hardware-Spezifikationen | `hardware/docs/` |
| Detaillierte Firmware-Referenz | `amr/mcu_firmware/CLAUDE.md` |
