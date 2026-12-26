# Messen

Beides sind Messungen ohne Flash und ohne Codeaenderung, Roboter aufgebockt (Raeder frei), voller Stack laeuft.

„Unveraendert“ heisst hier: derselbe Stand wie bei der letzten Brueckenmessung A1-B2 nach WP-J, nicht derselbe Stand wie bei Teil A. Seit Teil A (03.09.2026) haben sich Kernel (6.18.65), ROS-Image, Firmware-Build (geflasht 20.12.2026) und mit WP-J die ROS-Distribution (Jazzy) geaendert. Die Brueckenmessungen A1-B1 und A1-B2 trennen diese Aenderungen vom Controllertausch (`validation/P-CAN2/P-CAN2-B.md`, Abschnitte „Systemstand“ und „Brueckenmessungen“).

## J3 — P-CAN2 Teil B (nachher)

**Voraussetzung pruefen** (sonst misst du das Falsche):

1. Brueckenmessungen liegen vor: A1-B1 (Humble, Firmware vom 19.12.2026) und A1-B2 (nach WP-J, Jazzy) sind in `P-CAN2-B.md` eingetragen. Ohne A1-B2 laesst sich eine Aenderung in Teil B nicht dem Controllertausch zuordnen.
2. Systemstand wie bei A1-B2: Jazzy-Stack, gleiche Image-Id (`docker image inspect`), Kernel unveraendert (`uname -r`).
3. Controller und Bit-Timing:

```bash
ip -details link show can0        # muss "mcp251xfd" und "sample-point 0.800" zeigen, bitrate 1000000
dmesg | grep -i mcp251xfd         # Treiber geladen, keine "CRC"- oder "FIFO"-Fehler
```

Firmware auf beiden XIAO = Stand von A1-B2 (Jazzy-Firmware aus WP-J, J4): sha256 von `firmware.bin` und Flashdatum mit dem Eintrag zu A1-B2 vergleichen; seit A1-B2 nichts geflasht. V4 vorher stromlos messen: CAN_H–CAN_L, Soll 60 Ω.

**Messen** — exakt wie Teil A, nur mit dem Label B (aus `~/amr-projekt`, ohne `sudo`):

```bash
./validation/P-CAN2/s_a_vorher.sh B1 600   # Stack an, Objekterkennung AUS, Dashboard ohne Kamera-Overlay
python3 validation/P-CAN2/s_a_analyse.py validation/P-CAN2/<datum>_B1
./validation/P-CAN2/s_a_vorher.sh B2 600   # Objekterkennung AN, wie bei A2
python3 validation/P-CAN2/s_a_analyse.py validation/P-CAN2/<datum>_B2
```

Gleiche Dashboard-Ansichten wie in A1/A2, gleiche 600 s. Das Skript arbeitet nur auf dem Host (candump, `/sys`) und haengt nicht von der ROS-Distribution ab. Der mcp251xfd-Treiber fuehrt `rx_over_errors` und `bus_error` unter denselben Namen — das Skript passt unveraendert.

**Lesen — drei Zahlen entscheiden:**

| Groesse                      | Soll (G1, NFA-19) | Teil A zum Vergleich (A1 / A2) | Bruecke A1-B2 |
|----------------------------|---------------|--------------------------------|--------------|
| Verlust 0x200 in B1 und B2 | < 0,1 %       | 21,5 / 27,4 %                  | aus P-CAN2-B |
| `rx_over_errors` Δ         | 0             | 6674 / 6001                    | aus P-CAN2-B |
| `bus_error` Δ              | 0             | 0 / 0                          | aus P-CAN2-B |

Bewertet wird B1 gegen A1-B2 (gleicher Systemstand, nur der Controller anders); der Vergleich mit Teil A zeigt zusaetzlich die Summe aller Aenderungen.

Bestanden → in P-CAN2-B die Vorher-Nachher-Tabelle je ID ausfuellen, Bit-Timing-Zeile aus `meta.txt` und V4 eintragen. Nicht bestanden → `dmesg` nach "overflow" oder "CRC" durchsuchen; bleibt Verlust bei Δ 0, liegt es nicht mehr am Controller, sondern beim Sender (Fall 3) — dann nicht flashen, sondern melden.

## J4 — BA-05 Diagnoseleiter

Ziel: die Stelle finden, an der der Steuerpfad unter Objekterkennung stirbt. Drei Terminals: zwei im ROS-2-Container (`docker exec -it <container> bash`, `source /opt/ros/$ROS_DISTRO/setup.bash`; nach WP-J ist das `jazzy`, Containername mit `docker ps` nachsehen), eines auf dem Host.

**Vorbereitung:** Topic-Namen einmal nachsehen:

```bash
ros2 topic list | grep -iE 'servo|heart|dead|alive|imu'
```

**Jeder der drei Schritte wird zweimal gemacht**: erst Objekterkennung AUS (Referenz, 2 min), dann AN (3 min). Waehrend jeder Messung den Pan-Slider im Dashboard staendig bewegen, damit `/servo_cmd` durchgehend fliesst.

**Messung 1 — Kommt das Kommando aus der Bridge?**

```bash
ros2 topic hz /servo_cmd --window 20
```

Referenz ≈ 10 Hz. Unter Detektion weiter ≈ 10 Hz → Ursache liegt *hinter* der Bridge (Agent, Seriell, MCU). Rate bricht ein oder stoppt → *vor* der Bridge (Bridge, WebSocket, Browser).
Gegenprobe, wenn es stoppt: `/servo_cmd` mit `ros2 topic pub -r 10 /servo_cmd <Typ> "{...}"` direkt aus dem Container senden. Bewegt sich der Servo jetzt trotz Detektion, ist die Bridge/Browser-Seite schuldig, nicht der Pfad zur MCU.

**Messung 2 — Lebt die micro-ROS-Session, lebt die MCU?**

```bash
ros2 topic hz /imu --window 50 --qos-reliability best_effort     # Container
candump -td can0,130:7FF,1F0:7FF                                 # Host
```

Referenz `/imu` ≈ 30–50 Hz, CAN 0x130 alle 20 ms, 0x1F0 alle 1000 ms. Bricht `/imu` ein, waehrend 0x130 sauber weiterlaeuft → Session gestoert, MCU lebt. Springt der Uptime-Wert in 0x1F0 zurueck → MCU bootet (dann doch Strom oder Watchdog). Dazu die Agent-Ausgabe pruefen: Die micro-ROS-Agents laufen als Launch-Prozesse im ROS-2-Container, nicht als eigener Container; `docker logs` zeigt sie nicht. Den Launch deshalb mit Mitschnitt starten (`./run.sh ros2 launch my_bot full_stack.launch.py ... 2>&1 | tee ~/k3-launch.log`) und danach `grep -aiE 'micro_ros_agent.*(session|timeout|ping)' ~/k3-launch.log` (Zeilen tragen Zeitstempel).

**Messung 3 — Wer frisst die CPU, haelt der Deadman?**

```bash
top -H -d 1            # Host; Taste P sortiert nach CPU; die obersten fuenf Threads notieren
ros2 topic hz /<deadman-topic> --window 20                       # Container, parallel
```

Notieren: Gesamtauslastung (Zeile `%Cpu(s)`, Wert `id`), Threads von `python3` (dashboard_bridge), `micro_ros_agent`, `host_hailo_runner`. Deadman: Soll ≥ 5 Hz; entscheidend ist `max` im hz-Ausgang — ueber 0,5 s heisst SIA-04 hat ausgeloest, dann ist nicht der Servo tot, sondern das Fahrzeug.

**Was du mir schickst — eine Tabelle, zwei Zeilen (Detektion aus / an):**

| /servo_cmd Hz | /imu Hz | 0x130 dt | 0x1F0 Uptime stetig? | Deadman Hz / max-Intervall | %Cpu idle | Top-3-Threads | Agent-Log | Servo reagiert |
|---------------|---------|----------|----------------------|----------------------------|-----------|---------------|-----------|----------------|

Daraus folgt der Fall fuer D-09: (a) `/servo_cmd` bricht ein und der Bridge-Thread steht bei 100 % oder wartet → blockierender Callback; (b) CPU idle nahe 0, `/imu` faellt, `/servo_cmd` wird noch publiziert, Agent-Log meldet Timeouts → Scheduling; (c) `/servo_cmd` fehlt, Bridge-CPU niedrig, Gegenprobe funktioniert → Browser/WebSocket. Danach weiss Claude Code in Phase 4, was es fixt — und nicht vorher.
