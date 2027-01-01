# NeuroFS 0.4 · Monitor growth and optimize a database

[Deutsch](architecture-0.4.md) · [Documentation](README.md)

Version 0.4 connects agents such as Codex to the core through a local MCP server. The core works independently of any AI model. The same release adds tools to monitor database growth and maintain the database.

## What SQLite stores

NeuroFS does not store complete websites, PDFs, images or conversations in the knowledge database. An upstream analyzer reads the raw content and passes only:

- normalised concepts.
- directional, typed claims,
- Weight and confidence,
- Source identifier, location and content shash,
- supporting or conflicting documents.

Raw data remain in their original system or a later separate blob store. This increases SQLite with the number of recognized claims and evidence records, not with the size of all source files.

```text
Growth = nodes + edges + information items + evidence records
```

`edge_evidence` is usually the largest table in the long term. However, each record is small and connected to source, information item and edge via IDs.

## Measures in 0.4

- Content versions and documents remain idempotent. Identical imports do not increase the data set volume again.
- Edge and evidence queries have matching indices. The new index to `(information_item_id, edge_id)` accelerates reverse queries from sources to affected claims.
- SQLite runs for file-based databases in WAL mode with `synchronous=NORMAL`, a five-second busy timeout and foreign key check.
- `database stats` reports record numbers, file/WAL size, reserved pages and potentially recoverable space.
- `database optimize` updates SQLite internal planner statistics.
- `database optimize --vacuum` rewrites the database compactly and returns free pages to the file system. It does not delete any technical records, but requires exclusive access and temporary additional memory.
- Recall outputs can be limited to `--limit` and `--min-score`. Only edges in the actual returned best paths receive access meta data.

0.4 does not delete or compress any documents automatically. A silent deletion would destroy the comprehensibility and later recalculation of changed source reliability. For very large installations, an explicit two-stage model is planned later: active detail documents in the main database, older documents in a compressed, still addressable archive. Such archiving must be an own, verifiable operation.

## Local MCP interface

`tools/neurofs_mcp.py` implements a local STDIO-MCP server without additional Python packages. It starts the compiled core per operation and uses the local application data folder by default, i.e. on Windows `%LOCALAPPDATA%\NeuroFS\knowledge.db`. The paths can be changed over `NEUROFS_BIN` and `NEUROFS_DB`.

Tools:

| Tool | Purpose |
| --- | --- |
| `neurofs_status` | Display quantities and storage consumption |
| `neurofs_remember` | Save exactly one source-supported claim |
| `neurofs_remember_batch` | Up to 500 claims of an information object passed together |
| `neurofs_recall` | Call up direct and indirect associations |
| `neurofs_explain` | Explain support and opposition with origin |
| `neurofs_optimize` | SQLite maintain and optionally rewrite compactly |

`neurofs_remember` may optionally receive the analyzed text to calculate a local SHA-256 hash. The text itself is not persistent. For documents with multiple claims, `neurofs_remember_batch` reduces the number of MCP calls and uses source, information item and already resolved nodes within the batch again.

Recall is technically readable, but continues to update `access_count` and `last_access`. The MCP tool is therefore not marked as technically read-only.

## Identity safeguards

The MCP server gives the agent the mandatory rule when initializing:

> Similarity, common neighbors and multi-hop recall never create identity.

`Feuer -> Wärme <- Heizung` can activate `Heizung` as an indirect association of `Feuer`. The two nodes remain different. Also, a stored relationship named `IST` is merely a source-filled assertion between two IDs and does not result in a merger.

## Scaling limit

SQLite is suitable for a local core and many compact data sets. If simultaneous writers, data volumes in the billions range or distributed processing are required, the professional model is retained, while the storage adapter can be exchanged or partitioned according to knowledge space. This distribution is not part of 0.4.

## Practical example: Check and maintain growth

```powershell
.\scripts\neurofs.ps1 database stats
```

Sample output, shortened:

```text
nodes=12500 edges=28400 sources=73 items=912 evidence=30110
database_bytes=9437184 wal_bytes=0 reclaimable_bytes=327680
```

`reclaimable_bytes` shows free space within the SQLite file. First, only the planner statistics are updated:

```powershell
.\scripts\neurofs.ps1 database optimize
```

Only if the space is actually to be returned to the file system and exclusive access is possible:

```powershell
.\scripts\neurofs.ps1 database optimize --vacuum
```

The record numbers remain unchanged. Only the physical arrangement and, where appropriate, the file size will change.
