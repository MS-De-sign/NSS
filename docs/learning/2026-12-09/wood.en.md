# Wood, local analysis and 37 curated claims

[Deutsch](wood.md) · [Documentation](../../README.md)

This report describes the initial comparison and curated import. [Later improvements](../../validation-wood.en.md) raised the number of automatically accepted claims from 6 to 15 at the same thresholds.

On 9 December 2026, Codex checked the local `qwen3.5:9b` analysis of a new 701-word text about wood against the original. The curated import added **37 checked claims to the live database**. It created 36 new relationships and added evidence to one existing relationship.

## Text and sources

The [original German text](../../../tests/data/holz-lerntext-de.txt) covers composition, moisture, swelling and shrinkage, thermal conduction and wood-decaying fungi. We wrote a summary based on the sources below and froze it before analysis. The text stayed unchanged after we saw the model output.

The technical topics were compared on the basis of these publications:

- Structure and components: [WSL – Wood chemistry](https://totholz.wsl.ch/de/totholz/abbau-von-holz/holzchemie/).
- Moisture and Measurement Changes: [BuildingNet Knowledge – Moisture Technical Properties of Wood](https://www.baunetzwissen.de/holz/fachwissen/werkstoff-holz/feuchtetechnische-eigenschaften-von-holz-8620963).
- Thermal conductivity: [WECOBIS – Constructional solid wood](https://www.wecobis.de/bauproduktgruppen/bauprodukte-aus-holz/vollholzprodukte/konstruktionsholz-pg.html).
- Fats: [WSL – Wood rots](https://totholz.wsl.ch/de/totholz/abbau-von-holz/holzfaeulen/).
- Growth conditions: [Federal Environment Agency – Wood-destructive mushrooms](https://www.umweltbundesamt.de/holzzerstoerende-pilze).
- Habitat and degradation: [WSL – Life in dead wood](https://www.wsl.ch/de/wald/biodiversitaet-naturschutz-urwald/leben-im-totholz/), [WSL – Multifaceted habitat](https://totholz.wsl.ch/de/totholz/vielfaeltiger-lebensraum/).

```text
SHA-256 of the original text:
f762f69efa90c95c998af201ec8af7830945e711f4cb5b2e1d4db9e1ed14c29b
```

## What the local model extracted on its own

The analysis ran on a copy of the live database, including the previously learned steel and mushroom knowledge. She didn't write any claims in the database. Settings: `qwen3.5:9b`, section size 1,600 characters, time limit 900 seconds per request, automatic second review, threshold `0.98`, memory check active. Extraction version `v50`, second review `v70`.

| Result after merge | Count |
| --- | ---: |
| Candidates | 47 |
| Automatically Confirmed | 6 |
| Rejected | 39 |
| Pending | 2 |
| Runtime | 111.478 seconds |

The memory check reported 4 new claims, 5 with neighbor knowledge and 1 with exact existing relationship. These counters concern his tested candidates, not all sets or later curated claims. The run contained four targeted follow-up runs to a total of nine source sentences.

**The six confirmations are not a passing final audit** Two points remained open. A final automatic audit was not carried out. The automatically confirmed classification `Holz --INSTANZ_VON--> pflanzlicher Werkstoff` was also noticeable during counter-reading: the claim over a general material category was modelled as `IST_ZUGEORDNET_ZU` for import. The instance predicate has not been adopted.

Other weaknesses observed are inappropriate relation names such as `KANN_NIMMEN_AUF`, lost owner's evidence records, and a contradictory objection to `Holzzerstörende Pilze --BENOETIGT--> geeignetes Holz`. These findings are found in [wood-local analysis.json](wood-local-analysis.json). The original local review file remains unchanged under `build/wood-learning-20261209/reviews/7781b8a4c925a02256ad.review.json`.

The fact that existing concepts have been recovered is observed. A higher analysis quality by prior knowledge is not yet measured: A controlled comparison of the same text without this prior knowledge is missing.

## What was actually learned

Codex reviewed the original paragraphs and created a separate learning plan. It also contains evidenced information that the local AI had omitted or formulated inappropriately. The 37 claims are therefore not a mere approval of the six automatic confirmations. Evidence and individual justifications are given in [wood-reviewed.json](wood-reviewed.json).

Examples of stored relationships:

```text
Holz --ENTHAELT--> Cellulose
Holz --KANN_AUFNEHMEN--> Wasser
Holz --KANN_ABGEBEN--> Wasser

Feuchtegleichgewicht von Holz --HAENGT_AB_VON--> Temperatur
  Condition: bei Kontakt mit Luft

Wasseraufnahme in die Zellwände des Holzes --FUEHRT_ZU--> Quellen von Holz
  Condition: unterhalb des Fasersättigungsbereichs

Holzabbauende Pilze --KANN_ZERLEGEN--> Bestandteile des Holzes
Holzabbauende Pilze --IST_ZUGEORDNET_ZU--> Pilze

Fortgeschrittene Braunfäule --VERRINGERT--> Festigkeit des betroffenen Holzes
  Degree: strong (erheblich)
```

The three reusable possibilities `KANN_AUFNEHMEN`, `KANN_ABGEBEN` and `KANN_ZERLEGEN` were tested against their existing basic relationships, tested on a database copy and then supplemented in the local catalog. All are directed, positive and not transitive. Definitions: [wood-relations.json](wood-relations.json). They were not yet available in the initial local analysis test. No program code or approval thresholds have been changed. Their detection by the automatic analyzer has not already been proven with this import.

The joint quantity scope at “vor allem Cellulose und Hemicellulosen”, possible occurrences of brown rot and the possible participation of bacteria were postponed. The import does not replace such formulations with stronger or inappropriate claims.

## Stored records, provenance and verification

| Contents | Before | After | Growth |
| --- | ---: | ---: | ---: |
| Concepts | 1,316 | 1,346 | 30 |
| Relations | 1,004 | 1,040 | 36 |
| Sources | 16 | 17 | 1 |
| Information items | 38 | 39 | 1 |
| Evidence records | 1,016 | 1,053 | 37 |

Ten existing nodes were used, including wood **166**, water **24**, heat **424**, temperature **205**, mushrooms **1346** and dead wood **1363**. Wood retains its previous technical node type `fuel`. Its importance as a material fits the new claims. There was no second wood nodes. Similar, but not synonymous concepts like “Nahrungsquelle” and “Nährstoffquelle” were not combined automatically.

The new source entry has ID **18**, information item ID **40** and stable section `curated-wood-20261209-v1`. The origin is the own doctrinal text with `source_reliability=0.6`. The assessment of source fidelity by Codex is documented with `extraction_confidence=0.99`. These are not calibrated truth probabilities.

Like the previous own texts, Holz uses Independence Group `nss-codex-authored-learning-texts`. The existing context `Totes Holz --DIENT_ALS--> Lebensraum` received a second document, but remains at **an Independence Group**. The core also reinforces repetitions within a group with decreasing contribution: weight `0.361022 → 0.501010`, confidence `0.610136 → 0.667116`. A common group does not completely stop the reinforcement. It does not make it a second independent source.

Before and after the import, consistent backups were created:

```text
build/wood-learning-20261209/before-learning.db
build/wood-learning-20261209/after-learning.db
```

All 37 stored claims were checked against learning plan, endpoints, relation, limitations, evidence and source. The comparison of the backups shows only the expected change in weight and confidence of the repeatedly used edge **1048** for existing data sets. The three relationship definitions are additional records. The subsequent calls regularly update access meta data and are outside of this comparison. The complete database check resulted in `ok`, without foreign key violations.

A new preview of the same learning plan revealed:

```text
37 unchanged, 0 neue Begriffe, 0 new relations, 0 new evidence records
```

The complete assignment is in [wood-stored-result.json](wood-stored-result.json), the call control in [wood-retrival-check.json](wood-retrieval-check.json).

## Check your own database

For the database used here, first select their previous location. This sets the path for the current PowerShell session and prevents accidental retrieval from another NSS database:

```powershell
$env:NSS_DB = Join-Path $env:USERPROFILE 'AppData\Local\NeuroFS\knowledge.db'
.\scripts\nss.ps1 recall 166 --depth 3 --limit 500 --min-score 0
```

Extract, legible shortened, with IDs of this local database:

```text
Wasser                 KANN_AUFNEHMEN       depth=1 score=0.220273
Cellulose              ENTHAELT             depth=1 score=0.220273
Holzabbauende Pilze     KANN_ZERLEGEN        depth=2 score=0.0412421
Pilze                  IST_ZUGEORDNET_ZU    depth=3 score=0.00772183
```

The actual path to the previous fungal node is:

```text
Holz <--TEIL_VON-- Bestandteile des Holzes
     <--KANN_ZERLEGEN-- Holzabbauende Pilze --IST_ZUGEORDNET_ZU--> Pilze
```

This is a found connection over supported edges. No new identity or automatic claim about all mushrooms is derived from this. Recall returns the best path per destination node. Therefore, the wood retrieval shows water once, although both reception and delivery are stored. The levy can be checked individually with origin:

```powershell
.\scripts\nss.ps1 evidence explain 1081
```

The verified output indicates the supporting document and its origin (file path abbreviated, line broken):

```text
1101  stance=support  confidence=0.99
      source=file:...\tests\data\holz-lerntext-de.txt
      ref=curated-wood-20261209-v1
```
