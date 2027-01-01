# NSS 1.4.6 – Richtungsfeste Benennungen

[English](release-1.4.6.en.md) · [Dokumentation](README.md)

NSS 1.4.6 reagiert auf die Auswertung eines vollständigen 1.4.5-Re-Reviews. Von 54
automatisch angenommenen Aussagen war eine Beziehung eindeutig umgekehrt. Die
Wissensdatenbank wurde bei dieser Untersuchung nicht verändert.

## Beobachteter Fehler

Der Originaltext lautete:

```text
Neben Personalcomputern entwickelten sich besonders leistungsfähige Rechner für
wissenschaftliche Aufgaben. Diese Systeme werden als Supercomputer bezeichnet.
```

Die lokale Prüfung nahm daraus dieses Tripel an:

```text
Supercomputer --WIRD_BEZEICHNET_ALS--> Systeme für wissenschaftliche Aufgaben
```

Das ist die falsche Richtung. Hinter `als` steht die Bezeichnung, also das Objekt
der Relation. Das beschriebene System gehört auf die Subjektseite.

## Deterministische Richtungsprüfung

NSS erkennt bei `WIRD_BEZEICHNET_ALS` nun die Bezeichnungsseite zwischen `als` und
dem zugehörigen Verb `bezeichnen` oder `beschreiben`. Befindet sich dort das
vorgeschlagene Subjekt, aber nicht das vorgeschlagene Objekt, wird die vertauschte
Aussage abgewiesen. Ist keine passende Objektbezeichnung erkennbar, darf der
Kandidat ebenfalls nicht automatisch gelernt werden.

Die Schranke wird zweimal angewendet:

1. direkt beim technischen Prüfen extrahierter Kandidaten,
2. erneut nach einer Zustimmung des lokalen Zweitprüfers.

Ein Modellurteil allein kann die Richtungsregel dadurch nicht umgehen.

## Unterstützte Formen

Die Tests decken neben dem beobachteten Fehler weiterhin korrekte Varianten ab:

```text
Teilchips werden als Chiplets bezeichnet.
Teilchips --WIRD_BEZEICHNET_ALS--> Chiplets

Als Feuer bezeichnet man Oxidationsprozesse mit Flammen.
Oxidationsprozesse --WIRD_BEZEICHNET_ALS--> Feuer
```

## Ergebnis des Ausgangslaufs

Der 1.4.5-Re-Review des unveränderten Computertexts benötigte 8 Minuten und
46 Sekunden und erzeugte:

- 705 Kandidaten insgesamt,
- 54 automatisch angenommene Aussagen,
- 514 automatisch verworfene Kandidaten,
- 137 offene Entscheidungen, davon 12 Aussagen und 125 Relationsvorschläge.

Die neue 1.4.6-Regel blockiert den darin gefundenen vertauschten Kandidaten. Diese
Zahlen sind keine erneute Ollama-Auswertung mit 1.4.6; sie dokumentieren den
Ausgangspunkt und den gezielt geschlossenen Fehler.

## Kompatibilität

- SQLite-Schema bleibt Version 1.
- `neurofs-analyzer/1`, `neurofs-learn/1`, `nss-review/1` und MCP bleiben kompatibel.
- Extraktionsprompt: `nss-ollama-de-v10`.
- Prüfprompt: `nss-ollama-review-de-v14`.
