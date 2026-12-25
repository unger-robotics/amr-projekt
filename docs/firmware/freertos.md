---
title: FreeRTOS-Architektur
description: Dual-Core Task-Verteilung auf den ESP32-S3-Knoten mit FreeRTOS.
---

# FreeRTOS-Architektur

## Welche Aufgaben laufen alle 10 ms?

Beide XIAO ESP32-S3 verwenden `vTaskDelayUntil` mit einer Sollperiode von 10 ms.
Core 0 fuehrt die Arduino-Schleife fuer micro-ROS und die LED-Anzeige aus.
`platformio.ini` entfernt die abweichende Board-Vorgabe und setzt `ARDUINO_RUNNING_CORE=0`.
Der Grundtakt gilt fuer die folgenden Tasks auf Core 1.

| Knoten | Task | Prioritaet | Aufgaben je 10 ms | Langsamere Aufgaben |
|---|---|---|---|---|
| Antrieb | `controlTask` | 3 | CAN empfangen, Freigabe pruefen, bei Stopp PWM null setzen und Regler zuruecksetzen | alle 20 ms Encoder, Regler, Rampe, Odometrie |
| Sensorik | `sensorTask` | 3 | Kante lesen, Alter der Messung pruefen, CAN senden und empfangen | Ultraschall 10 Hz, Heartbeat 1 Hz |
| Sensorik | `busTask` | 2 | MPU6050 abfragen und Richtung berechnen | INA260 alle 50 ms, Servos alle 20 ms |

Encoderflanken und Echozeiten werden per Interrupt erfasst. Die Motor-PWM laeuft
in Hardware mit 20 kHz. Die Regler behalten ihr 20-ms-Fenster und rechnen
mit der gemessenen Zeitdifferenz. Beim Gyro entspricht das Filtergewicht pro
10 ms der Quadratwurzel des bisherigen Wertes 0,98 pro 20 ms.

Beide Knoten starten die Tasks vor der Suche nach dem micro-ROS-Agenten.
Kritische Abschnitte schuetzen nur kurze Kopien im RAM. Ein belegter CAN-Sendepuffer
blockiert die Regelung nicht. Ausstehende Stoppmeldungen haben Vorrang vor der
naechsten Freigabe. Core 0 ueberwacht den Fortschritt von Core 1 ueber einen Zaehler.
Die Ueberwachung zaehlt Schleifendurchlaeufe und hat keine feste Zeitbasis.

## Wie reagiert die Firmware auf I²C-Fehler?

Nach `setup()` greift ausschliesslich `busTask` auf `Wire` zu. Der Bus laeuft mit
400 kHz. Das konfigurierte Zeitlimit von 3 ms gilt pro Transfer. Mehrere
Transfers oder Fehler koennen einen 10-ms-Zyklus ueberschreiten. Die Kantenabfrage
laeuft deshalb getrennt. Ueberfaellige Buszyklen werden uebersprungen.

| Geraet | Pruefung | Reaktion |
|---|---|---|
| MPU6050 · `0x68` | Identitaet, Konfiguration, Kalibrierung, vollstaendige Daten | Fehlerhafte Messung verwerfen, IMU-Ausgabe nur mit frischen Daten |
| INA260 · `0x40` | Hersteller, Baustein, Konfiguration, neue Wandlung und alle drei Messregister | Bei Fehler sofort sperren, Initialisierung im Sekundentakt erneut versuchen |
| PCA9685 · `0x41` | Beide Stellwerte zusammen schreiben und acht Bytes zuruecklesen | Bei Fehler Ausgaenge sperren, Abschaltung erneut versuchen und Treiber neu initialisieren |

Vor der Gyrokalibrierung fordert die Firmware beim PCA9685 `ALL_LED_OFF_H` an
und prueft das Abschaltbit an Kanal 0 und 1. Den Roboter fuer die 500 Gyroproben
etwa fuenf Sekunden ruhig halten. Eine Stellbewegung erfolgt fruehestens nach
Batteriefreigabe. Die Servo-Rampe arbeitet standardmaessig mit 2° je 20 ms.

## Was passiert bei CAN-Ausfall, USB-Verklemmung oder fehlendem Agenten?

Der Code dazu liegt in `amr/mcu_firmware/common/` (`node_health.hpp`, `ros_topics.hpp`, `usb_transport.hpp`, `xrce_heartbeat.hpp`)
und gilt, wo nicht anders genannt, auf beiden Knoten.

| Fall | Reaktion |
|---|---|
| CAN-Controller im Zustand bus-off | Wiederanlauf im 10-ms-Takt anfordern, bei anhaltender Stoerung hoechstens alle 100 ms. Der Antrieb bleibt ab 200 ms ohne `0x120` gesperrt und verlangt danach einen neuen Fahrbefehl. Der Sensor-Knoten sendet Kante und Batteriesperre sofort neu, einen eventuell verlorenen Stopp mindestens einmal |
| micro-ROS-Agent antwortet nicht | Jede Sendung wartet hoechstens 150 ms (Vorgabe der Bibliothek: 1 s). Der Sensor-Knoten legt nach jeder blockierten Sendung 2 ms Pause ein, damit der Task-Watchdog von Core 0 nicht ausloest |
| Nachricht oder Bestaetigung geht verloren | Nach 100 ms fragt der Knoten beim Agenten nach und sendet die fehlende Nachricht erneut, auch wenn laufend andere Nachrichten eintreffen |
| Befehle treffen ein, waehrend der Knoten auf eine Bestaetigung wartet | Je Topic bleibt nur der neueste Wert gespeichert. Drei Abos brauchen so hoechstens drei der vier Empfangspuffer, kein Topic verdraengt ein anderes |
| USB-Sendeweg verklemmt: Sendepuffer belegt, FIFO frei, Sende-Interrupt aus | Der Sendeweg fuer micro-ROS schaltet den Interrupt nach jeder Sendung wieder ein. Nimmt der Treiber trotz freier FIFO nicht alles an, folgen ein leeres USB-Paket, 2 ms Pause und bis zu zwei Wiederholungen. Holt der Host nichts ab (Agent beendet), wird nicht wiederholt |
| Agent fehlt beim Suchruf oder endet beim Verbindungsaufbau | Der Empfang wartet mit derselben Uhr, mit der die Bibliothek abrechnet, und endet deshalb immer an der Zeitgrenze. Nach 10 ms ohne Daten legt er je Tick eine Pause ein, der Task-Watchdog loest nicht aus. Scheitert ein Schritt des Verbindungsaufbaus, blinkt die interne LED 4 s schnell, dann startet der Knoten neu und sucht den Agenten wieder |
| Neustart eines Knotens | Bits 6 und 7 der Heartbeat-Flags nennen den Grund: 0 normal, 1 Absturz, 2 Watchdog, 3 Unterspannung des Chips. Der Wert bleibt bis zum naechsten Neustart stehen |

**Ursache der USB-Verklemmung.** Der Treiber `HWCDC` im Arduino-Core 2.0.17 schaltet
den Sende-Interrupt nach einem gescheiterten Schreibversuch nicht wieder ein. Ohne
Interrupt wird im Puffer kein Platz frei, und jeder weitere Versuch scheitert. Am
24.12.2026 fiel dadurch `/odom` nach 485 s aus, waehrend Regelung und CAN weiterliefen.
`amr::usb::jams_cleared` zaehlt geloeste Verklemmungen; der Zaehler steht nur im RAM und
ist per JTAG lesbar.

**Ursache der Watchdog-Neustarts beim Start.** Am 25.12.2026 starteten beide Knoten
waehrend des Verbindungsaufbaus neu, belegt durch die Absturzberichte. Die Lesefunktion
der Bibliothek wartet nach `millis()`, abgerechnet wird mit `clock_gettime`. Liegen die
Millisekundenwechsel beider Uhren unguenstig, zaehlt jeder Leseversuch 0 ms, und der Suchruf
endet nie. Dieser Fall ist selten und mit dem Quelltext der Bibliothek auf dem Mac
nachgestellt. Endet der Agent waehrend des Verbindungsaufbaus, wartet die Bibliothek
ausserdem bis zu 10 x 1 s ohne Pause; der Task-Watchdog loest nach 5 s aus.

**Ursache der 1-s-Pausen.** Der Micro-XRCE-DDS-Client 2.4.2 verschiebt seine Rueckfrage
mit jeder empfangenen Nachricht um weitere 100 ms. Trifft `/odom` alle 50 ms ein, fragt
der Sensor-Knoten nie nach. Am 25.12.2026 fehlten `/imu`, `/cliff` und `/range/front`
dadurch mehrfach fuer 1,03 s, und ein Servobefehl ging verloren. Beides ist mit dem
Quelltext der Bibliothek auf dem Mac nachgestellt. Warum die einzelne Nachricht verloren
ging, ist offen. Die Linker-Option `--wrap` in `platformio.ini` leitet die Zeitberechnung
nach `xrce_heartbeat.hpp` um. Fehlt sie, bricht der Build ab.

**Beide Massnahmen gehoeren zusammen.** Der Sendespeicher fasst vier Bloecke, `/odom`
belegt zwei. Mit 150 ms Zeitgrenze, aber ohne Rueckfrage, waere er am fahrenden Antrieb
nach 0,3 s Ausfall voll, und der Knoten bliebe auf ROS stumm.

**Stoerquelle.** GPIO43 ist CAN-TX und zugleich `U0TXD`. Nach einem Reset gibt das
Boot-ROM dort seine Startmeldung aus und kann damit den Bus stoeren. Der
Wiederanlauf behebt die Folge, nicht die Ursache.

## Wann duerfen Motoren und Servos laufen?

1. Beim Start sind die Ausgaenge gesperrt. Die Messung gilt nur bei einer neuen
   INA260-Wandlung mit mehr als 0 V und hoechstens 13,0 V als gueltig. Der Abstand
   zur Ladeschlussspannung von 12,60 V verhindert, dass die Messabweichung des
   INA260 (bis etwa 20 mV) einen vollen Akku sperrt. Die Grenze ist kein
   Ueberladeschutz.
2. Unter 9,5 V, bei einem ungueltigen Messsatz oder ab 150 ms Messalter greift
   die Sperre. `/battery` und CAN `0x140` erhalten nur frische Werte.
3. Der Sensor-Knoten fordert die Abschaltung der Servo-PWM an. Er uebermittelt
   die Sperre bei Aenderung sowie periodisch ueber CAN `0x141` (1 Hz) und
   `/battery_shutdown` (2 Hz). Die Kante folgt ueber CAN `0x120` bei Aenderung
   und mit 20 Hz. Die normale IMU-Ausgabe hat 50 Hz als Ziel.
4. Zum Start und nach einer Sperre muessen drei neue Messungen hintereinander
   ueber 9,8 V liegen. Die Servos folgen dann wieder dem hinterlegten Sollwert.
   Zwischen 9,5 und 9,8 V bleibt die bisherige Freigabe erhalten.
5. Der Antrieb benoetigt mindestens einen Batteriestatus juenger als 1 500 ms.
   Ein expliziter Stopp auf CAN oder ROS bleibt bis zur Freigabe auf demselben
   Weg erhalten. Ein alter Fahrbefehl aus der Sperrzeit bleibt gesperrt.
   Ohne neuen `/cmd_vel` fuer mehr als 500 ms stoppt der Antrieb.
   Ab dem ersten CAN-Kantenstatus sperrt auch dessen Ausfall ab 200 ms.

**Kompatibilitaet.** Beide Knoten gehoeren zusammen. Eine alte Sensor-Firmware
mit rein ereignisbasierter Freigabe kann den neuen Antrieb gesperrt lassen.

**Grenze der Software.** Die PWM-Abschaltung trennt keine Versorgung und ersetzt
kein Batteriemanagementsystem. Bei dauerhaft blockiertem I²C-Bus kann der
PCA9685 den letzten Wert halten. Ein Ruecklesen bestaetigt Registerwerte,
keine mechanische Bewegung. Am Fahrzeug bleiben Signalpegel, tatsaechliche
Zykluszeiten und die Zeit vom Spannungseinbruch bis zum Stillstand zu messen.

## Pruefung ohne Pi 5 und ohne Flashen

Im Projektstamm mit den Entwicklungsabhaengigkeiten, einem C++17-Compiler und
PlatformIO die folgenden Pruefungen ausfuehren.

```bash
python3 -m pytest -q tests/
pio run -d amr/mcu_firmware/drive_node -e drive_node -e led_test
pio run -d amr/mcu_firmware/sensor_node -e sensor_node -e servo_test
```

Die C++-Tests verwenden die produktiven Treiber und Schutzfunktionen mit
einer virtuellen Uhr und einem Registermodell. Im stoerungsfreien Modell
fallen pro Sekunde 100 IMU-Lesevorgaenge zu je 153 SCL-Takten, 20 Batteriesaetze
zu je 180 Takten und 50 Servo-Schreibvorgaenge mit Ruecklesen zu je 189 Takten an.
Die rechnerische Busbelegung betraegt 28 350 / 400 000 = 7,09 %.
Bei gleichzeitig faelligen Zugriffen ergeben sich 522 Takte oder 1,305 ms.
Start- und Stoppzeiten, Treiberlaufzeit, Wartezeiten und Wiederholungen
kommen hinzu. Das Modell liefert keine garantierte Reaktionszeit von 10 ms.
