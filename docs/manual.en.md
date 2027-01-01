# NSS(1) · Command reference for 1.4.29

[Deutsch](manual.md) · [Walkthrough](getting-started.en.md) · [Detailed commands and output](cli-1.0.en.md) · [Index](README.md)

[Usage](#start) · [Nodes](#node) · [Relations](#relation) · [Evidence](#source) · [Learning](#learn) · [Retrieval](#query) · [Database](#db) · [Analysis](#input) · [Review](#review) · [3D](#ui) · [MCP](#mcp) · [Utilities](#tools) · [Paths and errors](#env)

<a id="start"></a>

## Name and synopsis

NSS connects typed concepts in a local SQLite database. The core retrieves relationships, the analyzer proposes claims and `ask` turns graph results into answers.

~~~text
nss [--language german|english] [--db PATH] [--json] COMMAND
nss -h | --help
analyze (text TEXT | file PATH | review [ACTION]) [OPTIONS] [--language german|english]
ask QUESTION [OPTIONS] [--language german|english]
~~~

`nss`, `analyze` and `ask` are shorthand for these launchers. Substitute the first word of each example with the launcher for your platform.

| | PowerShell | Linux |
|---|---|---|
| `nss` | `.\scripts\nss.ps1` | `sh scripts/nss.sh` |
| `analyze` | `.\scripts\analyze.ps1` | `sh scripts/analyze.sh` |
| `ask` | `.\scripts\ask.ps1` | `sh scripts/ask.sh` |

~~~powershell
.\scripts\nss.ps1 --json database version
~~~

~~~sh
sh scripts/nss.sh --json database version
~~~

- Launchers choose the database via `NSS_DB`. The native executable accepts `--db PATH` before a command and otherwise opens `nss.db` in the working directory. Even a status query can initialize a file or migrate an older schema. `--help` prints version and syntax without opening a database.
- Put `--json` before a core command for structured output. For `ask` and `analyze` put it after the command. `analyze review --help` also lists the decision options.
- Replace uppercase metavariables with your values. Brackets mean optional. Numeric IDs are local positive integers. `JOB` is the string before `.review.json` and `ENTRY` the candidate ID from `review show`. Examples are independent and assume suitable IDs.
- **Writes** · Only commands identified as previews wait for `--commit` to apply the preview. Creation, observation, mapping and maintenance can write immediately. Use an isolated database for practice.

<a id="language"></a>

### Choose the output language

Use `--language english` or `--language german` once per invocation. You can put it before the command or at the end. The choice lasts for that process. The next invocation can use the other language, even for the same review. Without the option NSS keeps the original defaults, including English core output and German answers, review menus and simulator.

~~~powershell
.\scripts\nss.ps1 database stats --language german
.\scripts\analyze.ps1 text "Feuer erzeugt Wärme." --language english
.\scripts\ask.ps1 "What is Feuer?" --language english
.\scripts\start-visualizer.ps1 --language english
~~~

~~~sh
sh scripts/nss.sh database stats --language german
sh scripts/analyze.sh text "Feuer erzeugt Wärme." --language english
sh scripts/ask.sh "What is Feuer?" --language english
sh scripts/start-visualizer.sh --language english
~~~

| Same operation | `--language english` | `--language german` |
|---|---|---|
| Preview the sentence above | `NSS · Preview: 1 claim` | `NSS · Vorschau: 1 Aussage` |
| Read an approved connection | `Feuer produces Wärme.` | `Feuer erzeugt Wärme.` |
| Open a pending review | `Choice` | `Auswahl` |
| Replay a query | **Last query** | **Letzte Anfrage** |

The preview leaves the database unchanged. For the answer example, first load the [sample network](getting-started.en.md#b). Both languages use the same nodes, scores and evidence. English question forms include `What is Feuer?`, `What does Feuer produce?` and `What causes Wärme?`. Search for the stored term or a registered alias. NSS does not automatically equate `Fire` with `Feuer`.

The option also works with `--help`, `review`, `start-mcp`, `build`, `package` and the Python measurement tools. In the simulator, open the printed URL including `?language=english`. Each tab can use its own language.

- Names, source excerpts, user-defined descriptions, relation keys and command values such as `--action accept` stay as supplied. Technical output from the operating system, external tools or a model can retain its original language.
- JSON field names, protocol identifiers and decision codes stay stable. Human-readable text such as `answer_text` can change. Use structured fields for automation.
- The setting controls display. The simple analyzer still uses German patterns. Ollama receives the same source and instructions, with the same review rules and thresholds.

<a id="node"></a>

## Concepts and aliases

### `node create TYPE NAME`

Creates a node. A duplicate key is an error.

**Example** · `nss node create concept Feuer` → `node 1 [concept] Feuer`

### `node get-or-create TYPE NAME`

Reuses a typed key after trimming outer whitespace and folding case. The first display spelling survives.

**Example** · `nss node get-or-create concept "  FEUER  "` → `node 1 [concept] Feuer`

### `node find TYPE NAME`

Looks up a canonical name within a type without creating it.

**Example** · `nss node find concept feuer` → Matches node 1.

### `node resolve NAME [--type TYPE]`

Resolves canonical names and aliases across types. Disambiguate multiple matches before linking.

**Example** · `nss node resolve Feuer --type concept` → `node 1 [concept] Feuer via=canonical`

### `node alias add NODE ALIAS [--kind KIND]`

Adds an alternate name. Default kind is `synonym`. Only use alternate names for the same concept.

**Example** · `nss node alias add 24 H2O --kind formula` → Water can now be found as H2O if 24 is water.

### `node alias list NODE`

Lists alias ID, kind and spelling.

**Example** · `nss node alias list 24` → `1  formula  H2O`

### `node duplicate list`

Reports possible duplicates. Equal spelling can have different meanings.

**Example** · `nss node duplicate list` → Candidate pairs for inspection.

### `node merge SOURCE TARGET [--allow-cross-type] [--commit]`

Previews a merge. Applying it keeps TARGET and removes SOURCE. Cross-type merges require identical normalized canonical names and explicit opt-in. Check `can_commit` for conflicts.

**Example** · `nss node merge 33 24 --allow-cross-type` → Shows affected edges and possible duplicates.

### `node repair list`

Looks for likely encoding errors in stored names. Check terminal display first.

**Example** · `nss node repair list` → List of possible repairs.

### `node repair NODE [--commit]`

Previews the change and checks for conflicts. Applying it updates the name.

**Example** · `nss node repair 8` → Preview of corrected spelling.

<a id="relation"></a>

## Relations and direct edges

### `relation list`

Lists the catalog including custom definitions.

**Example** · `nss relation list` → Names and meanings, including `ERZEUGT`.

### `relation describe NAME`

Also resolves recognized grammatical variants.

**Example** · `nss relation describe ERZEUGT` → `ERZEUGT family=causal base=ERZEUGT modality=asserted polarity=positive direction=directed …`

### `relation add NAME --family FAMILY --base BASE --description TEXT [OPTIONS] --commit`

Permanently adds a catalog entry. Omitting `--commit` is an error. Use a description of at least two words and twelve characters.

**Example** · `nss relation add MISST_NICHT --family custom --base MISST --description "Verneint eine Messung" --polarity negative --commit` → New negative relation with `MISST` as its positive base.

| Option | Meaning and choice |
|---|---|
| `--family`, `--base` | Family for filtering, e.g. `causal` or `custom`, and base meaning. The family `custom` does not determine polarity. |
| `--modality` | `asserted` (default), `possible`, `probable`, `necessary`, `recommended`, `prohibited` or `permitted`. Preserve the wording of the original. |
| `--polarity` | `positive` affirms the relation. `negative` negates an existing positive base. “Reduces” affirms a reduction and is positive. |
| `--direction` | `directed` (default) has a specific direction. With `symmetric` the meaning is the same in reverse, as with similarity. |
| `--inverse NAME`, `--transitive` | Name the inverse relation and mark transitivity. These attributes create no further source-backed statements. |

### `link create FROM TO REL [--weight N] [--confidence N]`

Creates a directed edge with manual initial values. Weight must be finite and confidence must be in [0,1]. Both default to 1. Use `evidence observe` for provenance.

**Example** · `nss link create 1 2 ERZEUGT --weight 0.8 --confidence 1` → `created edge 1: 1 -[ERZEUGT]-> 2 weight=0.8 confidence=1`

<a id="source"></a>

## Sources, items and evidence

One source can contain many items. One item can support or contradict multiple statements. `SOURCE`, `ITEM`, `NODE` and `EDGE` have separate ID spaces.

### `source get-or-create KIND LOCATOR [--name NAME] [--independence-key KEY] [--reliability N]`

Creates or reuses a source. Give copies of the same original the same key. Reliability is 0 to 1, default 1 here.

**Example** · `nss source get-or-create document demo:notes --name Notizen --independence-key notes --reliability 0.85` → `source 1 document demo:notes reliability=0.85 independence_key=notes`

### `item get-or-create SOURCE REF HASH`

Attaches a stable section and its content hash to the source. The example abbreviates the hash. Supply the full hash for real content.

**Example** · `nss item get-or-create 1 p1 sha256:abc` → `item 1 source=1 ref=p1 hash=sha256:abc`

### `evidence observe ITEM FROM TO REL support|contradict [--confidence N]`

Records an observation and recomputes the edge. Extraction confidence (0 to 1, default 1) measures how faithfully the statement was extracted. `contradict` disputes the specified claim.

**Example** · `nss evidence observe 1 1 2 ERZEUGT support --confidence 0.9` → `evidence 1 edge=1 stance=support … support=1 contradict=0`

### `evidence list EDGE`

Lists observations for an edge.

**Example** · `nss evidence list 1` → `1  item=1  stance=support  confidence=0.9`

### `evidence explain EDGE`

Adds source and reference for verification.

**Example** · `nss evidence explain 1` → `1  stance=support  confidence=0.9  source=document:demo:notes  ref=p1`

### `source reliability SOURCE VALUE`

Changes source reliability and recalculates affected edges. Zero means no contribution, one means maximum contribution. Intermediate values are judgments.

**Example** · `nss source reliability 1 0.7` → `source 1 reliability=0.7`

**What happens to counterevidence?** It can strengthen the association between two concepts while lowering confidence in the specific claim. For each origin group and each stance, NSS sums reliability times extraction confidence and applies `1 − exp(−sum)`. Ten copies therefore do not count as ten independent sources. Retrieval alone adds no evidence. [Calculation details](architecture-0.3.en.md)

<a id="learn"></a>

## Learning batches and reversal

### `learn batch FILE [--commit]`

Validates a JSON manifest and previews changes. Applying it writes the batch atomically. An existing observation does not become an independent source on replay.

**Example** · `nss learn batch docs/examples/network.json` → `claims=73 new_nodes=57 new_edges=73 new_evidence=73 …`

Up to 8 MiB and 1 to 500 claims per plan. See the [example file](examples/network.json) for `protocol`, `source`, `item` and `claims`. Use `nss-learn/2` for structured qualifiers such as count, condition, degree or frequency. Older unqualified plans can use `neurofs-learn/1`. An indirect path never warrants adding an identity statement. [Qualifier details](qualified-claims.en.md)

### `learn rollback ITEM --source-id ID --expected-evidence N --expected-new-edges N --expected-new-nodes N [--remove-source] [--remove-relation NAME]... [--commit]`

Checks rollback against the recorded counts. Optionally requests removal of safe, explicitly named source or relation entries. Back up before applying. Prefer `review rollback` for a reviewed job.

**Example** · `nss learn rollback 1 --source-id 1 --expected-evidence 2 --expected-new-edges 2 --expected-new-nodes 3` → Preview or refusal if counts do not match.

<a id="query"></a>

## Retrieval and questions

### `recall NODE [--depth N] [--limit N] [--min-score N] [--trace PATH]`

Traverses both directions without cycles and returns each target only once on its best path, highest score first. Default depth 1, unlimited results, minimum score 0.

**Example** · `nss recall 1 --depth 2` → `Wärme … score=0.8 depth=1`, `Heizung … score=0.476 depth=2`

For `d` edges the score is `product(weight × confidence) × 0.85^(d−1)`. Two edges at full confidence give `0.8 × 0.7 × 0.85 = 0.476`. The arrow shows the stored direction. `<-LIEFERT` means the displayed neighbor supplies something. Every edge on at least one returned best path gets one access per recall, even on a shared prefix. Queries thus update `access_count` and `last_access`. Discarded paths alone do not count.

### `activate NODE [RETRIEVAL OPTIONS] [--budget N] [--family FAMILY] [--direction both|out|in] [--recency-half-life-days N]`

Prioritizes strong paths, accounts for modality and optionally age. A finite budget limits work and can omit results. Defaults for depth, limit, minimum, budget and direction are 2, 20, 0.05, 256 and `both`.

**Example** · `nss activate 1 --direction out --family causal --budget 256` → `activation root=1 evaluated=1/256 budget_exhausted=no`

- All four `recall` options also apply to `activate`. Depth and budget must be at least 1. `--limit` caps results, `--min-score` is nonnegative. `--trace build/query.jsonl` writes a trace that can contain names and paths.
- `--family` filters by catalog family. `out` follows outgoing edges and `in` follows incoming ones. Symmetric relations may apply both ways.
- `--recency-half-life-days 30` halves the freshness factor every 30 days since the newest observation or, failing that, creation of the edge. Zero disables it. It affects retrieval ranking.

### `ask QUESTION [--node-type TYPE] [--depth N] [--limit N] [--min-score N] [--budget N] [--family FAMILY] [--direction both|out|in] [--recency-half-life-days N] [--json]`

Accepts a term or supported German or English question forms. Separates direct statements from indirect associations. Defaults follow activation with up to 12 results. The question can narrow direction and family. Node type resolves ambiguity.

**Example** · `ask "What does Feuer produce?" --language english` → `Feuer produces Wärme. … Feuer produces Licht. …`

<a id="db"></a>

## Database and maintenance

### `database stats`

Reports record counts, storage and reclaimable space.

**Example** · `nss database stats` → `schema=2 nodes=3 edges=2 sources=1 items=1 evidence=2`

### `database version`

Compares current and supported database schemas. For the program version use `--help`.

**Example** · `nss --json database version` → `{"schema_version":2,"supported_schema_version":2}`

### `database check [--full]`

Quick or full integrity check including foreign keys. Checks structure only.

**Example** · `nss database check --full` → `database check passed: mode=full schema=2 foreign_key_violations=0`

### `database backup PATH`

Creates a consistent copy at a new destination. Save reviews and texts separately.

**Example** · `nss database backup build/before.db` → `database backup created: build/before.db …`

### `database restore PATH [--commit]`

Validates the specified backup in a preview. Applying it makes a safety copy and replaces the active database. Stop other writers first.

**Example** · `nss database restore build/before.db` → `restore preview: … can_commit=yes`

### `database optimize [--vacuum]`

Runs SQLite maintenance. `--vacuum` rebuilds the file to compact it. Allow disk space and a pause in writes.

**Example** · `nss database optimize --vacuum` → `database optimized and compacted: …`

<a id="input"></a>

## Text analysis and Ollama

### `analyze text TEXT [OPTIONS]`

Analyzes inline text. Without a write option the result is a preview. The simple German rules recognize specific sentence patterns.

**Example** · `analyze text "Feuer erzeugt Wärme." --language english` → `NSS · Preview: 1 claim` · `Feuer --ERZEUGT--> Wärme`

### `analyze file PATH [OPTIONS]`

Reads a local `.txt` file. Supports UTF-8 with or without BOM, with a Windows-1252 fallback. A URL does not fetch a website.

**Example** · `analyze file docs/examples/learn.txt --analyzer ollama --auto-review --review` → Staged decisions and a job ID. No learned edges yet.

| Option for `file` and `text` | Effect |
|---|---|
| `--source-kind KIND`, `--source-locator ID`, `--source-name NAME` | Files default to `file` with an absolute path and filename. Inline text uses `text` with `manual:…` from the content hash. Keep the original file path as locator for file audits. |
| `--independence-key KEY` | Groups copies of one origin. Defaults to a key derived from kind and locator. |
| `--source-reliability N` | 0 to 1. Supply explicitly when writing Ollama results unless recorded earlier. Defaults to 1 for a simple direct import. |
| `--chunk-size N` | Target length in characters, default 2400, minimum 200. Try `1600`. Smaller chunks may lose context. |
| `--analyzer simple / command / ollama` | Default `simple` recognizes fixed patterns. `command` runs another program and `ollama` calls a model. |
| `--analyzer-command PATH`, `--analyzer-arg ARG` | For `command` provide an executable and repeat the argument option as needed. The program reads `neurofs-analyzer/1` UTF-8 JSON on stdin. Write a JSON list or `{"claims": [...]}` on stdout. |
| `--ollama-url URL` | Defaults to `http://127.0.0.1:11434`. NSS appends `/api/chat`. A remote endpoint receives the text. |
| `--ollama-model MODEL`, `--ollama-timeout N` | `qwen3.5:9b` and 180 seconds per request. For slow responses try `--ollama-timeout 900`. |
| `--auto-review`, `--ollama-review-model MODEL` | Second pass with Ollama and `--review`. Defaults to the extraction model. A second pass may repeat the same mistakes. |
| `--auto-review-threshold N` | 0.5 to 1, default 0.98. Technical checks remain active. For fully witnessed claims, subject to additional conditions, a positive audit verdict of at least 0.95 can suffice. A stricter threshold above 0.98 disables this route. |
| `--no-memory-context` | Disables comparison with existing knowledge during the second pass. |
| `--review` | Stages a review locally. Acceptance here does not write claims into the graph. |
| `--commit` | Alternative to `--review`. Can write validated simple or external analyses per chunk. Ollama proposals still require an audited review job. |
| `--force` | Starts another run. With `--review` and an existing review it creates a separate attempt. Without it results can be reused. |
| `--json` | Machine-readable report. Check decision status and counts. |

<a id="review"></a>

## Review jobs

Prefix every entry below with `analyze review`. Typical flow is `list → show → interactive → audit → show → commit`. The file for `JOB` lives in the ingestion directory. Use `--json` for noninteractive results. Filter `--category` by `claim` (prevalidated), `relation_proposal` (new relation) or `rejected_claim` (blocked).

### `review list [--all]`

Lists open jobs. Include finished jobs with `--all`.

**Example** · `analyze review list --all --language english` → `… completed pending=0 …`

### `review show JOB [--category CATEGORY]`

Shows candidates and decisions. JSON also includes source, evidence and audit status.

**Example** · `analyze review show JOB --json` → `review.pending_count`, `review.quality_audit_status`, `review.quality_audit_current`, `items`

### `review [interactive] [JOB] [--category CATEGORY]`

Opens the menu. Without a job ID choose a job first. `review JOB` is shorthand. Read the source sentence first.

**Example** · `analyze review interactive JOB --category relation_proposal` → Shows proposed relation types.

### `review groups JOB`

Groups pending proposals by relation name.

**Example** · `analyze review groups JOB --language english` → One group per proposed name or `No pending relation groups.`

### `review recheck JOB [--pending-only] [OPTIONS]`

Rechecks existing candidates without extracting again. Run a full recheck before making manual decisions. Afterwards use `--pending-only` to keep those decisions. Continue with the new or reused job ID shown in the result.

**Example** · `analyze review recheck JOB --pending-only --ollama-timeout 900 --language english` → `New extractions: 0`

### `review audit JOB [OPTIONS]`

Audits accepted claims against the source after decisions. It can reopen claims or find gaps. Inspect status again. A successful process exit may still leave open items.

**Example** · `analyze review audit JOB --ollama-model qwen3.5:9b --ollama-timeout 900 --language english` → `Final audit … 2 passed, 0 reopened`

Both `audit` and `recheck` take `--ollama-url`, `--ollama-model`, `--ollama-timeout` and `--auto-review-threshold`. `recheck` also supports `--no-memory-context`. For fresh extraction use the original file command with `--review --force`.

### `review decide JOB ENTRY --action ACTION [FIELDS]`

Records a decision in an active review and invalidates any earlier audit. Replace ENTRY with the identifier from `show`.

**Example** · `analyze review decide JOB ENTRY --action map --relation ERZEUGT` → Assigns the verified catalog relation to this candidate.

| `--action` and example arguments | Effect |
|---|---|
| `accept` | Accept unchanged, for `claim` only. |
| `map --relation ERZEUGT` | Maps a proposal with the same meaning. Preserve a possibility such as `KANN_ERZEUGEN`. |
| `edit --object-name Wärme --object-type concept` | Replace individual fields and validate again. Also accepts `--subject-name`, `--subject-type`, `--relation`, `--stance support` or `contradict`, `--confidence 0.9` and `--qualifiers`. |
| `approve-new --relation MISST_NICHT --family custom --base MISST --description "Verneint eine Messung" --polarity negative` | **Writes a new catalog definition immediately**, before saving the claims. Same fields as `relation add` but use `--relation-direction directed` or `symmetric`. Optional `--modality`, `--inverse`, `--transitive`. |
| `reject --reason "No evidence"` | Records the rejection. |
| `skip` | Clears a decision. The candidate is pending again and blocks storage. |

`--qualifiers` expects a JSON object. Example in a shell supporting single quotes around JSON is `--qualifiers '{"subject_quantifier":"many"}'`. `{}` removes qualifiers. See [field meanings](qualified-claims.en.md).

### `review decide-group JOB PROPOSAL --action map|approve-new|reject [FIELDS]`

Decides all pending entries of a group. Check they mean the same thing first. A new definition writes to the catalog immediately.

**Example** · `analyze review decide-group JOB PRODUZIERT --action map --relation ERZEUGT` → Maps all matching proposals together.

### `review reject-blocked JOB`

Rejects remaining pending blocked candidates. Correct salvageable statements first.

**Example** · `analyze review reject-blocked JOB` → Other categories remain unchanged.

### `review discard JOB [--reason TEXT]`

Marks the job discarded and retains the file. It leaves previously stored knowledge intact.

**Example** · `analyze review discard JOB --reason "Neue Quelle"` → The job leaves the normal open list.

### `review commit JOB [--source-reliability N]`

Saves up to 500 accepted claims atomically with no pending items. Supply source reliability if the job has none. Ollama requires a current passed audit. This command writes without an extra `--commit`.

**Example** · `analyze review commit JOB --source-reliability 0.85 --language english` → `Saved 2 approved claims.`

### `review rollback JOB [--commit]`

Uses the completed report to preview reversal. Applying it makes a backup first. Changed data can block reversal.

**Example** · `analyze review rollback JOB --language english` → `Rollback preview: 2 observations, 2 new edges, 3 new nodes …`

<a id="ui"></a>

## 3D simulator

~~~powershell
.\scripts\start-visualizer.ps1 -Database "$env:NSS_DB" -Port 8765 -NoBrowser --language english
~~~

~~~sh
sh scripts/start-visualizer.sh --db "$NSS_DB" --port 8765 --no-browser --language english
~~~

- With no arguments the launcher opens the view. `-NoBrowser` or `--no-browser` suppresses opening. Follow the printed URL. A busy port can cause reuse of a matching instance or selection of another port. Port 0 requests an available port.
- The Linux launcher and `python ui/server.py` also take `--host` and `--activity-dir`. Keep the host at `127.0.0.1` for personal data. Local GET requests to `/api/health`, `/api/graph?limit=100` and `/api/activity` return status, graph and activity.
- Example output is `NSS 3D is running at http://127.0.0.1:8765/?language=english`. The viewer reads the database in read-only mode. Display limits are 2,500 nodes, 8,000 edges and 5,002 activity events. Filters or these limits can hide a node.
- Press `F` to search. Select a node, drag to rotate, scroll up to 25× and filter categories or minimum strength on the left. “Full network” shows structure, “Last query” the available trace and “Live” new queries. Run `ask` or an MCP query with matching database and activity directory. [Example and screenshot](getting-started.en.md#b)

<a id="mcp"></a>

## MCP for other programs

~~~powershell
.\scripts\start-mcp.ps1
~~~

~~~sh
sh scripts/start-mcp.sh
~~~

The launcher waits for JSON-RPC over standard input and output. Have your MCP client start the process with the intended working directory and paths. The original `neurofs_*` names remain part of the interface. Example tool request after initialization. Use `tools/list` to get complete parameter schemas.

~~~json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"neurofs_resolve","arguments":{"name":"Wärme"}}}
~~~

| Tool | Example arguments | Effect |
|---|---|---|
| `neurofs_status` | `{}` | Database status and local paths |
| `neurofs_database_check` | `{"full":true}` | Integrity report |
| `neurofs_database_backup` | `{"path":"build/copy.db"}` | Writes a backup |
| `neurofs_relation_catalog` | `{}` | Relation definitions |
| `neurofs_resolve` | `{"name":"Feuer","node_type":"concept"}` | Canonical and alias matches |
| `neurofs_alias_add` | `{"node_id":24,"alias":"H2O","kind":"formula"}` | Stores an alias |
| `neurofs_hygiene_audit` | `{}` | Duplicates and encoding problems |
| `neurofs_learning_plan` | `Batch` | Preview changes |
| `neurofs_remember_batch` | `Batch` | Writes the batch atomically |
| `neurofs_remember` | `Single` | Writes a single observation |
| `neurofs_recall` | `{"node_id":1,"depth":2}` | Best paths to neighbors |
| `neurofs_activate` | `{"node_name":"Feuer","activation_budget":128}` | Prioritized paths |
| `neurofs_explain` | `{"edge_id":1}` | Evidence for an edge |
| `neurofs_answer` | `{"question":"Was erzeugt Feuer?"}` | Graph-based answer |
| `neurofs_context` | `{"question":"Feuer","limit":8}` | Structured context |
| `neurofs_optimize` | `{"vacuum":false}` | Runs maintenance |

**Batch** · `learning_plan` and `remember_batch` use the same object. Preview first. Write tools save immediately. The client should obtain authorization before invoking them.

~~~json
{
  "source_kind": "example",
  "source_locator": "demo:sentence",
  "external_ref": "s1",
  "content": "Feuer erzeugt Wärme.",
  "source_reliability": 0.85,
  "claims": [{"subject_name":"Feuer","relation":"ERZEUGT","object_name":"Wärme"}]
}
~~~

**Single**

~~~json
{
  "source_kind": "example",
  "source_locator": "demo:sentence",
  "external_ref": "s1",
  "content": "Feuer erzeugt Wärme.",
  "source_reliability": 0.85,
  "subject_name": "Feuer",
  "relation": "ERZEUGT",
  "object_name": "Wärme"
}
~~~

Use `content` or `content_hash`. Optional fields include `source_name` and `independence_key`. Each claim can include `subject_type`, `object_type` (default `concept`), `qualifiers`, `stance` and `extraction_confidence`. [Protocol examples](api-1.0.en.md)

MCP `recall` and `activate` start with `node_id` or `node_name` and optional `node_type`. Depth `depth` is 1 to 8 (default 2), `limit` is 1 to 100 (default 20, or 12 for answer and context). `min_score` defaults to 0 for recall and 0.05 otherwise. Activation, answer and context support `activation_budget` (default 256), `relation_family`, `direction` and `recency_half_life_days`.

<a id="tools"></a>

## Build, package and measure

Build, packaging and learning evaluation require the source tree. The benchmark is also available in the binary package. Use `python3` for `python` on Linux as needed.

~~~powershell
.\scripts\build.ps1 -Tests
.\scripts\package.ps1 -OutputDirectory dist\trial -SkipBuild
~~~

~~~sh
sh scripts/build.sh --tests
sh scripts/package.sh --output dist/trial --skip-build
~~~

- `build` creates a release core in `build`. `-Tests` or `--tests` (Linux also `-t`) runs the tests.
- `package` produces a Windows ZIP or Linux tar.gz plus a SHA-256 file. Output defaults to `dist`. Unless given `-SkipBuild` or `--skip-build` it first builds and tests. Use a fresh destination to keep earlier outputs. Example output is `NSS 1.4.29 package: …`.
- Packages include the program, launchers, 3D view and user guides. Some reference data, historical reports, development scripts and tests linked from the docs are only available in the source tree. Keep personal knowledge databases out of the package.

### `python tools/nss_benchmark.py create|learn|measure --database FILE [OPTIONS]`

`create` builds a synthetic graph. `learn` exercises actual batch import. Both require new files and run measurements afterwards. `measure` measures an existing test database. Use isolated data because queries record accesses.

**Example** · `python tools/nss_benchmark.py create --database build/bench.db --nodes 1000 --edges 3000 --runs 3` → Size and runtime report.

~~~sh
python tools/nss_benchmark.py learn --database build/import.db --claims 100 --batch-size 50
python tools/nss_benchmark.py measure --database build/bench.db --root-node 1 --json
~~~

~~~text
--neurofs BIN      --nodes 100000   --edges 1000000  --claims 10000
--batch-size 500   --root-node 1    --depth 2        --limit 20
--budget 256       --runs 7         --json
~~~

Numbers in the last block are defaults. `--neurofs` selects the core binary. `--json` enables machine-readable output. [Benchmark details](benchmark-1.0.en.md)

### `python tools/learning_evaluation.py freeze AUTHORING OUT`

Freezes a reference set for evaluation. Use a new output file.

**Example** · `python tools/learning_evaluation.py freeze tests/data/steel-reference-v1.authoring.json build/ref.json` → Frozen reference file.

### `python tools/learning_evaluation.py coverage REFERENCE ASSESSMENT REVIEW OUT`

Compares a review and manual mappings with a reference set. Coverage describes this sample.

**Example** · `python tools/learning_evaluation.py coverage tests/data/steel-reference-v1.json tests/data/steel-coverage-baseline-v1.json tests/data/steel-baseline-v1.review.json build/coverage.json` → Coverage and omissions report.

### `python tools/learning_evaluation.py stability FIXTURE --database DB --binary BIN --output DIR [--model MODEL] [--url URL] [--timeout N]`

Runs variants of local model checks. Use a new directory and a matching test database snapshot. Defaults are `qwen3.5:9b` on `http://127.0.0.1:11434` with 900 seconds timeout.

**Example** · `python tools/learning_evaluation.py stability tests/data/steel-audit-probes-v1.json --database build/before.db --binary build/Release/nss.exe --output build/probes` → Measurement files for comparison. [Test setup](learning-evaluation.en.md)

<a id="env"></a>

## Files, environment and exit status

| Variable | Purpose |
|---|---|
| `NSS_DB` | Absolute database filename. Windows default `%LOCALAPPDATA%\NSS\knowledge.db`, Linux `$XDG_DATA_HOME/nss/knowledge.db` or `~/.local/share/nss/knowledge.db`. |
| `NSS_INGEST_HOME` | Reviews, progress, reports and rollback backups. Defaults to `ingestion` under the standard NSS data directory, independent of `NSS_DB`. |
| `NSS_ACTIVITY_DIR` | Live and last-query traces, default `activity` next to the active database. |
| `NSS_BIN` | Core executable for Python and the Linux launcher. `nss.ps1` searches `build\Release`, `build` and `build\Debug` itself. |
| `NSS_PYTHON`, `NSS_ZIG` | Interpreter for Python launchers and alternative Windows compiler. The Windows visualizer uses `python` on PATH. |
| `NSS_OLLAMA_URL`, `NSS_OLLAMA_MODEL`, `NSS_OLLAMA_TIMEOUT` | Server, model and timeout defaults. Command arguments override these. |
| `NSS_OLLAMA_REVIEW_MODEL`, `NSS_AUTO_REVIEW_THRESHOLD` | Second-pass model and automatic decision threshold. |

Older installations may reuse `NeuroFS` or `neurofs` directories if the new defaults have no corresponding data. The `neurofs.ps1` and `neurofs.sh` launchers remain available. Prefer `NSS_` variables for new configurations.

**Exit status** · 0 means the command ran, including a preview. 1 signals an error. `analyze` can return 2 for a direct import requiring review. `ask` can return 2 for an unresolved question. Invalid Python arguments can also yield 2. Inspect messages and status. Check `$LASTEXITCODE` in PowerShell or `$?` in the shell immediately afterwards.

**Privacy** · Review files, activity traces, paths and backups can contain personal information. Share only the software and bundled examples for a demonstration. Check where custom models, MCP clients and external tools send data.
