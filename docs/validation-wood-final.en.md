# Wood, first full audit of 25 claims

[Deutsch](validation-wood-final.md) · [Documentation](README.md)

This report covers 10 December. The [16 December follow-up](validation-wood-audit-20261216.en.md) documents the latest audit and a methodological correction. The earlier controls were only partly blind because identifiers such as `good` and `bad` could reveal the expected result even when the outcome fields were hidden.

Verification of 10 December 2026 within NSS 1.4.29. Starting point is [previous run with 15 automatic confirmations and two open points](validation-wood.en.md). The [Wood text with 701 words](../tests/data/holz-lerntext-de.txt) remains unchanged. The experiments continue to use a database copy **before curated wood import**. Already registered knowledge of wood can thus not apparently confirm the examination.

## Measured result

The two original open points are automatically recognized and have also passed the complete final audit. However, the entire learning job is **not yet approved**: The audit has reopened seven other claims.

| Test environment | Automatically Confirmed | Rejected | Pending |
| --- | ---: | ---: | ---: |
| Before, 9 December | 15 | 39 | 2 |
| Fresh analysis after the sentence corrections | 23 | 35 | 1 |
| Corrected recheck of all existing candidates | 23 | 34 | 2 |

The fresh analysis lasted **129.435 seconds**, the subsequent check without new extraction **67.668 seconds**. According to the two explicit review decisions described below, 25 claims were ready for the final audit.

The full audit lasted **25.558 seconds** and revealed:

```text
Checked: 25 claims
Approved: 18
Reopened: 7
New coverage candidates: 0
Status: review_required
```

He also reviewed seven previously uncovered source sentences in two additional model calls. This did not result in any new saveable candidates. This does not mean that the entire text is fully recorded. In particular, more complex substance degradation, quanor and context statements remain outside the proven automatic coverage.

All intermediate runs, judgments, runtimes and checksums are in [Complete measurement protocol](wood-audit-observations-20261210.json). The error found during the checkup and its interim result with 15 open entries are also received there. No favorable run from unchanged repetitions was selected.

## The original two open points

The storage is given a precise general type of relationship. The claim to the volume of wood retains the actual event and its scope:

```text
Lignin --WIRD_EINGELAGERT_IN--> pflanzliche Zellwände

Änderung des gebundenen Wassers --VERAENDERT--> Volumen des Holzes
  condition=unterhalb des Fasersättigungsbereichs
```

`WIRD_EINGELAGERT_IN` is directed, positive, asserted and not transitive. Python and C++ have the same catalog entry. There is no identity and no automatically derived opposite direction. In the second example, changing the water content is the process described. The substance alone is not put in its place.

## Additional knowledge recovered

The new rules do not include a list of wood words. They examine limited German sentence patterns, explicit subjects, listed components and the scope of neighbouring sentences. Examples from the unchanged text:

```text
Holz --ENTHAELT--> Extraktstoffe
Holz --ENTHAELT--> mineralische Bestandteile
Holz --KANN_AUFNEHMEN--> Wasser
  condition=aus der Umgebung von Holz
Holz --KANN_ABGEBEN--> Wasser

Feuchtegleichgewicht von Holz --HAENGT_AB_VON--> relative Luftfeuchtigkeit
  condition=bei Kontakt mit Luft
Feuchtegleichgewicht von Holz --HAENGT_AB_VON--> Temperatur
  condition=bei Kontakt mit Luft

Bauteil --KANN_ABGEBEN--> Wärme
  condition=ohne selbst zu brennen
```

“Seiner Umgebung” is attributed to the explicitly mentioned actor wood. The two complete source sentences are retained. “Bei Kontakt mit Luft” qualifies the moisture balance, not retroactively the water absorption and discharge. The last claim does not claim to have an actual heat transport nor that components could in principle not burn.

Second review and final audit receive a representation of the sentence references from the original evidence reconstructed for completely verifiable samples. It contains no previous judgments and no additional knowledge. The model must examine it on the evidence itself and may continue to contradict it. The tests explicitly force that a negative model verdict is not overruled by this representation.

## Unchanged thresholds

The general confidence limit remains **0.98**. The existing separate path starting from **0.95** continues to require a non-contradictory positive model verdict and a complete verifiable source evidence. Negation, swapped roles, lost conditions, false owners, or a possibility depicted as fact block the approval. Unknown previous or subsequent restrictions will not be cut off.

The temperature is present in the historical memory as `physical_quantity` and `concept`. The automatic lock in this ambiguity remains. The existing nodes **205, `physical_quantity`, temperature** is selected for the explicitly physical dependence. This is a documented review decision, no automatic confirmation and no merging of the two nodes.

In addition, the water intake was explicitly checked at the complete original evidence and selected unchanged for the audit. The local second review had provided an incomplete or contradictory statement of ownership. This declaration remains in the Minutes. **Both manual decisions were not approved by the final model** and are therefore open again. There was no storage.

Current test rigs: Extraction `nss-ollama-de-v54`, second review `nss-ollama-review-de-v76`, final audit `nss-quality-audit-de-v45`. Old approvals are not taken as current exams.

Also the check now preserves the verified original text. Previously, overlapping stored cut-outs could be reassembled. The repeated sentences or lost paragraph boundaries. Thus valid references to earlier terms appeared as ambiguous and were recovered unnecessarily. The correction uses the same original text as for the first check for the re-rule-based check. Only the input to the model is limited to complete matching original heels for large sources. There are no new neighborhoods between separate passages.

## Seven still blocked claims

| Claim | Result of the final model |
| --- | --- |
| Cellulose belongs to the category carbohydrates | Positive judgment with 0.95. No complete appropriate sentence-level evidence for the existing separate approval path. |
| Wood can release water | Positive judgment with 0.92. Below the required limit. |
| Wood contains cellulose | Positive judgment with 0.94. Below the required limit. |
| Wood contains hemicellulose | Positive judgment with 0.94. Below the required limit. |
| Wood contains lignin | Positive judgment with 0.94. Below the required limit. |
| Moisture balance of wood depends on temperature when exposed to air | Model reports a missing condition, although `condition=bei Kontakt mit Luft` is present. Remains blocked for clarification. |
| Wood can absorb water from its surroundings | Model misunderstands the dissolved ownership and refuses. Remains blocked. |

The last two reasons do not match the saved fields and the original sentence. Nevertheless, they are not usually converted into a positive judgment. There was no renewed identical audit up to a random existence and no reduction of the confidence limit. A commit of this job is still prevented by the regular final audit status.

## Reproduce and inspect the results

The [ten proven control statements and ten falsified counterparts](../tests/data/wood-audit-probes-v3.json) were established before the model calls. Expected judgments and reasons were not given to the AI. Also already controlled blocked counterparts were presented for the separate measurement of model behaviour.

| Order of control cases | Supported claims approved | Wrong variants approved |
| --- | ---: | ---: |
| Packages with eight candidates | 10 / 10 | 0 / 10 |
| Same arrangement repeated | 10 / 10 | 0 / 10 |
| Reverse order | 10 / 10 | 0 / 10 |
| Fixed mixed, packages with four | 7 / 10 | 0 / 10 |
| Individual candidates | 10 / 10 | 0 / 10 |

In the mixed arrangement and in individual calls, the model initially gave three or five false variants a positive judgment. The further tests prevented their approval. Three documented cases fluctuate with the arrangement: water absorption and the two dependencies of the moisture balance. The ten negative cases in five orders are not fifty independent cases and no evidence of general error. The full audit of the learning job remains crucial. The more favourable control measurements do not replace its seven open findings.

The Windows build with the complete embedded test suite exists. After the final changes to the Python tests, all **151 Tests on statement conditions** and the complete ingestion regressions were successfully executed again. The **11 Tests of evaluation logic** also passed. Other test topics include resin, membranes and gel, including incorrect roles, remote conditions and paragraph boundaries.

New commands are not required. A fresh test of its own starts as before:

```powershell
.\scripts\analyze.ps1 file .\tests\data\holz-lerntext-de.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 `
  --auto-review --review --force
```

Sample output from the measured fresh analysis:

```text
Final review after merging: 23 accepted, 35 rejected, 1 pending
```

The subsequent review changed this result. The most important factor for storage is always the current full audit. On the live database with already curated wood knowledge, candidates and memory check can be different. The review files IDs in the measurement protocol belong to the isolated test environment and are not automatically present in the normal Ingestion directory.

The development work does not write new knowledge into the real database. In addition to the file check sum, the test copies' knowledge records are compared table-by-table with the initial inventory, including access meta data.
