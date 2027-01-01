# NSS 1.4.4 · Antecedents and automatic approval checks

[Deutsch](release-1.4.4.md) · [Documentation](README.md)

NSS 1.4.4 responds to a real, thematically new test text on the history and technology of computers. Although the 1.4.3 run was completed without a timeout, it produced too many grammatical relations variants and automatically let individual semantically false triples pass. 1.4.4 therefore does not harden against the topic computer, but against the underlying general error classes.

## Canonical general relations

The stable catalogue now contains:

```text
ENTWICKELT            WIRD_ENTWICKELT_VON
VERWENDET             FUEHRT_AUS
VERARBEITET           SPEICHERT
STEUERT               WIRD_GESTEUERT_VON
WIRD_GESTEUERT_DURCH  KOMBINIERT
STELLT_DAR            WIRD_BEZEICHNET_ALS
```

Time form, grammatical number and common word variants do not create new relation names:

```text
Blaise Pascal --ENTWICKELTE--> Rechenmaschine
                     ↓
Blaise Pascal --ENTWICKELT--> Rechenmaschine

Computer --NUTZT--> Speicher
          ↓
Computer --VERWENDET--> Speicher
```

The passive claim `X wurde von Y entwickelt` is not reduced to `X --ENTWICKELT--> Y`. `Y --ENTWICKELT--> X` or the explicit opposite direction `X --WIRD_ENTWICKELT_VON--> Y` are permitted.

An object-specific relation such as `IST_EIN_COMPUTER` is only normalized to `INSTANZ_VON` if its relation part really matches the supported object. Similarity alone is still not enough.

## Second deterministic check before acceptance

After the local AI review, NSS checks every automatically accepted candidate again without a language model. Checking:

- Relation belongs to the built-in and deterministically verifiable catalog,
- Subject and object are anchored in full evidence,
- a matching relationship word is actually in evidence,
- Relationship word, subject and object have the correct grammatical role,
- Possibility of negation and restricted claims have not been reinforced,
- an object has not been removed from a subordinated purpose or set phrase.

A custom relation can be used in the manual test. However, it is never automatically approved solely because of the approval of a local model.

Examples of now blocked wrong candidates:

```text
Cloud Computing --BERUECKSICHTIGT--> Rechenleistung
Evidence: Rechenleistung wird über Netzwerke bereitgestellt.

Moderne Prozessoren --ENTHAELT--> neuronale Netze
Evidence: Prozessoren enthalten spezialisierte Einheiten für neuronale Netze.

Mikroprozessor --ERMOEGLICHT--> Privathaushalte
Evidence: Der Mikroprozessor brachte Computer in Privathaushalte.
```

## Unambiguous pronoun references

A single follow-up sentence can often not provide the dissolved subject itself. NSS therefore extends the proof by up to two immediately previous sentences, but only if a pronoun stands at the beginning of the sentence and the extended exact section clearly anchors both subject and object.

```text
Der Apple II war ein früher Heimcomputer. Er speicherte Programme auf Disketten.

Apple II --SPEICHERT--> Programme
```

If the reference remains unclear, nothing will be added and the candidate will remain blocked or manually open.

## How to read the final counts

The section lines continue to describe the respective intermediate status. In the end, the state of the actually written and merged review file appears:

```text
Final review after merging:
20 accepted, 515 rejected, 172 pending
```

Thus, automatically confirmed unknown proposed relations are no longer mistakenly counted as already learning claims.

## Checking the real test run

A read-only reassessment of the open proposed relations of the 1.4.3 test run resulted in the 1.4.4 rules:

- 43 of 158 proposals now fall directly to stable catalogue relations,
- 15 are already recognized deterministically as unsuitable,
- 100 remain genuine custom or not yet sufficiently modeled proposals,
- 9 of the previously 20 automatically accepted candidates are additionally stopped by the new acceptance barrier.

This is not a new Ollama extraction and no claim about how many claims a complete 1.4.4 run finally assumes. The values document only the deterministic effect of the new rules on the existing review file.

## Compatibility

- SQLite Schema remains version 1.
- Existing nodes, edges, evidence and reviews remain readable.
- The stable core, learning, MCP and review protocols do not change.
- The new relations definitions are added when opening a database idempotent. Existing edits are not rewritten.
- Extract prompt: `nss-ollama-de-v9`.
- Review prompt: `nss-ollama-review-de-v12`.
