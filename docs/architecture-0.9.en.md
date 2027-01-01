# NeuroFS 0.9 · Rank paths within a search budget

[Deutsch](architecture-0.9.md) · [Documentation](README.md)

Version 0.9 preserves `recall` and adds `activate` for searches with explicit limits. This lets users explore a large graph and pass a small, traceable set of relevant connections to an AI application.

`activate` stores no found paths as new claims. It only changes the access meta data of the actual best paths already known from `recall`.

## A simple example

```powershell
.\scripts\neurofs.ps1 activate 1 --depth 2 --budget 100 --limit 10
```

Example output

```text
activation root=1 evaluated=18/100 budget_exhausted=no
2  concept  Wärme  ->ERZEUGT  family=causal  modality=asserted  score=1.520  depth=1
8  concept  Licht   ->ERZEUGT  family=causal  modality=asserted  score=1.180  depth=1
```

The first line means: 18 connections were tested, a maximum of 100 were allowed. The budget has not been exhausted. IDs and scores depend on the content of the respective database.

## Activation budget

A wide neighborhood can exponentially create many paths. 0.9 therefore manages a queue sorted according to the current path score. Strong paths are continued first. Each semantically permissible, cycle-free edge test consumes a unit of `--budget`.

Once the budget is exhausted, the core delivers the best results and sets `budget_exhausted=true`. This is not a mistake, but a visible indication that a larger budget could find more candidates.

## Control by meaning and direction

`--family causal` takes into account only relations from the causal family, about `VERURSACHT`, `KANN_VERURSACHEN` or `ERZEUGT`. Other possible families include `structural`, `spatial`, `temporal`, `function` and `safety`.

`--direction out` follows directed edges from current nodes to target. `--direction in` looks in the opposite direction for output nodes. `both` traverses both directions. Symmetrical relations such as `VERBUNDEN_MIT` remain accessible regardless of their technical memory direction.

Example: Search for causes that lead to Node 2:

```powershell
.\scripts\neurofs.ps1 activate 2 --family causal --direction in --depth 1
```

## How NSS calculates the score

Each step has an open output factor:

```text
edge_factor = max(0, weight)
            * confidence
            * modality_factor
            * recency_factor

activation_score = product(edge_factor) * 0.85^(depth - 1)
```

`confidence` already contains the aggregate effect of support, contradiction, source reliability and extraction security. This gives a well documented edge more activation than a strongly contradicted edge.

Procedures are weighted in 0.9 as follows:

| Modality | Factor | Meaning |
| --- | ---: | --- |
| `asserted`, `necessary`, `prohibited` | 1.00 | alleged, required or expressly prohibited |
| `probable` | 0.90 | likely |
| `recommended` | 0.85 | recommended |
| `permitted` | 0.80 | allowed |
| `possible` | 0.65 | possible, but not asserted as safe |

Therefore, `Heizung KANN_VERURSACHEN Brand` remains weaker than an otherwise equally rated edge `Heizung VERURSACHT Brand`.

## Recency

Without option `recency_factor` is always `1.0`. Old foundations are therefore not arbitrarily devalued. For time-critical queries a half-life can be set:

```powershell
.\scripts\neurofs.ps1 activate 1 --recency-half-life-days 30
```

Then it's `recency_factor = 2^(-Alter_in_Tagen / 30)`. The most recent proof of the edge is used as age. Without evidence, its date of creation is used. The option only influences this retrieval and does not write new weights into the database.

## Context for an AI application

The answer layer recognizes few clear question patterns conservatively. For example, “Was verursacht Wärme?” is focused on `family=causal` and `direction=in`. Unclear questions use all families and both directions. Explicit options take precedence over heuristics.

The MCP tool `neurofs_context` issues a compact package:

- Direct, stored claim,
- separately marked indirect association paths.
- Source references and reliability,
- the question profile used,
- Budget consumption and termination notice.
- the invariants `identity_inferred=false` and `indirect_paths_are_facts=false`.

Thus, a language model NeuroFS can use as an external memory without confusing a found path with an established fact or two connected concepts with the same identity.

## Compatibility and limits

- `recall` retains its 0.2 score formula and its previous output format.
- `activate` is the new 0.9 interface. Its JSON additionally contains all path factors and budget diagnostics.
- Only the best found path is displayed per destination node.
- A node must not be repeated within the same path.
- Only edges of the finally output paths increase `access_count` and `last_access`, at most once per call.
- Relations filters and question heuristics do not create new semantic truth.
- Optional topicality decaying does not replace a professional validity period of claims. An explicit time model remains a later extension.

## Practical example: search for causal causes only

Suppose Node 7 is `Brand`. The following query considers only in-depth causal relationships and a maximum of 64 permissible edge checks:

```powershell
.\scripts\neurofs.ps1 activate 7 --family causal --direction in `
  --depth 3 --budget 64 --limit 5
```

Sample output, shortened:

```text
activation root=7 evaluated=12/64 budget_exhausted=no
3  concept  Kurzschluss  ->KANN_VERURSACHEN  modality=possible  score=0.52
5  concept  Funken       ->VERURSACHT       modality=asserted  score=0.48
```

A lower score of `KANN_VERURSACHEN` can be created by the modality factor `0.65`. The output explains a search priority. It does not prove that the short circuit actually caused the fire in a specific case.
