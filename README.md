# NeuroFS 0.2 Core

Kleiner C++17-Graphspeicher mit SQLite-Backend. Nodes besitzen ID, Typ und Namen;
gerichtete Edges speichern Relation, Gewicht, Confidence und Zugriffsmetadaten.
Version 0.2 ergänzt normalisierte Concept Resolution und assoziatives Multi-Hop-Recall.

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

Details und Constraints sind in [docs/database-schema.md](docs/database-schema.md)
dokumentiert; [docs/schema.sql](docs/schema.sql) enthält das vollständige SQL-Schema.

SQLite ist gemeinfrei (Public Domain). Quelle der eingebundenen Amalgamation:
[sqlite.org/download.html](https://sqlite.org/download.html).
