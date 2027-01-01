# Steel, 5,000-word learning test

[Deutsch](validation-steel-5000.md) · [Documentation](README.md)

**Latest recheck.** The isolated test import increased from 38 to 50 claims. It added 14 newly recovered claims and confirmed 36 again. Two previously accepted claims were deferred because audit confidence fell below the unchanged threshold. See [comparison and limitations](#complex-references-and-deferred-claims).

## Text and Objective

The [Test text](../tests/data/stahl-lerntext-de.txt) was created independently on 8 December 2026. It contains exactly **Words separated by empty space 5,000**, including titles and section headings, in 30 sections. Its SHA-256 is `82713227096494602702b0834aabafb50ebebeb772a765d897d0e4f224d56627`. The text remains unchanged during the test.

Topics are production, structure, heat treatment, alloy elements, corrosion, manufacturing, testing, applications and material cycles. The formulations also contain conditions, possibilities, negations, quantities, owners' evidence records and demarcations between material, component, process and property.

The goal is a fully edited review file with passed final audit. “Keine offenen Kandidaten” does not mean that all information of the text has been extracted. Confirmations, reasoned rejections, manual interventions and gaps in coverage are therefore identified separately. A flat-rate rejection of all open points is not a successful quality test.

## Technical setup

The input text is not a copied article. Individual technical key points have been examined on the basis of these sources. The source links are not transferred to the extractor as part of the learning text:

- [worldsteel: What is steel?](https://worldsteel.org/about-steel/what-is%20steel/) to the material family and to basic production routes.
- [worldsteel: Raw materials](https://worldsteel.org/steel-topics/raw-materials/) to ore, coke, scrap and the input materials of the two main routes.
- [worldsteel: Breakthrough technologies](https://worldsteel.org/climate-action/breakthrough-technologies/) for direct reduction and dependence of emissions on the production route.
- [University of Cambridge, DoITPoMS: Steels](https://www.doitpoms.ac.uk/tlplib/microstructural_exam/steels.php) to add, cool down and phase stabilization.
- [TWI: Heat Treatment Services](https://www.twi-global.com/what-we-do/services-and-support/manufacturing-production-support/heat-treatment) on the different tasks of heat treatments.
- [worldstainless: Introduction to stainless steels](https://worldstainless.org/about-stainless/what-are-stainless-steels/introduction-to-stainless-steels/) on chromium content and material families.
- [worldstainless: Corrosion properties](https://worldstainless.org/about-stainless/properties/corrosion-properties/) to passivation and its limits.
- [worldsteel: Life cycle assessment in the steel industry](https://worldsteel.org/sustainable-steel/life-cycle-thinking/life-cycle-assessment-in-the-steel-industry/) to consider several stages of life.

The NSS audit checks claims against the frozen input text. It is not an independent technical certification of the described materials or processes.

## Test setup

The test runs under NSS 1.4.29 with `qwen3.5:9b`, section size 1,600 characters, Ollama time limit 900 seconds per request and automatic second review. Starting points: Extraction v48, second review v64, Audit v31. A read-created copy of the existing knowledge database provides the current context.

All test data are below `build/steel-validation-20261208/`:

- `knowledge-test.db`: isolated copy for memory check and validation.
- `reviews/`: only the review files of this test.
- `baseline.json`: checksum, counter and output parameters.
- `source.txt`: unchanged text copy.
- `analysis.log`: complete first model run.

The first run corresponds to this call, with variables `NSS_DB`, `NSS_INGEST_HOME` and `NSS_ACTIVITY_DIR` set to the test directory:

```powershell
.\scripts\analyze.ps1 file .\tests\data\stahl-lerntext-de.txt `
  --analyzer ollama --ollama-model qwen3.5:9b `
  --ollama-timeout 900 --chunk-size 1600 --auto-review --review
```

`--review` creates the review file and does not yet write knowledge to the database. For open points, the stored original excerpts are used. Unnecessary complete new extractions are avoided. Each correction must pass general tests and counterexamples before another final audit.

## Result

### First completed run

The first test run is complete. Its final review file `3e361fe98e5d29d15da8` contains **405 candidates: 21 confirmed, 384 rejected or postponed, 0 open**. The final audit v36 is passed. The input was left unchanged. There was no complete new extraction. The search for coverage added eight candidates to the original 397.

| Status | Accepted | Rejected / reset | Pending |
| --- | ---: | ---: | ---: |
| First analysis | 46 | 327 | 24 |
| Re-examined after initial corrections | 33 | 333 | 31 |
| First final audit including new candidates | 8 | 353 | 41 |
| Second final audit | 10 | 373 | 22 |
| Third final audit | 23 | 376 | 6 |
| Fourth final audit | 15 | 380 | 10 |
| Fifth final audit | 21 | 382 | 2 |
| Sixth final audit | **21** | **384** | **0** |

Rules were corrected between the stands, tests were carried out and individual points were processed with justification. An audit could therefore also reopen previously confirmed claims. The intermediates were preserved. This was **No fully automatic pass**: The delegated test included explicitly documented individual case decisions. Of the final rejections, 328 come from the automatic tests and 56 from the subsequent individual review.

“Abgelehnt” does not mean “fachlich falsch” throughout. For example, “Ein Zugversuch liefert mechanische Kennwerte” and “Messungen ergänzen die Sichtprüfung” are understandable evidence. However, the newly registered runtime relations did not receive a sufficiently secure final approval. These cases are recorded as **Technical hedging gaps**. Other candidates actually contained wrong roles, missing conditions or unresolved references. Neither a general threshold was lowered nor an audit veto was passed to close the list.

43 Coverage notes remained without safe additional candidates. These are suspects, not 43 proven missing facts. Similarly, the ratio 21 to 405 is not a measured completeness or precision ratio. The test shows: The protection mechanisms work for the approved cases, the **Exploitation and general context resolution need to be significantly improved**.

### Runtimes on this computer

| Step | Runtime |
| --- | ---: |
| First analysis including second review | 15:24.591 |
| Re-review without re-extraction | 03:03.607 |
| Final audits 1 to 6 together | 06:21.729 |
| All pipeline calls together | **24:49.927** |
| Of which final audit | 00:23.162 |

Development, manual individual review and regression tests are not included in these pipeline times. The 23 seconds of the last audit apply to the remaining claims with reused cover search, not for the entire processing of a new 5,000 word text.

### Storage and retrieval

The atomic learning test in `knowledge-test.db` was successful: **33 new nodes, 21 new edges and 21 source evidence**. The existing steel nodes were reused. A second identical learning call did not change the database or the learning counter. An otherwise completely decided test review without current audit was blocked before any database change.

Checked calls, corresponding to the test database:

```text
Stahlschraube --BESTEHT_AUS--> Stahl --INSTANZ_VON--> Werkstoff

Anlassen --FOLGT_AUF--> Abschrecken
  condition: bei vielen gehärteten Stählen

Schwer zugängliche Spalten --KANN_ERSCHWEREN--> Wartung
Schwer zugängliche Spalten --KANN_ERSCHWEREN--> Reinigung
```

The retrieval via two edges, the condition obtained and both possible aggravation relationships were checked. No identity chants and no false tinder connections were learned. The test source received the explicit reliability 0.8 for this integration test. This is a test acceptance, not a measured technical probability.

The original database remained byte identical, with Schema 1 and its original 1,202 nodes, 919 edges and 931 evidence. Her SHA-256 remained `5538ad5822df2d9d12d396d9c3d621ffe22158e3218c7684deee767568da27cf`. Only the test copy was migrated to Schema 2 and supplemented with the test statements.

Available: **120 qualifier tests**, the ingestion regression tests and the newly linked C++ core tests. The additional tests also use concepts other than steel and check counterexamples. There is no free list of keywords from this input text.

### Evidence in the local test folder

- `initial-review.json`, `rechecked-review.json`, `audited-review-1.json` to `audited-review-5.json`: unchanged intermediate levels.
- `manual-decisions.json`, `audit-1-decisions.json` to `audit-5-decisions.json`: individual decisions with prior/after status and justification.
- `final-review-before-learning.json`: completely decided review file with passed audit before learning.
- `storage-validation.json`: counters, integrity checks, the 21 actually learned claims and full call responses.
- `before-commit.db`: backup of the test copy immediately before the learning test.
- `analysis.log`, `recheck.log`, `audit-1.log` to `audit-6.log`: model runs including runtimes.
- `core-tests.log`, `qualifier-tests.log`, `ingest-tests.log`: regression results.

These files contain local test and memory data and remain under the unversioned `build/` directory. The check-in text and this report contain the reusable test description.

## Errors found and corrected in the test

- **Compound words:** “Stahl” in “eine Stahlschraube” was mistakenly read as a counted component. Word limits prevent this false quantity warning. Real data such as “zwei Wasserstoffatome” remain protected.
- **Rate limits:** A preceding sentence before “während” or “wohingegen” shall not provide any allegedly missing adjectives for the following subject.
- **Possible action:** “Eine Charge ermöglicht es, Produkte zuzuordnen” does not mean “Charge ermöglicht Produkte”. The test also takes into account flecked shapes such as “Produkten”.
- **Unresolved references:** Indeterminate “Reaktionen”, “Wirkung”, “Verhalten” or “Ergebnis” are not automatically approved without sufficient reference. Also “beeinflusst ihre Dauerhaftigkeit” must not lose the owner.
- **Scope:** “Anlassen folgt bei vielen gehärteten Stählen auf Abschrecken” retains the complete condition at the edge.
- **Possibility:** `KANN_ERSCHWEREN` receives the “kann” and “können” respectively. `KANN_BEEINFLUSSEN` now also recognizes the previously overlooked plural forms.
- **Audit mandate:** Canonical verb meanings are explicitly explained. “nutzt” is no counterevidence to `VERWENDET` for appropriate grammatical roles. A atomic claim does not have to contain all other independent claims of the same sentence. Its own conditions must be fully preserved.
- **Complete proof of sentence:** Closely limited patterns check whole claims including modality and complete concepts. Clear lists of influencing factors or independent goals allow individual edges. “Nur gemeinsam”, simultaneously listed factors and objectives, unclear owners, conditions or swapped roles do not allow this simplification. General approval threshold: still 0.98. The existing special route requires a positive, non-contradictory model to be verified from 0.95 **and** onwards. Such evidence may give rise to an independent investigation, the negative or still too weak judgment of which remains barring. Previous and new model values are recorded unchanged.
- **Repeated coverage search:** A cache holds closed raw responses per unchanged alert. He doesn't store approvals. Current quality rules are running again and new candidates remain open. Source, search sentences, model, server, relation catalog, prompt and output schema enter the key. Failed answers are not saved.

The technical significance of “Zunder” was additionally tested against the existing memory: flammable ignition material and oxidation products in steel are different meanings of the same word. The existing nodes are therefore not reused or merged solely by name.

## Repeated final audit

After own decisions, the same review will be re-examined:

```powershell
.\scripts\analyze.ps1 review audit <job-id> `
  --ollama-model qwen3.5:9b --ollama-timeout 900
```

If the cover job is exactly the same, it can also appear:

```text
Coverage check reused the previous extraction and reapplied quality rules
```

This only means that the AI does not have to extract the same source sentences again. The final audit of the confirmed claims and their locks remain active. A new analysis job with `--force` gets its own review and thus a cache. This is also useful if a model has been replaced under the same name and new raw answers are explicitly desired.

## Improved knowledge yield

On 8 December 2026, the deferred candidates were re-examined. The original file remained bytes equal to 5,000 words. The database copy comes from the state **before** of learning the previous 21 claims. The real user data and the artifacts of the first pass were not overwritten.

The study found two different causes: indeed unsuitable model proposals remain blocked, but a false proposal had often concealed the proven content of its sentence. In addition, there were missing relations rules and misunderstood English audit statements.

Changes in the general learning process:

- Fully recognized source sentences generate independent substitute candidates, even if a rejected model proposal exists from this sentence. This works with a new analysis and with the complete check of an unchanged original file. No further complete AI extraction required.
- `LIEFERT`, `BEWERTET`, `ERGAENZT`, `SCHUETZT`, `STABILISIERT` and `KANN_STABILISIEREN` complete the catalogue. Automatic rules require complete, matching grammatical roles. `STABILISIERT` remains manual for the time being.
- Explicit process conditions and possible alternatives remain at the claim. An abbreviated object term must not be learned in addition to the complete concept as unlimited claim.
- Closely limited neighboring sentence patterns can obtain property owners. Ambiguity, sales jumps and unclear quantities remain blocked.
- Audit v38 requires the review of the original German terms and the actual direction of the candidate fields. False translations are less likely. No model verdict is automatically overruled.

The additional candidates undergo preliminary review, local second review, memory check and independent audit. The boundaries remain **0.98 general** and **0.95 only with positive, non-contradictory model verdict plus complete source verification**. A stricter user attitude remains effective.

| Comparison | Previous behavior | After improvement |
| --- | ---: | ---: |
| Confirmed claims stored in the isolated learning test | 21 | **38** |
| In addition to the previous level, | – | **17** |
| Of which previous claims received | – | **21 of 21** |
| Total candidates including additional requests | 405 | 428 |
| Rejected or duly deferred | 384 | 390 |
| Open after completion | 0 | 0 |

That's about **81 % more stored claims**. The different candidate numbers are created by 28 reclaimed candidates during the recheck and three additional audit candidates, based on the 397 first proposals. A false proposal and its complete replacement may be separate test points. The ratio is therefore still not a measurement of complete text coverage or professional precision.

Examples of additional, conclusively confirmed relationships:

```text
verzinktes Stahlblech --BESITZT--> Stahlgrundwerkstoff
verzinktes Stahlblech --BESITZT--> Zinkschicht
Zugversuch --LIEFERT--> mechanische Kennwerte
Härteprüfung --BEWERTET--> Widerstand gegen das Eindringen eines Prüfkörpers
Messungen --ERGAENZT--> Sichtprüfung
Nickel --KANN_STABILISIEREN--> Austenit

elektrische Energie --WANDELT_UM_IN--> Wärme
  condition: im Ofen
Wasserstoff --KANN_DIENEN_ALS--> Reduktionsmittel
  condition: in geeigneten Verfahren
Reduktionsmittel --BEEINFLUSST--> Emissionen
  condition: Bei der Stahlherstellung
```

The heat node **424** was actually reused. No second “Wärme” was produced. Similarly, steel remained the existing nodes 294. No identity edge and no false link between the various meanings of Zunder were added.

### Examination and remaining limits

The recheck initially automatically confirmed 60 candidates and left 31 open. The subsequent individual review removed still incomplete owner evidence records, lost restrictions and duplicates. 40 claims went into the audit. For hydrogen, the substance node 182 was chosen because of two existing types. No fusion took place. So that was **No complete unattended passage**.

The first audit confirmed 34 claims and provided three further proposals. After the improved German audit statement, 38 were confirmed. The two owners' dewatering and corrosion protection resolutions remained at 0.94 despite the correct representation and thus under the existing approval threshold. They were explicitly **deferred, not referred to as wrong**. The final audit confirmed the remaining 38 claims without new open points.

47 Cover instructions remain. These are heuristic suspects, not 47 proven missing facts. Long reference chains, comparative quantities, complex multiple relationships and ambiguous property owners remain essential limits. Improvement is progress, not yet proof of comprehensive automatic learning.

| Measured step | Runtime |
| --- | ---: |
| Recheck including recovery and second review | 05:29.990 |
| Audits 1 to 3 together | 04:04.476 |
| Pipeline calls of this review together | **09:34.466** |

It does not include development, individual decisions and regression tests. Nor is this a runtime for a complete first-extraction of a new text.

**126 specific tests, complete ingestion tests and newly compiled C++ core tests passed** The atomic learning test produced 57 new nodes, 38 edges and 38 evidence. A second identical learning call remained byte-equal and did not generate any gain. A completely decided review without a current audit was blocked before each database change. Multi-step call, conditions received and node re-use were checked.

The original database remained bytes equal to 1,202 nodes, 919 edges and 931 evidence. Its SHA-256 checksum documented above is unchanged. Database scheme and learning protocol have not been changed by this review.

Artifacts: `build/steel-yield-20261208/`, in particular `recheck-result.json`, `before-curation.json`, `audit-preparation-decisions.json`, `after-audit-1.json` to `after-audit-3.json`, `final-review-before-learning.json` and `storage-validation.json`. Completed test review: `aa1ce19186db099cae8c`. The test database received source reliability for the integration test 0.8, as in the first test. This value is a test acceptance and not a measured truth.

## Complex references and deferred claims

The following check continues to use exactly the same 5,000 word text and database output. The text has not been simplified for the new rules. The previous test databases are retained as a comparison.

| Result | Before | Current behavior |
| --- | ---: | ---: |
| Finally confirmed and learned in the test copy | 38 | **50** |
| Previous claims again approved | – | 36 |
| Additional claims | – | **14** |
| Previous claims currently reset | – | 2 |
| Total test points, including replacement proposals | 428 | 437 |
| Rejected or duly deferred | 390 | 387 |
| Open after completion | 0 | 0 |

The net increase is twelve claims. The 387 remaining test points include false, duplicated, incomplete and not yet confirmed candidates. They are not a census of false sentences in the original. This state of affairs is also not a complete record of the entire textual knowledge.

### What additional relationships are covered?

| Reference | Additional claims | Limitation received |
| --- | ---: | --- |
| Tasks of coke: heat supply and support of reduction | 2 | In the traditional blast furnace process |
| Required temperature and cooling depend on composition and component | 4 | When hardening suitable steels |
| Effect of tempering depends on temperature, duration and steel grade | 3 | with many hardened steels |
| Dewatering and corrosion protection influence the durability of the construction | 2 | Owners explicitly received |
| Duplex steels have ferritic and austenitic components | 2 | Joint Noun Completed |
| Cold rolling can affect the dimensional stability of a sheet | 1 | Possibility to get and owner |

Examples from the actual stored test statements:

```text
Koks --TRAEGT_BEI_ZU--> Reduktion
  condition: im traditionellen Hochofenprozess

erforderliche Temperatur --HAENGT_AB_VON--> Zusammensetzung geeigneter Stähle
  condition: Beim Härten geeigneter Stähle

Wirkung des Anlassens --HAENGT_AB_VON--> Temperatur
  condition: bei vielen gehärteten Stählen

Korrosionsschutz --BEEINFLUSST--> Dauerhaftigkeit der Konstruktion
Duplexstähle --BESITZT--> ferritische Gefügeanteile
Kaltwalzen --KANN_BEEINFLUSSEN--> Maßhaltigkeit eines Blechs
```

The temperature of the starting effect refers to the existing nodes **205 [physical_quantity]**. The already tested conversion of electrical energy into heat continues to use **424**. Steel remains **294**. Neither an identity edge nor an inadmissible union of the Zunder meanings arose.

### What has been changed in the learning process

- Limited set sequences bind a task bearer or a named process to later references to earlier terms. All intermediate sentences and the complete evidence are retained. Additional actors, change of topic or change of sales prevent this resolution. The audit trail also controls the original paragraph limits.
- Divided nouns and property owners in enumerations are completely reconstructed. Negations, alternatives, common conditions and separate owners do not allow flat-rate distribution.
- Both local tests receive a mechanically reconstructed representation of the references to earlier terms. The audit also sees the grammatical roles of fully recorded lists. This presentation does not confirm any claim in advance.
- For long sources, the second review reads complete relevant original paragraphs instead of each partial call. Separate sections are marked as such. The fixed tests continue to use the whole source.
- Second review and final audit use the same existing description of the relationship meanings. This eliminates an observed contradiction between “hilft bei” and `TRAEGT_BEI_ZU` without redefining the relation.

The rules do not contain a list of steel terms. Control cases use samples, containers, machines, filters and enclosures. There remain limited language patterns. Any long chains of references are not yet resolved.

### Test, manual intervention and limitations

The revised check resulted in 62 automatic confirmations, 334 automatic rejections and 38 open points. Known incomplete variants were again compared with their evidence. Three existing claims were examined individually, as well as the node types of hydrogen and temperature selected. 50 claims went into the first audit. This confirmed all 14 new claims, but dropped two previous role relationships at **0.94**:

```text
kohlenmonoxidhaltige Gase --KANN_DIENEN_ALS--> Reduktionsmittel
Wasserstoff --KANN_DIENEN_ALS--> Reduktionsmittel
  condition for each: in geeigneten Verfahren
```

Both of them are left behind. The minimum limit **0.95 with complete source verification** and the general limit **0.98** have not been changed. A lower value will not be raised. An unchanged request will not be repeated to obtain a lower number. This did not delete previous test data and existing knowledge.

Two claims to the material specification were specifically confirmed locally again after the standardized catalog declaration. A later audit switched the direction of the claim over coatings. The complete audit consisted of v40: **50 of 50 passed, no new open points** after the mechanical role display and a tested, unique test path. In the last real audit no additional countercheck was required. The negative judgment in the corresponding regression test remains explicitly binding.

The run continued to require recorded individual decisions. The 50 claims are therefore not proof of a completely unattended learning process. 47 heuristic coverage instructions remain. Other gaps include owners via paragraph boundaries, volume comparisons and relationships with several jointly required roles.

| Measured pipeline calls | Runtime |
| --- | ---: |
| First developmental run of the Recheck, v67 | 05:33.158 |
| Recheck with focused evidence, v68 | 04:50.632 |
| Targeted review of the two catalogue cases, v69 | 00:11.615 |
| Audits 1 to 3 together | 05:12.803 |
| Revised procedure without first development run | **10:15.049** |
| All pipeline calls of this verification | **15:48.208** |

Development, individual decisions and regression tests are not included in these times. No complete first-extraction was repeated. This measurement is not a general speed comparison between model sizes.

**134 passed targeted tests, complete ingestion tests and the Windows package test** The package lists for Windows and Linux contain the new module. The real atomic learning test generated 71 new nodes, 50 edges and 50 evidence in the separate test copy. The second identical learning call remained byte the same. A review file without current audit was blocked before each database change. Multi-step call, full conditions and node re-use have been checked.

The original database remained bytes equal to 1,202 nodes, 919 edges and 931 evidence. Also the text checksum remained unchanged. Database scheme and learning protocol were not changed in this review.

Artifacts: `build/steel-references-20261208/`, in particular `recheck-result.json`, `audit-preparation-decisions.json`, `catalog-recheck-decisions.json`, `audit-1-resolution-decisions.json`, `audit-2-resolution.json`, `final-review-before-learning.json` and `storage-validation.json`. Completed test review: `71bdd0fa9d8d24618152`. Source reliability in the memory test: 0.8 as a test acceptance.

## Comparison of sources and stability measurement on 9 December 2026

The unchanged level of 50 accepted edges was then compared with a pre-established sample of 90 knowledge units made up of all 30 text sections. **21 are completely covered, 5 partly, 64 missing** The units may require several edges. This quota is not a precision measurement, no complete text inventory and no claim about a purely automatic extraction. The comparison level contains the manual decisions documented above.

A solid component test with 12 correct and 12 deliberately falsified claims resulted in five runs, depending on the arrangement **9 to 10 correct approvals** and **no false approval**. The model alone confirmed several wrong variants. The audit rules and approval thresholds prevented their adoption. Two correct references to earlier terms failed due to the additional final sentence of a longer evidence. Another correct candidate was confused with his wrong modality variant, depending on the arrangement.

The [Complete measurement description](learning-evaluation.en.md) contains methods, limits, individual findings, runtimes and repeatable commands. The [Source comparison list](steel-reference-baseline.en.md) shows all 90 units and their result assignments. The measurement did not change either learning rules or quality thresholds and did not store any new knowledge in the real database.
