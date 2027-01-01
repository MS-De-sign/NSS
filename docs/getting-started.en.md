# From installation to your first stored answer

[NSS 1.4.29](../README.md#english) · [Deutsch](getting-started.md) · [Commands and options](manual.en.md)

By the end you can trace an answer back to its source. After setup, choose a route. Each works with its own empty database.

- [A · Learn two sentences with Ollama](#a) walks through review, audit, storage and retrieval.
- [B · Open the graph from the front page](#b) loads 57 nodes and 73 connections without a model.
- [C · Connect nodes by hand](#c) shows how a two-step result arises.

**Choose a language** · Add `--language english` or `--language german` to a command. Use the same stored names in either language. [Examples and defaults](manual.en.md#language)

## 1. Install

**Binary package** · Extract the entire ZIP or tar.gz for your platform. Open a terminal in the folder containing `VERSION`, `build` and `scripts`. The core is included. For analysis, answers, MCP and 3D exploration install Python 3 (3.11 or newer recommended) on your PATH. Continue with step 2. Only route A needs Ollama.

**Source** · Unpack the source archive or clone the repository with an account that has access. Skip Git if you have an archive.

~~~sh
git clone https://github.com/MS-De-sign/NSS.git
cd NSS
~~~

Run all commands from the project directory. SQLite is bundled with the source. These examples use the Python standard library.

**Windows 11 with PowerShell** · Install [Python](https://www.python.org/downloads/windows/) with `python` on PATH, [CMake](https://cmake.org/download/) 3.20 or newer and [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) with “Desktop development with C++”. Open a fresh terminal. If CMake is absent, the script can also use an existing Zig installation.

~~~powershell
python --version
.\scripts\build.ps1 -Tests
.\scripts\nss.ps1 --help
~~~

**Linux** · Example for Debian or Ubuntu with a C++17 compiler and CMake 3.20 or later.

~~~sh
sudo apt install git build-essential cmake python3
sh scripts/build.sh --tests
sh scripts/nss.sh --help
~~~

~~~text
NSS - Neural Storage System 1.4.29
~~~

`--help` continues with the core commands. If the build fails, resolve the first compiler or test error before continuing.

## 2. Create an isolated database

Choose a fresh name for each route A, B or C. An existing folder would reuse old data. Run the block for your platform in the same terminal as the commands that follow.

**PowerShell**

~~~powershell
$work = Join-Path $PWD 'build\lesson-a'
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
$env:NSS_DB = Join-Path $work 'knowledge.db'
$env:NSS_INGEST_HOME = Join-Path $work 'ingestion'
$env:NSS_ACTIVITY_DIR = Join-Path $work 'activity'
.\scripts\nss.ps1 database stats
~~~

**Linux**

~~~sh
work="$PWD/build/lesson-a"
mkdir -p "$PWD/build"
mkdir "$work"
export NSS_DB="$work/knowledge.db"
export NSS_INGEST_HOME="$work/ingestion"
export NSS_ACTIVITY_DIR="$work/activity"
sh scripts/nss.sh database stats
~~~

~~~text
schema=2 nodes=0 edges=0 sources=0 items=0 evidence=0
~~~

If the directory already exists, choose another name and repeat step 2. `database stats` opens the file and initializes the schema automatically. The next line reports storage sizes. `NSS_DB` is the database filename. The other variables isolate review files and activity traces. Changing only `NSS_DB` leaves the reviews shared. The build directory is temporary. Keep permanent data in a backed-up folder outside the project.

<a id="a"></a>

## A · Learn a complete text with Ollama

### A1. Prepare the model

Install Ollama for [Windows](https://ollama.com/download/windows) or [Linux](https://docs.ollama.com/linux). Both platforms use the same commands.

~~~sh
ollama pull qwen3.5:9b
ollama list
~~~

`ollama list` should show [qwen3.5:9b](https://ollama.com/library/qwen3.5:9b). If the service is stopped, run `ollama serve` in a second terminal. This is a tested example model. Runtime and quality depend on your hardware and model.

### A2. Extract and review candidates

The [sample file](examples/learn.txt) says “Fire produces heat. Fire produces light.” The original text and stored names are German. The commands below request English messages. You can later substitute a complete UTF-8 text file. Leave the original unchanged at the same path through the final audit.

~~~powershell
.\scripts\analyze.ps1 file .\docs\examples\learn.txt --analyzer ollama --ollama-model qwen3.5:9b --ollama-timeout 900 --chunk-size 1600 --auto-review --review --language english
~~~

~~~sh
sh scripts/analyze.sh file docs/examples/learn.txt --analyzer ollama --ollama-model qwen3.5:9b --ollama-timeout 900 --chunk-size 1600 --auto-review --review --language english
~~~

NSS splits long texts into chunks. The model has up to 900 seconds per request here. Technical checks, existing memory and a second model pass help sort candidates. Prior knowledge can help locate nodes. The evidence must come from the text. This excerpt is from a test run. Counts can vary.

~~~text
NSS · Review required: 2 candidates not saved
  Final review after merging: 2 accepted, 0 rejected, 0 pending
  Memory comparison: 2 new
~~~

`0 pending` means every candidate has a decision. The claims are still staged. Copy the job ID before `.review.json` in the output or find it with `review list`.

### A3. Inspect the decisions

Replace the sample ID in the assignment with yours. In each pair of blocks use only the commands for your platform.

~~~powershell
.\scripts\analyze.ps1 review list --language english
$job = 'fb1fdc07d8c7fe3e4a99'
.\scripts\analyze.ps1 review show $job --language english
~~~

~~~sh
sh scripts/analyze.sh review list --language english
job=fb1fdc07d8c7fe3e4a99
sh scripts/analyze.sh review show "$job" --language english
~~~

~~~text
Review fb1fdc07d8c7fe3e4a99: 0 pending / 2 total
  c0001-auto-accepted-0001  accept  Feuer --ERZEUGT--> Wärme
  c0001-auto-accepted-0002  accept  Feuer --ERZEUGT--> Licht
~~~

Any pending or questionable items? Use `.\scripts\analyze.ps1 review interactive $job --language english` or `sh scripts/analyze.sh review interactive "$job" --language english`. Compare the subject, direction, negation and qualifications with the sentence. “Can produce” must retain that uncertainty. Reject unsupported claims and leave uncertain ones open. The menu also offers storage. For this walkthrough exit the menu without saving to the database.

### A4. Audit

Once no decisions are pending, run the final comparison against the original text.

~~~powershell
.\scripts\analyze.ps1 review audit $job --ollama-model qwen3.5:9b --ollama-timeout 900 --language english
(.\scripts\analyze.ps1 review show $job --json | ConvertFrom-Json).review | Select-Object pending_count, quality_audit_status, quality_audit_current
~~~

~~~sh
sh scripts/analyze.sh review audit "$job" --ollama-model qwen3.5:9b --ollama-timeout 900 --language english
sh scripts/analyze.sh review show "$job" --json
~~~

~~~text
Final audit fb1fdc07d8c7fe3e4a99: 2 passed, 0 reopened
  Final audit passed. Atomic commit is available.
~~~

**Proceed only** if you agree with the accepted claims and `pending_count = 0`, `quality_audit_status = passed` and `quality_audit_current = true`. If the audit reopened an item, return to A3. Editing decisions invalidates the previous audit. Passing the audit does not guarantee factual truth.

### A5. Write to the database

`0.85` is an illustrative source reliability. Assess the origin and quality of each real source separately. NSS saves the approved statements together in one transaction.

~~~powershell
.\scripts\analyze.ps1 review commit $job --source-reliability 0.85 --language english
.\scripts\nss.ps1 database stats
.\scripts\ask.ps1 "What does Feuer produce?" --language english
~~~

~~~sh
sh scripts/analyze.sh review commit "$job" --source-reliability 0.85 --language english
sh scripts/nss.sh database stats
sh scripts/ask.sh "What does Feuer produce?" --language english
~~~

~~~text
Saved 2 approved claims.
schema=2 nodes=3 edges=2 sources=1 items=1 evidence=2
NSS found 2 stored direct relationships and 0 indirect associations for “Feuer”.
Direct statements:
- Feuer produces Wärme. (Confidence 0.639, Score 0.279)
- Feuer produces Licht. (Confidence 0.639, Score 0.279)
~~~

The two claims share the fire node. `ask` answers “What does fire produce?” from the graph. `evidence explain 1` explains the first edge in this fresh database. The number is an edge ID. See the [command reference](manual.en.md) for score interpretation.

### A6. Back up and preview recovery

The following commands create a backup and show two **previews**. Neither preview reverts data.

~~~powershell
.\scripts\nss.ps1 database backup "$work\before.db"
.\scripts\nss.ps1 database restore "$work\before.db"
.\scripts\analyze.ps1 review rollback $job --language english
~~~

~~~sh
sh scripts/nss.sh database backup "$work/before.db"
sh scripts/nss.sh database restore "$work/before.db"
sh scripts/analyze.sh review rollback "$job" --language english
~~~

In the test run the rollback preview reported 2 observations, 2 new edges and 3 new nodes. Inspect each preview. `review rollback JOB --commit` reverses the saved job when safe. `database restore PATH --commit` replaces the entire active database with the backup. Back up original files and reviews separately if you need them.

<a id="b"></a>

## B · The sample network from the front page

Repeat step 2 using `lesson-b`. The [learning manifest](examples/network.json) is a teaching model. Its simplified statements belong to one sample source. The content hash is SHA-256 over the UTF-8 serialization of `claims` with sorted object keys, no extra whitespace and unescaped Unicode.

~~~powershell
.\scripts\nss.ps1 learn batch .\docs\examples\network.json
.\scripts\nss.ps1 learn batch .\docs\examples\network.json --commit
.\scripts\nss.ps1 node resolve Wärme
.\scripts\start-visualizer.ps1 --language english
~~~

~~~sh
sh scripts/nss.sh learn batch docs/examples/network.json
sh scripts/nss.sh learn batch docs/examples/network.json --commit
sh scripts/nss.sh node resolve Wärme
sh scripts/start-visualizer.sh --language english
~~~

~~~text
learn batch preview: claims=73 new_nodes=57 new_edges=73 new_evidence=73 strengthened=0 weakened=0 unchanged=0
~~~

The line above belongs to the preview. After import the launcher opens the local URL, usually `http://127.0.0.1:8765/?language=english`. Select Wärme, drag to rotate and use the mouse wheel to zoom. Hide all categories on the left and enable just the ones of interest.

![Heat in the sample graph](assets/nss-visualizer.en.png)

**Try Live** · Keep the server running. In a second terminal in the project directory set the three variables from step 2 to the same `lesson-b` paths, skipping directory creation. Select “Live” in your browser and run `.\scripts\ask.ps1 Wärme --language english` or `sh scripts/ask.sh Wärme --language english`. “Last query” replays the last trace. Plain `recall` without a trace is insufficient. Stop the server with Ctrl+C in its terminal.

<a id="c"></a>

## C · Three nodes and two edges

Repeat step 2 using `lesson-c`. Check the returned IDs before linking. In an empty database the new nodes have IDs 1, 2 and 3.

~~~powershell
.\scripts\nss.ps1 node get-or-create concept Feuer
.\scripts\nss.ps1 node get-or-create concept Wärme
.\scripts\nss.ps1 node get-or-create concept Heizung
.\scripts\nss.ps1 node get-or-create concept "  WÄRME  "
.\scripts\nss.ps1 link create 1 2 ERZEUGT --weight 0.8 --confidence 1
.\scripts\nss.ps1 link create 3 2 LIEFERT --weight 0.7 --confidence 1
.\scripts\nss.ps1 recall 1 --depth 2
.\scripts\nss.ps1 activate 1 --depth 2 --direction out
~~~

~~~sh
sh scripts/nss.sh node get-or-create concept Feuer
sh scripts/nss.sh node get-or-create concept Wärme
sh scripts/nss.sh node get-or-create concept Heizung
sh scripts/nss.sh node get-or-create concept "  WÄRME  "
sh scripts/nss.sh link create 1 2 ERZEUGT --weight 0.8 --confidence 1
sh scripts/nss.sh link create 3 2 LIEFERT --weight 0.7 --confidence 1
sh scripts/nss.sh recall 1 --depth 2
sh scripts/nss.sh activate 1 --depth 2 --direction out
~~~

~~~text
node 2 [concept] Wärme
2  concept  Wärme    ->ERZEUGT  …  score=0.8    depth=1
3  concept  Heizung  <-LIEFERT  …  score=0.476  depth=2
~~~

Excerpts from the fourth command and `recall`. The fourth call reuses node 2. The second result follows an incoming edge back to the heater. Its score is `0.8 × 1 × 0.7 × 1 × 0.85 = 0.476`. With `activate --direction out` only outgoing directed edges are followed here, so only heat is reached. A manually created link has no source evidence yet.

## Troubleshooting

| Symptom | Cause and next step |
|---|---|
| No matches | Check `database stats` and `node resolve`. Do both terminals have the same `NSS_DB`? |
| Garbled characters | Check UTF-8 display with the NSS launcher first. Before a real repair, use `node repair list` and make a backup. |
| Ollama does not respond | Check `ollama list`, service and model name. Try smaller chunks for timeouts. The timeout applies per request. |
| Instant review result | NSS may reuse an existing job. `recheck` checks existing candidates. With an existing review, `--review --force` starts a separate attempt. |
| No approval despite zero pending items | Check accepted claims, unchanged source file and current audit. Never approve a claim just to complete a run. |
| Live stays empty | Check `NSS_ACTIVITY_DIR`, the active database and actual server port. Trigger a new `ask` query. |

Continue with the [command reference](manual.en.md) and [documentation index](README.md).
