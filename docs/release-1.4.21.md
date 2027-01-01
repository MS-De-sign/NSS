# NSS 1.4.21 – Begrenzte Rollen-Nachläufe und atomare Listen

[English](release-1.4.21.en.md) · [Dokumentation](README.md)

NSS 1.4.21 behält die erfolgreiche Rollenreparatur aus 1.4.20 bei, begrenzt aber
deren Kosten und verhindert einen neuen Typ unnötig zusammengesetzter Knoten.

## Warum die Begrenzung notwendig ist

Im ersten großen 1.4.20-Test wurde der richtige Satzgegenstand wiedergefunden:

```text
Konvektionszellen --WIRD_BEEINFLUSST_VON--> Rotation der Sonne
Konvektionszellen --WIRD_BEEINFLUSST_VON--> inneres Magnetfeld
```

Allerdings wurden 130 Quellsätze in 50 von 53 Abschnitten erneut analysiert. Viele
davon besaßen nur einen allgemeinen Modifierfehler, der durch einen weiteren
Modellaufruf nicht eindeutig zu reparieren war. Gegenüber 1.4.19 stieg die
Laufzeit des Referenztexts dadurch von 17:23 auf 22:35 Minuten.

## Drei reparierbare Fehlerklassen

Ein Rollen-Nachlauf wird nur noch ausgelöst, wenn die deterministische Prüfung
einen der folgenden Fälle ausdrücklich erkannt hat:

1. Der Kandidat verwendet bei passivem `beeinflusst` nicht den regierten
   Satzgegenstand.
2. Ein eingebettetes Substantiv übernimmt fälschlich das Prädikat der
   vollständigen Nominalphrase.
3. Eine anaphorische Benennung verwendet eine allgemeinere Kurzform als den zuvor
   ausdrücklich genannten Bezugsbegriff.

Andere Ablehnungsgründe bleiben Ablehnungen und verursachen keinen zusätzlichen
Modellaufruf. Pro Quellabschnitt werden außerdem höchstens zwei Sätze aufgrund
dieser Rollenfehler erneut extrahiert. Reguläre Abdeckungslücken werden weiterhin
unabhängig behandelt.

## Gemeinsame Listenpräfixe

Lokale Modelle hängen eine gemeinsame Listenbezeichnung gelegentlich nur an den
ersten Eintrag:

```text
Instrumente EVE, HMI und AIA
```

Dadurch entstand zuvor der ungleichartige Knoten `Instrumente EVE` neben `HMI` und
`AIA`. 1.4.21 entfernt einen solchen pluralischen Listenpräfix deterministisch,
wenn der Text eindeutig eine benannte Aufzählung enthält:

```text
Solar Dynamics Observatory --ENTHAELT--> EVE
Solar Dynamics Observatory --ENTHAELT--> HMI
Solar Dynamics Observatory --ENTHAELT--> AIA
```

Die Regel gilt nur für Strukturrelationen wie `ENTHAELT` und `BESTEHT_AUS` und
nur dann, wenn im Beleg tatsächlich weitere parallele Listeneinträge folgen.

## Kompatibilität

- Programmversion: `1.4.21`
- Extraktionsprompt: `nss-ollama-de-v25`
- Prüfprompt: `nss-ollama-review-de-v33`
- SQLite-Schema: unverändert Version `1`
- öffentliche Analyzer-, Lern-, Review- und MCP-Protokolle: unverändert

Für einen erneuten Vergleich eines bereits analysierten Textes muss `--force`
verwendet werden. Ältere Prüflisten bleiben unverändert erhalten und sollen nicht
mit Ergebnissen einer neueren Regelversion vermischt werden.
