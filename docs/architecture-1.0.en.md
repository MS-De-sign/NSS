# NeuroFS 1.0 · Core safeguards, backups and atomic imports

[Deutsch](architecture-1.0.md) · [Documentation](README.md)

The six work packages in NeuroFS 1.0 cover schema migration, data integrity, atomic imports, traceable answers, measurement and recovery. NSS keeps identity decisions explicit as the graph grows.

## Schema version and migration

The current schema is version `1`. It stands in `PRAGMA user_version` and additionally in `schema_migrations`. Previous NeuroFS databases implicitly have version `0`. The core now performs the previous idempotent table, column and index migrations together in an SQLite transaction and only sets version `1` at successful completion.

A database with a schema version larger than the core-supported version is rejected. As a result, an older program cannot change a database whose newer structure it cannot interpret.

## Integrity check

`database check` uses `PRAGMA quick_check` and additionally checks all foreign keys. `database check --full` uses the more complete `PRAGMA integrity_check`. Both variants do not alter any domain data and also provide the schema version, test mode, foreign key violations and specific error messages as JSON.

## Backup

`database backup PATH` uses the SQLite Online Backup API. As a result, the backup contains a consistent snapshot, even if the active database uses WAL. NeuroFS first writes to a temporary file in the target directory, executes a complete integrity and foreign key check, and only then renames it atomically into the desired name. An existing target will never be overwritten.

## Restore

`database restore PATH` is only a preview by default. It opens the source read-protected, checks the full SQLite format, the foreign keys and schema compatibility, and reports whether a commit would be possible. Any other SQLite file is not accepted as NeuroFS backup. For an old schema version, the preview also performs a complete trial migration on a temporary copy.

Only `database restore PATH --commit` changes the active database. Immediately before that NeuroFS automatically creates a verified backup with the name component `.pre-restore-...db`. This file is retained after a successful restore. An older valid NeuroFS backup is migrated to Schema version `1` during the restore. Scheitert Restore or Migration, the core automatically tries to restore the original status from pre-restore backup.

Restore remains deliberately an CLI operation with explicit `--commit`. MCP offers integrity check and backup, but no remote restore.

## Atomic learning contract

The second 1.0 work package bundles all the writing processes of an information object in a transaction. The C++ core receives source, concrete source version and up to 500 targeted claims together. The transaction writes the source, information item, new nodes, edges and evidence together or rolls them all back. An error in only one claim therefore leaves no records from the previously checked claims.

The CLI accepts an UTF-8-JSON manifest with the stable input protocol `neurofs-learn/1`:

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

`learn batch manifest.json` is a preview and rolls back after calculation of the report. Only `--commit` writes. The machine-readable output uses `neurofs-learn-report/1` and distinguishes:

- `new_nodes`, `new_edges` and `new_evidence` for really new records,
- `strengthened` for additional evidence that increases Edge Confidence,
- `weakened` for additional evidence which it lowers,
- `unchanged` for an idempotent repeat import.

The preview may contain proposed IDs. Because their transaction is rolled back, these IDs are not to be used as permanent references. MCP `neurofs_remember` and `neurofs_remember_batch` use the same core contract. The text analyzer stores every analysed source excerpt as an atomic information item and takes the change report into its result. Multi-part documents remain available on the chunk level: an already fully stored chunk remains, but within a chunk there are never partial imports.

Idempotence deliberately does not mean that similar texts or similar concepts are merged. Only the same source, external reference, same content shash and the same edge give the same evidence. A new independent source may strengthen or contradict a claim. Its origin remains individual.

## Stable interface for AI clients and analyzers

The third 1.0 work package also separates planning and writing over MCP. The new tool `neurofs_learning_plan` takes the same batch as `neurofs_remember_batch`, but uses the core preview and does not change any domain data. An AI client can use this to display recognized claims and their expected effect before saving the identical batch after confirmation.

Analyzer input, core learning manifest, learning report and ingestion report have their own versioned protocol names. The contracts, mandatory fields, compatibility rule and read/write effect of the MCP tools are available in [`api-1.0.en.md`](api-1.0.en.md).

## Traceable answers

The fourth 1.0 work package makes contradictions explicitly visible in the response layer. In addition to Edge-Confidence and Score, direct facts now contain separate lists of supporting and conflicting documents, their numbers and the number of independent groups of origin. Objection does not remove a claim. It lowers their confidence and remains verifiable with source, location and extraction security.

`neurofs-answer/1` still separates `direct` from `indirect`. The compact `neurofs-context/1` takes over this limit and additionally contains:

- Confidence, weight and evidence per direct fact,
- a separate `contradictions` list,
- the full activation path of indirect associations.
- Evidence tables for each edge of an indirect path,
- the sources used and unchanged identity boundaries.

An indirect connection can be explained and visualized without being formulated as a fact or identity. `Heizung → Wärme ← Feuer` remains an activation path and does not create a claim `Heizung IST Feuer`.

## Reproducible size and performance tests

The fifth 1.0 work package complements `tools/neurofs_benchmark.py`. It requires an explicit new database path, does not overwrite a file and can generate both a deterministic millions of graphs and real atomic learning batches. It measures memory size, learning throughput, recall, budgeted activation and the neighborhood indices selected by SQLite. Format, operation, local output value and limits are in [`benchmark-1.0.en.md`](benchmark-1.0.en.md).

## End-to-end release test

`tests/release_e2e_tests.py` represents the complete 1.0 run in a temporary directory. The text reads as follows:

```text
Feuer benötigt Sauerstoff. Feuer erzeugt Wärme. Eine Heizung erzeugt Wärme.
```

The test first checks a read-protected analysis preview and then the atomic import. A forced identical repeat import must report three unchanged claims and no new records. Subsequently, an objection against `Feuer ERZEUGT Wärme` is planned and confirmed from an independent source.

The answer must show support and contradiction separately, use a lower confidence and issue `Heizung` only as an indirect association over `Wärme`. In addition, the test checks the activity track and data path of the visualizer, complete database integrity, online backup, restore with relapse protection and the same response after recovery. No step accesses the normal user database.

## Invariants

- Backup and check do not change nodes, edges, evidence or access metadata.
- A restore preview does not modify a file.
- No backup still overwrites an existing file.
- Before each restore commit, a separate relapse point is created.
- Schema migrations are fully successful or completely rolled back.
- A learning batch writes all claims and their provenance or none of them.
- An identical repeat import does not create any additional records.
- Memory operations do not create semantic facts and do not merge identities.

## Import, verify and back up knowledge

A new batch is first planned without writing effect:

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

After human or application testing, the same content is confirmed:

```powershell
.\scripts\neurofs.ps1 --json learn batch .\learn.json --commit
.\scripts\neurofs.ps1 database check --full
.\scripts\neurofs.ps1 database backup .\backup\wissen-1.0.db
```

Sample output, shortened:

```text
committed=true new_nodes=2 new_edges=1 new_evidence=1
database check passed: mode=full schema=1 foreign_key_violations=0
backup created and verified: .\backup\wissen-1.0.db
```

If a claim fails, the learning report `committed=false` states and none of the previous changes to the batch is left behind. The backup does not overwrite any existing file.
