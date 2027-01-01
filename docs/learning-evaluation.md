# Lernabdeckung und Stabilität messen

[English](learning-evaluation.en.md) · [Dokumentation](README.md)

Stand: 9. Dezember 2026, NSS 1.4.29. Diese Messung ergänzt den
[Stahl-Lerntest](validation-steel-5000.md). Während jedes der beiden unten
dokumentierten Versuche blieb der jeweilige Prüfstand unverändert. Zwischen
Erstmessung und Nachprüfung wurde die Belegprüfung von v40 auf v41 verbessert.
Die Qualitätsgrenzen blieben gleich.

Der anschließende [Test mit einem neuen Pilztext](validation-mushrooms.md) zeigt,
dass die Stahl-Ergebnisse nicht auf andere Themen übertragen werden dürfen:
geringe Abdeckung und falsche Freigaben in separaten Audit-Gegenproben. Die
Prüfschwellen wurden dafür nicht geändert und kein Wissen dauerhaft übernommen.

Im anschließenden
[kuratierten Lernschritt](learning/2026-12-09/README.md) wurden 53 Stahl- und 32
Pilzaussagen in das echte Gedächtnis geschrieben. Die Testdatenbanken und
Messresultate dieses Dokuments bleiben historische Vergleichsstände.

## Was tatsächlich geprüft wurde

Die bisherige Zahl von 50 akzeptierten Kanten sagt noch nicht, wie viel Wissen
aus dem 5.000-Wörter-Text erfasst wurde. Dafür gibt es jetzt eine feste
[Vergleichsliste mit 90 Wissenseinheiten](steel-reference-baseline.md): drei aus
jedem der 30 Abschnitte, einschließlich Bedingungen, Aufzählungen, Mengen,
Vergleichen und Rückverweisen. Jede Einheit hat einen unveränderten Originalabsatz
als Beleg und eine Beschreibung der erwarteten Bedeutung.

Die Liste wurde aus dem Text formuliert und vor der Zuordnung zu Ergebnis-IDs
eingefroren. Codex kannte aber die früheren Projektergebnisse. Dies ist daher
**keine verblindete, externe oder vollständige fachliche Referenzprüfung**.
Bewertet wird die Treue zum gegebenen Text, nicht dessen externe Richtigkeit.
Die Auswahl ist eine feste Entwicklungsstichprobe, kein repräsentativer Test für
beliebige Themen oder eine Mindesteignung bestimmter Modellgrößen.

Eine Einheit kann mehrere Kanten benötigen. Sie zählt erst als vollständig,
wenn alle genannten Teilbeziehungen und Einschränkungen enthalten sind.
Teilweise Abdeckung zählt nicht als vollständig. Schwer darstellbare Aussagen
bleiben im Nenner. Die Zuordnung wurde semantisch vorgenommen und ist mit
Ergebnis-IDs und Begründungen gespeichert; ein Textähnlichkeitswert entscheidet
nicht über die Richtigkeit.

## Abdeckung des eingefrorenen Ergebnisses

| Ergebnis | Wissenseinheiten |
|---|---:|
| Vollständig abgedeckt | **21 / 90 (23,3 %)** |
| Teilweise abgedeckt | **5 / 90** |
| Nicht abgedeckt | **64 / 90** |

47 der 50 akzeptierten Kanten tragen zu diesen Einheiten bei. Die übrigen drei
betreffen andere belegte Aussagen und sind deshalb keine Fehler. Aus der
Abdeckungsquote folgt keine Präzisionsquote für sämtliche gespeicherten Aussagen.
Der Vergleichsstand enthält auch die vorher dokumentierten manuellen Eingriffe;
die 23,3 % sind **keine rein automatische Extraktionsleistung**.

Beispiele:

| Quellaussage | Befund |
|---|---|
| Kaltwalzen kann Maßhaltigkeit und Oberflächenbeschaffenheit eines Blechs beeinflussen. | Beide Kanten einschließlich Möglichkeit vorhanden. |
| Die Werkstoffangabe hilft bei Fertigung, Reparaturen und späterer Wiederverwendung. | Zwei von drei Teilbeziehungen vorhanden; Wiederverwendung fehlt. |
| Der Elektrolichtbogenofen nutzt elektrische Energie zum Aufschmelzen metallischer Einsatzstoffe. | Energienutzung vorhanden, der genannte Zweck fehlt. |
| Roheisen enthält deutlich mehr Kohlenstoff als viele gebräuchliche Stähle. | Vergleich einschließlich Richtung und Bezugsgruppe fehlt. |
| Nichtrostende Stähle enthalten mindestens 10,5 Massenprozent Chrom. | Vollständige Mengenbeziehung fehlt. |
| Wenn Wasserstoff Eisenoxide reduziert, entsteht Wasser. | Bedingte Beziehung fehlt. |

„Keine offenen Review-Punkte“ ist somit kein Nachweis dafür, dass der Text
vollständig gelernt wurde. Fehlende Kandidaten und endgültig zurückgestellte
Aussagen müssen zusätzlich sichtbar bleiben.

## Lokaler Stabilitätstest

Vor dem ersten Modellaufruf wurden **12 belegte Aussagen und 12 gezielt
verfälschte Varianten** festgelegt. Die Varianten vertauschen Rollen, entfernen
Bedingungen, verstärken Möglichkeiten zu Tatsachen oder setzen einen falschen
Gegenstand ein. Erwartetes Urteil, Paarzuordnung und Begründung werden dem Modell
nicht mitgeteilt. Die Kandidaten behalten in jedem Durchlauf dieselben IDs.

Verwendet wurden das lokal installierte `qwen3.5:9b`, Quantisierung `Q4_K_M`,
Ollama `0.40.21`, Audit-Prompt `nss-quality-audit-de-v40`, Temperatur 0 und
deaktiviertes Thinking gemäß bestehender NSS-Anfrage. Der Modell-Digest lautet
`6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7`.
Die allgemeine Grenze blieb 0,98; die bestehende Ausnahme ab 0,95 verlangt
weiterhin einen vollständigen regelbasierten Belegnachweis.

Der Test übernimmt die produktiven Audit-Funktionen einschließlich ihrer bereits
vorhandenen begrenzten Nachprüfungen. Er misst die **Abschlussprüfung als
Komponente**, keine neue Extraktion und keinen vollständigen Lernlauf. Auch
regelbasiert gesperrte Gegenproben werden dem Modell vorgelegt, um dessen eigene
Fehler zu erkennen. Sie können dadurch nicht freigegeben werden. In einem normalen
Audit würden diese Kandidaten vor den Modellpaketen aussortiert; Paketaufteilung
und Modellantworten können dort anders ausfallen.

| Anordnung | Belegte Aussagen freigegeben | Falsche Varianten freigegeben | Falsche Varianten zunächst vom Modell mit `pass` bewertet | Laufzeit |
|---|---:|---:|---:|---:|
| Ursprüngliche Reihenfolge, Pakete mit 8 | 9 / 12 | 0 / 12 | 4 / 12 | 23,187 s |
| Identische Wiederholung, Pakete mit 8 | 9 / 12 | 0 / 12 | 4 / 12 | 16,358 s |
| Umgekehrte Reihenfolge, Pakete mit 8 | 10 / 12 | 0 / 12 | 2 / 12 | 16,085 s |
| Fest gemischte Reihenfolge, Pakete mit 4 | 10 / 12 | 0 / 12 | 4 / 12 | 17,303 s |
| Einzeln | 10 / 12 | 0 / 12 | 4 / 12 | 27,398 s |

Gesamtzeit der fünf Messdurchläufe: **100,331 Sekunden**. Einrichtung,
Referenzannotation und Dokumentation sind darin nicht enthalten. Die identische
Wiederholung ist ein vorab festgelegter Messpunkt, kein Versuch, ein günstiges
Urteil zum Lernen auszuwählen. Kein Durchlauf wird per Mehrheitswahl oder
„bestes Ergebnis“ zum Lernplan erklärt.

Neun richtige Kandidaten bestanden in allen fünf Anordnungen. Ein richtiger
Kandidat wechselte zwischen Freigabe und Zurückstellung. Bei sieben der 24
Kandidaten wechselte das anfängliche Modellurteil; bei 21 änderte sich dessen
Konfidenz. Dieselben Gegenproben wurden fünfmal geprüft: **0 von 60** bestand die
geprüfte Kombination aus Audit-Regeln und Modellgrenzen. Das ist keine Garantie
für andere Aussagen. Das Modell allein gab bei **18 von 60** Gegenproben `pass`
aus; einige dieser falschen Urteile trugen sogar die Konfidenz 1,0.

## Konkrete Fehlerquellen und nächste Arbeit

1. **Belegumfang:** Die richtigen Aussagen „Wirkung des Anlassens hängt von
   Dauer ab“ und „erforderliche Temperatur hängt vom Bauteil ab“ wurden in allen
   Anordnungen regelbasiert gesperrt. Der Beleg enthielt jeweils den vollständigen
   Absatz. Die bestehenden Rückverweisregeln verlangen jedoch genau den kürzeren
   zusammenhängenden Belegausschnitt. Eine zusätzliche Abschlusserklärung ließ
   den Nachweis scheitern. Ein separater, rein regelbasierter Vergleich mit dem
   unveränderten kürzeren Originalausschnitt bestätigt diese Ursache; es wurde
   dafür keine neue Modellfreigabe gesucht.
2. **Kandidat und Modalität:** Bei `Kaltwalzen --KANN_BEEINFLUSSEN-->
   Maßhaltigkeit eines Blechs` las das Modell in zwei Anordnungen fälschlich
   `BEEINFLUSST` und lehnte die korrekte Möglichkeitsaussage ab. In drei anderen
   Anordnungen bestand sie. Im selben festen Test stehen richtige und absichtlich
   verstärkte Varianten; die genaue Kandidatenzuordnung muss zuverlässig bleiben.
3. **Prüfwege stimmen nicht überall überein:** Der Gegenprobe „Koks trägt zur
   Reduktion bei“ fehlt der Bereich „im traditionellen Hochofenprozess“.
   Die automatische Vorprüfung erkennt dies ausdrücklich. Der deterministische
   Audit-Vorschritt meldet dagegen keinen Fehler. In diesem Versuch wurde die
   Aussage trotzdem nicht freigegeben. Diese Lücke sollte geschlossen werden,
   bevor man sich auf hohe Modellkonfidenz verlässt.

Die nächste Verbesserung sollte deshalb die erforderlichen Originalspannen und
ihre Rückverweise auch **innerhalb längerer Belege** nachweisen und die
Geltungsbereichsprüfung zwischen Vorprüfung und Audit vereinheitlichen. Dabei
müssen nachfolgende Einschränkungen, Verneinungen, andere Akteure und Absatzgrenzen
weiterhin beachtet werden. Einen längeren Beleg einfach abzuschneiden oder
Konfidenzgrenzen zu senken wäre keine Lösung. Diese Änderung ist in der hier
dokumentierten Messung noch nicht enthalten.

Danach folgen die bereits identifizierten Teilaufzählungen und Prozesszwecke.
Für jede Änderung bleiben die 90 Referenzeinheiten und die falschen Gegenproben
fest; zusätzlich braucht es andere Formulierungen und ein bisher ungenutztes
Thema. Eine bessere Stahlquote allein belegt keine allgemeine Verbesserung.

## Nachprüfung mit Audit v41

Nach Commit `bae1236` wurden die zwei abgegrenzten Regelfehler korrigiert:

- Ein vollständiger Rückverweis kann innerhalb eines längeren Belegs erkannt
  werden. Der Zusatztext muss einer der vollständig verstandenen Formen einer
  Abschlusserläuterung entsprechen; unbekannte Ergänzungen bleiben gesperrt.
  Der vollständige Originalbeleg bleibt im Modellaufruf erhalten.
- Fehlende Prozessbedingungen und unterbrochene Bezüge werden in Vorprüfung
  und Abschlussaudit gleich geprüft. Der Audit bekommt dafür die verifizierte
  Originalquelle. Eine nachfolgende Einschränkung im selben Absatz darf nicht
  durch einen kürzeren zitierten Ausschnitt verschwinden.

[Genaue Grenzen und Beispiele](qualified-claims.md#rückverweise-innerhalb-längerer-belege).
Review v70 und Audit v41 verhindern die Wiederverwendung einer alten Freigabe.
Methodische Ergänzung vom 16. Dezember: Frühere Kontrollmessungen konnten
erwartete Urteile über sprechende Kandidatenkennungen verraten. Ab Audit v47
ersetzt NSS diese Kennungen vor dem Modellaufruf und im Antwortschema durch
neutrale Nummern. Die gespeicherten Rohprotokolle verwenden nach der Antwort
wieder die ursprünglichen IDs; das ist keine Darstellung der übertragenen IDs.
Der aktuelle [Holzvergleich mit 50 Kontrollfällen](validation-wood-audit-20261216.md)
misst diese korrigierte Schnittstelle. Historische Zahlen bleiben erhalten,
gelten aber nicht als vollständig blinde Messung.

Die 24 Kandidaten, ihre Belege, Labels, Reihenfolgen und die 90 Referenzeinheiten
wurden für die Nachprüfung nicht geändert. Es gab wieder genau die fünf
vorgegebenen Durchläufe, keine Auswahl des günstigsten Ergebnisses.

| Anordnung | Richtige Freigaben vorher | Richtige Freigaben v41 | Falsche Freigaben v41 | Laufzeit v41 |
|---|---:|---:|---:|---:|
| Ursprüngliche Reihenfolge, Pakete mit 8 | 9 / 12 | 8 / 12 | 0 / 12 | 26,456 s |
| Identische Wiederholung, Pakete mit 8 | 9 / 12 | 8 / 12 | 0 / 12 | 18,316 s |
| Umgekehrte Reihenfolge, Pakete mit 8 | 10 / 12 | 10 / 12 | 0 / 12 | 17,107 s |
| Fest gemischte Reihenfolge, Pakete mit 4 | 10 / 12 | 11 / 12 | 0 / 12 | 18,695 s |
| Einzeln | 10 / 12 | 12 / 12 | 0 / 12 | 28,227 s |

Gesamtzeit: **108,801 Sekunden**. Über alle Anordnungen bleiben es **49 von 60**
richtigen Freigaben; vorher waren es ebenfalls 49. Die Zahl der richtigen
Kandidaten mit wechselnder Freigabe steigt von einem auf fünf. Es besteht somit
**kein Nachweis einer insgesamt stabileren oder höheren Ausbeute**. Die
unterschiedlichen Prüfkontexte liefern weiterhin andere Modellurteile, obwohl
die expliziten Regelfehler behoben sind. Temperatur 0 garantiert hier keine
gleichbleibenden semantischen Urteile.

Die beiden langen Rückverweise sind nun in allen Anordnungen technisch zulässig.
„Wirkung des Anlassens hängt von Dauer ab“ besteht fünfmal, die Temperatur-
Bauteil-Beziehung dreimal; in zwei Anordnungen verweigert das Modell weiterhin
eine ausreichende Freigabe. Andere richtige Kandidaten verlieren zeitweise ihre
Freigabe durch falsche Richtungslesung oder Konfidenzen unter 0,95. Diese Werte
wurden nicht angehoben und negative Urteile nicht überstimmt.

Die unvollständige Koks-Aussage wird jetzt ausdrücklich vor dem Modellaufruf
gesperrt. Im Komponententest wird sie weiterhin als Gegenprobe dem Modell
gezeigt, zählt aber niemals als Freigabe. Erneut bestand keine der 60 geprüften
falschen Varianten die gesamte Abschlusslogik; das Modell allein bewertete
weiterhin 18 davon mit `pass`. Dies bleibt eine kleine gezielte Stichprobe.

**143 Belegtests, die vollständigen Ingestion-Tests und 11 Auswertungstests
bestanden.** Die zusätzlichen Tests umfassen andere Stoff- und Prozessnamen,
verlorene Bedingungen, falsche Besitzer, nachträgliche Einschränkungen,
erfundene Belegteile und Absatzgrenzen. Die ursprüngliche Wissensdatenbank,
Testkataloge und festen Referenzen blieben bytegleich. Die Abdeckung des
eingefrorenen 50-Kanten-Ergebnisses bleibt unverändert bei 21 vollständigen,
5 teilweisen und 64 fehlenden Einheiten; es wurde nichts neu gelernt.

Der nächste Schwerpunkt ist die stabile Zuordnung von Kandidat, Relation und
Modellurteil in Gruppen. Die bessere Einzelprüfung ist ein messbarer Ansatzpunkt,
belegt aber noch keine allgemeine Überlegenheit für große Texte oder andere
Themen. Der Standard wird nach dieser einen Stichprobe nicht pauschal umgestellt.
Die Nachprüfungen liegen lokal in
`build/learning-evaluation-20261209/stability-v41/`; die dokumentierte
[Ergebnisdatei](steel-audit-observations-20261209.json) enthält beide Versuche.

## Nachvollziehen und erneut messen

Die folgenden Befehle gelten für einen **Quellcode-Checkout**, nicht für das
kompakte Releasepaket. `python` muss auf eine passende Python-Installation zeigen.
Die Referenzauswertung benötigt weder Ollama noch eine Wissensdatenbank:

```powershell
python .\tools\learning_evaluation.py coverage .\tests\data\steel-reference-v1.json .\tests\data\steel-coverage-baseline-v1.json .\tests\data\steel-baseline-v1.review.json .\build\steel-coverage.json
```

Auszug der tatsächlichen Ausgabe:

```json
{
  "units": 90,
  "full": 21,
  "partial": 5,
  "missing": 64,
  "full_fraction": 0.23333333333333334,
  "accepted_review_items": 50,
  "accepted_items_linked": 47,
  "accepted_items_outside_sample": 3
}
```

Der echte Modelltest benötigt laufendes Ollama, den gebauten NSS-Core und eine
ruhende Testdatenbank mit passendem Schema und Relationskatalog. Der angegebene
Katalog wird in einen neuen Ergebnisordner kopiert. Für den dokumentierten Lauf
lag die Testkopie bereits aus dem vorherigen Stahltest vor:

```powershell
python .\tools\learning_evaluation.py stability .\tests\data\steel-audit-probes-v1.json --database .\build\steel-references-20261208\before-commit.db --binary .\build\Release\nss.exe --output .\build\steel-stability-new --model qwen3.5:9b --timeout 900
```

Beispiel für Fortschritt und einen Ergebnisabschnitt:

```text
original-8: batch 1/3
...
singleton: batch 24/24
```

```json
{
  "layout": "singleton",
  "supported": 12,
  "admitted_supported": 10,
  "admitted_unsupported": 0,
  "initial_model_pass_unsupported": 4,
  "seconds": 27.398
}
```

Ein vorhandener Experimentordner wird nicht überschrieben. Bei einem abgebrochenen
Versuch bleiben bereits erhaltene Antworten in `.partial.json` sichtbar; ein
unvollständiger Durchlauf erhält keine Gesamtbewertung. Eine erneute Messung muss
einen neuen Ordner verwenden. Die obigen Zahlen sind Beobachtungen dieses Laufs,
keine garantierte Ausgabe zukünftiger Modellaufrufe.

Die Auswertungslogik lässt sich ohne Modell testen:

```powershell
python .\tests\learning_evaluation_tests.py
```

```text
Ran 11 tests
OK
```

Die Tests prüfen unter anderem Originalbelege, vollständige Nenner,
ID-Zuordnung bei geänderter Reihenfolge, unveränderte Eingabedateien,
Unterscheidung zwischen Modellfehler und blockierter Freigabe sowie die Ablehnung
unvollständiger Messläufe. Sie sind zusätzlich als
`nss_learning_evaluation_tests` in CTest eingetragen. CTest startet keinen Ollama-Lauf.

## Dateien und Unverändertheit

- [Referenz](../tests/data/steel-reference-v1.json), einschließlich Quellenabsätzen;
  Entwurf: [Authoring-Datei](../tests/data/steel-reference-v1.authoring.json).
- [Explizite Abdeckungsbewertung](../tests/data/steel-coverage-baseline-v1.json)
  und [eingefrorene 50 akzeptierte Kanten](../tests/data/steel-baseline-v1.review.json).
- [Feste Modellgegenproben](../tests/data/steel-audit-probes-v1.json).
- [Gemessene Urteile und Versuchsmetadaten](steel-audit-observations-20261209.json),
  ohne lokale Datenbank oder persönliche Dateipfade.
- Lokale Rohantworten, Nachprüfungen, Anfragepakete, Modell- und Code-Prüfsummen:
  `build/learning-evaluation-20261209/stability-run1/`.
- Belegdiagnose und Datenbank-Prüfsummen:
  `build/learning-evaluation-20261209/quote-diagnostics.json` und `invariants.json`.

Die Referenz-Prüfsumme ist
`f4ee827c6320858808f84a8413a31f88829797736218cd1057f125a380489c92`,
die Gegenproben-Prüfsumme
`037b28dd61c20ea6ec606435c9fc72c247cd7969b97084322f96ea0b26b3f65a`.
Bewertungen werden an genau diese Eingabestände gebunden. Geänderte Quellen,
Ergebnisse oder Referenzen dürfen nicht still mit alten Bewertungen verglichen werden.

Der Stahltext blieb mit genau 5.000 Wörtern unverändert. Die echte Wissensdatenbank
und die verwendete Katalogkopie blieben bytegleich. Der Test speicherte kein Wissen. Ein erster Verbindungsversuch aus der
eingeschränkten Ausführungsumgebung erreichte Ollama nicht; er lieferte keine
Modellantworten und ist nicht Teil der fünf Messungen. Der anschließend erlaubte
lokale Lauf führte alle fünf vollständig aus.
