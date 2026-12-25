---
title: Sensorik und Aktorik
description: Module beider ESP32-S3-Knoten – Motoren, PID, Sensoren, I2C, CAN-Bus.
---

# Sensorik und Aktorik

## Drive-Knoten Module

| Datei | Klasse | Beschreibung |
|---|---|---|
| `robot_hal.hpp` | `RobotHAL` | Motorsteuerung (Cytron MDD3A), PWM (LEDC), Encoder-ISR (Quadratur) |
| `pid_controller.hpp` | `PidController` | PID-Regler mit Anti-Windup (Kp=0.4, Ki=0.1, Kd=0.0) |
| `diff_drive_kinematics.hpp` | `DiffDriveKinematics` | (v, w) → (v_l, v_r), Odometrie-Integration |
| `drive_safety.hpp` | `DriveSafety` | Freigabe vor jeder Ausgabe: Kante, Batterie, Zeitgrenzen, neuer Fahrbefehl nach jeder Sperre |
| `twai_can.hpp` | `TwaiCan` | CAN 2.0B (TWAI, 1 Mbit/s), sendet 0x200–0x2FF, empfaengt 0x120 und 0x141 |

### PID-Regelung (50 Hz, Core 1)

```
Encoder-Ticks → Ist-Geschwindigkeit (m/s) → PID → PWM-Duty → Motor
                                                ↑
                                      Soll-Geschwindigkeit (aus /cmd_vel)
```

### LED-Steuerung (MOSFET-PWM)

SMD 5050 LED-Streifen via IRLZ24N MOSFET, LEDC Kanal 4. Konfigurierbar ueber `/hardware_cmd` (z-Feld = LED-PWM 0–255), ohne Vorgabe aus. Der Streifen ist einfarbig und zeigt keinen Status an; das uebernimmt die interne LED des Moduls (Tabelle in `amr/mcu_firmware/drive_node/README.md`).

## Sensor-Knoten Module

| Datei | Klasse | Beschreibung |
|---|---|---|
| `range_sensor.hpp` | `RangeSensor` | HC-SR04 Ultraschall, ISR-basiert (Trigger/tryRead) |
| `cliff_sensor.hpp` | `CliffSensor` | MH-B IR Cliff-Sensor, GPIO-Poll |
| `mpu6050.hpp` | `MPU6050` | 6-Achsen IMU (I2C, 0x68), Komplementaerfilter (alpha ≈ 0,98995 je 10 ms) |
| `ina260.hpp` | `INA260` | Leistungs-Monitor (I2C, 0x40), Spannung/Strom/Power |
| `pca9685.hpp` | `PCA9685` | 16-Kanal PWM Servo-Controller (I2C, 0x41; Default 0x40, A0=HIGH wegen INA260-Konflikt), Pan/Tilt |
| `i2c_bus.hpp` | – | Lese- und Schreibtransfers mit Pruefung auf Vollstaendigkeit |
| `sensor_bus.hpp` | `SensorBus`, `Power` | Ablauf der I2C-Zugriffe im `busTask`, Batteriesperre |
| `stop_event.hpp` | `Event` | Stoppmeldungen, die bis zum Versand erhalten bleiben |
| `twai_can.hpp` | `TwaiCan` | CAN 2.0B (TWAI, 1 Mbit/s), sendet 0x110–0x1F0, empfaengt 0x150 |

### I2C-Bus (Wire, 400 kHz)

| Geraet | Adresse | Zugriff | Core | Rate |
|--------|---------|---------|------|------|
| MPU6050 | 0x68 | Read | Core 1 | 100 Hz |
| INA260 | 0x40 | Read | Core 1 | 20 Hz |
| PCA9685 | 0x41 (A0-Loetbruecke) | Schreiben und Ruecklesen | Core 1 | 50 Hz bei Freigabe |

### Batterie-Ueberwachung (INA260)

- Spannung, Strom, Leistung mit 20 Hz abfragen, gueltige Daten mit 2 Hz senden
- Unter 9,5 V, bei Messfehler oder ab 150 ms Messalter sperren. Drei Messungen ueber 9,8 V geben wieder frei. [Ablauf und Grenzen](freertos.md)
- Prozentberechnung: Die Firmware schaetzt `percentage` in `/battery` linear zwischen 7.5 V und 12.6 V (`soc_empty_v`, `pack_charge_max_v`). Die Benutzeroberflaeche zeigt dagegen den Ladestand aus der OCV-Tabelle in `dashboard_bridge.py` (9.0 V = 0 %). 0 % loest in keinem Fall eine Abschaltung aus

## CAN-Bus (Optional, TWAI 1 Mbit/s)

Hardware: SN65HVD230 CAN-Transceiver auf beiden Knoten + MCP2515/SocketCAN auf Pi 5.

### Drive-Knoten CAN-Frames (0x200–0x2FF)

| ID | Inhalt | Rate | Bytes |
|---|---|---|---|
| 0x200 | Odom Position (x, y als float32 LE) | 20 Hz | 8 |
| 0x201 | Odom Heading + Speed (yaw, v_linear) | 20 Hz | 8 |
| 0x210 | Rad-Geschwindigkeit (L, R als float32 rad/s) | 10 Hz | 8 |
| 0x220 | Motor-PWM (L, R als int16) | 10 Hz | 4 |
| 0x2F0 | Heartbeat (flags mit Neustartgrund in Bit 6-7, uptime_mod256) | 1 Hz | 2 |

### Sensor-Knoten CAN-Frames (0x110–0x1F0)

| ID | Inhalt | Rate | Bytes |
|---|---|---|---|
| 0x110 | Ultraschall Range (float32 LE, Meter) | 10 Hz | 4 |
| 0x120 | Cliff (uint8: 0=OK, 1=Cliff) | 20 Hz + Aenderung | 1 |
| 0x130 | IMU ax, ay, az (mg) + gz (4x int16) | 50 Hz | 8 |
| 0x131 | IMU Heading (float32) | 50 Hz | 4 |
| 0x140 | Batterie V/I/P (uint16 mV + int16 mA + uint16 mW) | 2 Hz | 6 |
| 0x141 | Battery Shutdown (uint8: 0=OK, 1=Shutdown) | 1 Hz + Aenderung | 1 |
| 0x1F0 | Heartbeat (Flags mit Neustartgrund in Bit 6-7, Uptime, I2C/Servo-Diagnostik) | 1 Hz | 8 |
