# NeuroFS 0.5 · Analyze text and preview an import

[Deutsch](architecture-0.5.md) · [Documentation](README.md)

NeuroFS 0.5 coordinates analysis and import outside the C++ core. The core stores graph data and evidence deterministically. Prompts, models, API keys and provider settings stay outside the core.

```text
Text or .txt file
        |
        v
Split into chunks deterministically
        |
        v
Pluggable analyzer
        |
        v
Preview of validated claims
        |
        v  --commit
Source + InformationItem + Evidence
        |
        v
NeuroFS core and SQLite
```

## Preview is the default

`tools/neurofs_ingest.py` first analyzes entries without write access to the knowledge database. Only `--commit` creates sources, information items, nodes, edges and documents via the existing 0.4 interface. Repeated acquisitions of the same source and content version remain idempotent through the existing database variants.

The input is processed only in memory. NeuroFS still does not persist in raw texts. For each section, only one SHA-256 hash is saved as information item.

## Analyzer protocol

An external analyzer is a local process. He receives exactly an JSON document about `stdin`:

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

The answer is an array or object with `claims`:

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

The process is started without shell. As a result, analyzer path and arguments are separated, and texts are not interpreted as commands. Each section may not produce more than 500 claims.

## Identity protection

Each claim produces only one directed, typed edge. Nodes are never merged. Especially strong identity relationships such as `same_as` or `identical_to` reject the Ingestion layer, unless the Analyzer identifies them with `explicit_identity: true` as explicitly claimed in the source. Even then, the claim remains a normal, supported edge and does not carry out any technical merger.

Common neighbors, similar names and recall paths are never enough to claim identity. This can continue to apply:

```text
Feuer   --GIBT_AB--> Wärme
Heizung --FUEHRT_ZU--> Wärme
```

without being equated to `Heizung` and `Feuer`.

## Resume an import and remove duplicates

The job key is calculated from source identifier, hash of complete content and analyz recognition. After each adopted section, the orchestration writes a small JSON status according to `%LOCALAPPDATA%\NeuroFS\ingestion`. It contains only hashes, identifiers, counters and closed section numbers, never the raw text.

A canceled job continues on the sections that have not yet been completed. A complete order is reported as `already_completed` without re-analysis. `--force` executes the analyzer again, but the evidence invariants prevent duplicate data sets.

## Built-in reference analysis

The Analyzer `simple-de-v1` recognizes only a small amount of explicit German sentence patterns. It serves as an offline reference, an end-to-end test and a fallback for controlled input. Since NSS 1.1, the built-in Ollama adapter can analyze free texts through a local model. External processes continue to use the same protocol. This allows an analyzer to be replaced without changing the scheme or core.

Example for local 1.1 analysis:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

```text
NSS ingestion preview: 3 claims Vorschau
```

Configuration and security limits are in [`architecture-1.1.en.md`](architecture-1.1.en.md).

## Scope of the first 0.5 release

- No PDF, HTML or URL extraction.
- no built-in cloud provider and no API key management.
- no automatic takeover without `--commit`,
- no storage of raw documents.
- no implicit concept resolution on name-likeness,
- no graphical review interface.

These limits keep the first step verifiable. PDF and websites later become text adapters before the same ingestion interface. A provider adapter replaces only the analysis function.

## Practical example: check text first

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme. Feuer benötigt Sauerstoff."
```

Sample output, shortened:

```text
committed: false
chunks: 1
claims: 2
Feuer --ERZEUGT--> Wärme
Feuer --BENÖTIGT--> Sauerstoff
```

The database is unchanged after this preview. Only the confirmed call writes both claims together:

```powershell
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme. Feuer benötigt Sauerstoff." --commit
```

```text
committed: true
new_nodes: 3  new_edges: 2  new_evidence: 2
```

For a file `text` is only replaced by `file .\wissen.txt`. If the small reference analyzer does not recognize a unique sentence, the preview reports zero claims instead of guessing a relation.
