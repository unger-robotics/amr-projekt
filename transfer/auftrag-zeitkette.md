# Auftrag Zeitkette – Widerspruch zwischen Timeout und Stillstandszeit in L1 beheben

| Feld | Inhalt |
| --- | --- |
| Dokumenttyp | Kleiner Claude-Code-Auftrag: drei Zeitanforderungen in L1 widerspruchsfrei fassen, D-05 im Phasenplan als entschieden fuehren, Rechenregel als Host-Test absichern |
| Version | 1.1 (Entwurf; 1.0 nach dem Lesebericht von Claude Code ueberarbeitet, siehe Abschnitt 9) |
| Datum | 2026-12-25 |
| Ablageort | transfer/auftrag-zeitkette.md |
| Ausfuehrung | Claude Code im Mac-Terminal, im Wurzelverzeichnis des Repositorys. Dokumentation und ein Host-Test, keine Firmware |
| Bezug | `docs/anforderungsliste-L1.md` (v1.3), `docs/plan/phasenplan-v2.md` (v2.4), `docs/plan/verzahnung-leitbuch-winner.md` (v1.2, Befunde VZ-11 und VZ-12), `planung/DoD-checkliste-phasen.md`, `planung/testanleitung_pr1_100hz.md`, `planung/messprotokoll_phase1_phase2.md` |
| Eingangsbedingung | `main` = `9f7a8b4` oder ein Nachfolger; Arbeitsverzeichnis sauber bis auf diesen Auftrag und LaTeX-Hilfsdateien unter `planung/vortrag/` |
| Ausgangsbedingung | L1 v1.4, Phasenplan v2.5, Verzahnungsdokument v1.3; VZ-11 und VZ-12 erledigt; Pruefungen gruen; nichts gepusht ohne Freigabe |

## 0 Zweck

**Problem.** L1 setzt in Abschnitt 13.3 den Timeout im Modus `CAN_PRIMARY` auf 300 ms. NFA-18 verlangt den Stillstand hoechstens 300 ms nach dem Ausbleiben der Quelle. Der Fahrkern stellt den Ausfall aber erst fest, wenn der Timeout abgelaufen ist. Fuer Abschaltung und Auslauf bleibt keine Zeit. Dasselbe Muster steht bei SIA-17 (Timeout 500 ms, gefordert hoechstens 500 ms bis zum Stillstand) und bei SIA-12 (Timeout 200 ms, gefordert Erkennung hoechstens 200 ms). Bei allen dreien ist ausserdem nicht festgelegt, ab wann die Zeit zaehlt.

**Loesung.** Die Kette vom Senden des letzten Fahrbefehls bis zum Stillstand wird in vier Abschnitte geteilt. Jede Anforderung nennt, bis zu welchem Punkt sie reicht:

| Abschnitt | Ende | Zeit | Anforderung |
| --- | --- | --- | --- |
| Verarbeitung | Fahrkern uebernimmt den letzten Befehl | micro-ROS: hoechstens 150 ms; CAN: im Zuschlag der Abschaltung enthalten | SIA-17, SIA-12 |
| Erkennung | Fahrkern stellt den Ausfall fest | Timeout nach L1 Abschnitt 13.3, unveraendert | Abschnitt 13.3 |
| Abschaltung | Motor-PWM = 0 | hoechstens 50 ms nach Ablauf des Timeouts | SIA-17, SIA-12 |
| Auslauf | v = 0 und omega = 0 | hoechstens 200 ms aus 0,2 m/s | NFA-18 |

Die Zeit zaehlt ab dem Senden des letzten gueltigen Fahrbefehls oder Kantenframes durch die Quelle. Daraus folgen die Schwellwerte:

| Ueberwachte Quelle | Verarbeitung | Timeout | Abschaltzeit | Stillstandszeit |
| --- | --- | --- | --- | --- |
| Fahrbefehl in `SERIAL_REFERENCE` | 150 ms | 500 ms | <= 700 ms | <= 900 ms |
| Fahrbefehl in `CAN_SHADOW` | 150 ms | 500 ms | <= 700 ms | <= 900 ms |
| Fahrbefehl in `CAN_PRIMARY` | 0 ms | 300 ms | <= 350 ms | <= 550 ms |
| Kantensignal ueber CAN | 0 ms | 200 ms | <= 250 ms | keine eigene Anforderung |

Rechenregel: Abschaltzeit = Verarbeitung + Timeout + 50 ms. Stillstandszeit = Abschaltzeit + 200 ms.

**Was sich nicht aendert.** Kein Timeout, keine Firmware, kein Status. D-05 bleibt bei 300 ms. Ein kuerzerer Timeout wuerde den Widerspruch nicht beheben, solange der Schwellwert gleich dem Timeout ist, und er loest haeufiger unnoetig aus: `FAILSAFE` wird nur durch einen expliziten Moduswechsel verlassen (L1 Abschnitt 13.2).

**Aenderungsgrund nach L1 Abschnitt 11.1.** Widerlegte Annahmen, nicht die Messung vom 25.12.2026: Eine Zeit bis zum Stillstand kann nicht so kurz sein wie die Zeit bis zur Erkennung, und der Fahrkern uebernimmt einen Befehl ueber micro-ROS nicht in jedem Fall sofort. Die Status bleiben deshalb, wie sie sind. Ein Schwellwert wird nicht im selben Schritt gelockert und als erfuellt gemeldet.

## 1 Grundlage der Zahlen

Nr. 1 bis 7 hat der Lesebericht bestaetigt. Nr. 4 ist danach berichtigt, Nr. 8 und 9 stammen aus dem Lesebericht.

| Nr. | Aussage | Beleg |
| --- | --- | --- |
| 1 | Der Fahrkern prueft Timeouts einmal je Grundtakt von 10 ms | `amr/mcu_firmware/drive_node/include/config_drive.h` (`base_hz = 100`), `drive_safety.hpp` (`inhibit`) |
| 2 | Nach einer Sperre setzt er die Motor-PWM im selben Takt auf null, ohne Rampe | `amr/mcu_firmware/drive_node/src/main.cpp` (`blocked`, `hard_stop`, `hal.setMotors(0, 0)`) |
| 3 | Timeouts im Bestand: Fahrbefehl 500 ms, Kantensignal 200 ms | `config_drive.h` (`failsafe_timeout_ms`, `cliff_timeout_ms`) |
| 4 | Bremsweg 1,0 cm aus 0,2 m/s, gemessen mit ROS 2 Humble und Firmware 4.0.0, ab der Kantenmeldung und aus der Odometrie. Bei 0,2 m/s liefert sie nur etwa jeden Zentimeter einen Punkt; der Bremsweg liegt damit bei hoechstens rund 2 cm | `planung/messprotokoll_phase1_phase2.md`, Testfall 2.1; `cliff_latency_test.py`; L1 SIA-01 |
| 5 | Motor-PWM 0 hoechstens 521 ms nach dem letzten Fahrbefehl, ein Lauf, Messraster 100 ms | `planung/testanleitung_pr1_100hz.md`, Lauf `s5a_1` |
| 6 | Einmal 0,27 bis 0,33 s Luecke in vier Topics zugleich, Ursache vermutlich auf dem Pi, nicht bewiesen | `planung/testanleitung_pr1_100hz.md`, Lauf `s3e` |
| 7 | D-05 ist seit dem 2026-09-03 mit 300 ms entschieden | `docs/plan/arbeitsplan-k0-k2-s-a.md` (K1.4), L1 Abschnitt 13.3 |
| 8 | Der Fahrkern stempelt einen Fahrbefehl ueber micro-ROS erst im Callback. Wartet er gerade auf die Bestaetigung von `/odom`, liegt das bis zu 150 ms nach dem Eintreffen. `/odom` ist der einzige Publisher des Fahrkerns | `main.cpp` (`vel_cb`, Hauptschleife mit `rcl_publish` und `spin_some`), `amr/mcu_firmware/common/ros_topics.hpp` (`confirm_timeout_ms = 150`) |
| 9 | Die Raddrehzahlen in 0x210 sind gefiltert (`ema_alpha = 0,3`) und klingen nach PWM 0 rechnerisch rund 0,3 s nach. `/odom` und 0x201 verwenden die ungefilterten Werte | `main.cpp` (`sendEncoder(ml_filt, mr_filt)`, `shared.ov`, `sendOdomHeading`) |

Rechnung zu Nr. 4, bei gleichmaessiger Verzoegerung: t = 2 s / v = 2 x 0,02 m / 0,2 m/s = 0,2 s. Das ist eine obere Schranke aus einem alten Messwert, keine neue Messung.

## 2 Neue Texte

Die Bloecke sind woertlich zu uebernehmen.

### 2.1 L1: Anforderungszeilen

**Block L1-NFA-18** – ersetzt die Zeile NFA-18 in Abschnitt 5.1:

```text
| NFA-18 | PF1 | MUSS | Zeit vom Senden des letzten gueltigen Fahrbefehls der aktiven Quelle bis zum sicheren Stillstand; ein selbsttaetiger Quellenwechsel findet dabei nicht statt | Stillstandszeit bis v = 0 und omega = 0 aus Geradeausfahrt mit 0,2 m/s | <= Abschaltzeit nach Abschnitt 13.5 + 200 ms: SERIAL_REFERENCE und CAN_SHADOW <= 900 ms, CAN_PRIMARY <= 550 ms | Anhalteweg aus Reaktionsweg und Bremsweg | Abschnitt 13.5, Ausbaupaket K5, SIA-11 | IT-11 | Nicht umgesetzt (Ist: Firmware-Stopp nach 500 ms ohne Fahrbefehl; Stillstandszeit am Boden nicht gemessen) |
```

**Block L1-SIA-12** – ersetzt die Zeile SIA-12 in Abschnitt 7.1:

```text
| SIA-12 | PF1 | MUSS | Der Fahrkern erkennt das Ausbleiben des Kantensignals ueber CAN und sperrt die Vorwaertsfahrt; die Ueberwachung wird erst nach dem ersten empfangenen Kantenframe scharf geschaltet | Abschaltzeit vom Senden des letzten Kantenframes bis Motor-PWM = 0, Verhalten ohne CAN-Verkabelung | <= Timeout nach Abschnitt 13.3 + 50 ms: Kantensignal <= 250 ms; ohne CAN-Bus unveraendertes Verhalten | Signal-Timeout-Ueberwachung | Abschnitt 13.5, Ausbaupaket K5 | IT-11 | Umgesetzt, Nachweis offen (Firmware 4.2.0 sperrt nach 200 ms jede Fahrt; Motor-PWM 0 nach 275 / 278 / 278 ms, obere Schranke bei 100-ms-Raster, 25.12.2026; Verhalten ohne CAN-Bus nicht geprueft) |
```

**Block L1-SIA-17** – ersetzt die Zeile SIA-17 in Abschnitt 7.1:

```text
| SIA-17 | PF1 | MUSS | Die Raddrehzahlregelung haelt einen ausgebliebenen Fahrzeug-Sollwert nur bis zum Ablauf des Timeouts der aktiven Quelle und schaltet danach den Antrieb ab | Abschaltzeit vom Senden des letzten gueltigen Fahrbefehls bis Motor-PWM = 0 | <= Verarbeitung + Timeout + 50 ms nach Abschnitt 13.5: SERIAL_REFERENCE und CAN_SHADOW <= 700 ms, CAN_PRIMARY <= 350 ms | Sollwert-Timeout Antriebssteuergeraet | config_drive.h (failsafe_timeout_ms), ros_topics.hpp (confirm_timeout_ms), Abschnitt 13.5, Ausbaupaket K5 | T-01, IT-11 | Umgesetzt, Nachweis offen (SERIAL_REFERENCE: Motor-PWM 0 nach hoechstens 521 ms in einem Lauf mit 100-ms-Raster, 25.12.2026; offen sind der Nachweis mit Messaufloesung von hoechstens 10 ms und der Fall mit ausbleibender Bestaetigung; T-01 misst bis zum Stillstand, nicht bis Motor-PWM 0; CAN_SHADOW und CAN_PRIMARY folgen in K5) |
```

### 2.2 L1: Abschnitt 13

**Block L1-13-3** – neuer Absatz direkt unter der Tabelle in Abschnitt 13.3:

```text
Die Timeouts sind Erkennungszeiten. Abschaltung und Stillstand folgen in
Abschnitt 13.5.
```

**Block L1-13-5** – neuer Abschnitt nach 13.4, vor dem Anhang:

```text
### 13.5 Zeitkette vom letzten Fahrbefehl bis zum Stillstand

Solange ein Timeout laeuft, faehrt der Roboter mit dem letzten Sollwert
weiter. Erst danach schaltet der Fahrkern den Antrieb ab, und erst danach
laufen die Raeder aus. Eine Zeit bis zum Stillstand kann deshalb nie so kurz
sein wie der Timeout selbst. Alle Zeiten zaehlen ab dem Zeitpunkt, zu dem die
Quelle den letzten gueltigen Fahrbefehl oder Kantenframe sendet. Die Kette
hat vier Abschnitte:

| Abschnitt | Beginn | Ende | Zeit | Anforderung |
|---|---|---|---|---|
| Verarbeitung | Quelle sendet den letzten gueltigen Fahrbefehl oder Kantenframe | Fahrkern uebernimmt ihn und startet die Ueberwachung neu | micro-ROS: hoechstens 150 ms; CAN: im Zuschlag der Abschaltung enthalten | SIA-17, SIA-12 |
| Erkennung | Uebernahme im Fahrkern | Fahrkern stellt den Ausfall fest | Timeout nach Abschnitt 13.3 | Abschnitt 13.3 |
| Abschaltung | Ausfall festgestellt | Motor-PWM = 0 | hoechstens 50 ms | SIA-17 (Fahrbefehl), SIA-12 (Kantensignal) |
| Auslauf | Motor-PWM = 0 | v = 0 und omega = 0 | hoechstens 200 ms aus 0,2 m/s | NFA-18 |

Daraus ergeben sich die Schwellwerte:

| Ueberwachte Quelle | Verarbeitung | Timeout | Abschaltzeit | Stillstandszeit |
|---|---|---|---|---|
| Fahrbefehl in `SERIAL_REFERENCE` | 150 ms | 500 ms | <= 700 ms (SIA-17) | <= 900 ms (NFA-18) |
| Fahrbefehl in `CAN_SHADOW` | 150 ms | 500 ms | <= 700 ms (SIA-17) | <= 900 ms (NFA-18) |
| Fahrbefehl in `CAN_PRIMARY` | 0 ms | 300 ms | <= 350 ms (SIA-17) | <= 550 ms (NFA-18) |
| Kantensignal ueber CAN | 0 ms | 200 ms | <= 250 ms (SIA-12) | keine eigene Anforderung |

Rechenregel: Abschaltzeit = Verarbeitung + Timeout + 50 ms. Stillstandszeit =
Abschaltzeit + 200 ms.

**Verarbeitung, 150 ms ueber micro-ROS.** Der Fahrkern stempelt einen
Fahrbefehl erst, wenn er ihn verarbeitet. Wartet er in diesem Moment auf die
Bestaetigung einer `/odom`-Nachricht, dauert das bis zu 150 ms
(`confirm_timeout_ms`). Das tritt ein, wenn eine Bestaetigung ausbleibt, zum
Beispiel weil eine Nachricht verloren geht oder der Agent nicht mehr
antwortet. Ohne diese Wartezeit endet die Abschaltung rund 150 ms frueher.
Ueber CAN gibt es die Wartezeit nicht: Der Fahrkern liest die Frames in jedem
Grundtakt.

**Abschaltung, 50 ms.** Das sind fuenf Grundtakte des Fahrkerns von je 10 ms.
Der Fahrkern prueft den Timeout einmal je Grundtakt und setzt die Motor-PWM
im selben Takt auf null, ohne Rampe. Der Rest ist Reserve fuer Uebertragung
und Taktschwankungen.

**Auslauf, 200 ms.** Messprotokoll P2 (Testfall 2.1) nennt 1,0 cm Bremsweg
aus 0,2 m/s. Gemessen wurde ab der Kantenmeldung und aus der Odometrie, die
bei dieser Geschwindigkeit nur etwa jeden Zentimeter einen Punkt liefert. Der
Bremsweg liegt damit bei hoechstens rund 2 cm. Bei gleichmaessiger
Verzoegerung sind das hoechstens 0,2 s (t = 2 s / v). Der Wert stammt aus dem
Stand mit ROS 2 Humble und Firmware 4.0.0 und ist mit dem aktuellen Stand
nicht wiederholt; die erste Messung am Boden muss die Annahme bestaetigen.
Die Stillstandszeit gilt fuer die Pruefgeschwindigkeit 0,2 m/s. Bei hoeherer
Geschwindigkeit ist der Auslauf laenger.

**Weg in dieser Zeit, Rechenbeispiel fuer 0,2 m/s.** Bis zur Abschaltung legt
der Roboter im Modus `CAN_PRIMARY` hoechstens 0,2 m/s x 0,35 s = 7 cm zurueck,
im Modus `SERIAL_REFERENCE` hoechstens 0,2 m/s x 0,70 s = 14 cm. Dazu kommen
hoechstens rund 2 cm Auslauf. Den groessten Teil des Wegs bestimmt der
Timeout.

**Warum der Timeout bleibt.** Ein kuerzerer Timeout verkuerzt den Weg, loest
aber haeufiger unnoetig aus. `FAILSAFE` wird nur durch einen expliziten
Moduswechsel verlassen (Abschnitt 13.2). Im Dauerlauf vom 25.12.2026 trat auf
dem Pi 5 einmal eine Luecke von 0,27 bis 0,33 s in vier Topics zugleich auf;
die Ursache ist nicht bewiesen (`planung/testanleitung_pr1_100hz.md`). Ob
300 ms genug Abstand zu solchen Luecken haben, zeigen die Ankunftsluecken des
Fahrbefehls im Modus `CAN_SHADOW` (Ausbaupaket K4).

**Nachweis.** Die Abschaltzeit braucht eine Messaufloesung von hoechstens
10 ms, zum Beispiel ein Oszilloskop am PWM-Ausgang des Fahrkerns. Die
Nachricht Motor-PWM (0x220) kommt nur alle 100 ms und liefert deshalb nur
eine obere Schranke. Die Stillstandszeit ist aus `/odom` oder aus der
Nachricht 0x201 zu lesen. Die Raddrehzahlen in 0x210 sind gefiltert und
klingen nach PWM 0 rechnerisch rund 0,3 s nach, auch wenn die Raeder schon
stehen.
```

### 2.3 L1: Kopf und Aenderungsverfolgung

Kopfbereich: Version `1.4 (Zeitkette bis zum Stillstand, siehe Abschnitte 11 und 13.5)`, Datum unveraendert.

**Block L1-11-2** – vier neue Zeilen am Ende der Tabelle in Abschnitt 11.2:

```text
| 1 | SIA-17 | Beschreibung endet mit "nur bis zum Ablauf des Failsafe-Timeouts und geht danach in den Stillstand"; Messgroesse "Haltezeit ohne neuen Sollwert"; Schwellwert "<= 500 ms bis v = 0 und omega = 0"; Referenz ohne ros_topics.hpp und Abschnitt 13.5 | Beschreibung endet mit "nur bis zum Ablauf des Timeouts der aktiven Quelle und schaltet danach den Antrieb ab"; Messgroesse "Abschaltzeit vom Senden des letzten gueltigen Fahrbefehls bis Motor-PWM = 0"; Schwellwert "<= Verarbeitung + Timeout + 50 ms nach Abschnitt 13.5" (700 / 700 / 350 ms); Referenz um ros_topics.hpp (confirm_timeout_ms) und Abschnitt 13.5 ergaenzt | Widerlegte Annahmen: Der Schwellwert war gleich dem Timeout, der Fahrkern stellt den Ausfall aber erst nach Ablauf des Timeouts fest. Er uebernimmt einen Befehl ueber micro-ROS bis zu 150 ms nach dem Senden. Der Beginn der Zeit war nicht festgelegt. Die Anforderung reicht jetzt bis zur Abschaltung und gilt fuer jeden Modus; den Stillstand fordert NFA-18. Herleitung in Abschnitt 13.5 | 2026-12-25 | — |
| 2 | NFA-18 | Beschreibung "Zeit vom Ausbleiben der aktiven Fahrbefehlsquelle bis zum sicheren Stillstand"; Messgroesse "Zeit bis v = 0 und omega = 0"; Schwellwert "<= 300 ms"; Kfz-Pendant "Sollwert-Timeout Antriebssteuergeraet"; Referenz ohne Abschnitt 13.5 | Beschreibung "Zeit vom Senden des letzten gueltigen Fahrbefehls der aktiven Quelle bis zum sicheren Stillstand"; Messgroesse "Stillstandszeit bis v = 0 und omega = 0 aus Geradeausfahrt mit 0,2 m/s"; Schwellwert "<= Abschaltzeit nach Abschnitt 13.5 + 200 ms" (900 / 900 / 550 ms); Kfz-Pendant "Anhalteweg aus Reaktionsweg und Bremsweg"; Referenz um Abschnitt 13.5 ergaenzt | Widerlegte Annahme: Der Schwellwert von 300 ms war gleich dem Timeout im Modus CAN_PRIMARY; fuer Abschaltung und Auslauf blieb keine Zeit. Beginn der Zeit und Pruefgeschwindigkeit waren nicht festgelegt. Der Timeout (D-05, 300 ms) bleibt unveraendert. Herleitung in Abschnitt 13.5 | 2026-12-25 | — |
| 3 | SIA-12 | Messgroesse beginnt mit "Erkennungszeit"; Schwellwert "Erkennung <= 200 ms"; Referenz ohne Abschnitt 13.5 | Messgroesse beginnt mit "Abschaltzeit vom Senden des letzten Kantenframes bis Motor-PWM = 0"; Schwellwert "<= Timeout nach Abschnitt 13.3 + 50 ms" (250 ms); Referenz um Abschnitt 13.5 ergaenzt | Gleiches Muster wie Nr. 1: Der Schwellwert war gleich dem Timeout von 200 ms, der Beginn der Zeit war nicht festgelegt. Herleitung in Abschnitt 13.5 | 2026-12-25 | — |
| — | — | — | — | Version 1.4: drei Anforderungen geaendert (Nr. 1 bis 3), Abschnitt 13.5 neu. Kein Timeout und kein Status geaendert; die Statushinweise von NFA-18, SIA-12 und SIA-17 nennen jetzt das Messraster und was noch zu messen ist. | 2026-12-25 | — |
```

### 2.4 DoD-Checkliste

**Block DOD-1-ALT** – in `planung/DoD-checkliste-phasen.md`, Kriterium 5 zu K5:

```text
ein Timeout der aktiven Quelle fuehrt innerhalb von 300 ms in den sicheren Stillstand und **nicht** zu einem selbsttaetigen Quellenwechsel
```

**Block DOD-1-NEU**:

```text
ein Timeout der aktiven Quelle fuehrt in den sicheren Stillstand und **nicht** zu einem selbsttaetigen Quellenwechsel (im Modus `CAN_PRIMARY`: Motor-PWM 0 nach hoechstens 350 ms, Stillstand aus 0,2 m/s nach hoechstens 550 ms, jeweils ab dem Senden des letzten gueltigen Fahrbefehls; L1 Abschnitt 13.5)
```

**Block DOD-2-ALT**:

```text
Sperrung der Vorwaertsfahrt innerhalb von 200 ms nach Ausbleiben des Kantensignals
```

**Block DOD-2-NEU**:

```text
Sperrung der Vorwaertsfahrt hoechstens 250 ms nach dem Senden des letzten Kantenframes
```

**Block DOD-3-ALT**:

```text
nach Ausbleiben des Fahrzeug-Sollwerts geht der Fahrkern innerhalb des Failsafe-Timeouts in den Stillstand (SIA-17)
```

**Block DOD-3-NEU**:

```text
nach dem letzten gueltigen Fahrzeug-Sollwert schaltet der Fahrkern den Antrieb ab, im Modus `SERIAL_REFERENCE` hoechstens 700 ms nach dem Senden (SIA-17, L1 Abschnitt 13.5)
```

### 2.5 Phasenplan

**Block PLAN-1-ALT** – Abschnitt 4, Zeile "SIA-13 (neu)", Zelle Schwellwert:

```text
t_timeout = 3 Ticks = 60 ms *(Vorschlag, D-05)*; SIA-04 (500 ms) bleibt uebergeordnet
```

**Block PLAN-1-NEU**:

```text
t_timeout = 300 ms (15 ausbleibende Nachrichten bei 50 Hz; D-05, entschieden am 2026-09-03); Abschaltzeit und Stillstandszeit nach L1 Abschnitt 13.5; SIA-04 (500 ms) bleibt uebergeordnet
```

**Block PLAN-2-ALT** – Zeile D-05 in Abschnitt 8.2 "Offen", entfaellt dort:

```text
| D-05 | t_timeout CAN-Kommando | (a) 60 ms (3 Ticks); (b) 500 ms wie SIA-04; (c) anderer Wert aus K1 | K4 | SIA-13, T-11 |
```

**Block PLAN-2-NEU** – neue Zeile am Ende der Tabelle in Abschnitt 8.1 "Entschieden":

```text
| D-05 | Timeout des CAN-Kommandos im Modus `CAN_PRIMARY`: 300 ms. Entschieden in K1 am 2026-09-03 (Arbeitsplan K0–K2, K1.4), hier nachgetragen am 2026-12-25 | Der Fahrbefehl kommt zyklisch mit 50 Hz; 15 ausbleibende Nachrichten in Folge gelten als Ausfall der Quelle. Der Wert liegt unter dem Failsafe-Timeout von 500 ms, damit der schnellere Pfad schneller abgesichert ist (L1 Abschnitt 13.3) → 300 ms. Bestaetigung mit den Ankunftsluecken von 0x400 aus dem Modus `CAN_SHADOW` in K4 | Abschnitt 4, SIA-13 (neu); L1 SIA-17 und NFA-18 mit Abschnitt 13.5 |
```

**Block PLAN-3-ALT** – Abschnitt 4, Zeile "SIA-13 (neu)", Zelle Beschreibung:

```text
→ Degraded Mode (v=0, omega=0, Stopp-Rampe)
```

**Block PLAN-3-NEU**:

```text
→ Degraded Mode (v=0, omega=0, Motor-PWM 0 ohne Rampe)
```

Dazu: Version 2.5, Bezug auf L1 v1.4, Aenderungsvermerk nach dem Muster von v2.4. Annahme A1 erhaelt einen Nachtrag: Fuer den Timeout liegt der Wert aus K1 vor (300 ms, L1 Abschnitt 13.3), Abschnitt 4 ist angeglichen. Kennung, Testfall und uebriger Text der Zeile "SIA-13 (neu)" bleiben (VZ-2).

### 2.6 Verzahnungsdokument

- Version 1.3. Bezug und alle Nennungen: L1 v1.4, Phasenplan v2.5.
- Abschnitt 1: Zahl der erledigten Abweichungen von drei auf fuenf.
- VZ-11, Spalte Stand: `erledigt 2026-12-25 (Phasenplan v2.5)`.
- VZ-12, Spalte Stand: `erledigt 2026-12-25 (L1 v1.4, Abschnitt 13.5)`.
- Zahl der Host-Tests an den beiden Stellen nachziehen, an denen sie steht.
- Befundtexte und Vorschlaege bleiben stehen. Sonst nichts aendern.

## 3 Host-Test

Neue Datei `tests/test_zeitkette.py`, nur Standardbibliothek und pytest, Stil wie `tests/test_verzahnung.py`. Der Test liest L1, `config_drive.h` und `ros_topics.hpp` und rechnet nach. Er sorgt dafuer, dass die Schwellwerte mitziehen, wenn D-05 nach K4 nachgeschaerft oder eine Zeitkonstante der Firmware geaendert wird.

| Regel | Prueft | Negativprobe |
| --- | --- | --- |
| z1 | Die Timeouts in L1 Abschnitt 13.3 und im Anhang A.1 stimmen mit `failsafe_timeout_ms` und `cliff_timeout_ms` in `config_drive.h` ueberein. Die Spalte Verarbeitung in 13.5 nennt fuer `SERIAL_REFERENCE` und `CAN_SHADOW` den Wert von `confirm_timeout_ms` in `ros_topics.hpp` | Kopie mit geaendertem Wert schlaegt fehl |
| z2 | In der zweiten Tabelle von Abschnitt 13.5 gilt je Zeile: Timeout wie in 13.3, Abschaltzeit = Verarbeitung + Timeout + 50 ms, Stillstandszeit = Abschaltzeit + 200 ms, soweit angegeben | Kopie mit Abschaltzeit gleich dem Timeout schlaegt fehl |
| z3 | Die Zeilen NFA-18, SIA-12 und SIA-17 nennen genau die Werte aus 13.5: 900 und 550, 250, 700 und 350 | Kopie mit NFA-18 "<= 300 ms" schlaegt fehl |

Nachzuziehen:

- `.github/workflows/can-dbc-check.yml`: `amr/mcu_firmware/drive_node/include/config_drive.h` und `amr/mcu_firmware/common/ros_topics.hpp` in beide Pfadlisten.
- Beschreibung des Workflows in `CLAUDE.md` und `README.md`.
- `docs/quality_checks.md`: Zeile fuer die neue Testdatei.
- Zahl der Host-Tests in `docs/reference/hardware-software.md` und im Verzahnungsdokument.

## 4 Prompt

```text
Lies transfer/auftrag-zeitkette.md (v1.1) ganz. Dein Lesebericht zu v1.0
liegt vor; Abschnitt 9 nennt, was sich seitdem geaendert hat.

Nachpruefung, nur lesen:
 a) Alle ALT-Bloecke aus Abschnitt 2 kommen genau einmal vor.
 b) Abschnitt 1, Nr. 4, 8 und 9 am Quelltext bestaetigen.
 c) Alle Bloecke probeweise in einem Klon einsetzen: pytest und
    mkdocs build --strict. Klon danach loeschen.
Ist etwas davon nicht erfuellt: Bericht und STOPP.
Ist alles erfuellt: ohne weitere Rueckfrage umsetzen.

Umsetzung:
 1. L1 v1.4: Bloecke aus 2.1 bis 2.3 woertlich uebernehmen.
 2. DoD-Checkliste: Bloecke aus 2.4.
 3. Phasenplan v2.5: Bloecke aus 2.5.
 4. Verzahnungsdokument v1.3: Abschnitt 2.6.
 5. tests/test_zeitkette.py und die Nachzuege aus Abschnitt 3.
 6. Lokal, nicht committen: AMR-Mac-Lyrical-Start/todos-liste.md, den
    offenen Punkt zu SIA-17 neu fassen (Grenze seit L1 v1.4: 700 ms bis
    Motor-PWM 0; offen sind der Nachweis mit Messaufloesung von
    hoechstens 10 ms und der Fall mit ausbleibender Bestaetigung).
 7. pytest, pre-commit, mkdocs build --strict.
 8. Drei Commits, lokal, ohne Push. pytest ist nach jedem Commit gruen:
      docs: Auftrag Zeitkette
      docs: Zeitkette bis zum Stillstand (L1 v1.4, Phasenplan v2.5,
            Verzahnung v1.3, DoD)
      test: Zeitkette aus Timeout, Abschaltzeit und Stillstandszeit
Bericht, dann STOPP.
```

## 5 Wichtig

- Keine Firmware aendern. Kein Timeout aendern. `config_drive.h` und `ros_topics.hpp` werden nur gelesen.
- Kein Status aendert sich. NFA-18 bleibt "Nicht umgesetzt", SIA-12 und SIA-17 bleiben "Umgesetzt, Nachweis offen".
- Messprotokolle, Berichte, Arbeitsplan K0–K2 und `transfer/auftrag-k3.md` nicht aendern.
- `README.md`, Zeile "Fahrbefehl endet (Firmware-Stopp)" mit der Grenze 700 ms, bleibt. Sie nennt die Grenze bis Motor-PWM 0 und passt zu SIA-17.
- Die Kennungen im Phasenplan bleiben, wie sie sind. Der Abgleich der doppelt belegten Kennungen ist VZ-2 und nicht Teil dieses Auftrags.
- Keine UTF-8-Umlaute in Markdown. Keine Host-, Benutzer- oder Pfadangaben der Arbeitsrechner.
- Nichts aus `AMR-Mac-Lyrical-Start/` committen.
- Kein Push ohne Freigabe. Zum Pushen `git push origin main`, nicht `scripts/sync/push-to-github.sh`: unter `planung/vortrag/` liegen unversionierte LaTeX-Hilfsdateien.

## 6 Zeige vor jedem Commit

`git status`, `git diff --cached --stat` und fuer L1 den vollstaendigen `git diff --cached`.

## 7 Abnahme

| Nr. | Kriterium | Pruefung |
| --- | --- | --- |
| 1 | L1 v1.4: NFA-18, SIA-12 und SIA-17 nach Abschnitt 2.1, Abschnitt 13.5 vorhanden, vier neue Zeilen in 11.2 | `git diff`, Sichtpruefung |
| 2 | Kein Timeout und kein Status geaendert | `git diff` zeigt in Abschnitt 13.3 nur den neuen Absatz; Statusspalten beginnen wie zuvor; weiter 78 Anforderungen, davon 39 "Erfuellt" und 21 "Nicht umgesetzt" |
| 3 | Phasenplan v2.5: D-05 steht in 8.1, nicht mehr in 8.2; SIA-13 (neu) nennt 300 ms und keine Rampe | `grep -n 'D-05\|60 ms\|Stopp-Rampe' docs/plan/phasenplan-v2.md` |
| 4 | Verzahnungsdokument v1.3: VZ-11 und VZ-12 erledigt, fuenf erledigte Abweichungen | Sichtpruefung, `tests/test_verzahnung.py` |
| 5 | DoD-Checkliste nennt 350 ms, 550 ms, 250 ms und 700 ms wie L1 | `grep -n '350 ms\|250 ms\|700 ms' planung/DoD-checkliste-phasen.md` |
| 6 | `tests/test_zeitkette.py` gruen, je Regel eine Negativprobe | `pytest tests/test_zeitkette.py -v` |
| 7 | pytest gesamt, pre-commit und `mkdocs build --strict` gruen | Ausgabe im Bericht |
| 8 | Drei Commits lokal, nichts gepusht, nichts aus `AMR-Mac-Lyrical-Start/` versioniert | `git log --stat -3`, `git status` |

## 8 Offen nach diesem Auftrag

- Nachweis der Abschaltzeit mit Messaufloesung von hoechstens 10 ms (SIA-12, SIA-17), auch fuer den Fall mit ausbleibender Bestaetigung.
- Stillstandszeit und Bremsweg am Boden mit dem aktuellen Stand messen (NFA-18, SIA-01), abgelesen aus `/odom` oder 0x201. Bodenfahrten setzen OP-13 und die Freigabe J5 voraus.
- T-01 (`motor_test.py`, `validation_report.py`) misst bis zum Stillstand mit Fenstern von 300 bis 700 ms und 400 bis 600 ms. Der Testfall weist SIA-17 in der neuen Fassung nicht nach. Zuordnung und Fenster sind anzugleichen, sobald der Nachweis ansteht.
- Timeout D-05 mit den Ankunftsluecken aus K4 bestaetigen oder nach L1 Abschnitt 11 aendern. Die Schwellwerte folgen dann der Rechenregel, der Test z2 erzwingt das.

## 9 Nachtrag: Aenderungen von v1.0 auf v1.1

Grundlage ist der Lesebericht von Claude Code vom 2026-12-25 zu v1.0. Alle fuenf Vorschlaege sind uebernommen, Nr. 2 in geaenderter Form.

| Nr. | Vorschlag im Lesebericht | Umsetzung in v1.1 |
| --- | --- | --- |
| 1 | "Stopp-Rampe" in SIA-13 (neu) ersetzen: Mit der Rampe von 5 rad/s^2 dauert der Halt aus 0,2 m/s rund 1,2 s | Bloecke PLAN-3-ALT und PLAN-3-NEU |
| 2 | Beginn der Zeit festlegen: ab dem Senden durch die Quelle, ohne Nachrichtenverlust | Beginn ist das Senden durch die Quelle. Die Wartezeit von bis zu 150 ms steht als eigener Abschnitt "Verarbeitung" in der Kette, statt den Fall auszuschliessen: Eine Bestaetigung bleibt gerade dann aus, wenn die Gegenseite ausfaellt. Abschaltzeit ueber micro-ROS deshalb 700 ms statt 550 ms |
| 3 | Hinweise zur Messung des Bremswegs und zum Ablesen der Stillstandszeit | In Block L1-13-5 unter "Auslauf" und "Nachweis". Wegen des Messrasters der Odometrie ist der Auslauf mit 200 ms statt 150 ms angesetzt; die Stillstandszeiten sind 900 ms und 550 ms |
| 4 | Aenderungstabelle 11.2 vervollstaendigen | Block L1-11-2 nennt jetzt auch "Failsafe-Timeout" → "Timeout der aktiven Quelle", das Kfz-Pendant von NFA-18 und die ergaenzten Referenzen |
| 5 | Testzahl und CI-Pfad an den richtigen Stellen nachziehen | Abschnitte 2.6 und 3 |

Aus dem Lesebericht ausserdem uebernommen: T-01 in Abschnitt 8. Die Grenze von 700 ms in `README.md` bleibt und stimmt jetzt mit SIA-17 ueberein.
