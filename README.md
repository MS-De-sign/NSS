# NeuroFS 0.1 Core

Kleiner C++17-Graphspeicher mit SQLite-Backend. Nodes besitzen ID, Typ und Namen;
gerichtete Edges speichern Relation, Gewicht, Confidence und Zugriffsmetadaten.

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
neurofs --db knowledge.db node create concept Computing
neurofs --db knowledge.db link create 1 2 pioneered --weight 2.5 --confidence 0.95
neurofs --db knowledge.db recall 1
```

Beispielausgabe von `recall`:

```text
2    concept    Computing    ->pioneered    weight=2.5    confidence=0.95    access_count=1
```

`recall <node-id>` liefert sowohl ein- als auch ausgehende direkte Verbindungen,
absteigend nach Gewicht. Dabei werden `last_access` und `access_count` der gelesenen
Edges aktualisiert. Namen mit Leerzeichen müssen der Shell entsprechend in
Anführungszeichen stehen.

Details und Constraints sind in [docs/database-schema.md](docs/database-schema.md)
dokumentiert; [docs/schema.sql](docs/schema.sql) enthält das vollständige SQL-Schema.

SQLite ist gemeinfrei (Public Domain). Quelle der eingebundenen Amalgamation:
[sqlite.org/download.html](https://sqlite.org/download.html).
