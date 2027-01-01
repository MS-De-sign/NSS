# NSS 1.3.1 · Run an automatic second review

[Deutsch](architecture-1.3.md) · [Documentation](README.md)

NSS 1.3.1 reduces the number of manual decisions while keeping the model separate from database writes. The `--auto-review` option uses two local Ollama passes.

```text
Source text
   │
   ├─ 1. Extract candidate claims
   │
   ├─ NSS rules check the evidence, relation and terms
   │   ├─ blocked by rules → automatically rejected
   │   └─ new relation     → manual decision
   │
   ├─ 2. Check only prevalidated claims again
   │
   └─ Review file
       ├─ clearly supported → accept provisionallyed
       ├─ clearly false     → rejected
       └─ unclear or edited → manual decision
```

The pre-validated claims shall be examined in packages of up to eight candidates. The model response includes only candidate ID, decision, evidence, verification security and justification. A limited output length prevents endless structured answers. Up to 3,072 output tokens are available for extraction. Does Ollama once not deliver a complete JSON, repeats NSS the same local call automatically exactly once. If the ground was already `length`, the extraction is not repeated with an even longer response: NSS only shares this source section in sentence or paragraph boundaries and processes up to five division planes. The compact second review reserves 256 tokens basic requirement and 256 tokens per claim. In case of a delay in length there, the one-time replay reserve increases up to a maximum of 4,096 tokens.

In addition, NSS limits the maximum allowed number of claims based on the actual length of each section or subsection. A 200 character long part of the text must therefore no longer fill the model with hundreds of structured claims. The technical ceiling remains 40 claims per call.

The automatic preliminary review does not yet store any knowledge. It only makes preliminary, comprehensible decisions in the review file. Since NSS 1.4.29, Ollama reviews must pass `review audit` once every candidate has a decision. Only then does the final review commit write all allowed claims together into the database.

Before an automatic approval NSS also controls locally particularly error-prone forms of meaning. Local relations need an explicit local evidence. `EMPFOHLEN_FUER` requires that the subject node itself be recommended. A recommending organization is not the recommended object. `DIENT_ZU` requires a clear purpose or fitness certificate. Vage references such as `diese Entwicklung`, undivided lists and concepts with embedded examples are blocked. Taxonomy directions are also established: `Buche ist eine Art von Laubbaum` results in `Buche --UNTERART_VON--> Laubbaum`, never the reverse subartrelation.

Modality is also preserved deterministically. Evidence containing `kann`, `können`, `konnte`, `konnten`, `könnte`, `würde`, `wenn`, `falls`, `möglich`, `möglicherweise`, `potenziell`, `unter Umständen` or `ist in der Lage` cannot support an unconditional form of `VERURSACHT`, `FUEHRT_ZU`, `ERZEUGT`, `VERHINDERT`, `ERHOEHT`, `VERRINGERT` or `BEEINFLUSST`. If there is a matching `KANN_*` relation, NSS normalizes the candidate to this relation before the second review. From `Hochwasser --FUEHRT_ZU--> Überschwemmungen` with the evidence `führen können` becomes thus `KANN_FUEHREN_ZU`.

The evidence check also keeps close meanings apart. `geprägt` is `PRAEGT` and `WIRD_GEPRAEGT_VON` respectively, but not `BESTIMMT` or `WIRD_BESTIMMT_VON`. `dient als` describes a role and is stored as `DIENT_ALS`. `DIENT_ZU` is reserved for purpose or suitability. If the model still delivers `DIENT_ZU`, NSS normalizes the candidate to the catalogued role relation before the second review.

The evidence reconciliation continues to require the same word sequence as the source, but is no longer dependent on case-sensitiveness, blank space or typographical punctuation. After successful alignment NSS replaces the model quotation with the exact complete original set. A paraphrase or a changed sequence of words remains blocked. Concepts are anchored against this original sentence, including conservative German forms of flexion.

Clear noun lists are disassembled into atomic candidates before the test. `Atmosphäre besteht aus Stickstoff und Sauerstoff` therefore generates two separate claims. Coordinated adjectives such as `physikalische und chemische Abläufe`, names such as `Nord- und Ostseeküste`, alternatives and nested brackets are not blindly separated. They remain blocked in case of lack of clarity.

If the decision of the local test model contradicts its own reasoning, NSS does not make an automatic decision. An `reject`, on the basis of `source explicitly states ... match exactly` or `accept`, the reason for which the claim is referred to as blank, is reduced to manual testing.

Unknown relation names pass a local form check before manual review. Unique variants such as `HANGT_AB_VON`, `BEBEFINDET_SICH_IN`, `BEEINFLUSSEN_KOENNEN` and `ENTHAELT_UNTER_ANDEREM` are normalized to existing catalog relations. Catalogual spelling errors, contradictory forms such as `HAT_UNTERART_VON` and plural/infinitive predicates such as `ZEIGEN_VON` are blocked. A truly new, correctly shaped relationship remains open and needs to be explicitly approved.

Common, clearly delimitable meanings now have fixed catalog entries: `DIENT_ALS`, `DAUERT`, `KORRELIERT_MIT`, `BASIERT_AUF`, `IST_ZUGEORDNET_ZU`, `WIRD_BEEINFLUSST_VON`, `WIRD_BEDINGT_DURCH` and `TRAEGT_BEI_ZU`. This does not create freely formulated variants for the same meaning. Correlation remains explicitly separated from causality.

For the duplicate recognition of a single import order NSS takes into account few conservative flexions variants. Thus, for example, the same claim with `Makroklima` and `Makroklimate` can only be approved once. This test applies only to identical relation, object and position within the import. It does not claim identity, does not create an identity edge and does not merge any existing database nodes.

## Recommended invocation

A model for extraction and testing:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3:14b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

The same procedure is available under Linux:

```bash
sh scripts/analyze.sh file ./wissen.txt \
  --analyzer ollama \
  --ollama-model qwen3:14b \
  --ollama-timeout 900 \
  --chunk-size 1600 \
  --auto-review \
  --review
```

Sample output, shortened:

```text
NSS ingestion review_required: 12 candidates not saved, review required
  0001: preview (12 candidates, 8 auto-accepted, 2 auto-rejected, 2 pending)
  Local automatic review: 8 accepted, 2 rejected, 2 pending
  Review file: ...\ingestion\<job-id>.review.json
  Total runtime: 00:14:37.482 (877.482 seconds)
```

The runtime is measured with a monotonous clock over the current analysis process. JSON outputs contain `runtime_seconds` decimal numbers and `runtime_display` in format `HH:MM:SS.mmm`. In the case of a continued order, the time refers only to the current call. Intermediates taken over are not added retroactively to the runtime.

The following menu shows only the two still open cases:

```powershell
.\scripts\analyze.ps1 review
```

```text
Decision 1 of 2 · c0001-claim-0002
Evidence: “...”
Feuer --ERZEUGT--> Wärme
Does the evidence support this exact subject, relation and object?
[1] Yes, supported – accept provisionally
[2] Unclear or needs expertise – do not learn
[3] Edit  [4] Incorrect or reversed – reject
[5] Later  [Q] Quit
```

The figures in the example are not a quality guarantee and depend on text and model.

## Use a separate model for review

Optionally, another locally installed model can take over the second test:

```powershell
.\scripts\analyze.ps1 file .\wissen.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-review-model qwen3:14b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

This allows the smaller model to quickly create candidates, while the stronger model only controls. Without `--ollama-review-model`, NSS uses the `--ollama-model` model for both runs. Two runs need more computing time than a simple analysis, but usually reduce the number of manual decisions.

## Conditions for an automatic review

A candidate will only be allowed automatically if all of the following conditions are met:

- the second run shall be `accept`.
- its review confidence is at least `0.98` by default.
- Subject, relation, object and statement remain semantically unchanged.
- the source rate has the same normalized sequence of words in the source section and is then replaced by the exact original sentence.
- the deterministic NSS rules again accept concepts, direction, relation, modality and anchors.
- the claim is positive, without contradiction and without any additional context.
- The same sentence of knowledge has not been allowed automatically in the current import.

The test model may extend a quotation too short to the complete original set. It may not make an `verursacht` or replace a concept for an automatic approval of `kann verursachen`.

The following cases always remain manual:

- semantic corrections.
- unknown or newly proposed relationships.
- conflicting claims.
- historical, theoretical, attributed or otherwise limited claims.
- Decisions below the safety limit.
- conflicting decisions and justifications of the test model.

The last line in 1.3.1 means: technically invalid candidates are automatically rejected and remain visible in the audit log. They no longer appear to be an open decision. An unknown, but formally permissible relationship remains open, because only a person may assign it to the catalogue or approve it again.

A clearly false claim may automatically reject the second test. This prevents false knowledge, but can also discard a usable claim in doubt. The rejection therefore remains visible and auditable in the review file.

## Threshold and environment variables

The standard limit value is deliberately strict:

```powershell
--auto-review-threshold 0.98
```

A higher value leaves more cases open. A lower value reduces work, but increases the risk of false automatic approval. For a knowledge store `0.98` is the recommended starting point. Changes should first be measured with representative test texts.

The options can be set permanently:

```text
NSS_OLLAMA_MODEL
NSS_OLLAMA_REVIEW_MODEL
NSS_OLLAMA_TIMEOUT
NSS_AUTO_REVIEW_THRESHOLD
```

## Safety limit

The second model response is not an independent truth and a specified test reliability is not automatically statistically calibrated. NSS therefore combines it with unchangeable rules and keeps the database commit separate. For high-quality sources, new fields of expertise and new types of relations a sample-like human quality control remains useful.

The previous call without `--auto-review` remains unchanged and continues to submit any candidate for a manual decision.

During a run not issued as JSON NSS shows the current step:

```text
Chunk 1/24: extracting candidate claims
Chunk 1/24: 1 prevalidated, 0 new relations, 2 blocked by validation
Chunk 1/24: local second review 1/1 (1 claim)
```

For example, a too dense section appears:

```text
Chunk 7/24: structured response too long, splitting into 3 parts
Chunk 7/24: extracting part 1/3
```

## Resume after interruption

At `--review`, NSS writes a local intermediate status after each major section that has been fully analyzed. For example, if Section 17 is not used, the results of Sections 1 to 16 are retained. The same unaltered command takes over at the next start:

```text
Chunk 1/24: restored from checkpoint
...
Chunk 11/24: restored from checkpoint
Chunk 12/24: extracting candidate claims
```

The intermediate level is bound to contentshash, analyzer, model, limit value and section number. A modified file or configuration therefore receives a different job. After successful creation of the actual review file, the temporary continuation file is automatically removed. `--force` ignores an existing intermediate and re-analyses everything.
