# NSS 1.1 · Extract candidates with a local Ollama model

[Deutsch](architecture-1.1.md) · [Documentation](README.md)

NSS 1.1 can split a complete `.txt` file into chunks and ask a local Ollama model to extract candidate claims. The model cannot decide identity, assign source reliability, change the relation catalog or commit data.

## Open-world model

The safety test is independent of the subject. New concepts do not need to be linked to existing knowledge:

```text
Feuer ──ERZEUGT──> Wärme

Baum ──BESTEHT_AUS──> Stamm
```

Both subnets may exist independently. Only a later documented source may establish a connection. Unknown **Concepts** are therefore always allowed. Only claims and relationship types are checked.

## Security architecture

```text
Raw text
   ↓
Deterministic chunks of at most 3500 characters by default
   ↓
Ollama creates individual candidate claims with verbatim quotations
   ↓
Deterministic quality and context checks
   ├─ known and supported relation → preview
   ├─ new short relation → proposed relation
   └─ error or lost context → rejected claim
   ↓
Only jobs clear of all required reviews can write with --commit
```

As soon as a proposed relation or rejected claim occurs in any unsaved section, NSS does not write any section of the order. In a commit attempt, a review file is saved instead. This means that a later problematic section cannot take over any previous sections unnoticed.

## Requirements

Ollama must run and the model must be available locally:

```powershell
ollama pull qwen3.5:9b
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

Defaults:

```text
URL:    http://127.0.0.1:11434
Model: qwen3.5:9b
Time:   180 seconds per chunk
```

## Analyze a file

```powershell
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

Example of a test-free section:

```text
NSS ingestion preview: 3 claims Vorschau
  0001: preview (3 claims)
    Feuer --ERZEUGT--> Wärme
    Heizung --ERZEUGT--> Wärme
    Feuer --BENOETIGT--> Sauerstoff
```

The database remains unchanged. Only this call may write:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --source-locator "wissen/grundlagen-feuer" `
  --independence-key "herausgeber-a" `
  --source-reliability 0.85 `
  --commit
```

Linux uses the same arguments:

```bash
sh scripts/analyze.sh file ./wissen.txt \
  --analyzer ollama \
  --source-reliability 0.85 \
  --commit
```

## Hard quality rules

Each Ollama claim shall:

- possess exactly an atomic concept of subject and object,
- use the stable type `concept` for both sides,
- contain a maximum relation of 40 characters.
- provide an unchanged `evidence_quote` from the same section.
- Maintain identity, direction and modality,
- Maintain theoretical or historical contexts in the subject.

Automatically rejected include:

- URL encoding or URLs in node names,
- Underscore chains, line breaks and superlong names,
- lists separated by commas as a single node,
- Relation names with numbers or more than three semantic words,
- Quotations that do not occur exactly in the source section,
- taxonomic relations without explicit art, type, form or instance formulation.
- historical or alleged claims without context,
- any implicit identity relationship.

This prevents, for example:

```text
Welt --BESTEHT_AUS--> Feuer
```

if in the original it is merely that this was believed within an old doctrine. On the other hand, it is permissible:

```text
Vier-Elemente-Lehre --ENTHAELT--> Feuer
```

if the exact quote bears this claim and the context in the subject is preserved.

## New relations

An unknown relationship is never directly learned as `custom`. A clean proposal remains in the preview with its quote:

```text
NSS ingestion review_required: 0 claims Vorschau
  0001: review_required (0 claims)
    PROPOSED RELATION: Biene --BESTAEUBT--> Blüte
```

A commit attempt ends with exit code `2`, does not change SQLite and creates a review file:

```text
%LOCALAPPDATA%\NSS\ingestion\<job-id>.review.json
```

The review file contains candidates, reasons for rejection and the minimum citations of evidence, but not the complete document.

After technical examination, a new type of relationship is explicitly included:

```powershell
.\scripts\nss.ps1 relation add BESTAEUBT `
  --family biological `
  --base BESTAEUBT `
  --inverse WIRD_BESTAEUBT_VON `
  --description "Überträgt Pollen auf eine Blüte" `
  --commit
```

```json
{
  "committed": true,
  "relation": {
    "name": "BESTAEUBT",
    "family": "biological",
    "directionality": "directed"
  }
}
```

The core rejects duplicates, numbers, superlong names and sentence fragments even in a manual approval. After the one-time recording, the relation appears at the next Ollama run in the allowed runtime catalog.

## Context protection

The analyzer identifies formulations such as:

```text
laut, galt, sollte, nahm man an, angeblich,
Theorie, Lehre, Philosophie, Astrologie, Esoterik
```

with `context_name`. The current triple must already preserve this context in the subject. If this is not possible, the claim will be postponed for testing. NSS thus prefers lack of knowledge over a false universal claim.

## Configuration and compatibility

| Argument | New environment variable | Old compatible variable | Standard |
| --- | --- | --- | --- |
| `--ollama-url` | `NSS_OLLAMA_URL` | `NEUROFS_OLLAMA_URL` | `http://127.0.0.1:11434` |
| `--ollama-model` | `NSS_OLLAMA_MODEL` | `NEUROFS_OLLAMA_MODEL` | `qwen3.5:9b` |
| `--ollama-timeout` | `NSS_OLLAMA_TIMEOUT` | `NEUROFS_OLLAMA_TIMEOUT` | `180` |
| `--chunk-size` | – | – | `3500` |
| `--source-reliability` | – | – | at Ollama-Commit obligation |

The new variable wins when both are set. For example:

```powershell
$env:NSS_OLLAMA_MODEL = 'qwen3.5:9b'
$env:NSS_OLLAMA_TIMEOUT = '240'
.\scripts\analyze.ps1 file .\wissen.txt --analyzer ollama
```

The source reliability is intentionally not supplied by the model. A writing Ollama run must explicitly specify it as a human or organizational evaluation, for example `--source-reliability 0.85`.

For compatibility reasons, the stable wire protocols continue to bear their 1.0 identifiers, such as `neurofs-analyzer/1` and `neurofs-learn/1`.

## Data protection

With the default address, the text remains on the local machine. A different `--ollama-url` transfers each section to the remote site configured there. Without `--commit`, neither database entries nor status or check files are created.

## 1.1 limits

- Input files are `.txt`. Other formats require a text adapter.
- NSS does not automatically decide whether a source is true or independent.
- An AI confidence is not a truth value.
- Contextual claims that cannot be safely presented as triples are waiting for testing instead of being saved automatically.
- The approval of a truly new relationship meaning remains a human decision at first. After that it is reused automatically.

The generic analyzer and learning contract is in [`api-1.0.en.md`](api-1.0.en.md).
