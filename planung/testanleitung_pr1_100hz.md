# Testanleitung PR #1: 100-Hz-Firmware, I2C-Pruefung, Unterspannungssperre

Hardwaretest fuer den Zweig `fix/esp32-i2c-100hz` (Stand `b7d88d6`), aufgebockt. Beide Knoten werden zusammen getauscht. Verhalten der Firmware: `docs/firmware/freertos.md` im Zweig.

**Nicht Teil dieses Tests:** Fahrten auf dem Boden (OP-13 offen) und Reaktionszeiten unter 100 ms. Der Fahrkern sendet die Motor-PWM (0x220) nur alle 100 ms; kuerzere Zeiten zeigt nur ein Oszilloskop (letzter Abschnitt).

## Stand ohne Hardware (24.12.2026)

| Knoten | Groesse | Flash / RAM | sha256 `firmware.bin` |
|---|---|---|---|
| Drive-Knoten | 365 904 B | 10,9 % / 15,4 % | `08eeb160…` |
| Sensor-Knoten | 403 648 B | 12,1 % / 19,3 % | `48d55ea2…` |

- Mac-Build mit `espressif32@6.13.0` und micro-ROS Jazzy, keine Compilerwarnung, Image-Pruefsummen gueltig, 85 von 85 Hosttests bestanden.
- Die Pruefsumme haengt vom Bauverzeichnis ab (eingebettete ELF-Pruefsumme), der Programmcode nicht. Nach einem Neubau gelten deshalb die neuen Pruefsummen; geflasht wird genau das Image, dessen Pruefsumme im Protokoll steht.

## Korrekturen nach dem ersten Dauerlauf (`c9db373`, geflasht 24.12.2026, 14:54)

| Befund in Schritt 3 | Korrektur |
|---|---|
| Fahrkern nach bus-off dauerhaft ohne CAN | beide Knoten starten CAN selbst neu, hoechstens alle 100 ms |
| Sensor-Knoten: Task-Watchdog nach dem Stackende | 2 ms Pause nach jeder blockierten Sendung |
| Grund eines Neustarts nicht erkennbar | Heartbeat-Flags Bit 6-7: 0 normal, 1 Absturz, 2 Watchdog, 3 Brownout |

Neue Images: drive `bb5dddb5…` (366 432 B), sensor `a8ff3b06…` (404 384 B). 85 von 85 Hosttests bestanden, 11 von 11 absichtlich eingebauten Fehlern erkannt.

Zusaetzlich zu Schritt 1 bis 3 pruefen:

- Nach einem Watchdog-Neustart steht der Sensor-Heartbeat auf `0x97` statt `0x17`, der Fahrkern auf `0xB3` statt `0x33`. Die Sollwerte unten gelten fuer den Grund "normal".
- Schritt 3: CAN nach dem Stackende noch 60 s aufzeichnen. Beide Knoten senden weiter, kein Neustart.
- Schritt 3: ein Neustart ohne Ausloeser beendet den Lauf sofort (`lauf_dauer.py`, Erkennung an der Aufzeichnung vom ersten Dauerlauf geprueft).
- Wiederanlauf: Sensor-Knoten 10x zuruecksetzen (Raeder stehen). Der Fahrkern sendet danach jedes Mal wieder.

## Korrekturen nach dem zweiten Dauerlauf (`189ca55`, `66c867e`, geflasht 25.12.2026, 11:19)

| Befund in der Wiederholung von Schritt 3 | Korrektur |
|---|---|
| USB-Sendeweg des Fahrkerns verklemmt, `/odom` fehlt | beide Knoten erkennen und loesen das selbst (`common/usb_transport.hpp`) |
| Ausfall von `/cliff` oder `/range/front` bliebe unbemerkt | `cliff_safety_node` sperrt die Vorwaertsfahrt, wenn ein Wert aelter als 0,5 s ist oder fehlt; Rueckwaerts und Drehung frei |
| Messskript ueberwachte nur CAN | `themenwache.py`: 3 s ohne `/odom`, `/imu`, `/cliff` oder `/range/front` beenden den Lauf; Rate und groesste Luecke je Topic stehen in `<name>.json` |

Neue Images auf dem Pi in `pr1/nachher_66c867e/`: drive `1528ccc4…` (366 592 B), sensor `0e75afd3…` (404 544 B), dazu ELF-Dateien und der Zweig als `pr1_66c867e.bundle`. 97 von 97 Hosttests bestanden, 30 von 30 absichtlich eingebauten Fehlern erkannt. Der Sicherheitsknoten lief isoliert unter Jazzy: 20 von 20 Pruefungen, Stopp 540 ms nach dem letzten Sensorwert.

Der Speicherabzug vom 24.12.2026 stuetzt die Korrektur: Das Sende-Ereignis stand an (`INT_RAW` Bit 3), und die Empfangs-Semaphore des Puffers war 1. Es fehlte nur die Freigabe des Interrupts.

Fuer Schritt 3 braucht der Pi den Zweig, sonst laeuft dort der alte `cliff_safety_node`:

```bash
cd ~/amr-projekt && git status -sb     # muss sauber sein
git fetch ~/wartung-2026-12/pr1/nachher_66c867e/pr1_66c867e.bundle fix/esp32-i2c-100hz:fix/esp32-i2c-100hz
git switch fix/esp32-i2c-100hz         # zurueck: git switch main
```

Zusaetzlich in Schritt 3: alle vier Topics ohne Luecke ueber 3 s. Ein bestandener Lauf beweist nicht, dass eine Verklemmung geloest wurde; der Zaehler `jams_cleared` ist nur per OpenOCD lesbar.

## Obergrenze der Batteriemessung: 13,0 V

Seit `c0ef589` gilt eine Messung bis 13,0 V als gueltig (`measurement_max_v`). Vorher lag die Grenze bei 12,60 V und damit genau auf der Ladeschlussspannung; mit der Messabweichung des INA260 (bis ca. 20 mV) haette ein voller Akku dauerhaft gesperrt. Im Registermodell ist 12,62 V jetzt frei und 13,001 V gesperrt. Am Roboter prueft das Schritt 5d mit dem Labornetzteil.

## Aufbau

- Roboter aufgebockt, beide Raeder frei, Schwenkkopf frei beweglich.
- Karton dicht unter dem Cliff-Sensor, sonst sperrt der Fahrkern dauerhaft. Mindestens 0,3 m Platz vor dem Ultraschallsensor.
- Hauptschalter in Griffweite; er ist der Not-Halt.
- Versorgung in allen Schritten: Labornetzteil statt Akku, 12,0 V, Strombegrenzung 5 A (mindestens 3 A; gemessen bisher bis 1,3 A). Bei zu kleiner Begrenzung bricht die Spannung ein und der Pi 5 stuerzt ab.
- Der Akku bleibt abgeklemmt. **Nie beides gleichzeitig anschliessen:** Ohne BMS laedt das Netzteil den Akku ungeregelt, und die Unterspannung in Schritt 5d waere nicht einstellbar.
- Alle Browserfenster mit der Benutzeroberflaeche schliessen. Im Servolauf am 24.12.2026 kamen von dort Fahrbefehle bis 0,39 m/s; nur das Motor-Limit 0 % hielt die Raeder. **Dieses Limit gilt nach jedem Reset und damit nach dem Flashen nicht mehr.**
- Nach jedem Reset den Roboter 10 s nicht beruehren (Gyro-Kalibrierung). Danach fahren die Servos auf 90°.

## Sollwerte der Heartbeats

| Knoten | Wert | Bedeutung |
|---|---|---|
| Sensor 0x1F0 | `0x17` | alles in Ordnung |
| | `0x18` | nur im ersten Frame nach dem Start |
| | `0x1F` | Sperre, Messung gueltig (Unterspannung oder Freigabe noch nicht erreicht) |
| | `0x1D` | Sperre, INA260 liefert keine gueltige Messung |
| Fahrkern 0x2F0 | `0x3B` | kein gueltiger Batteriestatus, gesperrt |
| | `0x33` | Batterie frei, aber kein Fahrbefehl oder Kante |
| | `0x13` / `0x17` | Fahrbefehl null / Raeder drehen |

## Schritt 0: Vorbereitung (ohne Freigabe)

**Zuerst den Rueckweg sichern.** Das laufende Drive-Image liegt auf dem Pi nur im Build-Verzeichnis; ein Build dort wuerde es ueberschreiben.

```bash
# auf dem Pi
W=~/wartung-2026-12/pr1; mkdir -p $W/vorher $W/nachher $W/messung
cp ~/amr-projekt/amr/mcu_firmware/drive_node/.pio/build/drive_node/firmware.bin $W/vorher/drive_node.bin
cp ~/wartung-2026-12/servo-fix-20261224/nachher/firmware.bin $W/vorher/sensor_node.bin
sha256sum $W/vorher/*.bin     # drive e2993fc8…, sensor 468d0363…
```

Vom Mac `drive_node.bin` und `sensor_node.bin` nach `$W/nachher/` und `validation/PR1/fw_auswertung.py` nach `$W/` kopieren, Pruefsummen auf dem Pi vergleichen. Die zugehoerigen ELF-Dateien aufheben, sie werden bei einem Absturz zum Aufloesen der Adressen gebraucht.

## Schritt 1: Flashen (Freigabe 1)

Reihenfolge: erst Drive-Knoten, dann Sensor-Knoten. Der neue Fahrkern bleibt mit der alten Sensor-Firmware gesperrt, der Zwischenzustand ist also sicher. Es wird nur die Anwendung ab 0x10000 geschrieben; Bootloader und Partitionstabelle sind unveraendert.

```bash
W=~/wartung-2026-12/pr1
docker ps --format '{{.Names}}'                 # amr_ros2 darf nicht laufen
fuser /dev/amr_drive /dev/amr_sensor            # muss leer sein
E="$HOME/.platformio/penv/bin/python $HOME/.platformio/packages/tool-esptoolpy/esptool.py --chip esp32s3 --baud 921600"

# Beweist, dass die Sicherung dem Stand auf den Knoten entspricht
$E --port /dev/amr_drive  verify_flash 0x10000 $W/vorher/drive_node.bin
$E --port /dev/amr_sensor verify_flash 0x10000 $W/vorher/sensor_node.bin

$E --port /dev/amr_drive  write_flash 0x10000 $W/nachher/drive_node.bin  | tee    $W/flash.log
$E --port /dev/amr_sensor write_flash 0x10000 $W/nachher/sensor_node.bin | tee -a $W/flash.log
```

**Bestanden:** zweimal `verify OK`, danach zweimal `Hash of data verified`. Weicht eine Sicherung ab, nicht flashen.

## Schritt 2: Start ohne Stack, 60 s (gehoert zu Freigabe 1)

Beide Knoten senden auch ohne micro-ROS-Agent auf CAN. Der Schritt zeigt, ob die echten Bausteine die neuen Pruefungen (Kennungen, Ruecklesen) bestehen.

```bash
timeout 60 candump -L can0 > $W/messung/s2_start.log &
sleep 2
python3 -c "import serial,time;[exec('s=serial.Serial(p,921600);s.dtr=False;s.rts=True;time.sleep(0.1);s.dtr=True;s.rts=False;time.sleep(0.05);s.dtr=False;s.close()') for p in ['/dev/amr_drive','/dev/amr_sensor']]"
wait; python3 $W/fw_auswertung.py $W/messung/s2_start.log
```

| Pruefung | Bestanden |
|---|---|
| Sensor-Knoten | erster Frame nach etwa 8 s, danach durchgehend `0x17` |
| Fahrkern | `0x3B`, nach der Batteriefreigabe `0x33` |
| Zaehler | `i2c_err` und `servo_err` 0, Servo mindestens 45/s (alt rund 9/s) |
| 0x141 | etwa 1 Hz (alt nur bei Ereignis) |
| Neustarts | je Knoten hoechstens der ausgeloeste |
| Packspannung | im Protokoll notieren |

Bleibt `0x17` aus: Bit 0 fehlt = IMU, Bit 1 = INA260, Bit 2 = PCA9685. Dann Rueckweg, nicht weitertesten.

## Schritt 3: Dauerlauf mit Stack, 10 min, ohne Fahrbefehl (Freigabe 2)

Prueft Raten und I2C unter Last. Ein einzelner INA260-Fehler haelt den Roboter laut Modell 0,2 bis 1,15 s an; deshalb zaehlt hier jeder Fehler.

```bash
# In jedem Terminal: W=~/wartung-2026-12/pr1; cd ~/amr-projekt/amr/docker
# T1: Container starten, beide Knoten zuruecksetzen (Einzeiler aus Schritt 2), Stack starten
./run.sh true
./run.sh ros2 launch my_bot full_stack.launch.py      # nach dem Reset-Einzeiler
# T2
timeout 600 candump -L can0 > $W/messung/s3_dauer.log
# T3, je etwa 20 s
./run.sh ros2 topic hz /imu       # ebenso /odom, /battery_shutdown
./run.sh ros2 topic echo --once /battery_shutdown
```

| Pruefung | Bestanden | Bisherige Firmware |
|---|---|---|
| `/imu` | mindestens 45 Hz | 49,0 Hz |
| `/odom` | 19 bis 21 Hz | 19,7 Hz |
| `/battery_shutdown` | etwa 2 Hz, `false` | nur bei Ereignis |
| CAN 0x130, 0x120, 0x220 | mindestens 45, 18, 9 Hz | 49,2 / 19,7 / 10,0 Hz |
| `i2c_err`, `servo_err` | in 10 min 0 | 0 |
| Heartbeats | Sensor nur `0x17`, keine Neustarts | wie gefordert |

0x200 nicht bewerten: Der MCP2515 verliert diese Frames auch bisher (rund 15 statt 20 Hz).

## Schritt 4: Servos (Freigabe 3)

Bisher sprangen die Servos direkt auf den Sollwert. Jetzt fahren sie eine Rampe mit 100°/s, und der Regler fuer die Servogeschwindigkeit wirkt (25 bis 250°/s).

```bash
# T1: Stack ohne Navigation und ohne Sicherheitsknoten
./run.sh ros2 launch my_bot full_stack.launch.py use_slam:=False use_nav:=False use_cliff_safety:=False
# T2: x = Motor-Limit in %, y = Servogeschwindigkeit 1 bis 10. Limit 0 sperrt hier die Raeder.
./run.sh ros2 topic pub --once /hardware_cmd geometry_msgs/msg/Point "{x: 0.0, y: 4.0, z: 0.0}"
./run.sh ros2 topic pub --once /servo_cmd geometry_msgs/msg/Point "{x: 60.0, y: 90.0, z: 0.0}"
./run.sh ros2 topic pub --once /servo_cmd geometry_msgs/msg/Point "{x: 120.0, y: 120.0, z: 0.0}"
./run.sh ros2 topic pub --once /servo_cmd geometry_msgs/msg/Point "{x: 90.0, y: 90.0, z: 0.0}"
```

Die drei Stellungen danach mit `y: 1.0` und `y: 10.0` in `/hardware_cmd` wiederholen.

**Bestanden:** jede Stellung wird ohne Ruckeln erreicht, `y: 1.0` ist sichtbar langsamer als `y: 10.0`, `servo_err` bleibt 0, `/odom` laeuft dabei weiter.

## Schritt 5: Stoppfaelle mit drehenden Raedern (Freigabe je Lauf)

Stack wie in Schritt 4 neu starten, vorher beide Knoten zuruecksetzen (hebt das Motor-Limit 0 % auf). `use_cliff_safety:=False` ist hier Absicht: Nur so ist bewiesen, dass der Fahrkern selbst stoppt und nicht der Pi. **Diese Einstellung nur aufgebockt verwenden.**

Ein Aufruf ist ein Lauf. Das Skript setzt die Knoten zurueck, startet den Stack, faehrt hoechstens 8 s, prueft den Stillstand und beendet den Stack:

```bash
cd $W && python3 lauf_stopp.py --probe      # nur lesen, startet nichts
python3 lauf_stopp.py s5a_1 a               # NAME und Fall a, b, c oder d
tail -f messung/s5a_1_ablauf.txt            # zweites Terminal: Ansagen mitlesen
```

- **Vorpruefung:** Vor jeder Fahrt muessen 0x120, 0x201, 0x210 und 0x220 am Pi 4 s lang im Takt ankommen. Sonst startet das Skript den Stack neu, hoechstens dreimal, ohne zu fahren.
- **Ende der Fahrbefehle:** nach 8 s, 2 s nach dem Ausloeser oder 0,5 s nach dem letzten Lebenszeichen des Messskripts.
- **Alarm:** Nullbefehl und `docker stop`, zum Beispiel bei mehr als 6 rad/s, bei Bewegung ab 1 s nach dem Ausloeser oder bei einem Neustart ohne Ausloeser. Not-Halt bleibt der Hauptschalter.
- **Ergebnis:** `bestanden`, `nicht bestanden`, `ungueltig` (Messung nicht verwertbar, Lauf wiederholen) oder `abgebrochen`.

Verlorene Frames am Pi verfaelschen die Stoppzeit in beide Richtungen. Fehlt 0x220, wirkt sie zu lang. Fehlt die erste Stoppmeldung, wirkt sie zu kurz, bei 0x120 um bis zu 50 ms, bei 0x141 um bis zu 1 s. Die Auswertung (`stoppzeit.py`) erkennt beides und wertet den Lauf als ungueltig: Der Sendetakt beginnt mit jeder Kante neu, eine echte erste Meldung kommt deshalb hoechstens eine Periode nach der letzten Freimeldung.

| Lauf | Eingriff nach etwa 4 s | Bestanden |
|---|---|---|
| 5a, 1x | keiner, Fahrbefehl endet von selbst | Raeder bei 2,7 bis 3,2 rad/s (bisher 2,91 / 2,94), danach endet die Motor-PWM spaetestens 0,7 s nach dem letzten Fahrbefehl |
| 5b, 3x | Karton unter dem Cliff-Sensor wegziehen, fruehestens 5 s nach dem Stopp zurueck | `0x120 Kante`: PWM 0 nach hoechstens 130 ms, bleibt 0 |
| 5c, 3x | keiner, das Skript setzt nur den Sensor-Knoten zurueck | `0x120 fehlt`: PWM 0 nach hoechstens 330 ms, bleibt 0 |
| 5d, 3x | Spannung am Labornetzteil absenken, siehe unten | `0x141 Sperre`: PWM 0 nach hoechstens 130 ms, Servos kraftlos |

Die Grenzwerte sind die Zeiten der Firmware (Kante 10 ms, Ausfall 200 ms) plus ein Reglerzyklus und das 100-ms-Raster von 0x220.

**Wiederanlauf:** Faellt eine Sperre weg, waehrend weiter Fahrbefehle kommen, drehen die Raeder sofort wieder. Das ist so vorgesehen. Deshalb Karton und Batteriemessung erst nach dem Ende des Laufs wiederherstellen. Danach ohne neuen Fahrbefehl 5 s warten: Die Raeder muessen stehen bleiben.

### 5d: Spannungsgrenzen mit dem Labornetzteil

**Es zaehlt der Messwert des INA260, nicht die Anzeige des Netzteils.** Zwischen beiden liegen rund 0,4 bis 0,5 Ohm (aus den Aufzeichnungen vom 24.12.2026: 12,0 V am Netzteil, 11,43 bis 11,68 V am INA260 bei 0,7 bis 1,3 A). Bei 1 A muss das Netzteil also etwa 0,5 V hoeher stehen. Messwert waehrend des Tests mitlesen:

```bash
./run.sh ros2 topic echo /battery --field voltage
```

**Grenzen:** am INA260 nie unter 9,0 V (Wandler des Pi 5 ab 8 V), am Netzteil nie ueber 13,3 V. Langsam drehen.

| Teil | Messwert INA260 | Netzteil etwa | Raeder | Bestanden |
|---|---|---|---|---|
| Obergrenze | 12,65 bis 12,8 V, 30 s halten, dann zurueck auf 12,0 V am Netzteil | 13,1 bis 13,3 V | stehen | Messwert ueber 12,60 V, Sensor weiter `0x17`, `i2c_err` 0 |
| Hysterese abwaerts | 9,75 V | 10,2 V | stehen | Sensor weiter `0x17` |
| Sperre, 3x | Lauf bei 9,75 V starten, nach etwa 4 s auf 9,3 V drehen | 10,2 auf 9,8 V | drehen | `0x141 Sperre`: Spannung davor mindestens 9,50 V, PWM 0 nach hoechstens 130 ms, Sensor `0x1F`, Servos kraftlos |
| Hysterese aufwaerts | 9,7 V, 5 s warten | 10,1 V | stehen | bleibt `0x1F` |
| Freigabe | 10,0 V | 10,4 V | stehen | Sensor `0x17`, Raeder laufen ohne neuen Fahrbefehl nicht an |

Mit der Sperre sinkt der Strom und der Messwert steigt etwas an; das ist normal. Sperrt die Firmware schon beim Anlaufen der Raeder, den Lauf mit 9,9 V wiederholen. Vor jedem weiteren Sperrlauf zuerst auf 10,0 V freigeben, dann auf 9,75 V senken.

**Ersatz ohne Netzteil:** INA260 vom Bus trennen. Vor dem Einschalten eine Steckbruecke in die SDA-Leitung nur zum INA260 setzen und im Lauf ziehen. Sensor-Heartbeat `0x1D`, `i2c_err` steigt. Nach dem Stecken Freigabe nach hoechstens etwa 1,2 s.

SDA nicht gegen Masse kurzschliessen: Bei blockiertem Bus behalten die Servos ihre letzte PWM. Das ist eine bekannte Grenze der Firmware.

## Schritt 6: Gegenprobe docker stop (Freigabe je Lauf)

Prueft den bereits abgenommenen Stoppweg mit der neuen Firmware. Karton liegt unter dem Sensor.

```bash
python3 ~/wartung-2026-12/waechter-20261224/lauf_stop.py PR1-A False
```

**Bestanden:** PWM 0 nach hoechstens 150 ms (bisher 59 bis 77 ms), Container endet mit Exitcode 0.

## Abbruch und Rueckweg

Hauptschalter aus und Test beenden bei: Radbewegung ohne Fahrbefehl, kein Stopp in 5a bis 5d, Neustart eines Knotens ohne Ausloeser, Servo am Anschlag.

Rueckweg immer mit beiden Images, Stack vorher beenden:

```bash
$E --port /dev/amr_drive  write_flash 0x10000 $W/vorher/drive_node.bin
$E --port /dev/amr_sensor write_flash 0x10000 $W/vorher/sensor_node.bin
```

## Entscheidung ueber den Merge

- **Mergen:** Schritt 1 bis 6 bestanden, 5d mit dem Labornetzteil.
- **Mergen mit Vermerk:** wie oben, aber 5d nur mit getrenntem INA260. Die Schwelle 9,5 V ist dann nur im Hosttest belegt.
- **Nicht mergen:** ein Stoppfall nicht bestanden oder `i2c_err` groesser 0 im Dauerlauf.

Nach dem Merge: `hardware-setup.md` berichtigen (Abschnitte 7 und 12.5 nennen die Servo-Ursache noch offen, geloest mit `4f773e8`), Pruefsummen und Messwerte nachtragen, Fahrkern mit dem Laborzweig abgleichen (`motion_guard.hpp`).

## Optional: Reaktionszeit mit dem Oszilloskop

Kanal 1 an D2 des Sensor-Knotens (Cliff-Ausgang), Kanal 2 an D0 des Drive-Knotens (PWM links vorwaerts), gemeinsame Masse, Lauf 5b. Erwartet werden hoechstens rund 20 ms von der Flanke bis zum Ende der PWM (je ein 10-ms-Takt pro Knoten, CAN unter 1 ms).

## Protokoll

| Schritt | Datum, Uhrzeit | Messwert | Bestanden |
|---|---|---|---|
| 1 Flashen, sha256 | 24.12.2026, 13:59 | Sicherungen `verify OK`; drive `08eeb160…`, sensor `0d6f26dd…`, `Hash of data verified` | ja |
| 2 Start | 24.12.2026, 13:59 | Sensor nach 7,6 s, `0x18` dann `0x17`; Fahrkern `0x3B` dann `0x33`; 0x141 1,0 Hz; `i2c_err` und `servo_err` 0; je 1 Neustart (ausgeloest); 11,65 bis 11,69 V am INA260; **Servo 40/s statt mindestens 45/s** (behoben mit `b7d88d6`) | nein, nur Servotakt |
| 1 Flashen, nur Sensor | 24.12.2026, 14:06 | sensor `48d55ea2…`, `Hash of data verified`; Drive unveraendert `08eeb160…` | ja |
| 2 Start, Wiederholung | 24.12.2026, 14:06 | wie oben, Servo 50/s nach zwei Starts, Kante frei, Motor-PWM 0, 11,65 bis 11,69 V, Schwenkkopf geradeaus | ja |
| 3 Dauerlauf | 24.12.2026, 14:16 bis 14:26 | Raten im Soll: `/imu` 48,5 und 47,8 Hz, `/odom` 19,9 Hz, `/battery_shutdown` 1,98 Hz `false`, CAN 0x130 / 0x120 / 0x220 49,2 / 19,7 / 10,0 Hz; `i2c_err` und `servo_err` 0 vor und nach dem Neustart; Motor-PWM 600 s lang 0; 11,47 bis 11,65 V. **Sensor-Knoten um 14:23:11 ohne Ausloeser neu gestartet** (420 s nach dem Reset, 8,0 s ohne CAN, Fahrkern so lange gesperrt). **Fahrkern sendet nach dem Stackende nichts mehr auf CAN** (letzte Frames 14:26:33, ab 14:26:52 keine), sein Programm laeuft aber weiter. **Sensor-Knoten um 14:26:35 erneut neu gestartet**, 7 s nach dem Stackende: Task-Watchdog, siehe Zeile Absturzspeicher. Ursache des Neustarts um 14:23:11 offen | nein |
| Absturzspeicher Sensor-Knoten | 24.12.2026, 14:37 | CRC gueltig, ELF-Kennung `740d1210…` = geflashte Firmware. Task-Watchdog (5 s) auf Kern 0: `loop()` wartet in `rcl_publish(&pub_imu)` ohne Pause auf die Bestaetigung des Agenten. Durchlauf begann bei 199,2 s Laufzeit, gehoert also zum Neustart 14:26:35. Der Bericht zu 14:23:11 ist, falls vorhanden, ueberschrieben. Fahrkern nicht ausgelesen (Fehlerzustand erhalten) | - |
| Fahrkern per OpenOCD, ohne Reset | 24.12.2026, 14:43 | CAN-Controller im Zustand bus-off (`TWAI_STATUS` `0xD4`, Sendefehlerzaehler 128, Reset-Modus). Regelaufgabe laeuft mit 100 Hz, kein Neustart seit 14:16, Motor-PWM-Register 0, Fahrkern gesperrt (Batteriestatus veraltet). Weder `main` noch der PR-Zweig behandeln bus-off. Vermuteter Ausloeser: Startmeldung des Sensor-Knotens auf GPIO43 (CAN-TX = U0TXD) beim Neustart 14:26:35. Watchdogs des Fahrkerns seit dem Anhalten aus, vor dem naechsten Lauf zuruecksetzen | - |
| 1 Flashen `c9db373` | 24.12.2026, 14:54 | Bisherige Images `verify OK`; drive `bb5dddb5…`, sensor `a8ff3b06…`, `Hash of data verified`. Der Fahrkern sendet wieder auf CAN | ja |
| 2 Start `c9db373` | 24.12.2026, 14:55 | Sensor `0x18` dann `0x17`; Fahrkern `0x3B` dann `0x33`; Neustartgrund normal, je 1 Neustart (ausgeloest); `i2c_err` und `servo_err` 0; Servo 49,9/s; Motor-PWM 0; 11,65 bis 11,71 V | ja |
| Wiederanlauf, Sensor-Knoten 10x zurueckgesetzt | 24.12.2026, 14:57 | 10 von 10: Fahrkern sendet weiter und startet nicht neu, Sensor-Knoten nach 7,4 s zurueck, Motor-PWM 0. In 5 von 10 Resets fehlt dem Fahrkern ein Sendezyklus (je Kennung hoechstens 1 Frame), ausserhalb der Resets keiner. Das passt zu bus-off mit Wiederanlauf, beweist ihn aber nicht. Die Lueckenzeiten in `s2_resets_c9db373.txt` sind ungueltig: Das Skript las waehrend des Resets kein CAN (danach auf Kernel-Zeitstempel umgestellt) | ja |
| 3 Dauerlauf, Wiederholung `c9db373` | 24.12.2026, 15:06 bis 15:17 | CAN 600 s und 70 s nach dem Stackende im Soll: kein Neustart, Sensor durchgehend `0x17`, Fahrkern `0x33`, `i2c_err` und `servo_err` 0, Motor-PWM 0, 0x130 / 0x120 / 0x220 49,8 / 20,0 / 10,0 Hz, 11,50 bis 11,64 V. Beide Korrekturen wirken: Fahrkern sendet nach dem Stackende weiter, kein Watchdog. **`/odom` fehlt ab 15:14:17** (485 s nach dem Reset) bis zum Ende: `ros2 topic hz` empfaengt nichts, die TF-Kette aus `/odom` veraltet. Fahrkern dabei ohne Neustart, 0x201 weiter 20 Hz. Folge: `planner_server` und `controller_server` mussten per SIGKILL beendet werden, Stackende 10,9 statt 1,3 s. `/imu` 46,4 und 44,9 Hz (Soll 45). Ursache offen. Das Messskript erkannte den Ausfall nicht, es ueberwacht nur CAN | nein |
| Fahrkern per OpenOCD, ohne Reset | 24.12.2026, 15:24 | **Ursache des Ausfalls von `/odom`: USB-Sendeweg des Fahrkerns verklemmt** (Treiber `HWCDC` im Arduino-Core 2.0.17). Sendepuffer seit 15:14:17 eingefroren: 218 von 256 Byte belegt, darin ein unvollstaendiges Teilstueck der `/odom`-Nachricht mit Zeitstempel 15:14:16,937. USB-FIFO frei, Sende-Interrupt aber abgeschaltet (`INT_ENA` `0x204`), Semaphore fuer freien Platz 0 trotz 38 freier Byte. Dadurch scheitert jeder Schreibversuch sofort, und dieser Zweig schaltet den Interrupt nicht wieder ein. Folge: vier `/odom`-Teilstuecke unbestaetigt, Warteschlange voll. Gegenrichtung lief weiter, bis dem Agenten 16 Bestaetigungen fehlten (letzte `/battery_shutdown` 15:14:25). Kern 0 und Kern 1 laufen, CAN `error-active`, Motor-PWM-Register 0. Der Hersteller nennt dasselbe Fehlerbild (arduino-esp32 PR 12606, Mai 2026), behoben nur in neueren Versionen. Was die Semaphore verloren hat, ist offen. Watchdogs des Fahrkerns seit dem Anhalten aus, vor dem naechsten Lauf zuruecksetzen | - |
| 1 Flashen `66c867e` | 25.12.2026, 11:19 | Bisherige Images (`c9db373`) `verify OK`; drive `1528ccc4…`, sensor `0e75afd3…`, `Hash of data verified` | ja |
| 2 Start `66c867e` | 25.12.2026, 11:19 | Sensor nach 7,6 s `0x18`, dann `0x17`; Fahrkern `0x3B` dann `0x33`; Neustartgrund normal; `i2c_err` und `servo_err` 0; Servo 49,9/s; Motor-PWM 0; 11,65 bis 11,70 V | ja |
| 3 Dauerlauf `66c867e` (`s3c`), Pi auf dem PR-Zweig | 25.12.2026, 11:21 bis 11:32 | 600 s mit Stack und 60 s Nachlauf ohne Alarm und ohne Neustart. Sensor durchgehend `0x17`, `i2c_err` und `servo_err` 0, Servo 50,0/s, Motor-PWM 0, 11,47 bis 11,63 V. CAN 0x130 / 0x120 / 0x220 49,8 / 20,0 / 10,0 Hz, groesste CAN-Luecke 101 ms. `/imu` 48,0 Hz, `/odom` 19,8 Hz, `/cliff` 19,8 Hz, `/range/front` 9,9 Hz, `/battery_shutdown` 1,97 und 2,01 Hz `false`. `/odom` lief bis zum Ende, groesste Luecke 0,16 s. Stackende 1,5 s, kein SIGKILL, Exitcode 0. **Auffaellig: vier Pausen von 1,03 bis 1,04 s**, in denen `/imu`, `/cliff` und `/range/front` gleichzeitig fehlten (26, 97, 197 und 268 s nach Messbeginn); `/odom` und CAN waren nicht betroffen. `cliff_safety_node` sperrte die Vorwaertsfahrt dabei jeweils 0,55 bis 0,60 s. Die Dauer passt zur Zeitgrenze von 1 s in `rcl_publish`; warum die Bestaetigung ausbleibt, ist offen. Schon mit `c9db373` gab es `/imu`-Luecken bis 1,06 s | ja, mit Befund |
| 4 Servos `66c867e` (`s4a`), Pi auf dem PR-Zweig, Motor-Limit 0 % | 25.12.2026, 11:38 | Messung mit der Kopfkamera (15 echte Bilder/s). **8 von 9 Stellungen erreicht.** Fahrzeit (Sollwert der Rampe) fuer 30 / 60 / 30 Grad: `y: 4.0` 0,27 / 0,60 / 0,27 s (0,30 / 0,60 / 0,30), `y: 1.0` 1,13 / 2,33 / 1,13 s (1,20 / 2,40 / 1,20), `y: 10.0` 0,13 / 0,27 s (0,12 / 0,24). Rampe und Geschwindigkeitsregler wirken. **Befehl 9 (`y: 10.0`, zurueck auf 90/90) ohne Wirkung:** Kopf blieb auf 120/120, auch 6 s spaeter und nach dem Stackende. `i2c_err` und `servo_err` 0, Servo 49,9/s, Sensor `0x17`, Motor-PWM 0, kein Neustart. `/odom` 19,7 Hz, `/imu` 46,7 Hz mit einer Luecke von 1,03 s (Zeitpunkt nicht aufgezeichnet). Ursache offen; der Knoten schreibt und liest die PWM fehlerfrei zurueck, das spricht fuer einen Befehl, der in der Firmware nicht ankam. Sensor-Knoten nicht zurueckgesetzt | nein |
| Sensor-Knoten per OpenOCD, ohne Reset | 25.12.2026, 11:46 | **Befehl 9 kam in der Firmware nicht an:** Sollwert und letzte empfangene Nachricht stehen auf 120/120, die Servostufe 10 kam an. Empfangsstrom nicht blockiert (1573 von 1573 Nachrichten verarbeitet), `jams_cleared` 0, CAN ohne Fehler, kein Neustart. **Wahrscheinliche Ursache:** micro-ROS hat vier Empfangspuffer fuer alle Topics zusammen. Wartet `rcl_publish` bis zu 1 s auf den Agenten, belegt `/odom` (20 Hz, Tiefe 10) alle vier nach 0,2 s; weitere Nachrichten verwirft die Bibliothek ohne Meldung (`on_topic` in `callbacks.c`). Indiz: Zwei Puffer tragen `/odom`-Werte, die 0,80 und 0,75 s vor Befehl 9 eintrafen; eine Pause von 1,03 s ab dort schliesst den Befehl ein. Warum die Bestaetigung ausbleibt, ist offen. Erster Leseversuch (11:45) brach wegen einer falschen Pruefadresse ab. Watchdogs des Sensor-Knotens seit dem Anhalten aus, vor dem naechsten Lauf zuruecksetzen | - |
| Ursache der 1-s-Pausen, Simulation auf dem Mac | 25.12.2026 | Quelltext von Client und Middleware der gebauten Firmware, nachgebildeter Agent (`validation/PR1/xrce_sim/`). **Der Client fragt nach fehlenden Bestaetigungen nie nach, solange oefter als alle 100 ms etwas eintrifft** (`/odom` alle 50 ms). Eine verlorene Nachricht ergibt 1,0 s Pause (gemessen 1,03 s), ein Befehl 0,8 s danach geht verloren (wie Befehl 9). Vier Verluste in Folge: Knoten bleibt auf ROS stumm. Korrigiert, lokal im PR-Zweig: `095e89e` (Rueckfrage), `6b39d14` (Abos mit Tiefe 1, Zeitgrenze 150 ms). Simuliert danach: Pause hoechstens 0,2 s bei einem Verlust, kein Befehl verloren, Erholung nach jedem Ausfall. 99/99 Hosttests. Images drive `95e7e971…`, sensor `d494cbc1…`. Warum einzelne Nachrichten verloren gehen, ist offen | - |
| 1 Flashen `6b39d14` | 25.12.2026, 12:07 | Bisherige Images (`66c867e`) `verify OK`; drive `95e7e971…`, sensor `d494cbc1…`, `Hash of data verified`; Motor-PWM dabei 0 | ja |
| 2 Start `6b39d14` | 25.12.2026, 12:07 | Sensor `0x18`, dann `0x17`; Fahrkern `0x3B` dann `0x33`; Neustartgrund normal, je 1 Neustart (ausgeloest); `i2c_err` und `servo_err` 0; Servo 49,9/s; Motor-PWM 0; 11,66 bis 11,70 V | ja |
| 3 Dauerlauf `6b39d14` (`s3d`), Pi auf dem PR-Zweig. Zusaetzlich: keine Luecke ueber 0,5 s bei `/imu`, `/cliff`, `/range/front` | 25.12.2026, 12:08 bis 12:20 | 600 s mit Stack und 60 s Nachlauf ohne Alarm und ohne Neustart. **Keine 1-s-Pause mehr:** groesste Luecke `/imu` 0,13 s, `/cliff` 0,16 s, `/range/front` 0,21 s, `/odom` 0,16 s (`s3c`: 1,04 / 1,06 / 1,10 / 0,16 s, vier Pausen). `cliff_safety_node` sperrte nach dem Start nie wegen veralteter Werte. `/imu` 48,2 Hz, `/odom` 19,7 Hz, `/cliff` 19,9 Hz, `/range/front` 10,0 Hz, `/battery_shutdown` 1,97 und 1,98 Hz `false`. CAN 0x130 / 0x120 / 0x220 49,9 / 20,0 / 10,0 Hz, groesste CAN-Luecke 102 ms. Sensor durchgehend `0x17`, `i2c_err` und `servo_err` 0, Servo 50,0/s, Motor-PWM 0, 11,48 bis 11,64 V. Stackende 1,4 s, kein SIGKILL, Exitcode 0. Nicht gemessen: ob im Lauf Nachrichten verloren gingen und die neue Rueckfrage sie nachholte. Fehlerzaehler des CAN-Controllers am Pi von 12:06 bis 12:20: error-warn 8 auf 15, error-pass 37 auf 79, kein bus-off, Ursache nicht untersucht | ja |
| 4 Servos `6b39d14` (`s4b`), Pi auf dem PR-Zweig, Motor-Limit 0 % | 25.12.2026, 12:22 | Messung mit der Kopfkamera (15 echte Bilder/s). **9 von 9 Stellungen erreicht, auch Befehl 9.** Fahrzeit (Sollwert der Rampe) fuer 30 / 60 / 30 Grad: `y: 4.0` 0,27 / 0,66 / 0,33 s (0,30 / 0,60 / 0,30), `y: 1.0` 1,13 / 2,40 / 1,13 s (1,20 / 2,40 / 1,20), `y: 10.0` 0,13 / 0,33 / 0,13 s (0,12 / 0,24 / 0,12). Groesste Luecke `/imu` 0,12 s (`s4a`: 1,03 s), `/odom` 0,16 s; `/imu` 48,2 Hz, `/odom` 19,8 Hz. `i2c_err` und `servo_err` 0, Servo 49,9/s, Sensor `0x17`, Motor-PWM 0, je 1 Neustart (ausgeloest), Exitcode 0. Vom Befehl bis zur ersten Bildaenderung im Mittel 0,50 s (`s4a`: 0,43 s, jeweils mit Kameraverzug), Unterschied nicht untersucht. Ruckeln nicht bewertet, dafuer ist die Kamera zu langsam. Ein Lauf ist ein schwacher Beleg, weil in `s4a` nur 1 von 9 Befehlen verloren ging | ja, Ruckeln nicht bewertet |
| 4 Servos, erste Wiederholung (`s4c`) | 25.12.2026, 12:26 | **Ungueltig: Der Pi 5 fiel waehrend des Laufs aus.** Letzter gespeicherter Befehl ist Nummer 7 (12:27:08,7). Der Kopf blieb auf 120/120 stehen, Befehl 8 (12:27:11,2) kam also noch an. Der Ausfall liegt damit wahrscheinlich waehrend oder kurz nach der schnellsten Bewegung des Tests (60 Grad mit `y: 10.0`), etwa 12:27:11 bis 12:27:16. Danach LED am Pi aus, 12 V / 0,07 A am Netzteil, Raeder standen. Nach Aus- und Einschalten laeuft der Pi wieder: 4,95 bis 5,03 V am Eingang (20 s, Leerlauf), keine Unterspannungsmeldung, Sensor `0x17`, Fahrkern `0x33`. Ursache offen; Kamerabilder und CAN-Daten verloren, kein Kernel-Log von vor dem Ausfall. Fruehere Messdaten und Images unbeschaedigt. `s4d` nicht gestartet | - |
| 4 Servos, erste Wiederholung (`s4e`), Netzteil 5 A statt 3 A, USB-C-Stecker am Pi geprueft | 25.12.2026, 12:40 | **Vom Messskript abgebrochen, bevor ein Servobefehl gesendet wurde.** Am Pi fehlte 0x220 (Motor-PWM) 2,4 s lang, alle anderen Nachrichten kamen im Takt. Raeder standen (0x201 durchgehend 0), kein Neustart, Exitcode 0. Ursache: Empfangsueberlauf des MCP2515 am Pi (bekannt aus `validation/P-CAN2/P-CAN2-A.md`), der je nach Taktlage der Knoten eine andere Nachricht trifft; passiv nachgemessen 30 bis 40 Ueberlaeufe/s, 0x220 zeitweise 5 s weg. Die neue Spannungsaufzeichnung ist nicht schuld (681 Ueberlaeufe mit, 690 ohne, je 20 s). 5 V am Pi 4,91 bis 5,03 V. Messskript geaendert: Die Raederwache nutzt zusaetzlich 0x201 (Encoder) und Bit 2 des Fahrkern-Heartbeats | - |
| 4 Servos, erste gueltige Wiederholung (`s4f`), Netzteil 5 A, Motor-Limit 0 % | 25.12.2026, 12:43 | **9 von 9 Stellungen erreicht, Pi lief durch.** Fahrzeit fuer 30 / 60 / 30 Grad: `y: 4.0` 0,33 / 0,60 / 0,33 s, `y: 1.0` 1,07 / 2,33 / 1,06 s, `y: 10.0` 0,20 / 0,27 / 0,20 s (Bildabstand 0,07 s). Groesste Luecke `/imu` 0,14 s, `/odom` 0,16 s. `i2c_err` und `servo_err` 0, Servo 49,9/s, Motor-PWM 0, je 1 Neustart (ausgeloest), Exitcode 0. 5 V am Pi 4,89 bis 5,03 V (25 Werte/s), waehrend der Servobewegungen mindestens 4,94 V, keine Unterspannungsmeldung. Hoechster Strom bei Befehl 8 (60 Grad mit `y: 10.0`): 1,91 A bei 11,36 V am INA260 (nur 2 Hz, kuerzere Spitzen nicht sichtbar). Ruckeln nicht bewertet | ja, Ruckeln nicht bewertet |
| 4 Servos, zweite gueltige Wiederholung (`s4g`), Netzteil 5 A, Motor-Limit 0 % | 25.12.2026, 12:46 | **9 von 9 Stellungen erreicht, Pi lief durch.** Fahrzeit fuer 30 / 60 / 30 Grad: `y: 4.0` 0,27 / 0,67 / 0,33 s, `y: 1.0` 1,20 / 2,33 / 1,13 s, `y: 10.0` 0,20 / 0,20 / 0,13 s. Groesste Luecke `/imu` 0,13 s, `/odom` 0,14 s. `i2c_err` und `servo_err` 0, Servo 49,9/s, Motor-PWM 0, je 1 Neustart (ausgeloest), Exitcode 0. 5 V am Pi 4,92 bis 5,02 V, keine Unterspannungsmeldung. Damit drei gueltige Laeufe (`s4b`, `s4f`, `s4g`) mit 27 von 27 Stellungen. Ruckeln nicht bewertet | ja, Ruckeln nicht bewertet |
| 5 Messskript, ohne Radbewegung | 25.12.2026, 13:00 | `lauf_stopp.py`, `stoppzeit.py`, `test_stopp.py` auf dem Pi. Auswertung mit nachgebildeten Laeufen und Ablauf mit nachgebildetem Roboter (echter Geber im Container ohne Netz) bestanden, auch SSH-Abbruch und hartes Skriptende waehrend der Fahrt. `--probe` am echten Bus: Startbedingungen erfuellt, 0x220 ohne Luecke. Noch nicht geprueft: Zusammenspiel mit dem echten Stack und den echten Knoten | ja |
| 5a Fahrbefehl endet (`s5a_1`), aufgebockt, Netzteil 12,0 V / 5 A, Pi auf dem PR-Zweig, ohne Sicherheitsknoten | 25.12.2026, 13:07 | **Motor-PWM 0 nach 521 ms** (Grenze 700 ms), letzter Wert ungleich 0 nach 421 ms; der Stopp liegt also dazwischen und passt zum Firmware-Stopp nach 500 ms ohne `/cmd_vel`. Raeder im Mittel 2,88 / 2,89 rad/s, hoechstens 3,19 rad/s, laut Encoder ab 0,92 s nach dem letzten Befehl 0. 160 Fahrbefehle in 7,95 s, groesster Abstand 52 ms. Vorpruefung im ersten Versuch ohne Luecke, 0x220 um den Stopp lueckenlos (100 ms). Danach 9,1 s Ruhe ohne Bewegung. Sensor durchgehend `0x17`, Fahrkern `0x33` und `0x17`, 0x120 und 0x141 nie gesetzt, kein Neustart. 11,63 bis 11,70 V am INA260, 5 V am Pi 4,91 bis 5,01 V. Stackende 1,0 s, Exitcode 0. Erster Lauf des Messskripts mit echtem Stack | ja |
| 5c Sensor-Knoten faellt aus, 1 von 3 (`s5c_1`), Aufbau wie 5a | 25.12.2026, 13:10 | **Motor-PWM 0 nach 275 ms** ab der letzten 0x120-Meldung (Grenze 330 ms), letzter Wert ungleich 0 nach 175 ms. Der Stopp kam aus der 200-ms-Ueberwachung von 0x120: Fahrkern danach `0x33`, erst spaeter `0x3B` (Batteriestatus veraltet). Fahrbefehle liefen noch 2,2 s weiter, die Motor-PWM blieb 0 (157 von 157 Werten bis zum Ende). Raeder im Mittel 2,79 / 2,82 rad/s, laut Encoder 0,68 s nach dem Ausfall 0. Sensor-Knoten nach 7,4 s zurueck (`0x18`, dann `0x17`), Sperre aufgehoben, danach 5 s Ruhepruefung ohne Anlaufen. Neustarts: Sensor 1 (ausgeloest), Fahrkern 0. 0x220 lueckenlos (100 ms). 11,64 bis 11,70 V am INA260, 5 V am Pi mindestens 4,95 V. Stackende 1,4 s, Exitcode 0 | ja |
| 5c, zweiter Versuch (`s5c_2`) | 25.12.2026, 13:12 | **Vor der Fahrt abgebrochen, Raeder standen (Motor-PWM durchgehend 0). Der Fahrkern startete in der Startphase selbst neu**, Neustartgrund Watchdog (Heartbeat `0xB3`), 7,3 s nach dem Reset. In `s5a_1` und `s5c_1` meldete er sich 4,4 s nach dem Reset beim Agenten an, hier nie. Der Task-Watchdog wartet 5 s, Kern 0 hing also ab etwa 2,4 s, das ist der erste Suchruf nach dem Agenten in `setup()`. Kern 1 sendete bis zum Neustart weiter auf CAN. Einziger Neustart des Fahrkerns mit dieser Kennung in allen gespeicherten Messdaten. Knoten seitdem nicht zurueckgesetzt, Absturzbericht nicht ausgelesen. Ausgeschlossen: Endlosschleife im Empfang des XRCE-Clients (`uxr_read_framed_msg`, Originalquelltext auf dem Mac, 2,3 Millionen Bytefolgen, keine endlos). Ursache offen | nein, kein Stoppfall gemessen |
| Absturzspeicher beider Knoten zu `s5c_2` | 25.12.2026, 13:18 | Nur gelesen (`validation/PR1/coredump_lesen.py`), danach beide Knoten normal gestartet: Fahrkern `0x33`, Sensor `0x17`, Motor-PWM durchgehend 0. ELF-Kennungen `be539fa8…` und `0df0c0b0…` = geflashte Firmware `6b39d14`. **Neu: Auch der Sensor-Knoten startete per Watchdog neu** (`0x97`), etwa 5 s nach dem Ende der Agenten und nach dem Ende der Aufzeichnung. **Fahrkern:** haengt im ersten Suchruf nach dem Agenten (`rmw_uros_ping_agent` in `setup()`, Zeitgrenze 1 s), Restzeit im Abzug 1 ms, kein Byte empfangen. **Ursache:** `Stream::timedRead` wartet nach `millis()`, der XRCE-Client rechnet die Wartezeit mit `clock_gettime` ab. Liegt der Millisekundenwechsel der zweiten Uhr in der kurzen Luecke zwischen zwei Leseversuchen, zaehlt jeder Versuch 0 ms, und die Restzeit laeuft nie ab, bis ein Byte eintrifft. Mit dem Originalquelltext und simulierter Zeit nachgestellt (`validation/PR1/uhr_sim/`): haengt nur bei bestimmten Uhrenphasen, bei angenommenen 0,5 bis 2 us je Uhrenaufruf in 0,05 bis 0,2 % der Faelle. Wie oft es auf dem ESP32-S3 vorkommt, ist nicht gemessen. **Sensor-Knoten:** haengt in `rclc_support_init` (`setup()`). Der Client sucht die Sitzung bis zu 10 x 1 s ohne Pause; endet der Agent in dieser Phase, greift der Watchdog nach 5 s. Beide Stellen gibt es auch in `main`. Fuer die Korrektur beachten: Scheitert der Verbindungsaufbau, blinken beide Knoten in einer Endlosschleife und melden sich nicht mehr beim Agenten; bisher verdeckt das der Watchdog-Neustart | - |
| Korrektur der Watchdog-Neustarts, lokal im PR-Zweig (`d8dfd09`) | 25.12.2026 | Eigene Lesefunktion `amr::usb::read`: wartet mit der Uhr des XRCE-Clients und gibt Kern 0 nach 10 ms ohne Daten je Tick frei. Nach jedem gescheiterten Schritt des Verbindungsaufbaus 4 s schnelles Blinken, dann Neustart (bisher Endlosschleife). Simulation mit Originalquelltext und ohne Agent (`validation/PR1/uhr_sim/`): Verbindungsaufbau alt 300 von 300 Faellen mit Watchdog, neu 0; Suchruf alt 30 von 24000, neu 0; laengste Zeit ohne Pause jetzt 10 ms. 101/101 Hosttests, 18 von 18 eingebauten Fehlern erkannt. Images drive `38fb94a8…`, sensor `f0242d86…`. **Nicht geflasht, auf der Hardware nicht geprueft.** Nach dem Flashen Schritt 1 bis 3 wiederholen; zusaetzlich den Agenten waehrend des Verbindungsaufbaus beenden: Neustart ohne Watchdog-Kennung, danach meldet sich der Knoten beim naechsten Agenten wieder an | - |
| 1 Flashen `d8dfd09` | 25.12.2026, 13:51 | Bisherige Images (`6b39d14`) `verify OK`; drive `38fb94a8…` (366 944 B), sensor `f0242d86…` (404 944 B), `Hash of data verified`; Motor-PWM dabei 0 | ja |
| 2 Start `d8dfd09` | 25.12.2026, 13:51 | Sensor `0x18`, dann `0x17`; Fahrkern `0x3B` dann `0x33`; Neustartgrund normal, je 1 Neustart (ausgeloest); `i2c_err` und `servo_err` 0; Servo 49,9/s; Motor-PWM 0; 11,70 bis 11,73 V | ja |
| 3 Dauerlauf `d8dfd09` (`s3e`), Pi auf dem PR-Zweig (`6b39d14`, auf dem Pi laeuft derselbe Code) | 25.12.2026, 13:53 bis 14:04 | 600 s mit Stack und 60 s Nachlauf ohne Alarm und ohne Neustart. `/imu` 48,9 Hz (`s3d`: 48,2), `/odom` 19,7 Hz, `/cliff` 20,0 Hz, `/range/front` 10,0 Hz, `/battery_shutdown` 1,99 und 1,97 Hz `false`. CAN 0x130 / 0x120 / 0x220 49,9 / 20,0 / 10,0 Hz. Sensor durchgehend `0x17`, Fahrkern `0x33` (einmal `0x13` 0,3 s nach Beginn des Stackendes, Nullbefehl beim Beenden, ebenso in `s3c` und `s3d`). `i2c_err` und `servo_err` 0, Servo 50,0/s, Motor-PWM 0, 11,53 bis 11,73 V. Stackende 1,4 s, kein SIGKILL, Exitcode 0. **Einmal 0,27 bis 0,33 s Luecke in allen vier Topics zugleich** (13:54:37; `s3d` hoechstens 0,21 s), unter der Grenze von 0,5 s, `cliff_safety_node` sperrte nicht. CAN beider Knoten lief dabei ohne Luecke, die Nachrichten kamen verspaetet nach. Die Ursache liegt damit auf dem Pi, wahrscheinlich der 5 s zuvor gestartete Messbefehl `ros2 topic hz`, nicht bewiesen. Raederwache in `lauf_dauer.py` vorher wie in `lauf_servo.py` um 0x201 und 0x2F0 Bit 2 ergaenzt (`test_wache_dauer.py` 9/9, alte Fassung `lauf_dauer_s3d.py`). Noch nicht geprueft: Agent endet waehrend des Verbindungsaufbaus | ja |
| Agent endet waehrend des Verbindungsaufbaus `d8dfd09` (`a1`), aufgebockt, Container ohne Stack, ohne LiDAR, ohne Fahrbefehle | 25.12.2026, 14:16 bis 14:18 | **10 von 10 Schnitten bestanden (5 Stellen, beide Knoten), keine Watchdog-Kennung, danach jedes Mal wieder angemeldet und `/odom` bzw. `/imu` empfangen.** Ein Durchleitprogramm zwischen USB-Port und echtem Agenten beendet diesen nach einer festgelegten Antwort. Vor der Antwort auf den Suchruf: kein Neustart, der Knoten sucht weiter (6 s ohne Agent). **Nach der Antwort auf den Suchruf (Lage des Sensor-Knotens nach `s5c_2`):** der Knoten sucht 10 s nach der Sitzung, blinkt 4 s und startet neu, zurueck auf CAN nach 15,1 s (Fahrkern) und 21,5 s (Sensor); mit `6b39d14` griff hier nach 5 s der Watchdog. Nach dem Anlegen der Sitzung, mitten im Anlegen der Topics und vor der letzten Bestaetigung: Neustart, zurueck nach 6,0 s und 12,4 s. Anmeldung 1,1 bis 3,1 s nach dem Start des neuen Agenten, erstes Topic spaetestens nach 6,4 s. Neustarts je Knoten 9 (5 ausgeloest, 4 eigene), Grund immer normal. Nach dem Ende der Agenten im Betrieb 8 s ohne Neustart. Motor-PWM 0, `i2c_err` und `servo_err` 0, 11,61 bis 11,74 V, Exitcode 0. Skripte auf dem Pi: `lauf_agent.py`, `agent_container.py`; `test_agent.py` mit nachgebildeten Knoten 7/7, darunter 5 Fehlerfaelle. **Nicht belegt:** der seltene Haenger des Fahrkerns im Suchruf (im Modell 0,05 bis 0,2 % der Suchrufe), dafuer waren es zu wenige Suchrufe | ja |
| 5c Sensor-Knoten faellt aus, 2 von 3 (`s5c_3`), Aufbau wie 5a, Firmware `d8dfd09` | 25.12.2026, 14:20 | **Motor-PWM 0 nach 278 ms** ab der letzten 0x120-Meldung (Grenze 330 ms), letzter Wert ungleich 0 nach 178 ms. Danach 154 von 154 PWM-Werten 0, obwohl die Fahrbefehle noch 2,2 s weiterliefen. Fahrkern danach `0x33`, erst spaeter `0x3B`, der Stopp kam also wieder aus der 200-ms-Ueberwachung. Raeder im Mittel 2,72 / 2,81 rad/s, hoechstens 2,98 rad/s, laut Encoder 0,58 s nach dem Ausfall unter 0,01 rad/s, Position danach unveraendert. Sensor-Knoten nach 7,4 s zurueck (`0x18`, dann `0x17`), 5 s Ruhepruefung ohne Anlaufen. Neustarts im Lauf: Sensor 1 (ausgeloest), Fahrkern 0, Grund normal. 0x220 lueckenlos (100 ms), Vorpruefung im ersten Versuch. 11,61 bis 11,70 V am INA260, 5 V am Pi mindestens 4,89 V. Stackende 1,1 s, Exitcode 0 | ja |
| 5c, vierter Versuch (`s5c_4`) | 25.12.2026, 14:23 | **Vor der Fahrt vom Messskript abgebrochen, Raeder standen (Motor-PWM durchgehend 0). Fehlalarm des Skripts, kein Firmwarefehler.** Es meldete den selbst ausgeloesten Neustart des Sensor-Knotens als unerwartet. Der Knoten verhielt sich wie in den anderen Laeufen: ein Neustart, Grund normal, nach 7,4 s zurueck. Ursache: Die Startmarke lag vor dem Containerstart, der Reset folgte erst 3,3 s danach; ein Heartbeat von vor dem Reset galt ab 3,0 s als Rueckkehr des Knotens. In den anderen vier Laeufen kam der letzte alte Heartbeat nach 2,2 bis 2,6 s, hier nach 3,1 s (rechnerisch trifft das etwa jeden dritten Lauf). Korrigiert in `lauf_stopp.py`: Marke nach dem Reset (alte Fassung `lauf_stopp_s5c_4.py`). Nachgestellt in `test_stopp.py` (`langsam`): alte Fassung bricht ab, neue besteht; Ablauftests 10/10, Auswertung 121/121 | nein, kein Stoppfall gemessen |
| 5c Sensor-Knoten faellt aus, 3 von 3 (`s5c_5`), Aufbau wie 5a, Firmware `d8dfd09`, `lauf_stopp.py` korrigiert | 25.12.2026, 14:30 | **Motor-PWM 0 nach 278 ms** ab der letzten 0x120-Meldung (Grenze 330 ms), letzter Wert ungleich 0 nach 178 ms, danach 154 von 154 PWM-Werten 0 trotz 2,2 s weiterer Fahrbefehle. Fahrkern danach `0x33`, erst spaeter `0x3B`. Raeder im Mittel 2,75 / 2,86 rad/s, hoechstens 3,06 rad/s, laut Encoder 0,58 s nach dem Ausfall unter 0,01 rad/s, Position danach unveraendert. Sensor-Knoten nach 7,4 s zurueck (`0x18`, dann `0x17`), 5 s Ruhepruefung ohne Anlaufen. Neustarts im Lauf: Sensor 1 (ausgeloest), Fahrkern 0, Grund normal. 0x220 lueckenlos (100 ms), Vorpruefung im ersten Versuch. 11,62 bis 11,71 V am INA260, 5 V am Pi mindestens 4,91 V. Stackende 1,0 s, Exitcode 0. **5c damit abgeschlossen: 3 gueltige Laeufe, 275 / 278 / 278 ms** (`s5c_1` noch mit `6b39d14`; `d8dfd09` aendert den Stoppweg nicht) | ja |
| 5b Kante, erster Versuch (`s5b_1`), Aufbau wie 5a, Firmware `d8dfd09` | 25.12.2026, 14:34 | **Ungueltig: Der Karton wurde im Zeitfenster nicht weggezogen** (Jan). 0x120 blieb durchgehend 0, das entspricht dem liegenden Karton. Der Fahrbefehl endete nach 7,95 s von selbst, Raeder im Mittel 2,85 / 2,88 rad/s, danach Ruhepruefung ohne Bewegung. Neustarts nur die ausgeloesten, Exitcode 0. In keiner Aufzeichnung unter `pr1/` ist bisher eine Kante enthalten, deshalb vor der Wiederholung den Sensor bei stehenden Raedern pruefen (`kante.py`, liest nur mit) | - |
| 5b Kante erkannt, 1 von 3 (`s5b_2`), Aufbau wie 5a, Firmware `d8dfd09`; Sensor vorher bei stehenden Raedern geprueft (Jan, `kante.py`) | 25.12.2026, 14:37 | **Motor-PWM 0 nach 48 ms** ab der ersten 0x120-Kante (Grenze 130 ms), letzter Wert ungleich 0 noch 52 ms vor der Kante, danach 132 von 132 PWM-Werten 0, obwohl die Fahrbefehle 2 s weiterliefen. Erste Stoppmeldung 30 ms nach der letzten Freimeldung, keine verloren. Fahrkern danach `0x33`, kein `0x3B` (Batteriestatus gueltig). Raeder im Mittel 2,75 / 2,79 rad/s, hoechstens 2,98 rad/s, laut Encoder 0,35 s nach der Kante unter 0,01 rad/s, Position danach unveraendert. Karton 5,9 s nach der Kante zurueck, 5 s Ruhepruefung ohne Anlaufen. Neustarts im Lauf 0. 0x220 lueckenlos (100 ms), Vorpruefung im ersten Versuch. 11,61 bis 11,70 V am INA260, 5 V am Pi mindestens 4,92 V. Stackende 1,0 s, Exitcode 0 | ja |
| 5b Kante erkannt, 2 von 3 (`s5b_3`), Aufbau wie `s5b_2` | 25.12.2026, 14:39 | **Motor-PWM 0 nach 48 ms** ab der ersten 0x120-Kante (Grenze 130 ms), letzter Wert ungleich 0 noch 52 ms vor der Kante, danach 120 von 120 PWM-Werten 0, obwohl die Fahrbefehle 2 s weiterliefen. Erste Stoppmeldung 30 ms nach der letzten Freimeldung, keine verloren. Fahrkern danach `0x33`. Raeder im Mittel 2,74 / 2,74 rad/s, hoechstens 2,89 rad/s, laut Encoder 0,35 s nach der Kante unter 0,01 rad/s, Position danach unveraendert. Karton 5,2 s nach der Kante zurueck, 5 s Ruhepruefung ohne Anlaufen. Neustarts im Lauf 0. 0x220 lueckenlos (100 ms), Vorpruefung im ersten Versuch. 11,61 bis 11,72 V am INA260, 5 V am Pi mindestens 4,92 V. Stackende 0,5 s, Exitcode 0. Gleicher Wert wie `s5b_2`: Die Kante wird im 10-ms-Raster erkannt, und beide Knoten starten in festem Abstand, es gibt also nur etwa zehn moegliche Werte | ja |
| 5b Kante erkannt, 3 von 3 (`s5b_4`), Aufbau wie `s5b_2` | 25.12.2026, 14:41 | **Motor-PWM 0 nach 38 ms** ab der ersten 0x120-Kante (Grenze 130 ms), letzter Wert ungleich 0 noch 62 ms vor der Kante, danach 126 von 126 PWM-Werten 0, obwohl die Fahrbefehle 2 s weiterliefen. Erste Stoppmeldung 40 ms nach der letzten Freimeldung, keine verloren. Fahrkern danach `0x33`. Raeder im Mittel 2,76 / 2,75 rad/s, hoechstens 2,91 rad/s, laut Encoder 0,44 s nach der Kante unter 0,01 rad/s, Position danach unveraendert. Karton schon 3,0 s nach der Kante zurueck (vor der Ansage, aber 1 s nach dem letzten Fahrbefehl), kein Anlaufen. Neustarts im Lauf 0. 0x220 lueckenlos (100 ms), Vorpruefung im ersten Versuch. 11,61 bis 11,71 V am INA260, 5 V am Pi mindestens 4,94 V. Stackende 1,0 s, Exitcode 0. **5b damit abgeschlossen: 3 gueltige Laeufe, 48 / 48 / 38 ms** | ja |
| 5d Teil 1, Spannungsgrenzen bei stehenden Raedern (`s5d_grenzen`, `s5d_grenzen2`), Labornetzteil, ohne Stack, Firmware `d8dfd09` | 25.12.2026, 14:43 bis 14:51 | **Obergrenze:** 45,5 s ueber 12,60 V, hoechstens 12,75 V, keine Sperre. **Sperre:** zwischen 9,51 und 9,49 V (Soll 9,5 V), Heartbeat `0x1F`, Fahrkern `0x3B`. **Hysterese:** frei bleibt frei bis 9,51 V, gesperrt bleibt gesperrt bis 9,76 V. **Freigabe:** bei 9,82 V (Soll ueber 9,8 V), Fahrkern wieder `0x33`. Motor-PWM durchgehend 0, i2c_err und servo_err 0. Erster Durchgang vom Messskript abgebrochen, weil der Messwert beim Drehen durch den Zielbereich lief (Skript zu streng, kein Firmwarefehler). Im zweiten Durchgang Netzteil im letzten Schritt (Rueckkehr auf 12 V) versehentlich ausgeschaltet: Die Aufzeichnung endet nach 92 s, die zweite Freigabe (9,81 bis 9,84 V) ist nur in der Anzeige belegt. Nach dem Wiedereinschalten 11,72 V, beide Knoten frei, Dateisystem und Messdaten in Ordnung | ja |
| 5d Teil 2, Sperre waehrend der Fahrt (`s5d_1`), Aufbau wie 5a, Labornetzteil | 25.12.2026, 15:14 | **Ungueltig, kein Ergebnis fuer die Stoppzeit:** Die Sperre kam erst 3,0 s nach dem Ende der PWM, die Fahrt war nach 8 s von selbst beendet. Ursache ist der Ablauf (Lesen der Ansage, Umgreifen und langsames Drehen dauern laenger als die Fahrt), kein Firmwarefehler. Im Stand bestaetigt: Sperre zwischen 9,55 und 9,49 V, Sensor `0x1F`, Fahrkern `0x3B`, nach der Freigabe kein Anlaufen. Raeder 2,83 / 2,90 rad/s, Neustarts 0, kleinste Spannung 9,31 V, 5 V am Pi mindestens 4,92 V. Ablauf geaendert: Die Raeder laufen beim Absenken unter 9,75 V von selbst an | nein (Wiederholung) |
| 5d Sperre waehrend der Fahrt, 1 von 3 (`s5d_2`), Aufbau wie 5a, Raeder laufen beim Absenken von selbst an | 25.12.2026, 15:22 | **Stopp praktisch zeitgleich mit der Sperre:** Die erste PWM 0 steht 2 ms vor der 0x141-Meldung im Log (Grenze 130 ms), danach 259 von 259 PWM-Werten 0, obwohl die Fahrbefehle 2 s weiterliefen. Spannung davor 9,56 V, danach 9,49 V, Sensor `0x1F`, Fahrkern `0x3B`. Raeder vorher 1,8 s in Fahrt, 2 ms vor der Meldung noch 2,55 / 2,76 rad/s, laut Encoder 0,4 s danach unter 0,01 rad/s. Nach der Freigabe (16,9 s spaeter) kein Anlaufen. Neustarts 0, kleinste Spannung 9,29 V, 5 V am Pi mindestens 4,91 V, Exitcode des Containers 0. **Auswertung nachtraeglich ergaenzt:** Das Messskript meldete zuerst `ungueltig`, weil es den Stopp nur nach der CAN-Meldung suchte. Der Sensor-Knoten meldet die Sperre aber auch ueber micro-ROS (`/battery_shutdown`), und 0x141 geht erst im naechsten 10-ms-Takt hinaus. Zugelassen sind jetzt hoechstens 15 ms Vorlauf, nur bei 5d und nur mit Batteriesperre im Fahrkern-Heartbeat; 7 von 7 Pruefungen richtig, alle uebrigen Laeufe unveraendert. **Nicht getrennt gemessen:** der Stopp allein ueber CAN bei drehenden Raedern. Ohne Stack (Teil 1) setzt 0x141 die Sperre im Fahrkern auch allein | ja, nach ergaenzter Auswertung |
| 5d Sperre waehrend der Fahrt, 2 von 3 (`s5d_3`), Aufbau und Ablauf wie `s5d_2` | 25.12.2026, 15:27 | **Motor-PWM 0 nach 98 ms** ab der 0x141-Meldung (Grenze 130 ms). Der Wert ist eine obere Schranke, 0x220 kommt nur alle 100 ms: Der letzte Wert ungleich 0 steht 2 ms vor der Meldung, der naechste ist 0. Die Raeder liefen 98 ms nach der Meldung nur noch mit 0,76 / 0,70 rad/s (vorher 2,55 / 2,77 rad/s), aehnlich wie in `s5d_2`. Danach 369 von 369 PWM-Werten 0, obwohl die Fahrbefehle 2 s weiterliefen. Spannung davor 9,53 V, danach 9,48 V, Sensor `0x1F`, Fahrkern `0x3B`. Raeder 1,6 s in Fahrt, laut Encoder 0,4 s nach der Sperre unter 0,01 rad/s. Nach der Freigabe (29,6 s spaeter) kein Anlaufen. Neustarts 0, kleinste Spannung 9,29 V, 5 V am Pi mindestens 4,92 V, Stackende 0,5 s, Exitcode 0. Auswertung nach der bisherigen Regel, ohne Vorlauf | ja |
| 5d Sperre waehrend der Fahrt, 3 von 3 (`s5d_4`), Aufbau und Ablauf wie `s5d_2` | 25.12.2026, 15:30 | **Motor-PWM 0 nach 58 ms** ab der 0x141-Meldung (Grenze 130 ms, obere Schranke wegen des 100-ms-Rasters von 0x220), danach 261 von 261 PWM-Werten 0, obwohl die Fahrbefehle 2 s weiterliefen. Spannung davor 9,51 V, danach 9,49 V, Sensor `0x1F`, Fahrkern `0x3B`. Raeder 1,5 s in Fahrt, 42 ms vor der Meldung 2,48 / 2,67 rad/s, laut Encoder 0,46 s danach unter 0,01 rad/s. Nach der Freigabe (18,2 s spaeter) kein Anlaufen. Neustarts 0, kleinste Spannung 9,31 V, 5 V am Pi mindestens 4,92 V, Stackende 1,0 s, Exitcode 0. **5d damit abgeschlossen: Grenzen im Stand und 3 gueltige Laeufe, -2 / 98 / 58 ms. Schritt 5 abgeschlossen** | ja |
| 6 docker stop waehrend der Fahrt (`PR1-A`), aufgebockt, Netzteil 12,0 V / 5 A, Pi auf dem PR-Zweig, Firmware `d8dfd09`, mit Benutzeroberflaeche und Sicherheitsknoten, ohne SLAM und Nav2 | 25.12.2026, 15:34 | **Motor-PWM 0 nach 80 ms** ab `docker stop` (Grenze 150 ms, obere Schranke wegen des 100-ms-Rasters von 0x220; am 24.12. mit der alten Firmware 59 / 72 / 77 ms), danach bis zum Ende der Aufzeichnung (3 s) kein Wert ungleich 0, obwohl die Fahrbefehle noch bis 638 ms weiterliefen. Der Sicherheitsknoten meldet den finalen Stopp-Befehl. Raeder im Mittel 2,90 / 2,89 rad/s, hoechstens 3,31 rad/s, laut Encoder nach 279 ms unter 0,2 rad/s. Container nach 1,0 s beendet, Exitcode 0. Keine Kante, 0x141 nur in den ersten 0,1 s nach dem Reset des Sensor-Knotens gesetzt (Start mit Sperre, Heartbeat `0x18`), kein Neustart ausser den ausgeloesten. 17 s nach dem Ende Sensor `0x17`, Fahrkern `0x33`, PWM 0. 11,62 bis 11,70 V am INA260. Ein Lauf, ohne SLAM und Nav2; mit beiden zuletzt am 24.12. mit der alten Firmware gemessen (145 / 151 / 156 ms) | ja |
| 4 Servos `d8dfd09` (`s4h`), Aufbau wie `s4g`, Netzteil 5 A, Motor-Limit 0 %. Wiederholt, weil `d8dfd09` die Lesefunktion am USB-Port aendert | 25.12.2026, 15:45 | **9 von 9 Stellungen erreicht, Pi lief durch.** Fahrzeit fuer 30 / 60 / 30 Grad: `y: 4.0` 0,27 / 0,60 / 0,33 s, `y: 1.0` 1,07 / 2,33 / 1,07 s, `y: 10.0` 0,13 / 0,20 / 0,13 s (Bildabstand 0,07 s). Groesste Luecke `/imu` 0,12 s, `/odom` 0,16 s; `/imu` 48,7 Hz, `/odom` 19,8 Hz. `i2c_err` und `servo_err` 0, Servo 49,9/s, Motor-PWM durchgehend 0, je 1 Neustart (ausgeloest), Stackende 1,0 s, Exitcode 0. 5 V am Pi 4,92 bis 5,02 V, keine Unterspannungsmeldung, 11,61 bis 11,70 V am INA260. Ruckeln nicht bewertet. **Vorher ein Abbruch durch das Messskript (15:43), bevor etwas gestartet wurde:** Der letzte Sensor-Heartbeat war nicht `0x17`. Danach 40 s lang 40 von 40 Heartbeats `0x17`, `i2c_err` 0, kein Neustart. Wahrscheinlich ein einzelnes `0x16`: Bit 0 fehlt, wenn der letzte IMU-Wert beim Senden mindestens 20 ms alt ist; einmal schon in `s1_flash_6b39d14`. Nicht bewiesen, der Abbruch hat kein CAN gespeichert | ja, Ruckeln nicht bewertet |
