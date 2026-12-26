---
title: Zwei-Ebenen-Architektur
description: Dual-Core FreeRTOS Pattern und Sicherheitsarchitektur der AMR-Plattform.
---

# Zwei-Ebenen-Architektur

Zeitkritische Low-Level-Funktionen bleiben auf den MCU-Knoten (Ebene A). Koordination, Kartierung und Navigation bleiben auf dem Pi 5 (Ebene B).

## Dual-Core-Pattern (ESP32-S3)

Beide MCU-Knoten nutzen FreeRTOS mit fester Core-Zuordnung:

### Drive-Knoten

- **Core 0:** micro-ROS Executor — Subscriber (`/cmd_vel`, `/hardware_cmd`, `/battery_shutdown`), Publisher (`/odom` 20 Hz), LED-Steuerung
- **Core 1:** `controlTask`, Grundtakt 100 Hz — CAN-Empfang und Freigabepruefung in jedem Takt, Encoder, PID-Regelschleife und CAN-Send mit 50 Hz

### Sensor-Knoten

- **Core 0:** micro-ROS Executor — Subscriber (`/servo_cmd`, `/hardware_cmd`, `/odom`), Publisher (`/range/front` 10 Hz, `/cliff` 20 Hz, `/imu` 50 Hz, `/battery` 2 Hz, `/battery_shutdown` 2 Hz), LED-Anzeige
- **Core 1:** `sensorTask` (Prioritaet 3) — Cliff 100 Hz, Ultraschall 10 Hz, CAN-Send und -Empfang; `busTask` (Prioritaet 2) — IMU 100 Hz, INA260 20 Hz, Servos 50 Hz

### Synchronisation

- **Spinlock `mux`** (`portMUX_TYPE`): Schuetzt kurze Kopien im RAM zwischen Core 0 und Core 1, keine Ein- oder Ausgabe im geschuetzten Abschnitt
- **I2C-Bus** (nur Sensor-Knoten): Nach dem Start greift nur `busTask` darauf zu, lesend und schreibend; Zeitgrenze 3 ms je Transfer, kein Mutex

Einzelheiten: [FreeRTOS-Architektur](../firmware/freertos.md)

### Watchdog

Core 0 prueft in jedem Durchlauf von `loop()` einen Zaehler von Core 1. Steht er laenger als 50 Durchlaeufe still, schaltet der Drive-Knoten die Motoren ab; der Sensor-Knoten zeigt den Fehler per LED. Eine feste Zeitbasis gibt es nicht.

## Sicherheitsarchitektur

Der AMR implementiert sechs gestaffelte Sicherheitsebenen. Die ersten vier liegen auf Ebene A (MCU), die fuenfte auf Ebene B (ROS2), die sechste auf Ebene B (Benutzeroberflaeche):

| Ebene | Mechanismus | Ausloeser | Latenz | Abhaengigkeit |
|-------|-------------|-----------|--------|---------------|
| 1 | MCU Failsafe-Timer | Kein `/cmd_vel` > 500 ms | gemessen ≤ 521 ms | Keine (lokal auf Fahrkern) |
| 2 | Batterie-Unterspannung | < 9.5 V (Hysterese +0.3 V), Messfehler oder kein Batteriestatus fuer 1500 ms | gemessen ≤ 98 ms (Unterspannung) | Sensor- und Sicherheitsbasis, INA260 |
| 3 | CAN-Notstopp | Cliff (0x120), Battery-Shutdown (0x141) oder 0x120 fehlt laenger als 200 ms | gemessen ≤ 48 ms (Cliff), ≤ 278 ms (Ausfall) | CAN-Bus, kein Pi 5 noetig |
| 4 | Inter-Core-Watchdog | 50 Durchlaeufe von `loop()` ohne Fortschritt auf Core 1 | nicht gemessen | Lokal auf Fahrkern |
| 5 | Cliff-Safety-Knoten (ROS2) | `/cliff` OR `/range/front` < 100 mm OR Sensorwert aelter als 0,5 s (nur Vorwaertsfahrt) | 2,0 ms auf dem Pi 5 von `/cliff` bis Nullbefehl, dem Knoten nicht eindeutig zugeordnet, Messung zu wiederholen | Pi 5, Docker, micro-ROS |
| 6 | Dashboard Deadman-Timer | Weder Heartbeat noch Fahrbefehl > 300 ms | gemessen hoechstens 348,2 ms bis Nullbefehl, ohne WLAN | Netzwerk, Browser |

Die Messwerte der Ebenen 1 bis 3 stammen vom 25.12.2026 (aufgebockt, Firmware 4.2.0 und 3.2.0) und sind obere Schranken, weil der Drive-Knoten die Motor-PWM nur alle 100 ms meldet. Der Messwert der Ebene 5 stammt vom Maerz 2026 (Firmware 4.0.0 und 3.0.0, ROS 2 Humble), der der Ebene 6 vom 26.12.2026 (aufgebockt, 10 Laeufe). Nach jeder Sperre der Ebenen 1 bis 3 faehrt der Roboter erst mit einem neuen Fahrbefehl weiter.

Zusaetzliche MCU-Schutzmechanismen:

- **Hard-Stop:** Bei |tv| < 0.01 und |tw| < 0.01 wird die PID-Rampe umgangen, die PWM ist im naechsten Takt (10 ms) null
- **PID-Stillstandserkennung:** Sollwert nahe Null → PID umgehen, PWM = 0

Die Ebenen sind redundant: Faellt Ebene B aus, schuetzen Ebenen 1–4 auf MCU-Ebene.
