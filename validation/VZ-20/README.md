# Pruefung zu VZ-20: Fahren ohne aktives Navigationsziel

Bestaetigt der Regler (`controller_server`) einen Fahrauftrag nicht rechtzeitig, erklaert der `bt_navigator` das Ziel fuer gescheitert, bricht den Auftrag aber nicht ab. Der Regler faehrt dann ohne aktives Ziel weiter. Aufgefallen ist das am 26.12.2026 am aufgebockten Roboter (`validation/VZ-19/README.md`, Abschnitt 5).

**Ergebnis:** Im Container nachgestellt und behoben. Der `cliff_safety_node` laesst Fahrbefehle aus Nav2 nur noch durch, solange ein Navigationsziel aktiv ist. `default_server_timeout` steht jetzt auf 1000 ms (vorher 20 ms). Der Nachweis am Roboter steht aus.

## 1 Aufbau

| Feld | Inhalt |
| --- | --- |
| Datum | 26.12.2026 |
| Umgebung | Container auf dem Mac, ohne Roboter: alle Nav2-Knoten 1.3.14 mit `nav2_navigation.launch.py` und `nav2_params.yaml` des Projekts, echter `cliff_safety_node` |
| Ersatz | Fahrkern, Sensorik, Karte und Lokalisierung durch ein Programm, das `/cmd_vel` folgt; leere Umgebung |
| Eingriff | Regler waehrend der Fahrt angehalten (SIGSTOP), danach fortgesetzt |
| Auswertung | Befehle und Bewegung ab 0,3 s nach dem Ende des Ziels |
| Rohdaten | `ergebnis.json` |

## 2 Ergebnis

| Wartezeit | Sperre | Eingriff | Ausgang des Ziels | Fahrbefehle ohne Ziel: Regler / `/cmd_vel` | Weg ohne Ziel |
| --- | --- | --- | --- | --- | --- |
| 20 ms | nein | 60 ms, alle 0,73 s | nach 5 Pausen gescheitert | 168 / 168 | 1,30 m, faehrt bei Messende noch |
| 20 ms | nein | einmal 1,5 s | gescheitert | 0 / 0 | 0 m |
| 1000 ms | nein | 60 ms, alle 0,73 s | nach 25 Pausen erreicht | 0 / 0 | 0 m |
| 1000 ms | nein | einmal 3,0 s | gescheitert | 213 / 212 | 1,26 m |
| 20 ms | **ja** | 60 ms, alle 0,73 s | nach 12 Pausen gescheitert | 172 / **0** | 0 m |
| 1000 ms | **ja** | 60 ms, alle 0,73 s | nach 25 Pausen erreicht | 0 / 0 | 0 m |
| 1000 ms | **ja** | einmal 3,0 s | gescheitert | 200 / **0** | 0 m |
| 1000 ms | **ja** | einmal 3,0 s, dann neues Ziel | neues Ziel erreicht | 51 / **0** | 0 m |
| 1000 ms | **ja** | keiner | erreicht | 0 / 0 | 0 m |

Je Zeile ein Lauf.

- Eine Pause von 60 ms genuegt, wenn sie mit der Neuplanung zusammenfaellt (1 Hz). Laut Quelltext verwirft der `bt_navigator` dabei den neuen Auftrag und gibt auch den laufenden auf, ohne ihn abzubrechen (`bt_action_node.hpp`).
- Die laengere Wartezeit verhindert unnoetige Abbrueche, schliesst den Fall aber nicht aus. Dafuer ist die Sperre noetig.
- Bei gesperrter Fahrt gibt der Regler nach 10 s von selbst auf (`Failed to make progress`).

## 3 Grenzen

- Nicht am Roboter geprueft.
- Ohne Sicherheitslogik (`use_cliff_safety:=False`) wirkt die Sperre nicht.
- Stuerzt der `bt_navigator` selbst ab, bleibt sein letzter Stand "aktiv". Der Regler faehrt das zuletzt gesetzte Ziel dann zu Ende (zwei Laeufe, je 1,3 m), obwohl der `lifecycle_manager` den Ausfall nach 4 s meldet. Offen als VZ-21.
