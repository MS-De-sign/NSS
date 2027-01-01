# NeuroFS 1.0 – Speichersicherheit und atomarer Lernvertrag

[English](architecture-1.0.en.md) · [Dokumentation](README.md)

Dieses Dokument beschreibt die sechs Arbeitspakete von NeuroFS 1.0. Das Release
führt keine automatische Identitätsentscheidung ein. Ziel ist ein wachsender
Wissensspeicher, der versioniert, prüfbar, atomar lernfähig, nachvollziehbar,
messbar und kontrolliert wiederherstellbar ist.

## Schema-Version und Migration

Das aktuelle Schema trägt die Version `1`. Sie steht in `PRAGMA user_version` und
zusätzlich in `schema_migrations`. Frühere NeuroFS-Datenbanken besitzen implizit
Version `0`. Der Core führt die bisherigen idempotenten Tabellen-, Spalten- und
Indexmigrationen jetzt gemeinsam in einer SQLite-Transaktion aus und setzt Version
`1` erst beim erfolgreichen Abschluss.

Eine Datenbank mit einer Schema-Version größer als die vom Core unterstützte Version
wird abgelehnt. Dadurch kann ein älteres Programm keine Datenbank verändern, deren
neuere Struktur es nicht versteht.

## Integritätsprüfung

`database check` verwendet `PRAGMA quick_check` und prüft zusätzlich sämtliche
Fremdschlüssel. `database check --full` verwendet den vollständigeren
`PRAGMA integrity_check`. Beide Varianten verändern keine Fachdaten und liefern auch
als JSON die Schema-Version, den Prüfmodus, Fremdschlüsselverletzungen und konkrete
Fehlermeldungen.

## Backup

`database backup PATH` verwendet die SQLite Online Backup API. Dadurch enthält die
Sicherung einen konsistenten Snapshot, auch wenn die aktive Datenbank WAL verwendet.
NeuroFS schreibt zuerst in eine temporäre Datei im Zielverzeichnis, führt dort eine
vollständige Integritäts- und Fremdschlüsselprüfung aus und benennt sie erst danach
atomar in den gewünschten Namen um. Ein vorhandenes Ziel wird nie überschrieben.

## Restore

`database restore PATH` ist standardmäßig nur eine Vorschau. Sie öffnet die Quelle
schreibgeschützt, prüft das vollständige SQLite-Format, die Fremdschlüssel und die
Schema-Kompatibilität und meldet, ob ein Commit möglich wäre. Eine beliebige andere
SQLite-Datei wird nicht als NeuroFS-Sicherung akzeptiert. Bei einer alten
Schema-Version führt die Vorschau außerdem eine vollständige Probemigration auf einer
temporären Kopie aus.

Erst `database restore PATH --commit` verändert die aktive Datenbank. Unmittelbar
davor erzeugt NeuroFS automatisch eine geprüfte Sicherung mit dem Namensbestandteil
`.pre-restore-...db`. Diese Datei bleibt nach einem erfolgreichen Restore erhalten.
Eine ältere gültige NeuroFS-Sicherung wird während des Restore auf Schema-Version `1`
migriert. Scheitert Restore oder Migration, versucht der Core automatisch, den
ursprünglichen Stand aus der Pre-Restore-Sicherung wiederherzustellen.

Restore bleibt absichtlich eine CLI-Operation mit ausdrücklichem `--commit`. MCP
bietet Integritätsprüfung und Backup an, aber kein ferngesteuertes Restore.

## Atomarer Lernvertrag

Das zweite 1.0-Arbeitspaket bündelt alle Schreibvorgänge eines Informationsobjekts
in einer Transaktion. Der C++-Core erhält Quelle, konkrete Quellenversion und bis zu
500 gerichtete Claims gemeinsam. Quelle, Informationseintrag, neue Nodes, Edges und
Evidenzen werden entweder vollständig geschrieben oder vollständig zurückgerollt.
Ein Fehler in nur einem Claim hinterlässt daher auch keine Datensätze aus den zuvor
geprüften Claims.

Die CLI akzeptiert dafür ein UTF-8-JSON-Manifest mit dem stabilen Eingabeprotokoll
`neurofs-learn/1`:

```json
{
  "protocol": "neurofs-learn/1",
  "source": {
    "kind": "document",
    "locator": "wissen/feuer.txt",
    "independence_key": "publisher-a",
    "reliability": 0.9
  },
  "item": {
    "external_ref": "abschnitt-1",
    "content_hash": "sha256:..."
  },
  "claims": [
    {
      "subject_name": "Feuer",
      "relation": "ERZEUGT",
      "object_name": "Wärme",
      "stance": "support",
      "extraction_confidence": 0.95
    }
  ]
}
```

`learn batch manifest.json` ist eine Vorschau und rollt nach Berechnung des Berichts
zurück. Erst `--commit` schreibt. Die maschinenlesbare Ausgabe verwendet
`neurofs-learn-report/1` und unterscheidet:

- `new_nodes`, `new_edges` und `new_evidence` für wirklich neue Datensätze,
- `strengthened` für zusätzliche Evidenz, die die Edge-Confidence erhöht,
- `weakened` für zusätzliche Evidenz, die sie senkt,
- `unchanged` für einen idempotenten Wiederholungsimport.

Die Vorschau kann vorgeschlagene IDs enthalten; weil ihre Transaktion zurückgerollt
wird, sind diese IDs nicht als dauerhafte Referenzen zu verwenden. MCP
`neurofs_remember` und `neurofs_remember_batch` benutzen denselben Core-Vertrag.
Der Text-Analyzer speichert jeden analysierten Quellenausschnitt als ein atomisches
Informationsobjekt und übernimmt den Änderungsbericht in sein Ergebnis. Mehrteilige
Dokumente bleiben auf Chunk-Ebene fortsetzbar: Ein bereits vollständig gespeicherter
Chunk bleibt bestehen, aber innerhalb eines Chunks gibt es niemals Teilimporte.

Idempotenz bedeutet bewusst nicht, dass ähnliche Texte oder ähnliche Begriffe
zusammengeführt werden. Nur dieselbe Quelle, externe Referenz, derselbe Inhaltshash
und dieselbe Edge ergeben dieselbe Evidenz. Eine neue unabhängige Quelle darf eine
Behauptung stärken oder ihr widersprechen; ihre Herkunft bleibt einzeln erklärbar.

## Stabile Schnittstelle für KI und Analyzer

Das dritte 1.0-Arbeitspaket trennt Planung und Schreiben auch über MCP. Das neue
Werkzeug `neurofs_learning_plan` nimmt denselben Batch wie
`neurofs_remember_batch` entgegen, verwendet aber die Core-Vorschau und verändert
keine Fachdaten. Ein KI-Client kann damit erkannte Aussagen und ihre voraussichtliche
Wirkung anzeigen, bevor er nach einer Bestätigung den identischen Batch speichert.

Analyzer-Eingabe, Core-Lernmanifest, Lernbericht und Ingestion-Bericht besitzen
eigene versionierte Protokollnamen. Die Verträge, Pflichtfelder, Kompatibilitätsregel
und Lese-/Schreibwirkung der MCP-Werkzeuge stehen in
[`api-1.0.md`](api-1.0.md).

## Nachvollziehbare Antworten

Das vierte 1.0-Arbeitspaket macht Widerspruch in der Antwortschicht ausdrücklich
sichtbar. Direkte Fakten enthalten neben Edge-Confidence und Score jetzt getrennte
Listen für unterstützende und widersprechende Evidenz sowie deren Anzahlen und die
Zahl unabhängiger Herkunftsgruppen. Widerspruch entfernt eine Aussage nicht; er
senkt ihre Confidence und bleibt mit Quelle, Fundstelle und Extraktionssicherheit
prüfbar.

`neurofs-answer/1` trennt weiterhin `direct` von `indirect`. Das kompakte
`neurofs-context/1` übernimmt diese Grenze und enthält zusätzlich:

- Confidence, Gewicht und Evidenzübersicht je direktem Fakt,
- eine eigene `contradictions`-Liste,
- den vollständigen Aktivierungspfad indirekter Assoziationen,
- Evidenzübersichten für jede Kante eines indirekten Pfads,
- die verwendeten Quellen und unveränderte Identitätsgrenzen.

Eine indirekte Verbindung kann dadurch erklärt und visualisiert werden, ohne als
Fakt oder Identität formuliert zu werden. `Heizung → Wärme ← Feuer` bleibt ein
Aktivierungspfad und erzeugt keine Aussage `Heizung IST Feuer`.

## Reproduzierbare Größen- und Leistungstests

Das fünfte 1.0-Arbeitspaket ergänzt `tools/neurofs_benchmark.py`. Es verlangt einen
expliziten neuen Datenbankpfad, überschreibt keine Datei und kann sowohl einen
deterministischen Millionengraphen als auch echte atomare Lern-Batches erzeugen.
Gemessen werden Speichergröße, Lerndurchsatz, Recall, budgetierte Activation und die
von SQLite gewählten Nachbarschaftsindizes. Format, Bedienung, lokaler Ausgangswert
und Grenzen stehen in [`benchmark-1.0.md`](benchmark-1.0.md).

## End-to-End-Release-Test

`tests/release_e2e_tests.py` bildet den vollständigen 1.0-Ablauf in einem temporären
Verzeichnis ab. Der feste Text lautet:

```text
Feuer benötigt Sauerstoff. Feuer erzeugt Wärme. Eine Heizung erzeugt Wärme.
```

Der Test prüft zuerst eine schreibgeschützte Analysevorschau und danach den atomaren
Import. Ein erzwungener identischer Wiederholungsimport muss drei unveränderte Claims
und keine neuen Datensätze melden. Anschließend wird aus einer unabhängigen Quelle
ein Widerspruch gegen `Feuer ERZEUGT Wärme` geplant und bestätigt.

Die Antwort muss Unterstützung und Widerspruch getrennt zeigen, eine niedrigere
Confidence verwenden und `Heizung` nur als indirekte Assoziation über `Wärme`
ausgeben. Zusätzlich prüft der Test die Aktivitätsspur und den Datenpfad des
Visualizers, vollständige Datenbankintegrität, Online-Backup, Restore mit
Rückfallsicherung sowie dieselbe Antwort nach der Wiederherstellung. Kein Schritt
greift auf die normale Benutzer-Datenbank zu.

## Invarianten

- Backup und Check ändern weder Nodes noch Edges, Evidenzen oder Zugriffsmetadaten.
- Eine Restore-Vorschau verändert keine Datei.
- Kein Backup überschreibt still eine vorhandene Datei.
- Vor jedem Restore-Commit entsteht ein eigener Rückfallpunkt.
- Schema-Migrationen sind vollständig erfolgreich oder werden vollständig
  zurückgerollt.
- Ein Lern-Batch schreibt alle Claims und ihre Provenienz oder keinen davon.
- Ein identischer Wiederholungsimport erzeugt keine zusätzlichen Datensätze.
- Speicheroperationen erzeugen keine semantischen Fakten und verschmelzen keine
  Identitäten.

## Praxisbeispiel: sicher lernen, prüfen und sichern

Ein neuer Batch wird zuerst ohne Schreibwirkung geplant:

```powershell
.\scripts\neurofs.ps1 --json learn batch .\learn.json
```

```json
{
  "protocol":"neurofs-learn-report/1",
  "committed":false,
  "changes":{"new_nodes":2,"new_edges":1,"new_evidence":1},
  "claim_count":1
}
```

Nach menschlicher oder anwendungsseitiger Prüfung wird derselbe Inhalt bestätigt:

```powershell
.\scripts\neurofs.ps1 --json learn batch .\learn.json --commit
.\scripts\neurofs.ps1 database check --full
.\scripts\neurofs.ps1 database backup .\backup\wissen-1.0.db
```

Beispielausgabe, gekürzt:

```text
committed=true new_nodes=2 new_edges=1 new_evidence=1
database check passed: mode=full schema=1 foreign_key_violations=0
backup created and verified: .\backup\wissen-1.0.db
```

Schlägt ein Claim fehl, steht im Lernbericht `committed=false` und keine der
vorherigen Änderungen des Batches bleibt zurück. Das Backup überschreibt keine
vorhandene Datei.
