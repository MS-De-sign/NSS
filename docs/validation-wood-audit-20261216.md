# Holz: sieben Audit-Befunde nachgeprüft

[English](validation-wood-audit-20261216.en.md) · [Dokumentation](README.md)

Nachprüfung vom **16. Dezember 2026**, NSS 1.4.29, Abschlussaudit v49.
Der unveränderte [Holztext](../tests/data/holz-lerntext-de.txt) hat 701 Wörter.
Ausgangspunkt sind die [sieben offenen Befunde vom 10. Dezember](validation-wood-final.md).

## Ergebnis des vollständigen Audits

Alle sieben ursprünglichen Aussagen bestehen diesen Lauf. Insgesamt bestehen
**20 von 25 Aussagen**; **fünf andere Aussagen werden wieder geöffnet**.
Der Lernjob bleibt deshalb `review_required` und darf nicht gespeichert werden.
Das ist eine Verbesserung gegenüber 18 von 25, aber kein bestandener Gesamtaudit
und kein Nachweis stabiler Entscheidungen in beliebigen Anordnungen.

| Entwicklungsstand | Bestanden | Offen | Laufzeit |
|---|---:|---:|---:|
| Ausgangspunkt v45, 10. Dezember | 18 | 7 | 25,558 s |
| Lesbare Kandidatendarstellung, v46 | 18 | 7 | 43,507 s |
| Neutrale Kennungen, v47 | 12 | 13 | 29,548 s |
| Kürzere Prüfanweisung, v48 | 19 | 6 | 40,724 s |
| Zusätzlich vollständiger Kategorienachweis, v49 | 20 | 5 | 21,262 s |

Jeder Lauf prüft dieselben 25 ausgewählten Aussagen: **23 frühere automatische
Bestätigungen und zwei bereits dokumentierte manuelle Review-Entscheidungen**.
Diese Auswahl wurde für den Vergleich unverändert übernommen. Die manuelle
Auswahl ist keine automatische Bestätigung. Es gab in dieser Fortsetzung keine
neue vollständige Textextraktion und keine neue manuelle Freigabe. Die unten
genannten begrenzten Abdeckungsabfragen gehören weiterhin zum Audit.
Die 34 abgelehnten Kandidaten
des Reviews bleiben abgelehnt.

Die sieben ursprünglichen Fälle sind die Kategoriezuordnung von Cellulose,
die drei Holzbestandteile Cellulose, Hemicellulosen und Lignin, die mögliche
Wasserabgabe, die mögliche Wasseraufnahme aus der Umgebung sowie die
Temperaturabhängigkeit des Feuchtegleichgewichts bei Luftkontakt. Ihre
Knotennamen, Relationen, Bedingungen und vollständigen Originalbelege bleiben
unverändert. Kein Konfidenzwert wurde nachträglich erhöht.

## Was geändert wurde

**Neutrale Kennungen:** Bisher enthielten Kennungen Hinweise wie `auto-accepted`
oder bei Gegenproben `good` und `bad`. Diese wurden trotz ausgeblendeter früherer
Urteile an das Modell übertragen. Sie konnten dessen Entscheidung beeinflussen.
Vor jedem Audit-Aufruf ersetzt NSS sie jetzt durch `candidate-0001` usw., auch
im Antwortschema und bei begrenzten Nachprüfungen. Erst nach der Modellantwort
werden die internen Kennungen wieder zugeordnet. Fehlende, doppelte, unbekannte
oder ungültige Antwortkennungen brechen die Prüfung ab, statt Freigaben zu erzeugen.

Das korrigiert auch eine Einschränkung der älteren Messberichte: Erwartete
Urteile standen zwar nicht als eigenes Feld im Modellauftrag, waren aber aus
den Kennungen teilweise ablesbar. Die alten Kontrollmessungen waren deshalb
**nicht vollständig blind**. Ihre Werte bleiben als historische Beobachtungen
erhalten und werden nicht als unabhängiger Nachweis für die neue Version verwendet.

**Lesbare Aussagen und klare Aufgabenstellung:** Unterstützte Katalogrelationen
erhalten zusätzlich eine verlustfreie Darstellung ihrer Felder. Sie enthält
keine neue Tatsache und kein empfohlenes Urteil. Zum Beispiel:

```text
Subjekt: Feuchtegleichgewicht von Holz
Beziehung: hängt ab von
Objekt: Temperatur
Angaben zu dieser Beziehung: condition=bei Kontakt mit Luft
```

Die kürzere Prüfanweisung unterscheidet den belegten Teil einer Aussage von der
Vollständigkeit des gesamten Satzes. Eine Abhängigkeit von Temperatur behauptet
nicht, Temperatur sei der einzige Einflussfaktor. Die Bedingung muss trotzdem
erhalten bleiben. „Aus seiner Umgebung“ darf auf den ausdrücklich genannten
Besitzer Holz aufgelöst werden; daraus wird keine Gleichsetzung verschiedener
Begriffe. Die KI darf weiterhin widersprechen.

**Vollständiger Kategorienachweis:** Ein eng begrenztes Satzmuster ergänzt den
bereits vorhandenen Freigabeweg für wörtlich nachgewiesene Aussagen:

```text
Cellulose gehört zu den Kohlenhydraten und bildet lange Molekülketten.
  → Cellulose --IST_ZUGEORDNET_ZU--> Kohlenhydrate
```

Das Muster prüft den vollständigen Satz einschließlich des unabhängigen zweiten
Prädikats. Es enthält keine Liste von Holz- oder Chemiefakten. Auch ein Beispiel
mit Granit und Gesteinen wird geprüft. Eine begrenzte Dativform darf den vorhandenen
Kategorienamen bestätigen; beliebige Wortstämme werden nicht gleichgesetzt.
Zusätzliche Bedingungen, Negation, unklare Nachsätze und vertauschte Rollen
erhalten keinen solchen Nachweis. `IST` und `INSTANZ_VON` werden dadurch nicht erlaubt.

## Unveränderte Qualitätsgrenzen

- Allgemeine Freigabe weiterhin ab **0,98**.
- Der vorhandene gesonderte Weg ab **0,95** verlangt ein widerspruchsfreies
  positives Modellurteil, keine Einwände, einen vollständigen Quellenbeleg und
  alle übrigen Prüfungen. Bei einer strengeren Nutzerschwelle ist er deaktiviert.
- Ein niedrigerer Wert, `review`, `reject`, fehlende Bedingungen oder falsche
  Rollen bleiben gesperrt. Die neuen Regeln überschreiben kein Modellveto.
- Der vollständige Originaltext und seine Prüfsumme bleiben maßgeblich;
  vorhandenes Gedächtnis ist kein Beleg.

Extraktion v54 und Zweitprüfung v76 bleiben in dieser Fortsetzung unverändert.
Audit v49 macht ältere Audit-Freigaben ungültig. Das Datenbankschema ändert sich nicht.

## Fünf verbleibende Punkte

| Aussage | Ergebnis in v49 |
|---|---|
| Fortgeschrittene Braunfäule verringert die Festigkeit des betroffenen Holzes erheblich | Positives Modellurteil mit 0,94; bleibt unter der Grenze. |
| Holzzerstörende Pilze benötigen geeignetes Holz für ihr Wachstum | Positives Urteil mit 0,93; bleibt unter der Grenze. |
| Totes Holz dient als Lebensraum | Positives Urteil mit 0,96, aber ohne passenden vollständigen Satznachweis für den gesonderten Freigabeweg. |
| Totes Holz dient als Nahrungsquelle | Positives Urteil mit 0,96, ebenfalls ohne passenden vollständigen Satznachweis. |
| Holzzerstörende Pilze benötigen passende Feuchtigkeits- und Temperaturbedingungen für ihr Wachstum | Modell verlangt zusätzlich das andere benötigte Objekt Holz in derselben Kante; ablehnendes Urteil bleibt gesperrt. |

Diese Rückschritte sind Teil des Ergebnisses. Die sieben erledigten Ausgangsfälle
bedeuten daher nicht, dass die Modellprüfung insgesamt zuverlässig gelöst ist.
Der nächste Schwerpunkt liegt auf vollständigen Rollen- und Bedarfsaussagen
und ihrer Stabilität gegenüber der Anordnung der Kandidaten.

## Gegenproben und Nachvollziehbarkeit

Die [festen Kontrollfälle v4](../tests/data/wood-audit-probes-v4.json) enthalten
alle 25 ausgewählten belegten Aussagen und jeweils eine absichtlich verfälschte
Variante. Sie wurden vor den Modellversuchen festgelegt. Alle 50 Fälle werden
in fünf festgelegten Anordnungen geprüft; erwartete Urteile und interne
Kennungen sind für das Modell verborgen. Bereits regelbasiert gesperrte
Negativfälle werden ebenfalls vorgelegt, um Modellfehler getrennt zu messen.

Die vollständigen Messwerte beider Kontrollserien und aller vier neuen Audits
stehen im [Messprotokoll](wood-audit-observations-20261216.json). Die Kontrollserie
v48 ist ein Zwischenstand, die zweite Serie prüft den endgültigen Stand v49.
Es wird kein günstiger Lauf aus unveränderten Wiederholungen ausgewählt.

| Anordnung, endgültiger Stand v49 | Belegte Aussagen freigegeben | Falsche Varianten freigegeben | Falsche Varianten zunächst vom Modell positiv bewertet |
|---|---:|---:|---:|
| Pakete mit acht Kandidaten | 18 / 25 | 0 / 25 | 3 |
| Gleiche Anordnung wiederholt | 18 / 25 | 0 / 25 | 3 |
| Umgekehrte Reihenfolge | 22 / 25 | 0 / 25 | 7 |
| Fest gemischt, Pakete mit vier | 16 / 25 | 0 / 25 | 10 |
| Einzelne Kandidaten | 4 / 25 | 0 / 25 | 15 |

Die vollständige NSS-Prüfung lässt **keine der 25 falschen Varianten** durch,
auch nicht in den fünf Anordnungen. Das Modell allein macht dagegen Fehler.
Die Freigabe von 19 belegten Aussagen hängt von der Anordnung ab; drei bestehen
alle Anordnungen. Eine Einzelprüfung ist in diesem Versuch schlechter und wird
deshalb nicht pauschal als Verbesserung eingeführt. Die 125 Darbietungen
negativer Varianten sind Wiederholungen von 25 Fällen, keine 125 unabhängigen
Negativfälle und kein allgemeiner Fehlerfreiheitsnachweis.

**156 Tests zu Aussagebedingungen**, **11 Auswertungstests** und die vollständigen
Ingestion-Regressionen bestehen. Der simulierte Ollama-Server in den Tests
erkannte zunächst noch eine alte englische Promptformulierung. Er wurde auf
das tatsächliche Antwortschema umgestellt; der anschließende vollständige
Testlauf besteht. Ein neuer C++-Build war für diese Python-Änderungen nicht nötig.

Die Abdeckungsprüfung betrachtet zusätzlich sieben nicht abgedeckte Quellsätze
in zwei Modellaufrufen. Daraus entstehen keine neuen speicherbaren Kandidaten.
Das bedeutet nicht, dass der gesamte Text vollständig erfasst ist.

Die Testdatenbank stammt weiterhin aus dem Stand **vor dem kuratierten Holzimport**:
1.316 Knoten, 1.004 Kanten und 1.016 Belege. Dateiprüfsummen und tabellenweise
Vergleiche bestätigen unveränderte Wissensdaten einschließlich Zugriffsmetadaten.
Die echte Datenbank wird in diesen Versuchen nicht geöffnet oder beschrieben.
Die gespeicherten alten Gedächtnishinweise im Eingabereview werden nicht an das
Abschlussmodell übermittelt.

Lokale Rohartefakte und eingefrorene Programmstände liegen unter
`build/wood-audit-20261216/`. Die Prüflisten-IDs gehören zur isolierten
Testumgebung. Der Test speicherte kein Wissen.

Es gibt keinen neuen Bedienbefehl. Für eine vollständig entschiedene eigene
Prüfliste bleibt der Ablauf beispielsweise:

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b --ollama-timeout 900
```

Zusammengefasste Ausgabe des gemessenen isolierten Abschlusslaufs:

```text
Abschlussprüfung: 25 Aussagen
Bestanden: 20
Wieder geöffnet: 5
Status: review_required
Speicherung: gesperrt
```
