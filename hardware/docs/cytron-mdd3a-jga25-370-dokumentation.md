# Motor-Treiber Cytron MDD3A + Antriebsmotoren JGA25-370 mit Hall-Encoder

> **Technische Dokumentation** – Antriebssystem für autonome mobile Robotik (AMR)  
> Motor-Treiber: Cytron MDD3A (Dual-Kanal, MOSFET-H-Brücke, 4–16 V, 3 A kontinuierlich)  
> Antriebsmotoren: 2× JGA25-370 (12 V DC, Metallgetriebe, Quadratur-Hall-Encoder, 11 CPR)  
> Steuerung: Seeed XIAO ESP32-S3 (3,3 V Logik) via micro-ROS  
> Quellen: [Cytron MDD3A Datasheet (PDF)](https://cdn.robotshop.com/media/c/cyt/rb-cyt-260/pdf/cytron-3a-4-16v-dual-channel-dc-motor-driver-datasheet.pdf), [Cytron Produktseite](https://www.cytron.io/p-3amp-4v-16v-dc-motor-driver-2-channels), [CytronMotorDriver (GitHub)](https://github.com/CytronTechnologies/CytronMotorDriver), [JGA25-370 Encoder Pinout (abra-electronics)](https://abra-electronics.com/electromechanical/motors/gear-motors/metal-gearmotors/jga25-370-series/jga25-370-e.html)

---

## 1 Systemübersicht

### 1.1 Antriebskonzept

Das AMR-Antriebssystem nutzt einen Differentialantrieb (Differential Drive) mit zwei unabhängig angesteuerten Gleichstrommotoren. Der Cytron MDD3A steuert beide Motoren über eine diskrete MOSFET-H-Brücke. Die integrierten Quadratur-Hall-Encoder der JGA25-370-Motoren liefern Drehzahl- und Richtungsinformation für die geschlossene Regelschleife (Closed-Loop Control).

```
3S-Li-Ion-Akkupack (max. 12,6 V, ohne BMS)
        │
        ▼
┌───────────────────────────────────────────────────┐
│              Cytron MDD3A                         │
│         Dual-Kanal MOSFET-H-Brücke               │
│                                                   │
│  VB+ ──────────────────────────── VB-             │
│                                                   │
│  ┌──────────────┐    ┌──────────────┐             │
│  │   Kanal 1    │    │   Kanal 2    │             │
│  │  M1A ← PWM   │    │  M2A ← PWM   │             │
│  │  M1B ← PWM   │    │  M2B ← PWM   │             │
│  │              │    │              │             │
│  │  OUT1A ─┐    │    │  OUT2A ─┐    │             │
│  │  OUT1B ─┤    │    │  OUT2B ─┤    │             │
│  └─────────┤────┘    └─────────┤────┘             │
│            │                   │                  │
│  5VO (200 mA) ── GND                             │
└────────────┼───────────────────┼──────────────────┘
             │                   │
     ┌───────┴───────┐  ┌───────┴───────┐
     │  JGA25-370    │  │  JGA25-370    │
     │  Motor LINKS  │  │  Motor RECHTS │
     │               │  │               │
     │  Encoder A ───┼──┼── Encoder A   │
     │  Encoder B ───┼──┼── Encoder B   │
     └───────────────┘  └───────────────┘
             │                   │
             ▼                   ▼
     Seeed XIAO ESP32-S3 (GPIO-Interrupts)
```

### 1.2 Signalfluss

| Pfad | Richtung | Signal | Funktion |
|---|---|---|---|
| ESP32-S3 → MDD3A | Ausgang | PWM (3,3 V, ≤ 20 kHz) | Motordrehzahl und -richtung |
| Motor → ESP32-S3 | Eingang | Encoder A/B (3,3 V Rechteck) | Quadratur-Rückmeldung |
| MDD3A → ESP32-S3 | Ausgang | 5VO (max. 200 mA) | Optional: Encoder-Versorgung |
| Batterie → MDD3A | Leistung | bis 12,6 V DC; unter 9,5 V Motoren aus (Firmware) | Motorversorgung |

---

## 2 Cytron MDD3A – Motor-Treiber

### 2.1 Technische Daten

| Parameter | Min | Typ | Max | Einheit |
|---|---|---|---|---|
| **Versorgungsspannung (V_in)** | 4 | 12 | 16 | V DC |
| **Motorstrom pro Kanal (kontinuierlich)** | – | – | 3 | A |
| **Motorstrom pro Kanal (Spitze, < 5 s)** | – | – | 5 | A |
| **Logik-Eingangsspannung (Low)** | 0 | – | 0,5 | V |
| **Logik-Eingangsspannung (High)** | 1,7 | 3,3 | 12 | V |
| **PWM-Frequenz** | DC | – | 20 | kHz |
| **5-V-Ausgang (5VO)** | – | 5,0 | – | V |
| **5-V-Ausgangsstrom (max.)** | – | – | 200 | mA |
| **Kanäle** | – | 2 | – | – |
| **H-Brücken-Topologie** | – | Diskrete MOSFETs | – | – |
| **Steuerungsmodi** | – | Lock-Antiphase + Sign-Magnitude | – | PWM |

> **Vorteil gegenüber L298N:** Die MOSFET-H-Brücke des MDD3A hat einen deutlich geringeren Spannungsabfall als die Bipolartransistoren des L298N (~0,3 V statt ~2,0 V bei 1 A). Bei 12-V-Betrieb stehen dem Motor somit ~11,7 V statt ~10 V zur Verfügung – ein Effizienzgewinn von ca. 15 %.

### 2.2 Schutzfunktionen

| Schutz | Beschreibung |
|---|---|
| **Verpolungsschutz (Eingang)** | Verhindert Schäden bei vertauschter Batteriepolarität |
| **Überstromschutz** | Strombegrenzung bei > 3 A kontinuierlich |
| **Thermische Abschaltung** | Automatische Abschaltung bei Übertemperatur |
| **Unterspannungssperre (UVLO)** | Abschaltung bei V_in < 4 V |

### 2.3 Pinbelegung

```
Signalleiste (6-Pin-Header):
┌─────────────────────────────────────┐
│  M1A   M1B   5VO   GND   M2A   M2B │
└──┬─────┬─────┬─────┬─────┬─────┬───┘
   │     │     │     │     │     │
   │     │     │     │     │     └─ PWM-Eingang B, Motor 2
   │     │     │     │     └─── PWM-Eingang A, Motor 2
   │     │     │     └───── Masse (gemeinsam)
   │     │     └─────── +5 V Ausgang (Buck-Boost, max. 200 mA)
   │     └───────── PWM-Eingang B, Motor 1
   └─────────── PWM-Eingang A, Motor 1

Motor-Klemmen:
┌─────────────┐          ┌─────────────┐
│  M1A   M1B  │          │  M2A   M2B  │
│  (Motor 1)  │          │  (Motor 2)  │
└─────────────┘          └─────────────┘

Leistungs-Klemmen:
┌─────────────┐
│  VB+   VB-  │
│ (Batterie)  │
└─────────────┘
```

### 2.4 Steuerungsprinzip

Der MDD3A verwendet ein **Locked-Antiphase-PWM-Verfahren**: Jeder Motorkanal besitzt zwei Eingänge (MxA, MxB). Geschwindigkeit und Richtung ergeben sich aus der Kombination der PWM-Signale an beiden Eingängen.

**Wahrheitstabelle:**

| Eingang A (MxA) | Eingang B (MxB) | Ausgang A | Ausgang B | Motorverhalten |
|---|---|---|---|---|
| Low | Low | Low | Low | **Bremse** (Kurzschluss) |
| High (PWM) | Low | High | Low | **Vorwärts** (Drehzahl ∝ Duty Cycle) |
| Low | High (PWM) | Low | High | **Rückwärts** (Drehzahl ∝ Duty Cycle) |
| High | High | High | High | **Bremse** (Kurzschluss) |

Im AMR steuert die Firmware jeden Kanal im **Dual-PWM-Modus** nach dieser Tabelle: Je Drehrichtung erhaelt ein Eingang das PWM-Signal, der andere liegt auf Low; im Stillstand liegen beide Eingaenge auf Low (Bremse). Einen Richtungs-Pin wie im Sign-Magnitude-Modus nutzt der AMR nicht (Abschnitt 5).

### 2.5 PWM-Frequenz und Motorgeräusch

| PWM-Frequenz | Hörbarkeit | Empfehlung |
|---|---|---|
| < 1 kHz | Deutlich hörbar (Pfeifen) | Nicht empfohlen |
| 1 … 5 kHz | Leises Summen | Bedingt geeignet |
| 5 … 10 kHz | Kaum hörbar | Guter Kompromiss |
| 10 … 20 kHz | Unhörbar (> menschliche Hörgrenze) | **Empfohlen für AMR** |

Der MDD3A gibt die Eingangs-PWM-Frequenz unverändert an den Motorausgang weiter. Die ESP32-S3-LEDC-Peripherie erzeugt PWM mit konfigurierbarer Frequenz bis zu mehreren MHz; für den MDD3A liegt das Optimum bei **10 … 20 kHz**.

### 2.6 Leistungsbilanz am 3S-Li-Ion-Akkupack

| Betriebszustand | V_in | I_Motor (pro Kanal) | P_Motor (gesamt) | Bemerkung |
|---|---|---|---|---|
| Leerlauf (beide Motoren) | 12,0 V | ~0,15 A | ~3,6 W | JGA25-370 Leerlaufstrom |
| Normalfahrt (ebene Fläche) | 11,1 V | ~0,5 … 1,0 A | ~11 … 22 W | Abhängig von Last und Geschwindigkeit |
| Volllast / Steigung | 11,1 V | ~1,5 … 2,0 A | ~33 … 44 W | Getriebe-Stallstrom beachten |
| Blockiert (Stall) | 11,1 V | ~2,5 … 3,0 A | ~55 … 67 W | **Dauer < 5 s**, Thermoschutz des MDD3A |

> **Sicherheitshinweis:** Im Blockierzustand können die JGA25-370-Motoren bis zu ~3 A ziehen, was dem MDD3A-Dauerlimit entspricht. Ein softwareseitiger Strombegrenzungs-Timer (z. B. 2 s Stall-Erkennung → Motor aus) schützt Treiber und Motor vor thermischer Überlastung.

---

## 3 JGA25-370 – DC-Getriebemotor mit Hall-Encoder

### 3.1 Technische Daten Motor

| Parameter | Wert | Einheit |
|---|---|---|
| **Motortyp** | Bürstenmotor (Brushed DC) mit Metallgetriebe |
| **Nennspannung** | 12 | V DC |
| **Leistung** | ~3 | W |
| **Leerlaufdrehzahl** | abhängig vom Übersetzungsverhältnis (s. Tabelle) | RPM |
| **Leerlaufstrom** | ~0,15 | A |
| **Blockierdrehmoment (Stall)** | 9 … 20 (je nach Übersetzung) | kg·cm |
| **Blockierstrom (Stall)** | ~2,5 … 3,0 | A |
| **Getriebetyp** | Stirnrad (Spur Gear), Metallzahnräder |
| **Selbsthemmung** | Nein |
| **Wellendurchmesser** | 4 mm (mit D-Abflachung) |
| **Wellenlänge** | ~12 mm |
| **Gehäusedurchmesser** | 25 mm |
| **Gesamtlänge (mit Encoder)** | ~55 … 70 mm (je nach Getriebevariante) |
| **Gewicht** | ~90 … 120 g (je nach Getriebevariante) |
| **Betriebstemperatur** | −10 … +60 °C |
| **Anschluss** | 6-Pin JST-PH-Stecker (Kabellänge ~20 cm) |

### 3.2 Verfügbare Übersetzungsverhältnisse (12 V)

| Übersetzung | Leerlaufdrehzahl | Nenn-Drehmoment (ca.) | Stall-Drehmoment (ca.) | Encoder-Ticks/Umdrehung (Abtrieb) |
|---|---|---|---|---|
| 1:21 | ~620 RPM | ~1,5 kg·cm | ~9 kg·cm | 21 × 44 = 924 |
| 1:34 | ~350 RPM | ~2,5 kg·cm | ~12 kg·cm | 34 × 44 = 1.496 |
| 1:56 | ~210 RPM | ~4 kg·cm | ~15 kg·cm | 56 × 44 = 2.464 |
| **1:100** | **~130 RPM** | **~5 kg·cm** | **~16 kg·cm** | **100 × 44 = 4.400** |
| 1:150 | ~80 RPM | ~7 kg·cm | ~18 kg·cm | 150 × 44 = 6.600 |
| 1:226 | ~50 RPM | ~10 kg·cm | ~20 kg·cm | 226 × 44 = 9.944 |

> **Drehzahl-Toleranz:** Alle Leerlaufdrehzahlen haben eine herstellerseitige Toleranz von ±15 %. Für präzise Regelung ist daher der Encoder-Feedback-Pfad essenziell.

> **Im AMR verbaut:** Untersetzung 1:34, Bestellangabe 12 V und 170 RPM. Die Tabelle nennt fuer 1:34 rund 350 RPM; die Abtriebsdrehzahl haengt auch von der Motorausfuehrung ab, die Tabellenwerte gelten daher nur als Anhalt. Mit dem kalibrierten Raddurchmesser von 65,67 mm ergibt sich eine theoretische Hoechstgeschwindigkeit von $v = \pi \times 0{,}06567\,\text{m} \times 170/60 \approx 0{,}58\,\text{m/s}$.

### 3.3 Hall-Encoder

#### 3.3.1 Funktionsprinzip

Der Encoder besteht aus einem mehrpoligen Magnetscheibe (22 Pole, alternierend N/S), die direkt auf der **Motorwelle** (vor dem Getriebe) sitzt, und zwei um 90° versetzten Hall-Sensoren. Jeder Sensor erzeugt pro Motordrehung **11 Impulse** (Counts Per Revolution, CPR). Da sich die Signale A und B um 90° in der Phase unterscheiden (Quadratur-Encoder), ergibt sich bei Auswertung beider Flanken:

$$\text{Ticks pro Motorumdrehung} = 11\,\text{CPR} \times 4\,\text{(Quadratur)} = 44$$

Bezogen auf die **Abtriebswelle** (nach Getriebe) ergibt sich mit dem Übersetzungsverhältnis $i$:

$$\text{Ticks pro Abtriebsumdrehung} = 44 \times i$$

Die Firmware des AMR zaehlt nur die beiden Flanken von Kanal A (Interrupt `CHANGE`), Kanal B liefert die Richtung. Das ergibt $2 \times 11 = 22$ Ticks pro Motorumdrehung und bei 1:34 rund 748 Ticks pro Radumdrehung (kalibriert: links 748,6, rechts 747,2; `ticks_per_rev_left` und `ticks_per_rev_right` in `config_drive.h`).

#### 3.3.2 Quadratur-Signaldiagramm

```
Drehrichtung: VORWÄRTS (A führt vor B)

Encoder A  ──┐   ┌───┐   ┌───┐   ┌───┐   ┌───
             │   │   │   │   │   │   │   │
             └───┘   └───┘   └───┘   └───┘

Encoder B  ────┐   ┌───┐   ┌───┐   ┌───┐   ┌─
               │   │   │   │   │   │   │   │
               └───┘   └───┘   └───┘   └───┘
           ◄──── 90° Phasenversatz ────►

Drehrichtung: RÜCKWÄRTS (B führt vor A)

Encoder B  ──┐   ┌───┐   ┌───┐   ┌───
             │   │   │   │   │   │
             └───┘   └───┘   └───┘

Encoder A  ────┐   ┌───┐   ┌───┐   ┌─
               │   │   │   │   │   │
               └───┘   └───┘   └───┘
```

**Richtungserkennung:** Bei steigender Flanke von A gilt: Wenn B = Low → Vorwärts; wenn B = High → Rückwärts.

#### 3.3.3 Encoder-Spezifikationen

| Parameter | Wert |
|---|---|
| **Encodertyp** | Inkremental, magnetischer Quadratur-Hall-Encoder |
| **Magnetscheibe** | 22 Pole (11 Polpaare) |
| **Hall-Sensoren** | 2 (Phase A und Phase B, 90° Versatz) |
| **CPR (Counts Per Revolution)** | 11 (pro Kanal, auf Motorwelle) |
| **Quadratur-Ticks/Umdrehung** | 44 (bei 4× Dekodierung, Motorwelle) |
| **Versorgungsspannung** | 3,3 … 5,0 V DC |
| **Signalpegel Ausgang** | Digitales Rechtecksignal (Push-Pull) |
| **High-Pegel** | ≈ V_encoder (3,3 V oder 5 V) |
| **Low-Pegel** | ≈ 0 V |
| **Max. Impulsfrequenz** (Motorwelle @ 10.000 RPM) | ~1,8 kHz pro Kanal |

### 3.4 Kabelfarben und Anschluss (6-Pin JST-PH)

| Pin | Kabelfarbe | Funktion | Anschluss |
|---|---|---|---|
| 1 | **Rot** | Motor + (M+) | MDD3A: Motor-Ausgang A |
| 2 | **Weiß** | Motor − (M−) | MDD3A: Motor-Ausgang B |
| 3 | **Gelb** | Encoder Phase A | ESP32-S3: GPIO-Interrupt-Pin |
| 4 | **Grün** | Encoder Phase B | ESP32-S3: GPIO-Interrupt-Pin |
| 5 | **Blau** | Encoder V+ (3,3 … 5 V) | 3,3 V vom ESP32-S3 (oder 5VO vom MDD3A) |
| 6 | **Schwarz** | Encoder GND | Gemeinsame Masse (GND) |

> **Kabelfarben-Varianten:** Verschiedene Hersteller und Chargen können abweichende Farbkodierungen verwenden. Die obige Tabelle beschreibt die häufigste Belegung. **Vor dem Anschluss** sollte die Zuordnung mit einem Multimeter (Durchgangsprüfung Motor-Pins) und einem Oszilloskop/Logic-Analyzer (Encoder-Signale) verifiziert werden.

> **Encoder-Versorgung:** Bei Anschluss an 3,3 V liefert der Encoder 3,3-V-Logikpegel, die direkt ESP32-S3-kompatibel sind. Bei 5-V-Versorgung (über 5VO des MDD3A) liegt der High-Pegel bei ~5 V – dieser Pegel ist für den ESP32-S3 (max. 3,3 V an GPIO) **nicht zulässig** und erfordert einen Pegelwandler oder einen Spannungsteiler.

---

## 4 Verkabelung – Gesamtsystem

### 4.1 Anschlussplan

Stand: Firmware des Drive-Knotens (`config_drive.h`, `amr::hal`). Die Belegung aller Knoten
steht in `hardware-setup.md`, Abschnitt 3.

```
XIAO ESP32-S3 (Drive-Knoten)              Cytron MDD3A
  D0 (GPIO1)  PWM, LEDC-Kanal 0  ──────►  M1A ┐ Kanal 1: OUT1A/OUT1B, Motor links
  D1 (GPIO2)  PWM, LEDC-Kanal 1  ──────►  M1B ┘
  D2 (GPIO3)  PWM, LEDC-Kanal 2  ──────►  M2A ┐ Kanal 2: OUT2A/OUT2B, Motor rechts
  D3 (GPIO4)  PWM, LEDC-Kanal 3  ──────►  M2B ┘
  GND  ────────────────────────────────►  GND
                                          VB+/VB-  ◄── 12-V-Schiene: 3S-Li-Ion (max. 12,6 V, ohne BMS)
                                                       ueber Hauptsicherung 10 A und Hauptschalter

Motor links (JGA25-370)                   Motor rechts (JGA25-370)
  rot      ── OUT1A                         rot      ── OUT2A
  weiss    ── OUT1B                         weiss    ── OUT2B
  gelb  A  ── D4 (GPIO5)                    gelb  A  ── D5 (GPIO6)
  gruen B  ── D8 (GPIO7)                    gruen B  ── D9 (GPIO8)
  blau     ── 3V3                           blau     ── 3V3
  schwarz  ── GND                           schwarz  ── GND
```

### 4.2 Pinzuordnung ESP32-S3 (XIAO)

| Funktion | XIAO-Pin | ESP32-S3 GPIO | Peripherie |
|---|---|---|---|
| Motor links, Eingang M1A | D0 | GPIO1 | LEDC-Kanal 0 (20 kHz, 8 bit) |
| Motor links, Eingang M1B | D1 | GPIO2 | LEDC-Kanal 1 |
| Motor rechts, Eingang M2A | D2 | GPIO3 | LEDC-Kanal 2 |
| Motor rechts, Eingang M2B | D3 | GPIO4 | LEDC-Kanal 3 |
| Encoder links, Phase A | D4 | GPIO5 | Interrupt `CHANGE`, Pull-up |
| Encoder rechts, Phase A | D5 | GPIO6 | Interrupt `CHANGE`, Pull-up |
| Encoder links, Phase B | D8 | GPIO7 | Eingang (Richtung), Pull-up |
| Encoder rechts, Phase B | D9 | GPIO8 | Eingang (Richtung), Pull-up |

D6 und D7 (GPIO43/44) belegt der CAN-Transceiver SN65HVD230; D10 (GPIO9) steuert ueber den
IRLZ24N den LED-Streifen.

### 4.3 Masseführung

Alle GND-Verbindungen – Batterie, MDD3A, ESP32-S3, Encoder – müssen auf einem gemeinsamen Massepotenzial liegen. Eine sternförmige Masseführung vom MDD3A-GND-Pin minimiert Störströme:

```
             MDD3A GND (Sternpunkt)
            ┌──────┼──────┐
            │      │      │
        Batterie  ESP32  Encoder
          GND     GND    GND (×2)
```

---

## 5 Firmware im AMR

Die Ansteuerung ist Teil der Firmware des Drive-Knotens (`amr/mcu_firmware/drive_node/`). Pins
und Parameter stehen in `include/config_drive.h`, Aufbau und Module beschreibt
`drive_node/README.md`.

| Funktion | Umsetzung | Quelle |
|---|---|---|
| Motoransteuerung | Dual-PWM mit vier LEDC-Kanaelen, 20 kHz, 8 bit; unter einer normierten Stellgroesse von 0,08 liegen beide Eingaenge auf Low, darueber gilt der Tastwert 35 von 255 als Anlaufschwelle | `robot_hal.hpp` (`driveMotor`), `amr::pwm`, `amr::pid::deadband_threshold` |
| Encoder | Interrupt auf beiden Flanken von Phase A, Phase B liefert die Richtung; rund 748 Ticks pro Radumdrehung | `robot_hal.hpp`, `amr::kinematics` |
| Drehzahlregelung | PID je Rad mit 50 Hz auf Core 1, EMA-Filter der Raddrehzahl, Beschleunigungsrampe | `pid_controller.hpp`, `amr::pid`, `amr::timing` |
| ROS-2-Anbindung | micro-ROS: `/cmd_vel` abonniert, `/odom` mit 20 Hz (Reliable), 921600 Baud ueber `/dev/amr_drive` | `src/main.cpp` |
| Ausfallschutz | Stopp, wenn 500 ms kein `/cmd_vel` eintrifft | `amr::timing::failsafe_timeout_ms` |

Die PID-Parameter sind Konstanten in `config_drive.h` (`amr::pid`); eine Aenderung erfordert einen
neuen Build und das Flashen des Drive-Knotens. Abstimmversuche mit `pid_tuning` drehen die Raeder
und laufen nur nach ausdruecklicher Freigabe, aufgebockt mit freien Raedern.

---

## 6 Inbetriebnahme

### 6.1 Schritt-für-Schritt-Prüfung

```bash
# 1. MDD3A ohne MCU testen (Test-Tasten auf dem Board)
#    → Batterie anschließen (12 V)
#    → Power-LED leuchtet
#    → Taste M1A drücken → Motor 1 dreht vorwärts, LED M1A leuchtet
#    → Taste M1B drücken → Motor 1 dreht rückwärts, LED M1B leuchtet
#    → Gleiches für Motor 2 (M2A, M2B)

# 2. Encoder prüfen (Motor manuell drehen oder über Test-Tasten)
#    → Logic Analyzer oder Oszilloskop an Encoder A und B
#    → Rechtecksignale mit 90° Phasenversatz sichtbar?
#    → 11 Impulse pro Motorumdrehung?
```

Firmware, Agent und Fahrtests folgen dem Projektablauf:

- Flashen nur mit Angabe des Environments (`pio run -e drive_node -t upload`) und nach Freigabe;
  ohne `-e` flasht PlatformIO alle Environments nacheinander.
- `full_stack.launch.py` startet den micro-ROS-Agenten (Start des Gesamtstacks nur nach
  Freigabe); danach mit `ros2 topic list` pruefen, ob `/cmd_vel` und `/odom` vorhanden sind.
- `motor_test`, `encoder_test` und `pid_tuning` drehen die Raeder: nur nach ausdruecklicher
  Freigabe und aufgebockt mit freien Raedern.

### 6.2 Sicherheits-Checkliste

- [ ] Batteriepolarität VB+/VB− am MDD3A korrekt?
- [ ] Encoder-Versorgung 3,3 V (nicht 5 V!) an ESP32-S3?
- [ ] Gemeinsame Masse zwischen Batterie, MDD3A, ESP32-S3, Encoder?
- [ ] Motorkabel fest in Schraubklemmen des MDD3A?
- [ ] Software-Stall-Schutz implementiert (Timeout bei blockiertem Motor)?
- [ ] PWM-Frequenz ≤ 20 kHz (MDD3A-Limit)?
- [ ] Motoren drehen bei cmd_vel in die erwartete Richtung?
- [ ] Encoder-Ticks zählen in die richtige Richtung (positiv = vorwärts)?

---

## 7 Fehlerbehebung

| Problem | Ursache | Lösung |
|---|---|---|
| Motor dreht nicht | Kein PWM-Signal am MDD3A | GPIO-Zuordnung prüfen; `ledcAttachPin` korrekt? |
| Motor dreht nicht | Batteriespannung < 4 V | Batterie laden; UVLO des MDD3A aktiv |
| Motor dreht nur in eine Richtung | Ein Eingang (MxA oder MxB) erhaelt kein PWM | Leitungen D0 bis D3 und LEDC-Kanaele 0 bis 3 pruefen; Wahrheitstabelle in 2.4 |
| Motor dreht falsch herum | Motoranschluss vertauscht | Motor-Kabel (Rot/Weiß) an MDD3A-Klemme tauschen |
| Encoder zeigt keine Impulse | Encoder-Versorgung fehlt | 3,3 V und GND am Encoder prüfen |
| Encoder zeigt nur einen Kanal | Kabelbruch oder Pin-Fehler | Kabel durchmessen; GPIO-Zuordnung prüfen |
| Encoder zählt falsche Richtung | A/B vertauscht oder Polarität | Gelb und Grün tauschen oder Software-Vorzeichen invertieren |
| Regelung schwingt stark | PID-Parameter zu aggressiv | $K_p$ reduzieren; $K_d$ erhöhen |
| Stationärer Regelfehler | $K_i$ zu niedrig | $K_i$ schrittweise erhöhen |
| MDD3A wird heiß | Dauerhaft > 3 A Motorstrom | Last reduzieren; Stall-Erkennung implementieren |
| ESP32-S3 GPIO beschädigt | 5 V Encoder-Signal an 3,3-V-GPIO | Encoder auf 3,3 V versorgen oder Pegelwandler einsetzen |
| PWM-Pfeifen hörbar | Frequenz < 10 kHz | `amr::pwm::motor_freq_hz` pruefen (Soll 20 kHz) |
| Encoder-Ticks springen / fehlen | Interrupt-Verlust bei hoher Last | Core-Pinning (ESP32-S3 Core 1 für ISRs); `IRAM_ATTR` prüfen |
| 5VO-Ausgang liefert keine Spannung | MDD3A nicht versorgt oder defekt | V_in am MDD3A messen; min. 4 V erforderlich |

---

## 8 Zusammenfassung der Schlüsselparameter

```
┌──────────────────────────────────────────────────────────────────────────┐
│   AMR-Antriebssystem – Kurzprofil                                       │
├──────────────────────────────┬───────────────────────────────────────────┤
│                              │                                           │
│   MOTOR-TREIBER (MDD3A)     │                                           │
│   Hersteller                 │ Cytron Technologies                       │
│   Topologie                  │ Diskrete MOSFET-H-Brücke (2 Kanäle)     │
│   Versorgungsspannung        │ 4 … 16 V DC                              │
│   Motorstrom (kontinuierlich)│ 3 A pro Kanal                            │
│   Motorstrom (Spitze, < 5 s)│ 5 A pro Kanal                            │
│   Logikpegel                 │ 1,7 … 12 V (High), kompatibel 3,3 V    │
│   PWM-Frequenz               │ DC … 20 kHz                              │
│   Steuerungsmodi             │ Sign-Magnitude, Lock-Antiphase           │
│   5-V-Ausgang                │ 200 mA (Buck-Boost ab V_in ≥ 4 V)      │
│   Schutzfunktionen           │ Verpolungsschutz, Überstrom, Thermisch  │
│                              │                                           │
│   MOTOREN (JGA25-370 × 2)   │                                           │
│   Typ                        │ Bürstenmotor + Metallgetriebe             │
│   Nennspannung               │ 12 V DC                                  │
│   Leistung                   │ ~3 W                                     │
│   Übersetzung (AMR)          │ 1:34                                      │
│   Leerlaufdrehzahl           │ ~170 RPM (Bestellangabe, 12 V)            │
│   Stall-Strom                │ ~2,5 … 3,0 A                            │
│   Wellendurchmesser          │ 4 mm (D-Abflachung)                     │
│   Gehäusedurchmesser         │ 25 mm                                    │
│                              │                                           │
│   ENCODER (integriert × 2)   │                                           │
│   Typ                        │ Magnetischer Quadratur-Hall-Encoder      │
│   CPR (auf Motorwelle)       │ 11                                        │
│   Ticks/Motordrehung (AMR)   │ 22 (beide Flanken von Phase A)            │
│   Ticks/Radumdrehung (AMR)   │ ~748 (1:34, kalibriert)                   │
│   Versorgungsspannung        │ 3,3 … 5 V                               │
│   Signalpegel                │ Push-Pull, V_encoder                     │
│   Anschluss                  │ 6-Pin JST-PH                             │
│                              │                                           │
│   AMR-KINEMATIK (Firmware)   │                                           │
│   Raddurchmesser             │ 65,67 mm (kalibriert)                     │
│   Spurbreite                 │ 178 mm                                    │
│   Max. Geschwindigkeit       │ ~0,58 m/s (theoretisch, 170 RPM)          │
│   Encoder-Auflösung (Weg)    │ ~0,28 mm/Tick                             │
│   Regelfrequenz              │ 50 Hz                                     │
└──────────────────────────────┴───────────────────────────────────────────┘
```

---

*Dokumentversion: 1.1 | Datum: 2026-12-20 (Abschnitte 2.4, 3, 4, 5, 6.1, 7 und 8 an Firmware und Verdrahtung des AMR angeglichen, Beispiel-Firmware entfernt) | Quellen: Cytron MDD3A Datasheet Rev 1.0 (März 2019), Cytron Produktseite, CytronMotorDriver Library (GitHub), JGA25-370 Encoder Pinout (abra-electronics), JGA25-370 Spezifikationen (PMD, LK Tronics, PixelElectric), ESP32-S3 Datasheet (Espressif)*
