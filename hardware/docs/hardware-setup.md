---
title: "Hardware Setup - AMR Platform"
file: "hardware/docs/hardware-setup.md"
status: "active"
updated: "2026-12-25"
scope: "Projekt-Nachschlagewerk (Master-grade Design)"
---

# Hardware Setup - AMR Platform

Dieses Dokument beschreibt den **physischen Aufbau** (Stromversorgung, Verkabelung, Pinbelegung, Inbetriebnahme-Messpunkte) des AMR mit dem Raspberry Pi 5 als Zentralrechner und zwei Mikrocontroller-Knoten:

- **Raspberry Pi 5** (8 GB, Debian Trixie): ROS 2 Jazzy im Docker-Container, micro-ROS-Agenten, Navigation, Lokalisierung und Kartierung
- **Seeed XIAO ESP32-S3 #1, Drive-Knoten (Fahrkern):** Antrieb, PID-Regelung, Odometrie, LED
- **Seeed XIAO ESP32-S3 #2, Sensor-Knoten (Sensor- und Sicherheitsbasis):** Ultraschall, Cliff-Sensor, IMU, Batterieueberwachung, Servos
- **Cytron MDD3A** (Dual-Motortreiber, Dual-PWM) mit 2 x **JGA25-370** (12 V, Getriebe 1:34, Hall-Encoder 11 CPR, Quadratur)
- **Sensorik am Sensor-Knoten:** HC-SR04 (Ultraschall), MH-B/YL-63 (IR-Cliff-Sensor), MPU6050/GY-521 (IMU), INA260 (Spannung und Strom)
- **Pan/Tilt-Kamerakopf:** PCA9685 (I2C-PWM) mit 2 x MG996R, Servoversorgung ueber Pololu D36V50F6 (6 V)
- **CAN-Bus** (1 Mbit/s): SBC-CAN01 (MCP2515 + MCP2562) am Pi 5, je ein SN65HVD230 an beiden Knoten
- **RPLIDAR A1** (USB, CP210x, `/scan`)
- **IMX296 Global-Shutter-Kamera** (CSI) mit Objektiv PT361060M3MP12 (6 mm, CS-Mount), v4l2loopback-Bridge nach `/dev/video10`
- **Hailo-8L** (PCIe, HailoRT 4.23.0) fuer die Objekterkennung
- **Audio:** MAX98357A (I2S-Verstaerker) mit Lautsprecher ADA3351, ReSpeaker Mic Array v2.0 (USB)
- **LED-Streifen** 12 V SMD 5050 (2 Segmente mit je 3 LEDs) ueber IRLZ24N (Low-Side)
- **Energie:** Akkupack 3S1P aus Samsung INR18650-35E ohne BMS, Hauptsicherung 10 A, DC/DC-Wandler fuer den Pi 5 (5 V) und die Servos (6 V)

> Schaltplaene (nur lokal, nicht im Repository, siehe Abschnitt 13): `hardware/schaltplan/amr_ESP32-S3#1_DriveNode.pdf`, `amr_ESP32-S3#2_SensorNode.pdf`, `amr_Raspberry_Pi5.pdf` und `amr_schaltplan_can.pdf` (Stand 03/2026) sowie `schaltplan.pdf` (Spannungsversorgung, Stand 12/2025). Massgeblich fuer Pins und Parameter sind `config_drive.h` und `config_sensors.h`.

---

## 1) Systemuebersicht (Daten- und Leistungsfluss)

### 1.1 Leistungsfluss

```mermaid
flowchart LR
  BAT["Akkupack 3S1P<br>Samsung INR18650-35E<br>nenn. 11,1 V, voll 12,6 V<br>ohne BMS"] --> FUSE["Hauptsicherung<br>10 A"]
  FUSE --> SW["Hauptschalter"]
  SW --> RAIL12["12-V-Schiene"]

  RAIL12 --> MDD3A["Cytron MDD3A<br>Motortreiber"]
  MDD3A --> ML["JGA25-370 links"]
  MDD3A --> MR["JGA25-370 rechts"]

  RAIL12 --> BUCKPI["DC/DC F23J5V5A1S-C<br>5 V, 5 A, USB-C"]
  BUCKPI --> PI["Raspberry Pi 5"]
  PI -->|"USB, 5 V"| MCU["XIAO ESP32-S3<br>Drive- und Sensor-Knoten"]

  RAIL12 --> BUCKSERVO["DC/DC Pololu D36V50F6<br>6 V, 5,5 A"]
  BUCKSERVO --> SERVO["PCA9685 V+<br>2 x MG996R"]

  RAIL12 --> LED["LED-Streifen 12 V<br>IRLZ24N, Low-Side"]
```

Die beiden ESP32-S3 werden ueber USB vom Pi 5 versorgt; ihr 3,3-V-Ausgang speist Encoder, I2C-Breakouts und CAN-Transceiver. Der INA260 misst Packspannung und Strom als Hochseitenmessung (`adafruit-ina260-dokumentation.md`, Abschnitt 6.1); sein Einbauort im Leistungspfad ist in den Schaltplaenen nicht eingezeichnet.

### 1.2 Datenfluss

```mermaid
flowchart TB
  subgraph PI5["Raspberry Pi 5"]
    CAN0["can0<br>SBC-CAN01"]
    RUNNER["host_hailo_runner.py<br>Host, Python 3.13"] -->|"UDP 127.0.0.1:5005"| ROS["ROS 2 Jazzy im Container<br>micro-ROS-Agenten, Nav2, SLAM"]
  end

  HAILO["Hailo-8L"] ---|"PCIe"| RUNNER
  LIDAR["RPLIDAR A1"] -->|"USB"| ROS
  CAM["IMX296"] -->|"CSI"| ROS
  MIC["ReSpeaker"] -->|"USB"| ROS
  AMP["MAX98357A"] ---|"I2S"| ROS

  ROS ---|"micro-ROS<br>/dev/amr_drive"| DRIVE["Drive-Knoten<br>XIAO ESP32-S3"]
  ROS ---|"micro-ROS<br>/dev/amr_sensor"| SENS["Sensor-Knoten<br>XIAO ESP32-S3"]
  CAN0 --- BUS(["CAN-Bus 1 Mbit/s"])
  BUS --- DRIVE
  BUS --- SENS

  DRIVE ---|"PWM"| ACT["MDD3A, IRLZ24N"]
  DRIVE ---|"GPIO"| ENC["Encoder A/B"]
  SENS ---|"I2C 400 kHz"| I2CDEV["MPU6050, INA260, PCA9685"]
  SENS ---|"GPIO"| GPIODEV["HC-SR04, MH-B"]
```

Fahrbefehle laufen nur ueber micro-ROS. Der CAN-Bus dient der Telemetrie und dem Notstopp-Direktpfad vom Sensor-Knoten zum Drive-Knoten (0x120 Kante, 0x141 Batterieabschaltung), der ohne Pi 5 wirkt.

### 1.3 Design-Regeln

- **12-V-Schiene** fuer Motortreiber, LED-Streifen und die beiden DC/DC-Wandler.
- **5 V fuer den Pi 5** separat ueber den USB-C-Wandler, damit Motorstromspitzen den Pi nicht zuruecksetzen.
- **6 V fuer die Servos** separat ueber den Pololu D36V50F6; Servos nie aus dem Pi oder einem ESP32-S3 versorgen.
- **3,3-V-Logik:** Encoder, I2C-Breakouts und CAN-Transceiver an 3,3 V (Logikpegel des ESP32-S3); 5-V-Signale wie das Echo des HC-SR04 nur ueber Spannungsteiler.
- **Sternpunkt-Masse:** ein definierter Rueckstrompunkt fuer die Leistungsmasse, von dort sternfoermig zu Pi-Wandler, Servo-Wandler, Motortreiber und ESP32-S3; alle CAN-Knoten liegen auf gemeinsamer Masse.

---

## 2) Stromversorgung und Schutz

### 2.1 Spannungsbereiche (3S Li-Ion, Samsung INR18650-35E 3S1P)

| Zustand | Packspannung | Hinweis |
| --- | ---: | --- |
| Voll geladen | 12,6 V | 3 x 4,2 V (`pack_charge_max_v`) |
| Nennspannung | 11,1 V | 3 x 3,7 V |
| Motorabschaltung | < 9,5 V | Bei Unterspannung oder Messausfall sperren. Freigabe nach drei neuen Messungen über 9,8 V. |
| Entladeschlussspannung | 7,95 V | 3 x 2,65 V laut Datenblatt; ohne BMS trennt hier nichts die Last |
| Ladestand 0 % | 7,5 V | `soc_empty_v`, nur Nullpunkt der Ladestandsschaetzung, keine Abschaltung |

Kapazitaet 3,35 Ah (`capacity_design_ah`). Die Schwellen stehen in `config_sensors.h` (`amr::battery`); der Sensor-Knoten misst die Packspannung mit dem INA260 und schaetzt den Ladestand linear zwischen 7,5 V (0 %) und 12,6 V (100 %). Eine Warnstufe, einen automatischen System-Shutdown und ein BMS gibt es nicht (SIA-09, OP-13 in `docs/anforderungsliste-L1.md`); unterhalb der Motorabschaltung trennt nichts den Akku. Nach der Motorabschaltung den Pi 5 von Hand herunterfahren, den Hauptschalter ausschalten und den Akku laden; auch nach jedem Betrieb den Hauptschalter ausschalten, sonst entladen Wandler und Motortreiber die Zellen weiter. Die Benutzeroberflaeche zeigt die Packspannung unter 10,5 V gelb und unter 9,5 V rot.

### 2.2 Sicherung und Hauptschalter

- **Hauptsicherung** nahe am Akku: **10 A** (KFZ-Flachsicherung, `fuse_rating_a` in `config_sensors.h`).
- **Hauptschalter** in Serie zur 12-V-Schiene, gut erreichbar; ohne BMS trennt nur er die Verbraucher vom Akku, daher nach jedem Betrieb ausschalten.

### 2.3 DC/DC-Wandler

| Schiene | Wandler | Ausgang | Verbraucher | Hinweis |
| --- | --- | --- | --- | --- |
| 5 V | F23J5V5A1S-C (vergossen, IP68) | 5,0 V / 5 A (25 W), USB-C | Raspberry Pi 5 mit USB-Peripherie | Eingang 8 bis 32 V; Wandler ohne USB-PD, deshalb `usb_max_current_enable=1` (Abschnitt 9.2) |
| 6 V | Pololu D36V50F6 | 6,0 V (±4 %) / 5,5 A | PCA9685 V+ und Servos | 2 x MG996R blockiert: bis ca. 5 A (je 2,5 A) |

Bauteil-Dokumentation: `dc-dc-wandler-f23j5v5a1s-c-dokumentation.md`, `pololu-d36v50f6-dokumentation.md` und `pca9685-mg996r-servo-dokumentation.md` (Abschnitt 7).

### 2.4 Leitungsquerschnitte (Richtwerte aus dem Schaltplan 12/2025)

- Akku bis Hauptsicherung: 1,5 mm²
- 12-V-Verteilung zu den Verbrauchern: 0,75 mm²
- Servo-Zuleitung: 0,75 mm²
- Signalleitungen (PWM, Encoder, I2C, CAN): duenn, aber sauber gefuehrt; Encoder- und CAN-Leitungen moeglichst verdrillt.

---

## 3) Verkabelung: "Single Source of Truth" = `config_drive.h` / `config_sensors.h`

**Regel:** Verdrahtung und Firmware muessen 1:1 zusammenpassen. Wer Pins aendert, passt **zuerst** `config_drive.h` bzw. `config_sensors.h` an (Namespace `amr::hal`, rohe GPIO-Nummern), dann Kabel und Schaltplaene.

XIAO-Pinzuordnung (beide Knoten): D0 = GPIO1, D1 = GPIO2, D2 = GPIO3, D3 = GPIO4, D4 = GPIO5, D5 = GPIO6, D6 = GPIO43, D7 = GPIO44, D8 = GPIO7, D9 = GPIO8, D10 = GPIO9. D6 und D7 sind die Pins von UART0; sie sind fuer CAN frei, weil `ARDUINO_USB_CDC_ON_BOOT=1` die serielle Ausgabe auf USB legt.

### 3.1 Drive-Knoten (XIAO ESP32-S3 #1, `config_drive.h`)

| Funktion | XIAO-Pin | GPIO | Richtung | Ziel / Hinweis |
| --- | --- | ---: | --- | --- |
| Motor links A | D0 | 1 | OUT | MDD3A Eingang M1A, PWM 20 kHz, LEDC-Kanal 0 |
| Motor links B | D1 | 2 | OUT | MDD3A Eingang M1B, PWM 20 kHz, LEDC-Kanal 1 |
| Motor rechts A | D2 | 3 | OUT | MDD3A Eingang M2A, PWM 20 kHz, LEDC-Kanal 2 |
| Motor rechts B | D3 | 4 | OUT | MDD3A Eingang M2B, PWM 20 kHz, LEDC-Kanal 3 |
| Encoder links Phase A | D4 | 5 | IN | Interrupt (CHANGE), Ader gelb |
| Encoder rechts Phase A | D5 | 6 | IN | Interrupt (CHANGE), Ader gelb |
| CAN TX | D6 | 43 | OUT | SN65HVD230, TWAI TX |
| CAN RX | D7 | 44 | IN | SN65HVD230, TWAI RX |
| Encoder links Phase B | D8 | 7 | IN | Richtungserkennung, Ader gruen |
| Encoder rechts Phase B | D9 | 8 | IN | Richtungserkennung, Ader gruen |
| LED/MOSFET-Gate | D10 | 9 | OUT | IRLZ24N ueber 100 Ω, PWM 5 kHz, LEDC-Kanal 4 |
| Onboard-LED | - | 21 | OUT | Statusanzeige, Active Low |

Der Drive-Knoten hat **kein I2C**; alle I2C-Geraete liegen am Sensor-Knoten.

### 3.2 Sensor-Knoten (XIAO ESP32-S3 #2, `config_sensors.h`)

| Funktion | XIAO-Pin | GPIO | Richtung | Ziel / Hinweis |
| --- | --- | ---: | --- | --- |
| Ultraschall Trigger | D0 | 1 | OUT | HC-SR04 Trig, Puls 10 µs |
| Ultraschall Echo | D1 | 2 | IN | HC-SR04 Echo ueber Spannungsteiler 1 kΩ / 2 kΩ (5 V auf 3,3 V) |
| Cliff-Sensor | D2 | 3 | IN | MH-B (YL-63) OUT: LOW = Boden erkannt, HIGH = Kante |
| I2C SDA | D4 | 5 | I/O | INA260, PCA9685, MPU6050; 400 kHz |
| I2C SCL | D5 | 6 | I/O | INA260, PCA9685, MPU6050; 400 kHz |
| CAN TX | D6 | 43 | OUT | SN65HVD230, TWAI TX |
| CAN RX | D7 | 44 | IN | SN65HVD230, TWAI RX |
| Onboard-LED | - | 21 | OUT | Statusanzeige, Active Low |

D3, D8, D9 und D10 sind weder in `config_sensors.h` noch im Schaltplan belegt.

### 3.3 I2C-Bus (Sensor-Knoten)

| Adresse | Geraet | Adresswahl | Zugriff in der Firmware |
| --- | --- | --- | --- |
| 0x40 | INA260 (Spannung, Strom, Leistung) | A0 = GND, A1 = GND | Core 1, 20 Hz |
| 0x41 | PCA9685 (Servo-PWM) | Loetbruecke A0 geschlossen | Core 1, schreiben und rücklesen mit 50 Hz |
| 0x68 | MPU6050 / GY-521 (IMU) | AD0 = GND | Core 1, 100 Hz |

- Takt 400 kHz (Fast-mode), Versorgung und Pegel 3,3 V.
- Wirksamer Pull-up laut Schaltplan ca. 2,42 kΩ; er entsteht aus den parallel liegenden Pull-ups der drei Breakouts. Zusaetzliche externe Pull-ups sind nicht noetig.
- Leitungen kurz halten (MPU6050: unter 20 cm, verdrillt).
- Die Firmware initialisiert den PCA9685 vor MPU6050 und INA260 (`amr/mcu_firmware/sensor_node/README.md`, Initialisierungs-Reihenfolge).

---

## 4) Motoren und Treiber (Cytron MDD3A, Dual-PWM)

### 4.1 Dual-PWM-Prinzip (konsequent verdrahten)

**Regel pro Motor:**

- Vorwaerts: `PWM_A > 0`, `PWM_B = 0`
- Rueckwaerts: `PWM_A = 0`, `PWM_B > 0`

Damit braucht der Treiber **keine DIR-Pins**, aber **zwei PWM-Signale pro Motor** (D0 bis D3). Die LEDC-Kanaele 0 bis 3 sind den Pins D0 bis D3 direkt zugeordnet (`amr::hal::pwm_ch_*`). Der MDD3A wird aus der 12-V-Schiene versorgt (zulaessig 4 bis 16 V, 3 A Dauerstrom je Kanal); seine Logikeingaenge erkennen ab 1,7 V High und passen damit zu 3,3 V.

### 4.2 Motorleitungen (JGA25-370, 6-adrig)

| Ader | Funktion | Anschluss |
| --- | --- | --- |
| rot | Motor + | MDD3A-Klemme M1A (links) bzw. M2A (rechts) |
| weiss | Motor - | MDD3A-Klemme M1B (links) bzw. M2B (rechts) |
| gelb | Encoder Phase A | D4 (links) bzw. D5 (rechts) |
| gruen | Encoder Phase B | D8 (links) bzw. D9 (rechts) |
| blau | Encoder V+ | 3,3 V vom XIAO des Drive-Knotens |
| schwarz | Encoder GND | gemeinsame Masse |

Farben nach `cytron-mdd3a-jga25-370-dokumentation.md` (Abschnitt 3.4) und Schaltplan 12/2025. Chargen koennen abweichen: vor dem Anschluss Motoradern per Durchgangspruefung und Encoder-Signale mit Oszilloskop oder Logic-Analyzer pruefen.

> Praxis: Beide Kabelenden beschriften (Schrumpfschlauch-Etikett), nicht nur "Farben merken".

---

## 5) Encoder (Quadratur A+B) - Richtungserkennung aus Phasenversatz

### 5.1 Zaehlprinzip

- Phase A (gelb, D4 links, D5 rechts) loest bei jeder Flanke einen Interrupt aus (`CHANGE`); Phase B (gruen, D8 links, D9 rechts) bestimmt die Drehrichtung aus dem Phasenversatz.
- Daraus folgt eine 2-fach-Zaehlung: 11 CPR x 2 x 34 = 748 Ticks je Radumdrehung, kalibriert `ticks_per_rev_left = 748.6` und `ticks_per_rev_right = 747.2` (Abschnitt 11.1).

### 5.2 Encoder-Versorgung (entscheidend)

- Encoder-V+ (blau) an **3,3 V** (aktueller Betrieb); die Signale A und B haben dann 3,3-V-Pegel und passen direkt an den ESP32-S3.
- Bei 5-V-Versorgung (z. B. aus 5VO des MDD3A) liegen A und B bei ca. 5 V; dann ist fuer beide Phasen eine Pegelanpassung (Pegelwandler oder Spannungsteiler) zwingend.
- Bei Zaehlspitzen im Stillstand die Encoderleitungen kurz halten und verdrillen.

---

## 6) Sensoren am Sensor-Knoten

### 6.1 Ultraschall HC-SR04

- Trigger an D0, Echo an D1 ueber Spannungsteiler 1 kΩ / 2 kΩ: Der HC-SR04 arbeitet mit 5 V und gibt 5-V-Pegel aus, der ESP32-S3 vertraegt hoechstens 3,3 V.
- Messung ISR-basiert (nicht blockierend) mit 10 Hz, Bereich 0,02 bis 4,0 m, Echo-Timeout 20 ms; Frame `ultrasonic_link`.
- Die Sicherheitslogik (`cliff_safety_node`) sperrt die Vorwaertsfahrt unter 100 mm.

### 6.2 Cliff-Sensor MH-B (YL-63)

- Digitaler Ausgang an D2. LOW bedeutet Boden, HIGH bedeutet Kante. Abfrage mit 100 Hz, CAN bei Änderung und mit 20 Hz.
- Der Ausgang liegt ohne Teiler am ESP32-S3; sein High-Pegel darf 3,3 V nicht ueberschreiten (Modul an 3,3 V betreiben oder den Pegel anpassen).
- Die Schaltschwelle wird am Potentiometer des Moduls eingestellt. Der Sensor erkennt nur eine nahe Flaeche: aufgebockt meldet er eine Kante; fuer Pruefungen ohne Fahrt den Sensor mit einer nahen Flaeche (z. B. Karton) abdecken.
- Das Kantensignal geht zusaetzlich per CAN (0x120) direkt an den Drive-Knoten, der ohne Pi 5 stoppt.

### 6.3 IMU MPU6050 (GY-521)

- I2C 0x68 (AD0 = GND), Versorgung 3,3 V; Messbereiche ±2 g und ±250 °/s.
- Abtastung mit 100 Hz, Ausgabe mit 50 Hz geplant. Die 37,0 Hz auf `/imu` bei J4 am 20.12.2026 stammen vom vorherigen Firmwarestand.
- Beim Start kalibriert die Firmware den Gyro-Bias mit 500 Proben: den Roboter dabei nicht bewegen.
- Einbau nahe am Drehzentrum, Achsen parallel zum Roboter-Koordinatensystem, vibrationsentkoppelt, mindestens 3 cm Abstand zu den Motoren (`mpu6050-imu-dokumentation.md`, Abschnitt 5.3).

### 6.4 Leistungsmonitor INA260

- I2C 0x40, Hochseitenmessung von Packspannung und Strom (Vin+ zur Quelle, Vin- zur Last), Messbereich bis 15 A.
- Abfrage mit 20 Hz für die Unterspannungslogik, Ausgabe auf `/battery` mit 2 Hz (Abschnitt 2.1).

---

## 7) Servos (Pan/Tilt) ueber PCA9685

- PCA9685 am I2C-Bus des Sensor-Knotens (0x41), Logikversorgung VCC 3,3 V; Servospannung V+ an der Schraubklemme: 6 V vom Pololu D36V50F6.
- Kanal 0 = Pan, Kanal 1 = Tilt, je ein MG996R (Adern: orange = PWM, rot = V+, braun = GND).
- PWM ca. 50 Hz (`pca_prescale = 121`), 123 bis 492 Ticks fuer 0 bis 180° (ca. 0,6 bis 2,4 ms).
- Rampe: 2° alle 20 ms, also 100°/s; ueber `/hardware_cmd` (`y` = 1 bis 10) einstellbar von 25 bis 250°/s. Gemessen am 25.12.2026 fuer 60°: 0,60 s mit `y: 4.0`, 2,33 s mit `y: 1.0`, 0,20 s mit `y: 10.0`.
- Zulaessiger Bereich (logisch, vor Offset): Pan 45 bis 135°, Tilt 80 bis 135°; Offsets Pan +8°, Tilt +1° (90° = geradeaus).
- Stromspitzen: blockiert bis ca. 2,5 A je MG996R. An V+ einen Stuetzkondensator vorsehen (typisch 1000 µF, `pca9685-mg996r-servo-dokumentation.md`, Abschnitt 7.3); Servo-Wandler, PCA9685 und ESP32-S3 brauchen eine gemeinsame Masse. Hoechster Gesamtstrom im Servolauf am 25.12.2026: 1,91 A bei 11,36 V am INA260 (Messung mit 2 Hz, kuerzere Spitzen sind nicht erfasst).
- Offener Befund: Am 25.12.2026 fiel der Pi 5 in einem Servolauf aus, wahrscheinlich waehrend oder kurz nach einer Bewegung um 60° mit 250°/s. Die Ursache ist nicht belegt. Seitdem speist das Labornetzteil mit 5 A Strombegrenzung; in drei weiteren Servolaeufen trat der Ausfall nicht mehr auf (5 V am Pi mindestens 4,89 V).
- Bei Unterspannung oder Messfehler fordert die Firmware `allOff()` an und prueft beide PWM-Kanaele. Bei blockiertem I2C-Bus kann die letzte PWM erhalten bleiben. V+ bleibt versorgt.
- Sollwerte kommen ueber `/servo_cmd` (micro-ROS) oder CAN 0x150 (Redundanzpfad ueber `can_bridge_node`).
- **Servofehler behoben (24.12.2026, `4f773e8`).** Mit `servo_test` bewegten sich die Servos, mit der Firmware `sensor_node` nicht. Ursache war der zu kleine USB-Empfangspuffer des Sensor-Knotens, nicht die Hardware (Abschnitt 12.5). Mit der aktuellen Firmware wurden 9 von 9 Stellungen erreicht (25.12.2026).

---

## 8) LEDs / Zusatzlasten ueber MOSFET (Low-Side)

### 8.1 Schaltung (IRLZ24N, Low-Side)

- Last an **+12 V**, der MOSFET schaltet **Masse** (Low-Side). IRLZ24N: Logic-Level, 55 V, 18 A, R_DS(on) 0,06 Ω, TO-220AB.
- Gate an D10 (GPIO9) ueber 100 Ω, Pulldown 100 kΩ nach GND (beim Booten aus).
- PWM 5 kHz, 10 bit (0 bis 1023), LEDC-Kanal 4. Diagnose ohne micro-ROS: `pio run -e led_test`.
- Last: 2 Segmente LED-Streifen 12 V SMD 5050 mit je 3 LEDs, zusammen ca. 120 mA bzw. 1,44 W bei voller Helligkeit (`led-streifen-12v-smd5050-dokumentation.md`).

### 8.2 Freilaufdiode (nur fuer induktive Lasten)

- Fuer DC-Motor, Relais oder Spule: **Diode parallel zur Last** (z. B. 1N4007).
- Fuer den LED-Streifen (ohne Induktivitaet) ist keine Freilaufdiode noetig.

---

## 9) Raspberry Pi 5: Peripherie, Schnittstellen und Konfiguration

### 9.1 Pi-5-Spezifikation (verifiziert 2026-02-15)

| Parameter | Wert |
|---|---|
| Modell | Raspberry Pi 5 Model B Rev 1.1 |
| CPU | 4 Kerne @ 2400 MHz (BCM2712) |
| RAM | 8 GB |
| OS | Debian GNU/Linux 13 (Trixie), Kernel 6.18 LTS (6.18.65+rpt-rpi-2712, seit 19.12.2026; vorher 6.12 LTS) |
| Disk | 128 GB microSD |

### 9.2 Konfiguration (`/boot/firmware/config.txt`, auf dem Pi ausgelesen am 20.12.2026)

AMR-relevante Eintraege:

```ini
dtparam=i2s=on
dtparam=spi=on
[all]
usb_max_current_enable=1
camera_auto_detect=0
dtoverlay=imx296
dtoverlay=hifiberry-dac
dtoverlay=mcp2515-can0,oscillator=16000000,interrupt=25,spimaxfrequency=1000000
```

- `usb_max_current_enable=1`: Der DC/DC-Wandler handelt kein USB-PD aus; ohne den Eintrag begrenzt der Pi den Strom der USB-Ports.
- `camera_auto_detect=0` und `dtoverlay=imx296`: Die automatische Erkennung erfasst die IMX296 nicht.
- `dtoverlay=hifiberry-dac`: I2S-Ausgabe an den MAX98357A (ALSA-Karte `sndrpihifiberry`); die Bauteil-Dokumentation nennt alternativ `dtoverlay=max98357a`.
- `dtoverlay=mcp2515-can0,...`: CAN-Controller an SPI0, Quarz 16 MHz, Interrupt an GPIO25; `spimaxfrequency` ist der SPI-Takt, nicht die CAN-Bitrate.

### 9.3 USB-Geraete und Geraetepfade

| Geraet | VID:PID | Geraetepfad | Hinweis |
|---|---|---|---|
| XIAO ESP32-S3 #1 (Drive-Knoten) | `303a:1001` | `/dev/amr_drive` | USB-CDC, micro-ROS-Agent |
| XIAO ESP32-S3 #2 (Sensor-Knoten) | `303a:1001` | `/dev/amr_sensor` | USB-CDC, micro-ROS-Agent |
| RPLIDAR A1 (CP210x) | `10c4:ea60` | `/dev/ttyUSB0` | Launch und `docker-compose.yml` nutzen `/dev/ttyUSB0`; udev legt zusaetzlich `/dev/amr_lidar` an |
| ReSpeaker Mic Array v2.0 | `2886:0018` | ALSA-Karte `ArrayUAC10` | `plughw:CARD=ArrayUAC10,DEV=0` im Launch |

- Beide XIAO haben dieselbe VID:PID; die Zuordnung erfolgt per udev ueber die Seriennummer (`amr/scripts/udev_setup.sh`, Regeln lokal in `/etc/udev/rules.d/99-amr-mcu.rules`, Ablauf in `docs/serial_port_management.md`). Die Seriennummern stehen nicht im Repository.
- Im Container aktualisiert `run.sh` die Symlinks bei jedem Aufruf, weil Host-udev dort nicht greift.

### 9.4 GPIO-Leiste (laut Schaltplan `amr_Raspberry_Pi5.pdf`)

| Pi-Pin | GPIO | Signal | Ziel |
|---:|---:|---|---|
| 1 | - | 3,3 V | SBC-CAN01 VCC (Logik) |
| 2 | - | 5 V | MAX98357A Vin |
| 4 | - | 5 V | SBC-CAN01 VCC1 (Transceiver) |
| 6 | - | GND | MAX98357A |
| 9 | - | GND | SBC-CAN01 |
| 12 | 18 | I2S BCLK | MAX98357A BCLK |
| 19 | 10 | SPI0 MOSI | SBC-CAN01 SI |
| 21 | 9 | SPI0 MISO | SBC-CAN01 SO |
| 22 | 25 | Interrupt | SBC-CAN01 INT |
| 23 | 11 | SPI0 SCLK | SBC-CAN01 SCK |
| 24 | 8 | SPI0 CE0 | SBC-CAN01 CS |
| 35 | 19 | I2S LRCLK | MAX98357A LRC |
| 40 | 21 | I2S DOUT | MAX98357A DIN |

Die GPIO-Leiste ist laut Schaltplan ueber einen Adafruit T-Cobbler Plus herausgefuehrt. `hardware/can-bus/CAN-Bus.md` nennt fuer VCC1 und GND des SBC-CAN01 die Pins 2 und 6 (gleiches Potenzial).

### 9.5 Kamera (IMX296 Global Shutter, CSI)

- Erkannt via `rpicam-hello` (Debian Trixie: `rpicam-hello`, nicht `libcamera-hello`)
- Objektiv PT361060M3MP12: 6 mm, CS-Mount
- v4l2loopback-Bridge: `camera-v4l2-bridge.service` (systemd) → `/dev/video10`
- Aufloesung: 1456x1088 @ 15fps (MJPEG → YUYV)
- CSI-Anschluss: 22-pin Mini-CSI (Pi 5), ggf. 22-auf-15-pin Adapter fuer aeltere Kameras
- `camera_auto_detect=0` und `dtoverlay=imx296` in `/boot/firmware/config.txt` (Abschnitt 9.2)

### 9.6 Hailo-8L (PCIe)

- M.2-Modul an der PCIe-Schnittstelle des Pi 5 (laut Schaltplan Pineboards AI Bundle), Geraet `/dev/hailo0`, HailoRT 4.23.0.
- In der Vision-Pipeline genutzt: `host_hailo_runner.py` laeuft auf dem Host (Python 3.13, YOLOv8, ca. 5 Hz) und sendet per UDP an `127.0.0.1:5005` an den `hailo_udp_receiver_node` im Container (`docs/vision_pipeline.md`).
- Der Runner haelt `/dev/hailo0` exklusiv; nach einem Absturz mit `sudo fuser /dev/hailo0` pruefen.

### 9.7 CAN-Schnittstelle (SBC-CAN01)

- SBC-CAN01 mit MCP2515 (Controller, Quarz 16 MHz) und MCP2562 (Transceiver) an SPI0; Interface `can0` mit 1 Mbit/s, eingerichtet durch `can0.service` beim Booten (am 20.12.2026: UP, ERROR-ACTIVE).
- Getrennte Versorgung: VCC = 3,3 V (SPI-Pegel), VCC1 = 5 V (Transceiver).
- Topologie Linie: Pi 5 - 30 cm - Drive-Knoten - 30 cm - Sensor-Knoten (ca. 0,6 m). Abschluss 120 Ω nur an den Busenden: Jumper P1 am SBC-CAN01 auf ON und am SN65HVD230 des Sensor-Knotens; am SN65HVD230 des Drive-Knotens ist der Abschlusswiderstand entfernt. Stromlos misst der Bus ca. 59 Ω zwischen CANH und CANL.
- Der MCP2515 verliert im Burst Frames (Empfangsueberlauf, `rx_over_errors`); Befund in `validation/P-CAN2/P-CAN2-A.md`, Tausch auf MCP2518FD in K3 vorgesehen.
- Details, Telegramme und Fehlersuche: `hardware/can-bus/CAN-Bus.md`; Signaldatenbank: `hardware/can-bus/amr_vehicle.dbc`.

### 9.8 Audio

- Ausgabe: MAX98357A (I2S, Vin 5 V) mit Lautsprecher ADA3351 (3 W, 4 Ω); Overlay `hifiberry-dac`, ALSA-Karte `sndrpihifiberry`.
- Eingabe: ReSpeaker Mic Array v2.0 (USB, 4 Mikrofone), ALSA-Karte `ArrayUAC10`; `run.sh` synchronisiert `/dev/snd/*` in den Container.

---

## 10) Inbetriebnahme: Messpunkte und Checkliste

Aktorik-Tests (Raeder drehen, Servos bewegen) nur nach ausdruecklicher Freigabe; vor jedem Test den Aufbau benennen: aufgebockt mit freien Raedern oder Fahrversuch auf definierter Flaeche.

### 10.1 Power-Checks (vor dem ersten Einschalten)

- [ ] Akku geladen: 11,1 bis 12,6 V an der 12-V-Schiene
- [ ] Hauptsicherung 10 A sitzt nahe am Akku
- [ ] Pi-Wandler: 5,0 V ± 0,05 V im Leerlauf; unter Last meldet der Pi keine Unterspannung (`vcgencmd get_throttled` ergibt `0x0`)
- [ ] Servo-Wandler: 6,0 V ± 4 % an der V+-Klemme des PCA9685
- [ ] Gemeinsame Masse: Pi, Wandler, Motortreiber, PCA9685 und beide ESP32-S3 verbunden
- [ ] CAN stromlos: ca. 60 Ω zwischen CANH und CANL (zwei Abschluesse zu je 120 Ω)

### 10.2 Motor-Checks (aufgebockt, z. B. mit `motor_test`)

- [ ] MDD3A bekommt 12 V
- [ ] PWM-Leitungen an D0 bis D3 (Eingaenge M1A, M1B, M2A, M2B)
- [ ] Drehrichtung plausibel (vorwaerts = beide Raeder vorwaerts)

### 10.3 Encoder-Checks

- [ ] Encoder-V+ (blau) an 3,3 V, GND (schwarz) verbunden
- [ ] Phase A (gelb) an D4 (links) bzw. D5 (rechts)
- [ ] Phase B (gruen) an D8 (links) bzw. D9 (rechts)
- [ ] Richtungserkennung korrekt (vorwaerts = positive Ticks an beiden Raedern)
- [ ] Zaehlung stabil bei langsamer Drehung (keine Spitzen im Stillstand)

### 10.4 Sensor-Knoten-Checks

- [ ] Heartbeat 0x1F0 meldet IMU, INA260 und PCA9685 als OK (Flags Bit 0 bis 2; `candump can0,1F0:7FF`)
- [ ] `/range/front` plausibel (Hand vor dem Sensor); Echo-Pegel an D1 hoechstens 3,3 V
- [ ] `/cliff`: false auf dem Boden oder mit Karton abgedeckt, true ueber einer Kante oder aufgebockt
- [ ] `/battery` zeigt die Packspannung (Vergleich mit dem Multimeter)
- [ ] Roboter waehrend der IMU-Kalibrierung beim Start nicht bewegen

### 10.5 CAN-Checks (passiv)

- [ ] `ip -details -statistics link show can0`: UP, ERROR-ACTIVE, `bitrate 1000000`
- [ ] `candump can0`: Heartbeats 0x2F0 (Drive-Knoten) und 0x1F0 (Sensor-Knoten) mit 1 Hz

### 10.6 LiDAR-Checks

- [ ] Geraet enumeriert (`lsusb`: `10c4:ea60`), `/dev/ttyUSB0` vorhanden
- [ ] `/scan` mit ca. 7 Hz (J4 am 20.12.2026: 7,4 Hz)
- [ ] Mechanik: LiDAR waagerecht und am hoechsten Punkt, keine Kabel im Scanbereich

---

## 11) Firmware-relevante Hardware-Parameter (aus `config_drive.h`, `config_sensors.h` und `platformio.ini`)

Diese Werte definieren indirekt Hardware-Annahmen (Tuning/Mechanik). Quelle: `config_drive.h` (v4.1.0) und `config_sensors.h` (v3.1.0); die vollstaendige Liste steht in `docs/robot_parameters.md`.

### 11.1 Kinematik und Odometrie (`amr::kinematics`)

- Raddurchmesser: `wheel_diameter = 0.06567` m (kalibriert)
- Spurbreite (Mitte-Mitte): `wheel_base = 0.178` m
- Ticks je Radumdrehung (kalibriert, 10-Umdrehungen-Test, 2-fach-Zaehlung):

  - `ticks_per_rev_left = 748.6`
  - `ticks_per_rev_right = 747.2`

### 11.2 Motor-PWM (`amr::pwm`, `amr::hal`)

- Frequenz: `motor_freq_hz = 20000` (20 kHz, unhoerbar)
- Aufloesung: `motor_bits = 8` (0 bis 255, `motor_max = 255`)
- Anlaufschwelle: `deadzone = 35`; kleinere Tastgrade hebt `driveMotor()` auf 35 an
- LEDC-Kanaele: `pwm_ch_left_a = 0`, `pwm_ch_left_b = 1`, `pwm_ch_right_a = 2`, `pwm_ch_right_b = 3` (direkt D0 bis D3 zugeordnet)

### 11.3 LED/MOSFET-PWM (`amr::pwm`)

- Kanal: `led_channel = 4`
- Frequenz: `led_freq_hz = 5000` (5 kHz)
- Aufloesung: `led_bits = 10` (0 bis 1023)

### 11.4 PID-Regelung und Signalverarbeitung (`amr::pid`)

- `kp = 0.4`, `ki = 0.1`, `kd = 0.0`; Integrator und Ausgang begrenzt auf [-1,0; 1,0]; D-Filter `d_filter_tau = 0.02` s
- EMA-Filter `ema_alpha = 0.3` auf die Encoder-Geschwindigkeit (PID-Eingang)
- Totzone `deadband_threshold = 0.08`: kleinere Stellgroessen schalten den Motor in `driveMotor()` ab
- Beschleunigungsrampe `max_accel_rad_s2 = 5.0` rad/s², je Regelzyklus hoechstens 5,0 x 0,02 s = 0,1 rad/s; ein Sollwert null umgeht die Rampe (`hard_stop_threshold = 0.01`)
- Stillstand: PID-Reset, wenn beide Sollwerte unter `stillstand_threshold = 0.01` liegen

### 11.5 Timing und Sicherheit (`amr::timing`)

- Der 100-Hz-Grundtakt auf Core 1 prüft die Freigabe alle 10 ms. Der PID-Regler läuft weiter mit `control_loop_hz = 50` (20 ms).
- Odometrie: `odom_publish_hz = 20` (50 ms, Core 0)
- Failsafe: `failsafe_timeout_ms = 500` (Motoren stoppen nach 500 ms ohne `/cmd_vel`)
- Inter-Core-Watchdog: `watchdog_miss_limit = 50`
- Zeitabgleich mit dem micro-ROS-Agenten: `time_sync_period_ms = 10000`, Timeout `time_sync_timeout_ms = 10` (beide Knoten)

### 11.6 CAN (`amr::can`, beide Knoten)

- Bitrate 1 Mbit/s; der Drive-Knoten sendet 0x200 bis 0x2F0, der Sensor-Knoten 0x110 bis 0x1F0
- Sicherheitspfad ohne Pi 5: Der Drive-Knoten stoppt bei 0x120 (Kante) und 0x141 (Batterieabschaltung)
- Servosollwert vom Pi 5: 0x150 an den Sensor-Knoten
- Kennungen und Signale: `hardware/can-bus/amr_vehicle.dbc`

### 11.7 Sensor-Knoten (`config_sensors.h`)

| Bereich | Parameter |
|---|---|
| Ultraschall | 10 Hz, Timeout 20 ms, Bereich 0,02 bis 4,0 m, Schallgeschwindigkeit 343,2 m/s (20 °C) |
| Cliff | Abfrage mit 100 Hz, Ausgabe mit 20 Hz und CAN bei Änderung |
| IMU | 100 Hz, Filtergewicht 0,98995 je 10 ms, 500 Kalibrierproben, ±250 °/s, ±2 g |
| Batterie | Abfrage 20 Hz, Ausgabe 2 Hz, INA260-Konfiguration `0x6527`, Schwellen siehe Abschnitt 2.1 |
| Servo | Prescaler 121 (ca. 50 Hz), 123 bis 492 Ticks, Rampe 2° je Schritt, Grenzen und Offsets siehe Abschnitt 7 |
| I2C | 400 kHz, Adressen siehe Abschnitt 3.3 |

### 11.8 Firmware-Kommunikation (aus `platformio.ini`)

- Plattform `espressif32@6.13.0`, Board `seeed_xiao_esp32s3`, Arduino-Framework, C++17
- `ARDUINO_USB_CDC_ON_BOOT=1`: `Serial` laeuft ueber USB-CDC
- Upload und Monitor: 921600 Baud ueber `/dev/amr_drive` bzw. `/dev/amr_sensor`
- micro-ROS-Transport: `serial`
- ROS-Distribution: `jazzy` (bis 20.12.2026 `humble`)
- Upload immer mit `-e <environment>`; Diagnose-Environments `led_test` (Drive-Knoten) und `servo_test` (Sensor-Knoten)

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

- PlatformIO, Plattform und micro-ROS-Werkzeug sind seit 19.12.2026 auf Mac und Pi gleich und in `platformio.ini` festgelegt (Schicht 4). Am 20.12.2026 wurde zunaechst der Humble-Build vom 19.12.2026 geflasht (Stackpruefung F2 ohne Nav2), am Abend desselben Tages der Jazzy-Build (J2/J4, Versionen wie in 12.3). Der Jazzy-Build vom Pi wich vom Mac-Build nur durch die eingebetteten Quellpfade ab (sha256 verschieden, 192 B bzw. 256 B kleiner).
- **Geflashter Stand seit 25.12.2026:** 100-Hz-Firmware aus Pull Request #1 (`d8dfd09`, in `main` mit `85657f0`), Drive-Knoten 4.2.0 und Sensor-Knoten 3.2.0; Tabelle 12.3 zeigt den Stand vom 20.12.2026. Beide Knoten nur zusammen tauschen (`docs/firmware/freertos.md`). Auf dem Mac gebaut, nach dem Flashen `Hash of data verified`. Die Pruefsumme haengt vom Bauverzeichnis ab, ein Neubau ergibt deshalb andere Werte:

  | Knoten | Groesse `firmware.bin` | sha256 |
  |---|---|---|
  | Drive-Knoten | 366 944 B | `38fb94a8…` |
  | Sensor-Knoten | 404 944 B | `f0242d86…` |

- Abnahme der 100-Hz-Firmware (25.12.2026, aufgebockt, Labornetzteil; Ablauf und Protokoll: `planung/testanleitung_pr1_100hz.md`). Dauerlauf ueber 600 s mit SLAM und Nav2, ohne Fahrbefehl: `/imu` 48,9 Hz, `/odom` 19,7 Hz, `/cliff` 20,0 Hz, `/range/front` 10,0 Hz, keine I2C-Fehler, kein Neustart. Stoppfaelle mit drehenden Raedern, Zeit bis Motor-PWM 0:

  | Ausloeser | Gemessen | Grenze im Test |
  |---|---|---|
  | Kante (CAN 0x120) | 48 / 48 / 38 ms | 130 ms |
  | Sensor-Knoten faellt aus (0x120 fehlt) | 275 / 278 / 278 ms | 330 ms |
  | Batteriesperre unter 9,5 V (0x141) | -2 / 98 / 58 ms | 130 ms |
  | Fahrbefehl endet | 521 ms | 700 ms |
  | `docker stop` | 80 ms | 150 ms |

  Der Fahrkern meldet die Motor-PWM (0x220) nur alle 100 ms, die Werte sind deshalb obere Schranken. -2 ms: Die Sperre laeuft auch ueber micro-ROS und wirkte vor der CAN-Meldung. Die Laeufe zu Fahrbefehlsende und ein Lauf zum Ausfall des Sensor-Knotens (275 ms) fanden mit der Vorversion `6b39d14` statt. Zeiten unter 100 ms genau zu messen, erfordert ein Oszilloskop; Fahrversuche auf dem Boden stehen aus.
- Stackpruefung J4 (20.12.2026, vor der 100-Hz-Firmware, aufgebockt, Jazzy-Image und Jazzy-Firmware, SLAM, Nav2 und Benutzeroberflaeche, ohne Fahrbefehl, `baseline_snapshot --mode ros`, 120 s): beide micro-ROS-Sitzungen nach ca. 12 s, Nav2 aktiv, dieselben 4 TF-Kanten wie K0; `/odom` 19,9 Hz, `/imu` 37,0 Hz, `/scan` 7,4 Hz, `/range/front` 8,9 Hz (mit Feld `variance` lesbar), `/cliff` 15,5 Hz. Ohne Roboter geprueft: Nav2 mit einer Referenzaufnahme im dev-Container, ArUco-Erkennung mit einem synthetischen Marker, Build der Benutzeroberflaeche, Aufrufsignaturen von google-genai. Zurueckgestellt (Entscheidung 20.12.2026, Vorrang hat das Update von Pi 5 und AMR): Fahrversuche gegen Kapitel 6 (J5), Brueckenmessung A1-B2 und ein echter Aufruf der Gemini-API (Schicht 3).
- Zeitabgleich und Abschaltung (20.12.2026 abends, aufgebockt): Beide Knoten gleichen ihre Uhr jetzt alle 10 s mit dem Agenten ab (`docs/firmware.md`, Abschnitt Zeitstempel und Zeitabgleich); auf dem Pi gebaut und geflasht (Hash-Pruefung bestanden). Anlass: In J4 drifteten die ESP32-Uhren gegen die Pi-Uhr, die Nav2-Range-Layer staute sich auf, und `controller_server` liess sich nur per SIGKILL beenden. Danach blieb der Versatz ueber 24 min zwischen -4 und -7 ms, der Stack endet nach Strg+C in etwa 2 s ohne Eskalation. Die Python-Knoten beenden sich ohne `RCLError` (`rclpy.try_shutdown()`); Fahrtests und `cliff_safety_node` senden ihren Stopp nach Strg+C wieder tatsaechlich. Kurzpruefung der Motorsteuerung ueber den Pfad der Benutzeroberflaeche (`/dashboard_cmd_vel` -> `cliff_safety_node` -> `/cmd_vel`, 0,05 m/s fuer 2 s, Cliff-Sensor mit Karton abgedeckt): Fahrkern folgt, Stopp wirkt.
- Servofehler (behoben am 24.12.2026, `4f773e8`): Mit der Firmware `sensor_node` bewegten sich die Servos nicht, mit `servo_test` schon; der Fehler bestand bereits vor dem Update auf Jazzy. Ursache: Der USB-Empfangspuffer des Sensor-Knotens fasste 256 Byte und verwarf bei Ueberlauf ohne Meldung. `/odom` (724 Byte) kam deshalb nicht an und blockierte den gemeinsamen zuverlaessigen Empfangsstrom, `/servo_cmd` blieb dahinter stehen. Der Puffer fasst jetzt 2048 Byte (`Serial.setRxBufferSize(2048)` vor `Serial.begin()`). Nachweis mit dem Sensor-Agenten allein und kuenstlichem `/odom` (20 Hz): vorher 0 von 4 Bewegungen, danach 4 von 4; im vollen Stack 12 von 12 Stellungen (24.12.2026), mit der 100-Hz-Firmware `d8dfd09` 9 von 9 (25.12.2026). Zuvor fehlte dem Sensor-Knoten auch die Odometrie fuer den Gierwinkel in `/imu`.
- Werkzeugversionen: Der pre-commit-Hook legt ruff 0.9.10, mypy 2.4.1 und clang-format 23.1.8 fest und gilt auf Mac und Pi gleich. Ein direkter Aufruf ausserhalb des Hooks nutzt die lokale Installation (Pi: clang-format 19.1.7, ruff 0.15.6 im Benutzer-Python); massgeblich ist der Hook. pre-commit selbst: Pi 4.5.1, Mac 4.7.0.
- Seit 20.12.2026 ist das Repository nur noch auf Jazzy ausgelegt (WP-J), seit demselben Abend tragen beide Knoten die Jazzy-Firmware. Humble-Firmware und Jazzy-Container passen nicht zusammen: `sensor_msgs/Range` hat unter Jazzy das zusaetzliche Feld `variance`, `/range/front` einer Humble-Firmware ist fuer den Jazzy-Agenten nicht lesbar (Ultraschall-Stopp der Sicherheitslogik faellt aus). Der Rueckweg auf Humble braucht deshalb Image und Firmware zusammen (WP-J, Abschnitt 4.2).
- Benutzeroberflaeche: Das Zertifikat `dashboard/amr.local+5.pem` (gitignored, auf Pi und Entwicklungsrechner) stammt seit 20.12.2026 von der mkcert-CA des MacBook (mkcert 1.4.4, gueltig bis 03/2029, Namen und Adressen wie zuvor); vorher von der CA des iMac (Sicherung auf dem Pi unter `~/wartung-2026-12/zertifikat-imac-ca/`). WebSocket (9090) und MJPEG (8082) nutzen dasselbe Zertifikat. Ein Rechner ohne diese CA erhaelt eine Zertifikatswarnung fuer `https://amr.local:5173`; Abhilfe: das oeffentliche CA-Zertifikat (`rootCA.pem` aus `mkcert -CAROOT`, nie `rootCA-key.pem`) dort als vertrauenswuerdig eintragen. Fuer den iMac steht das noch aus.

---

## 13) Ablage im Repo

Im Repository:

- `hardware/docs/hardware-setup.md` (dieses Dokument)
- `hardware/docs/*-dokumentation.md` (Bauteil-Dokumentation) und `hardware/docs/neue_hardware.md` (Teileliste)
- `hardware/can-bus/CAN-Bus.md` (CAN-Aufbau) und `hardware/can-bus/amr_vehicle.dbc` (CAN-Signaldatenbank, Single Source of Truth)
- `amr/mcu_firmware/drive_node/include/config_drive.h` und `amr/mcu_firmware/sensor_node/include/config_sensors.h` (Pinbelegung und Parameter)
- `amr/mcu_firmware/drive_node/platformio.ini` und `amr/mcu_firmware/sensor_node/platformio.ini` (Build, Ports, micro-ROS)
- `docs/robot_parameters.md` (Parameterliste) und `docs/serial_port_management.md` (udev, DTR/RTS-Reset)

Nur lokal (per `.gitignore` ausgeschlossen):

- `hardware/schaltplan/`: Schaltplaene je Knoten (`amr_ESP32-S3#1_DriveNode.pdf`, `amr_ESP32-S3#2_SensorNode.pdf`), Pi 5 (`amr_Raspberry_Pi5.pdf`), CAN-Bus (`amr_schaltplan_can.pdf`) und Spannungsversorgung (`schaltplan.pdf`, Stand 12/2025)
- `hardware/kosten/` (Kosten) und `hardware/latex/` (Hardware-Spezifikation)

---

## Anhang A: Entscheidungen (fuer Zukunftssicherheit)

- **12 V Motor-Rail** (3S) beibehalten -> kompatibel zu vielen DC-Motoren/Peripherie.
- **Pi separat** ueber eigenen 5-V-Regler (USB-C, 5 A) -> stabiler ROS-Host.
- **Quadratur-Encoder (A+B)** aktiv: Phase B wurde nachgezogen, Richtungserkennung erfolgt aus Phasenversatz statt PWM-Ansteuerung. 2x-Zaehlung (~748 Ticks/Rev) verdoppelt die Aufloesung gegenueber dem urspruenglichen A-only-Design.
