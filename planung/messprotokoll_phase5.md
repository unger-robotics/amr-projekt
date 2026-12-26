# Messprotokoll Phase 5: Bedien- und Leitstandsebene

Datum: 15.03.2026
Pruefer: ---
Testareal: Innenraum, ebener Hartboden
Akkuspannung: > 10 V
Firmware: Drive-Node v4.0.0, Sensor-Node v3.0.0
Software: ROS2 Humble (Docker), Dashboard (React/Vite)
Audio: MAX98357A I2S + 3W Lautsprecher
ESP32: inaktiv (Dashboard-only Test)

---

## Phase 5: Bedien- und Leitstandsebene (F05)

### Testfall 5.1: cmd_vel-Latenz

| Parameter | Wert |
|---|---|
| Skript | `dashboard_latency_test.py --samples 100` |
| WebSocket-URL | ws://localhost:9090 |
| Datenpfad | WebSocket -> dashboard_bridge -> cliff_safety -> /cmd_vel |
| Samples | 100 |
| min Latenz | 1,0 ms |
| avg Latenz | 5,9 ms |
| p95 Latenz | 2,7 ms |
| max Latenz | 435,0 ms |
| Akzeptanz p95 | < 100 ms: PASS |
| Akzeptanz avg | < 50 ms: PASS |
| **Ergebnis** | **PASS** |

### Testfall 5.2: Telemetrie-Vollstaendigkeit

| Parameter | Wert |
|---|---|
| Messdauer | 30 s |
| telemetry Hz | 9,9 (Soll >= 4 Hz) |
| system Hz | 1,0 (Soll >= 0,25 Hz) |
| nav_status Hz | 1,0 (Soll >= 0,25 Hz) |
| sensor_status Hz | 2,0 (Soll >= 0,5 Hz) |
| audio_status Hz | 2,0 (Soll >= 0,5 Hz) |
| Pflicht-Typen empfangen | 5/5 |
| Optionale Typen empfangen | scan: nein, map: nein, vision_detections: nein, vision_semantics: nein |
| **Ergebnis** | **PASS** |

### Testfall 5.3: Deadman-Timer

| Parameter | Wert |
|---|---|
| Fahrdauer vor Abbruch | 3 s |
| Deadman-Timeout (Soll) | 300 ms |
| Gemessene Stopp-Latenz | 251,6 ms |
| Akzeptanz | < 500 ms: PASS |
| **Ergebnis** | **PASS** |

### Testfall 5.4: Audio-Feedback

| Sound-Key | Auf /audio/play empfangen | Akustisch gehoert |
|---|---|---|
| startup | ja | --- |
| nav_start | ja | --- |
| nav_reached | ja | --- |
| cliff_alarm | ja | --- |

| Parameter | Wert |
|---|---|
| Keys empfangen | 4/4 |
| Akzeptanz | 4/4: PASS |
| **Ergebnis** | **PASS** |

### Testfall 5.5: Notaus

| Parameter | Wert |
|---|---|
| Fahrdauer vor Notaus | 2 s |
| Notaus-Pattern | 5x cmd_vel(0, 0) |
| Gemessene Stopp-Latenz | 2,1 ms |
| Akzeptanz | < 100 ms: PASS |
| **Ergebnis** | **PASS** |

### Bewertung Phase 5

F05 (Bedien- und Leitstandsebene):
- Test 5.1 (cmd_vel-Latenz): PASS
- Test 5.2 (Telemetrie-Vollstaendigkeit): PASS
- Test 5.3 (Deadman-Timer): PASS
- Test 5.4 (Audio-Feedback): PASS
- Test 5.5 (Notaus): PASS

---

## Gesamtuebersicht

| Phase | Anforderung | Status | Testfaelle |
|---|---|---|---|
| 1 | F01 Fahrkern | erfuellt | 3/3 PASS |
| 2 | F02 Sensor- und Sicherheitsbasis | erfuellt | 11/11 PASS |
| 3 | F03 Lokalisierung und Kartierung | erfuellt | 2/2 PASS |
| 4 | F04 Navigation | erfuellt | 4.1 PASS, 4.2 PASS |
| 5 | F05 Bedien- und Leitstandsebene | erfuellt | 5/5 PASS |

JSON-Ergebnisdateien:
- `dashboard_results.json`

---

## Wiederholung am 26.12.2026 (IT-09)

Anlass: Der Deadman prueft seit 25.12.2026 alle 50 ms statt alle 300 ms, Test 5.3
misst ab dem letzten Lebenszeichen (VZ-15). Die Werte vom 15.03.2026 oben bleiben
unveraendert; der dortige Deadman-Wert zaehlt ab einem spaeteren Zeitpunkt und ist
nicht vergleichbar.

| Parameter | Wert |
|---|---|
| Zeit | 26.12.2026, 10:54 bis 10:56 |
| Aufbau | aufgebockt, Raeder frei, helle Flaeche unter dem Kantensensor, Ultraschall 4,01 m |
| Software | Commit `20befe2`, ROS 2 Jazzy; Stack mit SLAM, Nav2, Benutzeroberflaeche, Audio und Sicherheitsknoten |
| Firmware | Drive-Knoten 4.2.0, Sensor-Knoten 3.2.0 |
| Spannung im Lauf | 11,51 bis 11,66 V am INA260 |
| Client | Messprogramm auf dem Pi 5, `wss://localhost:9090`; kein Browser verbunden |
| Ergebnisdatei | `validation/IT-09/20261226_1054/ergebnis.json` (Zeitstempel in UTC) |

| Testfall | Ergebnis | Akzeptanz | Urteil |
|---|---|---|---|
| 5.1 cmd_vel-Latenz, 100 Werte | Minimum 1,1 ms, Mittel 7,0 ms, p95 4,4 ms, Maximum 251,6 ms | p95 < 100 ms, Mittel < 50 ms | PASS |
| 5.2 Telemetrie | 5 von 5 Pflicht-Typen, `telemetry` 9,9 Hz | 5 von 5 | PASS |
| 5.3 Deadman, 10 Laeufe | hoechstens 348,2 ms, Median 331,8 ms | < 500 ms in jedem Lauf | PASS |
| 5.4 Audio-Feedback | 4 von 4 Kennungen auf `/audio/play`, Ton nicht protokolliert | 4 von 4 | PASS |
| 5.5 Notaus | 1,5 ms | < 100 ms | PASS |

Einzelwerte zu 5.3 in ms: 335,4 / 343,3 / 304,6 / 317,9 / 330,9 / 341,3 / 307,6 /
321,8 / 332,7 / 348,2. Sie liegen im rechnerischen Bereich von 300 bis 350 ms.

**Gegenprobe am CAN-Bus (passiv mitgeschrieben):** Die Motor-PWM war in jedem der
zehn Deadman-Laeufe ungleich 0 und ging danach auf 0. Hoechste Raddrehzahl
1,82 rad/s (Soll bei 0,05 m/s: 1,52 rad/s). Keine Kantenmeldung, kein Neustart
eines Knotens. Nach dem Lauf und nach dem Beenden des Stacks blieb die PWM 0.

**Einschraenkungen:**

- Die Uebertragung ueber WLAN ist nicht enthalten. Bis zur Grenze von 500 ms
  bleiben rund 150 ms.
- Der Wert 251,6 ms in 5.1 ist ein einzelner Ausreisser kurz nach Fahrbeginn. Zur
  selben Zeit stand die Motor-PWM fuer einen Messpunkt auf 0. Wahrscheinlich
  stockte die Verbindung und der Deadman griff ein; belegt ist das nicht, weil
  die `dashboard_bridge` Deadman-Stopps nicht protokolliert.

**Bewertung:** FA-13 ist nachgewiesen (L1 v1.8).
