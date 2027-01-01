# NeuroFS 0.5: austauschbare Text-Ingestion

[English](architecture-0.5.en.md) · [Dokumentation](README.md)

NeuroFS 0.5 ergänzt eine Orchestrierungsschicht außerhalb des C++-Cores. Der Core
bleibt ein deterministischer Graph- und Evidenzspeicher und kennt weder Prompts noch
Modelle, API-Schlüssel oder Anbieter.

```text
Text oder .txt-Datei
        |
        v
deterministisches Chunking
        |
        v
austauschbarer Analyzer
        |
        v
validierte Claim-Vorschau
        |
        v  --commit
Source + InformationItem + Evidence
        |
        v
NeuroFS-Core und SQLite
```

## Vorschau ist der Standard

`tools/neurofs_ingest.py` analysiert Eingaben zunächst ohne Schreibzugriff auf die
Wissensdatenbank. Erst `--commit` legt Quellen, Informationsobjekte, Nodes, Edges und
Evidenz über die vorhandene 0.4-Schnittstelle an. Wiederholte Übernahmen derselben
Quelle und Inhaltsversion bleiben durch die bestehenden Datenbankinvarianten
idempotent.

Die Eingabe wird nur im Speicher verarbeitet. NeuroFS persistiert weiterhin keine
Rohtexte. Für jeden Abschnitt wird lediglich ein SHA-256-Hash als
Informationsobjekt gespeichert.

## Analyzer-Protokoll

Ein externer Analyzer ist ein lokaler Prozess. Er erhält genau ein JSON-Dokument über
`stdin`:

```json
{
  "protocol": "neurofs-analyzer/1",
  "job_id": "...",
  "source": {
    "kind": "file",
    "locator": "C:\\Wissen\\feuer.txt",
    "name": "feuer.txt"
  },
  "chunk": {
    "index": 1,
    "count": 3,
    "external_ref": "chunk-0001"
  },
  "text": "Feuer erzeugt Wärme."
}
```

Die Antwort ist ein Array oder ein Objekt mit `claims`:

```json
{
  "claims": [
    {
      "subject_type": "concept",
      "subject_name": "Feuer",
      "relation": "ERZEUGT",
      "object_type": "concept",
      "object_name": "Wärme",
      "stance": "support",
      "extraction_confidence": 0.9
    }
  ]
}
```

Der Prozess wird ohne Shell gestartet. Dadurch sind Analyzerpfad und Argumente
getrennt, und Texte werden nicht als Kommando interpretiert. Jeder Abschnitt darf
höchstens 500 Aussagen erzeugen.

## Identitätsschutz

Jede Aussage erzeugt nur eine gerichtete, typisierte Kante. Nodes werden niemals
verschmolzen. Besonders starke Identitätsrelationen wie `same_as` oder
`identical_to` weist die Ingestion-Schicht zurück, sofern der Analyzer sie nicht mit
`explicit_identity: true` als ausdrücklich in der Quelle behauptet kennzeichnet.
Auch dann bleibt die Aussage eine normale, belegte Kante und führt keine technische
Verschmelzung aus.

Gemeinsame Nachbarn, ähnliche Namen und Recall-Pfade reichen niemals für eine
Identitätsbehauptung. Damit kann weiterhin gelten:

```text
Feuer   --GIBT_AB--> Wärme
Heizung --FUEHRT_ZU--> Wärme
```

ohne dass `Heizung` und `Feuer` gleichgesetzt werden.

## Fortsetzen und Deduplizieren

Der Jobschlüssel wird aus Quellenkennung, Hash des vollständigen Inhalts und
Analyzerkennung berechnet. Nach jedem übernommenen Abschnitt schreibt die
Orchestrierung einen kleinen JSON-Status nach
`%LOCALAPPDATA%\NeuroFS\ingestion`. Er enthält nur Hashes, Kennungen, Zähler und
abgeschlossene Abschnittsnummern, niemals den Rohtext.

Ein abgebrochener Auftrag setzt an den noch nicht abgeschlossenen Abschnitten fort.
Ein vollständig abgeschlossener Auftrag wird ohne erneute Analyse als
`already_completed` gemeldet. `--force` führt den Analyzer erneut aus; die
Evidenzinvarianten verhindern dennoch doppelte Datensätze.

## Eingebaute Referenzanalyse

Der Analyzer `simple-de-v1` erkennt nur eine kleine Menge expliziter deutscher
Satzmuster. Er dient als offline nutzbare Referenz, als End-to-End-Test und als
Fallback für kontrollierte Eingaben. Seit NSS 1.1 kann der eingebaute
Ollama-Adapter freie Texte durch ein lokales Modell analysieren. Externe Prozesse
verwenden weiterhin dasselbe Protokoll. Dadurch kann ein Analyzer ausgetauscht
werden, ohne Schema oder Core zu ändern.

Beispiel für die lokale 1.1-Analyse:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

```text
NSS-Ingestion preview: 3 Aussagen Vorschau
```

Konfiguration und Sicherheitsgrenzen stehen in
[`architecture-1.1.md`](architecture-1.1.md).

## Bewusste Grenzen der ersten 0.5-Stufe

- keine PDF-, HTML- oder URL-Extraktion,
- kein eingebauter Cloud-Anbieter und keine API-Schlüsselverwaltung,
- keine automatische Übernahme ohne `--commit`,
- keine Speicherung von Rohdokumenten,
- keine implizite Concept Resolution über Namensähnlichkeit,
- keine grafische Review-Oberfläche.

Diese Grenzen halten den ersten Schritt prüfbar. PDF und Websites werden später zu
Textadaptern vor derselben Ingestion-Schnittstelle; ein Anbieteradapter ersetzt nur
die Analysefunktion.

## Praxisbeispiel: Text zuerst prüfen

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme. Feuer benötigt Sauerstoff."
```

Beispielausgabe, gekürzt:

```text
committed: false
chunks: 1
claims: 2
Feuer --ERZEUGT--> Wärme
Feuer --BENÖTIGT--> Sauerstoff
```

Die Datenbank ist nach dieser Vorschau unverändert. Erst der bestätigte Aufruf
schreibt beide Claims gemeinsam:

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme. Feuer benötigt Sauerstoff." --commit
```

```text
committed: true
new_nodes: 3  new_edges: 2  new_evidence: 2
```

Bei einer Datei wird `text` lediglich durch `file .\wissen.txt` ersetzt. Erkennt der
kleine Referenz-Analyzer keinen eindeutigen Satz, meldet die Vorschau null Claims,
statt eine Relation zu erraten.
