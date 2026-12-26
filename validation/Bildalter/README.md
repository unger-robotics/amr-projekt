# Pruefung: Bildalter im Hailo-Runner

Der `host_hailo_runner.py` wertet hoechstens 5 Bilder/s aus, die Kamera liefert 15. Bis `60b15ba` las der Runner den Bildstrom nur in diesem Takt: Die uebrigen Bilder stauten sich, und er bekam immer das aelteste. Seit `c53191c` liest ein eigener Thread (`LatestFrame`) laufend mit und behaelt nur das neueste Bild.

**Ergebnis:** Auf dem Pi 5 bestanden. Das Bild war bei der Auswertung hoechstens 0,17 s alt (Median 0,038 s). Mit dem alten Runner wuchs das Alter in 25 s auf 16,6 s. Der neue Runner braucht dafuer 2,3 Prozentpunkte eines Kerns mehr.

## 1 Aufbau

| Feld | Inhalt |
| --- | --- |
| Datum | 26.12.2026, 16:15 |
| Rechner | Raspberry Pi 5, Arbeitskopie auf `c53191c`, OpenCV 4.10.0, HailoRT 4.23.0, Modell `yolov8s.hef` |
| Gestartet | Kamera-Knoten und `dashboard_bridge` im Container, Runner auf dem Host. Keine micro-ROS-Agenten, kein LiDAR, kein Nav2, kein Browser verbunden |
| Ablauf | alter Runner (`60b15ba`), danach neuer Runner (`c53191c`), je 25 s mit echter Inferenz |
| Bildalter | Die Bridge zeichnet die Zeit beim Eintreffen des Kamerabildes als Balkencode ins Bild, der Runner liest sie unmittelbar vor der Vorverarbeitung aus. Alle Marken waren lesbar |
| Rohdaten | `20261226_1615/ergebnis.json` |

## 2 Ergebnis

| Groesse | Grenze | alter Runner | neuer Runner |
| --- | --- | --- | --- |
| Bildalter, Median | – | 8,356 s | **0,038 s** |
| Bildalter, 95 % der Bilder | 0,2 s | 15,827 s | **0,044 s** |
| Bildalter, hoechstens | 0,3 s | 16,628 s | **0,166 s** (erstes Bild, danach 0,045 s) |
| Median der letzten minus der ersten 5 s | 0,05 s | 13,3 s | **0,009 s** |
| Auswertungen | mindestens 4,8/s | 5,0/s | **5,0/s** |
| groesste Pause | 0,5 s | 0,201 s | **0,200 s** |
| Kamerabilder in der Bridge | mindestens 8/s | 15,0/s | 15,0/s |
| `timestamp - capture_time`, Median | – | 38,5 ms | 69,1 ms |
| Rechenzeit Runner, Anteil eines Kerns | – | 9,5 % | 11,8 % |
| Rechenzeit Bridge, Anteil eines Kerns | – | 15,6 % | 15,7 % |
| Auslastung des Pi, alle Kerne | – | 10,7 % | 11,1 % |

Die Grenzen gelten fuer den neuen Runner und standen vor der Messung fest; 0,2 s ist ein Auswertetakt.

- **Kein Stau:** Ausser beim ersten Bild war bei jeder Auswertung das verwendete Bild das neueste, das die Bridge empfangen hatte. Beim alten Runner lagen am Ende 248 neuere Bilder vor.
- **Leichter Anstieg:** Das Alter stieg nach dem ersten Bild von 33 auf 45 ms. Der Auswertetakt (200,07 ms) ist 0,1 ms laenger als drei Kamerabilder (199,97 ms); ueber den Lauf ergibt das rechnerisch 12 ms. Der Versatz ist auf einen Kamerabildabstand (67 ms) begrenzt.
- `timestamp - capture_time` enthaelt beim neuen Runner auch die Wartezeit des Bildes bis zur Auswertung. Die Werte beider Runner sind deshalb nicht vergleichbar.
- Die Unterspannungs- und Drosselanzeige blieb auf 0x0.

## 3 Grenzen

- Je ein Lauf von 25 s.
- Das Bildalter zaehlt ab dem Eintreffen in der Bridge. Der Weg vom Kamera-Knoten dorthin dauerte hoechstens 5 ms; die Zeit vom Sensor bis zum Kamera-Knoten (`rpicam-vid`, `ffmpeg`, v4l2loopback) ist nicht gemessen.
- Ohne SLAM und Nav2. Unter voller Last war der Pi am selben Tag mit dem alten Runner zu 38 bis 63 % ausgelastet (Messung zu VZ-21, 15:34); der neue Runner ist unter dieser Last nicht gemessen.
- Die Rechenzeit des Runners enthaelt das Auslesen der Marken, bei beiden Runnern gleich.
- Neuverbinden nach einem Ausfall des Bildservers ist nur auf dem Mac geprueft.
