# Pruefung zu VZ-21: Absturz des Navigators waehrend der Fahrt

Stuerzt der `bt_navigator` waehrend der Fahrt ab, faehrt der Regler (`controller_server`) das zuletzt gesetzte Ziel zu Ende. Die Sperre aus VZ-20 greift nicht, weil der letzte gemeldete Stand des Ziels "aktiv" bleibt.

**Ergebnis:** Behoben, im Container und am aufgebockten Roboter bestaetigt. Der `cliff_safety_node` wertet die laufende Rueckmeldung zum Ziel als Lebenszeichen aus. Bleibt sie laenger als 0,5 s aus, sperrt er Fahrbefehle aus Nav2 und sendet einen Nullbefehl. Am Roboter kam dieser hoechstens 545 ms nach dem Ausfall des Navigators, in vier von vier Versuchen (Abschnitt 4).

## 1 Aufbau im Container

| Feld | Inhalt |
| --- | --- |
| Datum | 26.12.2026 |
| Umgebung | Container auf dem Mac, ohne Roboter: alle Nav2-Knoten 1.3.14 mit `nav2_navigation.launch.py` und `nav2_params.yaml` des Projekts, echter `cliff_safety_node` |
| Ersatz | Fahrkern, Sensorik, Karte und Lokalisierung durch ein Programm, das `/cmd_vel` folgt; leere Umgebung |
| Eingriff | Navigator bei Geradeausfahrt mit 0,15 m/s beendet (SIGKILL) oder angehalten (SIGSTOP) und fortgesetzt |
| Vergleich | Sicherheitsknoten aus `4281e9d` (ohne Sperre) und mit der Sperre aus VZ-21 |
| Rohdaten | `ergebnis.json` |

## 2 Rueckmeldung im Normalbetrieb (Container)

Der Navigator sendet die Rueckmeldung zu `navigate_to_pose` mit 100 Hz (`bt_loop_duration` 10 ms). Gemessen je 42 s mit aktivem Ziel; Ziele wurden dabei ersetzt, abgebrochen und neu gesetzt.

| Rechenleistung | Median | Groesste Luecke |
| --- | --- | --- |
| 3 Kerne | 10,0 ms | 15,8 ms |
| 1 Kern | 10,0 ms | 16,9 ms |
| 2 Kerne, dazu 6 Lastprozesse | 10,5 ms | 90,2 ms |

Die Frist von 0,5 s liegt damit mehr als das Fuenffache ueber der groessten Luecke. Sie ist dieselbe wie bei veralteten Sensorwerten.

## 3 Ausfall des Navigators (Container)

| Sperre | Eingriff | Nullbefehl nach | Fahrbefehle danach: Regler / `/cmd_vel` | Weg danach |
| --- | --- | --- | --- | --- |
| nein | beendet | 14,7 s | 294 / 294 | 1,87 m |
| **ja** | beendet | 531 ms | 201 / 10 | 0,075 m |
| **ja** | beendet | 521 ms | 202 / 10 | 0,067 m |
| **ja** | beendet, dazu 4 Lastprozesse | 504 ms | 206 / 7 | 0,075 m |
| **ja** | 1,5 s angehalten | 548 ms | Fahrt 24 ms nach dem Fortsetzen wieder frei | nicht ausgewertet |
| **ja** | 0,3 s angehalten | keiner | Fahrt laeuft weiter | nicht ausgewertet |

Je Zeile ein Lauf. Nach dem Beenden wurde 16 s lang beobachtet.

- Die Fahrbefehle auf `/cmd_vel` in den Laeufen mit Sperre fallen alle in die Frist von 0,5 s.
- Der Regler sendet nach dem Absturz weiter, bis er rund 10 s nach dem Stillstand aufgibt.
- Befehle auf `/dashboard_cmd_vel` kamen nach dem Absturz weiter an (10 von 10).
- Kehrt die Rueckmeldung zurueck, gilt der naechste Fahrbefehl aus Nav2 wieder. Eine eigene Freigabe ist nicht noetig.
- Normale Fahrt mit Zielwechsel und Abbruch: 366 von 367 Fahrbefehlen kamen durch, ohne die neue Sperre 362 von 363. Der fehlende Befehl kam jeweils nach dem Abbruch des Ziels (VZ-20).

## 4 Nachweis am Roboter

| Feld | Inhalt |
| --- | --- |
| Datum | 26.12.2026, 15:34 bis 15:35 |
| Aufbau | aufgebockt, Raeder frei; Pi auf `276c0f3`, Nav2 1.3.14 |
| Stack | `full_stack.launch.py` mit SLAM, Nav2, Sicherheitslogik, Kamera, Objekterkennung und Benutzeroberflaeche (kein Browser verbunden); keine CAN-Bridge |
| Eingriff | Navigator waehrend der Fahrt dreimal 2,0 s lang angehalten (SIGSTOP), danach einmal beendet (SIGKILL) |
| Bestanden, wenn | Nullbefehl auf `/cmd_vel` nach hoechstens 600 ms, danach kein Fahrbefehl und hoechstens 0,15 m Weg. Ein Versuch zaehlt nur, wenn nach 600 ms noch mindestens 10 Fahrbefehle auf `/nav_cmd_vel` kamen |
| Rohdaten | `20261226_1534/navigator.json` |

| Versuch | Nullbefehl nach | Fahrbefehle danach: `/nav_cmd_vel` / `/cmd_vel` | Motor-PWM dauerhaft 0 nach (CAN 0x220, 10 Hz) | Weg |
| --- | --- | --- | --- | --- |
| angehalten 1 | 499 ms | 28 / **0** | 589 ms | 0,062 m |
| angehalten 2 | 513 ms | 28 / **0** | 553 ms | 0,032 m |
| angehalten 3 | 545 ms | 13 / **0** | 635 ms | 0,034 m |
| beendet, 14 s beobachtet | 505 ms | 173 / **0** | 594 ms | 0,056 m |

- **Rueckmeldung unter voller Last:** 3421 Meldungen in 34 s mit aktivem Ziel, Median 10,0 ms, groesste Luecke 17,8 ms. Die Sperre griff in dieser Zeit nie ohne Anlass.
- Nach dem Fortsetzen fuhr der Roboter nach 12 bis 37 ms weiter. Im dritten Versuch hatte der Regler waehrend der Pause aufgegeben (`Failed to make progress`); der Navigator erteilte nach dem Fortsetzen einen neuen Auftrag.
- Nach dem Beenden startete der Navigator nicht neu. Der `lifecycle_manager` meldete den Ausfall nach 4 s, der Regler gab nach rund 9 s auf.
- **Rechenzeit:** Der Sicherheitsknoten brauchte 17,6 % eines Kerns auf dem Pi 5. Ein Vergleichswert ohne die Sperre fehlt.
- Der Weg stammt aus der Odometrie bei freien Raedern.
- **Gegenprobe im Container:** Mit dem Sicherheitsknoten ohne die Sperre (`4281e9d`) meldet dasselbe Messprogramm "nicht bestanden" und loest den Not-Stopp aus.

## 5 Grenzen

- Am Roboter ein Lauf mit vier Versuchen, aufgebockt. Ein Bremsweg am Boden ist nicht gemessen.
- Stockende Lokalisierung loeste die Sperre nicht aus: Fehlte die Transformation von `map` nach `odom` waehrend der Fahrt 1,5 s lang, brach Nav2 das Ziel selbst ab; die Rueckmeldung kam bis dahin ohne Luecke ueber 13 ms (ein Lauf im Container).
- Beim Drehen auf der Stelle nicht geprueft.
- Die Sperre kostet Rechenzeit: Der Sicherheitsknoten brauchte bei normaler Fahrt 7,6 % eines Kerns, vorher 3,6 % (Mac, je ein Lauf).
- Geprueft ist `navigate_to_pose`. Fuer `navigate_through_poses` gilt dieselbe Auswertung, belegt nur durch Host-Tests.
- Ohne Sicherheitslogik (`use_cliff_safety:=False`) wirkt die Sperre nicht.
