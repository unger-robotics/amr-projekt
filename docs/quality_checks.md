---
description: >-
  Statische Qualitaetspruefungen fuer Python, C++, TypeScript
  via pre-commit und CI.
robots: noindex, nofollow
---

# Qualitaetssicherung

## Zweck

Sammlung aller statischen und halbautomatischen Pruefungen fuer Python, C++, TypeScript und allgemeine Dateihygiene.

## Ausfuehrung

Alle Pruefungen auf einmal:

```bash
pre-commit run --all-files
```

Installation (einmalig):

```bash
pip3 install pre-commit
pre-commit install
```

## Lokal pruefen mit make

Das `Makefile` im Projektstamm buendelt Pruefungen und Tests fuer Python, C und C++. Es braucht weder Roboter noch ROS 2 und flasht nichts.

```bash
make check SRC=amr/scripts/launch_guard.py   # eine Datei pruefen
make all                                     # alles pruefen und testen
make test FALL=Battery                       # nur passende Testfaelle, in allen Sprachen
```

| Befehl | Wirkung |
|---|---|
| `make` | Uebersicht aller Befehle |
| `make check` | ruff, mypy, clang-format, clang-tidy, Vergleich des erzeugten C-Codes mit der DBC, C und C++ uebersetzen |
| `make test` | pytest und GoogleTest |
| `make python`, `make c`, `make cpp` | nur eine Sprache pruefen und testen |
| `make test-c17`, `test-c23`, `test-cpp17`, `test-cpp20` | nur ein Sprachstandard (die Firmware nutzt C++17) |
| `make asan` | C- und C++-Tests mit AddressSanitizer und UndefinedBehaviorSanitizer |
| `make coverage` | Zeilenabdeckung mit HTML-Berichten in `build/lokal/coverage`; einzeln mit `coverage-python`, `coverage-c`, `coverage-cpp`. C und C++ nur auf dem Mac (Werkzeuge von Xcode) |
| `make tidy` | clang-tidy mit Fehlerregeln, Abbruch bei Befund; `make tidy ALLE=1` listet auch die Stilhinweise nach `.clang-tidy`, ohne Abbruch |
| `make test-linux` | Tests zu `launch_guard` im Jazzy-Container; auf dem Mac ueberspringt `make test` sie |
| `make clean` | `build/lokal` loeschen |

Die Ziele laufen gleichzeitig. Ohne Fehler erscheint eine Zeile je Testdatei, sonst die ganze Ausgabe. Voraussetzung auf dem Mac: `.venv` nach `requirements-dev.txt` und `brew install cmake googletest llvm`.

## Pre-commit Hooks (11 Hooks)

| # | Hook | Quelle | Aufgabe |
|---|---|---|---|
| 1 | `ruff` | astral-sh/ruff-pre-commit v0.9.10 | Python-Linting (pycodestyle, Pyflakes, isort, pyupgrade, bugbear, comprehensions, simplify, McCabe) |
| 2 | `ruff-format` | astral-sh/ruff-pre-commit v0.9.10 | Python-Formatierungspruefung (`--check`) |
| 3 | `mypy` | pre-commit/mirrors-mypy v2.4.1 | Python Type-Checking (moderater Modus) |
| 4 | `clang-format` | pre-commit/mirrors-clang-format v23.1.8 | C++-Formatierung (`--dry-run --Werror`) |
| 5 | `eslint-dashboard` | lokal | TypeScript-Linting fuer Dashboard (`npm run lint`) |
| 6 | `trailing-whitespace` | pre-commit/pre-commit-hooks v5.0.0 | Entfernt nachgestellte Leerzeichen |
| 7 | `end-of-file-fixer` | pre-commit/pre-commit-hooks v5.0.0 | Stellt Zeilenende am Dateiende sicher |
| 8 | `check-yaml` | pre-commit/pre-commit-hooks v5.0.0 | YAML-Syntax (`--allow-multiple-documents`) |
| 9 | `check-added-large-files` | pre-commit/pre-commit-hooks v5.0.0 | Warnt bei Dateien > 500 kB |
| 10 | `check-merge-conflict` | pre-commit/pre-commit-hooks v5.0.0 | Erkennt Merge-Konfliktmarker |
| 11 | `check-symlinks` | pre-commit/pre-commit-hooks v5.0.0 | Prueft defekte Symlinks |

## Ruff-Konfiguration (ruff.toml)

- **Zielversion:** Python 3.12 (Container-Skripte, ROS 2 Jazzy; bis 20.12.2026 Python 3.10 unter Humble). Host-Only-Skripte wie `host_hailo_runner.py` laufen unter Python 3.13 (Debian Trixie).
- **Zeilenlaenge:** 100
- **Regelsets:** E/W (pycodestyle), F (Pyflakes), I (isort), UP (pyupgrade), B (bugbear), C4 (comprehensions), SIM (simplify), C90 (McCabe)
- **McCabe max-complexity:** 15
- **Ignoriert:** E501 (Zeilenlaenge vom Formatter), E741 (mehrdeutige Variablennamen), SIM108 (Ternary), B008 (Funktionsaufruf in Default-Argument)
- **Ausgeschlossene Verzeichnisse:** `my_bot/my_bot` (Symlink-Verzeichnis), `.venv`, `.pio`, `node_modules`, `dashboard`, `build`, `install`, `log`, `suche`, `sources`, `projektarbeit`
- **Per-file-ignores:** C901-Ausnahmen fuer `dashboard_bridge.py`, `hailo_inference_node.py`, `host_hailo_runner.py`, `hardware_info.py`, `hardware_info/*.py`, `scripts/md_to_html_converter.py`; F401 fuer Import-Fallback-Pattern (`dashboard_bridge.py`, `gemini_semantic_node.py`, `hailo_inference_node.py`, `host_hailo_runner.py`); SIM115 fuer `serial_latency_logger.py`; E501 fuer Launch-Dateien und `setup.py`
- **Format:** Double quotes, Space indent

## mypy-Konfiguration (mypy.ini)

- **Python-Version:** 3.12
- **Gepruefte Dateien:** `amr/scripts/`, `scripts/`, `odom_to_tf.py`
- **Modus:** Moderat (< 10% Type-Hints vorhanden)
  - `disallow_untyped_defs = false`
  - `check_untyped_defs = true`
  - `warn_no_return = true`
  - `warn_redundant_casts = true`
  - `warn_unused_ignores = true`
  - `warn_unreachable = true`
  - `no_implicit_optional = true`
  - `namespace_packages = true`
  - `ignore_missing_imports = true` (global)
- **ignore_missing_imports:** Zusaetzlich per-Modul aktiviert fuer alle ROS2-Pakete (rclpy, geometry_msgs, nav_msgs, sensor_msgs, std_msgs, tf2_ros, launch, launch_ros), cv_bridge, OpenCV, numpy, websockets, google, hailort, matplotlib

## clang-format (.clang-format)

- **Basis-Stil:** LLVM
- **Standard:** C++17
- **Einrueckung:** 4 Spaces (kein Tab)
- **Zeilenlaenge:** 100
- **Klammern:** Attach (K&R-Stil)
- **Namespace-Einrueckung:** None
- **Pointer-Ausrichtung:** Right (`int *p`)
- **SortIncludes:** Never (Reihenfolge beibehalten, Arduino.h-Makro-Konflikte vermeiden)
- **Kurzformen:** Nur Inline-Funktionen einzeilig erlaubt
- **Geltungsbereich:** `drive_node/src/*.cpp`, `drive_node/include/*.hpp`, `sensor_node/src/*.cpp`, `sensor_node/include/*.hpp`

## Manuelle Einzelpruefungen

```bash
# Python
ruff check amr/
ruff format --check amr/
mypy --config-file mypy.ini

# C++
clang-format --dry-run --Werror \
    amr/mcu_firmware/drive_node/src/*.cpp \
    amr/mcu_firmware/drive_node/include/*.hpp \
    amr/mcu_firmware/sensor_node/src/*.cpp \
    amr/mcu_firmware/sensor_node/include/*.hpp \
    amr/mcu_firmware/common/*.hpp

# TypeScript (Dashboard), Unterschale haelt das Arbeitsverzeichnis im Projektstamm
(cd dashboard && npx tsc --noEmit)
(cd dashboard && npm run lint)

# Host-Tests ohne Hardware
.venv/bin/python -m pytest tests/
```

## Automatisierte Tests (pytest)

Die Tests laufen auf dem Host ohne Hardware (`.venv/bin/python -m pytest tests/`):

| Datei | Gegenstand |
|---|---|
| `tests/test_can_dbc_check.py` | T-09: Konsistenz der CAN-Signaldatenbank `hardware/can-bus/amr_vehicle.dbc` (Kennungen, Laengen, Bitlagen, Skalierungen, Zykluszeiten) |
| `tests/test_bag_check.py` | ROS-freie Statistik- und Launch-Funktionen von `amr/scripts/bag_check.py` mit synthetischen Daten |
| `tests/test_firmware.py` | Treiber und Schutzfunktionen beider ESP32-S3-Knoten (C++) mit virtueller Uhr und nachgebildeten Controllern fuer I2C, CAN und USB |
| `tests/test_cliff_safety_node.py` | Sperren in `amr/scripts/cliff_safety_node.py`, vor allem veraltete Sensorwerte, fehlendes Navigationsziel und ausgefallener Navigator; dazu das Messprogramm zu T-07 (`amr/scripts/cliff_latency_test.py`) gegen den Sicherheitsknoten und gegen gestoerte Fassungen; `rclpy` durch Attrappen ersetzt |
| `tests/test_launch_guard.py` | Waechter `amr/scripts/launch_guard.py` mit nachgestelltem launch: Reihenfolge beim Beenden (Agenten zuletzt), haengender Knoten, nach SIGHUP schon aufraeumender Knoten, fremder Start, Strg+C; nur unter Linux, sonst uebersprungen |
| `tests/test_verzahnung.py` | Zuordnung von Leitbuch, Anforderungsliste L1 und Phasenplan: Kennungen, Pfade, Projektstand, Versionen, Buchseiten, Umlaute; je Regel eine Negativprobe. Buchseiten nur mit `AMR_FACHBIBLIOTHEK`, Projektstand nicht in einem flachen Klon |
| `tests/test_zeitkette.py` | Zeitkette vom letzten Fahrbefehl bis zum Stillstand (L1 Abschnitt 13.5): Timeouts wie in `config_drive.h` und `ros_topics.hpp`, Rechenregel, Schwellwerte von NFA-18, SIA-12, SIA-17 und SIA-21; je Regel mindestens eine Negativprobe |
| `tests/test_can_bridge.py` | CAN-Bridge `amr/scripts/can_bridge_node.py` gegen die Signaldatenbank: Kennungen, Skalierungen, zu kurze Rahmen, Servobefehl; `rclpy` und der Socket durch Attrappen ersetzt |
| `tests/test_nav_cmd_gap.py` | ROS-freie Auswertung von `amr/scripts/nav_cmd_gap_test.py` (Luecken zwischen Fahrbefehlen aus Nav2) mit synthetischen Daten |

GitHub Actions fuehrt alle Suiten ueber `.github/workflows/can-dbc-check.yml` aus (Workflow "Host-Tests").

## Automatisierte Tests (GoogleTest)

Die C- und C++-Tests in `tests/gtest/` startet `make test` auf dem Host. GitHub Actions fuehrt sie im selben Workflow aus, dazu ASan, UBSan und clang-tidy (`make test-c test-cpp asan tidy`):

| Datei | Gegenstand |
|---|---|
| `can_code_test.cpp` | aus der DBC erzeugter C-Code (`amr_vehicle.c`) gegen von Hand berechnete Rahmen, in C17 und C23 |
| `drive_test.cpp` | gesendete CAN-Rahmen des Drive-Knotens gegen die DBC, PID-Regler, Kinematik, in C++17 und C++20 |
| `sensor_test.cpp` | gesendete CAN-Rahmen des Sensor-Knotens gegen die DBC, in C++17 und C++20 |

Damit ist die CAN-Schnittstelle auf beiden Seiten gegen dieselbe Signaldatenbank geprueft: das Senden in der Firmware (C++) und das Empfangen in der Bridge (`tests/test_can_bridge.py`).

Neue Host-Tests fuer die Firmware entstehen mit GoogleTest: Jeder Testfall ist einzeln waehlbar und meldet erwarteten und tatsaechlichen Wert. Die Pruefprogramme mit `assert` in `tests/firmware/` bleiben bestehen und laufen mit.

## Grenzen

- **clang-tidy:** Prueft die Header der Firmware auf dem Host gegen die Nachbildungen in `tests/firmware/`. `main.cpp` beider Knoten braucht die Xtensa-Toolchain (ESP32) und bleibt ungeprueft.
- **Tests:** Automatisiert sind nur die Host-Tests ohne Hardware (siehe oben). Uebrige ROS-2-Knoten, `main.cpp` beider Firmwares und die Benutzeroberflaeche haben keine Unit-Tests; ihre Validierung erfolgt experimentell ueber ROS2-Testknoten (V-Modell-Phasenplan). Das Lesen einer Aufnahme mit `rosbag2_py` wird im Container mit einer Probeaufnahme geprueft.
