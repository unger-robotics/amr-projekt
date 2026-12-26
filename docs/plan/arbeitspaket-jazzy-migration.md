# Arbeitspaket WP-J – Migration ROS 2 Humble nach Jazzy

## Kopfbereich

| Feld | Inhalt |
| --- | --- |
| Projekt | Autonomer Mobiler Roboter (AMR) – Lernplattform fuer autonomes Fahren (Kfz) |
| Dokumenttyp | Arbeitspaket (Planung), Wartung nach docs/update_strategy.md, Schicht 3 (Docker/ROS 2) und Schicht 4 (Toolchain) |
| Version | 1.4 (Flash J2 und Stackpruefung J4, Abschnitt 4.3) |
| Datum | 2026-12-20 |
| Autor | Jan (Entwurf erstellt mit KI-Assistent, Freigabe offen) |
| Status | J0 erledigt (Abschnitt 4.1); Repository am 20.12.2026 vollstaendig auf Jazzy umgestellt, Humble entfernt (Abschnitt 4.2); Jazzy-Firmware am 20.12.2026 geflasht, Stackpruefung J4 bestanden (Abschnitt 4.3); J5 zurueckgestellt |
| Einordnung | docs/plan/phasenplan-v2.md, Abschnitt 2.5 (Wartungspaket ausserhalb der Makrozyklen, vor K3) |
| Ausgangsstand | Image `amr-ros2-humble:latest` vom 19.12.2026 (Ubuntu 22.04, Python 3.10, Nav2 1.1.20), Firmware beider Knoten mit `board_microros_distro = humble`, `espressif32@6.13.0`, `micro_ros_platformio#cfee17f` |
| Quellen | Abschnitt 8; alle Abrufe am 2026-12-20. Aussagen ohne Quellenangabe sind Befunde aus dem Repository oder als *(Vorschlag)* gekennzeichnet |

## 1 Zielbild

| Merkmal | Humble (Ist) | Jazzy (Ziel) | Quelle |
| --- | --- | --- | --- |
| Veroeffentlichung | 23.05.2022 | 23.05.2024 | [Q1] |
| Supportende | Mai 2027 | Mai 2029 | [Q1], [Q2] |
| Basis-Betriebssystem | Ubuntu 22.04 (Jammy) | Ubuntu 24.04 (Noble), Tier 1 fuer amd64 und arm64 | [Q2] |
| Python im Container | 3.10 | 3.12.3 (REP 2000; Ubuntu-Paket `python3` 3.12.3) | [Q2], [Q6] |
| NumPy / OpenCV (Systempakete) | 1.26.4 (Pin `numpy<2`) / 4.5.4 | 1.26.4 / 4.6.0 | [Q2], [Q6] |
| Standard-Middleware | Fast DDS | Fast DDS (`rmw_fastrtps_cpp`), Cyclone DDS ebenfalls Tier 1 | [Q2] |
| Docker-Basisimage | `ros:humble-ros-base` | `ros:jazzy-ros-base`, amd64 und arm64, aktualisiert am 16.12.2026 | [Q16] |

Der Pi 5 bleibt auf Debian Trixie; nur der Container wechselt. Der Wechsel umfasst immer Image und Firmware beider Knoten gemeinsam: Knoten verschiedener Distributionen sind nicht garantiert kommunikationsfaehig ("Nodes are not guaranteed to be able to communicate across distributions", [Q1]). Ein Mischbetrieb Humble-Firmware mit Jazzy-Agent ist deshalb kein Betriebszustand, sondern hoechstens ein Diagnoseversuch.

**Warum Jazzy und nicht Lyrical.** Lyrical Luth (Veroeffentlichung 22.05.2026, Supportende Mai 2031, [Q1]) hat im Paketindex fuer Ubuntu 26.04 (Suite `resolute`, [Q6]) Nav2 1.5.4, SLAM Toolbox 2.10.0, cv_bridge und v4l2_camera, aber kein `rplidar_ros`: In rosdistro steht fuer Lyrical kein Release-Stand ([Q5], [Q10]). Ausserdem sendet Nav2 ab Kilted standardmaessig `TwistStamped` ([Q8], Jazzy to Kilted). Jazzy bringt den kleineren Bruch bei zwei Jahren Support nach dem Wechsel. Entscheidung E-J1 in Abschnitt 6.

## 2 Abhaengigkeiten (hardware/docs/hardware-setup.md, Abschnitt 12.2)

Paketindex packages.ros.org, `noble` bzw. `jammy`, `main`, `binary-arm64`, Stand der Index-Datei 30.11.2026 [Q5].

| Paket | Humble arm64 | Jazzy arm64 | Bewertung |
| --- | --- | --- | --- |
| `ros-*-ros-base` | 0.10.0 | 0.11.0 | verfuegbar |
| `ros-*-navigation2`, `nav2-bringup` | 1.1.20 | 1.3.14 | verfuegbar; Parameterbruch, Abschnitt 3.1 |
| `ros-*-slam-toolbox` | 2.6.10 | 2.8.5 | verfuegbar; Parameter im Probelauf pruefen |
| `ros-*-rplidar-ros` | 2.1.4 | 2.1.0 (Release `2.1.0-4`) | verfuegbar, aber **aelter** als Humble und mit anderem Programmnamen; Abschnitt 3.2 |
| `ros-*-v4l2-camera` | 0.6.2 | 0.7.3 | verfuegbar |
| `ros-*-cv-bridge` | 3.2.1 | 4.1.0 | verfuegbar; haengt an `python3-numpy` und `python3-opencv` des Systems [Q12] |
| `ros-*-rviz2`, `rqt` | 11.2.30, 1.1.10 | 14.1.24, 1.6.4 | verfuegbar |
| `ros-*-micro-ros-agent` | fehlt | fehlt | wie heute aus Source; Zweig `jazzy` in micro-ROS-Agent und micro_ros_msgs vorhanden [Q14]; `ros-jazzy-micro-ros-msgs` 1.0.0 als Paket vorhanden |
| `ros-*-twist-mux`, `twist-stamper` | 4.3.0, 0.0.5 | 4.5.0, 0.0.5 | verfuegbar (moeglicher Arbiter vor der Sicherheitslogik, SIA-15; Adapter Twist/TwistStamped) |
| `ros-*-ros2-socketcan` | 1.4.0 | 1.4.0 | verfuegbar (heute nicht genutzt) |
| Firmware `micro_ros_platformio` | `board_microros_distro = humble` | `jazzy` ist unterstuetzter Wert, auch am festgelegten Commit `cfee17f` | [Q13]; Standardwert dort ist `kilted`, daher den Wert immer ausdruecklich setzen |

Python-Pakete aus dem Dockerfile, PyPI-Metadaten der jeweils neuesten Version [Q15]:

| Paket | Stand im Humble-Image (19.12.2026) | Neueste Version, `requires_python` | Unter Python 3.12 aarch64 |
| --- | --- | --- | --- |
| google-genai | 2.33.0 | 3.12.0, >= 3.11 | installierbar (reines Python) |
| onnxruntime | 1.23.2 | 1.32.0, >= 3.11 | Wheel cp312 aarch64 vorhanden |
| websockets | 16.1.1 | 17.4, >= 3.11 | installierbar |
| python-can | 4.6.1 | 4.7.0, >= 3.11 | installierbar |
| faster-whisper / ctranslate2 | 1.2.1 / 4.9.4 | 1.2.1 / 4.9.4 | Wheel cp312 aarch64 vorhanden |
| gTTS, pyusb | 2.5.4, 1.3.1 | unveraendert | installierbar |
| openwakeword | 0.6.0 (fixiert) | 0.6.0 | **nicht direkt installierbar**: verlangt unter Linux `tflite-runtime`; dafuer gibt es auf PyPI aarch64-Wheels nur bis cp311 |

Befund aus der Tabelle: Vier Pakete verlangen in ihrer neuesten Version Python >= 3.11. Das Humble-Image bleibt dort auf aelteren Staenden stehen (google-genai 2.x statt 3.x). Die Python-Version des Humble-Containers begrenzt die Sprachschnittstelle und die Vision-Pipeline schon vor dem Supportende.

## 3 Bruchstellen

### 3.1 Nav2-Parameter (`amr/pi5/ros2_ws/src/my_bot/config/nav2_params.yaml`)

| Nr. | Stelle heute | Aenderung ab | Massnahme | Quelle |
| --- | --- | --- | --- | --- |
| N1 | `default_nav_to_pose_bt_xml: "/opt/ros/humble/..."` | Pfad haengt an der Distribution | `$(find-pkg-share nav2_bt_navigator)/behavior_trees/...` (Substitution ab Jazzy) | [Q8] Iron to Jazzy |
| N2 | `plugin_lib_names` mit allen Standard-BT-Knoten | Jazzy laedt alle Nav2-BT-Knoten implizit | Liste entfernen; nur eigene Plugins eintragen. Ob die doppelte Angabe zum Abbruch fuehrt, im Probelauf pruefen | [Q8] Iron to Jazzy |
| N3 | `progress_checker_plugin: "progress_checker"` | Iron: umbenannt in `progress_checker_plugins`, Typ Liste ("breaking change") | `progress_checker_plugins: ["progress_checker"]` | [Q8] Humble to Iron |
| N4 | `planner_server`: `nav2_navfn_planner/NavfnPlanner` | Jazzy: Plugin-Namen einheitlich mit `::` | `nav2_navfn_planner::NavfnPlanner` | [Q8] Iron to Jazzy |
| N5 | Abschnitt `recoveries_server` mit `nav2_recoveries/*` | schon seit Humble: `behavior_server`, `behavior_plugins`, `nav2_behaviors` | Abschnitt als `behavior_server` mit `nav2_behaviors::Spin`, `::BackUp`, `::Wait` neu schreiben. **Befund Ist-Stand:** Unter Humble startet `navigation_launch.py` den `behavior_server`; der Abschnitt `recoveries_server` wird daher heute nicht gelesen, die Verhalten laufen mit Standardwerten | [Q8] Galactic to Humble, [Q9] |
| N6 | kein Abschnitt `collision_monitor` | Jazzy: `navigation_launch.py` startet zusaetzlich `collision_monitor`, `docking_server` und `route_server` als Lifecycle-Knoten | Parameter ergaenzen oder eigene Launch-Datei ohne diese Knoten. Der Quelltext des `collision_monitor` liest `polygons` ohne Standardwert ("to intentionally cause an error if it will not set"); ohne Parameter scheitert die Konfiguration und mit ihr der Lifecycle-Hochlauf (aus dem Quelltext abgeleitet, im Probelauf bestaetigen) | [Q9] |
| N7 | Kette Controller -> `velocity_smoother` -> `/cmd_vel` | Jazzy: zusaetzlich `collision_monitor` am Ende der Kette | `SetRemap /cmd_vel -> /nav_cmd_vel` in `full_stack.launch.py` muss auf den letzten Ausgang der Kette wirken; Topic-Graph im Probelauf mit `ros2 topic info -v` belegen | [Q9] |
| N8 | `use_interpolation` (RPP) | Jazzy: Parameter entfaellt, immer aktiv | nur entfernen, falls gesetzt | [Q8] Iron to Jazzy |
| N9 | `velocity_smoother` publiziert `cmd_vel_smoothed`; Humble-`navigation_launch.py` leitet es auf `cmd_vel` um | Jazzy: Umleitung entfaellt, `collision_monitor` macht aus `cmd_vel_smoothed` das `cmd_vel`; `behavior_server` sendet ueber `cmd_vel_nav` durch den Smoother | ohne `collision_monitor` (E-J4) `cmd_vel_smoothed` in der eigenen Launch-Datei direkt auf das Ziel-Topic umleiten, sonst erreicht kein Fahrbefehl `/nav_cmd_vel` | [Q9] (J0) |
| N10 | `full_stack.launch.py` startet `async_slam_toolbox_node` als `Node` | SLAM Toolbox 2.8 (Jazzy): Lifecycle-Knoten, ohne Uebergaenge `unconfigured` | `LifecycleNode` mit `ChangeState` CONFIGURE und ACTIVATE (Befund J1, 2026-12-20) | `slam_toolbox/launch/online_async_launch.py` 2.8.5 |

`use_composition` bleibt in `navigation_launch.py` auch unter Jazzy standardmaessig `False` [Q9]; die Einbindung ueber `IncludeLaunchDescription` aendert sich dadurch nicht.

### 3.2 LiDAR-Treiber `rplidar_ros`

| Merkmal | Humble 2.1.4 | Jazzy 2.1.0-4 | Folge |
| --- | --- | --- | --- |
| Programm | `rplidar_node` | nur `rplidar_composition` (Komponente `rplidar_ros::rplidar_node`) | `executable="rplidar_node"` in `full_stack.launch.py` startet unter Jazzy nicht |
| Parameter `scan_frequency` | deklariert (Standard 10) | nicht deklariert | der Wert 7,0 aus dem Launch bleibt wirkungslos; Scanrate gegen NFA-02 (7,7 Hz) und K0 Lauf A neu messen |
| uebrige Parameter | `serial_port`, `serial_baudrate`, `frame_id`, `inverted`, `angle_compensate` | gleich vorhanden | keine Aenderung |

Quelle: Release-Tags im Repository `ros2-gbp/rplidar_ros-release`, `CMakeLists.txt` und `src/rplidar_node.cpp` [Q11]. Alternative bei Abweichungen der Scanrate: Treiber aus dem Upstream-Zweig `ros2` (Slamtec) im Workspace bauen, wie rosdistro es als Quelle nennt [Q10].

### 3.3 Geschwindigkeitsnachrichten (Twist oder TwistStamped)

- Nav2 Jazzy kennt den Parameter `enable_stamped_cmd_vel`, Standard `false` [Q8] Iron to Jazzy. Ab Kilted ist der Standard `true` [Q8] Jazzy to Kilted.
- Betroffen im Projekt: Firmware Drive-Node (`geometry_msgs__msg__Twist` auf `cmd_vel`), `cliff_safety_node` (`/nav_cmd_vel`, `/dashboard_cmd_vel` -> `/cmd_vel`), `dashboard_bridge`, Testknoten mit `/cmd_vel` (u. a. `motor_test`, `straight_drive_test`, `nav_square_test`, `docking_test`, `cliff_latency_test`).
- **Vorschlag:** In WP-J bei `Twist` bleiben und `enable_stamped_cmd_vel: false` in jedem Nav2-Abschnitt ausdruecklich setzen, damit ein spaeterer Standardwechsel nicht unbemerkt bleibt. Die Umstellung auf `TwistStamped` (Firmware, Sicherheitslogik, Benutzeroberflaeche gleichzeitig) ist ein eigenes Arbeitspaket mit Bezug zum Kommandovertrag aus K2 und zum CAN-Fahrbefehlspfad (OP-08).

### 3.4 Discovery-Einstellungen

- `ROS_LOCALHOST_ONLY` ist seit Iron abgekuendigt; Ersatz sind `ROS_AUTOMATIC_DISCOVERY_RANGE` (`SUBNET` Standard, `LOCALHOST`, `OFF`, `SYSTEM_DEFAULT`) und `ROS_STATIC_PEERS` [Q3], [Q4].
- Im Projekt nutzt `amr/docker/docker-compose.dev.yml` heute `ROS_LOCALHOST_ONLY=1` und `ROS_DOMAIN_ID=42` (isolierte Wiedergabe der Referenzaufnahmen). Die Jazzy-Variante setzt `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`; die Isolation ist danach erneut nachzuweisen (kein Teilnehmer der Domain 0 sichtbar).
- `amr/docker/docker-compose.yml` (Pi) setzt nur `ROS_DOMAIN_ID=0` und laeuft im Host-Netz. Die Einschraenkung der Discovery auf dem Pi ist Gegenstand eines eigenen Sicherheitsauftrags; WP-J uebernimmt dessen Ergebnis in die Jazzy-Compose-Datei und aendert die Discovery nicht eigenstaendig.

### 3.5 NumPy, cv_bridge und pip

- `ros-jazzy-cv-bridge` haengt an den Systempaketen `python3-numpy` (Ubuntu 24.04: 1.26.4) und `python3-opencv` (4.6.0) [Q6], [Q12]. Der Pin `numpy<2` bleibt deshalb noetig.
- Ubuntu 24.04 kennzeichnet das System-Python als extern verwaltet (`/usr/lib/python3.12/EXTERNALLY-MANAGED` in `libpython3.12-stdlib`, [Q7]). Ein `pip3 install` wie im heutigen Dockerfile bricht dort ab. Optionen: `--break-system-packages` im Container (Image ist Wegwerf-Umgebung) oder virtuelle Umgebung mit `--system-site-packages`, damit `rclpy` und `cv_bridge` sichtbar bleiben. Entschieden (E-J3): virtuelle Umgebung mit `--system-site-packages`. In J1 zu klaeren: welcher Interpreter in den Startskripten der `my_bot`-Knoten steht (`colcon build` legt sie mit dem Interpreter an, mit dem es laeuft) und wie `entrypoint.sh` und `run.sh` die Umgebung aktivieren; der Pin `numpy<2` gilt im venv weiter, damit pip das System-NumPy nicht ueberdeckt.

### 3.6 Sprachschnittstelle

- `openwakeword==0.6.0` ist unter Python 3.12 auf aarch64 nicht ueber die normale Abhaengigkeitsaufloesung installierbar (Abschnitt 2). `voice_command_node.py` nutzt `inference_framework="onnx"`; ob openwakeword `tflite-runtime` dann zur Laufzeit noch laedt, ist nicht geprueft. Moeglicher Weg: `pip install --no-deps openwakeword==0.6.0` plus die Laufzeitabhaengigkeiten ohne `tflite-runtime` (`onnxruntime`, `scipy`, `scikit-learn`, `requests`, `tqdm`, [Q15]). Das ist im Probelauf nachzuweisen (Wake-Word-Erkennung mit `hey_jarvis_v0.1`).
- google-genai springt von 2.x auf 3.x (Major-Version). Aufrufe in `gemini_semantic_node` und `voice_command_node` gegen die neue API pruefen; ein reiner Importtest reicht nicht.
- Die Sprachschnittstelle ist ein optionales Teilsystem. Scheitert sie, blockiert das den Wechsel von Fahrkern, Lokalisierung und Kartierung sowie Navigation nicht (Abbruchkriterium AJ4).

### 3.7 Python-Zielversion und Werkzeuge

- `ruff.toml` (`target-version = "py310"`) und `mypy.ini` (`python_version = 3.10`) erzwingen heute Python-3.10-Syntax. Waehrend des Parallelbetriebs muss der Code auf 3.10 **und** 3.12 laufen; die Zielversion bleibt bis zum Abschluss von WP-J bei 3.10.
- Nach Abnahme: Zielversion auf `py312`, Regel "Python 3.10" in CLAUDE.md und amr/CLAUDE.md anpassen. Im Code keine Module gefunden, die Python 3.12 entfernt hat (Suche nach `distutils`, `imp`, `asyncore`, `asynchat` in `amr/`, `scripts/`, `tests/` ohne Treffer, 20.12.2026).
- Fest verdrahtete `humble`-Bezuege ausserhalb von Kommentaren: Dockerfile (15), `verify.sh` (7), `hardware_info/project.py` (4), `entrypoint.sh`, beide Compose-Dateien, `nav2_params.yaml`, `bag_check.py` (je 1). Die Jazzy-Variante liest die Distribution aus `ROS_DISTRO`, statt den Namen zu wiederholen.

### 3.8 Firmware

- `board_microros_distro = jazzy` in beiden `platformio.ini`; `micro_ros_platformio#cfee17f` unterstuetzt `jazzy` [Q13]. Die micro-ROS-Bibliothek wird neu gebaut (erster Build ca. 15 min je Knoten); das neue `libmicroros`-Archiv wird wie beim Humble-Stand gesichert.
- Ob die Bibliothek mit `espressif32@6.13.0` fuer `seeed_xiao_esp32s3` baut und wie sich Flash- und RAM-Belegung aendern, ist nicht belegt. Nachweis in J2 durch Build ohne Upload.
- Die Firmware-Logik (Failsafe 500 ms, CAN-Direktpfad 0x120/0x141) bleibt unveraendert; geaendert wird nur die micro-ROS-Schicht.

## 4 Vorgehen

Grundsatz (bis 20.12.2026, durch E-J6 ersetzt, Abschnitt 4.2): Humble bleibt bis zur Abnahme der Betriebsstand. Jazzy laeuft parallel mit eigenem Image, eigener Compose-Datei und eigenen Volumes. Es laeuft immer nur ein Container (gleiche Geraete, Host-Netz, Domain 0).

| Schritt | Inhalt | Ort | Hardware | Freigabe |
| --- | --- | --- | --- | --- |
| J0 | Pruefliste aus Abschnitt 3 abarbeiten: Diffs fuer Dockerfile, Compose, `nav2_params.yaml`, Launch, `platformio.ini`; nichts gebaut | Mac | keine | – |
| J1 | Image `amr-ros2-jazzy` mit `amr/docker/docker-compose.jazzy.yml` (eigener Container- und Volume-Name, Basis per Digest) und Jazzy-Variante der dev-Compose-Datei bauen; `colcon build`; Referenzaufnahmen im isolierten Container abspielen: SLAM, Nav2-Hochlauf (N1–N8), Topic-Graph; Python-Pakete inkl. openwakeword und google-genai 3.x | iMac (dev, amd64) | keine | – |
| J2 | Firmware beider Knoten mit `board_microros_distro = jazzy` bauen, **ohne Upload**; Flash/RAM gegen den Humble-Build; `libmicroros`-Archiv sichern | Pi (penv) und Mac | keine | – |
| J3 | Image `amr-ros2-jazzy` auf dem Pi bauen; `verify.sh` (Jazzy-Variante); passive Pruefung ohne Stack | Pi | Stack aus | Phase-Freigabe |
| J4 | Humble-Firmware (`firmware.bin` beider Knoten) und Humble-Image sichern; Jazzy-Firmware flashen; Stack ohne Fahrbewegung, `baseline_snapshot --mode ros` gegen K0 Lauf A | Pi, aufgebockt | Flash, Stackstart | je Testlauf |
| J5 | Fahrversuche gegen Kapitel 6 und K0-Referenzwerte (`rotation_test`, `straight_drive_test`, `nav_square_test`, `cliff_latency_test` u. a.) | Pi, definierte Flaeche | Fahrbewegung | je Testlauf |
| J6 | Umschaltung: Compose-Standard auf Jazzy, Zielversion `py312`, Doku (`docs/update_strategy.md`, `hardware/docs/hardware-setup.md` Abschnitt 12, CLAUDE.md) | Mac, Pi | keine | Abnahme |

Einordnung im V-Modell: J0 Systementwurf (Schnittstellen unveraendert, Plattform neu), J1–J3 Komponenten- und Integrationstest ohne Hardware, J4 Integration mit Hardware (R1), J5 Eigenschaftsabsicherung (R2) gegen die bestehenden Schwellwerte. Neue Anforderungen entstehen nicht; WP-J weist nach, dass die bestehenden unter Jazzy weiter erfuellt sind.

**Rueckweg** (jederzeit bis J6): Humble-Firmware flashen (gesicherte `firmware.bin` oder Build aus dem Git-Stand vor WP-J), Container mit `docker-compose.yml` und `amr-ros2-humble:latest` starten. Image-Sicherung per `docker tag`, Firmware-Sicherung mit sha256 im Protokoll. Der Rueckweg braucht einen Flash-Vorgang und ist damit selbst freigabepflichtig.

### 4.1 Stand J0 (2026-12-20)

Alle Aenderungen ohne Build. Der Humble-Pfad bleibt unveraendert: Die Launch-Beschreibung von `full_stack.launch.py` ist unter Humble vor und nach der Aenderung identisch (`ros2 launch -p`, dev-Container, Image `0cac5ef5bf59`); der neue Entrypoint findet im Humble-Image ROS, den micro-ROS-Agenten und die openwakeword-Modelle.

| Datei | Aenderung | Bezug |
| --- | --- | --- |
| `amr/docker/Dockerfile.jazzy` (neu) | Basis `ros:jazzy-ros-base@sha256:72ddfbf0…` (Multi-Arch-Index, 20.12.2026); Pakete `ros-jazzy-*`; micro-ROS-Agent aus Zweig `jazzy` mit protokolliertem Commit; venv `/opt/amr_venv` mit `--system-site-packages`, `numpy<2` als `PIP_CONSTRAINT`; openwakeword 0.6.0 mit `--no-deps` plus Laufzeitabhaengigkeiten | 2, 3.5, 3.6, E-J3 |
| `amr/docker/docker-compose.jazzy.yml` (neu) | Projekt `amr-jazzy`, Image `amr-ros2-jazzy`, Container `amr_ros2_jazzy`, Volumes `jazzy_*`; Geraete, Netz und Domain wie Humble | 3.4, 4 |
| `amr/docker/docker-compose.dev-jazzy.yml` (neu) | wie dev-Compose, `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` statt `ROS_LOCALHOST_ONLY=1` | 3.4, RJ8 |
| `amr/docker/stack_env.sh` (neu), `run.sh`, `verify.sh` | Auswahl `AMR_STACK=humble` (Standard) oder `jazzy`; Abbruch, wenn der andere Container laeuft | 4 |
| `amr/docker/entrypoint.sh` | Distribution aus `ROS_DISTRO`; openwakeword-Pfad ueber `importlib.util.find_spec` statt festem `python3.10`-Pfad | 3.7 |
| `config/nav2_params_jazzy.yaml` (neu) | Kopie mit N1–N5 und `enable_stamped_cmd_vel: false` (`controller_server`, `behavior_server`, `velocity_smoother`) | 3.1, 3.3 |
| `launch/nav2_jazzy.launch.py` (neu) | sieben Lifecycle-Knoten wie unter Humble, ohne `collision_monitor`, `docking_server`, `route_server`; Ausgang `cmd_vel_topic` | E-J4, N6, N7, N9 |
| `launch/full_stack.launch.py` | bei `ROS_DISTRO=jazzy`: `rplidar_composition` ohne `scan_frequency`, `nav2_params_jazzy.yaml`, `nav2_jazzy.launch.py` mit `/nav_cmd_vel` (Cliff-Safety) bzw. `/cmd_vel` | 3.2, N7 |
| `amr/scripts/bag_check.py` | rosbag2-Version ueber `ros-$ROS_DISTRO-rosbag2` | 3.7 |
| `platformio.ini` beider Knoten | Umgebungen `drive_node_jazzy`, `sensor_node_jazzy` (`extends`, `board_microros_distro = jazzy`); `default_envs` auf die Humble-Umgebung, damit `pio run -t upload` ohne `-e` nicht die Jazzy-Firmware zuletzt flasht. **Nicht eingespielt:** Patch `~/wartung-2026-12/wp-j-j0-platformio.patch` auf dem Pi (sha256 `9857da69…`), damit F1 den geprueften Build vom 19.12.2026 flasht (F1 erledigt am 20.12.2026); einspielen zu J2 | 3.8 |

Befunde aus den Nav2-Quelltexten (Tag 1.3.14, [Q9]):

- N2 bestaetigt: `bt_navigator` haengt `plugin_lib_names` an die eingebauten BT-Knoten an; die heutige Liste wuerde jeden Knoten doppelt anmelden.
- N9 neu (Abschnitt 3.1): Ohne die Umleitung des Smoother-Ausgangs kommt kein Fahrbefehl an.
- Standardsatz des `behavior_server` unter Jazzy: `spin`, `backup`, `drive_on_heading`, `wait`. Er steht ausdruecklich in der Jazzy-Parameterdatei.

Pruefpunkte fuer J1 (aus J0):

1. `ros2 param get` fuer `behavior_server`, `bt_navigator`, `controller_server` (Plugins, `enable_stamped_cmd_vel`), Vergleich mit dem Humble-Stand.
2. Topic-Graph mit `ros2 topic info -v /nav_cmd_vel` und `/cmd_vel`: genau ein Nav2-Publisher (`velocity_smoother`).
3. `ros2 run my_bot <knoten>` sieht die venv-Pakete (google-genai, websockets, faster-whisper); `pip check`; NumPy kommt aus dem System (1.26.4).
4. openwakeword ohne `tflite-runtime`: Wake-Word-Modell `hey_jarvis_v0.1` mit `inference_framework="onnx"` laden.
5. Isolation des dev-Containers mit `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` nachweisen (RJ8).
6. Noch fest auf Humble bzw. `amr_ros2`: `amr/scripts/record_reference_bags.sh`, `amr/scripts/hardware_info/project.py`; bis J6 anpassen.

### 4.2 Umstellung ohne Parallelbetrieb (2026-12-20, E-J6)

Entscheidung Jan am 20.12.2026: nur noch Jazzy. Der Parallelbetrieb aus Abschnitt 4 entfaellt; die Jazzy-Dateien aus J0 ersetzen die Humble-Dateien, statt neben ihnen zu stehen. Letzter Humble-Stand im Git-Verlauf: Commit `b45ada5`. Die Schritte J1 bis J3 (ohne Hardware) laufen weiter als Nachweis; J4 und J5 bleiben freigabepflichtig, sind aber keine Voraussetzung mehr fuer den Wechsel im Repository, sondern fuer den Betrieb.

| Vorher (J0, parallel) | Nachher (nur Jazzy) |
| --- | --- |
| `Dockerfile` (Humble), `Dockerfile.jazzy` | `Dockerfile` = Jazzy |
| `docker-compose.yml` (Humble), `docker-compose.jazzy.yml` | `docker-compose.yml`: Image `amr-ros2-jazzy:latest`, Container weiter `amr_ros2`, Volumes `jazzy_build`, `jazzy_install`, `jazzy_log` (die Humble-Volumes `ros2_*` enthalten Python-3.10-Artefakte) |
| `docker-compose.dev.yml` (Humble), `docker-compose.dev-jazzy.yml` | `docker-compose.dev.yml`: Projekt `amr-dev`, Container `amr_ros2_dev`, `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, Volumes `dev_jazzy_*` |
| `stack_env.sh`, `AMR_STACK` in `run.sh` und `verify.sh` | entfernt; `run.sh` und `verify.sh` fest auf Jazzy |
| `nav2_params.yaml` (Humble), `nav2_params_jazzy.yaml` | `nav2_params.yaml` = Jazzy-Fassung (N1–N5, `enable_stamped_cmd_vel: false`) |
| `nav2_jazzy.launch.py` | umbenannt in `nav2_navigation.launch.py` |
| Weiche `ROS_DISTRO` in `full_stack.launch.py` | entfernt; immer `rplidar_composition` und `nav2_navigation.launch.py` |
| `platformio.ini`: Umgebungen `*_jazzy` als Patch auf dem Pi | `board_microros_distro = jazzy` direkt in `drive_node` und `sensor_node`; keine Zusatzumgebungen, Patch `wp-j-j0-platformio.patch` entfaellt |
| `ruff.toml` `py310`, `mypy.ini` 3.10 | `py312` bzw. 3.12; ruff-Korrekturen UP041 (`asyncio.TimeoutError` -> `TimeoutError`) und UP017 (`datetime.UTC`) |
| CI `can-dbc-check.yml` Python 3.11 | Python 3.12 |

Ergebnisse J1–J3 am 2026-12-20 (Pi, ohne Hardware; Image-Bau und Pruefungen in einer Kopie des Arbeitsstands unter `~/jazzy-umstellung/`, Protokolle unter `~/wartung-2026-12/jazzy-*`):

| Pruefung | Ergebnis |
| --- | --- |
| Image | `amr-ros2-jazzy:latest` = `4d362f8bcb0a`, 6,0 GB, Bau ca. 13 min; micro-ROS-Agent `81c801d`, micro_ros_msgs `b1ef852` |
| `verify.sh` | 14 PASS, 2 WARN, 0 FAIL (wie Humble); `my_bot` 31 Programme |
| J1-1 Parameter | `progress_checker_plugins: ['progress_checker']`, `nav2_navfn_planner::NavfnPlanner`, `behavior_plugins: [spin, backup, drive_on_heading, wait]`, `enable_stamped_cmd_vel: false` in `controller_server`, `behavior_server`, `velocity_smoother`; BT-XML aus `$(find-pkg-share)` aufgeloest; `plugin_lib_names` leer |
| Nav2-Hochlauf | alle sieben Lifecycle-Knoten `active` (statische TF-Kette `map`–`odom`–`base_link`–`laser`); Hinweis `bt_navigator`: "Error_code parameters were not set", Standardwerte, kein Fehler |
| J1-2 Topic-Graph | `/nav_cmd_vel`: genau ein Publisher `velocity_smoother`, Typ `geometry_msgs/msg/Twist`; kein `/cmd_vel` und kein `/cmd_vel_smoothed` aus Nav2 (N9 wirksam) |
| SLAM Toolbox | **neuer Bruch N10:** 2.8.5 ist ein Lifecycle-Knoten und bleibt als einfacher `Node` `unconfigured`; `full_stack.launch.py` startet ihn jetzt als `LifecycleNode` mit Konfigurieren und Aktivieren (wie `online_async_launch.py`); danach `active` |
| J1-3 Python | Python 3.12.3 aus `/opt/amr_venv`; NumPy 1.26.4 aus dem System; cv_bridge Hin- und Rueckwandlung; die Startskripte (`#!/usr/bin/python3`) sehen die venv-Pakete; google-genai 3.12.0: `Client`, `GenerateContentConfig`, `ThinkingConfig`, `Part.from_bytes` wie im Code genutzt vorhanden (kein API-Aufruf, RJ5 offen) |
| J1-4 openwakeword | `hey_jarvis_v0.1` laedt mit `inference_framework="onnx"` ohne `tflite-runtime`, Vorhersage auf Stille 0,0; `pip check` meldet nur die fehlende `tflite-runtime` |
| J1-5 Isolation | dev-Container mit `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`: Topic innen sichtbar, aus einem Container im Host-Netz mit Domain 42 nicht (RJ8 erledigt) |
| RJ6 Aufnahmen | `ros2 bag info` und `ros2 bag play` der Humble-Probeaufnahmen gehen; `bag_check` bricht ab: `sensor_msgs/Range` hat unter Jazzy das Feld `variance` (Fast-CDR-Fehler). Uebrige Nachrichten der Knoten unveraendert (Vergleich der `.msg`-Dateien von `sensor_msgs`, `nav_msgs`, `geometry_msgs`, `std_msgs`; bei `BatteryState` nur neue Konstanten) |
| Firmware J2 | beide Knoten bauen mit `jazzy` (Werte in `docs/update_strategy.md`, Schicht 4); Range-Nachricht mit `variance` (globale Variable, 0 = unbekannt) |

Folge aus RJ6 fuer die Sicherheit: Mit Humble-Firmware und Jazzy-Agent ist `/range/front` nicht lesbar, der Ultraschall-Stopp der Sicherheitslogik fiele aus. Den Stack erst nach dem Flashen beider Knoten mit der Jazzy-Firmware starten (J4, erledigt am 20.12.2026, Abschnitt 4.3).

Rueckweg nach E-J6: Git-Stand `b45ada5` auschecken, Image `amr-ros2-humble:latest` aus diesem Stand neu bauen (das Image `0cac5ef5bf59` ist seit dem 20.12.2026 abends geloescht) und mit der damaligen `docker-compose.yml` starten und die Humble-Firmware flashen (freigabepflichtig). Die zuletzt geflashte Humble-Firmware liegt auf dem Pi unter `~/wartung-2026-12/build-nachher-pi/` (sha256 Drive-Node `19aa9a35…`, Sensor-Node `4c6a8b05…`).

### 4.3 Ergebnisse J2 (Flash) und J4 (2026-12-20)

Vorbereitung ohne Hardware: Betriebsklon `~/amr-projekt` auf dem Pi per `git pull --ff-only` auf `549e732`. Die Testkopie `~/jazzy-umstellung/` ist geloescht; ihre lokalen Dateien (Datenblaetter unter `hardware/`) liegen unveraendert auf dem Entwicklungsrechner, die J1-Pruefskripte unter `~/wartung-2026-12/j1-skripte/`.

**J2, Build und Flash** (Freigabe Jan, aufgebockt). Die Humble-`libmicroros` in `.pio/libdeps/<env>/micro_ros_platformio/` beider Knoten wurde durch das Archiv `~/wartung-2026-12/libmicroros-jazzy-20261220/` ersetzt (sha256 geprueft, Header mit Feld `variance` in `sensor_msgs/Range`). Build auf dem Pi aus dem penv, danach Upload mit `-e <env>` auf `/dev/amr_drive` bzw. `/dev/amr_sensor`; Protokolle `jazzy-firmware-build-pi.log` und `flash-jazzy-20261220.log`.

| Knoten | `firmware.bin` (Pi-Build) | Flash / RAM | Mac-Build | Upload |
| --- | --- | --- | --- | --- |
| Drive-Node | 363 776 B, sha256 `de16a9db…` | 10,9 % / 15,4 % | 363 968 B, `1cfb30c1…` | SUCCESS, Hash verified |
| Sensor-Node | 399 536 B, sha256 `a1c9c38b…` | 11,9 % / 19,3 % | 399 792 B, `2e216db0…` | SUCCESS, Hash verified |

Pi- und Mac-Build unterscheiden sich nur durch die eingebetteten Quellpfade (5 bzw. 7 Pfade, auf dem Pi kuerzer); Quellstand und micro-ROS-Bibliothek sind gleich.

**J4, Stack ohne Fahrbewegung** (Freigabe Jan, aufgebockt). Container `amr_ros2` aus `amr-ros2-jazzy:latest` neu erzeugt (Volumes `jazzy_*`), `colcon build --packages-select my_bot`. DTR/RTS-Reset beider Knoten, direkt danach `full_stack.launch.py use_dashboard:=True use_rviz:=False` (SLAM, Nav2, Cliff-Safety nach Voreinstellung), Vite-Server der Benutzeroberflaeche. Beide micro-ROS-Sitzungen nach ca. 11 s bzw. 12 s, SLAM Toolbox und alle Nav2-Lifecycle-Knoten aktiv. Im Launch-Protokoll nur zwei Warnungen: Cliff erkannt (aufgebockt, erwartet) und `bt_navigator` mit Standard-Fehlercodes (wie J1). Snapshot `baseline_snapshot --mode ros --duration 120 --name j4jazzy20261220` (Pi: `~/amr_bags/j4jazzy20261220/`):

| Topic | K0 Lauf A (Hz) | F2, Humble (Hz) | J4, Jazzy (Hz) | Mindestwert |
| --- | --- | --- | --- | --- |
| `/imu` | 38,07 | 39,84 | 37,02 | >= 20 (NFA-04) |
| `/odom` | 19,85 | 19,99 | 19,94 | >= 10 (NFA-03) |
| `/scan` | 7,51 | 7,63 | 7,41 | >= 5 (NFA-02) |
| `/range/front` | 9,06 | 8,66 | 8,85 | >= 7,0 |
| `/cliff` | 15,86 | 16,37 | 15,46 | >= 15,0 |
| `/battery` | 2,00 | 2,01 | 1,99 | – |
| `/map` | 1,99 | 2,00 | 2,00 | – |
| `/tf` | 39,77 | 39,99 | 39,80 | – |

- TF-Kanten wie K0 und F2: `base_link`–`laser`, `base_link`–`ultrasonic_link`, `map`–`odom`, `odom`–`base_link`. Alle Topics aus F2 sind vorhanden; insgesamt 121 Topics, weil Nav2 und die Benutzeroberflaeche mitliefen.
- `/range/front` ist unter Jazzy lesbar (Feld `variance` = 0, vier Abonnenten); damit ist der Bruch aus RJ6 fuer den Betrieb behoben.
- Ohne Fahrbefehl: `/cmd_vel` (Ausgang der Sicherheitslogik, 19,9 Hz) und die Geschwindigkeit in `/odom` sind null.
- `/cliff` liegt mit 15,46 Hz knapp ueber der Regressionsgrenze von 15,0 Hz, `/imu` 2,8 % unter K0. Beides erfuellt die Schwellen; in den naechsten Messungen beobachten.

**J5 zurueckgestellt** (Entscheidung Jan, 20.12.2026): Fahrversuche und weitere Tests warten, Vorrang hat das Update von Pi 5 und AMR.

## 5 Aufwand, Risiken, Abbruchkriterien

### 5.1 Aufwand *(Vorschlag)*

| Schritt | Aufwand |
| --- | --- |
| J0 | 1 Arbeitstag |
| J1 | 2–3 Arbeitstage (Nav2-Parameter, Sprachschnittstelle) |
| J2 | 0,5 Arbeitstage |
| J3 | 0,5 Arbeitstage (Image-Bau ca. 20 min) |
| J4 | 1 Arbeitstag |
| J5 | 2–3 Arbeitstage |
| J6 | 1 Arbeitstag |
| Summe | ca. 8–10 Arbeitstage, verteilt auf mindestens drei Wochen wegen der Freigaben |

### 5.2 Risiken

| Nr. | Risiko | Wirkung | Massnahme |
| --- | --- | --- | --- |
| RJ1 | Nav2-Hochlauf scheitert an fehlenden Parametern neuer Lifecycle-Knoten (N6) | Navigation nicht startbar | in J1 ohne Hardware klaeren; eigene Launch-Datei als Ausweg |
| RJ2 | Scanrate des RPLIDAR aendert sich (`scan_frequency` wirkungslos, aelterer Treiber) | NFA-02, SLAM-Qualitaet | Rate in J4 messen; Upstream-Treiber als Ausweg |
| RJ3 | micro-ROS jazzy ueberschreitet Flash/RAM oder baut nicht mit `espressif32@6.13.0` | Firmware-Wechsel blockiert | J2 vor jeder Hardwarearbeit |
| RJ4 | openwakeword unter Python 3.12 nicht lauffaehig | Wake-Word-Modus fehlt | `--no-deps`-Weg; sonst Sprachsteuerung ohne Wake-Word bis zu einem Ersatz |
| RJ5 | google-genai 3.x aendert API | Szenenanalyse, Gemini-STT | Aufruftest in J1 mit Schluessel aus der Umgebung |
| RJ6 | Referenzaufnahmen (rosbag2 aus Humble) unter Jazzy nicht abspielbar | J1 ohne Datengrundlage | vor J1 mit einer Aufnahme pruefen; sonst J1 nur mit Hochlauftest |
| RJ7 | WP-J liegt vor P-CAN2-B (E-J2): zwischen Teil A und Teil B wechseln Plattform und Controller | Vorher-Nachher-Vergleich mit zwei geaenderten Groessen | Brueckenmessung Profil A1 (`s_a_vorher.sh`, 600 s) auf dem MCP2515 vor und nach WP-J; Teil B vergleicht gegen die letzte Brueckenmessung |
| RJ8 | Discovery-Verhalten aendert sich (abgekuendigte Variable) | Isolation der Wiedergabe nicht mehr gegeben | Isolation in J1 nachweisen, bevor eine Aufnahme abgespielt wird |

### 5.3 Abbruchkriterien

- AJ1: Ein Paket aus Abschnitt 2 ist fuer Jazzy arm64 nicht installierbar und nicht aus Source baubar.
- AJ2: Die Firmware eines Knotens baut unter `jazzy` nicht oder ueberschreitet Flash oder RAM.
- AJ3: In J4 oder J5 liegt eine Rate oder ein Kapitel-6-Wert ausserhalb der K0-Toleranz, und die Ursache ist nicht innerhalb von J4/J5 behebbar. Dann Rueckweg, Befund dokumentieren.
- AJ4: Ein optionales Teilsystem (Sprachschnittstelle, Vision) laeuft nicht. Kein Abbruch des Gesamtwechsels; das Teilsystem bleibt bis zur Behebung abgeschaltet, Entscheidung durch Jan.
- AJ5: Eine Sicherheitsfunktion (Cliff-Stopp, Ultraschall < 100 mm, Failsafe 500 ms, CAN-Direktpfad) zeigt in J4/J5 eine Abweichung. Sofort Rueckweg.

## 6 Entscheidungen und offene Fragen

| ID | Frage | Optionen | Empfehlung | Entscheidung (Jan, 2026-12-20) |
| --- | --- | --- | --- | --- |
| E-J1 | Zieldistribution | (a) Jazzy; (b) Lyrical | (a): alle Pakete fuer arm64 vorhanden, `Twist` bleibt Standard; Lyrical ohne `rplidar_ros`-Release (Abschnitt 1) | (a) Jazzy |
| E-J2 | Zeitfenster | (a) vor K3; (b) nach P-CAN2-B und S-A nachher, vor Mai 2027; (c) nach Mai 2027 | (b): Vorher-Nachher-Messungen laufen auf demselben Stack; Supportende wird eingehalten | (a) vor K3; Folge: Brueckenmessungen nach RJ7 |
| E-J3 | Python-Pakete im Container | (a) `pip --break-system-packages`; (b) venv mit `--system-site-packages` | offen; (a) ist naeher am heutigen Dockerfile | (b) venv mit `--system-site-packages` (Abschnitt 3.5) |
| E-J4 | `collision_monitor` und `docking_server` aus `navigation_launch.py` | (a) konfigurieren; (b) eigene Launch-Datei ohne diese Knoten | (b) fuer WP-J; (a) als vierter Stopp-Pfad ist eine Architekturentscheidung ausserhalb von WP-J | (b) eigene Launch-Datei; gilt auch fuer `route_server` |
| E-J5 | Middleware | (a) Fast DDS wie heute; (b) Cyclone DDS | (a): nur eine geaenderte Groesse | (a) Fast DDS |
| E-J6 | Parallelbetrieb bis J6 | (a) beibehalten; (b) sofort nur Jazzy | – | (b) nur noch Jazzy, Umstellung des Repositorys am 2026-12-20 (Abschnitt 4.2) |

Folge aus E-J2 fuer die Messreihe P-CAN2: Teil A lief mit Kernel 6.12.62, Image vom 03.04.2026 und Firmware vom 03.04.2026. Vor Teil B wechseln Kernel (19.12.2026), Image (19.12.2026), Firmware-Build (micro-ROS-Bibliothek, Quelltext unveraendert) und mit WP-J die Plattform. Damit Teil B den Controllertausch allein bewertet, laeuft Profil A1 als Brueckenmessung auf dem MCP2515 nach dem Flashen der Humble-Firmware vom 19.12.2026 und erneut nach WP-J (`validation/P-CAN2/P-CAN2-B.md`).

Offene Fragen:

1. Aendern sich Parameter der SLAM Toolbox zwischen 2.6.10 und 2.8.5 (`mapper_params_online_async.yaml`)? Im Probelauf J1 pruefen.
2. Wie verhaelt sich der micro-ROS-Agent (Zweig `jazzy`, Source-Build) beim Wiederverbinden? Heute braucht ein Verbindungsverlust einen Power-Cycle des ESP32.
3. Ist der rclpy-Fehler beim Beenden mit Strg-C (Befund Image 19.12.2026) unter Jazzy noch vorhanden? Ursache unter Humble: Die Signalhandler von rclpy schliessen den Kontext vor dem `finally`-Block; der Stopp-Befehl auf `/cmd_vel` scheiterte. Fuer `dashboard_bridge` und `aruco_docking` behoben (Commit `665a3c3`); unter Jazzy in J1 erneut pruefen. Stand 20.12.2026 (Beenden nach J4, Protokoll `~/wartung-2026-12/j4-stopp.log`): weiter vorhanden in `cliff_safety_node` (`RCLError: rcl_shutdown already called`, Exit-Code 1); `odom_to_tf` endet mit KeyboardInterrupt-Traceback; `controller_server` beendet sich weder auf SIGINT noch auf SIGTERM und wird nach 15 s per SIGKILL beendet. Der Firmware-Stopp nach 500 ms ohne `/cmd_vel` bleibt davon unberuehrt.
4. Wo laufen die Firmware-Builds fuer Messungen: Pi (penv) oder Mac? Fuer WP-J beide wie in Schicht 4, Vergleich der Groessen. Stand 20.12.2026: Mit demselben `libmicroros`-Archiv unterscheiden sich beide Builds nur durch eingebettete Quellpfade (Abschnitt 4.3); geflasht ist der Pi-Build.

## 7 Liefergegenstaende

- Diffs: `amr/docker/Dockerfile.jazzy`, `amr/docker/docker-compose.jazzy.yml`, Jazzy-Variante der dev-Compose-Datei, `nav2_params.yaml` (bzw. Jazzy-Kopie bis J6), `full_stack.launch.py` (rplidar, ggf. Nav2-Launch), `platformio.ini` beider Knoten
- Protokoll je Schritt mit Image-Id, Basis-Digest, Paketstand (`dpkg-query`, `pip freeze`), Firmware-Groessen und sha256
- Messprotokoll J4/J5 gegen `planung/baseline_k0_referenzwerte.md` (Lauf A) und Kapitel 6
- Doku-Nachtrag (J6)

## 8 Quellen

Alle Abrufe am 2026-12-20. docs.ros.org und ros.org lehnten den automatisierten Abruf ab; gelesen wurden deshalb die Quelltexte derselben Dokumente in den offiziellen Repositorien.

| Kuerzel | Quelle | Verwendung |
| --- | --- | --- |
| Q1 | ROS 2 Documentation, "Distributions" (`source/Releases.rst`, Zweig `rolling`), https://github.com/ros2/ros2_documentation/blob/rolling/source/Releases.rst; gerendert https://docs.ros.org/en/rolling/Releases.html | Veroeffentlichung und Supportende Humble, Jazzy, Kilted, Lyrical; Kommunikation ueber Distributionen |
| Q2 | REP 2000, "ROS 2 Releases and Target Platforms", Abschnitt Jazzy Jalisco, https://github.com/ros-infrastructure/rep/blob/master/rep-2000.rst; gerendert https://www.ros.org/reps/rep-2000.html | Zielplattformen, Tier, Python, NumPy, OpenCV, Middleware |
| Q3 | ROS 2 Documentation, Release Notes Iron Irwini, Abschnitt Discovery (`source/Releases/Release-Iron-Irwini.rst`), https://github.com/ros2/ros2_documentation/blob/rolling/source/Releases/Release-Iron-Irwini.rst | Abkuendigung `ROS_LOCALHOST_ONLY`, Werte `ROS_AUTOMATIC_DISCOVERY_RANGE` |
| Q4 | ROS 2 Documentation, "Improved Dynamic Discovery", https://github.com/ros2/ros2_documentation/blob/rolling/source/Developer-Tools/Launch/Improved-Dynamic-Discovery.rst | Discovery-Variablen |
| Q5 | ROS-2-Paketarchiv, Index `dists/{noble,jammy,resolute}/main/binary-arm64/Packages.gz`, http://packages.ros.org/ros2/ubuntu/ (Release-Datei `noble` vom 30.11.2026) | Paketverfuegbarkeit und Versionen arm64 |
| Q6 | Ubuntu-Archiv fuer arm64, Indizes `noble`, `noble-updates` (`main`, `universe`) und Release-Dateien `noble`, `resolute`, http://ports.ubuntu.com/ubuntu-ports/dists/ | Python 3.12.3, NumPy 1.26.4, OpenCV 4.6.0; Ubuntu 24.04 = `noble`, 26.04 = `resolute` |
| Q7 | Ubuntu-Paketsuche, Dateiliste `libpython3.12-stdlib` (noble, arm64), https://packages.ubuntu.com/noble/arm64/libpython3.12-stdlib/filelist | `EXTERNALLY-MANAGED` (PEP 668) |
| Q8 | Nav2 Documentation, Migrationsleitfaeden Galactic to Humble, Humble to Iron, Iron to Jazzy, Jazzy to Kilted, https://github.com/ros-navigation/docs.nav2.org/tree/rolling/docs/configuration_and_development/migration_guides | Parameterbrueche N1–N5, N8; `enable_stamped_cmd_vel` |
| Q9 | navigation2, Zweig `jazzy` (Version 1.3.14) und `humble`: `nav2_bringup/launch/navigation_launch.py`, `nav2_collision_monitor/src/collision_monitor_node.cpp`; Release-Tag `release/jazzy/nav2_bringup/1.3.14-1` in https://github.com/ros2-gbp/navigation2-release. Fuer J0 zusaetzlich am Tag `1.3.14`: `nav2_bringup/params/nav2_params.yaml`, `nav2_velocity_smoother/src/velocity_smoother.cpp`, `nav2_behaviors/src/behavior_server.cpp`, `nav2_bt_navigator/src/bt_navigator.cpp`, `nav2_controller/src/controller_server.cpp` | Lifecycle-Knoten, Remapping, Pflichtparameter `polygons`; Topicnamen des Smoothers, Standard-Verhalten, `plugin_lib_names` (J0) |
| Q10 | rosdistro, `jazzy/`, `humble/`, `lyrical/distribution.yaml`, https://github.com/ros/rosdistro | Release-Staende `rplidar_ros` |
| Q11 | rplidar_ros-release, Tags `release/jazzy/rplidar_ros/2.1.0-4` und `release/humble/rplidar_ros/2.1.4-1` (`CMakeLists.txt`, `src/rplidar_node.cpp`), https://github.com/ros2-gbp/rplidar_ros-release | Programmname, Parameter |
| Q12 | vision_opencv-release, Tag `release/jazzy/cv_bridge/4.1.0-1` (`package.xml`), https://github.com/ros2-gbp/vision_opencv-release | Abhaengigkeit von `python3-numpy`, `python3-opencv` |
| Q13 | micro_ros_platformio, `README.md` und `microros_utils/repositories.py`, Zweig `main` und Commit `cfee17f`, https://github.com/micro-ROS/micro_ros_platformio | unterstuetzte Werte `board_microros_distro` |
| Q14 | micro-ROS-Agent und micro_ros_msgs, Zweiglisten, https://github.com/micro-ROS/micro-ROS-Agent/branches und https://github.com/micro-ROS/micro_ros_msgs/branches | Zweig `jazzy` |
| Q15 | PyPI JSON-API, `https://pypi.org/pypi/<paket>/json` fuer google-genai, onnxruntime, websockets, python-can, faster-whisper, ctranslate2, openwakeword, tflite-runtime, gTTS, pyusb | Versionen, `requires_python`, Wheels, `requires_dist` |
| Q16 | Docker Hub, `library/ros` Tag `jazzy-ros-base`, https://hub.docker.com/_/ros; Digest des Multi-Arch-Index ueber die Registry-API `registry-1.docker.io/v2/library/ros/manifests/jazzy-ros-base` (20.12.2026: `sha256:72ddfbf0…`; zum Abgleich `humble-ros-base`: `sha256:c9216ad3…`, gleich dem Image vom 19.12.2026) | Basisimage, Architekturen, Digest (J0) |

Nicht aus Quellen, sondern Vorschlag dieses Dokuments: Schrittfolge J0–J6, Aufwand, Risiken und Abbruchkriterien, Empfehlungen in Abschnitt 6, `enable_stamped_cmd_vel: false` ausdruecklich zu setzen.
