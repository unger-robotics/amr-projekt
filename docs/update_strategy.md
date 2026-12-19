---
title: Update-Strategie
description: Vorgehen fuer System-, Docker- und Firmware-Updates des AMR ohne Bruch der validierten Funktionskette.
---

# AMR - Update-Strategie

**Leitfrage:** Wie laesst sich das AMR-System aktuell halten, ohne die validierte Funktionskette (ESP32-S3 → Pi5 ROS 2 → Hailo-8L) zu brechen?

## Annahmen und Randbedingungen

- Das System laeuft auf Debian 13 (trixie), seit dem 9. August 2025 die stabile Debian-Version. Paketquellen sind `trixie`, `trixie-updates` und `trixie-security` von Debian sowie das Raspberry-Pi-Archiv, das Kernel und Firmware liefert. Stand 19.12.2026: Debian 13.8, Kernel `6.12.62+rpt-rpi-2712`; Kernel-, Header- und Hailo-Pakete sowie `v4l2loopback-dkms` sind per `apt-mark hold` gesperrt (Schicht 1 und 2). Punkt-Releases und Sicherheitsupdates kommen trotzdem regelmaessig; das Risiko liegt vor allem bei Kernel, Overlays und Hailo-Treiber.
- ROS 2 Humble laeuft containerisiert (Docker), was es teilweise vom Host-System entkoppelt.
- Die Messwerte aus Kapitel 6 (Lateraldrift 2,1 cm, Heading Error 0,06° etc.) sind die Referenzbasis — jedes Update muss gegen diese Werte validiert werden.
- Der Kernel ist ein RPi-spezifischer Build mit Custom-Overlays (imx296, mcp2515-can0, hifiberry-dac), die bei Kernel-Updates brechen koennen.

## Risikobewertung der Komponenten

Die Abhaengigkeiten im Stack lassen sich in drei Risikokategorien einteilen:

**Hohes Risiko** (kann validierte Messwerte oder Hardwarezugriff brechen): Kernel-Updates betreffen direkt die Device-Tree-Overlays fuer CAN-Bus (mcp2515), Kamera (imx296) und Audio (hifiberry-dac). Ein neuer Kernel kann dazu fuehren, dass `/dev/can0`, die CSI-Kamera oder der HifiBerry-DAC nicht mehr erkannt werden. Ebenso kritisch ist HailoRT — Version 4.23.0 ist an den PCIe-Treiber im aktuellen Kernel gebunden. Ein Versionssprung erfordert, dass Kernel-Modul und Userspace-Library synchron bleiben. Python-Major-Updates (3.13 → 3.14) koennen OpenCV, NumPy und python3-hailort ueber ABI-Inkompatibilitaeten brechen.

**Mittleres Risiko** (kann Toolchain oder Workflow stoeren): Docker-Engine-Updates sind grundsaetzlich abwaertskompatibel, aber ein Major-Sprung kann das ROS-2-Image invalidieren. PlatformIO und die ESP32-Toolchain koennen bei Updates die `platformio.ini`-Konfiguration oder den Espressif-Framework-Build brechen. Die v4l2loopback-DKMS-Module werden bei Kernel-Updates neu kompiliert — wenn der Header-Match fehlt, faellt die Kamera-Bridge aus.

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
  linux-headers-$(uname -r) \
  linux-headers-rpi-2712 \
  linux-headers-rpi-v8 \
  linux-headers-6.12.62+rpt-rpi-v8 \
  linux-headers-6.12.62+rpt-common-rpi \
  linux-image-6.12.62+rpt-rpi-v8

# Status pruefen
apt-mark showhold

# Alte Kernel-Pakete entfernen
sudo apt autoremove
```

Ein Kernel-Update erfolgt nur, wenn ein konkreter Grund vorliegt (Sicherheitsluecke, neuer Treiber). Dann: auf einem separaten SD-Karten-Image testen, alle Overlays pruefen (`dtoverlay -l`), CAN-Bus-Frames senden/empfangen, Kamerabild verifizieren, Hailo-Inferenz laufen lassen.

Gepinnte Kernel-Pakete:

| Paket | Version |
|---|---|
| `linux-image-6.12.62+rpt-rpi-2712` | Laufender Kernel |
| `linux-image-6.12.62+rpt-rpi-v8` | v8-Variante |
| `linux-image-rpi-2712` | Meta-Paket |
| `linux-headers-*` (4 Pakete) | Passende Headers |

`apt upgrade` ueberspringt diese Pakete. Zum Entsperren bei Bedarf: `sudo apt-mark unhold <paket>`.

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
| `v4l2loopback-dkms` | 0.15.0-2 |

### Schicht 3 — Docker / ROS 2 (quartalsweise oder bei Bedarf)

Der ROS-2-Humble-Container ist die am besten isolierte Komponente. Updates erfolgen durch Rebuild des Docker-Images. Wichtig: Das aktuelle Image taggen, bevor ein neues gebaut wird:

```bash
# Aktuelles Image sichern
# Stand 03.04.2026: amr-ros2-humble:latest, 3.9 GB
docker tag amr-ros2-humble:latest amr-ros2-humble:backup-$(date +%Y%m%d)

# Neues Image bauen
cd ~/amr-projekt/amr/docker
docker compose build --no-cache

# Validierung
./run.sh ros2 launch my_bot full_stack.launch.py use_nav:=false
# Odometrie, SLAM, Sensoren pruefen
# Dann Nav2, Docking, Dashboard testen

# Bei Regression: Rollback
docker tag amr-ros2-humble:backup-YYYYMMDD amr-ros2-humble:latest
```

ROS 2 Humble erreicht EOL im Mai 2027 — ein Migrationspfad zu Jazzy sollte mittelfristig geplant werden, ist aber fuer die Projektarbeit nicht zeitkritisch.

### Schicht 4 — Toolchain / Entwicklungsumgebung (bei Bedarf)

PlatformIO und die ESP32-Toolchain werden nur aktualisiert, wenn ein Firmware-Feature es erfordert. Der aktuelle Stand (PlatformIO 6.1.19, espressif32 @ 6.13.0) ist stabil und fuer den ESP32-S3-Dual-Core-Build validiert.

```bash
# PlatformIO-Update (nur bewusst, nicht automatisch)
pio upgrade                     # PlatformIO Core
pio pkg update -g -p espressif32  # Platform global

# Projekt-Libraries aktualisieren (pro Projekt)
cd ~/amr-projekt/amr/mcu_firmware/drive_node && pio pkg update
cd ~/amr-projekt/amr/mcu_firmware/sensor_node && pio pkg update

# Validierung: beide Nodes kompilieren
cd ~/amr-projekt/amr/mcu_firmware/drive_node && pio run -e drive_node
cd ~/amr-projekt/amr/mcu_firmware/sensor_node && pio run -e sensor_node

# Dann flashen und gegen Kapitel-6-Referenzwerte testen
```

Nach jedem Toolchain-Update: `pio run -e drive_node && pio run -e sensor_node`, dann auf dem ESP32 flashen und gegen die Kapitel-6-Referenzwerte testen.

## Backup-Strategie (Voraussetzung fuer jedes Update)

Vor jedem Update aus Schicht 1 oder 2 entstehen zwei Sicherungen:

| Sicherung | Inhalt | Zweck |
|---|---|---|
| Kartenabbild (`.img.gz`) | ganze SD-Karte: Bootpartition (FAT32), Systempartition (ext4), Partitionstabelle | Rueckfallebene: Karte vollstaendig in den Zustand vor dem Update zurueckversetzen |
| Dateiarchiv (`.tar.gz`) | Dateisystem des laufenden Pi mit Besitzern, Rechten, ACLs und erweiterten Attributen | einzelne Dateien und Verzeichnisse zurueckholen |

Die fruehere Anleitung mit `rsync` auf den Mac und Rueckschreiben aus einem Docker-Container ist ersetzt. Sie verlor Besitzer und Rechte, weil der Mac als normaler Benutzer empfing, und APFS unterscheidet standardmaessig nicht zwischen Gross- und Kleinschreibung: Linux-Dateien, die sich nur darin unterscheiden, ueberschrieben sich gegenseitig. Docker Desktop auf dem Mac sieht ausserdem keine macOS-Geraete wie `/dev/disk4s2`, und die Bootpartition wurde nicht zurueckgeschrieben.

**Stand 19.12.2026:** Die Wiederherstellung aus dem Kartenabbild ist noch nicht erprobt. Bis zu einem erfolgreichen Probelauf gilt sie als ungepruefte Rueckfallebene. Die Originalkarte bleibt nach einem fehlgeschlagenen Update moeglichst unveraendert; das Abbild wird bevorzugt auf eine zweite Karte geschrieben.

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
  --no-anchored \
  --exclude='*.img' --exclude='.pio' --exclude='.venv' --exclude='__pycache__' \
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
- Docker-Images und Build-Volumes (`/var/lib/docker`) fehlen im Archiv; sie lassen sich neu bauen (Schicht 3) und sind im Kartenabbild enthalten.
- `ssh` laeuft ohne `sudo` als Benutzer `pi` und nutzt dessen Schluessel; nur `tar` braucht Root-Rechte.
- Meldungen wie `socket ignored` oder `file changed as we read it` sind im laufenden Betrieb normal.

tmux-Session trennen: `Ctrl+B`, dann `D`. Wieder verbinden: `tmux attach -t backup`.

Archiv auf dem Mac pruefen (vorhandene Staende anzeigen, dann einen waehlen):

```bash
ls -lh ~/amr-backup/
STAND=JJJJMMTT   # gewaehlten Stand eintragen
gzip -t ~/amr-backup/amr-rootfs-$STAND.tar.gz && echo "Archiv lesbar"
tar -tzf ~/amr-backup/amr-rootfs-$STAND.tar.gz | grep -m1 'home/pi/amr-projekt/'
```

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
