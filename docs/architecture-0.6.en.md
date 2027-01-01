# NeuroFS 0.6 · Separate direct claims from indirect associations

[Deutsch](architecture-0.6.md) · [Documentation](README.md)

NeuroFS 0.6 builds deterministic answers on top of multi-hop recall. It reports direct claims stored in the graph separately from indirect associations found during the query. The answer layer cannot invent new facts.

```text
"Was ist Feuer?"
        |
        v
Strip the question frame to find the name
        |
        v
Resolve the existing node across types
        |
        v
Bounded multi-hop recall
        |
        +---- direct edge ----> supported claim + provenance
        |
        +---- multiple edges -> association path + score
```

## Look up a concept without side effects

The answer layer first understands conservative German question forms:

- `Was ist Feuer?`
- `Erkläre Feuer.`
- `Erkläre mir, was Feuer ist.`
- `Welche Beziehungen hat Feuer?`
- `Womit ist Feuer verbunden?`

She then searches the display name for all node types. `get-or-create` is never used. An unknown concept remains unknown and does not create a node. If the same name exists in several types, the answer will provide `ambiguous` with the candidates. `--node-type` can specify the selection.

## Direct claims

A recall result with depth 1 refers to an actually stored edge. The answer reflects their original direction, for example:

```text
Feuer --GIBT_AB--> Wärme
```

For each displayed direct claim, the available evidence details are taken from `evidence explain`: source, location, content hash, stance, extraction confidence and source reliability. A manually created edge without documents remains visible, but has an empty provenance list.

Since the fourth 1.0 work package, support and opposition are additionally separated into `support_evidence` and `contradicting_evidence`. `evidence_summary` specifies both numbers and the number of independent groups of origin. The text response shows the current Edge Confidence and explicitly displays existing contradictions.

## Indirect associations

Results from depth 2 are not reinterpreted to sentences. The output instead shows the traversed path in its actual edge direction:

```text
Feuer --GIBT_AB→ Wärme ←DIENT_DER_ZUFUHR_VON-- Heizung
```

This makes it visible why `Heizung` was activated from `Feuer` without claiming that a heater was fire. The answer therefore always sets:

```text
identity_inferred = false
recall_persisted_as_fact = false
```

The Association Score remains the 0.2 score of the best found path. Another path or a common neighbor does not create a new edge.

## Metadata and read operations

Semantically, `ask` reads the knowledge graph. Like the underlying recall, however, it updates `access_count` and `last_access` exactly for the edges of the actually returned best paths. For this reason, the MCP tool `neurofs_answer` is technically not marked as read-only.

The complementary resolution of node names and path details opens SQLite in read-only mode. It does not alter any domain data.

## Interfaces

Local CLI:

```powershell
.\scripts\ask.ps1 "Was ist Feuer?" --depth 2 --limit 12 --min-score 0.05
```

MCP:

```json
{
  "name": "neurofs_answer",
  "arguments": {
    "question": "Was ist Feuer?",
    "depth": 2,
    "limit": 12,
    "min_score": 0.05
  }
}
```

The structured answer uses `neurofs-answer/1` and contains `focus`, `direct`, `indirect`, `answer_text`, paths, scores, confidence as well as separate support and contradictions. The AI context package uses `neurofs-context/1`. This allows a client to directly display the deterministic text response or later display the data in its own interface.

## Scope and limitations

- no free language generation by an integrated model.
- no answers to terms that are not present in the graph.
- no automatic choice for type-like name conflicts,
- no semantic synonym resolution,
- no persistence of indirect conclusions.
- no guarantee that existing sources contain a full definition.

0.6 therefore answers precisely what NeuroFS has saved and associated to a concept. It does not claim that this subset already represents the entire knowledge about the concept.

## Distinguish facts from associations

For the graph

```text
Feuer ──ERZEUGT──> Wärme <──ERZEUGT── Heizung
```

Delivers

```powershell
.\scripts\ask.ps1 "Was ist Feuer?" --depth 2 --limit 10
```

for example:

```text
Direct claims:
- Feuer ERZEUGT Wärme. Confidence: 0.90.

Indirect associations:
- Heizung via Feuer → Wärme ← Heizung. Score: 0.58.
  This path establishes neither a direct fact nor identity.
```

In the JSON output, the same difference is found in separate fields:

```json
{
  "direct": [{"relation":"ERZEUGT","target":{"name":"Wärme"}}],
  "indirect": [{"target":{"name":"Heizung"},"depth":2}],
  "identity_inferred": false,
  "recall_persisted_as_fact": false
}
```
