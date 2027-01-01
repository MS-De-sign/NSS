# Tables, indexes and sample queries

[Deutsch](database-schema.md) · [Documentation](README.md)

NSS 1.4.29 uses schema version `2`. The `edges.qualifiers` field stores structured details such as an atom count per molecule. When NSS opens a database at version `0` or `1`, it migrates it in one transaction. Existing edges receive `{}`. IDs, weights, access metadata and evidence are preserved. A failed migration step or foreign key check rolls back the transaction. `PRAGMA user_version` and `schema_migrations` record the version. **Back up the database using the old core before opening it with the new one.** Older versions cannot open schema 2. You will need the backup to revert.

[Presentation, learning contract and examples](qualified-claims.en.md) explain molecules, numbers, property owners and conditions. The learning contract `neurofs-learn/1` remains valid for unqualified claims. Qualified plans require `nss-learn/2`.

NeuroFS 0.9 does not change the persistent scheme. The new activation calculates budget, relations, modality and timeliness factors during the retrieval and does not store any new facts. NeuroFS 0.8.1 complements the detection of old Windows 1252 bytes, the updating of existing resolution keys and a guaranteed valid UTF-8-JSON output. NeuroFS 0.8 supplemented aliasable concept resolution and controlled data hygiene. NeuroFS 0.7 added the relation catalog `relation_definitions`. Existing edges are not rewritten. Ingestion order status is separated below `%LOCALAPPDATA%\NSS\ingestion` (Windows) and `${XDG_DATA_HOME:-~/.local/share}/nss/ingestion` (Linux). If only the old NeuroFS path exists, it is used for compatibility reasons. The job files do not contain complete raw texts. NSS 1.4 uses versioned `*.review.json` files with candidates, short evidence citations and human decisions. Only the final review commit passes approved claims atomically to the knowledge scheme. NSS 1.4.3 can remove exactly such information item from its original modification report atomically again. A SQLite backup is created before the roll back commit. The analyzed claims continue to use only the source, information item and evidence tables described below. The response and activation layers read these tables and only modify the documented recall/activation access meta data.

NSS uses SQLite and activates the foreign key check with `PRAGMA foreign_keys = ON` per connection. File-based databases also use WAL, `synchronous=NORMAL` and a five-second busy timeout. The schema is created when opening a database idempotent. The executable SQL version is in [`schema.sql`](schema.sql).

## `schema_migrations`

| Column | SQLite type | Rules | Meaning |
| --- | --- | --- | --- |
| `version` | `INTEGER` | A primary key greater than zero | Permanent Schema Version |
| `application_version` | `TEXT` | Not empty | NSS/ previous NeuroFS version, which introduced migration |
| `applied_at` | `TEXT` | UTC timestamp | Date of successful migration |

Version `1` is the stable base for the further 1.0 work packages. `PRAGMA user_version` is used for quick compatibility testing. The table keeps the comprehensible history. Both values are set immediately before the commit of migration.

The current output is:

```powershell
.\scripts\nss.ps1 database version
```

```text
schema_version=2 supported_schema_version=2
```

## `nodes`

| Column | SQLite type | Rules | Meaning |
| --- | --- | --- | --- |
| `id` | `INTEGER` | Primary key, automatically assigned | Unique node ID |
| `type` | `TEXT` | Not empty, `NOT NULL` | Technical type, for example `person` |
| `name` | `TEXT` | Not empty, `NOT NULL` | Display Name |
| `normalized_name` | `TEXT` | Not empty, with `type` unique | Trimmed and downsized identity key |
| `resolution_key` | `TEXT` | Not empty for regular nodes indicated with `type` | Unicode-enabled search key with unified spaces |

The first stored display name remains unchanged. `Feuer`, ` feuer ` and `FEUER` have the same normalized key within the same type and are dissolved by `get-or-create` on the same node. The historic `normalized_name` remains for compatibility reasons. `resolution_key` complements German Unicode case-sensitive and unified spaces without equated similar sounding concepts. When an 0.1 database is opened, `normalized_name` is added and filled. If the old database already contains colliding nodes, the migration is stopped with a clear error message, instead of quietly merging nodes and edges.

The ambiguity remains intentionally limited to `(type, normalized_name)`, because identically written concepts of different professional types can actually be different identities. NSS 1.4.27 therefore does not supplement a global unique index. Instead, for a generic `concept` claim, the learning path uses exactly one existing exact special node again. Several cross-type hits lead to an atomic abortion. Existing groups show `node duplicate list`. This command does not write anything.

## `node_aliases`

| Column | Meaning |
| --- | --- |
| `id` | Unique alias ID |
| `node_id` | Canonical target node. When deleting the node, its aliases are deleted |
| `alias` | Received display name of the variant |
| `normalized_alias` | Unicode-enabled search key |
| `kind` | Freely spellable origin, approximately `synonym`, `inflection`, `encoding` or `abbreviation` |
| `created_at` | Creation date |

An alias is an explicit resolution decision, no new identity and no knowledge. The same alias may deliberately point to several nodes so that real ambiguity remains visible. `get-or-create` uses an alias only if exactly one candidate of the same type exists. Otherwise it requires an explicit selection. Singular/plural and synonyms are not heuristically asserted as identity, but registered as verifiable aliases.

Encoding repairs store the old spelling as alias. If the corrected node already exists, 0.8 initially creates only one merge plan. An explicit commit merges edges and documents. Type differences, emerging self-edges and incompatible evidence of the same information object block the process.

## `edges`

| Column | SQLite type | Rules | Meaning |
| --- | --- | --- | --- |
| `id` | `INTEGER` | Primary key, automatically assigned | Unique Edge ID |
| `source_node_id` | `INTEGER` | FK to `nodes.id`, `ON DELETE CASCADE` | Output nodes |
| `target_node_id` | `INTEGER` | FK to `nodes.id`, `ON DELETE CASCADE` | Target nodes |
| `relation` | `TEXT` | Not empty | Relationship name |
| `weight` | `REAL` | Final number, standard `1.0` | Sorting/relevance weight |
| `confidence` | `REAL` | Range 0 to 1, standard `1.0` | Trust in the relation |
| `created_at` | `TEXT` | UTC, automatic | Creation time in ISO-8601 format |
| `last_access` | `TEXT` | UTC, updated automatically/at Recall or Activation | Last access in ISO-8601 format |
| `access_count` | `INTEGER` | Not negative, standard `0` | Number of recall/activation accesses issued |
| `base_weight` | `REAL` | Standard `1.0` | Manually set prior for the association weight |
| `base_confidence` | `REAL` | Range 0 to 1 | Manually set prior for conviction |
| `qualifiers` | `TEXT` | JSON object, standard `{}` | Number, strength, condition, frequency, quantity scope, proportion and effect of this claim |

The unique edge identifier is `(source_node_id, target_node_id, relation, qualifiers)`. The core validates the permitted fields and sorts JSON keys before saving. Various claim qualifiers have separate edges and evidence records. The numbers are per subject. They are neither stored as nodes nor as relation names.

In addition to `count`, `degree` and `condition`, `frequency` with `often/particularly_often/rarely/sometimes`, `subject_quantifier` and `object_quantifier` with `many/some/few` are allowed. The two quantities refer to output or destination nodes. Example: `Verwitterung --VERURSACHT--> Sandkörner` with `{"object_quantifier":"many"}` refers to many grains of sand, not all. This information does not alter `confidence` or automatically any other claims. Examples and limitations are under [Claim qualifiers](qualified-claims.en.md). The physical scheme remains version 2.

In addition, the current 1.4.29 core allows `degree=barely` (kaum), `proportion=predominantly` for `BESTEHT_AUS`/`ENTHAELT` and `effect_scope=direct` for `VERAENDERT`. Percentage is neither frequency nor an exact percentage. `barely` claims no zero effect. `direct` receives the direct reference without deriving an indirect total effect. The directed relation `VERAENDERT` belongs to the family `change` and is not transitive. Qualified and unqualified claims remain separate edges.

`weight` and `confidence` are currently effective values. As soon as evidence is available, they are recalculated deterministically from the unchanged `base_*` values and all evidence records. This maintains the manual initial statement and changes in source reliability can be calculated retroactively.

## `relation_definitions`

The relation catalog describes the semantics of known relation names without automatically deriving new edges from them.

NSS 1.4.29 adds five entries to the regular opening of a database without overwriting existing user-defined definitions (`INSERT OR IGNORE`):

| Relation | Basis | Modality | Direction | Example |
| --- | --- | --- | --- | --- |
| `KANN_DIENEN_ALS` | `DIENT_ALS` | `possible` | direction | Activated carbon can be used as a filter. |
| `BESITZT` | `BESITZT` | `asserted` | direction | Steel has a high strength. |
| `ENTSPRICHT` | `ENTSPRICHT` | `asserted` | symmetric | One hour equals 60 minutes. |
| `REGULIERT` | `REGULIERT` | `asserted` | direction | A thermostat regulates room temperature. |
| `BEWEGT` | `BEWEGT` | `asserted` | direction | The engine moves the car. |

All five entries are positive and not transitive. `ENTSPRICHT` does not merge nodes and does not mean a conceptual identity. The automatic learning rule here accepts only explicitly mentioned quantity correspondence. It does not calculate conversion itself. `KANN_DIENEN_ALS` remains separate from actual use. This catalogue supplement does not require any new tables. The additionally introduced claim qualifiers use schema version `2`. `BEWEGT` means physical movement from moving to moving object. This does not mean a destination, self-movement or emotional effect. `bewegen` is normalized as a grammatical variant to `BEWEGT`. Indeterminate “Material” does not receive a substitute term derived from the theme or memory in the automatic learning path. A clear source evidence is necessary for this. Even with named objects, `BEWEGT` remains open to human testing: The local AI did not reliably distinguish physical and emotional “bewegen” in the control test. Catalog entry and automatic learning sharing are separated. If stored relationship metadata contradicts the automatic rule, the candidate remains open for manual decision.

| Column | Meaning |
| --- | --- |
| `name` | Canonic relation name, for example `KANN_VERURSACHEN` |
| `family` | Larger family such as `causal`, `dependency` or `structural` |
| `base_relation` | Common core of meaning, for example `VERURSACHT` |
| `modality` | `asserted`, `possible`, `probable`, `necessary`, `recommended`, `prohibited` or `permitted` |
| `polarity` | `positive`: Relationship is declared. `negative`: the positive basic relationship is denied |
| `directionality` | Directed or symmetrical semantics |
| `inverse_relation` | Technical counter-direction, if known |
| `transitive` | Marks technical transitive relations such as `UNTERART_VON` |
| `description` | Short human legible explanation |

Thus `VERURSACHT` and `KANN_VERURSACHEN` remain separate claims, but belong to the same basic relation. Pure grammatical variants are normalized: `KÖNNEN_VERURSACHEN`, `koennen verursachen` and `KANN_VERURSACHEN` give all `KANN_VERURSACHEN`. Metadata such as `inverse_relation` or `transitive` are used in 0.7 only for interpretation and display. They don't create unencumbered facts.

With a new negative custom relation, `base_relation` must name an existing positive relation. Example

```text
BEEINFLUSST_NICHT
  polarity      = negative
  base_relation = BEEINFLUSST
  direction     = directed
```

`positive` does not mean a positive assessment. It only means that the named relationship applies. `directionality=directed` stores only subject → object. `symmetric` applies professionally in both directions. New descriptions must contain at least twelve characters and two words so that a single letter cannot be saved as a global relationship definition.

On opening the database, NSS 1.4.4 adds any missing general technical predicates such as `ENTWICKELT`, `WIRD_ENTWICKELT_VON`, `VERWENDET`, `FUEHRT_AUS`, `VERARBEITET`, `SPEICHERT`, `STEUERT`, `WIRD_GESTEUERT_VON`, `WIRD_GESTEUERT_DURCH`, `KOMBINIERT`, `STELLT_DAR` and `WIRD_BEZEICHNET_ALS`. The schema version does not change and no existing edge is renamed. Only newly created edges use the canonical form. For example `ENTWICKELTE` is stored as `ENTWICKELT`.

NSS 1.4.12 expands the same catalogue idempotent with reusable relationships of effect, location and description, including `SCHAEDIGT`, `KANN_SCHAEDIGEN`, `FOERDERT`, `KANN_FOERDERN`, `ERSCHWERT`, `KANN_ERSCHWEREN`, `VERDRAENGT`, `KANN_VERDRAENGEN`, `DESTABILISIERT`, `KANN_DESTABILISIEREN`, `BINDET`, `BEWAESSERT`, `GRENZT_AN`, `BEFINDET_SICH_AUSSERHALB_VON`, `GEKENNZEICHNET_DURCH`, `WIRD_ERSTELLT_MIT`, `WIRD_UNTERGLIEDERT_NACH`, `HAT_VORRANG_VOR` and `WIRD_VEREHRT_IN`. The addition also happens with a newly created database and does not change schema version 1 or existing edges.

NSS 1.4.13 does not supplement any table. The surface shapes `VERBREITET_IN` and `IST_VERBREITET_IN` are canonized to the existing relation `TRITT_AUF_IN` when creating new edges. Thus, “kommt in”, “tritt in auf” and “ist in verbreitet” describe the same directed meaning instead of creating three relation names. Existing edges will not be renamed afterwards.

NSS 1.4.14 does not change tables or relation catalog. The more stringent detection of incomplete subjects and genitive objects, better evidence positioning and the unique consistency check of local AI work exclusively in a fleeting analysis and review step. The SQLite Schema version remains `1` and existing databases are not migrated.

NSS 1.4.15 exclusively complements the two surface shapes `STEHT_FUER` and `STEHEN_FUER`. New edges are saved as existing `STELLT_DAR`. Neither a new relation nor a new table arises. Schema version `1` and existing edges remain unchanged.

NSS 1.4.17 adds `STRAHLT_AUS`, `ABSORBIERT`, `STREUT` and `WIRD_GESTREUT_DURCH` to the idempotent catalogue. The two scatter relationships are linked as directed opposites and are explicitly independent of the control relations `STEUERT` and `WIRD_GESTEUERT_DURCH`. Also, this addition does not change schema version `1` or existing edges.

NSS 1.4.18 does not change any table or relationship. The passive absorption direction, the review of relative designations and the control of node grammar work exclusively before a learning commit. Schema version `1` and existing databases remain unchanged.

NSS 1.4.19 also does not change the scheme. `BEINHALTET` and `LOEST_AUS` are only new surface shapes for `ENTHAELT` and `VERURSACHT`. Existing and new databases continue to use Schema Version `1`.

NSS 1.4.20 does not change tables or relations. The more precise binding of nominal phrases and anaphoric terms as well as the targeted role recheck take place completely before the learning commit. Schema version `1` is retained.

NSS 1.4.21 also does not change the scheme. Common plural prefixes of a list are removed from single node names before the learning commit. For example, `Instrumente EVE` is treated as existing list point `EVE`.

NSS 1.4.22 does not change tables or relation catalog. The review of coherent source phrases, node grammar and the safe enumeration group takes place before the learning commit. Schema version `1` is retained.

NSS 1.4.25 also does not change the scheme. Qualified concepts such as `Ionisationsgrad von Wasserstoff` and reusable mechanisms such as `Rayleigh-Streuung` are stored as normal canonical nodes. The normalization origin remains part of the review report and does not require a new database column.

NSS 1.4.26 also retains schema version 1. When opening an existing database, the built-in relation catalog adds missing definitions for `BETRAEGT`, `ERHOEHT_SICH_UM`, `BILDET_ZENTRUM_VON`, `LIEGT_OBERHALB_VON`, `ERREICHT`, `ERSTRECKT_SICH_IN`, `DRINGT_EIN_IN`, `ZERLEGT`, `VOLLENDET` and `DOMINIERT`. No knowledge edges are created and no existing claims are rewritten.

NSS 1.4.27 also retains schema version 1. Cross-type resolution, duplicate testing and additional merge protection work with existing columns `type`, `normalized_name` and `resolution_key`. No new tables or automatic data migrations are needed. Existing duplicates remain unchanged until a user explicitly confirms a specific merge.

NSS 1.4.24 also did not change the scheme. The new role check prevents wrongly directed edges, and `über ... bestimmt` is shown before writing to the already existing relation `WIRD_GEMESSEN_MIT`. `UNTERSUCHT` and `WIRD_BEZEICHNET_ALS` remain normal directed relations values.

NSS 1.4.23 also did not change the scheme. `ANALYSIERT` and passive forms of investigation are mapped to the already existing relation `UNTERSUCHT`. Clamping, declination and approval tests run before the learning commit. Schema version `1` is retained.

## `information_sources`

This table describes the general origin of information. The core does not specify any source types. `kind` can be, for example, `document`, `conversation`, `sensor`, `database`, `api`, `file` or `website`.

| Column | Meaning |
| --- | --- |
| `kind`, `locator` | Unique technical identity of the source |
| `display_name` | Optional display name |
| `independence_key` | Group of potentially interdependent or copied sources |
| `reliability` | Weight of source between 0 and 1 |

`reliability` evaluates the origin as a whole, not the security of a single extracted claim. Practical benchmarks are `1.00` for directly tested primary sources or official measurement data, `0.90–0.95` for very reliable specialist sources, `0.80–0.89` for serious secondary sources or edited encyclopedias, `0.60–0.79` for only limited tested sources and lower values for unclear or unreliable origin. For example, an encyclopedia page can be classified with `0.85`.

## `information_items`

An information item is a concrete, versioned input of a source. The combination of source, external reference and content shash is unique. The same content is processed idempotent. A modified revision receives a new ID.

## `edge_evidence`

| Column | Meaning |
| --- | --- |
| `edge_id` | Proposed allegation to which the evidence refer |
| `information_item_id` | Specific information item as origin |
| `stance` | `1` supported, `-1` contradicts |
| `extraction_confidence` | Safety of the upstream analysis between 0 and 1 |

Pro information item and Edge is only permitted one document. A new identical import is idempotent. A contradictory reimport of the same object is rejected.

The 1.0-learning contract does not change this scheme, but summarizes its tables transactionally: `information_sources`, `information_items`, `nodes`, `edges` and `edge_evidence` of a batch are confirmed or rolled back together. The change report is calculated from the counter values and edge values before and after the transaction and not stored as a partition date itself.

In the review rollback NSS first removes the concrete `information_item` and thus only its `edge_evidence` via the foreign key. Edges, which existed before import, are then recalculated from their remaining evidence. Edits produced exclusively by import with Learning Priors `base_weight=0` and `base_confidence=0.5` may be deleted. Only thereby newly orphaned nodes are removed. Sources and approved relations definitions disappear only if they are unused afterwards. All steps are in a single core transaction. A different expected number cancels everything.

A self-reference is excluded. The combination of output nodes, destination nodes, relation and `qualifiers` is unique. Different relationship types and claims qualifiers between the same ordered node pair are allowed. The relation is saved directed. `recall` traverses it in both directions as in 0.1 and marks the respective traversing direction in the output.

Indices to `(source_node_id, weight DESC)` and `(target_node_id, weight DESC)` speed up the neighborhood search. `recall <node-id> --depth N` visits simple paths up to and including depth `N`. A node must not be repeated within a path. Only the path with the highest Association Score is returned per destination node:

```text
score = Produkt(weight * confidence) * 0.85^(Tiefe - 1)
```

The output is sorted descending by score, at equivalency by lower depth and then by node ID.

A Recall updates `last_access` and `access_count` exactly once for each unique edge that belongs to at least one ultimately selected best path. Edges that have only been examined during the search or are only located in inferior alternative paths will not be updated. Traversing, metadata update and result build-up run within the same transaction.

## Temporary activation in 0.9

`activate` uses the same `nodes`, `edges`, `relation_definitions` and evidence tables, but does not create any additional table. Per checked path step is calculated temporarily:

```text
edge_factor = max(0, weight) * confidence * modality_factor * recency_factor
activation_score = product(edge_factor) * 0.85^(depth - 1)
```

`confidence` already includes support, objection, source reliability and extraction security. For example, the modality factor distinguishes a claimed relation (`1.0`) from a possible relation (`0.65`). The actuality factor remains `1.0` by default. Only with an explicitly set half-life the most recent proof or the time of creation of the edge is taken into account.

A priority queue always continues the currently strongest path first. `activation_budget` limits the number of semantically permissible, cycle-free edge tests. `relation_family` and traversing direction are filtered before budget consumption. Only the best path found within the budget remains for each destination node.

Just as with `recall`, only unique edges of the finally output paths are updated once. Edits examined, rejected and no longer audited due to the budget remain unchanged. All score factors, budget numbers and paths are part of the output, not the persistent scheme. More details are available in [`architecture-0.9.en.md`](architecture-0.9.en.md).

## Runtime traces in 0.9.2

The visualization of `recall`, `activate`, `answer` and `context` expressly does not extend the SQLite scheme. Current and last activation are limited in the adjacent directory `activity` and contain only runtime data such as Run-ID, edges-ID, order, score, depth and best path decision. They are not evidence, do not create association and may not be evaluated as a fact. The format and storage limits describe [`architecture-0.9.2.en.md`](architecture-0.9.2.en.md).

## Evidence aggregation

Evidence contributions are initially grouped using `independence_key`. Within a group, the contribution grows saturating. This makes many copies of the same source seem weaker than the same number of independent sources.

```text
effective = source.reliability * evidence.extraction_confidence
group_strength = 1 - exp(-sum(effective))
learned_association = 1 - exp(-(support_strength + contradiction_strength))
weight = base_weight + learned_association
confidence = sigmoid(logit(base_confidence) + support_strength - contradiction_strength)
```

Support increases the confidence, contradiction lowers it. Both increase the pure strength of association, since an explicit negation also combines two concepts in terms of content. The complete rules and identity variants are available in [`architecture-0.3.en.md`](architecture-0.3.en.md).

## Database statistics

Version 0.4 adds a reverse index to `edge_evidence(information_item_id, edge_id)`. It accelerates the identification of all edges affected by a source, especially if their reliability is changed.

`database stats` reads the table numbers as well as `page_size`, `page_count` and `freelist_count`. `allocated_bytes` refers to reserved SQLite pages. `reclaimable_bytes` refers to the currently free share in it. `file_bytes` and `wal_bytes` show the actual files at the time of query.

`database optimize` executes `PRAGMA optimize`. The optional version with `--vacuum` checkpointets the WAL, executes `VACUUM` and thus reduces the main file. No nodes, edges, sources or evidence are deleted. The complete growth concept is in [`architecture-0.4.en.md`](architecture-0.4.en.md).

## Practical example: read a small graph in the tables

For

```text
Feuer ──ERZEUGT──> Wärme <──ERZEUGT── Heizung
```

the most important lines could look simplified:

| Table | Example Line |
| --- | --- |
| `nodes` | `1, concept, Feuer, feuer` |
| `nodes` | `2, concept, Wärme, wärme` |
| `nodes` | `3, concept, Heizung, heizung` |
| `edges` | `1, source=1, target=2, ERZEUGT, weight=1.0, confidence=0.9` |
| `edges` | `2, source=3, target=2, ERZEUGT, weight=0.8, confidence=0.95` |

A direct checkup in SQLite reads:

```sql
SELECT e.id,
       source.name AS source,
       e.relation,
       target.name AS target,
       e.weight,
       e.confidence
FROM edges AS e
JOIN nodes AS source ON source.id = e.source_node_id
JOIN nodes AS target ON target.id = e.target_node_id
ORDER BY e.id;
```

Example result

```text
1|Feuer|ERZEUGT|Wärme|1.0|0.9
2|Heizung|ERZEUGT|Wärme|0.8|0.95
```

This table view also shows why no identity is created: There are three node IDs and two directed edges, but no Edge `Heizung IST Feuer`. Multi-hop results are calculated at runtime and do not appear as an additional line.

Other useful, pure reading tests:

```sql
PRAGMA user_version;
PRAGMA foreign_key_check;
SELECT COUNT(*) FROM nodes;
SELECT COUNT(*) FROM edges;
SELECT COUNT(*) FROM edge_evidence;
```

For normal administration, Core commands `database version`, `database check` and `database stats` are preferable because they encapsulate the supported schema and output formats.
