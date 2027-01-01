# NSS 1.4.5 – Originaltreues Re-Review

[English](release-1.4.5.en.md) · [Dokumentation](README.md)

NSS 1.4.5 reagiert auf einen erfolgreichen Re-Review eines neuen Computertexts.
Der Lauf benötigte 9 Minuten und 13 Sekunden statt einer erneuten vollständigen
Extraktion, nahm aber noch einzelne unvollständige oder kontextabhängige Tripel an.
Die Wissensdatenbank wurde bei dieser Untersuchung nicht verändert.

## Ursache

Ein Re-Review besaß bisher nur die Kandidaten und begrenzten Textausschnitte der
vorherigen Prüfliste. Einzelne ältere Modellausgaben enthielten Belege wie:

```text
Mainframes ... wurden beispielsweise für ... Banken ... eingesetzt
```

Beim erneuten Zusammenstellen der Prüfausschnitte konnten solche künstlichen
Auslassungen selbst wie Quelltext erscheinen. Außerdem wurden feste sprachliche
Konstruktionen und nicht aufgelöste Verweise noch nicht streng genug behandelt.

## Originaldatei als maßgebliche Quelle

Bei einer Dateiquelle lädt `review recheck` nun den ursprünglichen Pfad erneut. NSS
berechnet den SHA-256-Hash des vollständigen Textes und vergleicht ihn mit
`content_hash` aus der Prüfliste.

- Datei fehlt: Re-Review wird beendet.
- Datei wurde verändert: Re-Review wird beendet und verlangt eine neue Analyse.
- Hash stimmt: Alle Kandidaten werden gegen den Originaltext neu abgeschirmt.

Die alte Prüfliste und `knowledge.db` bleiben dabei unverändert.

## Sichere Reparatur alter Belege

Ein verkürzter oder nicht mehr exakt ausgerichteter Beleg darf nur repariert werden,
wenn NSS im verifizierten Original genau einen kürzesten Satz beziehungsweise
zusammenhängenden Satzblock findet, der Subjekt, Relationssignal und Objekt trägt.
Mehrdeutige oder nicht auffindbare Kandidaten scheiden aus der automatischen
Annahme aus. Ein verbleibender Beleg mit `...` ist grundsätzlich gesperrt.

## Bedeutung und Satzstruktur

Die automatische Schranke blockiert zusätzlich:

- unaufgelöste Bezüge wie `solche Systeme`, `dieses Prinzip` und `beide Ansätze`,
- alleinstehende kontextabhängige Knoten wie `Ideen`, `Technologie` oder `Prinzip`,
- eine sichere Relation, wenn derselbe Satz nur Möglichkeit oder Fähigkeit ausdrückt,
- einzelne Teilnehmer einer größeren Konstruktion wie
  `Übertragung zwischen Servern und Clients`.

Damit wird aus dem letzten Beispiel nicht mehr das falsche Tripel
`HTTP --ERMOEGLICHT--> Clients`. Der vollständige ermöglichte Vorgang bleibt ein
gemeinsames Objekt.

## Prüfung am vorhandenen Computertext

Eine rein deterministische, schreibgeschützte Neubewertung der 707 ursprünglichen
Kandidaten ergab:

- 97 Kandidaten passieren die erste bekannte Relationsprüfung,
- 126 bleiben unbekannte Relationsvorschläge,
- 482 werden technisch abgelehnt,
- fünf ältere Auslassungsbelege konnten eindeutig aus dem Original repariert werden,
- fünf nicht eindeutig belegbare Alt-Kandidaten bleiben unverifizierbar,
- 18 der zunächst bekannten Kandidaten werden zusätzlich von der automatischen
  Annahmeschranke zur manuellen Prüfung zurückgestellt.

Diese Zahlen sind keine vollständige neue Ollama-Auswertung. Sie dokumentieren den
deterministischen Effekt der 1.4.5-Regeln auf denselben unveränderten Originaltext.
Von den 69 im vorherigen Re-Review automatisch angenommenen Aussagen würden 58 die
neue Schranke weiterhin passieren und 11 nun sicherheitshalber offen bleiben.

## Kompatibilität

- SQLite-Schema bleibt Version 1.
- `neurofs-analyzer/1`, `neurofs-learn/1`, `nss-review/1` und MCP bleiben kompatibel.
- Neue Prüflisten ergänzen optional `source.maximum_chunk_size` und
  `source.chunk_count`.
- Extraktionsprompt: `nss-ollama-de-v10`.
- Prüfprompt: `nss-ollama-review-de-v13`.
