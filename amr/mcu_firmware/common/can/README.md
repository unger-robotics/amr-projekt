# Generierter CAN-Code

Die Dateien `amr_vehicle.h` und `amr_vehicle.c` in diesem Verzeichnis werden aus
der Signaldatenbank erzeugt und **nicht handeditiert**.

- Quelle: `hardware/can-bus/amr_vehicle.dbc`
- Generator: `./scripts/can_generate.sh` (ruft `cantools generate_c_source` auf)
- Pruefung: `tests/test_can_dbc_check.py`, Schritt 5 (T-09) vergleicht das
  eingecheckte Generat mit einem frisch erzeugten Stand

Der Zeitstempel in der Kopfzeile des Generats wird vom Generatorskript entfernt,
damit der Vergleich reproduzierbar ist.

## Verwendung in der Firmware

Die beiden PlatformIO-Projekte `drive_node` (4.2.0) und `sensor_node` (3.2.0)
nutzen diesen Code **nicht**. In Betrieb sind `drive_node/include/twai_can.hpp`
und `sensor_node/include/twai_can.hpp`.

Die generierten Funktionen bilden float32-Signale auf `float`-Strukturfelder ab
und packen sie per `memcpy` in Little-Endian-Bytes. Das entspricht dem heutigen
Verhalten beider Knoten.
