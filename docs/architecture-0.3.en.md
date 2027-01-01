# NeuroFS 0.3 · Weigh supporting and conflicting evidence

[Deutsch](architecture-0.3.md) · [Documentation](README.md)

## Goal

NeuroFS 0.3 accepts structured observations from documents, conversations, sensors, file system objects, databases, APIs and websites. A separate analyzer handles each input format and sends traceable evidence to the storage core.

## Invariants

1. **Identity is not an association** Each node retains its ID. Neither Recall nor Evidence Processing merge nodes.
2. **Closeness is not equality** A path `Feuer -> Wärme -> Heizung` activates `Heizung`, but neither claims `Feuer = Heizung` nor creates a direct point of fact.
3. **A path is not a saved fact** Multi-hop results remain derived recall results and are not automatically persistent.
4. **Relations semantics remains** `ERZEUGT`, `IST_EIN`, `ÄHNELT` and `WIDERSPRICHT` are not interchangeable. 0.3 does not take a new relationship or identity decision from paths.
5. **Learning remains reversible and explainable** Any change in weight can be attributed to individual information items, sources and extraction collateral.

The 0.2 name normalization is only an explicit `get-or-create` mechanism. She's not a learning merge algorithm. Same-name concepts with different meanings must be created separately from an upstream analyzer by different types or later by Sense or Namespace IDs.

## Data layers

| Level | Meaning | 0.3-Representation |
| --- | --- | --- |
| Identity | What concept is meant? | `nodes` |
| Claim | What directional relation is claimed? | `edges` |
| Origin | Where does the information come from? | `information_sources`, `information_items` |
| Evidence | Does an information item support or contradict the claim? | `edge_evidence` |
| Association | How strongly are the concepts linked by observed information? | `edges.weight` |
| Conviction | How strongly is the concrete claim supported? | `edges.confidence` |
| Activation | How relevant is a path to the current Recall? | Runtime score |

## Information flow

```text
Input
  -> analyze by file format
  -> resolve concepts
  -> create structured claim
  -> record evidence, source, information item and extraction confidence
  -> recalculate association weight and confidence
```

The Core does not yet analyze raw texts, images or web pages in 0.3. This keeps him small and deterministic. An analyzer or agent can process any input and then use the same source-independent document API.

## Learning rule

Each document has a bearing (`support` or `contradict`) and extraction security between 0 and 1. In addition, the source has a reliability between 0 and 1.

Evidence is grouped according to a `independence_key`. Copied websites, document revisions or derived sources can get the same key and amplify a claim only with decreasing added value. Independent groups provide independent contributions.

For each Independence Group, support and opposition are aggregated saturatingly:

```text
group_support    = 1 - exp(-sum(reliability * extraction_confidence))
group_contradict = 1 - exp(-sum(reliability * extraction_confidence))
```

The learned association weight grows with both sides, because also a contradiction connects two concepts semantically with each other. The confidence of the concrete relation grows with support and decreases with contradiction. Manually set `weight` and `confidence` values are retained as priors.

Repeats do not increase values indefinitely. One hundred copies of the same source are therefore not treated as one hundred independent primary sources. A minority information will not be deleted, but will be retained as conflicting evidence.

## Scope of 0.3

0.3 provides the learningable, comprehensible storage core. Not yet included are automatic raw text/image extraction, automatic detection of copied sources, language-dependent entity resolution, neural embeddings or an autonomous evaluation of source quality.

## Two sources for one claim

Source A supports `Feuer ERZEUGT Wärme` with Reliability `0.9` and extraction security `0.95`. Source B contradicts the same directed claim with Reliability `0.7` and extraction security `0.8`:

```text
Source A ──support────> Feuer ──ERZEUGT────> Wärme
Source B ──contradict─> Feuer ──ERZEUGT────> Wärme
```

A shortened explanation of the edge then looks like this:

```text
support=1  contradict=1  independence_groups=2
confidence=<neu aggregierter Wert>
```

NeuroFS retains both evidence. The association between `Feuer` and `Wärme` remains strong, while the confidence of concrete assertion by the contradiction decreases. If source B were merely a copy of A, both would have to receive the same `independence_key` and would not be counted as two independent confirmations.
