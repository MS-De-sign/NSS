# Steel and mushrooms, 85 curated relationships

[Deutsch](README.md) · [Documentation](../../README.md)

The curated import on 9 December 2026 added **85 relationships verified against the source texts** to NSS. Of these, 53 came from the text about steel and 32 from the text about mushrooms. This was a separate, curated import.

## Stored records

| Contents | Before | After | Growth |
| --- | ---: | ---: | ---: |
| Concepts | 1,202 | 1,316 | 114 |
| Relations | 919 | 1,004 | 85 |
| Sources | 14 | 16 | 2 |
| Information items | 36 | 38 | 2 |
| Evidence records | 931 | 1,016 | 85 |

The import reused ten nodes, including steel (294), heat (424), carbon dioxide (23), furnace (234) and temperature (205). When a name matched several types, the meaning in the source determined which one to use. The import created no aliases and merged no nodes automatically.

In this database, the steel text has source ID 16 and information item ID 38. The mushroom text has source ID 17 and information item ID 39. Both use the stable source section `curated-foundation-20261209-v1` and the checksum of the corresponding unchanged text.

## What we checked and clarified

We checked the 50 claims in the earlier steel comparison against the text again. Three additions covered intended use in the material specification, the classification of steel as an iron alloy and iron as its main component. For general classes such as steel and material, we used `IST_ZUGEORDNET_ZU` in place of `INSTANZ_VON`. The passages about recycling and furnaces retain their original evidence. The unambiguous plural “Beschichtungen” was normalized to “Beschichtung”.

The 32 mushroom statements were curated from the original paragraphs. This includes documented relationships that the local analyzer had not previously formulated appropriately. For example, “viele Pilze” and “bestimmte Hefen” remain as structured quantitative restrictions. Back references receive their named owner. The general concept “neues Wachstum” has been specified to “Wachstum aus einer Pilzspore”. Such a clarification is explained in the respective test statement.

Examples of actually stored claims, summarized in legible form:

```text
Stahl --ENTHAELT--> Eisen
  Proportion: predominantly

elektrische Energie --WANDELT_UM_IN--> Wärme
  Scope: im Elektrolichtbogenofen

Pilze --GIBT_AB--> Enzyme
  Scope: viele Pilze

Hefen --WIRD_VERWENDET_FUER--> Lebensmittelherstellung
  Scope: bestimmte Hefen

Backhefe --KANN_ERZEUGEN--> Kohlenstoffdioxid
  Condition: bei der alkoholischen Gärung von Zucker
```

Unclear or unexplainable parts were not taken over at all, for example negated classifications and missing possible forms of relations. The original Ollama review files, their rejections and the five open mushroom audit points remain unchanged as a test result. **Curated import is not a subsequent existence of this automatic test** Nothing has changed their quality rules or confidence thresholds.

## Origin and weighting

Codex wrote both practice texts. We assigned them a source reliability of `0.6` and recorded `extraction_confidence=0.99` for claims verified against the source. These values describe the source assessment and fidelity of extraction. They cannot establish scientific accuracy.

Both sources have the same Independence Group `nss-codex-authored-learning-texts`. Several own texts are intended to confirm a claim not as independent publications. New external sources must be assessed by their actual origin.

The database stores the structured claims together with source references. Original excerpts and justifications are also available in the two test files:

- [Steel: all 53 tested claims](steel-reviewed.json)
- [Mushrooms: all 32 tested claims and defaults](mushrooms-reviewed.json)
- [Import report with node, edge and evidence IDs](stored-result.json)

The `review_sha256` checksums refer to the review files published here. The `content_hash` fields identify the original texts.

## Security and control

A consistent backup was created before the first opening with the current core. The core then migrated the schema from version 1 to 2 so that claims qualifiers can be saved. A second backup contains the taken over status. Both are local, outside the versioned files:

```text
build/curated-learning-20261209/before-learning.db
build/curated-learning-20261209/after-learning.db
```

The takeover took place over NSS `learning_plan` and thereafter `remember_batch`, each atomically per source. The existing datasets in nodes, edges, sources, information objects, documents and aliases were detected unchanged on the basis of the backups in all original columns. The new schema column adds empty claims to existing edges.

All 85 new edges were subsequently tested with their expected endpoints, relations, limitations and sources. The complete database integrity check resulted in `ok` without foreign key violations. The new learning preview revealed:

```text
Steel: 53 unchanged, 0 new edges, 0 new evidence records
Mushrooms: 32 unchanged, 0 new edges, 0 new evidence records
```

The new facts and their limitations were also provided by the access via the connected NSS interface. Such calls regularly update access meta data. The comparison of unchanged old stocks was carried out prior to that.

To check in the same local database:

```powershell
.\scripts\nss.ps1 recall 1346 --depth 1 --limit 20 --min-score 0
.\scripts\nss.ps1 recall 294 --depth 1 --limit 20 --min-score 0
```

The first command retrieves mushrooms, the second steel. For example, the enzyme release with `subject_quantifier=many` and the connection to the plant root with `condition=bei einer Mykorrhiza` appear during mushroom retrieval. The majority of the iron content with `proportion=predominantly` is included in the steel retrieval. An indirect path must not continue to be learned as a new fact or identity.

## Procedure for new texts

In the case of texts expressly passed for learning, documented claims including source are checked, known concepts are resolved and taken over via the learning preview. Indeterminate cases remain withheld on the ground. The already usable part can thus expand the knowledge base, while analysis errors are improved separately.

Pure development and comparison tests continue to run with database copies. After this import, the real database contains the two texts as learned sources. It is therefore no longer an unskilled test environment for the same texts. To measure the benefits of prior knowledge, you need a new text and controlled database stands. A better automatic learning performance is not yet proven by this import alone.

## Wood text

The [Wood learning step](wood.en.md) documents a subsequent test with a new text and the curated acquisition of 37 further claims: 36 additional relationships and an additional evidence for an existing relationship. The above stock figures continue to describe the previous steel/pill import. The wood report lists the resulting counts and all evidence for the wood import.
