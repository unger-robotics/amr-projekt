# Messung zu VZ-19: Haltezeit des velocity_smoother

Faellt der Nav2-Regler waehrend der Fahrt aus, wiederholt der `velocity_smoother` den letzten Fahrbefehl bis zum Ablauf von `velocity_timeout`. Gesucht ist der kleinste Wert, bei dem der Roboter im normalen Betrieb nicht unnoetig bremst. Hintergrund: VZ-19 in `docs/plan/verzahnung-leitbuch-winner.md`.

**Ergebnis:** `velocity_timeout` ist in `nav2_params.yaml` auf 0,4 s gesetzt (vorher 1,0 s aus der Voreinstellung von Nav2). Festgelegt am 26.12.2026. Am selben Tag unter voller Last und mit ausgefallenem Regler am aufgebockten Roboter bestaetigt (Abschnitte 4 und 5).

## 1 Luecken zwischen den Fahrbefehlen am Roboter, ohne Zusatzlast

| Feld | Inhalt |
| --- | --- |
| Datum | 26.12.2026, 12:31 bis 12:32 (Zeiten in `ergebnis.json` in UTC) |
| Aufbau | aufgebockt, Raeder frei; Pi auf `6366ca5`, Nav2 1.3.14, `velocity_timeout` 1,0 s |
| Stack | `full_stack.launch.py` mit Voreinstellungen: SLAM, Nav2, Sicherheitslogik; ohne Kamera, Objekterkennung, Benutzeroberflaeche und CAN-Bridge |
| Messprogramm | `ros2 run my_bot nav_cmd_gap_test --dauer 60`, dazu drei Nav2-Ziele 1,2 bis 1,5 m vor dem Roboter |
| Rohdaten | `20261226_1231/ergebnis.json` |

| Groesse | Wert |
| --- | --- |
| Fahrbefehle, davon ungleich null | 1123, 1119 |
| Fahrzeit | 57,1 s (mindestens 30 s) |
| Median, 99-Prozent-Quantil | 50,0 ms, 100,0 ms |
| Groesste Luecke | 101,7 ms |
| Luecken ueber 0,2 s | 0 |
| Hoechste Last des Pi 5 (1-Minuten-Mittel) | 1,94 bei vier Kernen |

- Die laengsten Luecken stammen vom `behavior_server`, der beim Drehen auf der Stelle planmaessig mit 10 Hz sendet. Der Regler (20 Hz) meldete keinen verpassten Takt.
- Zwei von drei Zielen wurden erreicht. Zum dritten fand der Planer keinen Weg; das loeste die Drehung aus.
- Keine Kantenmeldung, keine Batteriesperre, Motor-PWM nach dem Ende der Messung 0 (CAN 0x220).

## 2 Wirkung der Haltezeit

Gemessen am 26.12.2026 auf dem Mac im Container mit dem echten `velocity_smoother` 1.3.14 und der `nav2_params.yaml` des Projekts, ohne Roboter. Eingespielt wurden Fahrbefehle von 0,15 m/s mit 20 Hz.

| `velocity_timeout` | Laeufe | Nullbefehl nach dem letzten Fahrbefehl, hoechstens | Luecke 250 ms | Luecke 350 ms | Luecke 450 ms |
| --- | --- | --- | --- | --- | --- |
| 1,0 s (vorher) | 10 | 1101 ms | bremst nicht | bremst nicht | bremst nicht |
| 0,5 s | 5 | 575 ms | bremst nicht | nicht geprueft | bremst nicht |
| **0,4 s** | 10 | 499 ms | bremst nicht | bremst nicht | bremst |
| 0,3 s | 5 | 402 ms | bremst nicht | nicht geprueft | bremst |

Die Werte gelten fuer Geradeausfahrt. Beim Drehen auf der Stelle kam der Nullbefehl mit 0,4 s im Container erst nach bis zu 598 ms, weil die Bremsrampe des `velocity_smoother` dort laenger ist.

## 3 Begruendung fuer 0,4 s

- 0,4 s sind rund das Vierfache der groessten gemessenen Luecke.
- Der Regler wartet selbst bis zu 0,3 s auf eine aktuelle Costmap (`costmap_update_timeout`, Voreinstellung in Nav2 1.3.14), bevor er abbricht und einen Nullbefehl sendet. Mit einem Takt von 50 ms entsteht so eine Luecke bis 350 ms, die noch zum normalen Betrieb gehoert. Mit 0,3 s wuerde der Roboter dabei schon bremsen.
- Faellt der Regler aus, legt der Roboter bei 0,15 m/s rechnerisch noch hoechstens rund 8 cm zurueck statt rund 17 cm.

## 4 Luecken unter voller Last

| Feld | Inhalt |
| --- | --- |
| Datum | 26.12.2026, 14:01 bis 14:02 (Zeiten in `ergebnis.json` in UTC) |
| Aufbau | aufgebockt, Raeder frei; Pi auf `2dbd3b1`, Nav2 1.3.14, `velocity_timeout` 0,4 s |
| Stack | zusaetzlich zu Abschnitt 1 Kamera (15 Bilder/s), Objekterkennung (5 Hz) und Benutzeroberflaeche. Ein Programm auf einem zweiten Rechner ersetzte den Browser (WebSocket mit Herzschlag und Kamerabild). KI-Schalter aus, keine CAN-Bridge |
| Messprogramm | wie in Abschnitt 1 |
| Rohdaten | `20261226_1401/ergebnis.json` |

| Groesse | Wert |
| --- | --- |
| Fahrbefehle, davon ungleich null | 1201, 1199 |
| Fahrzeit | 60,3 s |
| Median, 99-Prozent-Quantil | 50,1 ms, 59,2 ms |
| Groesste Luecke | 67,7 ms |
| Luecken ueber 0,2 s | 0 |
| Hoechste Last des Pi 5 (1-Minuten-Mittel), Prozessor | 5,05 bei vier Kernen, hoechstens 74 % |

Die Grenze von 0,35 s fuer eine Neufestlegung ist weit unterschritten.

## 5 Ausfall des Reglers am Roboter

Gleicher Aufbau und gleiche Last wie in Abschnitt 4. Waehrend der Fahrt wurde der `controller_server` angehalten (SIGSTOP, 1,5 s) oder beendet (SIGKILL). Gemessen wurde ab seinem letzten Fahrbefehl. Grenze fuer den Nullbefehl bei Geradeausfahrt: 550 ms (Haltezeit, ein Takt und Bremsrampe).

| Uhrzeit | Eingriff | Nullbefehl | Motor-PWM 0 (CAN 0x220) | Weg bis zum Stillstand |
| --- | --- | --- | --- | --- |
| 14:07 | angehalten, 1 | 454 ms | 487 ms | 5,8 cm |
| 14:07 | angehalten, 2 | 479 ms | 512 ms | 6,8 cm |
| 14:07 | angehalten, 3 | 491 ms | 524 ms | 6,7 cm |
| 14:08 | angehalten, 4 | 470 ms | 503 ms | 6,9 cm |
| 14:08 | angehalten, 5 | 460 ms | 492 ms | 6,6 cm |
| 14:24 | beendet | 474 ms | 527 ms | 6,3 cm |

- Alle sechs Versuche sind bestanden. Die PWM-Meldung kommt nur alle 100 ms, der wahre Wert liegt also bis zu 100 ms frueher. Der Weg stammt aus der Odometrie bei freien Raedern und ist kein Bremsweg am Boden.
- Nach dem Beenden des Reglers blieb der Roboter 6 s lang stehen. Nach 4 s schaltete der `lifecycle_manager` die uebrigen Nav2-Knoten ab. Von selbst startet Nav2 danach nicht neu.
- Rohdaten: `20261226_1407/ausfall.json` und `20261226_1424/ausfall.json`. Der erste Lauf endete nach fuenf Versuchen mit Code 5, weil durch das Anhalten zehn Navigationsziele gescheitert waren; das Beenden wurde deshalb im zweiten Lauf nachgeholt.

**Befund: Anfahren ohne gueltiges Ziel.** Am Ende des ersten Laufs meldete der `bt_navigator` das letzte Ziel als gescheitert. Rund 1,5 s spaeter nahm der Regler noch einen Fahrauftrag an und fuhr mit 0,15 m/s, bis der Stackstopp ihn nach weiteren 1,5 s anhielt. Sehr wahrscheinliche Ursache: Bestaetigt der Regler einen Auftrag nicht innerhalb von `default_server_timeout` (20 ms), verwirft ihn der `bt_navigator`, ohne ihn abzubrechen (Quelltext Nav2 1.3.14, `bt_action_node.hpp`). Die Haltezeit schuetzt davor nicht, weil der Regler wieder sendet. Im Lauf aus Abschnitt 4 kam die Zeitueberschreitung nicht vor. Weiter unter VZ-20 in der Verzahnung.

## 6 Grenzen

- Alle Messungen aufgebockt, je ein Lauf ohne und mit voller Last. Der LiDAR sah dabei keine Bewegung.
- Der Reglerausfall ist am Roboter nur bei Geradeausfahrt gemessen, beim Drehen auf der Stelle nur im Container.
- Das Beenden des Reglers ist einmal gemessen.
