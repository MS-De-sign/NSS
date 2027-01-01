# NSS 1.4.19 – Relativsatz-Passiv und genauere Satzrollen

[English](release-1.4.19.en.md) · [Dokumentation](README.md)

NSS 1.4.19 verarbeitet die allgemeinen Sprachmuster, die der zweite große
Sonnen-Test offengelegt hat. Die Regeln gelten unabhängig vom Thema des Textes.

## Absorption im Relativsatz

1.4.18 erkannte bereits einfache Passivsätze. 1.4.19 unterstützt zusätzlich die
häufige Form mit nachgestelltem Hilfsverb:

```text
Quelle:
Ultraviolett und Röntgenstrahlung, die von der Erdatmosphäre absorbiert werden.

Graph:
Erdatmosphäre --ABSORBIERT--> Ultraviolett
Erdatmosphäre --ABSORBIERT--> Röntgenstrahlung
```

Sowohl ein bereits korrekt gerichteter Kandidat als auch ein vom Analyzer
vertauschter Kandidat endet damit in derselben aktiven Graph-Richtung.

## Tatsächlicher Satzgegenstand

Ein Ort oder Oberbegriff vor einem Passivprädikat ist nicht automatisch dessen
Patient:

```text
Quelle:
In der Konvektionszone sind die Konvektionszellen von der Rotation beeinflusst.

richtig:
Konvektionszellen --WIRD_BEEINFLUSST_VON--> Rotation

falsch:
Konvektionszone --WIRD_BEEINFLUSST_VON--> Rotation
```

NSS prüft dafür die Hilfsverben, die Einflussquelle und eingeschobene neue
Satzgegenstände vor `beeinflusst`.

## Vorkommen oder Eintritt

Die Wortfolge `tritt ... ein` beschreibt einen Eintritt und nicht das Auftreten
eines Sachverhalts:

```text
Kapsel tritt in die Erdatmosphäre ein
```

Daraus darf keine Kante `TRITT_AUF_IN` entstehen. Die technische Prüfung erkennt
das abgetrennte `ein` hinter dem Ortsziel und sperrt den Kandidaten.

## Wiederverwendbare Knotennamen

Ein Knotenname soll unabhängig vom Quellsatz verwendbar sein. Deshalb werden nun
auch herausgelöste Kasusformen gesperrt:

```text
Quelle:  besteht aus schalenförmigen Zonen
gesperrt: schalenförmigen Zonen
korrekt: schalenförmige Zonen
```

NSS versucht keine allgemeine deutsche Flexionskorrektur. Ist die unabhängige Form
nicht sicher, bleibt der Kandidat draußen.

## Stabile Relationsformen

Folgende eindeutige Sprachformen verwenden vorhandene Bedeutungen:

```text
BEINHALTET      → ENTHAELT
LOEST_AUS       → VERURSACHT
ANALYSIERT_VON  → Endpunkte tauschen und UNTERSUCHT verwenden
```

Vergangenheitsformen neuer Relationsvorschläge werden außerdem auf eine stabile
Gegenwartsform gebracht:

```text
BERECHNETE  → BERECHNET
BEZWEIFELTE → BEZWEIFELT
VOLLENDETE  → VOLLENDET
```

Diese drei Bedeutungen bleiben weiterhin menschlich zu prüfende neue Relationen;
nur ihre Schreibweise wird vereinheitlicht.

## Erneuter Test

```powershell
.\scripts\analyze.ps1 file .\wissen-sonne.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review `
  --force
```

Der Lauf ist weiterhin nur eine Vorschau und speichert noch nichts in die
Wissensdatenbank.

## Kompatibilität

- Programmversion: `1.4.19`
- Extraktionsprompt: `nss-ollama-de-v23`
- Prüfprompt: `nss-ollama-review-de-v31`
- SQLite-Schema: unverändert `1`
- Analyzer-, Review-, Lern- und MCP-Protokolle: unverändert
