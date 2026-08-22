# NSS 1.0 – stabile Lern- und Abrufschnittstellen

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
        ↓  optional: nss-review/1 und menschliche Entscheidungen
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
| `neurofs-learn-report/1` | C++-Core → Client | Vorschau oder Commit mit Änderungen und Claim-Ergebnissen |
| `neurofs-ingest-report/1` | Analyzer-Orchestrator → Client | Mehrteiliger Analyseauftrag, Chunkstatus und Lernberichte |
| `nss-review/1` | lokaler Review-Speicher | Kandidaten, Probleme und menschliche Entscheidungen vor dem Lernen |
| `neurofs-answer/1` | Antwortschicht → Client | Belegte direkte Fakten und getrennte indirekte Assoziationen |
| `neurofs-context/1` | Antwortschicht → KI-Client | Kompaktes Kontextpaket mit Confidence, Evidenz und Pfaden |

Neue optionale Felder dürfen innerhalb einer Protokollversion ergänzt werden.
Bestehende Felder behalten Typ und Bedeutung. Eine inkompatible Änderung benötigt
eine neue Versionsnummer. Ein unbekanntes Eingabeprotokoll wird abgelehnt.

`nss-review/1` ist kein Core-Wire-Protokoll und wird nicht über MCP übertragen. Es
ist das lokale, fortsetzbare Dateiformat des NSS-1.2-Prüfmenüs. Erst beim Abschluss
werden erlaubte Claims in einen unveränderten `neurofs-learn/1`-Batch übersetzt.
Dadurch bleiben vorhandene Core-Clients kompatibel.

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
  "analyzer_id": "ollama:neurofs-ollama-de-v1:http://127.0.0.1:11434:qwen3.5:9b",
  "proposed_claims": 3
}
```

Es entsteht kein neues Protokoll und keine neue Schreibberechtigung. Ohne
`--commit` bleibt die Datenbank unverändert. Details stehen in
[`architecture-1.1.md`](architecture-1.1.md).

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
.\scripts\nss.ps1 --json learn batch .\learn.json
.\scripts\nss.ps1 --json learn batch .\learn.json --commit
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

- Textinhalt wird nur gehasht und nicht in der Wissensdatenbank gespeichert.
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
