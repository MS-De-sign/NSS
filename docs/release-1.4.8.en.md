# NSS 1.4.8 · Membership and grammatical roles

[Deutsch](release-1.4.8.md) · [Documentation](README.md)

NSS 1.4.8 processes the five open and several too severely rejected candidates of the real 1.4.7 grass race. The extensions are general German sentence rules. They do not contain a special list for grass, grain or botany.

## Unambiguous membership

The relation `IST_ZUGEORDNET_ZU` may be confirmed automatically if the evidence has the literal pattern `X gehört zu Y` and both sides are grammatically correct:

```text
Gräser gehören zur Gruppe der Pflanzen.

Gräser --IST_ZUGEORDNET_ZU--> Gruppe der Pflanzen
```

The exam works with an exact subject. Therefore `Gräser` does not tacitly become `Gras`. The following lists cannot replace the objective of previous membership either.

## Classes and designations

Universal class and family formulations get their more special relation:

```text
Alle Getreide sind Süßgräser.
Getreide --UNTERART_VON--> Süßgräser

Süßgräser sind eine Familie von einkeimblättrigen Pflanzen.
Süßgräser --UNTERART_VON--> einkeimblättrige Pflanzen
```

The designation form `X wird Y genannt` is shown on `WIRD_BEZEICHNET_ALS`. The directional test from 1.4.6 also applies to this form.

## Roles in sentences with a linking verb

`DIENT_ALS` now covers not only `dient als` and `wird als ... verwendet`, but also clear function roles:

```text
Gras ist Lebensgrundlage vieler Tiere.
Gras --DIENT_ALS--> Lebensgrundlage vieler Tiere

Als Grundnahrungsmittel sind Getreidekörner eine Ernährungsgrundlage.
Getreidekörner --DIENT_ALS--> Grundnahrungsmittel
```

For copula sentences NSS requires a directly anchored role. Objects composed from later explanations are not automatically learned.

## Modality at `genutzt`

The flicked form `genutzt` is now recognized as well as `verwendet` and `eingesetzt`. A claim like `Heu kann als Tiereinstreu genutzt werden` is only one possibility. Because the catalog does not yet contain a suitable possible relation for a role, a claimed `DIENT_ALS` is technically rejected.

## Measured regression effect

The full 1.4.7 run generated 38 candidates with this final score:

```text
6 automatically accepted
27 automatically rejected
5 pending
```

A purely deterministic new shielding of the same 38 model candidates with 1.4.8 results:

```text
15 claims eligible for automatic approval
23 candidates blocked by rules
0 candidates pending solely because of relation rules
```

The 15 claims are still only candidates for the local second review. The number does not guarantee that a new Ollama run will produce the same formulations. The measurement has neither called Ollama nor changed `knowledge.db`.

## New test run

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

Without `review commit`, the automatically confirmed claims are not transferred to the knowledge database.

## Compatibility

- Program version: `1.4.8`
- Extract prompt: `nss-ollama-de-v12`
- Review prompt: `nss-ollama-review-de-v16`
- SQLite Schema: unchanged version 1
- Public learning, review, analyzer and MCP protocols: unchanged
