# NSS · Lern- und Abrufschnittstellen

[English](api-1.0.en.md) · [Dokumentation](README.md)

[Aktuelle Befehlsreferenz](manual.md) · [Alle MCP-Werkzeuge](manual.md#mcp) · [Lernbeispiel mit Ollama](getting-started.md#a)

NSS enthält absichtlich kein Sprachmodell. Ein vorgeschalteter Analyzer – etwa
Codex, der lokale Ollama-Adapter, eine andere KI oder der mitgelieferte
Regel-Analyzer – zerlegt flüchtigen Text in gerichtete Claims. Der Core entscheidet
nicht, was ein Satz bedeutet; er
validiert Identitäten, Relation, Provenienz, Evidenz und Transaktion und kann das
gespeicherte Netz anschließend nachvollziehbar durchsuchen.

## Empfohlener Ablauf

```text
Rohtext (nur beim Analyzer)
        ↓  neurofs-analyzer/1
typisierte Claims
        ↓  bei Ollama: nss-review/1, Entscheidungen und Abschlussprüfung
freigegebene Claims
        ↓  neurofs_learning_plan / learn batch
schreibgeschützter Lernplan
        ↓  ausdrückliche Bestätigung
atomarer Commit
        ↓
activate / context / answer / explain
```

Die Vorschau und der Commit verwenden denselben Core-Pfad. Der einzige Unterschied
ist `--commit`. Dadurch gelten bei der Vorschau dieselben Normalisierungs-,
Relations-, Identitäts- und Evidenzregeln wie beim späteren Schreiben.

## Protokolle

| Protokoll | Richtung | Zweck |
|---|---|---|
| `neurofs-analyzer/1` | NSS → externer Analyzer | Quellenausschnitt und Metadaten zur Claim-Extraktion |
| `neurofs-learn/1` | Client → C++-Core | Quelle, Informationseintrag und höchstens 500 Claims |
| `nss-learn/2` | Client → C++-Core | Auch Aussagen mit strukturierten Einschränkungen in `qualifiers` |
| `neurofs-learn-report/1` | C++-Core → Client | Vorschau oder Commit mit Änderungen und Claim-Ergebnissen |
| `nss-learn-rollback-report/1` | C++-Core → Client | Validierte Vorschau oder atomarer Rückbau eines Lernobjekts |
| `neurofs-ingest-report/1` | Analyzer-Orchestrator → Client | Mehrteiliger Analyseauftrag, Chunkstatus und Lernberichte |
| `nss-review/1` | lokaler Review-Speicher | Kandidaten, Probleme und menschliche Entscheidungen vor dem Lernen |
| `nss-review-progress/1` | temporärer lokaler Speicher | fertige Analyseabschnitte bis zur vollständigen Prüfliste |
| `neurofs-answer/1` | Antwortschicht → Client | Belegte direkte Fakten und getrennte indirekte Assoziationen |
| `neurofs-context/1` | Antwortschicht → KI-Client | Kompaktes Kontextpaket mit Confidence, Evidenz und Pfaden |

Neue optionale Felder dürfen innerhalb einer Protokollversion ergänzt werden.
Bestehende Felder behalten Typ und Bedeutung. Eine inkompatible Änderung benötigt
eine neue Versionsnummer. Ein unbekanntes Eingabeprotokoll wird abgelehnt.

`nss-review/1` ist kein Core-Wire-Protokoll und wird nicht über MCP übertragen. Es
ist das lokale, fortsetzbare Dateiformat des NSS-1.2-Prüfmenüs. Erst beim Abschluss
übersetzt die Python-Brücke die freigegebenen Aussagen in einen Lernplan.
Enthält eine Aussage das Feld `qualifiers`, wählt sie `nss-learn/2`.
Ohne dieses Feld bleibt `neurofs-learn/1` gültig.
Die [Beispiele für qualifizierte Aussagen](qualified-claims.md) zeigen das Format.

`nss-review-progress/1` ist ein interner, an Job-ID, Inhaltshash, Analyzer-ID und
Abschnittszahl gebundener Zwischenstand. Er enthält die bereits normalisierten
Ergebnisse fertiger Hauptabschnitte, aber keinen vollständigen Rohtext. Nach dem
erfolgreichen Schreiben von `nss-review/1` wird er entfernt. Clients müssen dieses
temporäre Format nicht selbst erzeugen.

## Eingebauter Ollama-Adapter in 1.1

Der Ollama-Adapter ist eine Implementierung vor denselben stabilen Protokollen. Er
sendet jeden Abschnitt an `/api/chat`, verlangt eine strukturierte Antwort und
übergibt die Claims anschließend an die vorhandene Validierung.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama --json
```

Gekürzte Beispielausgabe:

```json
{
  "protocol": "neurofs-ingest-report/1",
  "status": "preview",
  "analyzer_id": "ollama:nss-ollama-de-v21:http://127.0.0.1:11434:qwen3.5:9b",
  "proposed_claims": 3
}
```

Es entsteht kein neues Protokoll und keine neue Schreibberechtigung. Ohne
`--commit` bleibt die Datenbank unverändert. Details stehen in
[`architecture-1.1.md`](architecture-1.1.md).

## Automatische Vorprüfung und Gedächtnisabgleich in 1.4

`--auto-review` ergänzt dieselben stabilen Dateien und Berichte um optionale
Zähler und Metadaten. Es führt kein neues Core-Protokoll und keine neue
Schreibberechtigung ein.

Das Prüfmodell erhält ausschließlich vorvalidierte Claims in Paketen von höchstens
acht. NSS 1.4 ergänzt jeden Kandidaten um ein internes `nss-memory-context/1`-Objekt.
Es enthält ausschließlich read-only Knoten-/Alias-Treffer, exakte Kanten,
Evidenzzählungen und höchstens acht Nachbarkanten. Das schemaerzwungene Ergebnis
ergänzt `candidate_id`, `decision`, `evidence_quote`, `review_confidence` und
`reason` um `memory_classification` und `memory_reason`. Technisch gesperrte
Kandidaten umgehen diesen Modellaufruf. Seit NSS 1.4.2 erhält die Zweitprüfung auch
deterministisch gültige Relationsvorschläge. Ihre Antwort ist nur ein Hinweis für
die manuelle Gruppenentscheidung und kann den Vorschlag weder automatisch annehmen
noch ablehnen.

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama --auto-review --review --json
```

Gekürzte Beispielausgabe:

```json
{
  "protocol": "neurofs-ingest-report/1",
  "status": "review_required",
  "auto_accepted_count": 8,
  "auto_rejected_count": 2,
  "manual_review_count": 2,
  "review_item_count": 12,
  "coverage_sentence_count": 1,
  "coverage_retry_count": 1,
  "memory_comparison_counts": {
    "new": 4,
    "supports_existing": 3,
    "contradicts_existing": 1,
    "related_existing": 2,
    "possible_alias": 1,
    "unclear": 1
  },
  "runtime_seconds": 877.482,
  "runtime_display": "00:14:37.482"
}
```

`runtime_seconds` misst den aktuellen CLI-Aufruf mit einer monotonen Uhr;
`runtime_display` stellt denselben Wert als `HH:MM:SS.mmm` dar. Bei einem aus einem
Zwischenstand fortgesetzten Auftrag wird nicht die Zeit früherer Aufrufe addiert.

NSS 1.4.16 ergänzt zwei optionale Abdeckungszähler. `coverage_sentence_count`
bezeichnet vollständige Quellsätze mit starkem Relationssignal, für die der erste
Durchgang keinen Kandidaten erzeugt hatte. `coverage_retry_count` zählt die dafür
ausgeführten gezielten Nachläufe. Die Sätze erhalten dadurch nur eine zweite
Extraktionschance; sämtliche Validierungen bleiben unverändert.

NSS 1.4.17 ergänzt keine neuen Berichtsfelder. Vor der Extraktion kann der Adapter
bis zu 24 kanonische Konzeptnamen als interne Schreibhinweise bestimmen, wenn deren
vollständige Wortfolge im aktuellen Quellabschnitt vorkommt. Diese Hinweise sind
weder Bestandteil des öffentlichen Protokolls noch Evidenz. `--no-memory-context`
schaltet neben dem nachgelagerten Gedächtnisabgleich auch diese Vorabhinweise für
einen A/B-Test ab.

NSS 1.4.18 ergänzt ebenfalls keine Berichtsfelder. Passive Absorption, relative
Benennungen und artikelabhängige deutsche Adjektivformen werden innerhalb der
bestehenden technischen Kandidatenprüfung normalisiert oder abgelehnt. Analyzer-,
Review- und Lernprotokoll bleiben kompatibel.

NSS 1.4.19 ergänzt ebenfalls keine Berichtsfelder. Die erweiterten Passiv-,
Satzrollen-, Eintrittsverb- und Knotengrammatikprüfungen laufen innerhalb des
bestehenden Screenings. Die öffentlichen Protokolle bleiben unverändert.

NSS 1.4.20 ergänzt ebenfalls keine Berichtsfelder. Ein technisch gesperrter
Satzrollenfehler darf denselben Quellsatz einmal in den bereits vorhandenen
Abdeckungsnachlauf aufnehmen. `coverage_sentence_count` und
`coverage_retry_count` erfassen diesen Nachlauf weiterhin ohne Protokolländerung.

NSS 1.4.21 begrenzt die rollenbedingte Teilmenge eines Nachlaufs intern auf zwei
Quellsätze pro Abschnitt. Die vorhandenen Abdeckungszähler behalten ihre Bedeutung;
Clients benötigen keine Anpassung.

NSS 1.4.22 ergänzt ebenfalls keine Berichtsfelder. Die Prüfung zusammenhängender
Quellphrasen, mehrteiliger Adjektivformen und der ursprünglichen
Aufzählungsidentität läuft ausschließlich innerhalb des bestehenden Screenings und
der lokalen Zweitprüfung. Die öffentlichen Protokolle bleiben unverändert.

NSS 1.4.25 ergänzt ebenfalls keine Berichtsfelder. Reparierte Kurzformen und
abgetrennte Ortszusätze verwenden die vorhandenen Felder
`normalized_subject_name_from` beziehungsweise `normalized_object_name_from`.
Die zusätzlichen `0.95`-Freigaben und Konsistenzwiederholungen bleiben vollständig
im bestehenden `auto_review`-Objekt.

NSS 1.4.26 ergänzt ebenfalls keine Berichtsfelder. Neue kanonische Relationen
verwenden die vorhandene Claim-Struktur. Eine beleggebundene Umformung kann wie
bisher `mapped_relation_from` enthalten, beispielsweise
`REICHT_BIS_NACH → ERREICHT` oder `ERHOEHT → ERHOEHT_SICH_UM`.
Automatische Freigaben ab `0.95` verwenden weiterhin
`threshold_override: "explicit_literal_binding"`.

NSS 1.4.27 ergänzt ebenfalls keine Berichtsfelder und ändert kein öffentliches
Protokoll. Fordert ein Claim den generischen Typ `concept` an und existiert genau
ein gleichnamiger Spezialknoten, zeigen `subject.type` beziehungsweise
`object.type` im Lernbericht dessen tatsächlich wiederverwendeten Typ. Bei mehreren
kanonischen Treffern wird kein Lernbericht committed; der Batch bricht atomar als
Identitätsmehrdeutigkeit ab. Im lokalen Review enthält das vorhandene
`auto_review.automatic_guard`-Feld den Hinweis auf die betroffenen Node-IDs und
Typen.

NSS 1.4.24 ergänzte ebenfalls keine Berichtsfelder. Grammatische Rollen,
Streuungsmechanismen und passive Messformulierungen werden vor der vorhandenen
Review-Ausgabe geprüft beziehungsweise kanonisiert. Die zusätzlichen sicheren
`0.95`-Freigaben für `UNTERSUCHT` und `WIRD_BEZEICHNET_ALS` verwenden weiterhin
die bestehenden `auto_review`- und `threshold_override`-Felder.

Die Regeln aus NSS 1.4.23 bleiben erhalten. Klammerphrasen,
Relationsabbildungen und zusätzliche eng begrenzte Freigaben verwenden vorhandene
Claim- und `auto_review`-Strukturen. Bei einer Freigabe unter der globalen Schwelle
enthält `threshold_override` abhängig vom Fall `explicit_literal_binding`,
`explicit_duration` oder `explicit_causative_clause`.

Wird eine bereits vorhandene Prüfliste ohne `--force` wiederverwendet, meldet der
Bericht `status: "review_reused"` und `existing_review_reused: true`. Dabei findet
kein Analyzer-Aufruf statt. Ein erzwungener Neulauf verwendet eine neue `job_id`
mit Suffix `-r2`, `-r3` usw., sodass ältere `nss-review/1`-Dokumente erhalten
bleiben. Diese optionalen Berichtsfelder ändern keine Protokollversion.

Seit NSS 1.4.4 stammen `review_item_count`, `auto_accepted_count`,
`auto_rejected_count` und `manual_review_count` aus der tatsächlich geschriebenen,
deduplizierten Review-Datei. Die optionalen
`pipeline_counts_before_final_review` sind reine Diagnosewerte vor diesem letzten
Zusammenführungsschritt. Clients verwenden für Entscheidungen immer die
öffentlichen Endzähler.

Automatisch angenommene Kandidaten besitzen weiterhin dieselbe Claim-Struktur. Vor
der Annahme verlangt 1.4.4 zusätzlich eine eingebaute deterministische Belegregel.
Runtime- und Custom-Relationen bleiben im stabilen Protokoll gültig, werden aber
nicht unbeaufsichtigt automatisch angenommen. Bei einer eindeutigen lokalen
Pronomenauflösung kann `evidence_quote` mehrere unmittelbar aufeinanderfolgende
Originalsätze enthalten; der Ausschnitt bleibt wortgetreu und auf 600 Zeichen
begrenzt.

In `nss-review/1` besitzen automatisch entschiedene Items ein vorhandenes
`decision`-Objekt mit `automatic: true`. Die Kandidaten-Metadaten enthalten Modell,
Promptversion, Prüfsicherheit, Begründung, Kandidaten-ID, Gedächtnisklassifikation
und den verwendeten begrenzten Gedächtnisausschnitt. NSS 1.4.2 ergänzt
`candidate_kind` zur Unterscheidung von Claims und Relationsvorschlägen. Bei der
eng begrenzten Freigabe einer expliziten strukturellen Aufzählung steht außerdem
`threshold_override: "explicit_structural_enumeration"` in den Metadaten. Nicht
verstandene optionale Felder dürfen ältere Clients ignorieren. Einzelheiten stehen in
[`architecture-1.4.md`](architecture-1.4.md).

NSS 1.4.12 ergänzt die ebenso eng begrenzte Kennzeichnung
`threshold_override: "explicit_literal_binding"`. Sie gilt für wörtlich und
richtungsgenau gebundene Aussagen, die alle deterministischen Prüfungen bestanden
haben. Seit NSS 1.4.14 umfasst diese Ausnahme neben `DIENT_ZU` und
`HAT_VORRANG_VOR` auch `VERHINDERT`. Eine Sicherheit von mindestens `0.95` genügt
dann für die automatische Freigabe. Alle normalen automatischen Freigaben behalten
den globalen Standardwert `0.98`.

Eine ebenso eindeutig gebundene Entstehungsaussage wie `X entsteht durch Y` kann
seit NSS 1.4.14 mit
`threshold_override: "explicit_formation_cause"` ab `0.95` freigegeben werden.
Diese Ausnahme setzt die vorhandene Richtungs-, Rollen-, Modalitäts- und
Belegprüfung nicht außer Kraft.

NSS 1.4.13 ändert das Review-Protokoll nicht. Wenn ein universeller Determinierer
aus einem Modellkandidaten entfernt wurde, kann der Claim zur Nachvollziehbarkeit
das optionale Feld `normalized_subject_name_from` oder
`normalized_object_name_from` enthalten. Beispiel:

```json
{
  "subject_name": "Gebirgstypen",
  "normalized_subject_name_from": "Alle Gebirgstypen"
}
```

Die Entstehungsnormalisierung kann analog `reversed_relation_from` und
`mapped_relation_from` enthalten. Ältere Clients dürfen diese optionalen
Diagnosefelder weiterhin ignorieren.

Widersprechen sich `decision` und `reason` der lokalen Zweitprüfung, fragt NSS
genau diesen Kandidaten einmal separat erneut ab. Das Ergebnis kann im
`auto_review`-Objekt die optionalen Diagnosefelder `consistency_retry: true` und
`previous_decision` enthalten. Schlägt die Wiederholung technisch fehl, kann
zusätzlich `consistency_retry_error` gesetzt sein. Bleibt die Antwort inhaltlich
widersprüchlich, wird der Kandidat nicht automatisch angenommen, sondern bleibt
zur manuellen Entscheidung offen.

NSS 1.4.15 verwendet dieselben Felder auch, wenn eine Begründung erkennbar mitten
im Satz endet. Meldet Ollama `done_reason: "length"`, gilt selbst ein syntaktisch
gültiges JSON-Objekt als unvollständig und wird mit einem größeren Ausgabelimit
wiederholt. Nach ausgeschöpften Wiederholungen bleibt der Kandidat über die
vorhandenen Felder `verifier_fallback` und `verifier_error` offen. Die
Protokollstruktur ändert sich dadurch nicht.

Das optionale boolesche Diagnosefeld `reviewer_evidence_quote_ignored` zeigt seit
NSS 1.4.15 an, dass die Zweitprüfung den bereits exakt validierten Beleg
paraphrasiert oder verkürzt zurückgab. NSS behält dann den ursprünglichen,
wortgetreuen Beleg. Subjekt, Relation, Objekt und Entscheidung werden dadurch
nicht verändert.

Bei einem Relationsvorschlag setzt NSS zusätzlich `advisory_only: true` sowie
`verifier_decision` und `verifier_reason`. Das wirksame `decision` bleibt immer
`review`, bis ein Mensch die Gruppe zuordnet, freigibt, bearbeitet oder ablehnt.

NSS 1.4.1 ergänzt die lokale CLI-Operation `review recheck`. Sie erzeugt aus einem
noch nicht manuell bearbeiteten `nss-review/1`-Dokument einen neuen Auftrag. Das
Original bleibt unverändert; es finden keine Extraktionsanfragen statt:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> --json
```

```json
{
  "extraction_requests": 0,
  "reused": false,
  "review_path": ".../<neue-job-id>.review.json",
  "review": {
    "job_id": "<neue-job-id>",
    "pending_count": 70
  }
}
```

Das abgeleitete Dokument enthält zusätzlich `parent_job_id` und ein `recheck`-Objekt
mit Zeitpunkt, Reviewer-ID und `extraction_requests: 0`. Ein identischer Aufruf kann
mit `reused: true` antworten und erzeugt dann keine weitere Ollama-Anfrage.

Bei `source.kind: "file"` lädt NSS 1.4.5 `source.locator` erneut und verlangt, dass
`sha256` des vollständigen Textes weiterhin `content_hash` entspricht. Neue
Prüflisten tragen außerdem die optionalen Herkunftsfelder
`source.maximum_chunk_size` und `source.chunk_count`. Sie ändern das Protokoll nicht
und dürfen von älteren Clients ignoriert werden. Ein automatisch angenommener Beleg
muss als unveränderter Ausschnitt im verifizierten Quelltext vorkommen. Alte
Auslassungsbelege dürfen nur durch genau einen eindeutigen Originalsatz ersetzt
werden.

NSS 1.4.2 ergänzt maschinenlesbare Relationsgruppen. `review groups` liefert für
jeden offenen vorgeschlagenen Relationsnamen Anzahl, Item-IDs, Zuordnungsvorschläge
und höchstens drei Beispiele:

```powershell
.\scripts\analyze.ps1 review groups <job-id> --json
```

```json
{
  "groups": [
    {
      "relation": "KOOPERIERT_MIT",
      "count": 5,
      "item_ids": ["c0002-relation-0001", "c0002-relation-0002"],
      "suggested_relations": ["KORRELIERT_MIT", "VERBUNDEN_MIT"],
      "suggestion_basis": "lexical_only",
      "examples": [
        {
          "subject_name": "Klimatologie",
          "object_name": "Physik",
          "evidence_quote": "..."
        }
      ]
    }
  ]
}
```

Eine nichtinteraktive Gruppenentscheidung verwendet `review decide-group`. Sie
liefert unter anderem `group_relation`, `action`, `target_relation`, `changed_count`
und die tatsächlich entschiedenen `item_ids`. Bei einer ungültigen Zuordnung wird
kein Item der Gruppe verändert.

```powershell
\.\scripts\analyze.ps1 review decide-group <job-id> KOOPERIERT_MIT `
  --action map --relation VERBUNDEN_MIT --json
```

Zulässige Aktionen sind `map`, `approve-new` und `reject`. Bei `map` ist
`--relation` erforderlich. Bei `approve-new` muss eine vollständige kontrollierte
Relationsdefinition mitgegeben werden. Die interaktive Oberfläche fragt diese
Angaben schrittweise ab.

`suggestion_basis: "lexical_only"` ist eine Sicherheitsgrenze: Vorschläge beruhen
nur auf Ähnlichkeit der Relationsnamen. Sie sind keine semantische Empfehlung und
dürfen nicht automatisch als gleichbedeutend behandelt werden.

## Review-Rückrollbericht in 1.4.3

Ein abgeschlossener Review kann zuerst ohne Schreibzugriff geprüft werden:

```powershell
.\scripts\analyze.ps1 review rollback <job-id> --json
```

Gekürzte Beispielausgabe:

```json
{
  "rollback": {
    "protocol": "nss-learn-rollback-report/1",
    "information_item_id": 32,
    "source_id": 10,
    "can_commit": true,
    "committed": false,
    "evidence_removed": 71,
    "edges_removed": 63,
    "edges_recomputed": 8,
    "nodes_removed": 66,
    "source_removed": true,
    "relations_removed": ["BEEINFLUSST_NICHT"],
    "relations_retained": [],
    "backup": null
  }
}
```

Mit `--commit` wird vor der Core-Transaktion automatisch ein SQLite-Backup erzeugt.
Danach besitzt der Review den Status `rolled_back` und der Bericht enthält das
zusätzliche Objekt `backup`. Die erwarteten Zähler stammen aus dem ursprünglichen
`neurofs-learn-report/1`. Stimmen sie nicht mehr mit der aktuellen Datenbank
überein, bricht der Core ohne Änderung ab.

Neu erzeugte Kanten werden nur entfernt, wenn sie noch ausschließlich von diesem
Informationsobjekt belegt sind und die eindeutigen Lern-Priors `base_weight=0` und
`base_confidence=0.5` besitzen. Frühere Kanten werden behalten und aus der
verbleibenden Evidenz neu berechnet. Nur durch diesen Import verwaiste Knoten sowie
damals freigegebene, nun unbenutzte Relationen werden entfernt.

## Lernmanifest

Pflichtfelder sind `protocol`, `source.kind`, `source.locator`,
`item.external_ref`, `item.content_hash` und mindestens ein Claim mit
`subject_name`, `relation` und `object_name`. Optionale Standardwerte sind:

- Node-Typen: `concept`
- Quellen-Reliability: `1.0`
- Evidenzhaltung: `support`
- Extraktionssicherheit: `1.0`

Die CLI liest ein höchstens 8 MiB großes UTF-8-JSON-Manifest. Ein Batch enthält
höchstens 500 Claims. Ohne `--commit` wird der vollständig berechnete Plan
zurückgerollt:

```powershell
.\scripts\nss.ps1 --json learn batch .\docs\examples\network.json
.\scripts\nss.ps1 --json learn batch .\docs\examples\network.json --commit
```

Der Bericht enthält immer `committed`, `source`, `item`, `changes`, `claim_count`,
`claims` und `identity_merged`. Jede Claim-Antwort enthält die aufgelösten Nodes,
die kanonische Relation, vorherige und aktuelle Edge-Werte, den Änderungstyp und
die resultierende Evidenz. Vorschau-IDs sind vorläufig und dürfen nicht gespeichert
oder als dauerhafte Referenz verwendet werden.

## MCP-Vertrag

| Werkzeug | Schreibt Fachwissen? | Verwendung |
|---|---:|---|
| `neurofs_learning_plan` | Nein | Claims mit den echten Core-Regeln prüfen und Änderungen anzeigen |
| `neurofs_remember` | Ja | Einen bestätigten Claim atomar speichern |
| `neurofs_remember_batch` | Ja | Einen bestätigten Claim-Batch atomar speichern |
| `neurofs_resolve` | Nein | Vorhandene Identitäten und kuratierte Aliasse auflösen |
| `neurofs_activate` / `neurofs_context` | Nur Zugriffsmetadaten | Relevante Assoziationen abrufen |
| `neurofs_answer` | Nur Zugriffsmetadaten | Direktes und indirektes Wissen getrennt beantworten |
| `neurofs_explain` | Nein | Evidenz und Herkunft einer Edge anzeigen |

Für einen interaktiven KI-Client ist der sichere Normalfall:

1. Text außerhalb des Cores analysieren.
2. `neurofs_learning_plan` mit den erkannten Claims aufrufen.
3. Änderungen und insbesondere Widersprüche dem Benutzer zeigen.
4. Erst nach Bestätigung dieselben Daten an `neurofs_remember_batch` senden.

`neurofs_remember` bleibt für bestehende Clients kompatibel. Beide Schreibwerkzeuge
liefern jetzt denselben versionierten Änderungsbericht wie die CLI. Ein identischer
Wiederholungsaufruf ist idempotent.

## Identitäts- und Datenschutzgrenzen

- Die Wissensdatenbank enthält Aussagen und Quellenangaben mit Inhaltshash.
  Prüflisten können zusätzliche Originalzitate und lokale Dateipfade enthalten.
- Ähnlichkeit, gemeinsame Nachbarn und indirekte Pfade erzeugen niemals Identität.
- `Heizung → Wärme ← Feuer` bleibt eine Struktur aus zwei Aussagen und wird nicht zu
  `Heizung IST Feuer`.
- Indirekte Aktivierung wird nicht als neue Edge persistiert.
- Widerspruch überschreibt keine Quelle, sondern bleibt als eigene Evidenz erklärbar.
- Der Core ruft weder Netzwerkdienste noch ein KI-Modell auf.

## Fehler

Die Core-CLI liefert im JSON-Modus bei Fehlern ein Objekt mit `error` auf stderr und
einen von null verschiedenen Exit-Code. MCP übersetzt denselben Fehler in ein
Werkzeugergebnis mit `isError=true`. Bei einem Lernfehler wird die gesamte
Transaktion zurückgerollt; der Client darf denselben korrigierten Batch danach
erneut senden.

## Praxisbeispiel: MCP-Lernvorschau und Commit

Ein Client sendet dieselben Claims zunächst an `neurofs_learning_plan`:

```json
{
  "name": "neurofs_learning_plan",
  "arguments": {
    "source_kind": "document",
    "source_locator": "wissen/feuer.txt",
    "external_ref": "abschnitt-1",
    "content_hash": "sha256:abc123",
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
}
```

Gekürzte Antwort:

```json
{
  "protocol":"neurofs-learn-report/1",
  "committed":false,
  "changes":{"new_nodes":2,"new_edges":1,"new_evidence":1},
  "identity_merged":false
}
```

Nach Bestätigung übergibt der Client unveränderte Argumente an
`neurofs_remember_batch`. Die Antwort hat denselben Aufbau, aber
`"committed":true`. So prüft nicht die KI selbst die Datenbankregeln; Vorschau und
Commit werden beide durch denselben Core validiert.
