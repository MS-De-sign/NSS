# Geprüftes Grundwissen tatsächlich gelernt

[English](README.en.md) · [Dokumentation](../../README.md)

Der kuratierte Import vom 9. Dezember 2026 umfasste **85 quellengeprüfte Beziehungen**.
Davon stammen 53 aus dem Stahltext und 32 aus dem Pilztext. Codex prüfte die
Aussagen anhand der Originaltexte. Der Import wird getrennt von den automatischen
Ollama-Tests ausgewertet.

## Gespeicherter Bestand

| Inhalt | Vorher | Danach | Zuwachs |
|---|---:|---:|---:|
| Begriffe | 1.202 | 1.316 | 114 |
| Beziehungen | 919 | 1.004 | 85 |
| Quellen | 14 | 16 | 2 |
| Informationsobjekte | 36 | 38 | 2 |
| Evidenzdatensätze | 931 | 1.016 | 85 |

Zehn vorhandene Knoten wurden wiederverwendet, darunter Stahl (294), Wärme (424),
Kohlenstoffdioxid (23), Ofen (234) und Temperatur (205). Gleichlautende Kandidaten
mit unterschiedlichen Typen wurden nach ihrer Bedeutung ausgewählt; es gab
keine automatischen Zusammenführungen oder neu angelegten Aliase.

Die Quelle Stahl erhielt ID 16, ihr Informationsobjekt ID 38. Die Quelle Pilze
erhielt ID 17, ihr Informationsobjekt ID 39. Beide verwenden den stabilen
Quellenabschnitt `curated-foundation-20261209-v1` und die Prüfsumme ihres
unveränderten Originaltextes. Diese IDs gelten für die hier verwendete Datenbank.

## Was geprüft und präzisiert wurde

Die 50 Aussagen des früheren Stahl-Vergleichsstands wurden erneut gegen den Text
gelesen. Drei direkte Ergänzungen kamen hinzu: die spätere Wiederverwendung bei
der Werkstoffangabe, die Zuordnung von Stahl zu Eisenlegierungen und Eisen als
Hauptbestandteil. Bei generischen Klassen wie Stahl/Werkstoff wurde
`INSTANZ_VON` durch `IST_ZUGEORDNET_ZU` ersetzt. Recycling- und Ofenbezüge wurden
aus dem jeweiligen Originalabschnitt ausdrücklich erhalten. Die eindeutige
Pluralform „Beschichtungen“ wurde mit „Beschichtung“ vereinheitlicht.

Die 32 Pilzaussagen wurden aus den Originalabsätzen kuratiert. Das schließt
belegte Beziehungen ein, die der lokale Analyzer zuvor nicht passend formuliert
hatte. Beispielsweise bleiben „viele Pilze“ und „bestimmte Hefen“ als strukturierte
Mengenbeschränkungen erhalten. Rückverweise erhalten ihren benannten Besitzer.
Der zu allgemeine Begriff „neues Wachstum“ wurde zu „Wachstum aus einer Pilzspore“
präzisiert. Eine solche Präzisierung ist in der jeweiligen Prüfbegründung erklärt.

Beispiele tatsächlich gespeicherter Aussagen, lesbar zusammengefasst:

```text
Stahl --ENTHAELT--> Eisen
  Anteil: überwiegend

elektrische Energie --WANDELT_UM_IN--> Wärme
  Geltungsbereich: im Elektrolichtbogenofen

Pilze --GIBT_AB--> Enzyme
  Umfang: viele Pilze

Hefen --WIRD_VERWENDET_FUER--> Lebensmittelherstellung
  Umfang: bestimmte Hefen

Backhefe --KANN_ERZEUGEN--> Kohlenstoffdioxid
  Bedingung: bei der alkoholischen Gärung von Zucker
```

Unklare oder nicht genau darstellbare Teile wurden nicht pauschal übernommen,
etwa negierte Klassifikationen und fehlende mögliche Relationsformen. Die
ursprünglichen Ollama-Prüflisten, ihre Ablehnungen und die fünf offenen
Pilz-Auditpunkte bleiben als Testergebnis unverändert. **Der kuratierte Import
ist kein nachträgliches Bestehen dieser automatischen Prüfung.** An ihren
Qualitätsregeln oder Konfidenzgrenzen wurde nichts geändert.

## Herkunft und Gewichtung

Die Originaltexte sind von Codex verfasste Lehrtexte. Ihre Quellenzuverlässigkeit
wurde deshalb mit `0.6` angesetzt. Die Quelltreue der geprüften Übertragung ist
mit `extraction_confidence=0.99` dokumentiert. Diese Zahlen sind keine gemessenen
Wahrheitswahrscheinlichkeiten und keine Garantie fachlicher Fehlerfreiheit.

Beide Quellen besitzen dieselbe Unabhängigkeitsgruppe
`nss-codex-authored-learning-texts`. Mehrere eigene Lehrtexte sollen eine Aussage
nicht wie voneinander unabhängige Veröffentlichungen bestätigen. Neue externe
Quellen müssen nach ihrer tatsächlichen Herkunft beurteilt werden.

Die Datenbank speichert die strukturierten Aussagen samt Quellenverweisen.
Originalbelege und Begründungen stehen zusätzlich in den beiden Prüfdateien:

- [Stahl: alle 53 geprüften Aussagen](steel-reviewed.json)
- [Pilze: alle 32 geprüften Aussagen und Zurückstellungen](mushrooms-reviewed.json)
- [Speicherbericht mit Knoten-, Kanten- und Evidenz-IDs](stored-result.json)

Die Prüfsummen in `review_sha256` beziehen sich auf die hier veröffentlichten
Prüfdateien. Die Prüfsummen der Originaltexte stehen in `content_hash`.

## Sicherung und Kontrolle

Vor dem ersten Öffnen mit dem aktuellen Core wurde eine konsistente Sicherung
angelegt. Der Core migrierte das Schema anschließend von Version 1 auf 2, damit
Aussageeigenschaften gespeichert werden können. Eine zweite Sicherung enthält
den übernommenen Stand. Beide liegen lokal, außerhalb der versionierten Dateien:

```text
build/curated-learning-20261209/before-learning.db
build/curated-learning-20261209/after-learning.db
```

Die Übernahme erfolgte über NSS `learning_plan` und danach `remember_batch`,
jeweils atomar pro Quelle. Die vorhandenen Datensätze in Knoten, Kanten,
Quellen, Informationsobjekten, Evidenz und Aliasen wurden anhand der Sicherungen
in sämtlichen ursprünglichen Spalten unverändert nachgewiesen. Die neue
Schema-Spalte ergänzt bestehende Kanten um leere Aussageeigenschaften.

Alle 85 neuen Kanten wurden anschließend mit ihren erwarteten Endpunkten,
Relationen, Einschränkungen und Quellen geprüft. Die vollständige
Datenbankintegritätsprüfung ergab `ok`, ohne Fremdschlüsselverletzungen.
Die erneute Lernvorschau ergab:

```text
Stahl: 53 unverändert, 0 neue Kanten, 0 neue Evidenzen
Pilze: 32 unverändert, 0 neue Kanten, 0 neue Evidenzen
```

Auch der Abruf über die verbundene NSS-Schnittstelle lieferte die neuen Fakten
und ihre Einschränkungen. Solche Abrufe aktualisieren regulär Zugriffsmetadaten;
der Vergleich unveränderter Altbestände wurde davor durchgeführt.

Zum Nachsehen in derselben lokalen Datenbank:

```powershell
.\scripts\nss.ps1 recall 1346 --depth 1 --limit 20 --min-score 0
.\scripts\nss.ps1 recall 294 --depth 1 --limit 20 --min-score 0
```

Der erste Befehl ruft Pilze ab, der zweite Stahl. Beim Pilzabruf erscheinen
beispielsweise die Enzymabgabe mit `subject_quantifier=many` und die Verbindung
zur Pflanzenwurzel mit `condition=bei einer Mykorrhiza`. Beim Stahlabruf ist der
überwiegende Eisenanteil mit `proportion=predominantly` enthalten. Ein indirekter
Pfad darf weiterhin nicht als neue Tatsache oder Identität gelernt werden.

## Vorgehen für weitere Lerntexte

Bei ausdrücklich zum Lernen übergebenen Texten werden belegte Aussagen samt
Quelle geprüft, bekannte Begriffe aufgelöst und über die Lernvorschau übernommen.
Nicht entscheidbare Fälle bleiben mit Begründung zurückgestellt. Der bereits
brauchbare Teil kann so den Wissensbestand erweitern, während Analysefehler
gesondert verbessert werden.

Reine Entwicklungs- und Vergleichstests laufen weiterhin mit Datenbankkopien.
Nach diesem Import enthält die echte Datenbank die beiden Texte als gelernte
Quellen; sie ist deshalb kein unbelernter Prüfstand für dieselben Texte mehr.
Für eine Messung des Nutzens von Vorwissen braucht es einen neuen Text und
kontrollierte Datenbankstände. Eine bessere automatische Lernleistung ist durch
diesen Import allein noch nicht nachgewiesen.

## Anschließender Holztext

Der [Holz-Lernschritt](wood.md) dokumentiert einen anschließenden Test mit einem
neuen Text und die kuratierte Übernahme von 37 weiteren Aussagen: 36 zusätzliche
Beziehungen und ein zusätzlicher Beleg für eine vorhandene Beziehung. Die oben
genannten Bestandszahlen beschreiben weiterhin den früheren Stahl-/Pilzimport;
der anschließende Bestand und alle Holzbelege stehen im eigenen Bericht.
