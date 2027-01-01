# NSS 1.4.12 · Canonical relations and direction

[Deutsch](release-1.4.12.md) · [Documentation](README.md)

NSS 1.4.12 further reduces the manual reworking of a large, thematically mixed text. The focus is on stable relation names, clear directions and the distinction between a really wrong candidate and a technically and linguistically ambiguous residual case.

## What changes for users

The normal analysis command remains unchanged:

```powershell
.\scripts\analyze.ps1 file .\wissen-wald.txt `
  --analyzer ollama `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900 `
  --chunk-size 1600 `
  --auto-review `
  --review
```

An existing, not yet manually edited review file can still be checked without new extraction with the improved rules:

```powershell
.\scripts\analyze.ps1 review recheck <job-id> `
  --ollama-model qwen3.5:9b `
  --ollama-timeout 900
```

Sample output of the forest review used in this release:

```text
Re-review <job-id>: 1 pending / 1027 total
  New extractions: 0
  Re-review time: 00:02:19.053 (139.053 seconds)
```

The Job ID is just a local example. A separate run creates a different ID. `recheck` writes a new review file, but does not change the initial list or the knowledge database. Only `review commit` can learn approved claims atomically.

## Consistent relation semantics

The built-in relation catalog and the Python analyzer now know additional reusable predicates:

- Effects: `SCHAEDIGT`, `FOERDERT`, `VERDRAENGT`, `DESTABILISIERT` and the respective `KANN_*` variants,
- Material and process relationships: `BINDET`, `BEWAESSERT`,
- Location and neighborhood: `BEFINDET_SICH_AUSSERHALB_VON`, `GRENZT_AN`,
- Description and creation: `GEKENNZEICHNET_DURCH`, `WIRD_ERSTELLT_MIT`, `WIRD_UNTERGLIEDERT_NACH`, `VEROEFFENTLICHT`,
- Other directed meanings: `HAT_VORRANG_VOR`, `WIRD_VEREHRT_IN`.

Surface shapes such as `BERUHT_AUF`, `ERGIBT_SICH_DURCH`, `HILFT_BEI`, `SCHLIESST_SICH_AN` or `LIEGT_AUSSERHALB_VON` are depicted on existing canonical meanings. The illustration alone is not enough for the approval. Concrete evidence must continue to carry subject, predicate, object, direction and modality.

## Passive sentences get a stable direction

NSS does not even store the same professional claim actively and passively:

```text
Entnahme wird vom Menschen verursacht.
→ Mensch --VERURSACHT--> Entnahme

Kalium wird durch Tierkot zugeführt.
→ Tierkot --GIBT_AB--> Kalium

Monsunwälder werden durch Regengüsse bewässert.
→ Regengüsse --BEWAESSERT--> Monsunwälder
```

This reversal is carried out only for known passive forms. It does not create a general inverse edge and no new claim.

## Fewer redundant relations

Relation names should be reusable across many sources. For this reason, the following forms are technically rejected:

```text
ZERSTOERT_JAEHRLICH_WALD
ERLEBT_WANDEL_BEZUEGLICH
STIEG
VERLOR
MACHT_AUS
```

Also a three-digit meaning is not pressed silently into a lossy binary edge. Example: With “Pflanze entzieht Luft Kohlendioxid”, source, extracted material and actor must remain distinguishable. As long as the claim scheme cannot express that, a flat-rate `ENTZIEHT` is rejected.

## More precise evidence check

A new role check prevents the object of a cause set from becoming the cause itself in the subsequent coordinated predicate. In addition, the number anchoring uses complete numeric boundaries. `1,24 Millionen` is no longer inadvertently the candidate `24 Millionen`.

Ascribed warnings such as “Umweltschützer warnen, dass …” still require a preserved context and are not adopted as an unqualified fact.

## When automatic approval at 0.95 applies

The global threshold remains `0.98`. Only two particularly clear literal patterns can be automatically confirmed at `0.95` after all deterministic tests:

```text
Ein Thermometer dient zur Messung der Temperatur.
Thermometer --DIENT_ZU--> Messung der Temperatur

Sicherheit hat Vorrang vor Geschwindigkeit.
Sicherheit --HAT_VORRANG_VOR--> Geschwindigkeit
```

The review file documents this with:

```json
{"threshold_override":"explicit_literal_binding"}
```

Other relations do not receive this exception.

## Results of the real forest test

The deterministic preliminary review of the same 1027 atomic forest candidates revealed:

```text
55 valid candidate claims
0 relation proposals
972 candidates blocked by rules
```

In the subsequent real local review with `qwen3.5:9b`, 38 claims were automatically confirmed and 988 were automatically rejected. Exactly one candidate remained open:

```text
Umgang des Menschen mit dem Wald
  --WEIST_HIN_AUF-->
politisches und gesellschaftlich hoch aufgeladenes Thema der Gegenwart
```

The source sentence uses the unusual verb “bezeugt”. Although the model accepted the candidate, a sure deterministic approval rule is missing. NSS therefore leaves the claim open for a human decision. No knowledge was stored during the test.

## Core and database

The C++ core adds the same canonical relations definitions to new and existing databases idempotent. The addition will now also be executed immediately after the first creation of an empty database. The SQLite schema remains version `1`. Existing edges are not renamed.

## Compatibility

- Program version: `1.4.12`
- Extract prompt: `nss-ollama-de-v16`
- Review prompt: `nss-ollama-review-de-v20`
- SQLite Schema: `1`
- Learning, review, response and MCP protocols: unchanged compatible
- existing PowerShell and Linux launcher: unchanged

The complete rules are in [`architecture-1.4.en.md`](architecture-1.4.en.md), the temporary review fields in [`api-1.0.en.md`](api-1.0.en.md) and the persistent tables in [`database-schema.en.md`](database-schema.en.md).
