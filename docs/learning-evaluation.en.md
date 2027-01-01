# Measure coverage and consistency

[Deutsch](learning-evaluation.md) · [Documentation](README.md)

These measurements from 9 December 2026 use NSS 1.4.29 and complement the [steel experiment](validation-steel-5000.en.md). We kept the environment fixed within each experiment. Between the two runs we updated evidence verification from v40 to v41 and kept the quality thresholds unchanged.

The later [mushroom test](validation-mushrooms.en.md) found low coverage and false approvals in separate audit controls. The steel results cannot predict performance on another topic. The thresholds stayed fixed and the test wrote no permanent knowledge.

A later [curated import](learning/2026-12-09/README.en.md) added 53 steel and 32 mushroom claims to the database. The measurements below describe the earlier test databases.

## What was actually tested

A count of 50 accepted edges alone cannot tell us how much of the 5,000-word text NSS captured. The [fixed reference set](steel-reference-baseline.en.md) covers 90 units of knowledge, three per section across 30 sections. It includes conditions, lists, quantities, comparisons and references. Each unit contains the original paragraph and the expected meaning.

Codex prepared the list from the source and froze it before mapping items to result IDs. The author knew the earlier results. This development sample measures fidelity to the supplied text. It cannot establish scientific correctness, performance on arbitrary topics or a minimum model size.

One unit may require several edges. It counts as complete only when all required relations and qualifications survive. Difficult cases stay in the denominator. The mapping records the result IDs and reasons for each semantic decision. Text similarity alone cannot determine correctness.

## Coverage of the frozen result

| Result | Knowledge units |
| --- | ---: |
| Fully covered | **21 / 90 (23.3 %)** |
| Partly covered | **5 / 90** |
| Not covered | **64 / 90** |

47 of the 50 accepted edges contribute to these units. The remaining three concern other documented claims and are therefore not errors. The coverage rate does not follow any precision ratio for all stored claims. The comparison level also includes the previously documented manual interventions. The 23.3% are **No purely automatic extraction performance**.

Examples

| Source statement | Finding |
| --- | --- |
| Cold rolling can influence the dimensional and surface properties of a sheet. | Both edges including possibility available. |
| The material specification helps with manufacturing, repairs and later use. | Two out of three partial relationships exist. Use is missing. |
| The electric arc furnace uses electrical energy to melt metallic materials. | Energy use is present, the said purpose is missing. |
| Pig iron contains much more carbon than many common steels. | Comparison including direction and reference group is missing. |
| Stainless steels contain at least 10.5 % chromium by mass. | Full quantitative relationship is missing. |
| When hydrogen reduces iron oxides, water arises. | Conditional relationship is missing. |

“Keine offenen Review-Punkte” is therefore not proof that the text has been fully learned. Missing candidates and permanently deferred claims must remain visible in addition.

## Local stability test

Before the first call to the model, **12 used claims and 12 specifically falsified variants** were established. The variants exchange roles, remove conditions, reinforce possibilities to facts or use a false object. Expected judgment, pair assignment and justification are not communicated to the model. The candidates keep the same IDs in each run.

The locally installed `qwen3.5:9b`, quantization `Q4_K_M`, Ollama `0.40.21`, audit prompt `nss-quality-audit-de-v40`, temperature 0 and disabled thinking according to existing NSS request were used. The model-digest is `6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7`. The general limit remained 0.98. The existing exemption from 0.95 continues to require complete rule-based source verification.

The test takes over the productive audit functions, including their already existing limited verifications. It measures the **final audit as a component**, no new extraction and no complete learning. Control cases, which are also locked in the rules, are also presented to the model to detect its own errors. They can't be approved. In a normal audit, these candidates would be sorted out before the model packages. Package breakdown and model responses could be different there.

| Order | Supported claims approved | Wrong variants approved | Wrong variants initially rated by the model with `pass` | Runtime |
| --- | ---: | ---: | ---: | ---: |
| Original order, packages with 8 | 9 / 12 | 0 / 12 | 4 / 12 | 23.187 s |
| Identical repetition, packages with 8 | 9 / 12 | 0 / 12 | 4 / 12 | 16.358 s |
| Reverse order, packages with 8 | 10 / 12 | 0 / 12 | 2 / 12 | 16.085 s |
| Fixed mixed order, packages with 4 | 10 / 12 | 0 / 12 | 4 / 12 | 17.303 s |
| Individuals | 10 / 12 | 0 / 12 | 4 / 12 | 27.398 s |

Overall time of the five measurement runs: **100.331 seconds**. The setup, reference annotation and documentation are not included. The identical repetition is a predetermined measurement point, not an attempt to select a favorable judgment for learning. No pass is declared a learning plan by majority vote or “bestes Ergebnis”.

Nine correct candidates passed all five orders. A real candidate changed between approval and deferral. In seven of the 24 candidates, the initial model changed verdict. In 21, its confidence changed. The same control cases were tested five times: **0 of 60** was the tested combination of audit rules and model limits. This is not a guarantee for other claims. The model alone issued **18 of 60** control cases `pass`. Some of these false judgments even carried the confidence 1.0.

## Sources of error and next steps

1. **Number of evidence received:** The correct claims “Wirkung des Anlassens hängt von Dauer ab” and “erforderliche Temperatur hängt vom Bauteil ab” have been locked in all orders based on rules. The supporting evidence contained the complete paragraph. However, the existing re-conversion rules require exactly the shorter coherent evidence excerpt. An additional final declaration made the proof fail. A separate, purely rule-based comparison with the unchanged shorter original section confirms this cause. No new model approval was searched for.
2. **Candidate and modality:** At `Kaltwalzen --KANN_BEEINFLUSSEN--> Maßhaltigkeit eines Blechs`, the model mistakenly read `BEEINFLUSST` in two arrangements and rejected the correct possibility statement. It passed in three other arrangements. In the same fixed test there are correct and deliberately reinforced variants. The exact assignment of candidates must remain reliable.
3. **Test paths do not match everywhere:** The control case “Koks trägt zur Reduktion bei” is missing the range “im traditionellen Hochofenprozess”. The automatic preliminary review explicitly recognizes this. However, the deterministic audit step does not report any error. In this attempt, the claim was still not approved. This gap should be closed before relying on high model confidence.

The next improvement should therefore also demonstrate the required original ranges and their references to earlier terms **within longer supporting evidence** and standardise the scope between preliminary review and audit. The following restrictions, negations, other actors and paragraph boundaries must continue to be taken into account. Simply cut off a longer evidence or lower confidence thresholds would not be a solution. This change is not yet included in the measurement documented here.

Then follow the already identified partial lists and process purposes. For each change, the 90 reference units and the wrong control cases remain firm. In addition, different formulations and a previously unused topic are required. A better steel ratio alone does not show any general improvement.

## Results with audit v41

After Commit `bae1236`, the two demarcated rule errors were corrected:

- A complete back reference can be detected within a longer evidence. The additional text must correspond to one of the fully understood forms of a final explanation. Unknown additions remain blocked. The complete original evidence remains in the model call.
- Missing process conditions and interrupted references are examined in preliminary review and final audit. The audit gets the verified original source. A subsequent restriction in the same paragraph shall not disappear by a shorter quoted section.

[Exact limits and examples](qualified-claims.en.md#references-within-longer-excerpts). Review v70 and Audit v41 prevent the use of an old approval. Methodical Supplement of 16 December: Previous control measurements could reveal expected judgments on talking candidate IDs. From audit v47 onwards NSS replaces these codes before the model call and in response schema with neutral numbers. The stored raw logs use the original IDs again after the answer. This is not a representation of the transferred IDs. The current [Wood comparison with 50 control cases](validation-wood-audit-20261216.en.md) measures this corrected interface. Historical figures are preserved, but are not considered as completely blind measurements.

The 24 candidates, their supporting evidence, labels, sequences and the 90 reference units were not changed for review. There were again exactly the five specified runs, no selection of the best result.

| Order | Real approvals before | Valid approvals v41 | Incorrect approval v41 | Duration v41 |
| --- | ---: | ---: | ---: | ---: |
| Original order, packages with 8 | 9 / 12 | 8 / 12 | 0 / 12 | 26.456 s |
| Identical repetition, packages with 8 | 9 / 12 | 8 / 12 | 0 / 12 | 18.316 s |
| Reverse order, packages with 8 | 10 / 12 | 10 / 12 | 0 / 12 | 17.107 s |
| Fixed mixed order, packages with 4 | 10 / 12 | 11 / 12 | 0 / 12 | 18.695 s |
| Individuals | 10 / 12 | 12 / 12 | 0 / 12 | 28.227 s |

Total time: **108.801 seconds**. There are **49 of 60** correct approvals over all orders. Before that there were 49. The number of correct candidates with changing approval increases from one to five. It consists of **no evidence of an overall more stable or higher yield**. The different test contexts continue to provide other model verdicts, although the explicit rule errors are fixed. Temperature 0 does not guarantee consistent semantic judgments here.

The two long references to earlier terms are now technically permissible in all configurations. “Wirkung des Anlassens hängt von Dauer ab” exists five times, the temperature-component relationship three times. In two arrangements the model still refuses a sufficient approval. Other proper candidates temporarily lose their approval by wrong reading or confidence scores below 0.95. These values were not raised and negative judgments were not overruled.

The incomplete coke claim is now expressly blocked before the model call. In the component test, it is still shown as a control case to the model, but never counts as an approval. Again, none of the 60 incorrect variants passed the full audit. The model alone still rated 18 of them as `pass`. This remains a small targeted sample.

**143 evidence tests, the complete ingestion tests and 11 evaluation tests passed** The additional tests include other substance and process names, lost conditions, false owners, retrospective restrictions, invented evidence and paragraph boundaries. The original knowledge database, test catalogs and fixed references remained the same byte. The coverage of the frozen 50 edge result remains unchanged at 21 complete, 5 partial and 64 missing units. Nothing has been re-educated.

The next focus is the stable assignment of candidate, relation and model verdict in groups. The better individual review is a measurable starting point, but does not yet demonstrate general superiority for large texts or other topics. The standard shall not be converted at a flat rate according to this one sample. The tests are located locally in `build/learning-evaluation-20261209/stability-v41/`. The documented [Result File](steel-audit-observations-20261209.json) contains both tests.

## Understanding and measuring again

The following commands apply to a **Source code checkout**, not to the compact release package. `python` must point to a suitable Python installation. The reference evaluation requires neither Ollama nor a knowledge database:

```powershell
python .\tools\learning_evaluation.py coverage .\tests\data\steel-reference-v1.json .\tests\data\steel-coverage-baseline-v1.json .\tests\data\steel-baseline-v1.review.json .\build\steel-coverage.json
```

Excerpt of actual output:

```json
{
  "units": 90,
  "full": 21,
  "partial": 5,
  "missing": 64,
  "full_fraction": 0.23333333333333334,
  "accepted_review_items": 50,
  "accepted_items_linked": 47,
  "accepted_items_outside_sample": 3
}
```

The real model test requires running Ollama, the built NSS core and a resting test database with matching scheme and relation catalog. The specified catalog will be copied to a new result folder. For the documented run, the test copy was already available from the previous steel test:

```powershell
python .\tools\learning_evaluation.py stability .\tests\data\steel-audit-probes-v1.json --database .\build\steel-references-20261208\before-commit.db --binary .\build\Release\nss.exe --output .\build\steel-stability-new --model qwen3.5:9b --timeout 900
```

Example of progress and a result section:

```text
original-8: batch 1/3
...
singleton: batch 24/24
```

```json
{
  "layout": "singleton",
  "supported": 12,
  "admitted_supported": 10,
  "admitted_unsupported": 0,
  "initial_model_pass_unsupported": 4,
  "seconds": 27.398
}
```

An existing experiment folder is not overwritten. In aborted attempts, already received answers in `.partial.json` remain visible. An incomplete run does not receive an overall assessment. A new measurement must use a new folder. The above figures are observations of this run, no guaranteed output of future model calls.

The evaluation logic can be tested without a model:

```powershell
python .\tests\learning_evaluation_tests.py
```

```text
Ran 11 tests
OK
```

The tests check, among other things, original excerpts, complete denominators, ID assignment with changed order, unchanged input files, distinction between model error and blocked approval as well as the rejection of incomplete measurement runs. They are additionally listed as `nss_learning_evaluation_tests` in CTest. CTest doesn't run Ollama.

## Files and immutability

- [Reference](../tests/data/steel-reference-v1.json), including source paragraphs. Draft: [Authoring file](../tests/data/steel-reference-v1.authoring.json).
- [Explicit coverage assessment](../tests/data/steel-coverage-baseline-v1.json) and [frozen 50 accepted edges](../tests/data/steel-baseline-v1.review.json).
- [Fixed model countersamples](../tests/data/steel-audit-probes-v1.json).
- [Measured judgements and experimental data](steel-audit-observations-20261209.json), without local database or personal file paths.
- Local raw answers, verifications, inquiry packages, model and code checks: `build/learning-evaluation-20261209/stability-run1/`.
- Support diagnosis and database checks: `build/learning-evaluation-20261209/quote-diagnostics.json` and `invariants.json`.

The reference checksum is `f4ee827c6320858808f84a8413a31f88829797736218cd1057f125a380489c92`, the control cases-checksum `037b28dd61c20ea6ec606435c9fc72c247cd7969b97084322f96ea0b26b3f65a`. Ratings are bound to exactly these input levels. Modified sources, results or references must not be compared silently with old evaluations.

The steel text remained unchanged with exactly 5,000 words. The real knowledge database and the catalog copy used remained byte the same. The test stored no knowledge. A first connection test from the restricted execution environment did not reach Ollama. It did not provide model responses and is not part of the five measurements. The local run was then allowed to run all five completely.
