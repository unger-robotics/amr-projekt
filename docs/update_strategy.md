---
title: Update-Strategie
description: Vorgehen fuer System-, Docker- und Firmware-Updates des AMR ohne Bruch der validierten Funktionskette.
---

# AMR - Update-Strategie

**Leitfrage:** Wie laesst sich das AMR-System aktuell halten, ohne die validierte Funktionskette (ESP32-S3 → Pi5 ROS 2 → Hailo-8L) zu brechen?

## Annahmen und Randbedingungen

- Das System laeuft auf Debian 13 (trixie), seit dem 9. August 2025 die stabile Debian-Version. Paketquellen sind `trixie`, `trixie-updates` und `trixie-security` von Debian sowie das Raspberry-Pi-Archiv, das Kernel und Firmware liefert. Stand 19.12.2026: Debian 13.8, Kernel `6.18.65+rpt-rpi-2712` (Reihe 6.18 LTS; bis 19.12.2026: `6.12.62+rpt-rpi-2712`), `v4l2loopback-dkms` 0.15.3, HailoRT 4.23.0; Kernel-, Header- und Hailo-Pakete sowie `v4l2loopback-dkms` sind per `apt-mark hold` gesperrt (Schicht 1 und 2), der Vorgaengerkernel 6.12.62 bleibt als Rueckfall installiert und gesperrt. Punkt-Releases und Sicherheitsupdates kommen trotzdem regelmaessig; das Risiko liegt vor allem bei Kernel, Overlays und Hailo-Treiber.
- ROS 2 Jazzy laeuft containerisiert (Docker), was es teilweise vom Host-System entkoppelt. Seit 20.12.2026 nur noch Jazzy: Image `amr-ros2-jazzy:latest`, Basis `ros:jazzy-ros-base` per Digest `sha256:72ddfbf0…` (Arbeitspaket WP-J, Abschnitt 4.2). Bis dahin Humble: Image `amr-ros2-humble:latest` (Id `0cac5ef5bf59`, am 20.12.2026 geloescht; Rueckweg nur per Neubau ab Commit `b45ada5`), Basis `ros:humble-ros-base` mit Digest `sha256:c9216ad3…`.
- Die Messwerte aus Kapitel 6 (Lateraldrift 2,1 cm, Heading Error 0,06° etc.) sind die Referenzbasis — jedes Update muss gegen diese Werte validiert werden.
- Der Kernel ist ein RPi-spezifischer Build mit Custom-Overlays (imx296, mcp2515-can0, hifiberry-dac), die bei Kernel-Updates brechen koennen.

## Risikobewertung der Komponenten

Die Abhaengigkeiten im Stack lassen sich in drei Risikokategorien einteilen:

**Hohes Risiko** (kann validierte Messwerte oder Hardwarezugriff brechen): Kernel-Updates betreffen direkt die Device-Tree-Overlays fuer CAN-Bus (mcp2515), Kamera (imx296) und Audio (hifiberry-dac). Ein neuer Kernel kann dazu fuehren, dass `/dev/can0`, die CSI-Kamera oder der HifiBerry-DAC nicht mehr erkannt werden. Ebenso kritisch ist HailoRT — Version 4.23.0 ist an den PCIe-Treiber im aktuellen Kernel gebunden. Ein Versionssprung erfordert, dass Kernel-Modul und Userspace-Library synchron bleiben. Python-Major-Updates (3.13 → 3.14) koennen OpenCV, NumPy und python3-hailort ueber ABI-Inkompatibilitaeten brechen.

**Mittleres Risiko** (kann Toolchain oder Workflow stoeren): Docker-Engine-Updates sind grundsaetzlich abwaertskompatibel, aber ein Major-Sprung kann das ROS-2-Image invalidieren. PlatformIO und die ESP32-Toolchain koennen bei Updates die `platformio.ini`-Konfiguration oder den Espressif-Framework-Build brechen. Die v4l2loopback-DKMS-Module werden bei Kernel-Updates neu kompiliert — wenn der Header-Match fehlt, faellt die Kamera-Bridge aus. Der Hailo-Treiber `hailo_pci` wird dagegen nicht automatisch neu gebaut (Schicht 2).

**Niedriges Risiko** (isoliert, unabhaengig vom Kernstack): Userspace-Tools wie `rpicam-apps`, Git, rsync und reine Python-Pakete innerhalb von virtualenvs.

## Strategie: Vier-Schichten-Update-Modell

Die Grundidee: Je tiefer die Schicht, desto seltener und kontrollierter wird aktualisiert.

### Schicht 1 — Kernel + Firmware (Freeze, manueller Trigger)

Neue Kernel-Pakete kommen ueber das Raspberry-Pi-Archiv regelmaessig und werden mit `apt upgrade` ohne Rueckfrage eingespielt. Die Empfehlung ist, den Kernel zu pinnen und nur gezielt zu aktualisieren:

```bash
# Aktuellen Kernel pinnen (apt hold) — Debian Trixie auf Pi 5
sudo apt-mark hold \
  linux-image-$(uname -r) \
  linux-image-rpi-2712 \
  linux-image-rpi-v8 \
  linux-headers-$(uname -r) \
  linux-headers-rpi-2712 \
  linux-headers-rpi-v8 \
  linux-headers-6.18.65+rpt-rpi-v8 \
  linux-headers-6.18.65+rpt-common-rpi \
  linux-image-6.18.65+rpt-rpi-v8
# $(uname -r) = 6.18.65+rpt-rpi-2712. Die Pakete des Vorgaengerkernels
# (linux-*-6.12.62+rpt-*) bleiben gesperrt und installiert.

# Status pruefen
apt-mark showhold

# Alte Kernel-Pakete entfernen
sudo apt autoremove
```

Ein Kernel-Update erfolgt nur, wenn ein konkreter Grund vorliegt (Sicherheitsluecke, neuer Treiber). Dann: auf einem separaten SD-Karten-Image testen, alle Overlays pruefen (`dtoverlay -l`), CAN-Bus-Frames senden/empfangen, Kamerabild verifizieren, Hailo-Inferenz laufen lassen.

**Kernel-Update 19.12.2026 (6.12.62 → 6.18.65).** 6.18 ist wie 6.12 eine Longterm-Reihe (LTS); fuer beide nennt kernel.org als voraussichtliches Supportende Dezember 2028 (kernel.org, Releases, abgerufen am 19.12.2026). Der Raspberry-Pi-Build folgt den Upstream-Punktversionen mit Abstand (19.12.2026: Archiv 6.18.65, kernel.org 6.18.69). Anlass: Seit `raspberrypi-sys-mods` 1:20260914 ist `/dev/vcio` nur noch fuer root zugaenglich; `vcgencmd` braucht fuer normale Benutzer `/dev/vcio_gencmd`, das es erst ab Kernel 6.18 gibt. Reihenfolge: zuerst `v4l2loopback-dkms` 0.15.3 auf dem alten Kernel (0.15.0 laesst sich fuer 6.18 nicht bauen), dann Kernel und Headers, dann `hailo_pci` von Hand bauen (Schicht 2), erst danach Neustart. Passive Pruefung vorher/nachher ohne Unterschied: `vcgencmd get_throttled` laeuft jetzt ohne `sudo`; `can0` ERROR-ACTIVE mit unveraendertem Bit-Timing; Kamera-Bridge mit Bild; Hailo-Kurztest 28 FPS; `verify.sh` 14 PASS, 2 WARN, 0 FAIL; CAN-Baseline (`baseline_snapshot --mode can`, 120 s) 23 157 Frames bei 0,53 % Verlust, innerhalb der Referenzwerte aus `planung/baseline_k0_referenzwerte.md`.

Gepinnte Kernel-Pakete:

| Paket | Version |
|---|---|
| `linux-image-6.18.65+rpt-rpi-2712` | Laufender Kernel |
| `linux-image-6.18.65+rpt-rpi-v8` | v8-Variante |
| `linux-image-rpi-2712` | Meta-Paket |
| `linux-image-rpi-v8` | Meta-Paket der v8-Variante (Sperre fehlte bis 19.12.2026, siehe unten) |
| `linux-headers-*` (5 Pakete) | Passende Headers: 6.18.65 fuer rpi-2712, rpi-v8 und common sowie die Meta-Pakete |
| `linux-*-6.12.62+rpt-*` (5 Pakete) | Vorgaengerkernel mit Headers, Rueckfall |

`apt upgrade` ueberspringt diese Pakete. Zum Entsperren bei Bedarf: `sudo apt-mark unhold <paket>`.

**Beide Meta-Pakete sperren.** Am 18.12.2026 war `linux-image-rpi-v8` nicht gesperrt; ein `apt full-upgrade` installierte darueber `linux-image-6.18.65+rpt-rpi-v8`. Der Pi 5 startet zwar `kernel_2712.img` (weiter 6.12.62), der Kernel-Hook `/etc/kernel/postinst.d/z50-raspi-firmware` schrieb aber `kernel8.img`, `bcm2712-rpi-5-b.dtb` und alle Overlays aus 6.18.65 auf die Bootpartition. Seitdem laeuft der Kernel 6.12.62 mit dem Device Tree aus 6.18.65. Die vier genutzten Overlays (imx296, mcp2515-can0, hifiberry-dac, vc4-kms-v3d) sind in beiden Staenden identisch. Folgerung: Die Bootpartition gehoert zum zuletzt installierten Kernelpaket, gleich welcher Variante.

### Schicht 2 — Systemnahe Pakete (monatlich, selektiv)

HailoRT, v4l2loopback und Python-Systempakete bilden die zweite Schicht. Diese werden nicht per `apt upgrade` pauschal aktualisiert, sondern einzeln:

```bash
# HailoRT und v4l2loopback pinnen
sudo apt-mark hold \
  hailort \
  hailort-pcie-driver \
  python3-hailort \
  v4l2loopback-dkms

# Status pruefen
apt-mark showhold

# Gezielte Einzelupdates mit Dry-Run (vor tatsaechlichem Update)
sudo apt update
sudo apt install --dry-run python3-hailort python3-opencv

# Wenn Dry-Run OK → ohne --dry-run ausfuehren
```

Gepinnte Versionen:

| Paket | Version |
|---|---|
| `hailort` | 4.23.0 |
| `hailort-pcie-driver` | 4.23.0 |
| `python3-hailort` | 4.23.0-1 |
| `v4l2loopback-dkms` | 0.15.3-1~bpo13+1 (Raspberry-Pi-Archiv, seit 19.12.2026; Debian trixie fuehrt nur 0.15.0-2, das sich fuer Kernel 6.18 nicht bauen laesst) |

**Hailo-Treiber nach jedem Kernel-Update neu bauen.** `hailo_pci` steht nicht unter DKMS. Die postinst-Routine von `hailort-pcie-driver` versucht `make install_dkms`, faellt bei einem Fehler auf `make install` zurueck und legt das Modul unter `/lib/modules/<kernel>/kernel/drivers/misc/` ab. Ein neuer Kernel bringt kein `hailo_pci` mit; ohne Neubau fehlt nach dem Neustart `/dev/hailo0`. Vor dem Neustart in den neuen Kernel:

```bash
KVER=<neue Version>+rpt-rpi-2712          # z. B. aus ls /lib/modules
cd /usr/src/hailort-pcie-driver/linux/pcie
sudo make all kernelver=$KVER
sudo make install kernelver=$KVER
sudo depmod $KVER                         # make install ueberspringt depmod (System.map fehlt)
modinfo -k $KVER -F version hailo_pci     # erwartet: 4.23.0
```

`make install_dkms` ruft vorher `make uninstall` auf und entfernt damit auch das Modul des laufenden Kernels; deshalb nicht verwenden. Bekannter Befund: `hailo_pci` 4.23.0 ruft `find_vma()` ohne `mmap_read_lock` auf und schreibt bei Inferenz Kernel-Warnungen (`cut here`) ins Journal; Vergleichswert: je 26 Warnungen bei 20 s `hailortcli run yolov8s.hef` unter Kernel 6.12.62 und 6.18.65; das Kernel-Update hat den Befund weder ausgeloest noch verstaerkt.

### Schicht 3 — Docker / ROS 2 (quartalsweise oder bei Bedarf)

Der ROS-2-Container (Jazzy) ist die am besten isolierte Komponente. Updates erfolgen durch Rebuild des Docker-Images. Wichtig: Das aktuelle Image taggen, bevor ein neues gebaut wird:

```bash
# Aktuelles Image sichern (nur ein zweiter Name, kein zusaetzlicher Speicher)
docker tag amr-ros2-jazzy:latest amr-ros2-jazzy:backup-$(date +%Y%m%d)

# Paketstand vorher festhalten (ohne Stack); pip-Pakete liegen in /opt/amr_venv
docker run --rm --entrypoint bash amr-ros2-jazzy:latest \
  -c "dpkg-query -W 'ros-jazzy-*'" > image-vorher-dpkg.txt
docker run --rm --entrypoint bash amr-ros2-jazzy:latest \
  -c "pip freeze" > image-vorher-pip.txt

# Neues Image bauen (nur docker-compose.yml; docker-compose.dev.yml auf dem Pi nie bauen)
cd ~/amr-projekt/amr/docker
docker compose build --no-cache --pull
./run.sh colcon build --packages-select my_bot --symlink-install
./verify.sh

# Validierung (Stackstart nach Freigabe, Aufbau aufgebockt, ohne Fahrbewegung)
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=False use_dashboard:=False
./run.sh ros2 run my_bot baseline_snapshot --mode ros --duration 120 --name <name>
# Raten gegen planung/baseline_k0_referenzwerte.md (Lauf A);
# Nav2, Docking, Dashboard und Fahrversuche gegen Kapitel 6 je nach eigener Freigabe

# Bei Regression: Rollback
docker tag amr-ros2-jazzy:backup-YYYYMMDD amr-ros2-jazzy:latest
./run.sh colcon build --packages-select my_bot --symlink-install
```

**Neubau 19.12.2026.** Neues Image `0cac5ef5bf59` (4,4 GB), Basis `ros:humble-ros-base@sha256:c9216ad3…`; Sicherung `amr-ros2-humble:backup-20261219` = `3a18a09abc72` (gebaut 03.04.2026; nach dem Wechsel auf Jazzy am 20.12.2026 geloescht, Rueckweg ist `amr-ros2-humble:latest`). 142 ROS-Pakete mit neuer Version, durchweg Punktversionen des Humble-Stands (z. B. `rmw_fastrtps_cpp` 6.2.10 → 6.2.11); Nav2 1.1.20, SLAM Toolbox 2.6.10, rplidar_ros 2.1.4 unveraendert. Pins eingehalten: NumPy 1.26.4, openwakeword 0.6.0, `cv_bridge` importierbar. Einziger Major-Sprung: google-genai 1.70 → 2.33; geprueft ist nur der Import, kein API-Aufruf. `verify.sh` wie vorher 14 PASS, 2 WARN, 0 FAIL. Stack ohne Nav2, aufgebockt, 120 s passiv: alle Raten innerhalb der K0-Toleranz (u. a. `/odom` 20,0 Hz, `/imu` 38,2 Hz, `/scan` 7,63 Hz, `/tf` 40,0 Hz). Nicht geprueft: Nav2, Docking, Dashboard, Sprachschnittstelle, Fahrversuche.

**Grenze der Humble-Plattform (Anlass fuer WP-J).** ROS 2 Humble erreicht im Mai 2027 das Supportende, Jazzy wird bis Mai 2029 unterstuetzt. Python 3.10 im Container haelt mehrere Pakete schon heute auf aelteren Staenden (google-genai, onnxruntime, websockets und python-can verlangen in ihrer neuesten Version Python 3.11 oder neuer). Der Wechsel ist als Wartungspaket WP-J geplant: `docs/plan/arbeitspaket-jazzy-migration.md`; er betrifft Image und Firmware beider Knoten gemeinsam.

### Schicht 4 — Toolchain / Entwicklungsumgebung (bei Bedarf)

PlatformIO und die ESP32-Toolchain werden nur aktualisiert, wenn ein Firmware-Feature es erfordert. Stand 19.12.2026, auf Mac und Pi gleich:

| Komponente | Stand | Festgelegt in |
|---|---|---|
| PlatformIO Core | 6.2.0 | Installation im penv (`~/.platformio/penv`) mit fester Version |
| Platform `espressif32` | 6.13.0 (Arduino-Core 2.0.17, GCC 8.4.0) | `platform = espressif32@6.13.0` in beiden `platformio.ini` |
| `micro_ros_platformio` | Commit `cfee17f` | `lib_deps = https://github.com/micro-ROS/micro_ros_platformio#cfee17f` |
| micro-ROS-Distribution | `jazzy` (bis 20.12.2026 `humble`) | `board_microros_distro = jazzy` |
| Adafruit-Bibliotheken | exakte Versionen, auch die transitiven (GFX, NeoPixel, SSD1306) | `lib_deps` |

Weitere installierte Plattformversionen (Mac: 7.1.2 und 9.0.0) bleiben liegen, werden durch die feste Angabe aber nicht mehr verwendet.

**Builds nur aus dem penv.** `micro_ros_platformio` installiert seine Python-Werkzeuge (u. a. colcon, catkin-pkg, empy) in das Python, mit dem PlatformIO laeuft, ruft CMake aber fest mit `~/.platformio/penv/bin/python` auf. Ein PlatformIO aus pipx oder aus dem System-Python scheitert deshalb beim micro-ROS-Build. Auf dem Pi zeigen `~/.local/bin/pio` und `~/.local/bin/platformio` auf das penv.

**micro-ROS-Quellen festhalten.** Der Commit-Pin legt nur das Build-Werkzeug fest. Die micro-ROS-Quellen (rcl, rclc, rmw u. a.) holt es beim ersten Build per `git clone -b <distro>` (seit 20.12.2026 `jazzy`) in ihrem jeweils neuesten Stand und baut danach nicht neu, solange `libmicroros/` existiert. Reproduzierbar wird der Build deshalb ueber ein Archiv der fertigen Bibliothek je Knoten mit Manifest der Quell-Commits und sha256 (Stand 19.12.2026, lokal auf dem Pi). Zum Wiederherstellen das Archiv nach `.pio/libdeps/<env>/micro_ros_platformio/` entpacken; ein Kontrollbuild damit war bitgleich. Beim Wechsel der Distribution vorher `pio run -e <env> -t clean_microros` ausfuehren: Das Werkzeug baut sonst die vorhandene Bibliothek nicht neu und zieht den neuen Zweig per `git pull` in die alten Klone.

**Build 19.12.2026, geflasht 20.12.2026.** Gegenueber dem Build vom 03.04.2026 je Knoten +400 B Flash und +8 B RAM, nur aus neueren Humble-Staenden von rcl/rmw. Am 20.12.2026 auf beide Knoten geflasht (aufgebockt, Hash-Pruefung bestanden, ohne Neubau, sha256 von `firmware.bin` unveraendert). Stackpruefung danach ohne Nav2 und ohne Fahrbewegung (`baseline_snapshot --mode ros`, 120 s): gleiche 25 Topics und 4 TF-Kanten wie mit der alten Firmware, Raten unveraendert (`/odom` 20,0 Hz, `/imu` 39,8 Hz, `/scan` 7,6 Hz). Fahrversuche gegen Kapitel 6 stehen aus.

**Build 20.12.2026 (jazzy), geflasht 20.12.2026.** `board_microros_distro = jazzy`, sonst unveraendert (`espressif32@6.13.0`, `micro_ros_platformio#cfee17f`); Build auf dem Mac nach `clean_microros`, alle 28 micro-ROS-Quellen auf Zweig `jazzy` (Micro-CDR und Micro-XRCE-DDS-Client auf `ros2`). `firmware.bin`: Drive-Node 363 968 B (Humble 349 088 B, +14,9 kB), Sensor-Node 399 792 B (Humble 373 840 B, +26,0 kB); Belegung Flash 10,9 % bzw. 12,0 %, RAM 15,4 % bzw. 19,3 %. Bibliotheksarchiv mit Manifest und sha256 auf dem Pi unter `~/wartung-2026-12/libmicroros-jazzy-20261220/`. Mit diesem Archiv auf dem Pi gebaut und am 20.12.2026 auf beide Knoten geflasht (aufgebockt, Hash-Pruefung bestanden); der Pi-Build weicht vom Mac-Build nur durch eingebettete Quellpfade ab. Stackpruefung J4 mit SLAM und Nav2 ohne Fahrbewegung: Raten im Rahmen von K0 Lauf A (`/odom` 19,9 Hz, `/imu` 37,0 Hz, `/scan` 7,4 Hz, `/range/front` 8,9 Hz). Werte und Pruefsummen im Arbeitspaket WP-J, Abschnitt 4.3; Fahrversuche gegen Kapitel 6 stehen aus.

**Build 20.12.2026 abends (Zeitabgleich), geflasht 20.12.2026.** Gleiche Toolchain und Bibliothek wie der Jazzy-Build, neu ist nur der periodische `rmw_uros_sync_session` alle 10 s in `loop()` beider Knoten (`docs/firmware.md`). Auf dem Pi gebaut und auf beide Knoten geflasht (aufgebockt, Hash-Pruefung bestanden); Flash- und RAM-Belegung wie zuvor (10,9 % / 15,4 % bzw. 12,0 % / 19,3 %). Wirkung: Zeitversatz zwischen ESP32 und Pi ueber 24 min konstant bei -4 bis -7 ms statt wachsend (J4: 49 ms nach 17 min).

**Build 25.12.2026 (100-Hz-Firmware), geflasht 25.12.2026.** Drive-Node 4.2.0 und Sensor-Node 3.2.0 (`d8dfd09`, in `main` mit `85657f0`), gleiche Toolchain. Auf dem Mac gebaut und auf beide Knoten geflasht (aufgebockt, `Hash of data verified`): `firmware.bin` Drive-Node 366 944 B, Sensor-Node 404 944 B. Beide Knoten nur zusammen tauschen, weil der Drive-Node den Batteriestatus jetzt laufend erwartet. Dauerlauf ueber 600 s mit SLAM und Nav2: `/imu` 48,9 Hz, `/odom` 19,7 Hz, `/range/front` 10,0 Hz. Abnahme und Stoppzeiten: `planung/testanleitung_pr1_100hz.md`. Fahrversuche auf dem Boden stehen aus.

```bash
# PlatformIO Core mit fester Version (nicht `pio upgrade`: holt immer die neueste Version)
~/.platformio/penv/bin/python -m pip install "platformio==<version>"

# Plattform in fester Version installieren; danach platformio.ini beider Knoten anpassen
PATH="$HOME/.platformio/penv/bin:$PATH" pio pkg install -g -p espressif32@<version>

# Validierung: beide Knoten bauen, ohne Upload
cd ~/amr-projekt/amr/mcu_firmware/drive_node && PATH="$HOME/.platformio/penv/bin:$PATH" pio run -e drive_node
cd ~/amr-projekt/amr/mcu_firmware/sensor_node && PATH="$HOME/.platformio/penv/bin:$PATH" pio run -e sensor_node

# Flash- und RAM-Belegung sowie sha256 von firmware.bin gegen den vorigen Build vergleichen
```

Ein neuer Plattform- oder micro-ROS-Stand ist ein Firmware-Wechsel: erst bauen und vergleichen, dann nach eigener Freigabe flashen und gegen die Kapitel-6-Referenzwerte testen. Der Wechsel der micro-ROS-Distribution nach `jazzy` gehoert zum Arbeitspaket WP-J (Build 20.12.2026 siehe unten).

## Backup-Strategie (Voraussetzung fuer jedes Update)

Vor jedem Update aus Schicht 1 oder 2 entstehen zwei Sicherungen:

| Sicherung | Inhalt | Zweck |
|---|---|---|
| Kartenabbild (`.img.gz`) | ganze SD-Karte: Bootpartition (FAT32), Systempartition (ext4), Partitionstabelle | Rueckfallebene: Karte vollstaendig in den Zustand vor dem Update zurueckversetzen |
| Dateiarchiv (`.tar.gz`) | Dateisystem des laufenden Pi mit Besitzern, Rechten, ACLs und erweiterten Attributen | einzelne Dateien und Verzeichnisse zurueckholen |

Die fruehere Anleitung mit `rsync` auf den Mac und Rueckschreiben aus einem Docker-Container ist ersetzt. Sie verlor Besitzer und Rechte, weil der Mac als normaler Benutzer empfing, und APFS unterscheidet standardmaessig nicht zwischen Gross- und Kleinschreibung: Linux-Dateien, die sich nur darin unterscheiden, ueberschrieben sich gegenseitig. Docker Desktop auf dem Mac sieht ausserdem keine macOS-Geraete wie `/dev/disk4s2`, und die Bootpartition wurde nicht zurueckgeschrieben.

**Stand 19.12.2026:** Die Wiederherstellung aus dem Kartenabbild ist noch nicht erprobt. Bis zu einem erfolgreichen Probelauf gilt sie als ungepruefte Rueckfallebene. Die Originalkarte bleibt nach einem fehlgeschlagenen Update moeglichst unveraendert; das Abbild wird bevorzugt auf eine zweite Karte geschrieben.

**Ohne Kartenabbild:** Fuer das Kernel-Update 6.12.62 → 6.18 (Dezember 2026) wurde bewusst nur das Dateiarchiv angelegt. Das genuegt, solange der alte Kernel installiert bleibt (Pakete gesperrt, kein `autoremove`): Startet der neue Kernel nicht, fuehrt der Abschnitt „Kernel-Rueckweg ohne Kartenabbild“ in wenigen Minuten zurueck. Gegen einen Totalschaden (defekte Karte, zerstoertes Dateisystem) schuetzt nur das Kartenabbild; ohne Abbild muss ein frisches Raspberry Pi OS aufgesetzt, das Archiv auf einem laufenden Linux-System zurueckgespielt und das Docker-Image neu gebaut werden.

### Kartenabbild erstellen (Mac, Pi ausgeschaltet)

Das Abbild entsteht offline, damit beide Partitionen einen konsistenten Stand haben.

```bash
# Auf dem Pi: herunterfahren, dann Karte entnehmen und in den Kartenleser des Mac stecken
sudo poweroff

# Auf dem Mac: Karte bestimmen. Nur externe Datentraeger anzeigen lassen
diskutil list external physical
N=4   # Nummer der SD-Karte aus der Ausgabe eintragen, nie die interne Platte

# Pruefen: Name, Groesse und Anschluss muessen zur SD-Karte passen
diskutil info /dev/disk$N | grep -E 'Device / Media Name|Disk Size|Protocol|Device Location'

# Automatisch eingehaengte Bootpartition aushaengen und Abbild lesen
# (rdisk statt disk: ungepufferter Zugriff, deutlich schneller; Fortschritt mit Ctrl+T)
diskutil unmountDisk /dev/disk$N
STAND=$(date +%Y%m%d)
mkdir -p ~/amr-backup
sudo dd if=/dev/rdisk$N bs=4m | gzip -1 > ~/amr-backup/amr-sd-$STAND.img.gz

# Kartengroesse in Byte und Pruefsumme festhalten, Archiv testen
diskutil info -plist /dev/disk$N | plutil -extract TotalSize raw - > ~/amr-backup/amr-sd-$STAND.size
shasum -a 256 ~/amr-backup/amr-sd-$STAND.img.gz > ~/amr-backup/amr-sd-$STAND.img.gz.sha256
gzip -t ~/amr-backup/amr-sd-$STAND.img.gz && echo "Abbild lesbar"

diskutil eject /dev/disk$N
```

Danach die Karte wieder in den Pi stecken und starten. Das Abbild ist so gross wie die Karte (unkomprimiert); freier Speicher auf der Karte komprimiert nur dann gut, wenn er nie beschrieben wurde.

### Dateiarchiv erstellen (Pi im Betrieb)

`tar` laeuft auf dem Pi mit Root-Rechten und behaelt Besitzer als numerische IDs. Die Daten gehen per SSH als Strom auf den Mac; dort entsteht nur eine Archivdatei, deshalb spielen Dateisystem und Benutzer des Mac keine Rolle.

```bash
# tmux-Session starten (SSH-sicher)
sudo apt install -y tmux && tmux new -s backup

STAND=$(date +%Y%m%d)
sudo tar -C / --create --numeric-owner --acls --xattrs --sparse \
  --anchored \
  --exclude='./dev/*' --exclude='./proc/*' --exclude='./sys/*' --exclude='./run/*' \
  --exclude='./tmp/*' --exclude='./mnt/*' --exclude='./media/*' --exclude='./lost+found' \
  --exclude='./var/cache/*' --exclude='./var/tmp/*' --exclude='./var/log/*' \
  --exclude='./var/lib/docker/*' --exclude='./var/lib/containerd/*' \
  --exclude='./home/pi/.cache/*' --exclude='./home/pi/.local/share/Trash/*' \
  --exclude='./home/*.img' \
  --no-anchored \
  --exclude='.pio' --exclude='.venv' --exclude='__pycache__' \
  --exclude='node_modules' --exclude='.docker' --exclude='.platformio' \
  --exclude='.claude.json.tmp.*' --exclude='.vscode-server' --exclude='.hailo' \
  --exclude='amr-projekt-backup.git' --exclude='embedded_projekt' --exclude='selection-panel' \
  -f - . \
  | gzip -1 \
  | ssh <user>@<backup-host> "mkdir -p ~/amr-backup && cat > ~/amr-backup/amr-rootfs-$STAND.tar.gz"
```

Hinweise zum Befehl:

- `--anchored` gilt fuer die folgenden Muster bis `--no-anchored`: `./proc/*` trifft nur `/proc`, nicht etwa `/usr/lib/.../proc`. Die Muster nach `--no-anchored` treffen den Namen an jeder Stelle.
- `/boot/firmware` ist eine eigene Partition und wird mitgesichert, weil der Befehl kein `--one-file-system` setzt.
- `./home/*.img` schliesst Abbilddateien unter `/home` in jeder Tiefe aus. Bis 19.12.2026 stand dort `--exclude='*.img'` ohne Anker; das traf auch `kernel_2712.img` und `kernel8.img` auf der Bootpartition. Archive aus dieser Zeit enthalten den Kernel trotzdem als `./boot/vmlinuz-<version>` (inhaltsgleich mit `kernel_2712.img`, per `sha256sum` geprueft).
- Docker-Images und Build-Volumes (`/var/lib/docker`, `/var/lib/containerd`; Stand 19.12.2026 rund 20 GB unter `/var/lib/containerd`) fehlen im Archiv; sie lassen sich neu bauen (Schicht 3) und sind im Kartenabbild enthalten.
- `ssh` laeuft ohne `sudo` als Benutzer `pi` und nutzt dessen Schluessel; nur `tar` braucht Root-Rechte.
- Meldungen wie `socket ignored` oder `file changed as we read it` sind im laufenden Betrieb normal; `tar` endet dann mit Code 1. Massgeblich ist, dass `gzip` und `ssh` mit 0 enden (`echo ${PIPESTATUS[@]}` direkt nach dem Befehl).

tmux-Session trennen: `Ctrl+B`, dann `D`. Wieder verbinden: `tmux attach -t backup`.

Archiv auf dem Mac pruefen (vorhandene Staende anzeigen, dann einen waehlen):

```bash
ls -lh ~/amr-backup/
STAND=JJJJMMTT   # gewaehlten Stand eintragen
gzip -t ~/amr-backup/amr-rootfs-$STAND.tar.gz && echo "Archiv lesbar"
shasum -a 256 ~/amr-backup/amr-rootfs-$STAND.tar.gz > ~/amr-backup/amr-rootfs-$STAND.tar.gz.sha256
tar -tzf ~/amr-backup/amr-rootfs-$STAND.tar.gz \
  | grep -E 'home/pi/amr-projekt/$|boot/firmware/(config.txt|initramfs_2712)$|boot/vmlinuz-'
```

### Kernel-Rueckweg ohne Kartenabbild (Mac)

Startet der Pi nach einem Kernel-Update nicht mehr, laesst sich der alte Kernel ueber die Bootpartition (FAT32, auf dem Mac beschreibbar) zurueckholen. Voraussetzung: Die Pakete des alten Kernels sind noch installiert, seine Module liegen also weiter unter `/lib/modules/<alte Version>`, ebenso das dafuer gebaute `hailo_pci` und `v4l2loopback`.

```bash
STAND=JJJJMMTT                     # Stand des Archivs vor dem Update
KVER=6.12.62+rpt-rpi-2712          # Kernel vor dem Update (hier: Update vom 19.12.2026)
mkdir -p ~/amr-backup/boot-firmware-$STAND && cd ~/amr-backup/boot-firmware-$STAND
tar -xzf ~/amr-backup/amr-rootfs-$STAND.tar.gz \
  ./boot/firmware ./boot/vmlinuz-$KVER ./boot/initrd.img-$KVER

# Pi herunterfahren, Karte in den Mac; die Bootpartition erscheint als /Volumes/bootfs
cp -X boot/vmlinuz-$KVER    /Volumes/bootfs/kernel_2712.img
cp -X boot/initrd.img-$KVER /Volumes/bootfs/initramfs_2712
# Device Tree und Overlays des alten Stands nur bei Bedarf (Kamera, CAN oder Audio fehlen):
# cp -X boot/firmware/bcm2712-rpi-5-b.dtb /Volumes/bootfs/ && cp -X boot/firmware/overlays/*.dtbo /Volumes/bootfs/overlays/
diskutil eject /Volumes/bootfs
```

`cp -X` laesst die erweiterten Attribute des Mac weg und verhindert `._`-Dateien auf der Bootpartition. Nach dem Start `uname -r` pruefen. Jede weitere Installation eines Kernelpakets schreibt den neuesten Kernel wieder nach `kernel_2712.img`; vor dem naechsten `apt`-Lauf deshalb entscheiden, ob der neue Kernel gesperrt oder entfernt wird.

### Einzelne Dateien zurueckholen (Pi)

Zurueckgeschrieben wird auf dem Pi, nicht auf dem Mac, damit Besitzer und Rechte erhalten bleiben. Zuerst in ein Pruefverzeichnis auspacken, dann gezielt kopieren:

```bash
STAND=JJJJMMTT
mkdir -p ~/restore
ssh <user>@<backup-host> "cat ~/amr-backup/amr-rootfs-$STAND.tar.gz" \
  | sudo tar -xzpf - --numeric-owner -C ~/restore ./etc/udev/rules.d
```

### Karte aus dem Abbild wiederherstellen (Mac)

```bash
ls -lh ~/amr-backup/*.img.gz
STAND=JJJJMMTT   # gewaehlten Stand eintragen

# 1. Abbild unveraendert?
cd ~/amr-backup && shasum -a 256 -c amr-sd-$STAND.img.gz.sha256

# 2. Zielkarte bestimmen und pruefen (siehe oben)
diskutil list external physical
N=4   # Nummer der Zielkarte
diskutil info /dev/disk$N | grep -E 'Device / Media Name|Disk Size|Protocol|Device Location'

# 3. Zielkarte mindestens so gross wie die gesicherte Karte?
ZIEL=$(diskutil info -plist /dev/disk$N | plutil -extract TotalSize raw -)
QUELLE=$(cat ~/amr-backup/amr-sd-$STAND.size)
if [ "$ZIEL" -ge "$QUELLE" ]; then echo "Groesse passt"; else echo "Zielkarte zu klein: abbrechen"; fi

# 4. Schreiben (ueberschreibt die ganze Zielkarte), danach auswerfen
diskutil unmountDisk /dev/disk$N
gunzip -c ~/amr-backup/amr-sd-$STAND.img.gz | sudo dd of=/dev/rdisk$N bs=4m
sync
diskutil eject /dev/disk$N
```

Karten gleicher Nenngroesse unterscheiden sich in der genauen Kapazitaet. Ist die Zielkarte kleiner, bricht `dd` am Ende ab und die Systempartition ist unvollstaendig; deshalb Schritt 3 nie ueberspringen.

### Nach der Wiederherstellung pruefen (Pi)

```bash
cat /etc/debian_version && uname -r     # Stand vor dem Update?
apt-mark showhold                      # Holds aus Schicht 1 und 2 vorhanden?
findmnt / /boot/firmware               # beide Partitionen eingehaengt?
cd ~/amr-projekt && git status --short && git log -1 --oneline
cd ~/amr-projekt/amr/docker && ./verify.sh
```

Erst danach Teilsysteme in Betrieb nehmen; Aktorik- und Fahrtests nur nach Freigabe.
