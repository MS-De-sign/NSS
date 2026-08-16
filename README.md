# NeuroFS 0.3 Core

Kleiner C++17-Graphspeicher mit SQLite-Backend. Nodes besitzen ID, Typ und Namen;
gerichtete Edges speichern Relation, Gewicht, Confidence und Zugriffsmetadaten.
Version 0.3 ergänzt den 0.2-Recall um quellenunabhängige, nachvollziehbare Evidenz.
Unterstützende und widersprechende Informationen verändern Assoziationsgewicht und
Confidence, ohne jemals Node-Identitäten zu verschmelzen.

## Bauen und testen

Voraussetzungen sind CMake 3.20+ und ein C++17-Compiler. Das Repository enthält die
offizielle SQLite-Amalgamation 3.53.4 unter `third_party/sqlite/sqlite3.c` und
`sqlite3.h`; CMake verwendet automatisch diese lokale Fassung. Werden die beiden
Dateien entfernt, sucht CMake stattdessen ein installiertes
SQLite3-Development-Paket.

```sh
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

Unter Visual Studio kann für den Build zusätzlich `--config Release` und für CTest
`-C Release` angegeben werden.

## CLI

Ohne `--db` wird die Datei `neurofs.db` im aktuellen Verzeichnis verwendet.

```sh
neurofs --db knowledge.db node create person Ada
neurofs --db knowledge.db node get-or-create concept Computing
neurofs --db knowledge.db link create 1 2 pioneered --weight 2.5 --confidence 0.95
neurofs --db knowledge.db recall 1
neurofs --db knowledge.db recall 1 --depth 3
```

Strukturierte Evidenz kann aus beliebigen vorgeschalteten Analyzern stammen:

```sh
neurofs --db knowledge.db source get-or-create document report.pdf --independence-key publisher-a --reliability 0.9
neurofs --db knowledge.db item get-or-create 1 page-4 sha256:abc123
neurofs --db knowledge.db evidence observe 1 1 2 ERZEUGT support --confidence 0.95
neurofs --db knowledge.db evidence list 1
```

Beispielausgabe von `recall`:

```text
2    concept    Computing    ->pioneered    weight=2.5    confidence=0.95    access_count=1    score=2.375    depth=1
```

`node get-or-create <type> <name>` trimmt den Identitätsschlüssel und vergleicht ihn
ohne Beachtung der ASCII-Groß-/Kleinschreibung. Der Anzeigename des zuerst angelegten
Nodes bleibt unverändert erhalten. `node create` bleibt verfügbar, weist normalisierte
Duplikate aber zurück.

`recall <node-id>` bleibt als kompatibler Depth-1-Aufruf erhalten.
`recall <node-id> --depth N` traversiert direkte und indirekte Verbindungen in
beiden Richtungen, vermeidet Zyklen und liefert jeden Zielknoten nur über seinen
besten Pfad. Für einen Pfad gilt:

```text
score = Produkt(weight * confidence) * 0.85^(Tiefe - 1)
```

Die Ergebnisse sind absteigend nach Score sortiert. `last_access` und
`access_count` werden pro Recall genau einmal auf allen Edges aktualisiert, die in
mindestens einem zurückgegebenen Bestpfad liegen. Nur untersuchte Edges und Edges in
unterlegenen Pfaden bleiben unverändert. Namen mit Leerzeichen müssen der Shell
entsprechend in Anführungszeichen stehen.

## Evidenzbasiertes Lernen

Eine Quelle ist nicht auf Websites beschränkt. `kind` kann unter anderem ein
Dokument, Gespräch, Sensor, Dateisystemobjekt, eine Datenbank, API oder Website
bezeichnen. Ein Informationsobjekt identifiziert eine konkrete Version über
externe Referenz und Inhaltshash.

Jede Evidenz unterstützt eine gerichtete Relation oder widerspricht ihr. Wiederholte
Information verstärkt die Werte mit abnehmendem Zusatznutzen. Quellen mit gleichem
`independence_key` werden als potenziell abhängig behandelt; Kopien einer
Ausgangsquelle zählen daher nicht wie unabhängige Bestätigungen. Eine veränderte
Quellen-Reliability berechnet alle betroffenen Edges neu.

`weight` beschreibt die Assoziationsstärke, `confidence` die Unterstützung der
konkreten Behauptung und der Recall-Score die momentane Pfadaktivierung. Ein
Widerspruch senkt die Confidence, bleibt aber vollständig mit Herkunft erhalten.

NeuroFS analysiert in 0.3 noch keine Rohdaten selbst. Ein Analyzer oder Agent
extrahiert Konzepte und Aussagen und übergibt sie an diese generische Evidenz-API.
Recall und Lernen verschmelzen niemals Nodes und persistieren keine indirekten Pfade
als neue Fakten. Die verbindlichen Regeln stehen in
[docs/architecture-0.3.md](docs/architecture-0.3.md).

Details und Constraints sind in [docs/database-schema.md](docs/database-schema.md)
dokumentiert; [docs/schema.sql](docs/schema.sql) enthält das vollständige SQL-Schema.

SQLite ist gemeinfrei (Public Domain). Quelle der eingebundenen Amalgamation:
[sqlite.org/download.html](https://sqlite.org/download.html).
