# NeuroFS

**Aktueller Stand: 1.0.0**

NeuroFS ist ein experimenteller, lokaler Wissensspeicher. Informationen werden
nicht nur einzeln abgelegt, sondern als gerichtete Beziehungen miteinander
verbunden. Dadurch entsteht ein wachsendes Wissensnetz, das sich ähnlich wie ein
Netz aus Neuronen über Assoziationen durchsuchen lässt.

Ein einfaches Beispiel ist `Feuer`:

```text
Feuer ──ERZEUGT────────> Wärme <────────ERZEUGT── Heizung
   │                       ▲
   ├──ERZEUGT────────> Licht
   └──BENÖTIGT────────> Sauerstoff
```

NeuroFS kann über `Wärme` eine Verbindung zwischen `Feuer` und `Heizung` finden.
Es behauptet deshalb aber niemals, dass eine Heizung Feuer **ist**. Gespeicherte
Fakten, Quellenbelege, Widersprüche und nur vorübergehend aktivierte Pfade bleiben
voneinander getrennt.

NeuroFS enthält kein eigenes Sprachmodell. Der Core arbeitet lokal und kann von
Codex, einer anderen KI, einem regelbasierten Analyzer oder einer eigenen Anwendung
als nachvollziehbares Gedächtnis verwendet werden.

---

## Was ist in Version 1.0 enthalten?

Version 1.0 schließt die erste stabile Core-Phase ab:

- versioniertes SQLite-Schema mit kontrollierten Migrationen,
- Integritätsprüfung, Online-Backup und abgesichertes Restore,
- atomare Lern-Batches mit Vorschau vor dem Schreiben,
- quellenbasierte Unterstützung und sichtbare Widersprüche,
- stabile Protokolle für Analyzer, KI-Clients und MCP,
- erklärbare Antworten mit getrennten Fakten und Assoziationen,
- budgetierte Multi-Hop-Aktivierung für größere Wissensnetze,
- interaktiver 3D-Visualizer für Gesamtnetz, letzte Anfrage und Live-Aktivität,
- reproduzierbare Benchmarks und ein vollständiger End-to-End-Test,
- geprüfte Laufzeitpakete für Windows und Linux.

Embeddings, ein eingebautes Sprachmodell, FUSE und ein Blob-Store sind bewusst
nicht Bestandteil von 1.0.

---

## Wie arbeitet NeuroFS?

| Bestandteil | Bedeutung |
|---|---|
| **Node** | Ein eindeutig gespeicherter Begriff oder ein anderes Objekt |
| **Edge** | Eine gerichtete Beziehung zwischen zwei Nodes |
| **Relation** | Die Bedeutung der Verbindung, beispielsweise `ERZEUGT` |
| **Weight** | Stärke der Assoziation |
| **Confidence** | Unterstützung der konkreten Aussage |
| **Evidence** | Nachvollziehbarer Beleg für oder gegen eine Aussage |
| **Source** | Herkunft, etwa Dokument, Gespräch, Sensor, API oder Website |

Mehrere unabhängige Bestätigungen können eine Aussage stärken. Ein Widerspruch wird
nicht gelöscht: Er bleibt mit seiner Quelle erhalten und senkt nachvollziehbar die
Confidence. Vollständige Dokumente, Webseiten oder Gespräche werden dabei nicht in
die Wissensdatenbank kopiert. Gespeichert werden die extrahierten Aussagen, ihre
Herkunft und ein Inhaltshash.

```text
Rohinformation
      ↓
Analyzer erzeugt gerichtete Claims
      ↓
schreibgeschützte Lernvorschau
      ↓  ausdrückliche Bestätigung
atomarer Commit in SQLite
      ↓
Recall, Aktivierung, Antwort und Visualisierung
```

---

## 3D-Visualizer

Der lokale Visualizer stellt Nodes als Neuronen und Beziehungen als Verbindungen
dar. Er verwendet dieselbe Wissensdatenbank wie der Core und besitzt drei Modi:

- **Gesamtnetz** zeigt das gespeicherte Wissen mit Typ- und Stärkefiltern.
- **Letzte Anfrage** zeigt die zuletzt untersuchten Knoten und Pfade.
- **Live** macht Aktivierungsbahnen während einer laufenden Anfrage sichtbar.

Die Ansicht lässt sich frei drehen, bis 25× zoomen und nach Typen oder Stärke
filtern. Das bloße Betrachten erzeugt keine neuen Fakten und verändert keine
Gewichte.

---

## Schnellstart

Benötigt werden CMake ab 3.20, ein C++17-Compiler, Python 3 und Git. SQLite ist im
Repository enthalten.

```bash
git clone https://github.com/MS-De-sign/NeuroFS.git
cd NeuroFS
```

Windows:

```powershell
.\scripts\build.ps1 -Tests
.\scripts\neurofs.ps1 database version
```

Linux:

```bash
sh scripts/build.sh --tests
sh scripts/neurofs.sh database version
```

Erwartete Ausgabe des zweiten Befehls:

```text
schema_version=1 supported_schema_version=1
```

Die Standarddatenbank liegt unter Windows in
`%LOCALAPPDATA%\NeuroFS\knowledge.db` und unter Linux in
`${XDG_DATA_HOME:-$HOME/.local/share}/neurofs/knowledge.db`.

### Kleines Beispiel

```powershell
.\scripts\neurofs.ps1 node get-or-create concept Feuer
.\scripts\neurofs.ps1 node get-or-create concept "Wärme"
.\scripts\neurofs.ps1 link create 1 2 ERZEUGT --weight 1 --confidence 0.9
.\scripts\neurofs.ps1 recall 1 --depth 2
```

Beispielausgabe, gekürzt:

```text
node 1 [concept] Feuer
node 2 [concept] Wärme
created edge 1: 1 -[ERZEUGT]-> 2 weight=1 confidence=0.9
2  concept  Wärme  ->ERZEUGT  score=0.9  depth=1
```

Die IDs hängen von der verwendeten Datenbank ab. Textanalyse, Lernvorschau,
Antworten, MCP, Visualizer und Datenbankwartung werden mit vollständigen
Beispielausgaben in der Dokumentation erklärt.

---

## Dokumentation

Die ausführliche Dokumentation befindet sich vollständig unter [`docs/`](docs/):

- [Dokumentationsübersicht und Lernpfad](docs/README.md)
- [Installation und erste Schritte](docs/getting-started.md)
- [CLI-Befehle mit Beispielen](docs/cli-1.0.md)
- [Architektur von NeuroFS 1.0](docs/architecture-1.0.md)
- [Stabile Lern- und Abrufschnittstellen](docs/api-1.0.md)
- [Datenbankschema](docs/database-schema.md)
- [Releasepakete](docs/release-1.0.md)
- [Benchmarks](docs/benchmark-1.0.md)
- [Versionsverlauf](docs/version-history.md)

Die älteren Architekturseiten erklären, wie Evidenz, lokaler Betrieb, Textanalyse,
Antworten, Relationssemantik, Konzeptauflösung, Aktivierung und Live-Visualisierung
schrittweise entstanden sind.

---

## Projektstatus

NeuroFS 1.0 ist eine stabile experimentelle Basis und noch kein fertiges
Produktionssystem. Das Ziel ist ein kleiner, schneller und überprüfbarer
Wissensspeicher, dessen Aussagen und Aktivierungspfade Menschen und Programme
nachvollziehen können.

SQLite ist gemeinfrei. Die eingebundene Amalgamation stammt von
[sqlite.org](https://sqlite.org/download.html).
