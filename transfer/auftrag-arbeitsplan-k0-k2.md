# Auftrag Arbeitsplan K0–K2 – abgeschlossenen Plan auf den heutigen Stand nachtragen

| Feld | Inhalt |
| --- | --- |
| Dokumenttyp | Kleiner Claude-Code-Auftrag: vier ueberholte Stellen im Arbeitsplan nachtragen, zwei Befunde im Verzahnungsdokument festhalten |
| Version | 1.0 (Entwurf) |
| Datum | 2026-12-25 |
| Ablageort | transfer/auftrag-arbeitsplan-k0-k2.md |
| Ausfuehrung | Claude Code im Mac-Terminal, im Wurzelverzeichnis des Repositorys. Nur Dokumentation |
| Bezug | `docs/plan/arbeitsplan-k0-k2-s-a.md` (v1.2), `docs/plan/verzahnung-leitbuch-winner.md` (v1.1), Lesebericht von Claude Code vom 2026-12-25 |
| Eingangsbedingung | `main` = `origin/main` = `5ddd2fd` oder ein Nachfolger; Arbeitsverzeichnis sauber bis auf diesen Auftrag und LaTeX-Hilfsdateien unter `planung/vortrag/` |
| Ausgangsbedingung | Arbeitsplan v1.3 mit Nachtraegen; zwei neue Befunde im Verzahnungsdokument (v1.2); Pruefungen gruen; nichts gepusht ohne Freigabe |

## 0 Zweck

Der Arbeitsplan K0–K2 ist abgearbeitet. Er bleibt aber der Testplan fuer T-09: `tests/test_can_dbc_check.py` und der CI-Workflow verweisen darauf. Vier Stellen nennen einen ueberholten Stand.

Grundsatz: nachtragen statt umschreiben. Der Text von damals bleibt lesbar. Der heutige Stand kommt an der Stelle selbst als eigener Satz dazu, beginnend mit "Nachtrag 2026-12-25:".

## 1 Bekannte Stellen (in Phase 0 bestaetigen)

| Nr. | Stelle | Steht dort | Ist-Stand | Vorgehen |
| --- | --- | --- | --- | --- |
| 1 | Kopf, Zeile "Bezug" | Phasenplan v2.1, L1 v1.1 | Phasenplan v2.4, L1 v1.3 | Bezug nicht aendern: Der Plan wurde gegen v2.1 und v1.1 erstellt. Im Kopf eine Zeile "Nachtrag" mit dem heutigen Stand der Bezugsdokumente ergaenzen |
| 2 | Abschnitt 1, K0.1 bis K0.3 | "offen" | K0.3: Die Overlay-Zeile steht in `validation/P-CAN2/P-CAN2-A.md`. K0.1: Der geflashte Firmware-Commit ist dort leer. K0.2: Beleg noch nicht gesucht | K0.3 mit Nachweis nachtragen. K0.1 als "nicht belegt" kennzeichnen. K0.2: in Phase 0 einen Beleg suchen (`planung/baseline_k0_a.md`, `planung/baseline_k0_b.md`); ohne Beleg bleibt es offen |
| 3 | Abschnitt 3.8 | T-09 "alle 8 Schritte" | zehn Schritte, 65 Testfaelle | Nachtrag mit der Zahl aus dem aktuellen pytest-Lauf |
| 4 | Anhang A.7 und A.8 | Tag `k2-dbc-v1` offen | annotierter Tag vom 03.09.2026 auf `bd65350`, gepusht | Nachtrag: Tag gesetzt, G0 damit erfuellt |

Die Zeilen 259, 267 und 351 nennen den Tag ebenfalls. Sie sind Auftragstext und Planung von damals und bleiben unveraendert.

## 2 Zwei Befunde ausserhalb des Arbeitsplans

Beide werden nur festgehalten, nicht entschieden. Sie kommen als neue Zeilen in Abschnitt 6 des Verzahnungsdokuments. Die Kennung VZ gilt nur dort.

| Vorschlag | Befund | Betroffene Unterlage |
| --- | --- | --- |
| VZ-10 | Zitierte Commits gibt es im Repository nicht mehr. `planung/baseline_k0.md`, `baseline_k0_a.md`, `baseline_k0_b.md` und `baseline_k0_referenzwerte.md` nennen fuer `baseline-k0` den Commit `dad529a`; der Tag zeigt auf `343de9c`. `docs/plan/bericht-k7v-phase0.md` und `transfer/auftrag-k7v.md` nennen fuer `k2-dbc-v1` den Commit `7dd12bf`; der Tag zeigt auf `bd65350` | Berichte und Messprotokolle vor der Bereinigung der Historie |
| VZ-11 | D-05 (Timeout des CAN-Kommandos) steht im Phasenplan, Abschnitt 8.2, offen mit 60 ms oder 500 ms. L1 Abschnitt 13.3 und der Arbeitsplan (K1.4, Anhang A.8) nennen 300 ms | Phasenplan, Abschnitt 8.2 |

Kandidaten fuer VZ-10 aus einer Vorpruefung, in Phase 0 zu klaeren: `1c8feb5`, `3b0de35` und `a247c7b` in `docs/plan/bericht-k7v-phase1-4.md`; `81c801d` und `b1ef852` in `docs/plan/arbeitspaket-jazzy-migration.md` und `hardware/docs/hardware-setup.md`. Kennungen fremder Repositorys und Image-Kennungen gehoeren nicht dazu, etwa `cfee17f` von micro_ros_platformio.

## 3 Claude-Code-Auftrag

```
Setze ausschliesslich transfer/auftrag-arbeitsplan-k0-k2.md um. Nur
Dokumentation. Anforderungsliste L1 und CLAUDE.md haben Vorrang. Keine
Kennungen erfinden (FA, NFA, SA, SIA, T, IT, SV, D, OP).

Ziel:
Der Arbeitsplan K0-K2 zeigt an vier Stellen den heutigen Stand als
Nachtrag. Zwei Befunde ausserhalb des Plans stehen im Verzahnungsdokument.

Phase 0 (nur lesen), dann Bericht und STOPP:
 a) Stand: git status -sb, HEAD = origin/main? Nur dieser Auftrag und
    LaTeX-Hilfsdateien duerfen unversioniert sein.
 b) Die vier Stellen aus Abschnitt 1 mit Datei und Zeile bestaetigen.
 c) K0.2: Gibt es einen Beleg fuer den erneuten Lauf von
    baseline_snapshot (planung/baseline_k0_a.md, baseline_k0_b.md)? Mit
    Datei und Zeile nennen oder "kein Beleg".
 d) T-09: Zahl der Schritte und der Testfaelle aus dem aktuellen Lauf.
 e) VZ-10: Wurde die Historie bereinigt, und gibt es dazu einen Hinweis im
    Repository? Welche zitierten Commit-Kennungen in docs/, planung/,
    transfer/ und validation/ zeigen auf nichts? Kandidaten aus Abschnitt 2
    pruefen, fremde Kennungen ausnehmen. Nur die Liste.
 f) VZ-11: Stellen zu D-05 und zu 300 ms mit Datei und Zeile.

Nach Freigabe:
 - docs/plan/arbeitsplan-k0-k2-s-a.md auf v1.3: Nachtraege nach
   Abschnitt 1 dieses Auftrags, jeweils als eigener Satz "Nachtrag
   2026-12-25: ...". Den alten Text stehen lassen. Die Zeilen 259, 267
   und 351 nicht aendern.
 - docs/plan/verzahnung-leitbuch-winner.md auf v1.2: VZ-10 und VZ-11 in
   Abschnitt 6 mit Stand "offen"; die Zahl der Abweichungen in Abschnitt 1
   nachziehen. Bei VZ-10 die Liste aus Phase 0 e) nennen.
 - Berichte, Messprotokolle und den Phasenplan nicht aendern. Sie sind
   Nachweise von damals. Ob D-05 mit den 300 ms entschieden ist,
   entscheidet Jan.
 - Keine UTF-8-Umlaute. pytest, pre-commit, mkdocs build --strict.
 - Drei Commits, Dateien einzeln benannt: dieser Auftrag, der Arbeitsplan,
   das Verzahnungsdokument. Vorher git status und git diff --cached
   zeigen. Kein git add -A, kein Push.
```

## 4 Abnahme

| Nachweis | Kriterium |
| --- | --- |
| Phase-0-Bericht | a bis f beantwortet, Freigabe erteilt |
| Arbeitsplan | v1.3; vier Nachtraege; alter Text unveraendert lesbar; K0.1 als nicht belegt gekennzeichnet |
| Verzahnungsdokument | v1.2; VZ-10 und VZ-11 mit Stand "offen" |
| Unveraendert | Berichte, Messprotokolle, Phasenplan, L1 |
| Pruefungen | pytest, pre-commit und `mkdocs build --strict` gruen |
