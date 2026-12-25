---
title: Hardware-Stueckliste
description: Verbaute Hardware-Komponenten der AMR-Plattform mit Spezifikationen.
---

# Hardware-Stueckliste

## Recheneinheiten

| Komponente | Spezifikation | Funktion |
|------------|---------------|----------|
| Raspberry Pi 5 | 8 GB RAM, Debian Trixie | ROS2, SLAM, Navigation, Docker |
| Seeed XIAO ESP32-S3 (x2) | Dual-Core 240 MHz, 8 MB Flash, 8 MB PSRAM, 802.11 b/g/n 2,4 GHz, BLE 5.0 | Drive-Knoten + Sensor-Knoten |
| Hailo-8L | 13 TOPS, M.2 PCIe Gen 3 (am Pi 5 via PCIe 2.0 x1), 1,5 W typ. / 6,6 W max. | KI-Beschleuniger (YOLOv8) |

## Antrieb

| Komponente | Spezifikation | Funktion |
|------------|---------------|----------|
| JGA25-370 Motoren (x2) | Uebersetzung 1:34, Hall-Encoder 11 CPR | Differentialantrieb |
| Cytron MDD3A | Dual-Channel, 3 A | Motortreiber |
| Raddurchmesser | 65.67 mm (kalibriert) | — |
| Spurbreite | 178.0 mm (Mitte-Mitte) | — |
| Ticks/Umdrehung | 748.6 (L) / 747.2 (R) | kalibriert |

## Sensorik

| Komponente | Spezifikation | Funktion |
|------------|---------------|----------|
| RPLIDAR A1 | 360 Grad, 12 m, ~5,5 Hz typ. (gemessen: 7,4 bis 7,7 Hz), USB | LiDAR (Lokalisierung und Kartierung) |
| MPU-6050 | 6-Achsen, I2C (0x68) | IMU (Beschleunigung + Gyroskop) |
| INA260 | I2C (0x40), 1.25 mA/mV LSB | Batterieueberwachung |
| HC-SR04 | 0.02–4.00 m, ISR-basiert | Ultraschall (Hinderniserkennung) |
| MH-B IR | GPIO-Poll 100 Hz, Ausgabe 20 Hz | Cliff-Sensor (Kantenerkennung) |

## Kamera und Vision

| Komponente | Spezifikation | Funktion |
|------------|---------------|----------|
| RPi Global Shutter IMX296 | CSI (22→15 Pin Adapter) | Kamera |
| PCA9685 | I2C (Default 0x40, hier 0x41 via A0=HIGH zur Konfliktvermeidung mit INA260), 16-Kanal PWM | Servo-Controller |
| TowerPro MG996R (x2) | 11 kg·cm @ 6 V, 0-159° | Pan/Tilt Servos |

## Audio und Sprache

| Komponente | Spezifikation | Funktion |
|------------|---------------|----------|
| MAX98357A | I2S, 3 W | Verstaerker + Lautsprecher |
| ReSpeaker Mic Array v2.0 | XMOS XVF-3000, USB | Mikrofonarray (DoA/VAD) |

## Stromversorgung

| Komponente | Spezifikation | Funktion |
|------------|---------------|----------|
| Samsung INR18650-35E (x3) | 3S1P, 11,1 V Nennspannung, 12,6 V voll geladen, 3,35 Ah (min) / 3,5 Ah (nom) | Akkupack ohne BMS |
| Hauptsicherung | 10 A | Ueberstromschutz |
| Hauptschalter | — | Trennt den Akku |
| F23J5V5A1S-C | 5 V, 5 A | Versorgung des Pi 5 |
| Pololu D36V50F6 | 6 V, 5,5 A | Versorgung der Servos |

## Kommunikation

| Komponente | Spezifikation | Funktion |
|------------|---------------|----------|
| USB-C (x2) | micro-ROS UART, 921600 Baud | Serielle MCU-Verbindung |
| SN65HVD230 (x2) | CAN 2.0B, 1 Mbit/s | CAN-Transceiver |
| MCP2515 | SPI, SocketCAN | CAN-Interface (Pi 5) |

## Weitere Hardware

| Komponente | Spezifikation | Funktion |
|------------|---------------|----------|
| SMD 5050 LED-Streifen | 12 V, via IRLZ24N MOSFET, LEDC | Beleuchtung |
| ArUco-Marker (ID 0) | 10 cm, gedruckt | Docking-Referenz |
