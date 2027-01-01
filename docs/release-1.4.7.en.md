# NSS 1.4.7 · Roles, purposes and modality

[Deutsch](release-1.4.7.md) · [Documentation](README.md)

NSS 1.4.7 hardens the local learning process with a short text about grass. The aim is not to deal specifically with this one topic. The new rules describe general German sentence patterns and also apply to other contents.

## Improvements

### Role and purpose remain separate

Formulations with `als` often describe a role, but formulations with `für`, `zur`, `zum` or `bei der Produktion` describe a purpose:

```text
Gras wird als Tierfutter verwendet.
Gras --DIENT_ALS--> Tierfutter

Grassilage wird bei der Produktion von Biogas eingesetzt.
Grassilage --WIRD_VERWENDET_FUER--> Produktion von Biogas
```

Both claims from the same sentence are also possible:

```text
Grassilage wird als Substrat bei der Produktion von Biogas eingesetzt.

Grassilage --DIENT_ALS---------------> Substrat
Grassilage --WIRD_VERWENDET_FUER-----> Produktion von Biogas
```

### Modality applies to the corresponding predicate

A later `kann` no longer automatically makes any previous claim of the same sentence uncertain:

```text
Gras wird zur Dachabdeckung verwendet, die auch als Dachbegrünung erfolgen kann.

Gras --WIRD_VERWENDET_FUER--> Dachabdeckung
```

If the modal word is directly used, the claim is correctly protected as a possibility:

```text
Gras kann als Tierfutter verwendet werden.
```

This sentence must not be reinforced unattended as an absolute fact.

### Other German Set Forms

- `trat ... auf` and `traten ... auf` respectively are recognized as separate forms of `TRITT_AUF_IN`.
- `gehört zu`, `gehören zu` and the proposed relation names `GEHOERT_ZU` and `GEHOEREN_ZU` respectively are shown on `IST_ZUGEORDNET_ZU`,
- `wird genannt` and `wird einfach genannt` are shown on `WIRD_BEZEICHNET_ALS`,
- an additional role check blocks a subject that occurs only in a later auxiliary sentence.

## Regression results for the grass text

The existing test run contained 51 merged candidates. With the rules of 1.4.6, the final stage was:

```text
1 automatically accepted
42 automatically rejected
8 pending
```

A purely deterministic re-screening of the same candidates with 1.4.7 results:

```text
16 known claims
5 relation proposals
30 rejected candidates
```

Four of the well-known claims use `IST_ZUGEORDNET_ZU`. They remain deliberately manual, as affiliation formulations can express different types of classification depending on the context. The evaluation was not a new Ollama run and did not change the knowledge database.

## Test again

For the real comparison, the same short text has to be completely re-extracted because 1.4.7 also changes the extract prompt:

```powershell
.\scripts\analyze.ps1 file .\wissen-gras.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review `
  --force
```

Without a subsequent review commit `knowledge.db` remains unchanged.

## Compatibility

- Program version: `1.4.7`
- Extract prompt: `nss-ollama-de-v11`
- Review prompt: `nss-ollama-review-de-v15`
- SQLite Schema: unchanged version 1
- Public learning, review, analyzer and MCP protocols: unchanged
