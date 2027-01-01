# Wood, improving automatic extraction

[Deutsch](validation-wood.md) · [Documentation](README.md)

This report covers 9 December. The [10 December audit](validation-wood-final.en.md) revisits two open items and checks the full selection. For the latest result, see the [16 December audit](validation-wood-audit-20261216.en.md).

Development level of 9 December 2026 within NSS 1.4.29. The unchanged [Wood text with 701 words](../tests/data/holz-lerntext-de.txt) was re-examined with `qwen3.5:9b`. The local second review confirms with the new rules **15 instead of previously 6 claims**. Two points remain open. This is an improvement in automatic detection, not yet a successfully completed learning job and no complete recording of the text.

## Compare runs against the same database snapshot

The runs each use a copy of the backup **before curated wood import**. Steel and mushroom knowledge is available. The wood knowledge subsequently entered by Codex is missing. Thus, it cannot serve as a supposed confirmation of their new claims to the local test. The new general relations definitions are supplemented before measurement. The test database will then remain unchanged.

| Local extraction with second review | Before | New status |
| --- | ---: | ---: |
| Candidates after unification | 47 | 56 |
| Automatically Confirmed | 6 | 15 |
| Rejected | 39 | 39 |
| Pending | 2 | 2 |
| Runtime | 111.478 s | 107.708 s |

The six earlier confirmations contained an inappropriate `INSTANZ_VON` assignment of the general material wood. The new status represents the category assignment correctly. The candidate lists differ. The comparison of numbers does not mean that all previous hits have been preserved. In particular, the previously recognized extract materials and mineral components are missing in the new run.

All measuring levels, runtimes, supporting evidence and test opinions are listed in [Measurement protocol](wood-learning-observations-20261209.json). Intermediaries are also stored. The final comparison uses a frozen copy of the program. Source text, database and program checksums are documented.

## What has been changed

The additions do not contain any wood, mushroom or substance names as a detection rule. They understand limited German sentence patterns and produce candidates with the complete original evidence. These continue to undergo preliminary review, local second review and before a commit the independent final audit.

| Sentence patterns | Importance |
| --- | --- |
| “X ist ein Werkstoff. Zu seinen Bestandteilen gehören A, B und C.” | The expressly mentioned parts belong to the neighbouring owner X. |
| “Die Eigenschaft von X hängt von seiner A, seiner B und der C ab.” | The property retains its owner. The possessive evidence records of A and B are dissolved. |
| “X benötigen für ihr Wachstum A sowie passende B- und C-Bedingungen.” | The purpose remains a condition, not the required object. The abbreviated compound word is obtained as a group. |
| “X können A aufnehmen und abgeben” and “X können A zerlegen” | Possibility remains. A named origin is retained during the recording process. |
| “X verringert die Eigenschaft von Y erheblich.” | Direction, complete sufferer and strength remain. |

New catalog entries in Python and C++ are `KANN_AUFNEHMEN`, `KANN_ABGEBEN` and `KANN_ZERLEGEN`, including their grammatical plural forms. They use the existing base relations, are directed and not transitive. The definitions already created locally during the previous curated import remain compatible. New databases and existing installations are now available via the normal core.

General classifications such as “Kupfer ist ein Werkstoff” give `IST_ZUGEORDNET_ZU`, no individual instance and no identity. An unsafe `INSTANZ_VON` claim remains blocked in the automatic takeover.

Examples of actual automatically confirmed candidates from the wood run:

```text
Holz --ENTHAELT--> Cellulose
Holz --ENTHAELT--> Hemicellulosen
Holz --ENTHAELT--> Lignin

Wärmeleitfähigkeit von Holz --HAENGT_AB_VON--> Rohdichte von Holz
Wärmeleitfähigkeit von Holz --HAENGT_AB_VON--> Feuchte von Holz

Holzabbauende Pilze --KANN_ZERLEGEN--> Bestandteile des Holzes

Fortgeschrittene Braunfäule --VERRINGERT--> Festigkeit des betroffenen Holzes
  degree=strong

Holzzerstörende Pilze --BENOETIGT--> geeignetes Holz
  condition=für ihr Wachstum
```

The combined humidity and temperature conditions are also recognized as a qualified claim. The common word component is not guessed and the group is not arbitrarily divided into two nodes.

## Unchanged quality thresholds and control cases

The general confidence limit remains **0.98**. The existing separate path from **0.95** continues to require a non-contradictory positive model verdict and a complete, mechanically verifiable source evidence. A `reject`, `review`, a counter-argument or an incomplete condition is not overruled. A limit set higher by the user disables this path as before. The work complements verifiable set bindings, does not lower a threshold and does not turn off a check.

New negative tests prevent in particular inverse dependencies, wrong property owners, remote conditions, lost strength and the reinterpretation of a possibility into a fact. References must not skip a paragraph limit. Unknown pre-employed persons or subsequent restrictions shall be retained for examination. Semantic metadata from the model are not trusted as evidence. Additional tests use resin, filter, gel, cultures, enzymes and corrosion so that no mere approval of the known wood words arises.

For the real local audit component, [12 supported claims and 12 falsified counterparts](../tests/data/wood-audit-probes-v1.json) were established before their model calls. The expected judgments and justifications were not given to the model. Eleven false variants were already locked on the basis of rules. They were nevertheless submitted to the model for testing. The twelfth examines his judgment for an inverted description. These component tests do not replace a complete final audit of the still open learning job.

| Order | Supported claims approved | Wrong variants approved |
| --- | ---: | ---: |
| Packages with eight candidates | 11 / 12 | 0 / 12 |
| Same arrangement repeated | 11 / 12 | 0 / 12 |
| Reverse order | 12 / 12 | 0 / 12 |
| Fixed mixed, packages with four | 12 / 12 | 0 / 12 |
| Individual candidates | 11 / 12 | 0 / 12 |

The model rated two or five false variants with `pass` in two orders. The downstream rules or the existing judgement and confidence check prevented their approval. Two documented cases fluctuate with the arrangement: the strong loss of strength and the description of the heat conduction. No limit was lowered to release them. There are twelve different negative cases in five orders, no sixty independent cases and no evidence of general error.

The complete Windows build with all integrated tests consists of 146 tests on statement conditions and 11 tests on evaluation logic as well as Core, Ingestion, MCP, Memory, Migration, Package and End-to-End checks.

## Limits and next command

The proposed relation to the storage of lignin and a claim to the influence of bound water on the wood volume remain open. Further documented content is still missing. For example, due to a subsequent `Bei` condition, the water absorption/discharge in the original paragraph is conservatively deferred: the limited parser cannot completely separate its scope there. Success with individual sentence patterns is not proof of complete coverage.

The extraction now uses `nss-ollama-de-v51`, second review `v71` and final audit `v42`. This means that old cached test results are not used as current approval. New commands are not required.

For a fresh run in PowerShell, from the repository directory:

```powershell
.\scripts\analyze.ps1 file .\tests\data\holz-lerntext-de.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 `
  --auto-review --review --force
```

Example from the isolated comparison, abbreviated:

```text
Final review after merging: 15 accepted, 39 rejected, 2 pending
```

On the now wood-enriched real memory, memory check, candidates and runtime can be different. `--force` forces a new analysis, no storage and no approval of locked claims. The two outstanding points must continue to be clarified. Before a commit, the final audit remains necessary.

During this development work, no knowledge was written into the real database. Their previously curated wood stock remains.
