# Pruefung zu VZ-21: Absturz des Navigators waehrend der Fahrt

Stuerzt der `bt_navigator` waehrend der Fahrt ab, faehrt der Regler (`controller_server`) das zuletzt gesetzte Ziel zu Ende. Die Sperre aus VZ-20 greift nicht, weil der letzte gemeldete Stand des Ziels "aktiv" bleibt.

**Ergebnis:** Im Container behoben. Der `cliff_safety_node` wertet die laufende Rueckmeldung zum Ziel als Lebenszeichen aus. Bleibt sie laenger als 0,5 s aus, sperrt er Fahrbefehle aus Nav2 und sendet einen Nullbefehl. Nach dem Absturz kam dieser hoechstens 531 ms spaeter an. Der Nachweis am Roboter steht aus.

## 1 Aufbau

| Feld | Inhalt |
| --- | --- |
| Datum | 26.12.2026 |
| Umgebung | Container auf dem Mac, ohne Roboter: alle Nav2-Knoten 1.3.14 mit `nav2_navigation.launch.py` und `nav2_params.yaml` des Projekts, echter `cliff_safety_node` |
| Ersatz | Fahrkern, Sensorik, Karte und Lokalisierung durch ein Programm, das `/cmd_vel` folgt; leere Umgebung |
| Eingriff | Navigator bei Geradeausfahrt mit 0,15 m/s beendet (SIGKILL) oder angehalten (SIGSTOP) und fortgesetzt |
| Vergleich | Sicherheitsknoten aus `4281e9d` (ohne Sperre) und mit der Sperre aus VZ-21 |
| Rohdaten | `ergebnis.json` |

## 2 Rueckmeldung im Normalbetrieb

Der Navigator sendet die Rueckmeldung zu `navigate_to_pose` mit 100 Hz (`bt_loop_duration` 10 ms). Gemessen je 42 s mit aktivem Ziel; Ziele wurden dabei ersetzt, abgebrochen und neu gesetzt.

| Rechenleistung | Median | Groesste Luecke |
| --- | --- | --- |
| 3 Kerne | 10,0 ms | 15,8 ms |
| 1 Kern | 10,0 ms | 16,9 ms |
| 2 Kerne, dazu 6 Lastprozesse | 10,5 ms | 90,2 ms |

Die Frist von 0,5 s liegt damit mehr als das Fuenffache ueber der groessten Luecke. Sie ist dieselbe wie bei veralteten Sensorwerten.

## 3 Ausfall des Navigators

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

## 4 Grenzen

- Nicht am Roboter geprueft. Die Abstaende der Rueckmeldung auf dem Pi 5 sind nicht gemessen. Der Navigator sendet keine Rueckmeldung, solange ihm die Lage des Roboters in der Karte fehlt; bei stockender Lokalisierung kann die Sperre daher auch ohne Absturz greifen.
- Nur bei Geradeausfahrt geprueft, nicht beim Drehen auf der Stelle.
- Die Sperre kostet Rechenzeit: Der Sicherheitsknoten brauchte bei normaler Fahrt 7,6 % eines Kerns, vorher 3,6 % (Mac, je ein Lauf). Der Wert auf dem Pi 5 ist nicht gemessen.
- Geprueft ist `navigate_to_pose`. Fuer `navigate_through_poses` gilt dieselbe Auswertung, belegt nur durch Host-Tests.
- Ohne Sicherheitslogik (`use_cliff_safety:=False`) wirkt die Sperre nicht.
