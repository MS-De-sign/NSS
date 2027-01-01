# Stahl: eigenständiger Test mit 5.000 Wörtern

[English](validation-steel-5000.en.md) · [Dokumentation](README.md)

**Aktuelle Nachprüfung:** 50 statt 38 bestätigte und in der Testkopie gelernte
Aussagen: 14 neu erschlossen, 36 erneut bestätigt, zwei frühere Aussagen wegen
zu niedriger Audit-Konfidenz zurückgestellt. Die Qualitätsgrenzen sind unverändert.
[Vergleich und Grenzen](#komplexe-rückverweise-und-zurückstellungen).

## Text und Ziel

Der [Testtext](../tests/data/stahl-lerntext-de.txt) wurde am 8. Dezember 2026
eigenständig erstellt. Er enthält exakt **5.000 durch Leerraum getrennte Wörter**,
einschließlich Titel und Abschnittsüberschriften, in 30 Abschnitten. Sein
SHA-256 lautet `82713227096494602702b0834aabafb50ebebeb772a765d897d0e4f224d56627`.
Der Text bleibt während des Tests unverändert.

Themen sind Herstellung, Gefüge, Wärmebehandlung, Legierungselemente, Korrosion,
Fertigung, Prüfung, Anwendungen und Stoffkreisläufe. Die Formulierungen enthalten
auch Bedingungen, Möglichkeiten, Negationen, Mengen, Besitzerbezüge und
Abgrenzungen zwischen Werkstoff, Bauteil, Verfahren und Eigenschaft.

Ziel ist eine vollständig bearbeitete Prüfliste mit bestandenem Abschlussaudit.
„Keine offenen Kandidaten“ bedeutet nicht, dass sämtliche Informationen des Texts
extrahiert wurden. Bestätigungen, begründete Ablehnungen, manuelle Eingriffe und
Abdeckungslücken werden deshalb getrennt ausgewiesen. Eine pauschale Ablehnung
aller offenen Punkte ist kein erfolgreicher Qualitätstest.

## Fachliche Orientierung

Der Eingabetext ist kein kopierter Fachartikel. Einzelne fachliche Eckpunkte
wurden anhand dieser Quellen geprüft; die Quellenlinks werden nicht als Teil
des Lerntexts an den Extraktor übergeben:

- [worldsteel: What is steel?](https://worldsteel.org/about-steel/what-is%20steel/)
  zur Werkstofffamilie und zu grundlegenden Herstellungswegen.
- [worldsteel: Raw materials](https://worldsteel.org/steel-topics/raw-materials/)
  zu Erz, Koks, Schrott und den Einsatzstoffen der beiden Hauptrouten.
- [worldsteel: Breakthrough technologies](https://worldsteel.org/climate-action/breakthrough-technologies/)
  zur Direktreduktion und zur Abhängigkeit der Emissionen vom Herstellungsweg.
- [University of Cambridge, DoITPoMS: Steels](https://www.doitpoms.ac.uk/tlplib/microstructural_exam/steels.php)
  zu Gefügen, Abkühlung und Phasenstabilisierung.
- [TWI: Heat Treatment Services](https://www.twi-global.com/what-we-do/services-and-support/manufacturing-production-support/heat-treatment)
  zu den unterschiedlichen Aufgaben von Wärmebehandlungen.
- [worldstainless: Introduction to stainless steels](https://worldstainless.org/about-stainless/what-are-stainless-steels/introduction-to-stainless-steels/)
  zu Chromgehalt und Werkstofffamilien.
- [worldstainless: Corrosion properties](https://worldstainless.org/about-stainless/properties/corrosion-properties/)
  zur Passivierung und ihren Grenzen.
- [worldsteel: Life cycle assessment in the steel industry](https://worldsteel.org/sustainable-steel/life-cycle-thinking/life-cycle-assessment-in-the-steel-industry/)
  zur Betrachtung mehrerer Lebensabschnitte.

Der NSS-Audit prüft Aussagen gegen den eingefrorenen Eingabetext. Er ist keine
eigenständige fachliche Zertifizierung der beschriebenen Werkstoffe oder Verfahren.

## Versuchsaufbau

Der Test läuft unter NSS 1.4.29 mit `qwen3.5:9b`, Abschnittsgröße 1.600 Zeichen,
Ollama-Zeitlimit 900 Sekunden pro Anfrage und automatischer Zweitprüfung.
Ausgangsstände: Extraktion v48, Zweitprüfung v64, Audit v31. Eine lesend erstellte
Kopie der vorhandenen Wissensdatenbank stellt den bisherigen Kontext bereit.

Alle Testdaten liegen unter `build/steel-validation-20261208/`:

- `knowledge-test.db`: isolierte Kopie für Gedächtnisabgleich und Validierung;
- `reviews/`: ausschließlich die Prüflisten dieses Tests;
- `baseline.json`: Prüfsummen, Zähler und Ausgangsparameter;
- `source.txt`: unveränderte Textkopie;
- `analysis.log`: vollständiger erster Modelllauf.

Der erste Lauf entspricht diesem Aufruf, mit auf das Testverzeichnis gesetzten
Variablen `NSS_DB`, `NSS_INGEST_HOME` und `NSS_ACTIVITY_DIR`:

```powershell
.\scripts\analyze.ps1 file .\tests\data\stahl-lerntext-de.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 --auto-review --review
```

`--review` erstellt die Prüfliste und schreibt noch kein Wissen in die Datenbank.
Für offene Punkte werden die gespeicherten Originalbelege verwendet; unnötige
vollständige Neu-Extraktionen werden vermieden. Jede Korrektur muss allgemeine
Fälle und Gegenbeispiele bestehen, bevor die Abschlussprüfung erneut läuft.

## Ergebnis

### Erster abgeschlossener Stand

Der erste Testlauf ist abgeschlossen. Seine endgültige Prüfliste
`3e361fe98e5d29d15da8` enthält **405 Kandidaten: 21 bestätigt, 384 abgelehnt
beziehungsweise zurückgestellt, 0 offen**. Der Abschlussaudit v36 ist bestanden.
Die Eingabe wurde unverändert gelassen; es gab keine vollständige Neu-Extraktion.
Die Abdeckungssuche ergänzte acht Kandidaten zu den ursprünglichen 397.

| Stand | Bestätigt | Abgelehnt / zurückgestellt | Offen |
|---|---:|---:|---:|
| Erste Analyse | 46 | 327 | 24 |
| Erneute Prüfung nach ersten Korrekturen | 33 | 333 | 31 |
| Erster Abschlussaudit einschließlich neuer Kandidaten | 8 | 353 | 41 |
| Zweiter Abschlussaudit | 10 | 373 | 22 |
| Dritter Abschlussaudit | 23 | 376 | 6 |
| Vierter Abschlussaudit | 15 | 380 | 10 |
| Fünfter Abschlussaudit | 21 | 382 | 2 |
| Sechster Abschlussaudit | **21** | **384** | **0** |

Zwischen den Ständen wurden Regeln korrigiert, Tests ausgeführt und Einzelpunkte
mit Begründung bearbeitet. Ein Audit konnte also auch vorher bestätigte Aussagen
wieder öffnen. Die Zwischenstände wurden erhalten. Dies war **kein vollständig
automatischer Durchlauf**: Der delegierte Test umfasste ausdrücklich dokumentierte
Einzelfallentscheidungen. Von den endgültigen Ablehnungen stammen 328 aus den
automatischen Prüfungen und 56 aus der anschließenden Einzelfallprüfung.

„Abgelehnt“ bedeutet hier nicht durchgehend „fachlich falsch“. Beispielsweise sind
„Ein Zugversuch liefert mechanische Kennwerte“ und „Messungen ergänzen die
Sichtprüfung“ verständliche Belege. Die dazu neu registrierten Runtime-Relationen
erhielten jedoch keine ausreichend abgesicherte abschließende Freigabe. Diese
Fälle sind als **technische Absicherungslücken** protokolliert. Andere Kandidaten
enthielten tatsächlich falsche Rollen, fehlende Bedingungen oder unaufgelöste
Bezüge. Es wurde weder eine allgemeine Schwelle gesenkt noch ein Audit-Veto
übergangen, um die Liste zu schließen.

43 Abdeckungshinweise blieben ohne sicheren zusätzlichen Kandidaten. Das sind
Verdachtsstellen, nicht 43 nachgewiesene fehlende Fakten. Ebenso ist das Verhältnis
21 zu 405 keine gemessene Vollständigkeits- oder Präzisionsquote. Der Test zeigt:
Die Schutzmechanismen funktionieren für die freigegebenen Fälle, die **Ausbeute
und die allgemeine Kontextauflösung müssen noch deutlich besser werden**.

### Laufzeiten auf diesem Rechner

| Schritt | Laufzeit |
|---|---:|
| Erste Analyse einschließlich Zweitprüfung | 15:24,591 |
| Re-Review ohne erneute Extraktion | 03:03,607 |
| Abschlussaudits 1 bis 6 zusammen | 06:21,729 |
| Alle Pipelineaufrufe zusammen | **24:49,927** |
| Davon letzter Abschlussaudit | 00:23,162 |

Entwicklung, manuelle Einzelfallprüfung und Regressionstests sind in diesen
Pipelinezeiten nicht enthalten. Die 23 Sekunden des letzten Audits gelten für
die verbliebenen Aussagen mit wiederverwendeter Abdeckungssuche, nicht für die
gesamte Verarbeitung eines neuen 5.000-Wörter-Texts.

### Speicherung und Abruf

Der atomare Lerntest in `knowledge-test.db` war erfolgreich: **33 neue Knoten,
21 neue Kanten und 21 Quellenbelege**. Der bestehende Stahl-Knoten wurde
wiederverwendet. Ein zweiter identischer Lernaufruf änderte weder die Datenbank
noch die Lernzähler. Ein ansonsten vollständig entschiedener Test-Review ohne
aktuellen Audit wurde vor jeder Datenbankänderung gesperrt.

Geprüfte Abrufe, sinngemäß aus der Testdatenbank:

```text
Stahlschraube --BESTEHT_AUS--> Stahl --INSTANZ_VON--> Werkstoff

Anlassen --FOLGT_AUF--> Abschrecken
  condition: bei vielen gehärteten Stählen

Schwer zugängliche Spalten --KANN_ERSCHWEREN--> Wartung
Schwer zugängliche Spalten --KANN_ERSCHWEREN--> Reinigung
```

Der Abruf über zwei Kanten, die erhaltene Bedingung und beide möglichen
Erschwerungsbeziehungen wurden überprüft. Es wurden keine Identitätskanten und
keine falschen Zunder-Verknüpfungen gelernt. Die Testquelle erhielt für diesen
Integrationstest die ausdrücklich gesetzte Zuverlässigkeit 0,8; das ist eine
Testannahme, keine gemessene fachliche Richtigkeitswahrscheinlichkeit.

Die Originaldatenbank blieb bytegleich, bei Schema 1 und ihren ursprünglichen
1.202 Knoten, 919 Kanten und 931 Belegen. Ihr SHA-256 blieb
`5538ad5822df2d9d12d396d9c3d621ffe22158e3218c7684deee767568da27cf`.
Nur die Testkopie wurde auf Schema 2 migriert und um die Testaussagen ergänzt.

Bestanden: **120 Qualifier-Tests**, die Ingestion-Regressionstests und die neu
gelinkten C++-Coretests. Die zusätzlichen Tests verwenden auch andere Begriffe
als Stahl und prüfen Gegenbeispiele; es gibt keine Freigabeliste für Fachwörter
aus diesem Eingabetext.

### Nachweise im lokalen Testordner

- `initial-review.json`, `rechecked-review.json`, `audited-review-1.json` bis
  `audited-review-5.json`: unveränderte Zwischenstände;
- `manual-decisions.json`, `audit-1-decisions.json` bis `audit-5-decisions.json`:
  Einzelentscheidungen mit Vorher-/Nachher-Zustand und Begründung;
- `final-review-before-learning.json`: vollständig entschiedene Prüfliste mit
  bestandenem Audit vor dem Lernen;
- `storage-validation.json`: Zähler, Integritätsprüfungen, die 21 tatsächlich
  gelernten Aussagen und die vollständigen Abrufantworten;
- `before-commit.db`: Sicherung der Testkopie unmittelbar vor dem Lerntest;
- `analysis.log`, `recheck.log`, `audit-1.log` bis `audit-6.log`: Modellläufe
  einschließlich Laufzeiten;
- `core-tests.log`, `qualifier-tests.log`, `ingest-tests.log`: Regressionsergebnisse.

Diese Dateien enthalten lokale Test- und Gedächtnisdaten und bleiben unter dem
nicht versionierten `build/`-Verzeichnis. Der eingecheckbare Text und dieser
Bericht enthalten die wiederverwendbare Testbeschreibung.

## Im Test gefundene und korrigierte Fehler

- **Zusammengesetzte Wörter:** „Stahl“ in „eine Stahlschraube“ wurde irrtümlich
  als gezählte Komponente gelesen. Wortgrenzen verhindern diese falsche
  Mengenwarnung; echte Angaben wie „zwei Wasserstoffatome“ bleiben geschützt.
- **Satzgrenzen:** Ein vorangehender Satzteil vor „während“ oder „wohingegen“
  darf keine angeblich fehlenden Adjektive für das nachfolgende Subjekt liefern.
- **Ermöglichte Handlung:** „Eine Charge ermöglicht es, Produkte zuzuordnen“
  bedeutet nicht „Charge ermöglicht Produkte“. Die Prüfung berücksichtigt auch
  flektierte Formen wie „Produkten“.
- **Unaufgelöste Bezüge:** Unbestimmte „Reaktionen“, „Wirkung“, „Verhalten“ oder
  „Ergebnis“ werden ohne ausreichenden Bezug nicht automatisch freigegeben.
  Auch „beeinflusst ihre Dauerhaftigkeit“ darf den Besitzer nicht verlieren.
- **Geltungsbereich:** „Anlassen folgt bei vielen gehärteten Stählen auf
  Abschrecken“ behält die vollständige Bedingung an der Kante.
- **Möglichkeiten:** `KANN_ERSCHWEREN` erhält das „kann“ beziehungsweise „können“.
  `KANN_BEEINFLUSSEN` erkennt jetzt ebenfalls die bisher übersehenen Pluralformen.
- **Audit-Auftrag:** Kanonische Verbbedeutungen werden ausdrücklich erläutert.
  „nutzt“ ist bei passenden Satzrollen kein Gegenbeweis zu `VERWENDET`.
  Eine atomare Aussage muss nicht alle anderen unabhängigen Aussagen desselben
  Satzes enthalten; ihre eigenen Bedingungen muss sie vollständig bewahren.
- **Vollständige Satznachweise:** Eng begrenzte Muster prüfen ganze Aussagen
  einschließlich Modalität und vollständiger Begriffe. Eindeutige Listen von
  Einflussfaktoren oder unabhängigen Zielen erlauben einzelne Kanten. „Nur
  gemeinsam“, gleichzeitig aufgezählte Faktoren und Ziele, unklare Besitzer,
  Bedingungen oder vertauschte Rollen erlauben diese Vereinfachung nicht.
  Allgemeine Freigabeschwelle: weiterhin 0,98. Der bereits vorhandene Sonderweg
  verlangt ein positives, widerspruchsfreies Modellurteil ab 0,95 **und** einen
  vollständigen Belegnachweis. Ein solcher Nachweis kann genau eine unabhängige
  Nachprüfung begründen; deren negatives oder weiterhin zu schwaches Urteil
  bleibt sperrend. Frühere und neue Modellwerte werden unverändert protokolliert.
- **Wiederholte Abdeckungssuche:** Ein Cache hält abgeschlossene Rohantworten
  pro unverändertem Suchauftrag fest. Er speichert keine Freigaben. Aktuelle
  Qualitätsregeln laufen erneut, und neue Kandidaten bleiben offen. Quelle,
  Suchsätze, Modell, Server, Relationskatalog, Prompt und Ausgabeschema gehen in
  den Schlüssel ein. Fehlgeschlagene Antworten werden nicht gespeichert.

Die fachliche Bedeutung von „Zunder“ wurde zusätzlich gegen das vorhandene
Gedächtnis geprüft: Entzündliches Zündmaterial und Oxidationsprodukte bei Stahl
sind verschiedene Bedeutungen desselben Wortes. Die vorhandenen Knoten werden
deshalb nicht allein aufgrund des Namens wiederverwendet oder verschmolzen.

## Wiederholte Abschlussprüfung

Nach eigenen Entscheidungen wird derselbe Review erneut geprüft:

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b --ollama-timeout 900
```

Bei einem exakt gleichen Abdeckungsauftrag kann zusätzlich erscheinen:

```text
Abdeckungsprüfung: vorhandene Extraktion wiederverwendet; Qualitätsregeln erneut angewendet
```

Das bedeutet nur, dass die KI dieselben Quellsätze nicht erneut extrahieren muss.
Der Abschlussaudit der bestätigten Aussagen und seine Sperren bleiben aktiv.
Ein neuer Analyseauftrag mit `--force` erhält einen eigenen Review und damit
einen eigenen Cache. Das ist auch sinnvoll, wenn ein Modell unter gleichem Namen
ersetzt wurde und ausdrücklich neue Rohantworten gewünscht sind.

## Verbesserte Wissensausbeute

Am 8. Dezember 2026 wurden die zurückgestellten Kandidaten erneut geprüft. Die
Originaldatei blieb bytegleich bei 5.000 Wörtern. Die Datenbankkopie stammt aus
dem Zustand **vor** dem Lernen der bisherigen 21 Aussagen; die echten Nutzerdaten
und die Artefakte des ersten Durchgangs wurden nicht überschrieben.

Die Untersuchung fand zwei verschiedene Ursachen: Tatsächlich ungeeignete
Modellvorschläge bleiben gesperrt, aber ein falscher Vorschlag hatte bisher oft
auch den belegten Inhalt seines Satzes verdeckt. Hinzu kamen fehlende
Relationsregeln und missverständliche englische Audit-Begründungen.

Änderungen am allgemeinen Lernprozess:

- Vollständig erkannte Quellsätze erzeugen unabhängige Ersatzkandidaten, auch
  wenn bereits ein abgelehnter Modellvorschlag aus diesem Satz existiert.
  Das funktioniert bei einer neuen Analyse und beim vollständigen Recheck einer
  unveränderten Originaldatei. Keine erneute vollständige KI-Extraktion nötig.
- `LIEFERT`, `BEWERTET`, `ERGAENZT`, `SCHUETZT`, `STABILISIERT` und
  `KANN_STABILISIEREN` ergänzen den Katalog. Automatische Regeln verlangen
  vollständige, passende Satzrollen; `STABILISIERT` bleibt vorerst manuell.
- Explizite Prozessbedingungen und mögliche Alternativen bleiben an der
  Aussage erhalten. Ein gekürzter Objektbegriff darf nicht neben dem vollständigen
  Begriff als unbeschränkte Aussage gelernt werden.
- Eng begrenzte Nachbarsatzmuster können Eigenschaftsbesitzer erhalten.
  Mehrdeutige Bezüge, Absatzsprünge und unklare Mengen bleiben gesperrt.
- Audit v38 verlangt die Prüfung der deutschen Originalbegriffe und die
  tatsächliche Richtung der Kandidatenfelder. Falsche Übersetzungen werden
  dadurch weniger wahrscheinlich; kein Modellurteil wird automatisch überstimmt.

Die zusätzlichen Kandidaten durchlaufen Vorprüfung, lokale Zweitprüfung,
Gedächtnisabgleich und unabhängigen Audit. Die Grenzen bleiben **0,98 allgemein**
und **0,95 nur bei positivem, widerspruchsfreiem Modellurteil plus vollständigem
Belegnachweis**. Eine strengere Nutzereinstellung bleibt wirksam.

| Vergleich | Bisher | Nach Verbesserung |
|---|---:|---:|
| Bestätigte, im isolierten Lerntest gespeicherte Aussagen | 21 | **38** |
| Davon gegenüber dem bisherigen Stand zusätzlich | – | **17** |
| Davon bisherige Aussagen erhalten | – | **21 von 21** |
| Kandidaten insgesamt einschließlich Zusatzsuchen | 405 | 428 |
| Abgelehnt oder begründet zurückgestellt | 384 | 390 |
| Offen nach Abschluss | 0 | 0 |

Das sind rund **81 % mehr gespeicherte Aussagen**. Die unterschiedlichen
Kandidatenzahlen entstehen durch 28 wiedergewonnene Kandidaten beim Recheck
und drei zusätzliche Audit-Kandidaten, ausgehend von den 397 ersten Vorschlägen.
Ein falscher Ausgangsvorschlag und sein vollständiger Ersatz können getrennte
Prüfpunkte sein. Das Verhältnis ist deshalb weiterhin keine Messung vollständiger
Textabdeckung oder fachlicher Präzision.

Beispiele für zusätzliche, abschließend bestätigte Beziehungen:

```text
verzinktes Stahlblech --BESITZT--> Stahlgrundwerkstoff
verzinktes Stahlblech --BESITZT--> Zinkschicht
Zugversuch --LIEFERT--> mechanische Kennwerte
Härteprüfung --BEWERTET--> Widerstand gegen das Eindringen eines Prüfkörpers
Messungen --ERGAENZT--> Sichtprüfung
Nickel --KANN_STABILISIEREN--> Austenit

elektrische Energie --WANDELT_UM_IN--> Wärme
  condition: im Ofen
Wasserstoff --KANN_DIENEN_ALS--> Reduktionsmittel
  condition: in geeigneten Verfahren
Reduktionsmittel --BEEINFLUSST--> Emissionen
  condition: Bei der Stahlherstellung
```

Der Wärmeknoten **424** wurde tatsächlich wiederverwendet. Es wurde kein zweites
„Wärme“ erzeugt. Ebenso blieb Stahl der bestehende Knoten 294; keine Identitätskante
und keine falsche Verknüpfung zwischen den verschiedenen Bedeutungen von Zunder
wurden hinzugefügt.

### Prüfung und verbliebene Grenzen

Der Recheck bestätigte zunächst 60 Kandidaten automatisch und ließ 31 offen.
Die anschließende Einzelprüfung entfernte weiterhin unvollständige Besitzerbezüge,
verlorene Einschränkungen und Dubletten. 40 Aussagen gingen in den Audit. Für
Wasserstoff wurde wegen zweier vorhandener Typen gezielt der Stoffknoten 182
gewählt; es fand keine Zusammenführung statt. Das war also **kein vollständig
unbeaufsichtigter Durchlauf**.

Der erste Audit bestätigte 34 Aussagen und lieferte drei weitere Vorschläge.
Nach der verbesserten deutschen Audit-Anweisung wurden 38 bestätigt. Die beiden
Besitzerauflösungen zu Entwässerung und Korrosionsschutz blieben trotz korrekter
Darstellung bei 0,94 und damit unter der bestehenden Freigabeschwelle. Sie wurden
ausdrücklich **zurückgestellt, nicht als falsch bezeichnet**. Der abschließende
Audit bestätigte die verbleibenden 38 Aussagen ohne neue offene Punkte.

47 Abdeckungshinweise verbleiben. Das sind heuristische Verdachtsstellen, keine
47 nachgewiesenen fehlenden Fakten. Lange Rückverweisketten, vergleichende
Mengen, komplexe Mehrfachbeziehungen und mehrdeutige Eigenschaftsbesitzer bleiben
wesentliche Grenzen. Die Verbesserung ist ein Fortschritt, noch kein Nachweis
eines umfassenden automatischen Lernens.

| Gemessener Schritt | Laufzeit |
|---|---:|
| Recheck einschließlich Wiedergewinnung und Zweitprüfung | 05:29,990 |
| Audits 1 bis 3 zusammen | 04:04,476 |
| Pipelineaufrufe dieser Nachprüfung zusammen | **09:34,466** |

Entwicklung, Einzelentscheidungen und Regressionstests sind darin nicht enthalten;
auch ist dies keine Laufzeit für eine vollständige Erst-Extraktion eines neuen Texts.

**126 gezielte Tests, vollständige Ingestion-Tests und neu kompilierte C++-Core-Tests
bestanden.** Der atomare Lerntest erzeugte 57 neue Knoten, 38 Kanten und 38 Belege.
Ein zweiter identischer Lernaufruf blieb bytegleich und erzeugte keine Verstärkung.
Ein vollständig entschiedener Review ohne aktuellen Audit wurde vor jeder
Datenbankänderung gesperrt. Mehrschritt-Abruf, erhaltene Bedingungen und
Knotenwiederverwendung wurden geprüft.

Die Originaldatenbank blieb bytegleich bei 1.202 Knoten, 919 Kanten und 931 Belegen;
ihre oben dokumentierte SHA-256-Prüfsumme ist unverändert. Datenbankschema und Lernprotokoll wurden durch diese
Nachprüfung nicht geändert.

Artefakte: `build/steel-yield-20261208/`, insbesondere `recheck-result.json`,
`before-curation.json`, `audit-preparation-decisions.json`, `after-audit-1.json`
bis `after-audit-3.json`, `final-review-before-learning.json` und
`storage-validation.json`. Abgeschlossener Test-Review: `aa1ce19186db099cae8c`.
Die Testdatenbank erhielt für den Integrationstest Quellenzuverlässigkeit 0,8,
wie im ersten Test; dieser Wert ist eine Testannahme und keine gemessene Wahrheit.

## Komplexe Rückverweise und Zurückstellungen

Die folgende Nachprüfung verwendet weiterhin exakt denselben 5.000-Wörter-Text
und denselben Datenbank-Ausgangsstand. Der Text wurde nicht für die neuen Regeln
vereinfacht. Die vorherigen Testdatenbanken bleiben als Vergleich erhalten.

| Ergebnis | Vorher | Jetzt |
|---|---:|---:|
| Abschließend bestätigt und in der Testkopie gelernt | 38 | **50** |
| Frühere Aussagen erneut freigegeben | – | 36 |
| Zusätzliche Aussagen | – | **14** |
| Frühere Aussagen aktuell zurückgestellt | – | 2 |
| Prüfpunkte insgesamt, einschließlich Ersatzvorschlägen | 428 | 437 |
| Abgelehnt oder begründet zurückgestellt | 390 | 387 |
| Offen nach Abschluss | 0 | 0 |

Der Zuwachs beträgt netto zwölf Aussagen. Die 387 übrigen Prüfpunkte umfassen
falsche, doppelte, unvollständig dargestellte und noch nicht sicher bestätigte
Kandidaten. Sie sind keine Zählung falscher Sätze im Original. Auch dieser Stand
ist keine vollständige Erfassung des gesamten Textwissens.

### Welche zusätzlichen Zusammenhänge erfasst werden

| Bezug | Zusätzliche Aussagen | Erhaltene Einschränkung |
|---|---:|---|
| Aufgaben von Koks: Wärmebereitstellung und Unterstützung der Reduktion | 2 | im traditionellen Hochofenprozess |
| Erforderliche Temperatur und Abkühlung hängen von Zusammensetzung und Bauteil ab | 4 | Beim Härten geeigneter Stähle |
| Wirkung des Anlassens hängt von Temperatur, Dauer und Stahlsorte ab | 3 | bei vielen gehärteten Stählen |
| Entwässerung und Korrosionsschutz beeinflussen die Dauerhaftigkeit der Konstruktion | 2 | Besitzer ausdrücklich erhalten |
| Duplexstähle besitzen ferritische und austenitische Gefügeanteile | 2 | gemeinsames Substantiv vollständig ergänzt |
| Kaltwalzen kann die Maßhaltigkeit eines Blechs beeinflussen | 1 | Möglichkeit und Besitzer erhalten |

Beispiele aus den tatsächlich gespeicherten Testaussagen:

```text
Koks --TRAEGT_BEI_ZU--> Reduktion
  condition: im traditionellen Hochofenprozess

erforderliche Temperatur --HAENGT_AB_VON--> Zusammensetzung geeigneter Stähle
  condition: Beim Härten geeigneter Stähle

Wirkung des Anlassens --HAENGT_AB_VON--> Temperatur
  condition: bei vielen gehärteten Stählen

Korrosionsschutz --BEEINFLUSST--> Dauerhaftigkeit der Konstruktion
Duplexstähle --BESITZT--> ferritische Gefügeanteile
Kaltwalzen --KANN_BEEINFLUSSEN--> Maßhaltigkeit eines Blechs
```

Die Temperatur der Anlasswirkung verweist auf den vorhandenen Knoten
**205 [physical_quantity]**. Die bereits geprüfte Umwandlung elektrischer Energie
in Wärme verwendet weiterhin **424**; Stahl bleibt **294**. Weder eine
Identitätskante noch eine unzulässige Vereinigung der Zunder-Bedeutungen entstand.

### Was am Lernprozess geändert wurde

- Begrenzte Satzfolgen binden einen Aufgabenträger oder einen benannten Vorgang
  an spätere Rückverweise. Alle Zwischensätze und der vollständige Beleg bleiben
  erhalten. Zusätzliche Akteure, Themenwechsel oder Absatzwechsel verhindern
  diese Auflösung. Der Prüfpfad kontrolliert auch die Originalabsatzgrenzen.
- Geteilte Substantive und Eigenschaftsbesitzer in Aufzählungen werden vollständig
  rekonstruiert. Negationen, Alternativen, gemeinsame Voraussetzungen und getrennte
  Besitzer erlauben keine pauschale Aufteilung.
- Beide lokalen Prüfungen erhalten eine mechanisch rekonstruierte Darstellung
  der Rückverweise. Der Audit sieht außerdem die Satzrollen bei vollständig
  erfassten Aufzählungen. Diese Darstellung bestätigt keine Aussage vorab.
- Bei langen Quellen liest die Zweitprüfung vollständige relevante Originalabsätze
  statt bei jedem Teilaufruf den gesamten Text. Getrennte Ausschnitte werden als
  solche markiert; die festen Prüfungen verwenden weiterhin die ganze Quelle.
- Zweitprüfung und Abschlussaudit benutzen dieselbe bestehende Beschreibung der
  Relationsbedeutungen. Das beseitigt einen beobachteten Widerspruch bei „hilft
  bei“ und `TRAEGT_BEI_ZU`, ohne die Relation neu zu definieren.

Die Regeln enthalten keine Liste von Stahlbegriffen. Gegenproben verwenden unter
anderem Proben, Behälter, Maschinen, Filter und Gehäuse. Es bleiben begrenzte
Sprachmuster; beliebige lange Rückverweisketten werden damit noch nicht aufgelöst.

### Prüfung, manuelle Eingriffe und Grenzen

Der überarbeitete Recheck ergab zunächst 62 automatische Bestätigungen, 334
automatische Ablehnungen und 38 offene Punkte. Bekannte unvollständige Varianten
wurden erneut mit ihrem Beleg verglichen. Drei bestehende Aussagen wurden einzeln
geprüft, außerdem die Knotentypen von Wasserstoff und Temperatur ausgewählt.
50 Aussagen gingen in den ersten Audit. Dieser bestätigte alle 14 neuen Aussagen,
stellte jedoch zwei frühere Rollenbeziehungen bei **0,94** zurück:

```text
kohlenmonoxidhaltige Gase --KANN_DIENEN_ALS--> Reduktionsmittel
Wasserstoff --KANN_DIENEN_ALS--> Reduktionsmittel
  jeweils condition: in geeigneten Verfahren
```

Beide bleiben zurückgestellt. Die Mindestgrenze **0,95 mit vollständigem
Belegnachweis** und die allgemeine Grenze **0,98** wurden nicht verändert.
Ein niedriger Wert wird nicht angehoben; eine unveränderte Anfrage wird nicht
wiederholt, um eine günstigere Zahl zu erhalten. Vorherige Testdaten und bestehendes
Wissen wurden dadurch nicht gelöscht.

Zwei Aussagen zur Werkstoffangabe wurden nach der vereinheitlichten Katalogerklärung
gezielt erneut lokal bestätigt. Ein späterer Audit vertauschte die Richtung der
Aussage über Beschichtungen. Nach Ergänzung der mechanischen Rollenanzeige und
einem getesteten, einmaligen Gegenprüfpfad bestand der vollständige Audit v40:
**50 von 50 bestanden, keine neuen offenen Punkte**. Im letzten realen Audit war
keine zusätzliche Gegenprüfung erforderlich. Das Negativurteil im entsprechenden
Regressionstest bleibt ausdrücklich bindend.

Der Lauf erforderte weiterhin protokollierte Einzelentscheidungen. Die 50 Aussagen
sind deshalb kein Nachweis eines vollständig unbeaufsichtigten Lernprozesses.
47 heuristische Abdeckungshinweise verbleiben. Weitere Lücken betreffen unter
anderem Besitzer über Absatzgrenzen, Mengenvergleiche und Beziehungen mit mehreren
gemeinsam erforderlichen Rollen.

| Gemessene Pipelineaufrufe | Laufzeit |
|---|---:|
| Erster Entwicklungsdurchlauf des Rechecks, v67 | 05:33,158 |
| Recheck mit fokussierten Belegen, v68 | 04:50,632 |
| Gezielte Nachprüfung der zwei Katalogfälle, v69 | 00:11,615 |
| Audits 1 bis 3 zusammen | 05:12,803 |
| Überarbeiteter Ablauf ohne ersten Entwicklungsdurchlauf | **10:15,049** |
| Alle Pipelineaufrufe dieser Nachprüfung | **15:48,208** |

Entwicklung, Einzelentscheidungen und Regressionstests sind nicht in diesen Zeiten
enthalten. Es wurde keine vollständige Erst-Extraktion wiederholt. Diese Messung
ist kein allgemeiner Geschwindigkeitsvergleich zwischen Modellgrößen.

**134 gezielte Tests, vollständige Ingestion-Tests und der Windows-Pakettest
bestanden.** Die Paketlisten für Windows und Linux enthalten das neue Modul.
Der reale atomare Lerntest erzeugte 71 neue Knoten, 50 Kanten und 50 Belege in
der getrennten Testkopie. Der zweite identische Lernaufruf blieb bytegleich.
Eine Prüfliste ohne aktuellen Audit wurde vor jeder Datenbankänderung gesperrt.
Mehrschritt-Abruf, vollständige Bedingungen und Knotenwiederverwendung wurden geprüft.

Die Originaldatenbank blieb bytegleich bei 1.202 Knoten, 919 Kanten und 931 Belegen;
auch die Text-Prüfsumme blieb unverändert. Datenbankschema und Lernprotokoll wurden in dieser Nachprüfung nicht geändert.

Artefakte: `build/steel-references-20261208/`, insbesondere `recheck-result.json`,
`audit-preparation-decisions.json`, `catalog-recheck-decisions.json`,
`audit-1-resolution-decisions.json`, `audit-2-resolution.json`,
`final-review-before-learning.json` und `storage-validation.json`.
Abgeschlossener Test-Review: `71bdd0fa9d8d24618152`.
Quellenzuverlässigkeit im Speichertest: weiterhin 0,8 als Testannahme.

## Quellenvergleich und Stabilitätsmessung am 9. Dezember 2026

Der unveränderte Stand mit 50 akzeptierten Kanten wurde anschließend mit einer
vorab festgeschriebenen, aus allen 30 Textabschnitten gebildeten Stichprobe von
90 Wissenseinheiten verglichen. **21 sind vollständig abgedeckt, 5 teilweise,
64 fehlen.** Die Einheiten können mehrere Kanten verlangen. Diese Quote ist
keine Präzisionsmessung, keine vollständige Textinventur und keine Aussage über
eine rein automatische Extraktion; der Vergleichsstand enthält die oben
dokumentierten manuellen Entscheidungen.

Ein fester Komponententest mit 12 richtigen und 12 absichtlich verfälschten
Aussagen ergab je nach Anordnung **9 bis 10 richtige Freigaben** und **keine
falsche Freigabe** in fünf Durchläufen. Das Modell allein bestätigte mehrfach
falsche Varianten; die Audit-Regeln und Freigabegrenzen verhinderten deren
Übernahme. Zwei richtige Rückverweise scheiterten regelbasiert am zusätzlichen
Schlusssatz eines längeren Belegs. Ein weiterer richtiger Kandidat wurde je nach
Anordnung mit seiner falschen Modalitätsvariante verwechselt.

Die [vollständige Messbeschreibung](learning-evaluation.md) enthält Methoden,
Grenzen, Einzelbefunde, Laufzeiten und wiederholbare Befehle. Die
[Quellenvergleichsliste](steel-reference-baseline.md) zeigt alle 90 Einheiten und
ihre Ergebniszuordnungen. Die Messung änderte weder Lernregeln noch Qualitätsgrenzen
und speicherte kein neues Wissen in die echte Datenbank.
