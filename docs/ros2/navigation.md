---
title: Navigation (Nav2)
description: Nav2-Stack, Cliff-Safety-Multiplexer und Betriebsmodi.
---

# Navigation (Nav2)

## Nav2-Stack

Der Nav2-Stack (`use_nav:=True`) stellt autonome Zielnavigation bereit:

- **Controller:** Regulated Pure Pursuit (RPP), 20 Hz, desired_linear_vel: 0.15 m/s (Projektwert; Nav2-Default: 0.5 m/s)
- **Planer:** NavFn (Dijkstra), 10 Hz
- **Costmap:** 2D, 0.05 m Aufloesung
- **Haltezeit:** Faellt der Controller aus, wiederholt der `velocity_smoother` den letzten Fahrbefehl hoechstens 0,4 s lang und bremst dann (`velocity_timeout`, Projektwert; Nav2-Default: 1,0 s)
- **Wartezeit des Navigators:** 1000 ms auf die Bestaetigung eines Auftrags (`default_server_timeout`, Projektwert; Nav2-Default: 20 ms)
- **Konfiguration:** `config/nav2_params.yaml`

Zielpunkte koennen ueber RViz2 (`2D Nav Goal`), per Kartenklick in der Benutzeroberflaeche oder programmatisch gesetzt werden.

## Cliff-Safety-Multiplexer

Der `cliff_safety_node` (`use_cliff_safety:=True`) multiplext alle Fahrbefehle:

```
Nav2 velocity_smoother ──→ /nav_cmd_vel ──→ cliff_safety_node ──→ /cmd_vel
Dashboard Joystick ──→ /dashboard_cmd_vel ──→ cliff_safety_node ──→ /cmd_vel
Sensor-Knoten ──→ /cliff ──→ cliff_safety_node (blockiert bei true)
Sensor-Knoten ──→ /range/front ──→ cliff_safety_node (Stopp < 100 mm)
```

### Blockierungslogik

- **Cliff** (`/cliff` = true): Blockiert alle Fahrbefehle, sendet Null-Twist (20 Hz)
- **Ultraschall** (< 100 mm): Blockiert Vorwaertsfahrt, Freigabe erst > 140 mm (Hysterese)
- **Veraltete Sensorwerte** (`/cliff` oder `/range/front` aelter als 0,5 s oder nie empfangen): Blockiert Vorwaertsfahrt, Rueckwaerts und Drehung bleiben frei
- **Kein aktives Navigationsziel:** Sperrt Fahrbefehle aus Nav2. Sie gelten nur, solange `navigate_to_pose` oder `navigate_through_poses` ein Ziel verfolgt. Endet das Ziel waehrend der Fahrt, folgt sofort ein Null-Twist. `/dashboard_cmd_vel` ist nicht betroffen
- **Navigator ausgefallen:** Sperrt Fahrbefehle aus Nav2 und sendet einen Null-Twist, wenn die laufende Rueckmeldung zum Ziel laenger als 0,5 s ausbleibt. `/dashboard_cmd_vel` ist nicht betroffen
- **Not-Halt** (`/emergency_stop` = true): Blockiert alle Fahrbefehle, sendet Null-Twist (20 Hz)
- **Audio-Alarm:** `cliff_alarm` einmalig je Kante

### Remapping

- `dashboard_bridge`: `/cmd_vel` → `/dashboard_cmd_vel` (bei `use_cliff_safety:=True`)
- Nav2: publiziert auf `/nav_cmd_vel`
- Ohne Cliff-Safety: Nav2 und Dashboard publizieren direkt auf `/cmd_vel`

## Betriebsmodi

### Navigation braucht SLAM

Die Karte (`/map`) und die Transformation `map` → `odom` liefert nur `slam_toolbox`. Fuer Zielanfahrten muss `use_slam` deshalb eingeschaltet bleiben (Standard).

### Mit Benutzeroberflaeche

Navigationsziele per Kartenklick setzen. Waehrend der Navigation zeigt ein Overlay den Status und die verbleibende Distanz:

```bash
./run.sh ros2 launch my_bot full_stack.launch.py use_dashboard:=True
```

### Manuelles Fahren

```bash
./run.sh exec ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.1}, angular: {z: 0.0}}" --rate 10
```

Dieser Befehl geht direkt an den Drive-Knoten und umgeht den `cliff_safety_node`. Nur die Stopps in der Firmware wirken noch, der Ultraschall-Stopp nicht. Der Failsafe stoppt die Motoren automatisch nach 500 ms ohne neue Kommandos.
