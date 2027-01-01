# NSS 1.4.3 · Polarity, evidence and rollback

[Deutsch](release-1.4.3.md) · [Documentation](README.md)

NSS 1.4.3 corrects a dangerous weakness of the manual learning process: A user should not have to guess knowledge or blindly assume a similar written relation. In addition, an already atomically learned review can now be controlled and completely rolled back.

## What an approval means

The new question is:

```text
Does the displayed evidence support this exact directed triple?
```

One approval does not claim that the claim is generally and definitively true. It stores: This concrete source supports this relationship. NSS weights them over source reliability and later independent confirmation or contradictions. If the source fidelity is not recognizable without expertise, the safe selection `Unklar/Fachwissen nötig – nicht lernen` is available.

Example

```text
Evidence: “Eine Heizung führt einem Objekt Wärmeenergie zu.”
Heizung --FUEHRT_ZU--> Wärmeenergie
Relation meaning: POSITIVE, DIRECTED, Modality=asserted

[1] Yes, supported – accept provisionally
[2] Unclear or needs expertise – do not learn
[3] Edit  [4] Incorrect or reversed – reject
[5] Later  [Q] Quit
```

## Map a relation without a misleading default

The previous list was formed purely from the spelling similarity of the names, but called “passend” and the first hit preselected. In 1.4.3 the ad explicitly reads:

```text
Similar spelling only (meaning not verified):
```

There is no default value anymore. After entering a target relation, NSS shows its description, polarity, basis, modality and direction. Only a second confirmation takes over the assignment. For example, `KOOPERIERT_MIT` cannot be accidentally mapped to `KORRELIERT_MIT` solely because of the name.

## Positive and negative custom relations

`positive` means “die Beziehung wird ausgesagt”, not “gut”. `negative` negates an existing positive base relation:

```text
BEEINFLUSST_NICHT
  polarity = negative
  base     = BEEINFLUSST
  direction = directed
```

The interactive interface explains these values and additionally checks the modality and direction. Negative relations without a positive basis are rejected. A new description requires at least twelve characters and two words. Values such as `B`, `V` or `u` can no longer be stored as a global definition.

## Roll back completed review

The first version is always a read-only preview:

```powershell
.\scripts\analyze.ps1 review rollback <job-id>
```

Example output

```text
Rollback preview: 71 evidence records, 63 new edges, 66 new nodes
8 existing edges recalculated.
No changes saved. Repeat with --commit to apply the rollback.
```

After checking, the identical plan is confirmed:

```powershell
.\scripts\analyze.ps1 review rollback <job-id> --commit
```

NSS automatically creates an SQLite backup under the local Ingestion directory immediately before. The core checks source ID, information item and the original change counters. He then removes only the evidence of this import, deletes exclusively its still isolated new edges and nodes and recalculates older edges from their remaining evidence. The process is a single transaction and stops at any deviation without partial change.

## Other amendments

- `review <job-id>` works again as a short form of `review interactive <job-id>`.
- `review groups --json` identifies name suggestions with `suggestion_basis: "lexical_only"`.
- Relations newly approved in this review are logged for a later secure rollback.
- The SQLite scheme and the existing learning, response and MCP protocols remain compatible. The new additive core report is `nss-learn-rollback-report/1`.

## Test cover

The tests check preview and commit of the dismantling, meter deviations, recalculation of older edges, removal orphan nodes, automatic backup, idempotent repetition, relations adjustment, minimum descriptions and negative relations with positive basis.
