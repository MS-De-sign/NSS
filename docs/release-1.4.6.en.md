# NSS 1.4.6 · Direction of naming relations

[Deutsch](release-1.4.6.md) · [Documentation](README.md)

NSS 1.4.6 responds to the evaluation of a complete 1.4.5 review. Of 54 automatically assumed claims, a relationship was clearly reversed. Knowledge database was not altered during this investigation.

## Observed error

The original text read:

```text
Neben Personalcomputern entwickelten sich besonders leistungsfähige Rechner für
wissenschaftliche Aufgaben. Diese Systeme werden als Supercomputer bezeichnet.
```

The local audit accepted this tripel:

```text
Supercomputer --WIRD_BEZEICHNET_ALS--> Systeme für wissenschaftliche Aufgaben
```

That's the wrong direction. Behind `als` is the name, i.e. the object of the relation. The described system belongs to the subject side.

## Deterministic direction test

For `WIRD_BEZEICHNET_ALS`, NSS now identifies the name between `als` and the corresponding verb `bezeichnen` or `beschreiben`. If there is the proposed subject, but not the proposed object, the swapped claim is rejected. If no matching object designation is visible, the candidate must also not be automatically learned.

The barrier is applied twice:

1. directly during the technical review of extracted candidates,
2. once again after approval by the local secondary auditor.

A model verdict alone cannot avoid the directional rule.

## Supported Forms

In addition to the observed error, the tests continue to cover correct variants:

```text
Teilchips werden als Chiplets bezeichnet.
Teilchips --WIRD_BEZEICHNET_ALS--> Chiplets

Als Feuer bezeichnet man Oxidationsprozesse mit Flammen.
Oxidationsprozesse --WIRD_BEZEICHNET_ALS--> Feuer
```

## Result of the initial run

The 1.4.5 review of the unchanged computer text took 8 minutes and 46 seconds and generated:

- 705 total candidates.
- 54 automatically accepted claims,
- 514 automatically rejected candidates,
- 137 open decisions, of which 12 claims and 125 proposed relations.

The new 1.4.6 rule blocks the swapped candidate found in it. These figures are not a new Ollama evaluation with 1.4.6. They document the starting point and the specifically closed error.

## Compatibility

- SQLite Schema remains version 1.
- `neurofs-analyzer/1`, `neurofs-learn/1`, `nss-review/1` and MCP remain compatible.
- Extract prompt: `nss-ollama-de-v10`.
- Review prompt: `nss-ollama-review-de-v14`.
