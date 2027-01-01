# NSS 1.4.5 · Verify the original file and repair evidence

[Deutsch](release-1.4.5.md) · [Documentation](README.md)

NSS 1.4.5 responds to a successful re-review of a new computer text. The run took 9 minutes and 13 seconds instead of another complete extraction, but still took individual incomplete or context-dependent triples. Knowledge database was not altered during this investigation.

## Cause

A re-review had so far only the candidates and limited text sections of the previous review file. Some older model outputs included evidence such as:

```text
Mainframes ... wurden beispielsweise für ... Banken ... eingesetzt
```

When reassessing the test sections, such artificial omissions could appear as source text. In addition, solid linguistic constructions and unresolved references have not yet been treated strictly enough.

## Check against the original file

With a file source `review recheck` now reloads the original path. NSS calculates the SHA-256 hash of the complete text and compares it to `content_hash` from the review file.

- File missing: Re-review is terminated.
- File has been modified: Re-review is terminated and requires a new analysis.
- Hash is right: all candidates are reshielded against the original text.

The old review file and `knowledge.db` remain unchanged.

## Safe repair of old evidence

A shortened or no longer precisely aligned evidence may only be repaired if NSS finds in the verified original exactly a shortest set or coherent set block that carries subject, relationship signal and object. Ambiguity or undetectable candidates are excluded from automatic acceptance. A remaining evidence with `...` is generally blocked.

## Meaning and structure of sentences

The automatic barrier also blocks:

- unresolved references such as `solche Systeme`, `dieses Prinzip` and `beide Ansätze`.
- single context-dependent nodes such as `Ideen`, `Technologie` or `Prinzip`.
- a secure relation, if the same sentence expresses only possibility or ability,
- single participants of a larger construction such as `Übertragung zwischen Servern und Clients`.

The last example is no longer the wrong Triple `HTTP --ERMOEGLICHT--> Clients`. The complete enabled process remains a common object.

## Checking the existing computer text

A purely deterministic, read-only reassessment of the 707 original candidates revealed:

- 97 candidates pass the first known relations exam,
- 126 remain unknown proposed relations,
- 482 are technically rejected.
- five older release examples could clearly be repaired from the original,
- five indeterminately verifiable old candidates remain indelible,
- 18 of the initially known candidates are additionally reset from the automatic acceptance barrier for manual testing.

These figures are not a complete new Ollama evaluation. They document the deterministic effect of the 1.4.5 rules on the same unchanged original text. Of the 69 automatically accepted claims in the previous review, 58 would continue to pass the new barrier and 11 would now remain open for security reasons.

## Compatibility

- SQLite Schema remains version 1.
- `neurofs-analyzer/1`, `neurofs-learn/1`, `nss-review/1` and MCP remain compatible.
- New review files optionally complement `source.maximum_chunk_size` and `source.chunk_count`.
- Extract prompt: `nss-ollama-de-v10`.
- Review prompt: `nss-ollama-review-de-v13`.
